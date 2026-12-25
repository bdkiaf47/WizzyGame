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
- ServerScriptService/Fights/FightRunner: starting, joining, timing, cleanup and where everyone stands (PlayerPlaces and EnemyPlaces). FighterView shows health and effects over heads. Each monster roams a loop until a player gets close, and its fight happens at the nearest point on its fight line. Enemies builds the placeholder enemy, and Pets builds the pets. The server decides where a pet stands; SpellEffects moves it on each player's screen.
- ServerScriptService/Fights/Party: which pets a player owns and has in their three slots, and what changes are allowed. Nothing is saved. Followers creates the first pet beside each player outside fights.
- StarterPlayerScripts/Interface: Ui has the shared building blocks for screens. GameMenu is the menu with the Character, Pets and Deck tabs. The Pets tab asks the server to equip a pet, and the answer comes back through the FightParty remote.
- StarterPlayerScripts/Fight: the starting pet choice, card screen, camera and spell effects. PetFollow moves the pet beside each player, and PetMotion swings the legs, head and tail of pets that have joints. Pet B uses its own step with deeper knee bends, turned on by `knees` in Pets. Clients only send requests through the FightAction remote; the server decides every result.

## World

- ServerScriptService/World/Areas builds the town, streets and sewer when the server starts, with invisible floors and walls. Players appear once it is done. Areas are 4,000 studs apart.
- ServerScriptService/World/TownLayout is made by assets/town/build.py. Do not edit it by hand. TownMeshes has the uploaded mesh IDs. SewerLayout and SewerMeshes are the same for the sewer, made by assets/sewer/build.py.
- A layout's `safe` list is its safe sidewalks. Areas builds their floors, and Areas.isSafe tells FightRunner not to start a fight with a player standing on one or let them join one from there. Only the sewer has them now.
- ReplicatedStorage/Shared/DayCycle has the lengths of day, dusk, night and dawn, and all the lighting, cloud and screen effect numbers for each. It uses the clock all servers share, so every player sees the same sky, and it changes nothing about the game's rules.
- StarterPlayerScripts/World/Sky shows it on each player's screen and turns the street lamps on and off. Changes made to Lighting in Studio do not show in the game; change the numbers in DayCycle instead. The one exception is Lighting.LightingStyle: a running game cannot change it, so set it to Realistic in each Studio place. Areas marks the space the sewer takes up, and while the camera is inside it Sky shows DayCycle.Underground instead of the time of day. In Studio only, N skips to the next part of the day.
- ServerScriptService/World/Lights makes the lights of the street lamps, the sewer entrance, and the lamps and light shafts inside the sewer.
- ServerScriptService/World/Travel is the level transfers. The server checks where players are; clients cannot ask to travel. It sends the Travel remote only to darken the screen and show a name.
- ReplicatedStorage/Shared/Roaming works out where a roaming monster is from the time, so the server and every screen agree. StarterPlayerScripts/World/Main moves the monsters and darkens the screen.
- StarterPlayerScripts/World/Motion moves the sea, foam, boats, fountain, sewer streams, dripping ooze and lighthouse lamp. It is only for looks and runs on each player's screen. Areas tags those pieces "Moving", and puts the small pieces it copies in ReplicatedStorage/MovingPieces.

Run the tests during Play, on the server: `require(game.ServerStorage.UnitTest.RunUnitTest)()`.

## Non-source assets

Git tracks scripts and intentional technical manifests/docs. Studio MCP can create or inspect models, terrain, UI and properties; Git cannot reconstruct Studio-only edits by itself. For each material non-script edit, record its exact path, class, property/asset identifiers, creation/reproduction instructions, and who owns integration. Never assume all place content is versioned by this starter.

Pet models are made in Blender and uploaded to Roblox. Each folder in assets/pets has the uploaded `.glb`, its texture, a preview and `build.py`, which rebuilds all of them and the Blender file. Blender files stay out of Git because Blender saves personal folder paths in them.

