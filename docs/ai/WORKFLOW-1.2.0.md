# Personal AI Infrastructure 1.2.0

Na limpeza final, as evidências locais foram arquivadas com nomes, conteúdo e
SHA-256 preservados em
`%LOCALAPPDATA%\PersonalAIInfrastructure\audit\1.2.0\final-release-*\.ai-audit\`.
As referências históricas a `.ai-audit/` abaixo apontam para esse arquivo externo;
não são pré-requisitos do runtime ou arquivos da distribuição. O relatório final,
inventário e allowlist ficam na pasta `final-release-*` correspondente.
O gerenciador permanece restrito a diretórios locais, com ou sem Git. O OMNI
mantém seus agentes no próprio Git; não utiliza o gerenciador sobre SMB.

## Escopo e auditoria inicial

Implementação autorizada em 2026-12-14, na branch
`feature/agent-workflow-1-2-0`, criada de `origin/main` atualizado,
`36338ad894f63c6ab8602888d7e9282d1bd3f729`. A árvore inicial estava limpa.
Identidade, raiz Git, branch, ausência de redirecionamento Git e estado foram
conferidos antes das edições. Nenhum commit, push, PR ou merge é autorizado.

Referência histórica somente leitura em projeto consumidor; a identificação
da revisão permanece apenas nas evidências locais arquivadas. O fetch atualizou
referências, sem alterar sua working tree. Consultados `docs/ai/AGENT-TEAM-POLICY.md`,
os relatórios `WORKFLOW-1.1.{1,2,3}-VALIDATION.md` quando pertinentes,
`scripts/ai/workspace_preflight.py` e `ai-skills/universal/`.
Nenhuma política ou configuração global foi alterada.

| Requisito comparado com OMNI | Estado inicial | Tratamento 1.2.0 |
|---|---|---|
| Sete especialistas por plataforma | Já implementado | Preservar os 14 contratos nativos |
| Seleção automática e delegação real | Precisa de atualização | Seleção já existente; exigir início nativo confirmado, sem simulação, e declarar indisponibilidade |
| Revisores sem escrita; implementadores no escopo | Já implementado | Preservar limites e permissões herdadas |
| Não exigir read-only/never universal | Já implementado | Regressão contra contratos conflitantes |
| Duas fases e aprovação humana | Precisa de atualização | Aprovação explícita já fornecida dispensa repetição |
| Exclusividade por arquivo e revisão independente | Já implementado | Preservar integração antes da revisão |
| Herança de modelos | Já implementado | Sem modelo ou esforço fixado |
| Identidade Tech Lead e sete estados visíveis | Ausente | Identidade inicial, eventos e tabela final |
| Contribuições reais antes da aprovação | Precisa de atualização | Exigir evidências de participantes efetivos |
| Entradas nativas AGENTS.md/CLAUDE.md | Precisa de atualização | Preservar pontes dos consumidores e acrescentar entradas desta distribuição |
| Preflight diário universal | Ausente | Verificações por mecanismos disponíveis, sem script obrigatório |
| Preflight Python Git/feature fixo do OMNI | Específico do OMNI e não aplicável | Não copiar requisito Git nem branch feature universal |
| Git, sem Git, identidade, alterações e escopo | Ausente | Verificações explícitas e bloqueio seguro de identidade incerta |
| Mapeado/UNC diário | Precisa de atualização | Identidade confiável e autorização; sem presumir equivalência de aliases |
| Gerenciador administrativo local Windows | Já implementado | Preservar rejeição de UNC/mapeado e adaptador nativo |
| Cinco Skills universais | Ausente na distribuição | Novo componente `universal-skills`, sem overlays OMNI |
| Propriedade, hashes, conflitos e recuperação | Já implementado | Estender allowlist fixa aos dez destinos de Skills |
| Instalação 1.1.0 e atualização idempotente | Precisa de atualização | Preservar seleção e pontes; Skills adicionadas por escolha explícita |
| Regras IAM, servidores, U:, banco e overlays OMNI | Específico do OMNI e não aplicável | Excluir da distribuição universal |
| Extensões VS Code | Precisa de validação real | Preservar formatos; testes estáticos não comprovam execução nas extensões |

## Contrato de desenvolvimento desta distribuição

O contrato normativo para agentes e Tech Leads está no template compartilhado
`ai-infra/templates/instructions/AGENTS.md`; o template Claude contém somente
os ajustes próprios dessa plataforma. Esta documentação registra histórico,
evidências e procedimentos da distribuição. Não é carregada automaticamente
pelas extensões nem precisa ser lida integralmente por tarefa. Consulte apenas
os trechos necessários para alterações da distribuição ou dúvidas operacionais.

## Cost-aware orchestration

As regras de coordenação, contexto progressivo e Test Impact Analysis estão
unicamente no template compartilhado acima. Esta seção permanece como referência
para links, não como contrato paralelo. A política é comportamental: não há
enforcement pelo runtime nem medição de economia de tokens.

### Auditoria desta mudança

Escopo aprovado: entradas raiz AGENTS.md/CLAUDE.md, os dois templates de
instruções, README.md, este documento, nota atual de AI-PROJECT-MANAGER.md e
validate-ai-infra.py. As 29 alterações preexistentes foram inventariadas antes
da escrita; suas cópias, hashes e delta desta tarefa ficam separados em
`.ai-audit/cost-aware-20261214/`. Gerenciador, versão, 14 especialistas e cinco
Skills não recebem novas mudanças. Nenhum stage, commit ou push é autorizado.

Os quatro logs `workflow120-final-batch-*.log` anteriores estão incompletos,
sem resumo final ou exit code. Seu inventário corresponde aos 78 métodos
anteriores e ao hash do validador antes desta mudança, mas os logs não comprovam
aprovação integral nem execução atualmente ativa. A indicação histórica de
validação "em execução" abaixo fica corrigida por esta constatação, preservando
os registros anteriores. Nova validação: TemplateTests, regressão completa uma
vez após integração e revisão final independente de QA, com novas evidências.

## Distribuição, atualização e limites

Há onze componentes: dois Tech Leads, sete especialistas,
`shared-instructions` e `universal-skills`. A primeira instalação padrão inclui
todos; instalações existentes preservam sua seleção. Skills são publicadas
localmente em `.agents/skills/<nome>/SKILL.md` para Codex e
`.claude/skills/<nome>/SKILL.md` para Claude, conforme o Tech Lead selecionado.
Os cinco nomes são `integration-reliability`, `data-persistence-integrity`,
`requirements-workflow-analysis`, `testing-strategy` e
`operations-release-safety`. Seleção é progressiva por pertinência.

O gerenciador não instala Skills no perfil pessoal. Nome preexistente sem
propriedade registrada bloqueia a operação, inclusive com conteúdo idêntico.
Edição/ausência de arquivo gerenciado bloqueia update antes de qualquer escrita;
reconciliação é manual e revisada. Desativação preserva arquivos e é lógica.
Os mesmos snapshots, hashes, locks, journal e rollback cobrem as Skills.
As pontes AGENTS.md/CLAUDE.md previamente revisadas são preservadas byte a byte.

O preflight diário e o instalador são mecanismos distintos. O instalador segue
restrito a volumes locais Windows suportados; não gerencia UNC nem unidades
mapeadas. Um projeto sem Git pode ser instalado e utilizado normalmente.
Nenhum caminho de PalavraDoSenhor foi acessado ou presumido.

## Atualizar PalavraDoSenhor de 1.1.0 para 1.2.0

Estes são comandos para execução futura autorizada. Informe o caminho absoluto
real; o procedimento não descobre nem acessa projetos nesta entrega.

```powershell
$distribution = Read-Host 'Caminho absoluto do checkout Personal AI Infrastructure 1.2.0'
if ([string]::IsNullOrWhiteSpace($distribution)) { throw 'Checkout obrigatório.' }
$manager = Join-Path $distribution 'scripts/ai/ai-infra.ps1'
if (-not (Test-Path -LiteralPath $manager -PathType Leaf)) { throw 'Gerenciador não encontrado no checkout informado.' }
$project = Read-Host 'Caminho absoluto real e autorizado do PalavraDoSenhor'
if ([string]::IsNullOrWhiteSpace($project)) { throw 'Caminho obrigatório.' }
& $manager status -ProjectPath $project
# Doctor pode retornar 1 por versão antiga; revisar o diagnóstico.
& $manager doctor -ProjectPath $project
& $manager update -ProjectPath $project -Apply -WhatIf
# Após revisar os diffs; qualquer divergência exige reconciliação manual.
& $manager update -ProjectPath $project -Apply
if ($LASTEXITCODE -ne 0) { throw 'Atualização bloqueada; revisar diagnóstico.' }
& $manager doctor -ProjectPath $project

