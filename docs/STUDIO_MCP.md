# Roblox Studio MCP deployment workflow

This workflow uses Git and Studio MCP only. There is no background Studio synchronization daemon or Rojo project.

## Connect

Use the official Studio MCP setup of your installed Studio version (https://create.roblox.com/docs/studio/mcp). Each developer configures their own Claude Code connection and credentials. No machine-specific .mcp.json is shipped. Verify with `claude mcp list` from the trusted checkout and a read-only request to inspect Studio. A connection listing alone does not prove Claude can edit or test.

## Apply repository source

1. Ensure intended development/test place and edit mode. Verify place name and identity via the available tools; if multiple sessions or uncertain identity, ask the developer.
2. Run `python tools/team.py plan` from the checkout. For an integration update with a known previous deployment, `python tools/team.py plan --base <commit>` identifies changed/added sources and removal candidates. Compare all relevant source paths to actual Studio; a plan is not a proof of synchronization.
3. For each intended source, inspect exact service, parent, name, and class in Studio. If script exists, verify the prior content matches known baseline or current source. If drifted, preserve current Studio state and obtain a decision before changing. If no known baseline and content differs, do not overwrite.
4. Create missing parent Folders only if the architecture calls for Folders; do not guess ScreenGui/Model/etc. Create missing target script with the planned class. Write entire UTF-8 source using MCP's supported script editor/write facility. Never run unreviewed generated deployment code against a place.
5. Read back script source with MCP and compare normalized LF text exactly. Do not rely solely on a successful edit response. If no read-back capability, mark unverified and stop before claiming deployment complete.
6. Never auto-delete scripts from the removal candidate list or resolve class/path conflicts by replacement. Review approved migrations individually.
7. Run scoped tests in the dev place, inspect output, and document failures. Do not access production DataStores or grant unneeded permissions.
8. Report target place, Git commit/worktree status, attempted/verified scripts, source mismatches and test result. For the integration owner, record the last verified deployed commit in the local deployment log or team issue. Save/publish only as separately authorized.

## Studio-only changes

Source changes made in Studio must be exported/reconciled to src before commit, with approval for conflicts. For GUI objects, assets and environment edits, document reproducible changes (or transfer reviewed model/place artifacts intentionally); broad place snapshots are not part of normal Git source commits. Preserve other contributors' work.

## Suggested Claude request

"Fetch the approved main revision, inspect my own development place with Roblox MCP and reconcile the relevant src scripts using the plan. Check for existing drift first. Preserve unrelated objects, read back exact source, test and report. Do not publish or touch the shared integration place."

## Suggested integration request

"In the designated integration test place only, reconcile the clean latest main checkout against the last verified deployment commit. Use the plan, check drift, apply safe additions/updates, and read back each changed source. Report removal candidates for review and test. Do not publish."
