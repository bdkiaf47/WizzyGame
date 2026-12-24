---
type: guide
---
# How this vault works

These rules apply to both developers and to their AI agents.

## What counts as decided

Every design note has a `status` property:

| Status | Meaning | Can we build from it? |
|---|---|---|
| `idea` | Brainstorming. Anyone can add one. | No |
| `proposed` | Specific enough to agree or disagree with | No |
| `discussing` | We are actively working through it | No |
| `approved` | Both developers agreed | Yes |
| `implemented` | Approved, and working in the game | Yes |
| `rejected` | We decided against it. Kept so we remember why. | No |
| `superseded` | Replaced by a newer note, which it links to | No |

A note is authoritative only when all of these are true:

- Its status is `approved` or `implemented`.
- That version is on the `main` branch on GitHub.
- It is not a proposal or a decision. Those record how and why we chose something; the design note says what the design is.

Anything under an "Open questions" heading is undecided, even in an approved note. A note with no status, such as an area page or this guide, contains no game rules.

## Where things go

| Folder | What belongs there |
|---|---|
| `Ideas` | Loose thoughts. New notes land here by default. |
| `Proposals` | A choice between options, or a change to something already approved |
| `Decisions` | One note per important decision, with the reason |
| `Design` | How the game plays |
| `World` | Places, characters and story |
| `Presentation` | Art, effects, audio and interface |
| `Technical` | How approved designs are built in Roblox |
| `Project` | Update roadmap, open questions and glossary |
| `Tables` | Live tables built from note properties |
| `Templates` | Starting points for new notes |

Each area has its own folder and an area page of the same name, such as [[Combat]]. New notes go in the folder of the area they belong to, and the area page lists them automatically.

## Adding a note

1. Search first. If a note already covers the subject, extend it.
2. Create the note in the right folder and run **Templates: Insert template** from the command palette.
3. Give it a unique, plain name, such as `Shield` rather than `Status effect 3`.
4. Fill in what you know and leave the rest blank. Do not guess values to complete a template.
5. Link to related notes with `[[Note name]]`, including inside properties: `creature_type: "[[Name of type]]"`.

Write each fact in one place and link to it from everywhere else. If an attack applies a status effect, the attack links to the effect and does not explain it again.

## How something becomes approved

1. Write it up and set the status to `proposed`.
2. Each developer who agrees has their GitHub username added to `approved_by`.
3. When both usernames are there, set the status to `approved`.
4. For an important choice, add a note from the Decision template that explains why.
5. Tick off any open question it answers and link the answer: `- [x] The question → [[The answer]]`.

[[Design status.base#Waiting for approval|Waiting for approval]] shows notes that one of us has approved and the other has not.

## Planning updates

The [[Update roadmap]] sets the order we build in, and each update has a note in `Project/Updates`. An update's note says what is included and links to the designs. The rules themselves stay in the notes for their area, so an update never repeats them.

## Changing something already approved

1. Create a note from the Proposal template and link the design it would change.
2. Once both developers approve it, update the design note itself and set the proposal to `approved`.
3. If the design was already `implemented`, set it back to `approved` until the game matches.
4. Record the change in a decision note.

Fixing a typo or adding a link does not need a proposal.

## Rules for AI agents

- Build only from authoritative notes. If what you need is missing or undecided, say so and ask.
- Never invent game design and present it as decided. Suggestions go in as `idea` or `proposed`.
- Never decide on your own to set a note to `approved`. Add only your own developer's username to `approved_by`, and only after they say yes to that specific design.
- If two notes contradict each other, or the game contradicts a note, report it. Do not pick one silently.
- When you rename or move a note outside Obsidian, update every link to it.
- When code implements a design, list the source files under `implemented_in` and set the status to `implemented` once it is tested.

## Saving changes to GitHub

After each finished change to the vault, the agent:

1. Summarizes what changed and points out any status changes.
2. Asks its developer whether to commit and push.
3. On a yes, gets the latest `main`, commits only the vault files, and pushes.

If both developers edited the same passage, the agent shows both versions and asks. It never overwrites the other person's work. The exact Git rules are in `AGENTS.md` at the root of the repository.

We share the vault only through GitHub. Do not also turn on Obsidian Sync, because the two can conflict. We use only Obsidian's built-in plugins, so there is nothing extra to install.
