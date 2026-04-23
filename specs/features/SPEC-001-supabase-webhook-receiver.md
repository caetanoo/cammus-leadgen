---
id: SPEC-001
title: Supabase Webhook Receiver
status: approved
owner: caetano
created: 2026-04-23
updated: 2026-04-23
security-impact: high
privacy-impact: medium
dependencies: []
---

# SPEC-001: Supabase Webhook Receiver

## Objetivo

Receber Database Webhook do Supabase quando uma nova linha é inserida na tabela `leads` (lead preencheu formulário da landing). Validar autenticidade, persistir o evento de forma idempotente e atualizar correlação interna. **Não dispara pipeline de processamento** — o trigger real do pipeline é o webhook do Calendly (SPEC-002), que só ocorre quando o lead agenda reunião. Este receiver existe para: (1) rastrear capturas independentemente do resultado de agendamento, (2) detectar leads que preencheram form mas nunca agendaram (funnel analytics), (3) servir como ponto único de auditoria de entrada no sistema.

## Escopo

### Inclui

- Endpoint `POST /webhook/supabase` que aceita o payload nativo do Supabase Database Webhook (`type`, `table`, `record`, `schema`, `old_record`)
- Autenticação via `Authorization: Bearer <SUPABASE_WEBHOOK_SECRET>` (comparação constant-time)
- Filtro de evento: processa apenas `type == "INSERT"` em `table == "leads"` e `schema == "public"`. Outros eventos respondem 202 com flag `ignored: true` e não persistem
- Derivação determinística de `event_id` quando payload não traz um (Supabase não envia event_id nativo): `sha256(f"{type}|{schema}|{table}|{record.id}")` — `record.id` é UUID único por definição, combinado com `type/schema/table` garante unicidade suficiente sem depender de `created_at` (campo potencialmente ausente no payload)
- Persistência em tabela `processed_events` com `event_id` como PK (idempotência)
- Validação Pydantic v2 do `record` contra os enums reais de `models/lead.py` (faturamento, equipe, momento); payload fora do schema retorna 422
- Logs estruturados (`structlog` JSON) com `event_id`, `lead_id`, `event_type`, `duplicate`, `latency_ms`, `correlation_id = lead_id`
- Latência p95 < 200ms no handler (zero I/O além do insert em `processed_events`)
- Resposta 202 Accepted em <200ms para evento novo ou duplicado (semântica HTTP correta: "received, processing acknowledged")

### NÃO Inclui

- Disparo de pipeline de enrichment/PDF/delivery (responsabilidade do SPEC-006 Orchestrator, acionado pelo SPEC-002 Calendly Webhook)
- Processamento de `UPDATE` ou `DELETE` em `leads` (fora do caso de uso atual)
- Validação de assinatura HMAC do Calendly (SPEC-002)
- Criação, escrita ou qualquer mutação na própria tabela `leads` — este endpoint só lê a linha que o Supabase acabou de inserir (via payload) e grava em `processed_events`
- Emissão de tracking pixel ou métricas de abertura de email (SPEC-007)
- Rate limiting em nível de aplicação (delegado ao Caddy em SPEC-008 Deploy)
- Criação da migration SQL da tabela `processed_events` no código Python — DDL vive em `supabase/migrations/` e é aplicada via `supabase db push`
- Webhook de eventos `UPDATE` quando `status` muda (pipeline já atualiza status internamente; ouvir UPDATE geraria loop)
- Reconciliação de leads perdidos (delegado a um cron job futuro, fora deste SPEC)

## Contrato de API

### Endpoint

```
POST /webhook/supabase
```

### Headers Obrigatórios

| Header | Valor | Obrigatório | Observação |
|--------|-------|-------------|------------|
| `Authorization` | `Bearer <SUPABASE_WEBHOOK_SECRET>` | sim | Comparação via `hmac.compare_digest` (constant-time) |
| `Content-Type` | `application/json` | sim | Rejeita outros com 415 |
| `X-Request-Id` | UUID | não | Se ausente, gerado pelo servidor; ecoado no response |

### Body (Pydantic Schema v2)

Payload nativo do Supabase Database Webhook. Schema estrito — campos extras são aceitos (forward-compat) mas campos obrigatórios faltando retornam 422.

