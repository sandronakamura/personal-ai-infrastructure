# AI Project Manager

**Versão atual: 1.2.0.** Consulte a [auditoria, contrato e atualização
1.1.0 → 1.2.0](WORKFLOW-1.2.0.md), com comandos para PalavraDoSenhor e limites
de validação. Auditorias e seções 1.0.0/1.1.0 abaixo são registros históricos.

O contrato operacional atual tem uma única fonte: o template compartilhado
de instruções. Este guia reúne arquitetura e histórico; consulte-o somente para
questões de instalação, integridade, recuperação ou limites. Ele não é carregado
automaticamente pelas extensões. As evidências da tentativa anterior foram
preservadas na pasta arquivada `.ai-audit/cost-aware-20261214/`; seus logs incompletos não comprovam a
conclusão da execução. Não há medição de economia de tokens.

As evidências locais foram retiradas do checkout e arquivadas com SHA-256
conferido em `%LOCALAPPDATA%\PersonalAIInfrastructure\audit\1.2.0\final-release-*\.ai-audit\`.
Referências históricas a `.ai-audit/` neste guia são relativas a esse arquivo
externo e não são dependências de instalação ou execução.

Gerenciador pessoal opt-in para Windows PowerShell 5.1 Desktop/.NET Framework.
PowerShell 7 é recusado nesta versão; seu adaptador nativo não foi validado.
O adaptador pode ser reutilizado na mesma sessão somente se seu hash de fonte
coincidir. Após mudar o código do adaptador, abra outra sessão PowerShell.
Biblioteca universal
sem dependência da aplicação OMNI, linguagem ou framework. Não inicia modelos,
aplicações, serviços ou operações externas. Não depende de Python para uso;
Python 3.11+ é necessário apenas para a suíte de testes.

## Arquitetura e arquivos

```text
ai-infra/
  version.txt
  templates/
    codex/agents/        sete TOMLs universais
    claude/agents/       sete agentes Markdown universais
    skills/             cinco Skills locais universais
    instructions/
      AGENTS.md          política compartilhada e Tech Lead
      CLAUDE.md          entrada do Tech Lead Claude
scripts/ai/
  ai-infra.ps1           gerenciador independente
  validate-ai-infra.py   testes offline com fixtures descartáveis
```

O script resolve a biblioteca relativamente à própria localização. Para usá-lo
fora deste checkout, mantenha essa estrutura em uma distribuição separada.
Ele não importa código da aplicação nem usa os especialistas específicos OMNI.
A migração 1.0.0 preservou as definições originais. A evolução 1.1.0 atualiza
agentes e instruções. A versão 1.2.0 acrescenta `universal-skills` para
distribuição local; Skills pessoais permanecem independentes e intactas.

Em um projeto ativado, instala por padrão:

```text
.codex/agents/{codebase-explorer,security-reviewer,qa-auditor,ui-ux-designer,application-implementer,frontend-implementer,test-engineer}.toml
.claude/agents/{codebase-explorer,security-reviewer,qa-auditor,ui-ux-designer,application-implementer,frontend-implementer,test-engineer}.md
.agents/skills/<nome>/SKILL.md    cinco Skills, quando universal-skills + Codex
.claude/skills/<nome>/SKILL.md    cinco Skills, quando universal-skills + Claude
.ai-infra/instructions/{AGENTS,CLAUDE}.md
.ai-infra/project.json
AGENTS.md                 bloco de integração acrescentado
CLAUDE.md                 bloco de integração acrescentado
```

O manifesto é a fonte de ativação local: schema, identificador, enabled,
versão, componentes, caminhos relativos/hashes SHA-256 e atualização em UTC.
Agentes e instruções consultam esse manifesto; o registro pessoal não concede
ativação nem substitui instruções locais. Não há agente adicional Tech Lead:
a conversa principal de cada ferramenta assume a função quando selecionada.

O registro `%USERPROFILE%\.ai-infra\projects.json` mantém apenas metadados:
caminho, identificador, estado, versão, componentes, hashes/caminhos gerenciados
e data da última atualização. O schemaVersion pertence ao envelope do registro.
Não armazena conteúdo, credenciais ou dados dos projetos. `list` lê somente esse
registro, sem visitar os caminhos cadastrados. Projetos não cadastrados não são
descobertos automaticamente. Não existe varredura de diretórios pessoais.

## Comandos

Execute no PowerShell, ajustando a localização do script. Exemplos para projetos
fictícios; estes comandos não foram executados em projetos reais nesta entrega:

```powershell
$manager = 'C:\DistribuicaoIA\scripts\ai\ai-infra.ps1'
& $manager list
& $manager status -ProjectPath 'C:\Projetos\ExemploA'
& $manager enable -ProjectPath 'C:\Projetos\ExemploA' -WhatIf
& $manager enable -ProjectPath 'C:\Projetos\ExemploA' -Apply
& $manager doctor -ProjectPath 'C:\Projetos\ExemploA'
& $manager update -ProjectPath 'C:\Projetos\ExemploA' -WhatIf
& $manager update -ProjectPath 'C:\Projetos\ExemploA' -Apply
& $manager disable -ProjectPath 'C:\Projetos\ExemploA' -WhatIf
& $manager disable -ProjectPath 'C:\Projetos\ExemploA' -Apply
```

| Operação | Resultado |
|---|---|
| `list` | Lista projetos do registro pessoal; somente leitura |
| `status` | Exibe manifesto e divergências de hashes; somente leitura |
| `doctor` | Diagnostica manifesto, registro, journal, arquivos e versão; somente leitura por padrão; `-Recover -Apply` restaura uma transação interrompida |
| `enable` | Planeja instalação ou reativação; `-Apply` efetiva |
| `disable` | Planeja enabled=false e sincronização do registro; `-Apply` efetiva |
| `update` | Compara versão e conteúdo, exibe diff e atualiza somente arquivos gerenciados sem divergências; mantém enabled atual |

Sem operação, o padrão é `status`. O caminho do projeto é obrigatório, exceto
para `list`; não seleciona o diretório atual silenciosamente. Sem `-Apply`,
nenhuma operação escreve nos projetos, registro ou journal. `-Apply -WhatIf` também
não escreve nesses destinos, inclusive com templates alterados ou recuperação pendente. Não há instalação
implícita, alias global, alteração de PATH ou agendamento.

Códigos de saída: **0** conferência/operação concluída; **1** projeto não
gerenciado ou diagnóstico pendente/divergente; **2** bloqueio/erro. Uma proposta
válida de alteração sem `-Apply` retorna 0 mesmo havendo escritas planejadas.

### Escolher componentes e projetos

```powershell
# ExemploA: somente Codex Tech Lead, Code Explorer e instruções compartilhadas.
$components = @('tech-lead-codex', 'codebase-explorer', 'shared-instructions')
& $manager enable -ProjectPath 'C:\Projetos\ExemploA' -Components $components
# Depois de revisar o plano:
& $manager enable -ProjectPath 'C:\Projetos\ExemploA' -Components $components -Apply

