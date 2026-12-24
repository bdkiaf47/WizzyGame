---
type: design
status: approved
approved_by:
  - bdkiaf47
  - MasonO47
related:
  - "[[Creatures]]"
  - "[[World Level and Character Level]]"
  - "[[Starting creature and cards]]"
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
- **Each move a creature knows adds cards to the deck.** Players choose how many copies of each, up to a limit. See [[Deck building]]. Players can teach creatures more moves. See [[World Level and Character Level]]. The cards from all of a player's creatures are shuffled into one deck.
- **One card a round.** Each player plays one card a round, however many creatures they bring.
- **A full fight is 3v4:** three players against four enemies.
- **Enemies grow with the number of players:**

| Players | Enemies |
|---|---|
| 1 | 1 |
| 2 | 2 |
| 3 | 4 |

## Open questions

- [ ] When a player leaves mid-fight, do the enemies that came with them leave too? MasonO47 proposes no: the enemies stay, even if the remaining players are outnumbered.
- [ ] Can boss fights use different numbers?
