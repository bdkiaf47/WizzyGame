---
type: update
update: 4
status: idea
approved_by: []
goal: "Let players build their own deck and keep it when they leave"
size: Large
builds_on:
  - "[[Update 3 - Schools of magic]]"
implemented_in: []
---
# Update 4 - Decks and saved progress

**Goal:** Let players build their own deck and keep it when they leave.

Deck building is the main strategy between fights. Saving comes with it because a deck is the first thing players would be upset to lose, and every later update adds more to save.

## What players will notice

- A spell collection showing the spells you own
- A deck builder with clear limits
- Several saved decks to switch between, if we want them
- Your school, spells and decks are still there next time you play

## Decide first

- Deck size, copies per spell, hand size, and what happens when the deck runs out. See [[Decks]].
- Whether players can save more than one deck. See [[Decks]].
- How many spells players start with, and how they get more before leveling exists. See [[Spells]].
- What is saved for each player, and what happens if loading fails. See [[Technical design]].

## Build steps

Each step ends with something we can try.

1. Write down exactly what is saved, before building any of it
2. Build saving and loading, and test leaving, crashing and rejoining
3. Use the player's own deck in fights
4. Build the collection and deck builder screens, including on phones
5. Check that a bad deck cannot get a player stuck

## Not in this update

- Trading spells
- Upgrading spells
- Equipment that changes decks

## Done when

- Leaving and rejoining never loses anything
- Building a deck makes sense without instructions
- At least two clearly different decks work well for each school
- A player whose data fails to load is told, and nothing is overwritten
