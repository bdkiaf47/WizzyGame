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
- **Players and enemies stand in two arcs** facing each other along the edge of the fight circle. Seen from behind the players, the three player spots curve along the bottom and the four enemy spots along the top. The first player to join takes the left spot, the next the middle and the third the right. The circle leaves clear space between everyone, including three pets around each player.
- **Creatures stand around their player** for the whole fight: the first to the left, the second to the right and the third behind.
- **The creature whose card is played acts.** It moves to the center, attacks the enemy and returns to its spot. If two creatures share a move, the one in the earlier slot acts.
- **Each move a creature knows adds cards to the deck.** Players choose how many copies of each, up to a limit. See [[Deck building]]. Players can teach creatures more moves. See [[World Level and Character Level]]. The cards from all of a player's creatures are shuffled into one deck.
- **One card a round.** Each player plays one card a round, however many creatures they bring.
- **Enemies stay when a player leaves** mid-fight, even if the remaining players are outnumbered.
- **A full fight is 3v4:** three players against four enemies.
- **Enemies grow with the number of players:**

| Players | Enemies |
|---|---|
| 1 | 1 |
| 2 | 2 |
| 3 | 4 |

## Open questions

- [x] If two creatures share a move, which one steps forward when that card is played? → The one in the earlier slot. See [[Players equip up to three pets]]
- [ ] Can boss fights use different numbers?
