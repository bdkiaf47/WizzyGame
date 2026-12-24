---
type: update
update: 5
status: idea
approved_by: []
goal: "Let players gain creatures, choose their party and keep it when they leave"
size: Large
builds_on:
  - "[[Update 4 - Creature variety]]"
implemented_in: []
---
# Update 5 - Collecting and saved progress

**Goal:** Let players gain creatures, choose their party and keep it when they leave.

Choosing a party is the main strategy between fights. Saving comes with it because creatures are the first thing players would be upset to lose, and every later update adds more to save.

## What players will notice

- A way to gain new creatures
- A collection showing the creatures you own
- A screen for choosing which creatures to bring, up to three
- Control over your cards, if we decide decks are built by hand
- Your creatures and party are still there next time you play

## Decide first

- How players get creatures. This shapes the whole game. See [[Creatures]].
- The first creature, and whether players choose it. See [[Creatures]].
- Whether players build decks by hand, with which limits, or creatures bring fixed cards. See [[Decks]].
- Whether players can save more than one party. See [[Decks]].
- What is saved for each player, and what happens if loading fails. See [[Technical design]].

## Build steps

Each step ends with something we can try.

1. Write down exactly what is saved, before building any of it
2. Build saving and loading, and test leaving, crashing and rejoining
3. Choosing a first creature
4. Gaining more creatures
5. Build the collection and party screens, including on phones
6. Check that a bad party cannot get a player stuck

## Not in this update

- Trading creatures
- Upgrading attacks
- Equipment

## Done when

- Leaving and rejoining never loses anything, and never duplicates a creature
- Choosing a party makes sense without instructions
- Gaining a new creature feels exciting
- A player whose data fails to load is told, and nothing is overwritten
