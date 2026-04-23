# CAMMUS Development Framework

**Versão:** 1.0
**Última atualização:** 2026-04-18

---

## O Que É Este Framework

Este framework define como desenvolvimento acontece no projeto CAMMUS.

É baseado em **Harness Engineering Pattern**: metodologia onde código nunca é escrito "cru", mas emerge de um pipeline estruturado que combina Spec-Driven Development, Test-Driven Development, Multi-Agent Review e Human-in-the-Loop.

## Por Que Existe

Desenvolver com LLMs (Large Language Models) oferece velocidade excepcional, mas também riscos únicos:
- Código aparentemente correto mas com bugs sutis
- Débito técnico acumulado sem ninguém perceber
- Falta de rastreabilidade de decisões
- Inconsistência entre sessões de trabalho

Este framework mitiga esses riscos através de disciplina estruturada.

---

## Os 4 Pilares Ativos

1. **Spec-Driven Development** — specs estruturados precedem código
2. **Test-First (TDD)** — testes escritos antes da implementação
3. **Multi-Agent Review** — 5 agentes automatizados validam cada mudança
4. **Human-in-the-Loop** — humano aprova decisões críticas

## Pilar Adormecido

5. **Observability** — será ativado quando plataforma entrar em beta com usuários reais

## Cross-Cutting Concern

**Segurança by Design** — atravessa todos os pilares (não é pilar separado)

---

## Documentos Do Framework

| Arquivo | Propósito |
|---------|-----------|
| [RULES.md](./RULES.md) | 7 regras invioláveis + exceções formalizadas |
| [WORKFLOW.md](./WORKFLOW.md) | Fluxo de 7 fases com 4 gates |
| [STACK.md](./STACK.md) | Decisões de stack e ferramentas |
| [GUIDE-FOR-CAETANO.md](./GUIDE-FOR-CAETANO.md) | Manual pedagógico em português |

## Documentos Relacionados

| Arquivo | Local |
|---------|-------|
| Platform Vision | [../architecture/PLATFORM-VISION.md](../architecture/PLATFORM-VISION.md) |
| Security by Design | [../security/](../security/) |

---

## Status Atual do Framework

**Fase:** Fundação documentada

**Implementado:**
- ✅ Regras definidas
- ✅ Workflow desenhado
- ✅ Arquitetura técnica decidida
- ✅ Documentação pedagógica

**Pendente (próximas sessões):**
- ⏳ Templates de spec
- ⏳ Setup de Vitest + Playwright
- ⏳ Skills customizadas `.claude/skills/` para os 5 agentes
- ⏳ CI/CD via GitHub Actions
- ⏳ Primeira feature real executada pelo framework

---

## Como Começar

1. **Leia `RULES.md`** — entenda as regras absolutas
2. **Leia `WORKFLOW.md`** — entenda o fluxo de trabalho
3. **Leia `GUIDE-FOR-CAETANO.md`** — contexto pedagógico completo
4. **Consulte `STACK.md`** — quando dúvida sobre decisões técnicas

---

## Princípios Guia

**Disciplina sustentável.** Rigor sem burocracia desnecessária.

**Fail fast, fail safe.** Errar é inevitável; errar barato é desejável.

**Docs as Code.** Documentação vive com o código, não fora dele.

**Humans decide, LLMs execute.** Humano aprova rumo, LLM executa detalhes.

**Security by Design.** Segurança em cada decisão, não no final.

---

**Versão:** 1.0
**Mantido por:** Caetano Vizel + Claude (session-based collaboration)