# ExemploB: somente Claude Tech Lead e QA.
& $manager enable -ProjectPath 'C:\Projetos\ExemploB' `
  -Components @('tech-lead-claude', 'qa-auditor') -WhatIf
```

Componentes aceitos: `tech-lead-codex`, `tech-lead-claude`, `codebase-explorer`,
`security-reviewer`, `qa-auditor`, `ui-ux-designer`, `application-implementer`,
`frontend-implementer`, `test-engineer`, `shared-instructions`, `universal-skills`.
Sem `-Components`, a primeira ativação seleciona os onze componentes; instalações existentes
preservam a seleção. `-Components` só é aceito por `enable` e representa a seleção
completa desejada. Desmarcar componentes preserva seus arquivos e hashes; seus
guardas consultam a seleção atual. Especialistas são instalados somente para
ferramentas selecionadas. Um especialista sem Tech Lead selecionado permanece
inativo. Os dois documentos de controle e as integrações básicas são sempre
preparados para permitir a consulta ao manifesto, independentemente da seleção.

### Instruções locais existentes

`enable` mostra o diff antes da escrita. Um AGENTS.md ou CLAUDE.md preexistente
recebe apenas um bloco delimitado no final; seus bytes anteriores são preservados
como prefixo, inclusive BOM e quebras de linha. Nenhuma seção local é substituída.
Para aplicar essa integração, revise a proposta e use explicitamente:

```powershell
& $manager enable -ProjectPath 'C:\Projetos\ExemploA'
& $manager enable -ProjectPath 'C:\Projetos\ExemploA' -Apply -ReviewInstructions
```

`-ReviewInstructions` registra a decisão do operador; não é aprovação de um
revisor independente nem confirmação criptográfica de um plano salvo.
Codificações incompatíveis com UTF-8 são bloqueadas, sem conversão automática.
Marcadores anteriores sem manifesto válido e nomes de agentes já ocupados
bloqueiam a operação inteira. Arquivos existentes não são adotados automaticamente,
mesmo quando idênticos ao template.

Os Tech Leads devem ler o contexto local e suas referências. As instruções
universais não incluem regras, caminhos ou overlays OMNI. Skills universais
instaladas no perfil continuam independentes e não são lidas nem alteradas.
O componente opcional `universal-skills` distribui cinco cópias locais com
propriedade registrada, hashes e recuperação, conforme os Tech Leads selecionados.
Elas são selecionadas progressivamente conforme pertinência. Instalações 1.1.0
precisam selecionar esse componente explicitamente para recebê-las.

## Atualização, personalizações e desativação

Os hashes representam os bytes instalados, não o template atual. `update`
primeiro confere todos os arquivos gerenciados; qualquer edição ou ausência
bloqueia a atualização inteira antes da escrita. Para agentes/documentos
universais divergentes, mostra o diff em relação ao template disponível.
Não existe `-Force` nem adoção automática. Personalizações locais, inclusive
edições posteriores nos documentos raiz, exigem reconciliação manual revisada.
Sem cópia-base do documento local, hashes não permitem fazer merge de três vias;
o gerenciador não inventa a versão original nem corrige hashes silenciosamente.

Arquivos gerenciados íntegros são comparados byte a byte por SHA-256 com os
templates; diferenças planejadas aparecem no diff. Os blocos raiz já revisados
são preservados em atualizações. Não existe migração automática de formato
desses blocos; mudança futura requer fluxo revisado específico.

`disable` altera somente manifesto e registro, inclusive quando há arquivos
divergentes. Nunca apaga agentes, instruções ou personalizações. Repetições
sem mudança preservam bytes e data de atualização. `update` não reativa um projeto
desabilitado; use `enable` para isso.

Desativação é **lógica**: arquivos continuam sujeitos à descoberta das ferramentas.
Os guardas solicitam que não sejam usados, mas não garantem obediência de um modelo
nem descarregam agentes de sessões abertas. Feche/reabra sessões e confirme o
manifesto antes de continuar. Uma operação de remoção física **não está exposta**
nesta versão; sua implementação futura deverá ser separada, com confirmação
específica e hashes, sem remover conteúdo personalizado.

## Segurança e limitações

- Somente caminhos Windows absolutos em volumes locais suportados; U:, UNC,
  caminhos de dispositivo, ADS, curingas, traversal e nomes ambíguos são rejeitados
  antes de acessar o projeto. Links, junctions e pais inválidos observados são
  bloqueados. Não cria links. A distribuição ativa e seus ascendentes/descendentes
  não podem ser alvos, protegendo o próprio checkout durante os testes.
  Drivers cujo nome de dispositivo não seja `HarddiskVolume` são recusados;
  não se garante suporte a RAM disks ou drivers de arquivos de terceiros.
- O registro precisa estar fora do projeto e ter o nome `.ai-infra/projects.json`.
  `-RegistryPath` permite um registro isolado, especialmente para testes. Nunca
  direcioná-lo a um perfil real durante testes; as fixtures fornecidas isolam ambos.
- Somente caminhos gerenciados de uma allowlist fixa são lidos no projeto. Não
  enumera seu conteúdo, .env, certificados, uploads, bancos, Git ou dados reais.
- Não altera configurações globais ou locais de permissões, não ativa features
  Codex, não instala MCPs, não chama CLIs dos modelos e não executa operações externas.
  Portanto a descoberta nativa depende da versão e configuração prévia da ferramenta.
