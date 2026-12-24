# Technical architecture (starter conventions)

These are reversible development conventions, not approved gameplay design.

## Repository structure

- src/ReplicatedStorage: shared code and public configuration; no secrets or authoritative rewards.
- src/ServerScriptService: server-authoritative services and scripts.
- src/ServerStorage: server-only modules and scripts/assets intentionally managed here.
- src/StarterPlayer/StarterPlayerScripts: per-player client controllers.
- src/StarterPlayer/StarterCharacterScripts: per-character scripts.
- src/StarterGui: UI-local scripts and modules; use Studio MCP to construct non-script UI instances.
- src/Workspace: intentionally placed world scripts (not terrain or arbitrary models).
- src/ReplicatedFirst: only explicitly needed loading scripts.

Files named Name.server.lua or .server.luau map to Script; Name.client.lua or .client.luau maps to LocalScript; Name.lua or .luau maps to ModuleScript. Folder names are literal instance names. Script names strip the type suffix. No hidden file, unnamed source, dot-path name, or ambiguous duplicate may be deployed. For existing non-Folder containers such as ScreenGui/Model, inspect and reuse the exact existing instance; do not replace it with a Folder. If absent and a non-Folder is needed, create it using an explicitly documented instance specification first.

Server owns authoritative player data, economy, transactions and validation. Client sends intent, not trusted rewards. Data migration, remote interfaces, and schema contracts must be documented once designed.

## Fights

- ReplicatedStorage/Shared/FightData: spells, creatures and their moves, the enemy and all balance numbers.
- ServerScriptService/Fights/FightRules: the rules only, with no world or timing. Tested by ServerStorage/UnitTest.
- ServerScriptService/Fights/FightRunner: starting, joining, timing, cleanup and where everyone stands (PlayerPlaces and EnemyPlaces). FighterView shows health and effects over heads. TestArea builds the placeholder scenery and enemies in code, and Pets builds the pets. The server decides where a pet stands; SpellEffects moves it on each player's screen.
- ServerScriptService/Fights/Party: which pets a player owns and has in their three slots, and what changes are allowed. Nothing is saved. Followers creates the first pet beside each player outside fights.
- StarterPlayerScripts/Interface: Ui has the shared building blocks for screens. GameMenu is the menu with the Character, Pets and Deck tabs. The Pets tab asks the server to equip a pet, and the answer comes back through the FightParty remote.
- StarterPlayerScripts/Fight: the starting pet choice, card screen, camera and spell effects. PetFollow moves the pet beside each player, and PetMotion swings the legs, head and tail of pets that have joints. Clients only send requests through the FightAction remote; the server decides every result.

Run the tests during Play, on the server: `require(game.ServerStorage.UnitTest.RunUnitTest)()`.

## Non-source assets

Git tracks scripts and intentional technical manifests/docs. Studio MCP can create or inspect models, terrain, UI and properties; Git cannot reconstruct Studio-only edits by itself. For each material non-script edit, record its exact path, class, property/asset identifiers, creation/reproduction instructions, and who owns integration. Never assume all place content is versioned by this starter.

Pet models are made in Blender and uploaded to Roblox. Each folder in assets/pets has the uploaded `.glb`, its texture, a preview and `build.py`, which rebuilds all of them and the Blender file. Blender files stay out of Git because Blender saves personal folder paths in them.

- assets/pets/PetA is Pet A, a fire fox. It is 4,020 triangles in eleven parts (body, head, tail, and an upper and lower part for each leg) joined where they bend. It is Roblox model 83406525836701. `build.py` makes the Blender model, and `export.py` splits it into parts, makes the `.glb` and texture, and prints where each part goes. It has no preview.
- assets/pets/EarthDragon is Pet C. It is 3,938 triangles in eleven parts, split and named like the fox's. It is Roblox model 110293773998777. `build.py` also prints where each part goes and bends. The first version was model 128251941225764, which nothing uses now. Its Stride in Pets shortens its steps so its big feet do not run into each other.
- assets/pets/PetC is a fish that was Pet C before. No creature uses it now. It is 826 triangles in six parts and Roblox model 91873765694180.

The fox is owned by MasonO47's Roblox account, and the other two by bdkiaf47's. Nothing is stored in the place: ServerScriptService/Fights/Pets loads each model's meshes by their IDs when the server starts, and uses the simple placeholder shapes if they do not load. After changing a model, upload it again and put the new mesh and texture IDs in Pets.

Use separate development places. Integration main is not production; publishing is a separate human-controlled action.
