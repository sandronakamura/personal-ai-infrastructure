---
name: integration-reliability
description: Projetar ou revisar integrações REST, APIs e webhooks quando houver autenticação, retries, idempotência, limites de tráfego ou falhas parciais.
---

# Integration reliability

- Identifique contrato, origem de confiança, autenticação, permissões, paginação e efeitos de cada operação. Reutilize clientes existentes; não registre tokens ou payloads sensíveis.
- Defina timeout de conexão/leitura e orçamento total da operação, inclusive polling. Diferencie rejeição definitiva, indisponibilidade transitória e resultado desconhecido após timeout.
- Retente somente falhas transitórias e operações comprovadamente seguras para repetição. Use limite de tentativas/tempo, backoff exponencial com jitter e `Retry-After` quando aplicável; evite retries sobrepostos em cliente, fila e worker.
- Para escritas, preserve a mesma chave de idempotência por operação lógica e valide escopo, payload, expiração e concorrência. Em webhooks, verifique assinatura e janela temporal conforme o provedor, deduplique eventos e trate reordenação.
- Respeite rate limits e concorrência por provedor/tenant. Avalie circuit breaker apenas se necessário: limiar, janela, recuperação e probe devem ser explícitos, sem ocultar falhas permanentes.
- Modele falhas parciais, compensações e reconciliação antes de prometer sucesso. Não repita uma escrita de resultado desconhecido sem consultar o estado remoto ou provar idempotência.
- Instrumente correlação, latência, tentativas, throttling e pendências sem dados protegidos. Valide com respostas sintéticas: timeout após escrita, duplicata, 401, 429, 5xx e recuperação.
- Entregue contrato, decisão de retry, estados de falha e evidências; diferencie capacidades encontradas de melhorias propostas. A Skill não autoriza operações externas.

## Project-local activation

Before applying this project-local Skill, read .ai-infra/project.json from the
current authorized project root. Missing, invalid or disabled means inactive.
Require universal-skills and the current tool component (tech-lead-codex or
tech-lead-claude); never infer activation from files or the personal registry.
When inactive, do not apply this distributed copy. This is a behavioral guard,
not technical isolation or unloading. Select this Skill only when pertinent to
the task; do not preload every Skill. Respect local instructions, approved
scope, effective permissions and the shared two-phase workflow. This Skill
grants no additional authorization. Do not import another project context.