- Os locks usam mutexes `Global\ai-infra-<SHA256>` da identidade física de volume
  e caminho, na ordem registro/projeto. Não alteram ACLs ou privilégios. Se o Windows
  negar criação/acesso ao mutex, a operação falha sem fallback para lock local.
  O namespace é compartilhado entre sessões, mas o teste real entre sessões
  Windows diferentes permanece pendente. Não se afirma exclusão entre usuários
  com ACLs diferentes nem entre registros pessoais independentes de instalações
  antigas. Instâncias desta versão com registros diferentes ainda disputam o lock
  físico do mesmo projeto.
- `QueryDosDevice` rejeita letras que não apontem diretamente para volumes locais:
  aliases SUBST e mapeamentos não são aceitos. `GetFinalPathNameByHandle` resolve
  nome canônico e identidade com GUID do volume; caixa e nomes curtos não geram
  instalações distintas. A proteção da distribuição usa essa identidade também.
  Diretórios ancestrais existentes são mantidos por handles sem compartilhamento
  de exclusão durante a operação, e reparse points observados são rejeitados.
  Leituras abrem o próprio arquivo com `FILE_FLAG_OPEN_REPARSE_POINT` e validam
  `FileAttributeTagInfo` nesse handle, sem seguir um link trocado entre o check
  de caminho e a abertura. O leitor não admite escritores durante o snapshot.
  Alteração de montagem de volumes por administradores, drivers ou processos
  hostis não está coberta por uma garantia comprovada.
  Os pins protegem ancestrais existentes; criação adversarial de componentes
  ausentes ainda não tem validação de corrida. Não se declara uma fronteira de
  segurança contra processos hostis que controlem a árvore ou o armazenamento.
- A publicação usa um snapshot único dos bytes validados, não uma releitura
  adotada como nova referência. Antes de mudar um destino existente, um handle
  exclusivo contra escritores/excluidores compara os bytes e renomeia aquele
  mesmo arquivo para backup. Um editor já escrevendo impede a abertura; uma
  edição concluída muda a comparação e bloqueia a publicação. Arquivos íntegros
  que não mudam e arquivos recém-publicados permanecem protegidos por handles
  até a publicação do manifesto e do registro.
- O arquivo novo é preparado com `CreateNew` e `Flush(true)` e publicado com
  `File.Move` sem substituição. Se alguém ocupar o nome entre a renomeação do
  original e a publicação, a operação falha e preserva tanto esse conteúdo quanto
  o backup. Existe um intervalo em que o nome pode estar ausente: não se promete
  replace indivisível, transação atômica entre arquivos ou leitura consistente por
  outra ferramenta durante uma atualização. O journal permite reconciliação.
- Backups retidos podem conter as instruções locais anteriores de AGENTS.md e
  CLAUDE.md. O `projects.json` continua apenas com metadados. Snapshots do journal
  ficam ao lado do registro e os arquivos originais renomeados ficam no próprio
  volume do destino. Nenhum backup é enviado externamente ou removido
  automaticamente. Proteja esses diretórios com as permissões locais existentes;
  a ferramenta não muda ACLs. Não há política automática de retenção nesta versão.
- Antes de renomear um original, o adaptador compara DACL, proprietário e grupo
  do arquivo preparado com os do destino. Se diferirem, bloqueia a substituição
  em vez de mudar permissões. Isso pode recusar arquivos com ACLs explícitas ou
  proprietários diferentes. Atributos do arquivo original são preservados no
  novo arquivo; a data de modificação do conteúdo atualizado muda normalmente.
  O original retido no backup conserva seus atributos e data de modificação.
- Não há editor gráfico nem serviço persistente. A interface é PowerShell.
  `doctor` comprova estrutura/hashes/registro, não descoberta real, execução de
  especialistas, isolamento efetivo, carregamento de Skills ou qualidade visual.

## Journal e recuperação após interrupção

Antes da primeira mudança no projeto, a ferramenta grava e força o flush dos
snapshots `.before`/`.after`, hashes e plano em:

```text
<perfil>/.ai-infra/transactions/<id>/journal.json
<perfil>/.ai-infra/transactions/<id>/<índice>.before ou .after
<perfil>/.ai-infra/pending-<hash-da-identidade-do-projeto>.txt
<projeto>/.ai-infra/recovery/<id>-<índice>.bak
<perfil>/.ai-infra/recovery/<id>-<índice>.bak   # original do registro
```

O marcador pending só é publicado depois de todos os snapshots e do journal.
O plano publica arquivos, depois manifesto e, por último, registro. Uma operação
pendente bloqueia novas escritas no registro, inclusive para outros projetos.
Falhas capturadas tentam rollback com as mesmas verificações. Encerramento do
processo deixa o marcador para a próxima execução; não depende do catch.
Journals e backups concluídos permanecem como evidência recuperável.

Após uma interrupção, feche ferramentas que estejam editando o projeto e use:

```powershell
& $manager doctor -ProjectPath 'C:\Projetos\ExemploA'
& $manager doctor -ProjectPath 'C:\Projetos\ExemploA' -Recover
& $manager doctor -ProjectPath 'C:\Projetos\ExemploA' -Recover -Apply -WhatIf
# Depois de revisar o journal, seus hashes e os destinos indicados:
& $manager doctor -ProjectPath 'C:\Projetos\ExemploA' -Recover -Apply
& $manager doctor -ProjectPath 'C:\Projetos\ExemploA'
```

A recuperação restaura o estado anterior, não conclui a instalação. Ela valida
identidade do journal, allowlist, duplicatas e hashes de todos os snapshots e
backups presentes antes de restaurar. Um conteúdo que não coincide com os bytes
anteriores ou planejados bloqueia a recuperação, preservando a edição externa.
Os originais são renomeados de volta, preservando atributos e data de modificação;
versões instaladas removidas na recuperação são retidas em backups `.undo-*`.
Uma nova interrupção durante a recuperação permite nova tentativa; conflitos,
backups ausentes necessários ou inválidos exigem reconciliação manual revisada.
Diretórios vazios criados podem permanecer. Não remova o marcador para contornar
um erro: preserve todos os artefatos e compare os arquivos antes de intervir.

JSON corrompido nunca é tratado como autorização para um registro vazio.
`doctor` consegue mostrar o manifesto válido e o erro do registro sem regravá-lo.
Sem journal recuperável não há reconstrução automática de um registro danificado:
restaure uma cópia verificada ou reconcilie os registros manualmente. Se o próprio
journal estiver danificado, a recuperação falha fechada. Hashes não são
assinaturas e não protegem contra adulteração coordenada de journal e backups.
`Flush(true)` e renomes não provam durabilidade diante de falhas do hardware,
cache do disco ou queda de energia; os testes encerram processos, não simulam
falha física de armazenamento.

