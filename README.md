# Personal AI Infrastructure

Gerenciador pessoal opt-in de infraestrutura de IA para projetos Windows, independente de qualquer aplicação. Oferece os Tech Leads Codex e Claude Code, quatro especialistas por ferramenta e instruções compartilhadas. Cada projeto é selecionado por caminho explícito; nada é instalado automaticamente.

## Requisitos

- Windows PowerShell 5.1 Desktop/.NET Framework. PowerShell 7 não está validado e é recusado nesta versão.
- Python 3.11 ou superior, somente para executar os testes; nenhuma dependência Python adicional.
- Descoberta e execução nativas dos especialistas dependem das configurações existentes do Codex/Claude e ainda precisam de validação própria.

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
ai-infra/templates/codex/agents/       quatro especialistas TOML
ai-infra/templates/claude/agents/      quatro especialistas Markdown
ai-infra/templates/instructions/      AGENTS.md e CLAUDE.md universais
scripts/ai/ai-infra.ps1               gerenciador
scripts/ai/validate-ai-infra.py       suíte sintética
docs/ai/AI-PROJECT-MANAGER.md          guia completo e histórico de validação
```

[Guia completo](docs/ai/AI-PROJECT-MANAGER.md): componentes, integração, hashes, locks, journal, recuperação e limitações.

Os 14 arquivos migrados foram preservados byte a byte. O guia mantém referências históricas ao checkout e às evidências de desenvolvimento originais. Essas referências não são dependências de execução; as evidências antigas não são distribuídas aqui.

## Testes e limites

```powershell
python -B scripts/ai/validate-ai-infra.py
```

A suíte contém 59 métodos e utiliza apenas distribuições, projetos e perfis sintéticos descartáveis, com registro e caches isolados. A validação da migração em 2026-12-13 executou os 59 métodos: 57 aprovações, zero falhas e dois skips, com exit 0 nos quatro lotes. Os skips foram symlink por erro Windows 1314 e SUBST não executado. Skips não comprovam suporte. Os 14 arquivos migrados coincidiram integralmente por SHA-256 com a origem.

Não há prova de exclusão entre sessões Windows distintas, atomicidade global ou durabilidade diante de falha física de armazenamento. Temporários e backups podem permanecer após interrupção e exigir reconciliação manual. Desativação depende de guardas comportamentais nas instruções; descoberta e execução nativas continuam pendentes. Não instalar em projetos reais sem revisar esses limites.
