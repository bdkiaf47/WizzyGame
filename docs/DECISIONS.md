# Decisions and open questions

Record team-approved technical and workflow decisions here (date, decision, rationale, owner, affected documents). Game design decisions belong in the vault, in `obsidian-vault/WizzyGame/Decisions`.

## Starter conventions

- Integrated source is versioned in GitHub main.
- Feature branches are reviewed before integration.
- Roblox Studio MCP is the deployment interface; the repository contains source-to-instance mapping conventions.

## 2026-12-23: Obsidian vault is the design source of truth

- Decision: `obsidian-vault/WizzyGame` replaces the planned DESIGN.md. It is shared only through GitHub and uses only Obsidian's built-in plugins.
- Decision: agents commit and push vault changes as they happen, after asking their developer. Vault-only changes go straight to main; code still goes through pull requests.
- Rationale: one connected place for both developers and their agents to develop the design, without approving it by accident.
- Affected documents: AGENTS.md, README.md, ROADMAP.md, tools/team.py, tests/test_team.py.

## Open

- Studio integration place owner and publishing policy.
- Testing, asset sharing, and non-script instance transfer workflow.
