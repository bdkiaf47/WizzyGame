---
type: design
status: approved
approved_by:
  - bdkiaf47
  - MasonO47
related:
  - "[[Starting creature and cards]]"
  - "[[World Level and Character Level]]"
  - "[[Game menu]]"
implemented_in: []
---
# Deck building

## Purpose

Let players favor the cards they find most useful.

## How it works

- Players choose how many copies of each card go in their deck.
- A deck can hold at most 3 copies of the same card.
- The smallest deck is 1 card, so a player can leave moves out.
- A played card is discarded and does not come back during that fight. Other copies of it stay in the deck.
- A discarded card is gone for the rest of the fight too, the same as a played one.
- A player can run out of cards during a fight. With none left they cannot attack. They can rely on allies or on damage over time already applied, flee, or stay until they are defeated.
- The cards to choose from are the moves known by the creatures in the player's party.

## Example

A player with Pet A could keep 3 Big Hit and 3 Power Up, but only 1 Quick Hit. That makes a 7-card deck where the stronger cards come up more often, but it runs out sooner.

## Open questions

- [ ] Does the game pass automatically for a player with no cards?
- [ ] What is the largest deck allowed? Three creatures could fill 27 cards with their starting moves, and 45 with every move unlocked.
- [ ] Must every deck include a card that does damage, so nobody gets stuck?
