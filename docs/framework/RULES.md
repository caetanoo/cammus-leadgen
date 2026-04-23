# CAMMUS Framework — Regras Invioláveis

**Status:** Ativas desde 2026-04-18
**Atualizações:** Requerem discussão e aprovação explícita

---

## Filosofia

Estas regras existem para proteger este projeto de débito técnico acumulado, regressões silenciosas e decisões tomadas cansadas ou apressadas.

São regras **absolutas**. A cada tentação de quebrá-las, lembre-se: cada exceção informal enfraquece o framework até ele virar sugestão, e sugestão não protege nada.

Quando emergências legítimas exigirem desvio, use as exceções formalizadas (seção final). Desvios sem formalização violam o framework.

---

## As 7 Regras Invioláveis

### Regra 1: Nenhum código sem spec prévio

Nenhuma linha de código é escrita sem spec aprovado antes.

**Protege contra:** código sem propósito claro, scope creep (aumento de escopo não planejado), falta de documentação, dificuldade de rastrear decisões.

**Aplicação:** toda feature nova, correção não-trivial, ou mudança estrutural começa com spec em `specs/features/`.

**Exceção:** hotfixes (ver seção de exceções).

---

### Regra 2: Nenhum código sem testes passando

Código sem testes cobrindo seu comportamento não pode ser commitado.

**Protege contra:** bugs silenciosos, regressões (quebrar o que funcionava), dependência excessiva em "leitura visual" do código.

**Aplicação:** testes unitários e de integração antes de código. Testes end-to-end para fluxos críticos. Build falha se coverage cair abaixo de threshold.

**Exceção:** nenhuma. Documentação também tem "teste" (lint de markdown).

---

### Regra 3: Nenhum merge sem aprovação Multi-Agent + Humana

Pull Request só pode ser mergeado após os 5 agentes revisarem e o humano (Caetano) aprovar explicitamente.

**Protege contra:** merge apressado de código ruim, bypass de segurança, validação superficial por cansaço.

**Aplicação:** PR aberto → 5 agentes em paralelo. Cada um gera relatório. Humano recebe consolidado e decide.

**Exceção:** breach response (ver seção de exceções).

---

### Regra 4: Nenhum deploy sem Deployment Guardian verde

Deploy para produção (main) só ocorre se Deployment Guardian aprovar tecnicamente.

**Protege contra:** deploy com env vars faltando, deploy quebrando produção, deploy acidental por push errado.

**Aplicação:** Guardian valida checklist pre-deploy (env vars, migrations, dependencies, feature flags, rollback plan). Se reprovar, deploy bloqueado até correção.

**Exceção:** nenhuma. Se Guardian reprova, conserta primeiro.

---

### Regra 5: Secrets nunca em código

Nenhuma chave, token, senha, credencial ou identificador sensível aparece em código commitado.

**Protege contra:** vazamento de secrets em commits, histórico de Git contaminado (irreversível), comprometimento de serviços externos.

**Aplicação:** todas as credenciais em env vars configuradas no Vercel dashboard. `.env` local nunca commitado. `.env.example` apenas com placeholders.

**Exceção:** nenhuma.

---

### Regra 6: Mudanças destrutivas exigem approval explícito

Deletar arquivos, colunas de banco, dados de usuário, ou qualquer mudança irreversível requer "sim" explícito do humano, por extenso.

**Protege contra:** LLM deletando algo importante achando que está certo, perda de dados permanente, rollback impossível.

**Aplicação:** toda operação destrutiva pausa antes de executar e pede confirmação explícita. "Destrutivo" = sem possibilidade de desfazer.

**Exceção:** nenhuma.

---

### Regra 7: Main branch é sagrada

Main branch só recebe código via Pull Request mergeado. Ninguém committa direto. Ninguém faz push --force.

**Protege contra:** quebra de produção sem review, histórico de Git bagunçado, rollback caótico.

**Aplicação:** branch protection rules no GitHub. Todos os fluxos passam por PR. Force push bloqueado.

**Exceção:** nenhuma.

---

## Exceções Formalizadas

### Exceção Tipo 1: Hotfix com Spec Reduzido

**Quando aplica:** bug crítico em produção que afeta usuários ativamente.

**O que muda:**
- Spec reduzido (5-10 linhas ao invés de spec completo)
- Review com 3 agentes ao invés de 5 (Code Reviewer, Security Auditor, Deployment Guardian)
- Merge acelerado permitido

**O que NÃO muda:**
- Teste que reproduz o bug ainda é obrigatório
- Humano ainda aprova
- Guardian ainda valida deploy

**Obrigação pós-hotfix:** post-mortem em 48h (ver próxima seção).

---

### Exceção Tipo 2: Breach Response

**Quando aplica:** incidente ativo de segurança (vazamento, invasão, comprometimento).

**O que muda:**
- Merge direto em main permitido (sem PR)
- Review imediato só com Security Auditor
- Deploy emergencial sem Guardian completo

**O que NÃO muda:**
- Humano aprova cada passo
- Tudo documentado em tempo real

**Obrigação pós-breach:** post-mortem em 24h + ações corretivas em 7 dias.

---

## Post-Mortem (Obrigatório Após Exceções)

Todo uso de exceção exige post-mortem escrito em `docs/reports/post-mortems/YYYY-MM-DD-[nome].md`.

**Estrutura mínima:**
- Resumo (1 parágrafo)
- Timeline (o que aconteceu quando)
- Causa raiz (técnica e estrutural)
- Impacto (quantitativo quando possível)
- O que foi bem
- O que foi mal
- Lições aprendidas + ações corretivas
- Follow-up (data limite e responsável)

**Filosofia:** blameless (culpa no sistema, não na pessoa).

**Propósito:** transformar incidente em aprendizado sistêmico.

---

## Evolução Destas Regras

Estas regras são versionadas. Alterações requerem:
1. Discussão documentada (motivação + tradeoffs)
2. Aprovação explícita do humano principal (Caetano)
3. Commit dedicado com mensagem clara
4. Atualização de data de versão

Revisão recomendada: anual.

---

**Versão:** 1.0
**Data:** 2026-04-18
**Autor:** Caetano Vizel + Claude (session-based design)
