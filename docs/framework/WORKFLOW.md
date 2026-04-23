# CAMMUS Framework — Workflow de Desenvolvimento

**Versão:** 1.0
**Data:** 2026-04-18

---

## Visão Geral

Todo trabalho de desenvolvimento no projeto CAMMUS segue o ciclo de **7 fases** abaixo, com **4 gates** de validação obrigatórios entre elas.

Este workflow é o padrão. Exceções (hotfix, experimentação, doc-only) têm fluxos alternativos documentados ao final.

---

## Ciclo Padrão de Uma Feature

```
┌──────────┐   ┌──────┐   ┌───────┐   ┌──────┐   ┌────────┐   ┌──────────┐   ┌────────┐
│ IDEATION │ → │ SPEC │ → │ TESTS │ → │ CODE │ → │ REVIEW │ → │ APPROVAL │ → │ DEPLOY │
└──────────┘   └──┬───┘   └───────┘   └──┬───┘   └───┬────┘   └────┬─────┘   └────────┘
                  │                      │           │             │
               ⛔ Gate 1              ⛔ Gate 2   ⛔ Gate 3     ⛔ Gate 4
```

---

## Fase 1: Ideation

**Objetivo:** entender o que precisa ser feito e por quê.

**Participantes:** humano propõe, LLM pode ajudar a refinar.

**Atividades:**
- Definir problema ou oportunidade
- Identificar requisitos iniciais (funcional, não-funcional, obrigatório ou opcional, validação, LGPD, etc.)
- Identificar dependências

**Saída:** entendimento compartilhado do que construir.

---

## Fase 2: Spec

**Objetivo:** formalizar a decisão em documento estruturado.

**Participantes:** LLM escreve, humano valida.

**Formato:** Markdown + Frontmatter YAML em `specs/features/[ID]-[nome].md`.

**Conteúdo mínimo:**
- Metadados (ID, título, status, owner, dates, security-impact, privacy-impact, dependencies)
- Objetivo
- Escopo (inclui / não inclui)
- Critérios de aceitação
- Security & Privacy Requirements
- Riscos e mitigações

### ⛔ Gate 1: Spec Aprovado

Humano (Caetano) lê e aprova explicitamente.

**Não avança sem aprovação.**

---

## Fase 3: Tests

**Objetivo:** escrever testes que validam o comportamento definido no spec.

**Participantes:** LLM escreve, humano revisa.

**Ordem (TDD):**
1. Teste escrito primeiro
2. Teste roda e **falha** (porque feature não existe ainda)
3. Implementação é feita depois para fazer o teste passar

**Tipos de teste:**
- Unit (Vitest) — funções isoladas
- Integration (Vitest) — múltiplos componentes
- End-to-end (Playwright) — fluxos completos de usuário

**Cobertura:** mínimo 80% para código novo.

---

## Fase 4: Code

**Objetivo:** implementar a feature até todos os testes passarem.

**Participantes:** LLM implementa, humano supervisiona.

**Princípio:** código existe para satisfazer o spec e passar nos testes. Nada mais.

**Atividades:**
- Implementação em TypeScript
- Lint e formatação automáticos (ESLint + Prettier)
- Commits pequenos e atômicos
- Rodar testes continuamente

### ⛔ Gate 2: Todos os Testes Passam

Build roda `npm run test` — todos os testes devem passar.

**Coverage não cai abaixo do mínimo.**

---

## Fase 5: Review

**Objetivo:** validação multi-agente antes de envolver humano.

**Participantes:** 5 agentes automatizados.

**Execução:** em paralelo, cada agente gera relatório independente.

### Os 5 Agentes

**Code Reviewer**
Valida qualidade, padrões, clareza do código.

**Security Auditor**
Valida segurança: secrets, injection, auth, LGPD, CSP.

**Red Team Agent**
Tenta quebrar o sistema. OWASP Top 10. Adversarial testing.

**Architect Reviewer**
Valida arquitetura: débito técnico, consistência, padrões.

**Deployment Guardian**
Valida pre-deploy: env vars, migrations, dependencies, rollback plan.

### ⛔ Gate 3: Todos os Agentes Aprovam

Se qualquer agente reprova: volta para Fase 4 (corrigir).

Consolidação dos 5 relatórios é entregue ao humano.

---

## Fase 6: Approval

**Objetivo:** aprovação humana final.

**Participantes:** apenas humano.

**O que humano recebe:**
- Consolidado dos 5 agentes (resumo + findings)
- Lista de arquivos modificados
- Test coverage
- Preview URL (Vercel)

**O que humano decide:**
- Aprovado → avança para deploy
- Rejeitado → volta para fase apropriada com feedback

### ⛔ Gate 4: Humano Aprova Explicitamente

"Aprovado" por extenso. Sem aprovação, não merge.

---

## Fase 7: Deploy

**Objetivo:** mudança chega em produção com segurança.

**Atividades:**
- Merge do PR em main
- Deploy automático do Vercel
- Deployment Guardian monitora primeiros minutos
- Rollback preparado se houver sinais de problema

**Sucesso:** feature ativa em produção, sem degradação de métricas.

**Falha:** rollback imediato + post-mortem.

---

## Fluxos Alternativos

### Hotfix (Bug Crítico em Produção)

Fluxo reduzido. Ver `RULES.md` → Exceção Tipo 1.

**Essência:** spec mínimo + teste que reproduz bug + 3 agentes + merge acelerado + post-mortem obrigatório.

---

### Experimentação (Exploração de Ideia)

Branch separada: `experiments/*`

**Características:**
- Sem spec obrigatório
- Sem review completo
- Não pode mergear em main
- Precisa ser "refeita com rigor" se aprovada

**Regra:** experimentos nunca viram produção sem passar pelo fluxo completo.

---

### Doc-Only (Apenas Documentação)

Fluxo curtíssimo:
- Edita arquivo .md
- Push para branch
- PR com 1 agente (Code Reviewer valida formatação e links)
- Humano aprova
- Merge

**Não precisa:** testes, spec formal.

**Ainda precisa:** review leve + aprovação humana.

---

## Ferramentas de Apoio

- **Git hooks (Husky):** ESLint + Prettier automáticos antes de commit
- **CI/CD (GitHub Actions):** roda testes + agentes em cada PR
- **Vercel Preview:** URL de preview gerada automaticamente
- **Branch protection:** main não aceita commits diretos

---

## Observações Finais

Este workflow existe para garantir **qualidade escalável com disciplina sustentável**.

Ele pode parecer burocrático no início. Com prática, vira natural e protege você de custos altos futuros.

Quando sentir tentação de pular fases: leia `RULES.md`.

---

**Versão:** 1.0
**Data:** 2026-04-18
