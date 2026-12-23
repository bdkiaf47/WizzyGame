# Shared AI development rules

## Source of truth

- GitHub origin/main is the approved source of truth for shared design and integrated code. Both developers work directly on main. Use a branch and pull request only when your developer asks for one.
- Before each task, inspect the current Git status and fetched main revision. The shared Claude hook fetches automatically; other agents must run `python tools/team.py status` themselves.
- Read README.md, docs/ARCHITECTURE.md and docs/STUDIO_MCP.md. For anything that touches game design, also read the design vault as described below. Do not treat a local draft as approved.
- Never invent substantive game mechanics or present them as decided. Clarify missing requirements or limit work to infrastructure.
- If your checkout does not contain the current origin/main, integrate it safely before implementation; preserve all uncommitted work. If conflicts occur or the remote cannot be reached, stop the affected task and report. Never reset, force-push, discard changes, silently stash, or auto-resolve conflicting decisions.
- Read relevant existing systems and assigned issue/roadmap items before coding. Do not rename public interfaces or schema identifiers without a migration plan and approval.

## Design vault

The Obsidian vault at `obsidian-vault/WizzyGame` is the only source of truth for game design. There is no DESIGN.md. Repository workflow and code conventions stay in this file and `docs/`.

- Before design or implementation work, read `How this vault works.md` in the vault and follow it. Then read `Vision.md` and the notes for the task.
- Implement only from notes whose `status` is `approved` or `implemented` on approved main. If your checkout is behind or has local vault edits, read the note from the fetched revision (`git show "<revision>:obsidian-vault/WizzyGame/<path>"`).
- Never decide on your own to approve a design. A note becomes `approved` only when both developers have said yes to it. Add only your own developer's GitHub username to `approved_by`, after they explicitly approve that design.
- As each vault change is finished, summarize it, name any status changes, and ask your developer whether to commit and push. Do nothing with Git until they say yes. This applies to brainstorming notes too.
- On a yes, a change that touches only files under `obsidian-vault/` needs only that yes: fetch, integrate the latest main without losing local work, commit only the vault files, and push normally to main. If the push is rejected because main moved, fetch, integrate and retry.
- If both developers changed the same passage, show both versions and ask. Never force-push or drop the other person's edit.
- When a coding task implements a design, update that note's `implemented_in` and `status` in the same commit.

## Implementation and Studio

- Edit source under src first. For every changed managed script, determine exact instance path and class via `python tools/team.py plan`.
- Use connected Roblox Studio MCP tools (discover actual capabilities; do not invent tool names). Identify exact target place and edit mode before modifying. Use personal branch/test places; do not write to shared integration/live places unless designated and authorized.
- Create only necessary missing folders/instances. Update scripts by full path; reject ambiguous duplicates or wrong classes. Preserve unrelated instances/properties and never replace an entire service.
- Before editing existing source, compare Studio against the expected previously deployed content. If Studio differs from known baseline or there is no baseline and an existing script is different, report drift and ask whether to adopt or overwrite. Never silently overwrite Studio-only edits.
- Write complete source from repository and read back to verify content (normalize CRLF/LF only). If MCP cannot verify source or is disconnected, report the failure. Never claim applied merely because code exists locally.
- Test in a suitable development place if available: inspect output, exercise relevant flows and report actual results. Do not auto-publish, force-save shared places, or change production DataStores. Stop play mode if you started it.
- Deletions, moves, class changes, and replacement of unrelated assets require explicit approval. Document non-script instance/asset changes and how to recreate or transfer them.

## Finish each completed development task

The developers do not read code, so they cannot catch bugs by looking at a diff. Checking the code is the agent's job; trying it in Studio is theirs. For every code change:

1. Review the complete diff for bugs, broken connections to existing systems, and anything a player could exploit. Fix what you find, then review the fixes.
2. Run the relevant automated tests, and test in the developer's Studio test place as described above when it is connected.
3. Tell your developer in plain language, without code or jargon:
   - what changed
   - what you tested and what happened
   - what you could not test, and any remaining risk
   - exactly what to try in Studio and what they should see
4. Wait for them to try it. If something is wrong, fix it and start again from step 1. If it cannot be tried in Studio, say so plainly and let them decide whether to push it untested.
5. Ask whether to commit and push. Do neither until they say yes.

On a yes:

1. Identify precisely which files belong to the task. Record meaningful changes in CHANGELOG.md, and keep affected documentation accurate, including the update's note in the vault. Game updates are planned in the vault's `Project/Update roadmap.md`; ROADMAP.md covers only team setup.
2. Fetch origin and integrate any new main commits without losing local work. If they affect the same systems, test again and tell your developer before pushing.
3. Commit ONLY intended task files (explicit paths, no blanket git add -A). Never commit secrets, local settings, generated test output or credentials.
4. Push normally to origin main. Never force-push. If the push is rejected because main moved, repeat from step 2. If main requires pull requests, tell your developer instead of bypassing protection.
5. Report the commit, the Studio place and scripts verified, test results, and anything unfinished.

Changes to documentation or tools that cannot be tried in Studio skip that step, but still need a review and a yes.

Changes to saved player data need extra care, because undoing code does not repair saves. Before making one, explain the risk and how existing saves are protected, and get explicit approval.

If broken code reaches main, explain the options, then fix it or undo it with a new commit (`git revert`). Never rewrite shared history.

If your developer asks for a pull request, follow docs/PULL_REQUESTS.md. Never merge a pull request or publish a Roblox experience without authorization. Do not push incomplete or failing work unless explicitly asked, and always disclose skipped steps.
