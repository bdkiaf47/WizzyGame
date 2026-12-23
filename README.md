# Roblox RPG — AI Team Starter

A game-agnostic collaboration starter for Claude Code, GitHub, and Roblox Studio MCP. No Rojo or gameplay code is included. The game's design lives in the Obsidian vault at `obsidian-vault/WizzyGame`.

## 1. Install and connect (each teammate)

- Git, GitHub CLI (`gh`), Python 3.10+ (the `python` command must work), Claude Code, Roblox Studio. On Windows install the CLI with `winget install --id GitHub.cli --exact` or use https://cli.github.com/.
- Clone the private repository using GitHub Desktop or Git. Use each person's own GitHub and Claude credentials. Run `gh auth login` and `gh auth status` in each developer's terminal, then confirm `gh repo view` from the clone works. Never share or commit credentials.
- Enable Studio MCP in Roblox Studio and connect Claude Code using the Studio-provided configuration. See https://create.roblox.com/docs/studio/mcp.
- In a terminal from the repository root run `claude mcp list`, then launch `claude` and approve the project only after reviewing its files. Ask Claude to identify the connected Studio place and list services. Do not grant blanket approval to unrelated operations.
- Test the local tools with `python tools/team.py status` and `python tools/team.py plan`.

## 2. Initialise the shared repository (owner only)

Copy this package's contents, including hidden dot-files, into a NEW or existing reviewed repository root. Avoid overwriting existing instructions/settings without merging them intentionally. The initial branch is expected to be named main.

For a brand-new empty GitHub repository, run:

    git init -b main
    git add .
    git commit -m "Initialize AI team development workflow"
    git remote add origin https://github.com/OWNER/REPO.git
    git push -u origin main

If the remote already contains files, clone it instead and integrate the starter there. Invite collaborators; protect main and require pull requests if available.

## 3. Everyday development

    git switch main
    git pull --ff-only
    git switch -c feature/your-name/task-name
    claude

Example task: "Implement the agreed spell configuration in src, then apply the changed scripts to my development place using Studio MCP, verify them, test, push the task branch, and create or update its pull request."

Before every new prompt Claude's shared hook fetches origin/main and reports its revision, whether the design vault is on main, local branch divergence, and worktree status. It does NOT silently merge, reset, edit, or stash files. If a branch is behind, stop implementation and safely integrate main after committing or otherwise protecting work. Resolve conflicts with the team. An offline fetch blocks the prompt; fix Git/auth/network and retry. The hook expects a remote branch named main and an initial push.

Claude reads approved designs from the vault on main, not from unapproved drafts. Where the vault has no approved design, only infrastructure, exploratory prototypes explicitly requested, and agreed scoped work should proceed.

To read or edit the design, choose "Open folder as vault" in Obsidian and select `obsidian-vault/WizzyGame`, then start at the Home note. When Claude changes the vault, it asks before committing, then pushes vault-only changes straight to main. If main is protected, those changes go through a pull request instead.

During a coding task Claude uses the repository as the source of truth; it edits source first, applies changes using Studio MCP, reads the exact script back to verify, tests where practical, updates status, commits only task files, pushes the feature branch, and creates or updates its pull request itself. See [Pull request workflow](docs/PULL_REQUESTS.md). It must report any failed or unperformed step, not claim completion.

## 4. Integrate and deploy

Claude creates or updates pull requests after each completed task; a reviewer checks and authorizes integration into main. Claude may perform the merge only when authorized and required checks/reviews are satisfied. A designated integration developer pulls main into a separate clean checkout/test place, runs the plan and asks Claude to reconcile the merged sources into Studio using MCP. A Git merge does NOT automatically update Studio or publish a Roblox experience. Do not let different branches write to the same live Team Create place concurrently.

See [Studio MCP workflow](docs/STUDIO_MCP.md) for exact mapping and deployment policy, [Architecture](docs/ARCHITECTURE.md) for layout, and [ROADMAP.md](ROADMAP.md) for initial coordination milestones.

## 5. Useful commands

    python tools/team.py status
    python tools/team.py plan
    python tools/team.py plan --base <last-deployed-commit>

The plan emits JSON with filesystem paths, Roblox service/instance paths, expected classes and source hashes. The optional base marks changed scripts and lists removal candidates for explicit review. It does not change Studio. Claude must make and verify the MCP operations. The tool accepts only UTF-8 .lua/.luau source in mapped folders.

No detailed game design is decided yet. Design decisions are made and recorded in the vault.

## Local validation

Run `python -B -m unittest discover -s tests -v` to exercise mapping, drift detection and Git refresh against disposable local repositories. The transport test may skip if the host sandbox blocks Git's shell. Test your actual GitHub and MCP connections on your own development place before relying on automation.