Metadados exigem coleções reais para componentes, arquivos e projetos, timestamp
ISO 8601 completo, identificadores/hashes no formato esperado e ausência de
duplicatas de componentes, caminhos gerenciados, caminhos cadastrados e IDs.
O `list` continua sem seguir os caminhos registrados, mesmo ao validar IDs.

## Desativação com conteúdo inválido

Com manifesto e registro válidos, `disable` publica somente o estado lógico.
UTF-16, UTF-8 inválido ou bytes binários em arquivos gerenciados geram aviso
`DIFF UNAVAILABLE`, sem conversão, substituição ou remoção. O diff é diagnóstico
e não decide a desativação. Erros no manifesto, registro ou transação pendente
continuam bloqueantes; essa tolerância não admite metadados corrompidos.

## Mapa dos achados da auditoria

| Achado | Correção e limite |
|---|---|
| B1 | Snapshot único, comparação no handle de publicação, backup do original e guardas até sincronizar manifesto/registro; conteúdo externo conflitante é preservado |
| A1 | Identidade física por handle/GUID de volume, canonicalização de nomes curtos, recusa de aliases de unidade, pins de ancestrais e mutex global; testes entre sessões, symlink e demais variantes de reparse continuam pendentes |
| A2 | Journal persistente antes das escritas, snapshots verificados, diagnóstico com registro corrompido e recuperação explícita; conflitos e backups inválidos/ausentes bloqueiam restauração automática |
| A3 | Diff não bloqueia disable com conteúdo não textual; apenas manifesto e registro são alterados |
| M1 | Validação de tipos, timestamps ISO e unicidade de componentes, arquivos e IDs |
| M2 | Ampliação da suíte sintética, encerramento real de processos e testes de concorrência, recuperação e metadados |
| M3 | Descoberta e execução nativas Codex/Claude não foram iniciadas; parsing/estrutura continuam insuficientes para comprovar esse gate |

Os únicos arquivos alterados no hardening são `scripts/ai/ai-infra.ps1`,
`scripts/ai/validate-ai-infra.py` e este documento. Os oito especialistas, os
dois templates de instruções e a versão da biblioteca foram preservados.

## Validação isolada

```powershell
python -B scripts/ai/validate-ai-infra.py
git diff --check
```

A suíte copia biblioteca e script para uma distribuição temporária, cria projetos
e um perfil sintético com canários de Skills/configurações, e usa somente esse
registro. Também redireciona `APPDATA`, `LOCALAPPDATA`, `TEMP`, `TMP` e
`PSModuleAnalysisCachePath` de cada processo filho para diretórios descartáveis
ao lado das fixtures. Não importa a aplicação, inicia modelos, consulta perfis pessoais,
acessa projetos reais ou usa rede. Cobre os dez cenários pedidos e casos adicionais
de revisão explícita, adulteração do manifesto, seleção de componentes, arquivos
ausentes, registro inválido e preservação do estado desabilitado em update.

| Aceite solicitado | Evidência sintética |
|---|---|
| Projeto vazio (1.1.0) | Dezoito arquivos gerenciados, quatorze agentes e conferência dos hashes |
| AGENTS.md existente | Bloqueio sem revisão explícita; prefixo com BOM/CRLF preservado |
| CLAUDE.md existente | Conteúdo local preservado após revisão da integração |
| Conflitos de nomes | Agente não gerenciado bloqueia todo o plano |
| Preservação de arquivos | Snapshots de projetos e canários de configurações/Skills |
| Desativação sem exclusão | Mesmo conjunto de arquivos e bytes, exceto manifesto/registro |
| Atualização sem sobrescrita | Templates íntegros atualizados; personalizações e ausências bloqueiam |
| Caminhos inválidos | Rejeição de U:, UNC, traversal, ADS, nomes reservados e distribuição |
| Múltiplos projetos | Dois projetos independentes no registro; list não visita seus caminhos |
| Idempotência | Repetições preservam bytes e data; reativação explícita funciona |

Os testes de falha de I/O usam apenas o atributo somente-leitura de arquivos
sintéticos; não alteram permissões das ferramentas nem ACLs de projetos reais.

O hardening preserva os 24 cenários anteriores e acrescenta testes de edição
externa antes do plano, antes da publicação e depois da validação de recuperação;
dois processos; nomes curtos/caixa; junction real com ancestral e alvo; encerramento
real do processo antes da primeira escrita, durante a instalação e antes de
manifesto/registro; interrupção da recuperação; snapshots/backups inválidos ou
ausentes; registro corrompido; metadados estritos; UTF-16, UTF-8 inválido e binário
em especialista e instruções raiz; WhatIf com template alterado; atributos e
timestamps dos backups. As cinco Skills são representadas por canários locais
em ambos os perfis sintéticos, sem ler ou copiar as Skills pessoais reais.

Journals/backups são artefatos novos esperados: os snapshots de arquivos de
negócio os separam das comparações anteriores de conteúdo. Testes específicos
validam seus bytes, hashes e metadados; os testes WhatIf incluem todos os
artefatos, diretórios, atributos e datas de modificação. A presença de arquivos
extras em diretórios de configuração/Skills sintéticos também é rejeitada.

O teste de symlink tenta criar apenas um link entre fixtures e é marcado como
skip se o Windows exigir privilégio ausente; não altera políticas para passar.
A fixture de junction não aponta para outro checkout nem contorna controles.
Criar aliases de unidade SUBST modificaria o namespace de unidades do ambiente;
isso não é executado. A rejeição implementada por QueryDosDevice tem inspeção
estática, e seu teste de sistema permanece explicitamente pendente. Também estão
pendentes sessões Windows diferentes, variantes de reparse points além de
junction, corrida com alteração de volumes e validação nativa nos dois produtos.

Esta entrega deve ser avaliada pela execução do gerenciador nas fixtures.
Descoberta e delegação em sessões reais Codex/Claude permanecem validações futuras
e não são substituídas por parsing TOML ou inspeção das instruções.

### Resultado da implementação inicial em 2026-12-13