```python
# src/cammus_leadgen/domain/events.py

from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, EmailStr, Field

# Enums idênticos a V1 models/lead.py:25-27 (fonte de verdade do DDL)
FaturamentoType = Literal["ate_20k", "20k_100k", "100k_500k", "500k_2m", "acima_2m"]
EquipeType = Literal["nenhum", "interno", "agencia", "proprio"]
MomentoType = Literal["curiosidade", "breve", "urgente"]

LeadStatusLiteral = Literal[
    "aguardando_agendamento", "pending", "processing",
    "linkedin_done", "instagram_done", "analysis_done", "pdfs_done",
    "completed", "failed",
]


class LeadRecord(BaseModel):
    """Snapshot da linha inserida na tabela `leads` (subset usado pelo webhook)."""

    model_config = ConfigDict(extra="allow")  # forward-compat

    id: str = Field(..., description="UUID do lead")
    nome: str = Field(..., min_length=1)
    email: EmailStr
    empresa: str = ""
    nicho: str = Field(..., min_length=1)
    subnicho: str = ""
    faturamento: FaturamentoType = "ate_20k"
    equipe: EquipeType = "nenhum"
    momento: MomentoType = "curiosidade"
    status: LeadStatusLiteral = "aguardando_agendamento"
    # `created_at` não é requerido: Supabase Database Webhooks podem não incluí-lo
    # no payload dependendo da configuração. Não é usado na derivação do event_id.
    created_at: datetime | None = None
    # Campos opcionais preservados mas não validados rigorosamente:
    # whatsapp, instagram_ou_site, additional_info, origin, reuniao_data, updated_at


class SupabaseWebhookPayload(BaseModel):
    """Envelope nativo do Supabase Database Webhook."""

    model_config = ConfigDict(extra="forbid")  # envelope é estrito

    type: Literal["INSERT", "UPDATE", "DELETE"]
    table: str
    schema_: str = Field(..., alias="schema")  # `schema` é reservado do Pydantic
    record: LeadRecord | None = None
    old_record: LeadRecord | None = None
```

### Respostas

| Status | Body | Quando |
|--------|------|--------|
| `202 Accepted` | `{"event_id": "...", "duplicate": false, "lead_id": "..."}` | Evento novo, registrado em `processed_events` |
| `202 Accepted` | `{"event_id": "...", "duplicate": true, "lead_id": "..."}` | Evento já processado (idempotência) — não re-grava |
| `202 Accepted` | `{"ignored": true, "reason": "event_type_not_supported"}` | Evento válido mas fora do filtro (`UPDATE`/`DELETE` ou tabela != `leads`) |
| `401 Unauthorized` | `{"error": "invalid_signature"}` | Header `Authorization` ausente ou bearer token errado |
| `415 Unsupported Media Type` | `{"error": "expected_json"}` | `Content-Type` não é `application/json` |
| `422 Unprocessable Entity` | `{"error": "validation_failed", "detail": [...]}` | Payload não passa no Pydantic; detail sanitizado (sem valores de campos sensíveis) |
| `500 Internal Server Error` | `{"error": "internal_error", "request_id": "..."}` | Exception não tratada; Sentry captura; resposta sem stack trace |

**Nota semântica:** 202 (não 200) porque o receiver acknowledges recebimento mas não promete que downstream consumirá — deixa claro que o "trabalho real" (se houver) é assíncrono. Para este SPEC não há downstream, mas a semântica reserva espaço para evolução.

## Critérios de Aceitação

Todos binariamente testáveis (pass/fail via teste automatizado):