- assets/pets/PetA is Pet A, a fire fox. It is 4,020 triangles in eleven parts (body, head, tail, and an upper and lower part for each leg) joined where they bend. It is Roblox model 83406525836701. `build.py` makes the Blender model, and `export.py` splits it into parts, makes the `.glb` and texture, and prints where each part goes. It has no preview.
- assets/pets/PetB is Pet B, a shadow cat. It is 3,581 triangles in twelve parts: the same eleven as the fox, plus its floating crystals, which have no joint. It is Roblox model 122984701486572. `build.py` makes the Blender model, and `export.py` splits it into parts and makes the `.glb` and texture. Its Stride in Pets shortens its steps a little so its paws do not touch.
- assets/pets/EarthDragon is Pet C. It is 3,938 triangles in eleven parts, split and named like the fox's. It is Roblox model 110293773998777. `build.py` also prints where each part goes and bends. The first version was model 128251941225764, which nothing uses now. Its Stride in Pets shortens its steps so its big feet do not run into each other.
- assets/pets/PetC is a fish that was Pet C before. No creature uses it now. It is 826 triangles in six parts and Roblox model 91873765694180.

The fox and the shadow cat are owned by MasonO47's Roblox account, and the other two by bdkiaf47's. Nothing is stored in the place: ServerScriptService/Fights/Pets loads each model's meshes by their IDs when the server starts, and uses the simple placeholder shapes if they do not load. After changing a model, upload it again and put the new mesh and texture IDs in Pets.

### The beach town

assets/town is a town made in Blender. Its meshes are uploaded to Roblox under bdkiaf47's account, and nothing is stored in the place: World/Areas loads them by their IDs.

- `kit.py` makes the 55 pieces. `build.py` places them. Run `blender --background --factory-startup --python build.py -- <output folder>`, and add `--pictures` for pictures. It also makes the Blender file.
- There are three separate areas: Town, Street 1 (harbor) and Street 2 (overgrown). Those names are placeholders. Areas never touch. Players travel between them through level transfers inside dark passages, so they cannot walk or see through.
- The sewer entrance is a walk-in tunnel in the town's sea wall, at beach level. It leads to the sewer, described below.
- `BeachTown_Moving.glb` has the pieces that move, and the fountain, lighthouse and sewer entrance they belong to. `BeachTown_Pieces.glb` has every other piece once. The `BeachTown_Ground` files have the ground, sea and shoreline of each area. Everything shares `BeachTown_Color.png`.
- `build.py` also makes `TownLayout.luau`: where every piece, level transfer, floor and wall goes, and where monsters walk and fight. One unit is one stud. After moving things, copy it to src/ServerScriptService/World.
- The sea's pattern repeats every 240 studs from left to right, so it can drift without end. `build.py` and Motion must use the same number.
- The Roblox models are 103671501833567 (moving), 111276395073847 (pieces), 125101099520060 (Town ground), 107062102965599 (Street 1 ground) and 71201582010579 (Street 2 ground). The older ones still contain the still sea, fountain, lighthouse and sewer entrance, which nothing uses now. After changing a shape, upload its `.glb` again and put the new mesh IDs in TownMeshes. After changing colors, upload the texture too.
- Roads are 58 studs wide because a fight circle is 57 across, and `build.py` stops if a piece stands on a road or a player could not walk into a transfer.
- Each area is about 140,000 to 190,000 triangles in 190 to 320 pieces. This has not been tested on phones.

### The sewer

assets/sewer is the sewer, also made in Blender and uploaded under bdkiaf47's account. It uses none of the town's pieces; it only shares the shape-building helpers in assets/town/kit.py.

- `pieces.py` makes the pieces and their grimy colors. `build.py` has the map: rooms, tunnels, water, monsters and props. To rebuild, run `blender --background --factory-startup --python assets/sewer/build.py -- <output folder>`, and add `--pictures` for previews. Copy SewerLayout.luau to World and the other files to assets/sewer.
- `build.py` stops if rooms overlap, a sidewalk is not connected to the rest, or a fight or its camera does not fit in a room. Tunnels have no monsters because a fight does not fit there.
- Walls are solid boxes so the player's camera stays inside. The water and ground meshes are not solid; players stand on invisible floors.
- The Roblox models are 94211572631978 (pieces) and 124735637341698 (ground, roofs and water). After changing a shape, upload its `.glb` again and put the new mesh IDs in SewerMeshes. After changing colors, upload the texture too.

Use separate development places. Integration main is not production; publishing is a separate human-controlled action.