Implementação histórica em projeto consumidor; a identificação do checkout
e da revisão permanece apenas nas evidências locais arquivadas.
Preflight aprovado antes da escrita; nenhum commit ou push.

- `python -B scripts/ai/validate-ai-infra.py`: execução completa de **23 testes**,
  **OK**, exit 0, sem skips (245,184 segundos).
- Após reforçar a validação de completude dos metadados, o novo cenário
  `python -B scripts/ai/validate-ai-infra.py ManagerTests.test_manifest_cannot_hide_required_files`
  passou, exit 0. Aquela versão continha **24 cenários**; foram observadas
  aprovações dos 23 da execução completa e desse cenário adicional.
- Parser PowerShell, parsing AST Python, parsing TOML dos quatro templates Codex,
  `git diff --check` e conferência explícita de whitespace dos 14 arquivos novos:
  aprovados. O diff rastreado não cobre arquivos novos, por isso houve a conferência
  adicional. As definições existentes em `.codex`, `.claude`, `.agents`, `ai-skills`,
  `AGENTS.md` e `CLAUDE.md` não apresentam alterações.

As primeiras rodadas identificaram a conversão de argumento nulo no replace
atômico do PowerShell e a normalização de separadores no teste de snapshot;
ambos foram corrigidos antes das aprovações acima.

Revisão direta do Tech Lead. O perfil efetivo workspace-write bloqueia a delegação
dos especialistas pela política local; não houve revisão independente. Nenhuma
instalação real, alteração de configuração pessoal, cópia de Skills, operação
externa ou acesso a U: foi executado. Testes usaram exclusivamente distribuições,
perfis, registros e projetos temporários descartáveis.

### Resultado do hardening em 2026-12-13

Foram executados todos os **41 cenários** da versão final em quatro lotes
independentes, sem duplicatas ou omissões: **39 aprovados e 2 skips**, todos os
lotes com **exit 0**. Os 24 cenários preexistentes foram preservados. A seleção
integral dos métodos foi conferida pela AST do validador antes da execução.

| Lote | Casos | Resultado | Duração |
|---|---:|---|---:|
| 1 | 6 | 5 aprovados, 1 skip | 184,832 s |
| 2 | 11 | 11 aprovados | 183,228 s |
| 3 | 12 | 11 aprovados, 1 skip | 175,854 s |
| 4 | 12 | 12 aprovados | 138,449 s |

Os skips são: symlink recusado pelo Windows com erro 1314, sem mudança de
privilégios; e criação de alias SUBST não executada para preservar o namespace
de unidades. Junction/reparse de diretório em fixtures, nomes curtos/caixa e
mutex entre processos foram exercitados. Não se transforma skip em aprovação.

O relatório de validação em `.ai-audit/ai-project-manager-hardening-validation.json`
registra os comandos e saídas dos lotes. Para repetir serialmente todos os
cenários, permanece o comando `python -B scripts/ai/validate-ai-infra.py`.

As primeiras rodadas de hardening identificaram falhas de interoperabilidade
com a API nativa: argumento nulo convertido em string vazia, normalização dos
separadores do backup e terminação do nome Unicode no rename. Foram corrigidas
antes da execução final integral. A revisão direta também ampliou as proteções
para a recuperação, leituras sem seguir reparse e reutilização do adaptador na
mesma sessão. Não houve redução de cobertura para resolver as falhas.

A conferência do Git detectou um `ModuleAnalysisCache` automático do PowerShell
no checkout, ausente no estado inicial. Ele foi preservado em
`.ai-audit/runtime-cache/`, sem descarte. Os diretórios de perfil/cache dos
processos de teste foram então explicitamente isolados e a suíte integral foi
repetida antes da entrega. Nenhum cache foi incorporado ao código ou staging.

Comparação com a versão inicial: edições após a validação agora são recusadas
sem adotar uma releitura como referência; o original substituído fica retido;
interrupções deixam journal recuperável; registro corrompido admite diagnóstico
sem regravação; e disable tolera bytes não textuais. O fluxo de componentes,
instruções locais, idempotência e atualização sem divergências foi preservado.

Validação estrutural selecionada de `validate-agent-foundation.py`: três testes
aprovados, exit 0 (`test_agents_and_skills`, `test_example_syntax`,
`test_context_entry_and_ui_gate`). Não foi executada a validação nativa desse
outro script, que iniciaria CLIs dos produtos. Parsing PowerShell, AST Python,
quatro TOMLs e whitespace dos 14 arquivos também foram conferidos.

Revisão direta, sem especialistas: o perfil workspace-write não satisfaz o gate
local de delegação. O preflight foi aprovado antes da escrita. Os testes de
handles Windows exigiram execução autorizada fora do sandbox, somente sobre
fixtures. Nenhuma permissão, configuração pessoal ou Skill foi alterada.

Esta entrega está disponível para nova auditoria. A liberação para projetos
reais permanece condicionada à revisão e aos gates não comprovados descritos
acima; não houve instalação real, commit ou push.

### Fechamento das lacunas da segunda auditoria

A suíte preserva os 41 métodos anteriores e acrescenta 18 métodos. Os hooks de
pausa são inseridos somente na cópia descartável do script, inclusive no código
C# compilado da fixture. Não existem hooks de teste no gerenciador distribuído.
O processo é encerrado por `Popen.kill`/TerminateProcess e a recuperação executa
o script original em um novo processo Windows PowerShell.

| Lacuna | Asserções acrescentadas |
|---|---|
| B1 | Encerramento após comparação do snapshot no handle, após rename do original para backup, antes e depois de publicar o novo destino, antes do Guard e durante rollback automático. Escrita incompatível é recusada com o handle/Guard aberto. Criação externa no intervalo de rename e edição antes do Guard permanecem preservadas e bloqueiam recuperação automática conflitante. |
| A2 | Atualização de três arquivos, interrupção após mover uma versão instalada para `.undo-*`, após restaurar um original e entre restaurações. Nova execução de recuperação restaura bytes, mtime e atributos; conferências repetidas não escrevem e aplicações repetidas sem pendência não alteram artefatos. Journal truncado, destino fora da allowlist e snapshot `.after` corrompido bloqueiam sem escrita. Mantidos os testes de backup ausente/inválido e registro corrompido. |
| A1 | Dois processos disputam o mesmo projeto com registros temporários diferentes; operações conflitantes são bloqueadas pelo mutex do projeto independentemente do registro. Um teste separado exige alias 8.3 efetivamente diferente ou informa skip, sem mudar o volume. |
| A3 | Três instalações independentes começam ativas: UTF-8 inválido, UTF-16 e binário. Cada uma personaliza AGENTS.md, CLAUDE.md e especialistas das duas ferramentas. Disable altera manifesto/registro de forma consistente, preservando bytes, mtime e atributos dos arquivos existentes. |

