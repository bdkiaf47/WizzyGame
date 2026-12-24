---
type: design
status: approved
approved_by:
  - both developers
related:
  - "[[Interface]]"
  - "[[Starting creature and cards]]"
implemented_in:
  - src/StarterPlayer/StarterPlayerScripts/Interface
  - src/StarterPlayer/StarterPlayerScripts/Fight/FightScreen.luau
  - src/ServerScriptService/Fights/Party.luau
---
# Game menu

## Purpose

One simple menu for looking at your character and your deck. This was recorded on MasonO47's word that both developers agree.

## How it works

- **Choosing a creature:** the first screen shows the two starting creatures with their moves. The game still shows three. The player picks one. This replaces the choice between Attack and Support.
- **Opening the menu:** a button on the left of the screen, or the M key. The same key or an X closes it.
- **During a fight:** the menu closes and its button is hidden.
- **Character tab:** the player's avatar, name, health and three creature slots. Slots without a creature are shown as empty.
- **Pets tab:** three slots and the pets the player owns. The player picks a slot, then a pet to put in it. A pet that is already in another slot swaps places. The last pet cannot be removed. Pets cannot be changed during a fight. See [[Players equip up to three pets]].
- **Deck tab:** one card for each move, with its energy cost, its effect, the pet it comes from and how many copies are in the deck, plus the deck's total. Players can look at the deck but not change it yet. Changing it is described in [[Deck building]].

```
+--------------------------------------+
| [Character] [Pets] [Deck]          X |
|  Your pets' cards          9 cards   |
|  +---------+ +---------+ +---------+ |
|  |Quick Hit| |Power Up | | Big Hit | |
|  |1 energy | |1 energy | |3 energy | |
|  |   x3    | |   x3    | |   x3    | |
|  +---------+ +---------+ +---------+ |
+--------------------------------------+
```

## Approaches considered

- **Extend the current screen code (chosen):** keeps the look and the small-screen scaling we already have.
- **Build the menu by hand in Studio:** easier to restyle by eye, but Git would not track it.

## Open questions

- [ ] Which other tabs do we want later?
