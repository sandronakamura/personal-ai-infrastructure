# Personal AI Infrastructure 1.2.0

Gerenciador pessoal opt-in de infraestrutura de IA para projetos Windows, independente de qualquer aplicação. Oferece os Tech Leads Codex e Claude Code, quatro revisores e três implementadores por ferramenta, com aprovação humana antes da implementação e autonomia no escopo aprovado. A versão 1.2.0 acrescenta transparência dos agentes, preflight diário universal e cinco Skills locais. Cada projeto é selecionado por caminho explícito; nada é instalado automaticamente.

## Requisitos

- Windows PowerShell 5.1 Desktop/.NET Framework. PowerShell 7 não está validado e é recusado nesta versão.
- Python 3.11 ou superior, somente para executar os testes; nenhuma dependência Python adicional.
- Descoberta nativa verificada em fixtures no Codex CLI 0.177.4 e Claude Code 2.1.346; uso real dos subagentes depende da configuração e das permissões efetivas de cada sessão.

## Uso

Na raiz deste repositório, os exemplos abaixo apontam para um projeto fictício:

```powershell
$manager = '.\scripts\ai\ai-infra.ps1'
& $manager list
& $manager status -ProjectPath 'C:\Projetos\ExemploA'
& $manager enable -ProjectPath 'C:\Projetos\ExemploA' -WhatIf
& $manager update -ProjectPath 'C:\Projetos\ExemploA' -WhatIf
& $manager disable -ProjectPath 'C:\Projetos\ExemploA' -WhatIf
& $manager doctor -ProjectPath 'C:\Projetos\ExemploA'
```

Sem operação, o padrão é status. Escritas exigem `-Apply`; `-Apply -WhatIf` mantém a conferência. Instruções preexistentes exigem revisão do diff e `-ReviewInstructions`. Disable é lógico, sem exclusão dos arquivos instalados. Update bloqueia divergências e preserva personalizações. Consulte o guia antes de aplicar qualquer operação.

O registro padrão é `%USERPROFILE%\.ai-infra\projects.json`, fora dos projetos. `-RegistryPath` permite um registro temporário isolado. O gerenciador resolve templates pela própria localização; não consulta outro checkout. Ele distribui Skills locais com propriedade e hashes, sem alterar Skills pessoais, configurações globais ou MCPs.

## Estrutura e documentação

```text
ai-infra/version.txt
ai-infra/templates/codex/agents/       sete agentes TOML
ai-infra/templates/claude/agents/      sete agentes Markdown
ai-infra/templates/instructions/      AGENTS.md e CLAUDE.md universais
ai-infra/templates/skills/            cinco Skills universais sem overlays
scripts/ai/ai-infra.ps1               gerenciador
scripts/ai/validate-ai-infra.py       suíte sintética
docs/ai/AI-PROJECT-MANAGER.md          guia completo e histórico de validação
```

[Guia completo](docs/ai/AI-PROJECT-MANAGER.md): componentes, integração, hashes, locks, journal, recuperação e limitações.

Na migração 1.0.0, os 14 arquivos de origem foram preservados byte a byte. A versão 1.1.0 evoluiu os templates e o gerenciador; a 1.2.0 amplia esse fluxo. O guia mantém referências históricas ao checkout e às evidências originais, sem dependência delas em execução.

## Fluxo 1.2.0

O Tech Lead é a conversa principal. O [template compartilhado](ai-infra/templates/instructions/AGENTS.md) é a única fonte do contrato operacional distribuído; entradas nativas apontam para ele. Aprovação explícita já concedida para o escopo dispensa repetição.

O [Workflow 1.2.0](docs/ai/WORKFLOW-1.2.0.md) registra decisões e evidências desta distribuição, não é pré-leitura obrigatória para cada tarefa nem carregado automaticamente pelas extensões. Consulte somente a seção necessária. Mantêm-se os sete especialistas por plataforma, os dois Tech Leads, as cinco Skills e os controles existentes.

1. **Análise:** investigação sem modificar arquivos; revisores retornam evidências, arquivos/símbolos, problemas, riscos e recomendações.
2. **Proposta e aprovação:** objetivo, escopo, arquivos, solução, complexidade, dependências, riscos, testes e critérios de aceite. Aguarda aprovação explícita.
3. **Implementação:** tarefas aprovadas com um responsável por arquivo; paralelismo somente entre tarefas independentes, seguido de integração, testes autorizados e revisão independente pertinente.