O teste de `update -Apply -WhatIf` mantém templates realmente modificados e
confere também diretórios, atributos e timestamps do perfil sintético. HOME,
HOMEDRIVE e HOMEPATH agora são redirecionados, além de USERPROFILE, APPDATA,
LOCALAPPDATA, TEMP, TMP e PSModuleAnalysisCachePath. Todos os caminhos de fixture
são normalizados antes de derivar distribuição, projeto e registro.

Interrupção dentro de `Write-Atomic` pode deixar um `.ai-infra-<GUID>.tmp`
preparado no diretório do destino: o finally não executa com TerminateProcess.
A recuperação não remove esse artefato automaticamente. Os novos testes aceitam
apenas nomes temporários exatos, no diretório de um destino do journal, com bytes
cujo SHA-256 coincide com seu snapshot `.after`; conferem sua retenção e todos
os arquivos anteriores separadamente. Esses temporários podem conter instruções
locais, assim como os demais backups; exigem proteção e eventual reconciliação
manual revisada. Não são incluídos no manifesto nem usados para ativação.

As garantias continuam limitadas aos pontos exercitados em um volume local e
uma sessão Windows: não há prova entre sessões Windows, suporte universal a
aliases/reparse points, resistência contra alteração hostil de armazenamento,
atomicidade global ou durabilidade diante de queda de energia. Symlink sem
privilégio e SUBST não executado continuam skips, não aprovações. Descoberta e
execução nativas de Codex/Claude permanecem pendentes.

Resultado integral em 2026-12-13: **59 métodos, 57 aprovados, zero falhas/erros
e dois skips**, em quatro lotes independentes com exit 0. A lista dos 41 métodos
anteriores foi preservada integralmente e a seleção dos 59 foi conferida sem
duplicatas ou omissões. Os cenários novos também passaram em rodadas direcionadas
antes da execução integral.

| Lote | Métodos | Aprovados | Skips | Duração |
|---|---:|---:|---:|---:|
| 1 | 15 | 15 | 0 | 418,435 s |
| 2 | 15 | 14 | 1 | 331,514 s |
| 3 | 15 | 14 | 1 | 303,522 s |
| 4 | 14 | 14 | 0 | 306,315 s |

O alias 8.3 efetivamente distinto e o mutex com registros diferentes passaram.
Os skips foram symlink recusado com erro 1314 e SUBST não criado. Não houve
elevação de privilégios, alteração do Windows ou instalação em projetos reais.
Parser PowerShell, AST Python, quatro TOMLs, whitespace e hashes dos arquivos
preservados também foram conferidos.

Nenhum defeito no gerenciador foi reproduzido: `ai-infra.ps1` permanece byte a
byte idêntico à versão auditada. As falhas iniciais das novas asserções decorreram
do uso de caminho 8.3 na própria fixture; a normalização foi corrigida antes das
aprovações finais. A retenção de temporários após encerramento abrupto foi
explicitamente verificada, sem introduzir limpeza automática.

Evidências desta rodada, mantidas separadas do relatório anterior:
`.ai-audit/ai-project-manager-test-closure-validation.json`, os quatro logs
`test-closure-batch-*.log` e `.ai-audit/ai-project-manager-test-closure.diff`.
O relatório contém comandos exatos, métodos, saídas, exit codes e hashes; o diff
mostra somente as mudanças desta rodada no validador e neste documento.
Para repetir a suíte serialmente: `python -B scripts/ai/validate-ai-infra.py`.

Validação direta do Tech Lead, sem delegação sob workspace-write. A revisão
independente final e os gates de utilização real continuam pendentes; os
resultados autorizam prosseguir com a revisão e com testes sintéticos controlados.

## Arquitetura 1.1.0: análise, aprovação e implementação

A versão 1.1.0 é uma evolução aditiva da biblioteca: preserva os comandos,
schemaVersion=1, sete componentes originais e mecanismos de integridade. Não
havia política SemVer formal; adota-se incremento minor para os três novos
componentes opt-in em instalações existentes. A política dos Tech Leads muda:
mesmo alterações pequenas exigem entendimento e confirmação do escopo antes de
escrever. Quem dependia de implementação imediata deve revisar esse novo fluxo.
O histórico de validação acima descreve versões anteriores e permanece preservado.

A conversa principal atua como Tech Lead. Seleciona automaticamente apenas os
revisores pertinentes: codebase-explorer para arquitetura/caminhos/dependências;
security-reviewer para segurança, autorização e integrações; qa-auditor para
regressões/estratégia de testes; ui-ux-designer para interface/acessibilidade/design.
Os quatro continuam exclusivamente responsáveis por análise, investigação,
evidências e recomendações, inclusive na revisão final. Nunca editam, implementam,
criam funcionalidades, fazem commit/push ou subdelegam.

Na **Fase A**, ninguém modifica arquivos ou executa comandos com efeitos de
escrita. Os revisores entregam arquivos/símbolos, evidências, problemas, riscos,
melhorias e recomendações. O Tech Lead consolida objetivo, escopo, arquivos
afetados, solução, complexidade, dependências, riscos, testes e critérios de aceite.
Espera aprovação explícita, como “Pode implementar” ou “Aprovado, execute o plano”.
Análise, auditoria, brainstorming, sugestões, silêncio e aprovação dos revisores
não autorizam implementação. Mudança material de escopo exige nova aprovação.

Na **Fase B**, o Tech Lead resolve tarefas simples diretamente; quando a
delegação agregar conhecimento necessário, distribui tarefas somente aos
implementadores pertinentes, conforme o contrato vigente em
`WORKFLOW-1.2.0.md`:

