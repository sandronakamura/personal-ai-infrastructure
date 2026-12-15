---
name: testing-strategy
description: Definir estratégia de testes e regressões baseada em risco quando uma mudança exigir escolher níveis de teste, isolamento e critérios de aprovação.
---

# Testing strategy

- Antes de propor novos testes, identifique suítes, frameworks, fixtures, comandos e CI existentes no projeto. Confirme comandos em arquivos e documentação locais; não invente comandos nem suponha que descoberta global seja segura. Inspecione efeitos de imports, configuração, rede e persistência antes de executar.
- Relacione comportamento alterado, probabilidade e impacto de falha a cenários observáveis. Priorize perda de dados, autorização, efeitos externos e fluxos críticos; registre riscos residuais e selecione regressões nos consumidores do contrato alterado.
- Use a pirâmide de testes como orientação: unitários para regras e limites, integração para fronteiras reais, contrato para formatos/status/compatibilidade e ponta a ponta para jornadas críticas. Escolha o nível mais barato que revele a falha; mocks e navegador com APIs simuladas não comprovam integração real completa.
- Reutilize fixtures e factories para dados sintéticos mínimos e explícitos. Use stubs para respostas controladas, mocks para interações relevantes e fakes para comportamento com estado; mantenha-os coerentes com o contrato real. Isole arquivos em temporários, ambiente, relógio, aleatoriedade, banco e rede; restaure patches e recursos mesmo em falha.
- Cubra caminhos positivos, negativos e limites: entrada inválida, ausência de dados, autenticação ausente/expirada e autorização por ator, recurso e ação. Verifique que a negação impede leitura, escrita e efeitos externos, além de retornar o status correto.
- Simule falhas externas: rejeição definitiva, indisponibilidade, timeout antes/depois de uma escrita, respostas inválidas, 429 e recuperação. Verifique orçamento total, retries limitados e somente seguros, backoff e rate limits com relógio controlado, sem sleeps longos ou chamadas reais.
- Para concorrência e idempotência, teste duplicatas, interleavings, chaves repetidas com payload divergente e retomada após falha. Fakes em memória não provam locks, constraints ou isolamento do banco: se essa garantia for necessária, proponha integração isolada e autorizada, sem usar dados compartilhados.
- Ao corrigir regressão, prefira um cenário que falhe pelo defeito e passe pela correção, com asserções de comportamento. Investigue flaky tests por ordem, estado global, relógio e concorrência; registre seed e condições. Não masque instabilidade com retries ilimitados; quarentena precisa de responsável e critério de retorno.
- Avalie cobertura de regras, ramos relevantes e falhas, força das asserções e capacidade de detectar regressões. Cobertura percentual nunca é o único indicador de qualidade; não imponha meta arbitrária nem testes que apenas espelhem implementação.
- Integre verificações determinísticas e proporcionais à CI existente; separe testes rápidos de integrações opt-in e jornadas mais caras. Proteja segredos e artefatos, explicite dependências e bloqueios. Ausência de CI deve ser reportada, sem afirmar que validação local é um gate automatizado.
- Defina aprovação por critérios de aceite e riscos cobertos, regressões pertinentes aprovadas e ausência de falhas críticas abertas. Entregue comandos exatos executados, exit codes, resultados, skips, evidências sintéticas e limitações; teste não executado ou skip não é aprovado. Não execute testes com efeitos externos sem autorização específica.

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
