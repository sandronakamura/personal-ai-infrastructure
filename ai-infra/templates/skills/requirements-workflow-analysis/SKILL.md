---
name: requirements-workflow-analysis
description: Levantar requisitos e analisar processos com atores, regras de negócio, estados, aprovações e exceções para produzir critérios de aceite rastreáveis.
---

# Requirements and workflow analysis

- Delimite problema, resultado esperado e fronteiras do processo. Separe requisito confirmado, comportamento observado, hipótese e decisão pendente; não transforme implementação atual em requisito automaticamente.
- Identifique atores, responsabilidades, permissões e quem solicita, aprova, executa e audita. Verifique segregação de funções quando relevante; visibilidade de uma ação não prova autorização.
- Modele estado de origem, evento, guarda, responsável, efeito persistido e destino. Inclua cancelamento, repetição, timeout, concorrência, falha parcial e retomada conforme o fluxo real.
- Explicite aprovações e exceções: evidência requerida, validade, revogação, escalonamento e responsável pela decisão. Automação não deve presumir decisão humana ausente.
- Separe requisitos funcionais de não funcionais mensuráveis, como latência, volume, disponibilidade, acessibilidade, auditoria e retenção; confirme metas antes de inventar números.
- Produza critérios de aceite observáveis, incluindo caminhos negativos e limites. Use Dado/Quando/Então se ajudar e conecte cada critério à regra e ao ator.
- Mantenha rastreabilidade entre necessidade, regra, transição, componente e teste. Pergunte somente o que bloqueia decisões; avance nas partes independentes e registre lacunas sem inventar respostas.
- Entregue o modelo mínimo útil para a tarefa: atores, regras/transições alteradas, exceções, critérios e dúvidas com impacto. A análise não concede autorização de execução.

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