| Agente | Escopo e limites |
|---|---|
| application-implementer | Backend, APIs, Server Actions, regras, persistência, integrações, processamento e refatoração de serviços; frontend exige delegação específica |
| frontend-implementer | Interfaces, componentes, design system, UX/UI, responsividade, acessibilidade, estados e APIs existentes; preserva identidade visual; regras/persistência exigem delegação específica |
| test-engineer | Testes unitários, integração e E2E, fixtures sintéticas, validação autorizada, regressões, cobertura e evidências; não altera produção para fazer testes passarem |

Cada handoff começa com conclusão, evidência, impacto e recomendação. Acrescenta
aprovação, escopo, proprietário, critérios, dependências e comandos apenas quando
necessários para executar a tarefa com segurança. Consulte o contrato Cost-Aware
vigente em `WORKFLOW-1.2.0.md`; aplique Test Impact Analysis antes de escolher
testes e não rode regressão completa por rotina em alterações documentais/templates.
Um único agente possui cada arquivo por vez; arquivos compartilhados exigem
serialização e transferência explícita após o escritor anterior terminar.
Paralelismo só ocorre em tarefas independentes. Os agentes devolvem resumo,
arquivos/símbolos alterados, comandos/exit codes, evidências/skips, critérios
atendidos, riscos e pendências. Não subdelegam. O Tech Lead integra, valida,
solicita revisores independentes pertinentes sobre a entrega estável, coordena
correções de regressões aprovadas e apresenta o resultado. Papel indisponível
é uma lacuna declarada; trabalho direto não conta como revisão independente.

### Permissões e compatibilidade dos produtos

