---
name: operations-release-safety
description: Avaliar segurança operacional quando uma mudança exigir planejar release, deploy, rollback, recuperação ou critérios de go/no-go entre ambientes.
---

# Operations release safety

- Avalie impactos operacionais antes de propor mudanças: ambiente autorizado, artefato/revisão, dependências, configuração, dados, integrações, serviços/workers, responsáveis e janela. Diferencie desenvolvimento, homologação e produção; nunca presuma que homologação ou produção sejam descartáveis.
- Planeje a estratégia de release conforme a topologia comprovada: promoção do mesmo artefato, compatibilidade entre versões coexistentes, rollout gradual quando suportado, validação e interrupção. Não invente blue/green, canary, alta disponibilidade ou automação ausentes.
- Nunca execute deploy ou rollback sem aprovação explícita para a operação e o ambiente. Nunca execute migrations sem autorização explícita; nunca reinicie, pare ou inicie serviços/workers sem autorização. Nunca altere configurações de produção por iniciativa própria. Uma recomendação ou inspeção não concede permissão de execução.
- Preserve dados e configurações locais. Compare somente referências autorizadas, documente nomes e finalidade das variáveis sem expor valores secretos. Planeje validação de configuração, precedência, rotação e compatibilidade; não substitua arquivos locais por exemplos nem copie segredos entre ambientes.
- Diferencie health/liveness (processo responde), readiness (pode atender tráfego com dependências essenciais) e disponibilidade (jornadas atendidas ao longo do tempo). Defina probes limitadas, sem mutações ou dados sensíveis; um HTTP 200, login ou diagnóstico de integração isolado não prova os três.
- Avalie startup, drain e shutdown, filas, trabalhos em andamento, timeouts e recuperação de workers. Antes de multiplicar processos, confirme locks, liderança/agendamento, idempotência e limites externos; reiniciar pode duplicar ações ou interromper trabalho parcialmente concluído.
- Para migrations, planeje ordem, locks/duração, compatibilidade aplicação/esquema, backfills e integridade. Prefira expansão e contração quando necessário; DDL pode não ser transacional. Retornar o código anterior não desfaz dados, esquema ou efeitos externos.
- Prepare rollback e recuperação com revisão anterior, dependências e configuração compatíveis, gatilhos, responsável e verificação posterior. Se reversão de dados for insegura, explicite alternativa de correção adiante ou restauração e suas perdas; não prometa rollback automático sem evidência.
- Defina backups consistentes, escopo, retenção e metas RPO/RTO acordadas. Exija evidência de restauração em ambiente isolado antes de depender do backup; existência de arquivo não comprova recuperação. Não leia nem copie backups ou dados reais para preencher lacunas.
- Planeje observabilidade de release: revisão, correlação, erros, latência, volume, saturação, filas e falhas de workers, com alertas e responsáveis. Preserve logs e rastreabilidade da mudança sem tokens, payloads protegidos ou PII; diferencie auditoria de negócio e logs operacionais.
- Estabeleça go/no-go antes da execução: aceite e regressões pertinentes, compatibilidade, autorização, recuperação viável e sinais operacionais com limites acordados. Desconhecidos críticos bloqueiam promoção. Após execução autorizada, observar a janela acordada, registrar evidências e decidir continuar, interromper ou recuperar; não repetir operações de resultado desconhecido cegamente.
- Entregue plano revisável com evidências de código/documentação, hipóteses, riscos, etapas autorizadas e pendências. A Skill orienta decisões e não amplia permissões nem autoriza acesso a outros ambientes.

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