- [ ] **CA-01:** `POST /webhook/supabase` com Bearer token correto, `type=INSERT`, `table=leads`, `schema=public` e `record` válido retorna 202 com `duplicate=false` e `lead_id` ecoado
- [ ] **CA-02:** Mesmo request do CA-01 repetido retorna 202 com `duplicate=true`; tabela `processed_events` tem exatamente 1 row com esse `event_id`
- [ ] **CA-03:** Request sem header `Authorization` retorna 401; nada é gravado em `processed_events`
- [ ] **CA-04:** Request com `Authorization: Bearer wrong-token` retorna 401; nada é gravado
- [ ] **CA-05:** Request com `Content-Type: text/plain` retorna 415
- [ ] **CA-06:** Request com `type=UPDATE` ou `table=outra_tabela` ou `schema!=public` retorna 202 com `ignored=true`; nada gravado em `processed_events`
- [ ] **CA-07:** Payload com `record.faturamento="invalido"` (fora do enum) retorna 422; detail **não contém** valores de nenhum dos 6 campos sensíveis: `email`, `nome`, `empresa`, `whatsapp`, `instagram_ou_site`, `additional_info`
- [ ] **CA-08:** Payload com `record.email` malformado retorna 422
- [ ] **CA-09:** Payload com campo extra no envelope top-level (fora de `type/table/schema/record/old_record`) retorna 422 (envelope é estrito)
- [ ] **CA-10:** Payload com campo extra dentro de `record` (ex: `novo_campo_futuro`) retorna 202 (record é forward-compat via `extra="allow"`)
- [ ] **CA-11:** `event_id` é derivado deterministicamente: dois requests com mesmo `(type, schema, table, record.id)` produzem o mesmo `event_id`, **independente** de `created_at` ou de quaisquer outros campos do record. Teste também cobre: request com mesmo `record.id` mas `created_at` diferente ainda produz o mesmo `event_id`
- [ ] **CA-12:** Latência do handler (sem rede externa) < 200ms p95 em 1000 requests sequenciais em ambiente de teste
- [ ] **CA-13:** Log estruturado emitido para cada request contém: `event_id`, `lead_id`, `event_type`, `duplicate`, `latency_ms`, `request_id`. Nenhum log contém em clear **nenhum dos 6 campos sensíveis validados contra `models/lead.py`**: `email`, `nome`, `empresa`, `whatsapp`, `instagram_ou_site`, `additional_info`. `email` pode aparecer **apenas mascarado** (ex: `c***@example.com`)
- [ ] **CA-14:** Exception não tratada no handler retorna 500 com `request_id` ecoado e envia evento para Sentry (verificado via spy/mock em teste)
- [ ] **CA-15:** Em concorrência: 2 requests idênticos (mesmo event_id) disparados em paralelo resultam em exatamente 1 row em `processed_events` (testado via `asyncio.gather` + conflict handling via `ON CONFLICT DO NOTHING`)

## Security Requirements