Referências consultadas em 2026-12-13:
[agentes Codex](https://learn.chatgpt.com/docs/agent-configuration/subagents),
[schema da versão 0.177.4](https://github.com/openai/codex/blob/rust-v0.177.4/codex-rs/core/config.schema.json)
e [subagentes Claude Code](https://code.claude.com/docs/en/sub-agents).

**Codex CLI 0.177.4:** os sete TOMLs independentes contêm `name`, `description`
e `developer_instructions`. A tabela `features` usa campos reconhecidos pelo
schema publicado da versão. Não existe campo fictício `capabilities` nem
configuração individual de sandbox/approval. Implementadores mantêm shell para
execução autorizada e herdam ferramentas de edição da sessão. Revisores reduzem
`apps`, `plugins`, `memories` e `request_permissions_tool` a false. Mantêm
`shell_tool=true`, pois leitura/busca local no CLI pode depender do shell; false
só é apropriado após verificar ferramentas equivalentes de leitura. Essa
redução não elimina ferramentas herdadas de edição ou MCPs. Ausência de escrita
e subdelegação no Codex é restrição comportamental, limitada pelas permissões
efetivas herdadas; não constitui isolamento técnico. Não se exige mais uma
sessão read-only/never para toda delegação.

**Claude Code 2.1.346:** os sete arquivos têm frontmatter explícito. Revisores
recebem somente `Read, Grep, Glob`; implementadores recebem
`Read, Grep, Glob, Edit, Write, Bash`. Nenhum recebe `Agent`. Bash é limitado
pelas instruções às tarefas/comandos autorizados; a allowlist não o transforma
em shell somente de validação. Não há modo de bypass ou substituição de
política de permissões no frontmatter. Os modelos usam `model: inherit`.

Codex omite `model`/esforço para usar a seleção herdada; defaults explícitos da
sessão ainda prevalecem. Um modelo mais forte pode ser solicitado pelo usuário
para revisão específica, sem mudar configuração global. Disponibilidade precisa
ser confirmada no runtime. Produção, publicação, deploy, bancos reais, migrations
e operações externas continuam exigindo autorização específica. Dados reais,
credenciais e testes destrutivos são vedados ao Test Engineer.

A aprovação humana, a propriedade de arquivos e a ativação pelo manifesto são
políticas de instrução; o gerenciador não intercepta chamadas das ferramentas
nem implementa um motor de aprovação. Testes estáticos verificam esses contratos
textuais, sem provar obediência de modelos. Sandbox e allowlists efetivas do
produto continuam sendo os limites técnicos disponíveis.

### Verificação nativa em fixtures

Em 2026-12-13, binários instalados foram consultados por `--version`/`--help`.
O wrapper npm do Codex falhou por EPERM ao resolver o perfil no ambiente restrito;
o executável nativo confirmou `codex-cli 0.177.4`. Claude confirmou `2.1.346`.

Foram usados projeto e perfis sintéticos em `.ai-audit/native-discovery`, sem
credenciais reais, configurações pessoais ou projetos externos. Provedores HTTP
simulados em loopback capturaram o catálogo/ferramentas e rejeitaram todas as
solicitações com HTTP 400 intencional, antes de qualquer execução de modelo.
O exit 1 desses probes é a rejeição esperada, não aprovação de uma tarefa de IA.

| Evidência | Codex 0.177.4 | Claude Code 2.1.346 |
|---|---|---|
| Arquivos encontrados | Sete TOMLs válidos | Sete arquivos com frontmatter válido |
| Descoberta/seleção nativa | Os sete nomes e descrições apareceram em `spawn_agent.agent_type`, na lista `Available roles` | Os sete nomes foram selecionados individualmente com `--agent`; suas instruções apareceram no pedido capturado |
| Ferramentas | Catálogo de delegação confirmado; features efetivas de um filho não foram exercitadas | Quatro revisores: Read/Grep/Glob; três implementadores: Read/Grep/Glob/Edit/Write/Bash; nenhum Agent |
| Subagentes iniciados | Zero | Zero |
| Subagentes utilizados em tarefas | Zero | Zero |

Claude acrescentou também o placeholder nativo `DeferredToolPlaceholder`; isso
não foi concedido pelo frontmatter e não foi exercitado. Essa observação não
comprova toda superfície dinâmica futura. A seleção com `--agent` avalia a
definição como agente da sessão principal, sem provar uma chamada do coordenador
ao subagente. O `codex debug prompt-input` também foi tentado: saída válida,
mas sem catálogo de agentes; não é usado como prova de descoberta.

Esses probes verificam carregamento nativo e, no Claude, resolução inicial das
allowlists. Não provam obediência ao gate, isolamento, handoff em execução,
herança real de modelos nem qualidade de implementação/revisão por modelos.
Os arquivos de evidência locais ficam em `.ai-audit/native-discovery/` e são
ignorados pelo Git. Nenhuma configuração global foi alterada.

### Atualizar projetos em diretórios locais

Procedimento para execução futura, somente com autorização para cada projeto.
Nenhum desses projetos foi acessado ou alterado nesta entrega. Não use caminhos
supostos: informe o caminho real explicitamente na ocasião.

O gerenciador atende somente diretórios locais, com ou sem Git, e rejeita UNC
e unidades mapeadas. PalavraDoSenhor pode seguir este procedimento. O OMNI
mantém agentes versionados em seu próprio repositório e os atualiza via Git,
sem instalação pelo gerenciador central.

```powershell
$distribution = Read-Host 'Caminho absoluto do checkout Personal AI Infrastructure 1.2.0'
if ([string]::IsNullOrWhiteSpace($distribution)) { throw 'Checkout obrigatório.' }
$manager = Join-Path $distribution 'scripts/ai/ai-infra.ps1'
if (-not (Test-Path -LiteralPath $manager -PathType Leaf)) { throw 'Gerenciador não encontrado no checkout informado.' }
$project = 'C:\Projetos\ExemploAutorizado' # substituir pelo alvo autorizado
& $manager status -ProjectPath $project
& $manager doctor -ProjectPath $project
& $manager update -ProjectPath $project -WhatIf
# Revisar diffs; qualquer divergência/ausência exige reconciliação manual.
& $manager update -ProjectPath $project -Apply
# Update preserva a seleção anterior e o estado enabled.
# Para adicionar agentes, copiar a seleção atual do manifesto e acrescentar
# somente os componentes desejados; -Components representa a seleção completa.
$manifest = Get-Content -Raw -LiteralPath (Join-Path $project '.ai-infra/project.json') | ConvertFrom-Json
$selection = @($manifest.components + @('application-implementer','frontend-implementer','test-engineer') | Sort-Object -Unique)
& $manager enable -ProjectPath $project -Components $selection -Apply -WhatIf
# Após revisar o plano, com projeto autorizado a ficar ativo:
& $manager enable -ProjectPath $project -Components $selection -Apply
& $manager doctor -ProjectPath $project
```

`update` substitui apenas versões gerenciadas cujos hashes instalados continuam
íntegros; nunca sobrescreve personalizações ou adota um nome já ocupado. Os
blocos de integração raiz previamente revisados permanecem byte a byte. A adição
de agentes é opcional e usa `enable` com a seleção completa, preservando os sete
componentes anteriores desejados. Especialistas só ganham arquivos para os Tech
Leads selecionados; componentes não selecionados continuam inativos. `enable`
reativa o projeto, portanto não o aplique a um projeto desativado sem essa intenção.
Reabra sessões e verifique descoberta e ferramentas reais antes de delegar.
Para um projeto ainda não gerenciado, use primeiro `enable -WhatIf`, revise as
instruções existentes e, se autorizado, `-Apply -ReviewInstructions`.

### Resultado da versão 1.1.0 em 2026-12-13

Branch `feature/two-phase-agent-workflow`, criada de `origin/main` atualizado,
HEAD/base `fb78f2e95055a83f96642e409bcf7a9b5a030514`. A working tree inicial
estava limpa. Nenhum commit ou push; nenhuma instalação em projetos reais.

Os **68 métodos** foram executados em quatro lotes independentes, com inventário
AST conferido sem omissões ou duplicatas: **66 aprovados, zero falhas e dois
skips**. Os 59 métodos originais foram mantidos; expectativas de contagem,
versão de atualização e pontos de interrupção foram adaptadas à nova biblioteca.

| Lote | Métodos | Aprovados | Skips | Exit | Duração da suíte |
|---|---:|---:|---:|---:|---:|
| 1 | 17 | 17 | 0 | 0 | 523,211 s |
| 2 | 17 | 16 | 1 | 0 | 392,883 s |
| 3 | 17 | 16 | 1 | 0 | 368,122 s |
| 4 | 17 | 17 | 0 | 0 | 355,151 s |

Os skips são symlink recusado pelo Windows com erro 1314 e SUBST não executado.
Não comprovam suporte. A primeira execução no ambiente restrito teve falhas
de acesso nos handles `Pin` das fixtures. Após aprovação de execução com acesso
adequado ao adaptador Windows, a suíte completa acima passou. Não se alterou o
adaptador ou as políticas do Windows para contornar essas falhas ambientais.

Os nove métodos novos cobrem existência/schema dos sete agentes, frontmatter
no subconjunto YAML utilizado, papéis distintos, ferramentas, ausência de bypass,
revisores preservados, contratos textuais das duas fases/aprovação/handoff e
propriedade exclusiva, dez componentes, seleção individual, desativação lógica,
conflitos/personalizações, metadados incompletos e atualização de instalação
sintética 1.0.0 com seleção antiga. A atualização preserva documentos raiz,
confere hashes e só adiciona os novos agentes após seleção explícita. `WhatIf`
foi verificado antes da atualização e antes da adição dos componentes.

Parsing PowerShell, AST Python, sete TOMLs, frontmatter, whitespace de todos os
arquivos fonte (inclusive novos) e `git diff --check`: aprovados. O SHA-256 da
fonte normalizada do adaptador nativo permaneceu
`9219011439518b3a278e737f9f80c065e6c49d8f9e5051374d76142ee4e5ff0c`.
O `.gitignore`, único arquivo rastreado fora do conjunto alterado solicitado,
preservou seu hash. Os canários sintéticos das cinco Skills e configurações
pessoais são conferidos byte a byte e por metadados em cada fixture; Skills
reais não foram copiadas nem alteradas.

Comando público para repetir serialmente:
`python -B scripts/ai/validate-ai-infra.py`.
Evidências locais ignoradas pelo Git: `.ai-audit/two-phase-test-inventory.json`,
`two-phase-batch-{1,2,3,4}.{log,json}`, `two-phase-preservation.json`,
`two-phase-final-checks.json` e `native-discovery/`. Os JSONs dos lotes registram
comandos exatos, métodos e exit codes. A execução inicial restrita foi retida
separadamente em `two-phase-suite.log`.

Revisão desta entrega feita diretamente pelo Tech Lead. Não houve subagentes
iniciados/utilizados nem revisão independente por modelo. Os probes nativos
comprovam carregamento conforme a seção anterior, sem provar execução real do
fluxo, obediência ao gate ou isolamento dos revisores Codex.
