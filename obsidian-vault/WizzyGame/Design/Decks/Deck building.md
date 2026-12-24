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
- A player can run out of cards during a fight.
- The cards to choose from are the moves known by the creatures in the player's party.

## Example

A player with Pet A could keep 3 Big Hit and 3 Power Up, but only 1 Quick Hit. That makes a 7-card deck where the stronger cards come up more often, but it runs out sooner.

## Open questions

- [ ] What can a player do once they have no cards left? Being decided in [[Decide what happens with no cards left]]
- [ ] Does a card thrown away with the Discard button also stay gone for the fight? Being decided in [[Decide what happens with no cards left]]
- [ ] What is the largest deck allowed? Three creatures could fill 27 cards with their starting moves, and 45 with every move unlocked.
- [ ] Must every deck include a card that does damage, so nobody gets stuck?
