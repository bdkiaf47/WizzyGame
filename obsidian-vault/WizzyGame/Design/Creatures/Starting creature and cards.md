---
type: design
status: approved
approved_by:
  - both developers
related:
  - "[[Creatures]]"
  - "[[Decks]]"
  - "[[Fight rules]]"
  - "[[World Level and Character Level]]"
  - "[[Game menu]]"
implemented_in:
  - src/ReplicatedStorage/Shared/FightData.luau
  - src/ServerScriptService/Fights/FightRules.luau
  - src/ServerScriptService/Fights/FightRunner.luau
  - src/ServerScriptService/Fights/Party.luau
  - src/StarterPlayer/StarterPlayerScripts/Fight/FightScreen.luau
---
# Starting creature and cards

## Purpose

Replace the two test spell sets with creatures, starting with one. This was recorded on MasonO47's word that both developers agree.

## How it works

- A player chooses Pet A or Pet B when they join. Everyone receives Pet C later, as their second pet. More can be earned after that.
- Each creature starts with 3 moves.
- The starting deck has 3 copies of the card for each move, which is the most allowed. See [[Deck building]]. One creature with 3 moves makes a 9-card deck.
- Every starting creature has at least one move that does damage, so it can win a fight alone.
- Nothing is saved yet, so the player chooses again each time they join. The choice lasts until they leave the game.

## Placeholder creatures

Names, moves and numbers are placeholders. The moves work as described in [[First playable version#Test spells]].

| Creature | Style | Moves |
|---|---|---|
| Pet A | Attacker | Quick Hit, Power Up, Big Hit |
| Pet B | Trickster | Burn, Trap, Area Hit |
| Pet C | Protector | Quick Hit, Shield, Heal |

Group Heal is not used by any creature for now.

## Not included yet

- Earning more creatures. Bringing up to three works, but players own only their starting pet. See [[Players equip up to three pets]]
- Saving
- Changing how many copies of a card are in the deck
- Offering only Pet A and Pet B at the start. The game still offers all three.

## Open questions

- [ ] When does a player receive Pet C, and what gives it to them?
- [x] How should Pet C win alone once played cards stop coming back? → It does not need to. See [[Pet C is not a starting pet]]
- [x] Do two creatures that share a move each add 3 copies of it? → No, 3 is the most for any one card. See [[Deck building]]
