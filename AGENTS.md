# Shared AI development rules

## Source of truth

- GitHub origin/main is the approved source of truth for shared design and integrated code. Work on an assigned feature branch, not directly on main. The one exception is a vault-only change, described under Design vault below.
- Before each task, inspect the current Git status and fetched main revision. The shared Claude hook fetches automatically; other agents must run `python tools/team.py status` themselves.
- Read README.md, docs/ARCHITECTURE.md and docs/STUDIO_MCP.md. For anything that touches game design, also read the design vault as described below. Do not treat a local draft as approved.
- Never invent substantive game mechanics or present them as decided. Clarify missing requirements or limit work to infrastructure.
- If the branch does not contain the current approved main, integrate it safely before implementation; preserve all uncommitted work. If conflicts occur or the remote cannot be reached, stop the affected task and report. Never reset, force-push, discard changes, silently stash, or auto-resolve conflicting decisions.
- Read relevant existing systems and assigned issue/roadmap items before coding. Do not rename public interfaces or schema identifiers without a migration plan and approval.

## Design vault

The Obsidian vault at `obsidian-vault/WizzyGame` is the only source of truth for game design. There is no DESIGN.md. Repository workflow and code conventions stay in this file and `docs/`.

- Before design or implementation work, read `How this vault works.md` in the vault and follow it. Then read `Vision.md` and the notes for the task.
- Implement only from notes whose `status` is `approved` or `implemented` on approved main. If your checkout is behind or has local vault edits, read the note from the fetched revision (`git show "<revision>:obsidian-vault/WizzyGame/<path>"`).
- Never decide on your own to approve a design. A note becomes `approved` only when both developers have said yes to it. Add only your own developer's GitHub username to `approved_by`, after they explicitly approve that design.
- As each vault change is finished, summarize it, name any status changes, and ask your developer whether to commit and push. Do nothing with Git until they say yes. This applies to brainstorming notes too.
- On a yes, a change that touches only files under `obsidian-vault/` goes straight to main without a pull request: fetch, integrate the latest main without losing local work, commit only the vault files, and push normally. If the push is rejected because main moved, fetch, integrate and retry. If main requires pull requests, use a branch and a pull request instead of bypassing protection.
- If both developers changed the same passage, show both versions and ask. Never force-push or drop the other person's edit.
- When a coding task implements a design, update that note's `implemented_in` and `status` in the same feature branch and pull request.

## Implementation and Studio

- Edit source under src first. For every changed managed script, determine exact instance path and class via `python tools/team.py plan`.
- Use connected Roblox Studio MCP tools (discover actual capabilities; do not invent tool names). Identify exact target place and edit mode before modifying. Use personal branch/test places; do not write to shared integration/live places unless designated and authorized.
- Create only necessary missing folders/instances. Update scripts by full path; reject ambiguous duplicates or wrong classes. Preserve unrelated instances/properties and never replace an entire service.
- Before editing existing source, compare Studio against the expected previously deployed content. If Studio differs from known baseline or there is no baseline and an existing script is different, report drift and ask whether to adopt or overwrite. Never silently overwrite Studio-only edits.
- Write complete source from repository and read back to verify content (normalize CRLF/LF only). If MCP cannot verify source or is disconnected, report the failure. Never claim applied merely because code exists locally.
- Test in a suitable development place if available: inspect output, exercise relevant flows and report actual results. Do not auto-publish, force-save shared places, or change production DataStores. Stop play mode if you started it.
- Deletions, moves, class changes, and replacement of unrelated assets require explicit approval. Document non-script instance/asset changes and how to recreate or transfer them.

## Finish each completed development task

1. Review `git status`, diffs and tests. Identify precisely which files belong to the task.
2. Record meaningful changes in CHANGELOG.md and update any affected technical documentation. Keep ROADMAP.md in sync with actual progress.
3. Re-fetch origin and check whether main changed; if stale or conflicts appear, report and safely reconcile before publishing.
4. Commit ONLY intended task files (explicit paths, no blanket git add -A). Never commit secrets, local settings, generated test output or credentials.
5. Push the current feature branch to origin (normal push, never force; do not push main). If the branch has no upstream use `git push -u origin HEAD`. Review the commits being pushed first; report failures and do not overwrite remote history.
6. Immediately after a successful feature-branch push, open or update its pull request yourself using the authenticated GitHub CLI (`gh`). Read docs/PULL_REQUESTS.md for the exact procedure. Do not leave PR creation to a human. Reuse one open PR per task branch and target approved main; verify the PR URL, base, head, and actual state. Include scope, tests, Studio verification, known limitations and integration steps. If GitHub CLI or permission is unavailable, report the blocker and mark the task as not fully delivered.
7. Report the branch, commit hash, PR URL/state, exact Studio target, which sources verified, test status, remaining work, and integration status.

Except for vault changes your developer approved (see Design vault), do not commit/push just for conversation, brainstorming, read-only review, or incomplete/failed work unless explicitly requested. Never merge a pull request or publish a Roblox experience without authorization. PR creation/update is part of authorized completed implementation work; no additional user instruction is required to open it. Draft PRs for incomplete work only when requested. Role-specific authorization and human changes take precedence over automation; always disclose skipped steps.
