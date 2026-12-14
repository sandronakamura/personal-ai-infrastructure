# Personal AI Infrastructure

Gerenciador pessoal opt-in de infraestrutura de IA para projetos Windows, independente de qualquer aplicação. Oferece os Tech Leads Codex e Claude Code, quatro revisores e três implementadores por ferramenta, com aprovação humana antes da implementação. Cada projeto é selecionado por caminho explícito; nada é instalado automaticamente.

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

O registro padrão é `%USERPROFILE%\.ai-infra\projects.json`, fora dos projetos. `-RegistryPath` permite um registro temporário isolado. O gerenciador resolve templates pela própria localização; não consulta outro checkout. Ele não copia Skills pessoais, modifica configurações globais ou instala MCPs.

## Estrutura e documentação

```text
ai-infra/version.txt
ai-infra/templates/codex/agents/       sete agentes TOML
ai-infra/templates/claude/agents/      sete agentes Markdown
ai-infra/templates/instructions/      AGENTS.md e CLAUDE.md universais
scripts/ai/ai-infra.ps1               gerenciador
scripts/ai/validate-ai-infra.py       suíte sintética
docs/ai/AI-PROJECT-MANAGER.md          guia completo e histórico de validação
```

[Guia completo](docs/ai/AI-PROJECT-MANAGER.md): componentes, integração, hashes, locks, journal, recuperação e limitações.

Na migração 1.0.0, os 14 arquivos de origem foram preservados byte a byte. A versão 1.1.0 evolui os templates e o gerenciador conforme o fluxo abaixo. O guia mantém referências históricas ao checkout e às evidências originais, sem dependência delas em execução.

## Fluxo 1.1.0

O Tech Lead é a conversa principal e seleciona automaticamente os especialistas pertinentes, conforme os componentes ativos e as capacidades reais do runtime.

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

Os sete componentes anteriores continuam disponíveis; os três novos são selecionáveis individualmente com `enable -Components`. A primeira ativação sem seleção explícita inclui os dez componentes; instalações existentes preservam sua seleção, inclusive em `update`. Para adicionar agentes, passe a seleção completa desejada a `enable`, revise o plano e depois aplique.

Revisores Claude usam somente `Read, Grep, Glob`. Implementadores usam `Read, Grep, Glob, Edit, Write, Bash`, sem `Agent`. No Codex, permissões e ferramentas de escrita são herdadas da sessão principal; os revisores têm reduções de features suportadas, mas sua proibição de escrita é comportamental. O shell permanece disponível para leitura local. Nenhum template substitui o sandbox. Aprovação do plano não autoriza produção, publicação ou bancos reais. Os modelos são herdados por padrão; nenhuma configuração global é alterada.

Veja o [guia de atualização](docs/ai/AI-PROJECT-MANAGER.md#atualizar-omni-e-palavradosenhor) para projetos existentes.

## Testes e limites

```powershell
python -B scripts/ai/validate-ai-infra.py
```

A suíte 1.1.0 contém 68 métodos (59 preservados e nove novos) e utiliza apenas distribuições, projetos e perfis sintéticos descartáveis, com registro e caches isolados. A validação histórica da migração 1.0.0 em 2026-12-13 executou 59 métodos: 57 aprovações, zero falhas e dois skips, com exit 0 nos quatro lotes. Os skips foram symlink por erro Windows 1314 e SUBST não executado. Skips não comprovam suporte. Os 14 arquivos migrados coincidiram integralmente por SHA-256 com a origem.

Validação 1.1.0 em 2026-12-13: os 68 métodos foram executados em quatro lotes isolados, com **66 aprovações, zero falhas e dois skips**, todos com exit 0. Parsing PowerShell/Python, sete TOMLs, frontmatter, whitespace e `git diff --check` passaram. Os skips continuam sendo symlink (1314) e SUBST. A execução exigiu acesso normal aos handles Windows das fixtures; o ambiente restrito inicial negava esse acesso. O [guia](docs/ai/AI-PROJECT-MANAGER.md#resultado-da-versão-110-em-2026-12-13) registra evidências e limites.

Não há prova de exclusão entre sessões Windows distintas, atomicidade global ou durabilidade diante de falha física de armazenamento. Temporários e backups podem permanecer após interrupção e exigir reconciliação manual. Desativação depende de guardas comportamentais nas instruções. A descoberta nativa foi verificada com provedores simulados locais; nenhum modelo executou tarefas e nenhum subagente foi iniciado ou utilizado. Não instalar em projetos reais sem revisar esses limites.
