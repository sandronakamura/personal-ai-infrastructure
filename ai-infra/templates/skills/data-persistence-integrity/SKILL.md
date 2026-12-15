---
name: data-persistence-integrity
description: Analisar ou alterar modelagem, transações, migrations e persistência quando integridade, concorrência, consistência dual ou recuperação estiverem em risco.
---

# Data persistence integrity

- Mapeie fonte de verdade, entidades, chaves, nulabilidade, unicidade e integridade referencial. Confirme invariantes no esquema e nos caminhos reais de leitura/escrita.
- Delimite transações e isolamento pela unidade de negócio. Evite chamadas remotas dentro de locks/transações longas; avalie ordem de locks, lost updates e concorrência entre processos.
- Para deadlocks, retente a transação inteira apenas quando seguro, com limite e backoff. Diferencie erro recuperável de violação de regra; rollback e logs devem preservar evidência sem dados sensíveis.
- Defina idempotência de gravação por chave de negócio, constraint ou controle equivalente. Um check seguido de insert sem proteção concorrente não prova unicidade.
- Em persistência dual, explicite ordem de escrita, fallback de leitura, falhas parciais e divergência. Não prometa atomicidade distribuída; considere outbox ou reconciliação apenas quando o problema justificar, definindo como detectar e reparar diferenças.
- Planeje migrations com compatibilidade entre versões, transformação, verificação de integridade, recuperação e critérios de interrupção. Inspeção de scripts não autoriza executá-los em bancos compartilhados.
- Para backup, defina escopo consistente, RPO/RTO, retenção e restauração verificável. Arquivo copiado ou checksum isolado não prova recuperação lógica nem integridade referencial.
- Valide invariantes com fixtures sintéticas: duplicata, rollback, conflito concorrente, falha de um destino e restauração. Entregue riscos, estratégia de recuperação e evidências; não leia dados reais para preencher lacunas.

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
