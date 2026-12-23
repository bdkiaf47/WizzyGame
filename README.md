# WizzyGame

A wizard MMORPG for Roblox, built by two developers working with Claude Code. The game's design lives in the Obsidian vault at `obsidian-vault/WizzyGame`.

## Before you start work

Get the latest changes:

    git switch main
    git pull

Then open Claude Code in this folder and tell it what you want to do.

Pulling updates the files on your computer, not Roblox Studio. If the other developer changed code, ask Claude to apply the latest code to your Studio test place.

## When Claude finishes a change

1. Claude checks its own work and explains what changed in plain language.
2. For code, Claude tells you what to try in Studio. Play it and say if anything is wrong.
3. Claude asks whether to commit and push. Say yes, and it goes straight to `main`. The other developer gets it the next time they pull.

If you both changed the same thing, Claude shows you both versions and asks which to keep.

## First-time setup

1. Install Git, [GitHub CLI](https://cli.github.com/), Python 3.10 or newer, Claude Code, Obsidian and Roblox Studio.
2. Run this command in a terminal to install github cli: winget install --id GitHub.cli
3. Run `gh auth login` and sign in with your own GitHub account. You need to be a collaborator on this repository to push.
4. Run `gh repo clone bdkiaf47/WizzyGame`.
5. In Obsidian, choose **Open folder as vault** and select `obsidian-vault/WizzyGame`. Start at the Home note.
6. To let Claude work in Roblox Studio, follow [Studio setup](docs/STUDIO_MCP.md).

Claude's detailed rules are in [AGENTS.md](AGENTS.md).