| Papel | Responsabilidade |
|---|---|
| codebase-explorer | Arquitetura, caminhos de execução e dependências |
| security-reviewer | Segurança, autorização e fronteiras de confiança |
| qa-auditor | Estratégia de testes, riscos e revisão de evidências |
| ui-ux-designer | Análise de UX/UI, acessibilidade e consistência |
| application-implementer | Backend, APIs, regras, persistência e integrações |
| frontend-implementer | Interfaces, componentes, estados e acessibilidade |
| test-engineer | Testes unitários, integração, E2E e fixtures sintéticas |

Os dez componentes da versão 1.1.0 continuam disponíveis. O novo `universal-skills` distribui `integration-reliability`, `data-persistence-integrity`, `requirements-workflow-analysis`, `testing-strategy` e `operations-release-safety`. Codex recebe `.agents/skills/`; Claude recebe `.claude/skills/`, conforme os Tech Leads selecionados. A primeira ativação padrão inclui onze componentes e 28 arquivos; instalações existentes preservam sua seleção, inclusive em `update`. Para adicionar Skills, passe a seleção completa desejada a `enable`, revise o plano e depois aplique. Arquivo sem propriedade registrada ou personalizado bloqueia a atualização inteira; não há adoção silenciosa.

O preflight diário usa verificações confiáveis de identidade e escopo, Git quando presente, branches e alterações existentes. Projetos sem Git continuam suportados sem `git init`. Não há script PowerShell ou Python obrigatório para o trabalho diário. Mapeado/UNC exige autorização e identidade confiável; o gerenciador administrativo continua restrito a volumes locais Windows suportados.

O gerenciador rejeita UNC e unidades mapeadas. O OMNI mantém seus agentes versionados no próprio repositório e os atualiza via Git; PalavraDoSenhor e outros projetos em diretórios locais podem utilizar o gerenciador, inclusive sem Git.

Revisores Claude usam somente `Read, Grep, Glob`. Implementadores usam `Read, Grep, Glob, Edit, Write, Bash`, sem `Agent`. No Codex, permissões e ferramentas de escrita são herdadas da sessão principal; os revisores têm reduções de features suportadas, mas sua proibição de escrita é comportamental. O shell permanece disponível para leitura local. Nenhum template substitui o sandbox. Aprovação do plano não autoriza produção, publicação ou bancos reais. Os modelos são herdados por padrão; nenhuma configuração global é alterada.

Veja a [matriz de auditoria, contrato e atualização 1.1.0 → 1.2.0](docs/ai/WORKFLOW-1.2.0.md), incluindo comandos para PalavraDoSenhor sem presumir seu caminho. `AGENTS.md` e `CLAUDE.md` na raiz são entradas nativas para desenvolver esta distribuição; consumidores recebem as pontes gerenciadas já existentes.

## Testes e limites

Evidências locais anteriores foram arquivadas, com SHA-256 conferido, em
`%LOCALAPPDATA%\PersonalAIInfrastructure\audit\1.2.0\final-release-*\.ai-audit\`.
Referências históricas a `.ai-audit/` são relativas à pasta arquivada; esses
arquivos não integram a publicação. A auditoria final e sua allowlist exata ficam
na pasta `final-release-*` correspondente.

```powershell
python -B scripts/ai/validate-ai-infra.py
```

A suíte utiliza apenas distribuições, projetos e perfis sintéticos descartáveis, com registro e caches isolados. Os 68 métodos da versão 1.1.0 são preservados; regressões 1.2.0 cobrem migração, Skills, conflitos, recuperação e contratos de transparência/preflight. Resultados atuais ficam no [relatório 1.2.0](docs/ai/WORKFLOW-1.2.0.md#evidências-da-entrega).

Validação 1.1.0 em 2026-12-13: os 68 métodos foram executados em quatro lotes isolados, com **66 aprovações, zero falhas e dois skips**, todos com exit 0. Parsing PowerShell/Python, sete TOMLs, frontmatter, whitespace e `git diff --check` passaram. Os skips continuam sendo symlink (1314) e SUBST. A execução exigiu acesso normal aos handles Windows das fixtures; o ambiente restrito inicial negava esse acesso. O [guia](docs/ai/AI-PROJECT-MANAGER.md#resultado-da-versão-110-em-2026-12-13) registra evidências e limites.

Não há prova de exclusão entre sessões Windows distintas, atomicidade global ou durabilidade diante de falha física de armazenamento. Temporários e backups podem permanecer após interrupção e exigir reconciliação manual. Desativação depende de guardas comportamentais nas instruções. A descoberta histórica 1.1.0 usou provedores simulados locais, sem executar modelos. Delegações observadas nesta entrega não comprovam execução futura do fluxo nas extensões Codex e Claude Code. Não instalar em projetos reais sem revisar esses limites.