- **Autenticação:** Bearer token dedicado (`SUPABASE_WEBHOOK_SECRET`), rotacionável independente do `SUPABASE_SERVICE_KEY`. Comparação via `hmac.compare_digest` para evitar timing attacks
- **Secret storage:** `.env.example` declara a variável; valor real em `.env.prod` / `.env.dev` gitignored; rotacionar via `scripts/rotate-secrets.sh` (SPEC-008)
- **Transport:** HTTPS obrigatório em produção (garantido pelo Caddy — SPEC-008). Endpoint sem TLS não deve aceitar requests (definido no Caddyfile, não no app)
- **Rate limiting:** delegado ao Caddy em prod (ex: 60 req/min por IP). Não implementado na app para manter handler <200ms
- **CORS:** preflight OPTIONS responde 204 com `Access-Control-Allow-Origin` restrito ao domínio do Supabase do projeto (ex: `https://<project-ref>.supabase.co`) — **nunca `*`** (quirk #1.3 do V1)
- **Replay protection:** idempotência via PK `event_id` cobre replays benignos e maliciosos (mesmo payload = mesmo event_id = no-op)
- **PII em respostas de erro:** 422 responses sanitizam `detail` — se Pydantic inclui valores no erro, substituir por `<redacted>` nos **6 campos sensíveis** (validados contra `models/lead.py`): `email`, `nome`, `empresa`, `whatsapp`, `instagram_ou_site`, `additional_info`. Lista gerenciada como constante em `api/middleware/sanitize_errors.py::SENSITIVE_LEAD_FIELDS`
- **Abuse signal:** contador de 401s por IP exportado como métrica (`webhook_auth_failures_total{endpoint="supabase"}`); alerta se > 10/min (trigger de rotação de secret)

## Privacy Requirements

- **Logs:** 6 campos sensíveis (validados contra `models/lead.py`) nunca aparecem em log em clear: `email`, `nome`, `empresa`, `whatsapp`, `instagram_ou_site`, `additional_info`. `email` pode aparecer mascarado via função `mask_email` (ex: `c***@example.com`) — mesmo utilitário que V1 já tinha (preservar padrão). Demais campos: omitidos completamente ou substituídos por `<redacted>`
- **Payload dump:** em produção, log do body completo **desabilitado**. Em dev/staging, log completo aceito mas com email/whatsapp mascarados. Controle via `LOG_LEVEL` + flag `LOG_FULL_PAYLOAD=false`
- **Retention:** `processed_events.payload_hash` (SHA256 do body) permite audit sem guardar o payload; rows antigas (>90 dias) sujeitas a expurgo via cron SQL (fora do escopo deste SPEC, documentar em SPEC-007)
- **Idempotência:** re-envios pelo Supabase (ex: retry após timeout) não duplicam dados — row em `processed_events` existe com o mesmo event_id
- **LGPD:** o SPEC não processa direito de exclusão aqui; a exclusão da linha em `leads` não é propagada para `processed_events` (que guarda apenas hash + timestamps + lead_id foreign key). Ação: quando lead é deletado em `leads`, `processed_events.lead_id` fica apontando para ID inexistente — aceitável pois `payload_hash` não reconstrói dados

## Testes Requeridos

### Unitários (`tests/unit/test_webhook_supabase.py`)

1. `test_valid_insert_event_returns_202_and_persists_event` — happy path CA-01
2. `test_duplicate_event_returns_202_duplicate_flag` — CA-02
3. `test_missing_auth_header_returns_401` — CA-03
4. `test_wrong_bearer_token_returns_401` — CA-04
5. `test_auth_comparison_is_constant_time` — verifica uso de `hmac.compare_digest` via spy
6. `test_wrong_content_type_returns_415` — CA-05
7. `test_non_insert_event_returns_ignored` — CA-06 (UPDATE, DELETE, tabela diferente)
8. `test_invalid_enum_returns_422_and_sanitizes_detail` — CA-07
9. `test_invalid_email_returns_422` — CA-08
10. `test_extra_field_in_envelope_returns_422` — CA-09
11. `test_extra_field_in_record_accepted` — CA-10 (forward-compat)
12. `test_event_id_derivation_is_deterministic` — CA-11
13. `test_log_excludes_pii_in_clear` — CA-13 (assert via `caplog` que **nenhum** dos 6 campos sensíveis aparece cru: `email`, `nome`, `empresa`, `whatsapp`, `instagram_ou_site`, `additional_info`; apenas `email` em formato mascarado `c***@example.com` é aceitável)
14. `test_exception_triggers_sentry_and_500` — CA-14 (monkeypatch do persist layer pra raise; spy no sentry)
15. `test_cors_preflight_restricts_origin` — assert `Access-Control-Allow-Origin` = URL do Supabase, não `*`

### Integração (`tests/integration/test_webhook_supabase_integration.py`)

- `test_full_roundtrip_persists_to_real_supabase` — usa projeto `leadgen-dev` (ADR-005), envia POST, lê `processed_events` de volta, assert row existe com os campos corretos
- `test_idempotency_end_to_end` — envia mesmo payload 2x; 1 row em `processed_events`; ambos responses 202
- `test_concurrent_identical_requests_produce_single_row` — CA-15, usa `asyncio.gather(post, post)` e assert `SELECT COUNT(*) = 1`

### Segurança (`tests/integration/test_webhook_supabase_security.py`)

- `test_request_without_auth_is_rejected_before_body_parse` — 401 retornado mesmo com body malformado (auth primeiro)
- `test_replay_attack_is_idempotent` — mesmo event_id 2x consecutivos → 1 row
- `test_timing_attack_resistance` — mede variância de latência entre token correto e token com 1 char errado; delta < 5ms sobre 100 requests

### Performance (`tests/integration/test_webhook_supabase_perf.py`)

- `test_handler_p95_under_200ms` — CA-12, 1000 requests, p95 < 200ms

## Dados Persistidos

### Nova tabela `processed_events`

DDL (aplicada via `supabase/migrations/YYYYMMDDHHMMSS_create_processed_events.sql` — migration file criada por Caetano, não pelo código Python):

```sql
CREATE TABLE processed_events (
    event_id           TEXT        PRIMARY KEY,
    event_type         TEXT        NOT NULL,
    -- valores aceitos (validados em app, não no DDL pra não bloquear evolução):
    --   'supabase.lead.inserted'
    --   'calendly.booking.created' (SPEC-002)
    received_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    lead_id            UUID        REFERENCES leads(id) ON DELETE SET NULL,
    payload_hash       TEXT        NOT NULL,  -- SHA256 hex do body cru
    request_id         TEXT,                  -- X-Request-Id ecoado, útil pra correlacionar com logs
    source_ip          INET                   -- IP remoto (pra detectar abuse patterns)
);

CREATE INDEX idx_processed_events_received_at   ON processed_events (received_at DESC);
CREATE INDEX idx_processed_events_lead_id       ON processed_events (lead_id);
CREATE INDEX idx_processed_events_event_type    ON processed_events (event_type);

-- RLS: negar tudo por default; só service_role lê/escreve.
ALTER TABLE processed_events ENABLE ROW LEVEL SECURITY;
```

### Derivação do `event_id`

```python
import hashlib

def derive_event_id(payload: SupabaseWebhookPayload) -> str:
    """Determinístico: mesmo payload → mesmo event_id. Garante idempotência.

    Usa apenas campos garantidos (record.id é UUID único; type/schema/table
    vêm no envelope). Deliberadamente NÃO usa created_at para evitar
    dependência de campo potencialmente ausente no payload do Supabase.
    """
    record = payload.record
    if record is None:
        raise ValueError("INSERT event must carry a record")
    raw = f"supabase|{payload.type}|{payload.schema_}|{payload.table}|{record.id}"
    return hashlib.sha256(raw.encode()).hexdigest()
```

### Insert com idempotência

```sql
INSERT INTO processed_events (event_id, event_type, lead_id, payload_hash, request_id, source_ip)
VALUES ($1, $2, $3, $4, $5, $6)
ON CONFLICT (event_id) DO NOTHING
RETURNING event_id;
```

- Se `RETURNING` vem vazio → duplicata → response com `duplicate=true`
- Se vem o `event_id` → novo → response com `duplicate=false`

## Riscos e Mitigações

| # | Risco | Probabilidade | Impacto | Mitigação |
|---|-------|---------------|---------|-----------|
| 1 | Supabase reenvia webhook após timeout/rede | Alta | Baixo | Idempotência via `event_id` PK + `ON CONFLICT DO NOTHING` |
| 2 | Schema do payload Supabase muda em versão futura | Baixa | Médio | Pydantic `extra="allow"` no `record` (forward-compat); envelope `extra="forbid"` pra detectar mudanças estruturais cedo via 422 |
| 3 | Secret leak do `SUPABASE_WEBHOOK_SECRET` | Média | Crítico | Rotação documentada em SPEC-008; alerta em picos de 401 sugerindo rotação; secret isolado do `SERVICE_KEY` |
| 4 | DDoS / flood de requests | Média | Médio | Rate limit no Caddy (SPEC-008); handler <200ms reduz blast surface; idempotência elimina custo de re-processamento |
| 5 | Bug no derive_event_id causa colisão | Muito baixa | Alto | `record.id` é UUID v4 (unique por definição); `type/schema/table` discrimina origem; teste unitário de determinismo; revisão obrigatória se função for modificada |
| 6 | Enum novo adicionado em `leads.faturamento` (ex: futuro tier `acima_2m` → `acima_5m`) | Baixa | Médio | Test suite roda contra enum types; novo enum = falha de build em CI = ADR-discussão antes de deploy |
| 7 | Lead deletado em `leads` após evento processado | Média | Baixo | `lead_id REFERENCES ... ON DELETE SET NULL` — row em processed_events preservada pra audit sem dangling reference |
| 8 | PII vaza via mensagem de erro 422 do Pydantic | Alta se não tratada | Alto | Middleware `api/middleware/sanitize_errors.py` com constante `SENSITIVE_LEAD_FIELDS = {"email", "nome", "empresa", "whatsapp", "instagram_ou_site", "additional_info"}` — substitui valores desses campos por `<redacted>` antes de serializar |
| 9 | Logs verbosos em prod revelam payload | Média | Médio | Flag `LOG_FULL_PAYLOAD=false` default em prod; `mask_email` em todo log estruturado; config validada no startup |
| 10 | Supabase Webhook config usa `Authorization` com `SERVICE_KEY` ao invés de `WEBHOOK_SECRET` | Média (erro operacional) | Crítico | `scripts/setup-supabase-webhook.sh` documenta o comando `supabase db webhooks create` com o header correto; checklist em SPEC-008 |

## Dependências Técnicas

- **Já no pyproject:** `fastapi`, `pydantic>=2.6`, `structlog`, `sentry-sdk`, `supabase` (async), `httpx`
- **Stdlib:** `hmac`, `hashlib`, `secrets` — zero dep nova
- **Dep nova potencial:** `slowapi` se quisermos rate limit em app (não recomendado; Caddy é melhor)
- **Externa:** tabela `processed_events` criada via migration Supabase antes do deploy do app

## Observabilidade

### Logs estruturados (`structlog` JSON)

Todo webhook recebido emite exatamente 1 log com nível `info` ou `warning`:

```json
{
  "event": "supabase_webhook_received",
  "event_id": "a3f2...",
  "event_type": "supabase.lead.inserted",
  "lead_id": "c1b7...",
  "duplicate": false,
  "ignored": false,
  "latency_ms": 47,
  "request_id": "req-uuid-v4",
  "source_ip_masked": "192.168.x.x",
  "email_masked": "c***@example.com",
  "status_code": 202
}
```

Em caso de 401/422/500:
- Level = `warning` para 401/422, `error` para 500
- `error_code` = `invalid_signature` | `validation_failed` | `internal_error`
- Nunca inclui `email` ou `nome` em clear

### Métricas (exportadas via Sentry metrics ou endpoint `/metrics` futuro)

| Métrica | Tipo | Labels | Uso |
|---------|------|--------|-----|
| `webhook_received_total` | counter | `endpoint="supabase"`, `result="accepted\|duplicate\|ignored\|rejected"` | Volume de webhooks |
| `webhook_auth_failures_total` | counter | `endpoint="supabase"` | Detecção de abuse |
| `webhook_latency_seconds` | histogram | `endpoint="supabase"`, `result` | CA-12 (p95 < 200ms) |
| `webhook_validation_errors_total` | counter | `endpoint="supabase"`, `field` | Detectar drift de schema Supabase |

### Sentry

- `sentry-sdk` inicializado em `observability/sentry.py` com `SENTRY_DSN` da env
- `before_send` hook remove campos sensíveis de request body antes de enviar
- Nível mínimo para captura: `error` (exceptions não tratadas + 500 responses)

### Alertas (definidos em SPEC-007, referenciados aqui)

- Spike de 401: >10/min → Slack + email (secret leak suspeito)
- p95 > 500ms por 5min consecutivos → investigar
- 5xx rate > 1% em 10min → paging

## Referências

- Plano v1.2 — `/Users/caetanovizel/Documents/cammus-pipeline/docs/planning/LEADGEN-V2-PLAN.md`
  - §3 (arquitetura geral do fluxo)
  - §4 ADR-002 (event-driven via webhooks)
  - §4 ADR-007 (idempotência via event_id)
  - §5 SPEC-001 original (agora desdobrado neste SPEC + SPEC-002)
- Lessons V1 — `/Users/caetanovizel/Documents/cammus-pipeline/docs/lessons-from-v1.md`
  - §1 (quirks Calendly webhook — aplicáveis como anti-padrões ao Supabase webhook também)
  - §2 (schema real `leads` + enums, §2.4 quirks Supabase SDK sync)
  - §12 (decision log V1 → V2)
- V1 Calendly Edge Function — `/Users/caetanovizel/Documents/cammus-pipeline/supabase/functions/calendly-webhook/index.ts` (padrão visual do handler; anti-padrões a evitar)
- V1 Lead Model (source of truth dos enums) — `/Users/caetanovizel/Documents/cammus-pipeline/src/cammus_pipeline/models/lead.py:25-27`
- Supabase Database Webhooks — https://supabase.com/docs/guides/database/webhooks
- Supabase Webhook Headers config — https://supabase.com/docs/guides/database/webhooks#http-request

## Notas de Implementação (não-vinculantes)

Sugestões para quem implementar; não são requisitos do SPEC:

- **Localização dos arquivos:**
  - Handler: `src/cammus_leadgen/api/webhook_supabase.py`
  - Pydantic models: `src/cammus_leadgen/domain/events.py` (`SupabaseWebhookPayload`, `LeadRecord`)
  - Persistência: `src/cammus_leadgen/services/event_registry.py` (função `register_event(payload) -> RegisterResult`)
  - Auth dependency: `src/cammus_leadgen/api/deps/auth.py` (`verify_supabase_bearer`)
  - Sanitização: `src/cammus_leadgen/api/middleware/sanitize_errors.py`
- Handler async, `async def webhook_supabase(...)`, zero `time.sleep` / SDK sync
- Usar `supabase-py` async para o INSERT em `processed_events` (ADR-001); se schema drift bloquear, fallback para `asyncpg` direto
- Migration da tabela `processed_events` criada via Supabase CLI: `supabase migration new create_processed_events`
- `correlation_id` (via `contextvars`) = `lead_id` quando disponível, senão `request_id` — propagado para todos os logs do request
- Dependency injection via FastAPI `Depends(verify_supabase_bearer)` no decorator do endpoint — nenhum auth logic no corpo do handler
- Testes usam `httpx.AsyncClient(app=app)` para evitar rede real em unit tests
- Integration tests usam `supabase-dev` project (ADR-005); cleanup de rows via fixture `pytest` autouse
- CORS restrito configurado via `CORSMiddleware` do FastAPI com `allow_origins=[settings.supabase_url]`