# Opcional: incluir as cinco Skills mantendo a seleção existente.
# Enable reativa: não aplicar a instalação desativada sem essa autorização.
$manifest = Get-Content -Raw -LiteralPath (Join-Path $project '.ai-infra/project.json') | ConvertFrom-Json
if (-not $manifest.enabled) { throw 'Reativação exige intenção e autorização explícitas.' }
$selection = @($manifest.components + @('universal-skills') | Sort-Object -Unique)
& $manager enable -ProjectPath $project -Components $selection -Apply -WhatIf
# Revisar o plano antes da próxima linha.
& $manager enable -ProjectPath $project -Components $selection -Apply
if ($LASTEXITCODE -ne 0) { throw 'Inclusão bloqueada; revisar diagnóstico.' }
& $manager doctor -ProjectPath $project
```

Reabra sessões Codex/Claude Code e verifique descoberta, contexto e ferramentas
efetivos antes de delegar. O update preserva enabled e seleção; enable representa
a seleção completa e reativa. Não há reinstalação completa ou adoção silenciosa
de personalizações. Conflitos não possuem `-Force`.

## Evidências da entrega

Arquivos da entrega: 29, sendo os 14 contratos de especialistas, dois templates
de instruções, cinco templates de Skills, versão, gerenciador, validador,
README, guia histórico, este relatório e duas entradas nativas raiz.
Nenhum arquivo de aplicação ou projeto consumidor foi alterado. O adaptador
C# embutido permanece idêntico ao anterior após normalização CRLF/LF, SHA-256
`9219011439518b3a278e737f9f80c065e6c49d8f9e5051374d76142ee4e5ff0c`.

| Verificação | Resultado observado |
|---|---|
| Inventário AST contra a base 1.1.0 | 68 métodos anteriores preservados e dez novos, total 78; sem omissões/duplicatas |
| `python -B scripts/ai/validate-ai-infra.py TemplateTests` | Dez aprovados, exit 0; contratos declarativos |
| Instalador histórico 1.1.0 → 1.2.0 em fixture | Um teste aprovado, 60,763 s, exit 0 |
| Parser PowerShell, AST Python e sete TOMLs | Aprovados, exit 0 |
| UTF-8/whitespace dos 29 arquivos, incluindo novos | Aprovados, exit 0 |
| Corpos genéricos das cinco Skills contra a fonte OMNI | Idênticos; caudas contextuais excluídas e guardas locais acrescentados |
| Adaptador nativo normalizado, `.gitignore` e índice | Preservados; índice sem alterações |
| `git diff --check` | Aprovado, exit 0 |
| Primeira suíte integral de 78 métodos | 75 aprovados, dois skips e um método com duas subfalhas; 1729,954 s, exit 1 |
| Reprodução de interrupção múltipla | Os pontos 28/29 isolados passaram em 84,500 s; os oito pontos passaram em 301,613 s, sem alterações de código |
| Probe negativo do harness corrigido | Timeout forçado de 0,05 s continua falhando; filho encerrado/aguardado e script restaurado; exit 0 do probe |
| Quatro retestes dirigidos após corrigir o harness | Aprovados em dois lotes: oito checkpoints em 280,625 s; outros três métodos em 104,903 s; ambos exit 0 |
| Validação final após corrigir o harness | Planejada em quatro lotes com os 78 métodos; logs finais incompletos, conclusão não comprovada (ver auditoria cost-aware acima) |

O ensaio histórico usa o gerenciador, versão e templates reais da base
`36338ad894f63c6ab8602888d7e9282d1bd3f729`, extraídos por `git show` somente
para a distribuição descartável. Instala 1.1.0 com seus dez componentes e 18
arquivos, desativa e migra com o script atual. Confere WhatIf sem escrita,
identidade/seleção/estado preservados, pontes raiz intactas, inclusão explícita
das Skills para 28 arquivos e idempotência de bytes/mtime/atributos. Usa os
mesmos canários e isolamento de perfil da suíte; não executa modelos.

O traceback da primeira suíte localizou a falha do ponto 28 na espera de
prontidão da fixture: expiraram 30 s com o processo ainda ativo. O ponto 29
retornou 2 na sequência; o processo anterior ainda ativo e o script instrumentado
não restaurado explicam a possibilidade de cascata. Um `ResourceWarning`
também registrou filho não recolhido. As reproduções isoladas passaram sem mudar
o produto. A correção permanece no harness: espera limitada de prontidão,
restauração do script em `finally` e `kill` acompanhado de `wait` nas falhas e
limpezas. A espera de prontidão agora é limitada a 60 s para o plano completo
de 30 entradas. Timeout continua sendo falha, sem retry automático. QA revisou
o delta sem bloqueantes; o probe negativo confirmou falha/encerramento/espera e
restauração byte a byte na fixture. Os retestes dirigidos passaram, incluindo
os oito checkpoints. A validação final completa está em execução; a falha
inicial não foi apagada. A indicação de execução em curso é histórica; a auditoria
cost-aware encontrou logs finais incompletos, sem comprovar conclusão ou atividade
atual. Um alvo ausente antes fixado em `C:\` passou a ser
derivado da raiz da fixture, evitando qualquer possibilidade de instalação
nesse nome fora do ambiente descartável. Sua ausência foi confirmada antes
da execução original, e o teste corrigido passou no lote dirigido.

Revisões independentes estáticas de segurança e QA concluídas sem achados
bloqueantes. Segurança examinou allowlist, metadados, propriedade/hashes,
journal, guardas, permissões e preflight. QA confirmou inventário e cenários,
separação entre testes declarativos/sintéticos e limitações. Recomendou reforçar
a migração com o instalador histórico, atendido pelo ensaio acima, e corrigir
uma frase histórica do README, corrigida. Os revisores não editaram arquivos
nem executaram a suíte.

As delegações desta tarefa foram reais nas ferramentas da sessão, com papéis
atribuídos nos handoffs. Os identificadores abaixo são os nomes reais das threads;
não se afirma que o runtime as criou a partir dos TOMLs distribuídos ou que
Claude Code/ambas as extensões executaram esses agentes.

| Especialista | Responsabilidade | Status real | Contribuição |
|---|---|---|---|
| `application_implementer` | Application Implementer: gerenciador | Concluído | Componente de Skills, allowlist, metadados, planejamento e versão |
| `workflow_implementer` | Implementação dos contratos | Concluído | Transparência, preflight e cinco Skills universais |
| `test_engineer` | Testes | Em execução | Dez regressões novas, inventário e execução integral em fixtures |
| `security_reviewer` | Revisão independente de segurança | Concluído | Revisão estática sem bloqueantes; sem alterações |
| `qa_auditor` | Revisão independente de QA | Concluído | Cobertura, inventário e documentação; sem alterações |

O Tech Lead preparou a branch, consolidou a auditoria, escreveu a documentação
e as entradas raiz, integrou as entregas e executou o ensaio histórico e as
verificações de fonte. As threads de contratos, testes e segurança sofreram
erro de créditos, explicitamente informado, e depois retomaram o trabalho;
o período bloqueado não é contado como contribuição. Não houve mudança de modelo
ou permissões globais para retomar as threads.

Evidências locais ignoradas pelo Git: `.ai-audit/workflow120-test-inventory.json`,
`workflow120-suite.log`, `workflow120-source-checks.json`,
`historical-110-migration.json` e os scripts locais `probe-historical-110.py`
e `check-workflow120.py`. O JSON do ensaio contém hashes dos blobs históricos,
operações e saídas. O verificador registra hashes dos arquivos e fontes das
Skills. A fonte distribuída não recebe hooks ou dependências desses scripts.

Testes declarativos verificam contratos, sem provar obediência futura dos modelos.
Fixtures sintéticas verificam comportamento do gerenciador, sem provar SMB real,
execução nas extensões, isolamento técnico dos revisores Codex ou durabilidade
em queda de energia. Nenhum desses limites pode ser promovido a aprovação por
parsing, mocks, skips ou existência de arquivos.

Validação pendente em sessões novas de cada extensão: carregamento das entradas
e dos sete especialistas, identificação inicial, seleção/início reais,
contribuições antes da proposta, bloqueio da implementação sem aprovação,
autonomia após aprovação, propriedade exclusiva, revisão independente e seleção
progressiva das Skills. Confirmar também modelo herdado e ferramentas efetivas
de cada papel. Esta etapa exige ambiente sintético e autorização próprios;
nenhuma configuração pessoal ou projeto consumidor foi usado para simulá-la.
