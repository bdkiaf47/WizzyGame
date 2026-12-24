---
type: design
update: 1
goal: "Find out whether a fight is fun, alone and with a friend"
size: Medium
status: proposed
approved_by: []
related:
  - "[[Combat]]"
  - "[[Attacks]]"
  - "[[Decks]]"
  - "[[Enemies and bosses]]"
implemented_in:
  - src/ReplicatedStorage/Shared/FightData.luau
  - src/ServerScriptService/Fights
  - src/ServerScriptService/Main.server.luau
  - src/StarterPlayer/StarterPlayerScripts/Fight
---
# First playable version

Also called "Update 1" on the [[Update roadmap]]. Built and playable.

> [!note] Built before we changed direction
> This version has the player casting spells as a wizard. We have since [[Change from wizards to creatures|changed to creatures]]. The two spell sets below have been replaced by [[Starting creature and cards]]. The rest of this note still describes what is in the game today.

## Purpose

Answer one question before we build anything bigger: **is a fight fun, alone and with a friend?**

Everything here applies only to this version. It does not settle the final rules, schools, spells or numbers for the full game. All names and numbers are placeholders chosen so we have something to try.

## What a player can do

1. Join a small outdoor area and walk around in third person.
2. Pick one of two test spell sets.
3. Walk up to an enemy to start a fight on that spot.
4. Choose spells from cards and watch them happen in the 3D world.
5. Win or lose, return to walking around, and fight again.

A friend can watch the fight from nearby or walk in and join it.

## How a fight works

### Starting and joining

- Walking close to an enemy moves the player and the enemy into fighting positions.
- One player faces one enemy. If a second player walks in, they join at the start of the next round and bring in a second enemy.
- Two players is the limit for this version.

### Each round

1. Each player gains 1 energy and refills their hand to 5 cards.
2. Everyone has 30 seconds to choose at the same time: cast one spell and pick its target, or pass to save energy. Unwanted cards can be discarded while choosing.
3. Players' spells play out one at a time, in the order the players joined.
4. Enemies act one at a time.

If time runs out, the player passes. The round moves on early once everyone has chosen.

### Energy

Energy pays for spells. Players start each fight with none, gain 1 each round including the first, and can save up to 6.

### Cards

Each spell set is a fixed deck of 15 cards: 3 copies of each of its 5 spells. When the deck runs out, used and discarded cards are shuffled into a new one. Building your own deck comes later.

### Damage

Spells always hit and always do the listed amount. There are no critical hits, resistances or weaknesses yet.

### Winning, losing and leaving

- Players win when every enemy is defeated.
- A player at 0 health is out until the fight ends. The fight is lost when every player is out.
- A player can leave the fight while choosing.
- Afterward, health is fully restored. Players who lost or left return to the starting point. There is no other penalty and no reward yet.

## Test spells

Every player has 100 health. Placeholder names describe what a spell does; they are not our real spell names.

### Attack set

| Spell | Energy | Effect |
|---|---|---|
| Quick Hit | 1 | 15 damage to one enemy |
| Power Up | 1 | Your next damage spell does 50% more |
| Area Hit | 2 | 20 damage to every enemy |
| Burn | 2 | 10 damage to one enemy at the end of each round, for 4 rounds |
| Big Hit | 3 | 55 damage to one enemy |

### Support set

| Spell | Energy | Effect |
|---|---|---|
| Quick Hit | 1 | 15 damage to one enemy |
| Shield | 1 | Halves the next hit one player takes |
| Trap | 1 | The next hit on one enemy does 50% more |
| Heal | 2 | Restores 35 health to one player |
| Group Heal | 3 | Restores 25 health to every player |

Power Up and Trap can both apply to the same hit. Burn is not affected by either. Casting the same effect again on the same target has no extra benefit; it only restarts Burn's 4 rounds.

These two sets are not our schools. They let us test attacking, supporting and combining the two.

## Test enemy

One enemy type with 70 health. It repeats a three-round pattern: a light hit for 8, another light hit for 8, then a heavy hit for 20. It targets a random player each time. It visibly charges up during the second round, so players can prepare for the heavy hit.

In a rough simulation, simple solo play nearly always won, in about 7 rounds with the attack set and 9 with the support set. Two-player fights were not simulated. Real playtesting decides the final numbers.

## What it looks like

- Standard Roblox avatars and simple scenery.
- One casting animation, with a different simple 3D effect for each spell.
- Health, energy, active effects and the round timer are always visible.
- Cards sit along the bottom of the screen and never cover the fight.
- We test on a computer first.

## Not in this version

Quests, story, equipment, shops, currency, leveling, saved progress, real schools, deck building, bosses, dungeons, and anything in [[Supplementary systems]].

## Build order

Each step ends with something we can try.

1. The area, the enemy, and moving into fighting positions
2. Rounds, cards, energy, and one working spell
3. The remaining spells, and winning and losing
4. A second player joining, and others watching
5. Effects, animations and a clearer screen
6. Playing it repeatedly and adjusting the numbers

## How we know it worked

- Both of us can finish a fight alone with either set, and together with one of each.
- We can tell what happened each round without asking Claude.
- Choosing between casting now and saving energy feels like a real decision.
- Playing together feels different from playing alone.
- We want to play another fight.

## Open questions

- [ ] Is 30 seconds the right time to choose?
- [ ] Should a joining player bring in another enemy, or make the fight easier?
- [ ] Does it matter to us that phones and tablets come later, given how many Roblox players use them?
