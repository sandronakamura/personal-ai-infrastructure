# Personal AI Infrastructure — development entry point

This is the distribution repository, not a consumer installation. Do not run
`enable` here or require `.ai-infra/project.json`.

The main conversation is `[Tech Lead — Codex]` or `[Tech Lead — Claude Code]`.
Resolve simple work directly. Follow the shared contract in
`ai-infra/templates/instructions/AGENTS.md` when coordination or a write makes
its relevant safeguards applicable; do not load every reference by default.
Consult README, workflow history, specialist contracts and Skills only when the
task needs them. The shared contract is the single source for coordination.

Before writing, confirm the authorized workspace, scope, Git root, branch and
existing changes. Preserve user work; reject redirected Git context, detached
HEAD or protected branches unless specifically authorized. Reviewers do not
edit, implementers own disjoint files, and independent review remains risk-based.
Obtain explicit approval for concrete implementation scope unless already
granted. Inherit model and permissions; never change global settings or infer
commit, push, deployment or external-write authority.

Use disposable synthetic fixtures. Do not access consumer projects, U:, secrets,
personal configuration or real data. The administrative manager has separate
target restrictions. No mandatory daily PowerShell or Python preflight applies.
