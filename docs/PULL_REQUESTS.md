# Optional pull request workflow

Work normally goes straight to main, as described in AGENTS.md. Use this workflow only when a developer asks for a pull request, for example for a large or risky change. Claude then opens and updates it; the developer does not have to.

## One-time developer setup

Install GitHub CLI: on Windows use `winget install --id GitHub.cli --exact` or https://cli.github.com/. Run `gh auth login`, then `gh auth status`. From the repository root, run `gh repo view` to verify access. Authenticate with the developer's own GitHub account, not shared tokens. See https://cli.github.com/manual/gh_auth_login.

## Opening or updating a pull request

1. Check `git status`, current branch, `git remote get-url origin` and latest approved main. Confirm that origin is the intended shared GitHub repo and that the branch is a feature branch, NOT main, and not a detached HEAD. Review commits and checks. Push normally (no force).
2. Determine the verified OWNER/REPO from origin and the exact feature branch name. Search for an existing open PR for this head and base main:

       gh pr list --repo OWNER/REPO --head FEATURE_BRANCH --base main --state open --json number,url,headRefName,headRepositoryOwner,isCrossRepository,isDraft

   Inspect the results; only match the actual same-repository branch. If ambiguous, stop and report rather than create duplicates.

3. If exactly one matching open PR exists, do not create another. The push already updates its commits. Review the existing title/body; update stale task summaries with `gh pr edit PR_NUMBER --repo OWNER/REPO --body-file PATH_TO_REVIEWED_BODY` only after preserving all human-authored notes and unrelated content. If unclear, add a concise status comment instead. Do not change the base, head, or draft state without authorization.
4. If no matching open PR exists, create one using:

       gh pr create --repo OWNER/REPO --base main --head FEATURE_BRANCH --title "Concise feature title" --body-file PATH_TO_REVIEWED_BODY

   Replace placeholders with the verified values. Use an untracked temporary file outside the repo for the PR body and remove it afterward. Include actual scope, tests, Studio verification, limitations and integration notes (see the template). Do not fabricate passed checks or reveal secrets. The source branch must already be pushed; never create forks or push to other destinations automatically. If GitHub reports an existing PR, look it up and verify it instead of retrying creation blindly.

5. Verify using:

       gh pr view PR_NUMBER_OR_URL --repo OWNER/REPO --json number,url,state,baseRefName,headRefName,headRepositoryOwner,isCrossRepository,isDraft,mergeStateStatus

   Verify this is the intended branch and base, state OPEN, and URL. Report it and the actual merge/check status. If a creation result is uncertain, list PRs before retrying. Do not claim PR delivery if it failed.

## Review and merge

A PR is not a merge or a deployment. A developer's request for a pull request authorizes opening and updating it. A separate reviewer or designated integration owner may ask Claude to review the diff, run relevant tests, and merge the exact approved PR once checks and required review conditions pass. Claude must not approve its own PR as a substitute for a required independent review, bypass branch protections, force-push, or merge/publish without authorization.

If a PR has merge conflicts, report affected files, preserve work, and wait for clarification on ambiguous or conflicting decisions. On a subsequent fix, push to the existing feature branch and update its existing PR. Never create PRs for ordinary chat, read-only work, or incomplete work unless requested.

## If GitHub is unavailable

Do not skip PR creation quietly or claim the task fully delivered. Report the commit/branch and actual blocker (CLI not installed, authentication, permissions, network, checks or conflicts), and resume the operation once resolved.
