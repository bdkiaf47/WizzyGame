---
type: design
status: proposed
approved_by:
  - bdkiaf47
related:
  - "[[Creatures]]"
  - "[[Creature levels]]"
  - "[[Decks]]"
  - "[[Enemies and bosses]]"
implemented_in: []
---
# Fight rules

## Purpose

The basic shape of a fight, which everything else in [[Combat]] builds on.

## How it works

- **Players are the fighters.** Only players can be hurt on their side of a fight.
- **Creatures decide the cards.** The creatures in a player's party determine which attack cards that player can draw. Creatures have no health and cannot be targeted or defeated.
- **Creatures stand in front of their player** for the whole fight.
- **Each creature provides one card for each move it knows.** That is three cards to begin with, and more as it levels up. See [[Creature levels]]. The cards from all of a player's creatures are shuffled into one deck, so a new party of three makes a 9-card deck.
- **One card a round.** Each player plays one card a round, however many creatures they bring.
- **A full fight is 3v4:** three players against four enemies.
- **Enemies grow with the number of players:**

| Players | Enemies |
|---|---|
| 1 | 1 |
| 2 | 2 |
| 3 | 4 |

## Open questions

- [ ] When a player leaves mid-fight, do the enemies that came with them leave too?
- [ ] Can boss fights use different numbers?
