# Changelog

## Unreleased

- Fixed a gap at the end of the town pier where players could fall off and get stuck on the sea floor.
- Added the sewer, entered through the tunnel in the town's sea wall. It is a separate area with 16 rooms joined by water tunnels, loosely inspired by the layout of RuneScape's Varrock Sewers, and it has its own slimy, rusty, ooze-dripping pieces. Raised sidewalks connect every room: monsters never walk on them, and nobody can be pulled into a fight there. Thirteen placeholder monsters roam the room floors. It is always dark, lit by lamps and grates. Room names, monsters and their numbers are placeholders.
- Added a day and night cycle. Day and night last 15 minutes each, with a two-minute golden dusk and dawn between them. Day is bright and sunny, and night is the moody look, slightly darker, with the moon and stars. Street lamps turn on at dusk and off at dawn. Every player sees the same time of day. In Studio, press N to skip to the next part.
- Pet B is now a low-poly shadow cat with a curled tail, a gold collar and floating crystals, instead of the purple placeholder. Its head and tail move like the other pets', and its knees bend further so its paws tuck up with each step.
- Improved the lighting: a moody dusk with heavy clouds, cool shadows, haze, glowing street lamps and a green glow in the sewer. Added screen effects: glow, sun rays, muted colors with more contrast, and slightly blurry distant scenery.
- The town now moves: waves and foam on the sea, falling water in the fountain, green water flowing out of the sewer, and a turning light in the lighthouse. Boats and buoys rock on the water.
- Added a beachside town with two streets, modeled in Blender. It replaces the test area. Both streets are separate areas entered through level transfers, and seven placeholder monsters roam them. Walk up to one to start a fight on the road. Leaving or losing a fight takes you back to town. The sewer entrance under the sea wall can be walked into, but the sewer itself is not built yet. The street names are placeholders.
- Refined the earth dragon: a shorter snout, ear fins, chest plates, bigger and brighter crystals, and clearer colors. Its legs, head and tail now move like the fox's, with shorter steps for its big feet, and it is slightly bigger.
- Added a Pets tab to the menu with three slots for equipping pets. Your first equipped pet now walks beside you outside fights. All equipped pets appear in fights, share one deck, and step forward for their own cards, and each card names its pet. Players still own only their starting pet.
- Pet A is now a low-poly fire fox with moving legs, head and tail. All pets take 1 second to run to the middle instead of 0.4, and the next turn waits until the pet is home.
- Pet C is now a low-poly earth dragon with emerald crystals, stone armor and moss, instead of the fish. No pet uses the fish now; its files stay in `assets/pets/PetC`.
- Players and enemies now stand in two arcs facing each other instead of straight rows, and the first player to join stands on the left. Fight circles are half again as big, so there is more space between everyone. The camera is centered behind the players, and health bars scale with the view so they do not overlap. The layout is proposed in the design vault for both of us to approve. We both approved this layout.
- Pet C is now a low-poly fish in fights instead of a green placeholder. Your first pet still stands on your left, but level with you, so you no longer hide it.
- Played and discarded cards now stay gone for the whole fight, and the screen shows how many are left in your deck. Fights now take up to three players against four enemies, on bigger circles with a higher camera.
- Pets now appear in fights as placeholder models. When you play a card, your pet runs to the middle, attacks and runs back. Agreed that the second pet will stand on the player's right and the third behind.
- Agreed on the basic fight rules: only players can be hurt, one card a round, and up to three players against four enemies. Most of this is not in the game yet.
- Agreed that players with no cards left cannot attack, that thrown-away cards stay gone for the fight, that players start with Pet A or Pet B and receive Pet C later, and that enemies stay when a player leaves. The game has not changed yet.
- Agreed to replace pet leveling with World Level and Character Level, and to let decks be as small as 1 card and run out during a fight. The game has not changed yet.
- Proposed deck building in the design vault: players choose how many copies of each card to bring, up to 3. The game still uses 3 of each.
- Replaced the two test spell sets with three placeholder pets. Players choose one when they join, and it gives them a 9-card deck: 3 copies of each of its 3 moves. Added a menu (button or M key) with a Character tab and a Deck tab.
- Named our gear Curios and proposed creature levels in the design vault: creatures start with 3 moves and learn more by leveling up. There is no evolution.
- Proposed the basic fight rules (only players can be hurt, one card a round, up to 3v4) and the hub-and-street world layout in the design vault.
- Changed the design direction from wizards to creatures: each player has a party of up to three, and those creatures decide which attack cards the player draws. Updated the vault and roadmap to match. The game itself still uses the wizard version.
- Added a detailed update roadmap to the design vault, with a note for each planned update. ROADMAP.md now covers only team setup.
- Built the first playable version: a test area, one enemy type, two test spell sets, and turn-based fights for one or two players. Added tests for the fight rules.
- Code now goes straight to main instead of through pull requests. Claude reviews and tests it, the developer tries it in Studio, and Claude pushes after a yes.
- Shortened the README to setup and the daily routine.
- Added the Obsidian design vault as the source of truth for game design, replacing the planned DESIGN.md. Updated the agent rules, status script, tests and docs to match.
- Added an optional pull request workflow, a pull request template and GitHub CLI setup.
- Added the initial game-agnostic Git + Claude Code + Studio MCP collaboration workflow.
- Added source-to-instance planning, fetch-before-prompt synchronization, and deployment safety guidance.
- No gameplay code or approved game design included.
