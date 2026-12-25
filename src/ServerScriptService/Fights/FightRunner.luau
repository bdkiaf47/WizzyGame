-- Runs fights in the world: who joins, where they stand, timing, and telling players what happened.
-- FightRules decides every result. Players only send requests, which are checked here and in FightRules.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Data = require(ReplicatedStorage.Shared.FightData)
local Rules = require(script.Parent.FightRules)
local Roaming = require(ReplicatedStorage.Shared.Roaming)
local Areas = require(script.Parent.Parent.World.Areas)
local Travel = require(script.Parent.Parent.World.Travel)
local Enemies = require(script.Parent.Enemies)
local FighterView = require(script.Parent.FighterView)
local Pets = require(script.Parent.Pets)
local Party = require(script.Parent.Party)
local Followers = require(script.Parent.Followers)

local RADIUS = 28.5 -- of a fight circle
local START_DISTANCE = 10 -- getting this close to a roaming monster starts a fight
local JOIN_DISTANCE = RADIUS + 2 -- walk this close to join one
local FORGET_DISTANCE = RADIUS + 6 -- walk this far to cancel joining, or to fight again after winning
local RESPAWN_SECONDS = 8
local IMPACT_SECONDS = 0.7 -- SpellEffects uses the same moment for impacts
local AFTER_IMPACT_SECONDS = 0.9
local CAST_ANIMATION = "rbxassetid://507770453" -- Roblox's built-in point emote

local Runner = {}
Runner.Radius = RADIUS

-- Where everyone stands, from the middle of the circle: two arcs facing each other, from the players' left to right.
-- The first to join takes the first place. Anyone joining later takes the first empty one.
Runner.PlayerPlaces = { Vector3.new(-11.6, 0, 19.4), Vector3.new(0, 0, 22.5), Vector3.new(11.6, 0, 19.4) }
Runner.EnemyPlaces = { Vector3.new(-16.5, 0, -15.5), Vector3.new(-5.7, 0, -21.9), Vector3.new(5.7, 0, -21.9), Vector3.new(16.5, 0, -15.5) }
-- Where pets stand around their player: the first on the left, the second on the right and the third behind.
Runner.PetPlaces = { Vector3.new(-3.8, 0, 0), Vector3.new(3.8, 0, 0), Vector3.new(0, 0, 4) }

local random = Random.new()
local spots = {} -- one for each monster: where it roams, and its fight
local parties = {} -- player -> their pets, kept until they leave the game
local spotOf = {} -- player -> the spot where they are fighting
local queuedAt = {} -- player -> the spot they are about to join
local waitUntilAway = {} -- player -> the spot they must leave before fighting there again
local remotes

local function idOf(player)
	return `player{player.UserId}`
end

local function bodyOf(player)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if humanoid and root and humanoid.Health > 0 and character.Parent then
		return character, humanoid, root
	end
	return nil
end

local function distanceTo(player, spot)
	local _, _, root = bodyOf(player)
	if not root then
		return math.huge
	end
	return ((root.Position - spot.home) * Vector3.new(1, 0, 1)).Magnitude
end

-- While nobody is fighting it, a monster walks its loop and stops for a moment at each corner.
local function roam(spot, now)
	if spot.busy or not spot.idleModel or now < (spot.walkAgainAt or 0) then
		return
	end
	local from = Roaming.at(spot.idleModel, now) or spot.home
	spot.corner = (spot.corner or 0) % #spot.loop + 1
	spot.idleModel:PivotTo(CFrame.new(from + Vector3.new(0, Enemies.Height, 0)))
	spot.walkAgainAt = now + Roaming.walk(spot.idleModel, from, spot.loop[spot.corner], now) + random:NextNumber(1, 4)
end

local function touchesMonster(player, spot)
	local _, _, root = bodyOf(player)
	local at = root and spot.idleModel and Roaming.at(spot.idleModel, workspace:GetServerTimeNow())
	return at ~= nil and (root.Position - at).Magnitude < START_DISTANCE
end

local function newCircle(position)
	local circle = Instance.new("Part")
	circle.Name = "FightCircle"
	circle.Shape = Enum.PartType.Cylinder
	circle.Size = Vector3.new(0.2, RADIUS * 2, RADIUS * 2)
	circle.CFrame = CFrame.new(position) * CFrame.Angles(0, 0, math.rad(90))
	circle.Color = Color3.fromRGB(205, 185, 145)
	circle.Material = Enum.Material.SmoothPlastic
	circle.Anchored = true
	circle.CanCollide = false
	circle.CanTouch = false
	circle.CanQuery = false
	circle.Parent = workspace
	return circle
end

local function sendState(spot, extra)
	-- While a round plays out, show only what has visibly happened so far.
	local view = if spot.phase == "resolving" then spot.shownView else Rules.view(spot.fight)
	for player in spot.players do
		local id = idOf(player)
		local state = { phase = spot.phase, view = view, you = id, center = spot.home, endsAt = spot.endsAt, hand = {} }
		for _, fighter in spot.fight.players do
			if fighter.id == id then
				state.hand = fighter.hand
				state.deckLeft = #fighter.deck
				state.chosen = fighter.choice ~= nil
			end
		end
		for key, value in extra or {} do
			state[key] = value
		end
		remotes.FightState:FireClient(player, state)
	end
end

local function showFighters(spot, view)
	spot.shownView = view
	for _, list in { view.players, view.enemies } do
		for _, fighter in list do
			local model = spot.models[fighter.id]
			if model and fighter.out and string.sub(fighter.id, 1, 5) == "enemy" then
				FighterView.clear(model)
				model:Destroy()
				spot.models[fighter.id] = nil
			elseif model then
				FighterView.update(model, fighter)
			end
		end
	end
end

local function release(player, toStart)
	local character = player.Character
	FighterView.clear(character)
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if root then
		root.Anchored = false
		if toStart then
			task.spawn(Travel.toTown, player)
		end
	end
end

local function removePets(spot, id)
	for _, pet in spot.pets[id] or {} do
		pet:Destroy()
	end
	spot.pets[id] = nil
end

local function removeFromFight(player, message)
	local spot = spotOf[player]
	if not spot then
		return
	end
	local id = idOf(player)
	spotOf[player] = nil
	spot.players[player] = nil
	spot.models[id] = nil
	removePets(spot, id)
	Rules.removePlayer(spot.fight, id)
	release(player, true)
	if player.Parent then
		remotes.FightState:FireClient(player, { phase = "free", message = message })
	end
	sendState(spot)
end

local function walkIntoPlace(spot, player, slot)
	local character, humanoid, root = bodyOf(player)
	if not character then
		return
	end
	local ground = spot.home + Runner.PlayerPlaces[slot]
	humanoid:MoveTo(ground)
	local giveUp = os.clock() + 1.5
	while os.clock() < giveUp and root.Parent and ((root.Position - ground) * Vector3.new(1, 0, 1)).Magnitude > 1.5 do
		task.wait(0.1)
	end
	if spotOf[player] ~= spot or not bodyOf(player) then
		return
	end
	humanoid:MoveTo(root.Position)
	root.Anchored = true
	character:PivotTo(CFrame.new(ground + Vector3.new(0, humanoid.HipHeight + root.Size.Y / 2, 0)))
end

local function addEnemy(spot)
	local slot = #spot.fight.enemies + 1
	local id = `enemy{slot}`
	local position = spot.home + Runner.EnemyPlaces[slot]
	local model = spot.idleModel or Enemies.new(position)
	spot.idleModel = nil
	model:RemoveTag(Roaming.Tag)
	model:PivotTo(Enemies.fightingAt(position))
	spot.models[id] = model
	Rules.addEnemy(spot.fight, id)
end

local function admit(spot, player)
	local taken = {}
	for _, usedSlot in spot.players do
		taken[usedSlot] = true
	end
	local slot = 1
	while taken[slot] do
		slot += 1
	end
	spotOf[player] = spot
	queuedAt[player] = nil
	spot.players[player] = slot
	spot.models[idOf(player)] = player.Character
	Rules.addPlayer(spot.fight, idOf(player), player.DisplayName, Party.equipped(parties[player]))
	for _ = 1, Rules.enemiesNeeded(spot.fight) do
		addEnemy(spot)
	end
	sendState(spot)
	walkIntoPlace(spot, player, slot)
	if spotOf[player] == spot then
		Followers.clear(player)
		local pets = {}
		for index, creatureId in Party.equipped(parties[player]) do
			pets[creatureId] = Pets.new(creatureId, spot.home + Runner.PlayerPlaces[slot] + Runner.PetPlaces[index])
		end
		spot.pets[idOf(player)] = pets
	end
	showFighters(spot, Rules.view(spot.fight))
end

local function admitQueued(spot)
	for player, queuedSpot in table.clone(queuedAt) do
		if queuedSpot == spot and #spot.fight.players < Data.MaxPlayers then
			if player.Parent and distanceTo(player, spot) < FORGET_DISTANCE then
				admit(spot, player)
			else
				queuedAt[player] = nil
			end
		end
	end
end

local function playCastAnimation(model)
	local humanoid = model and model:FindFirstChildOfClass("Humanoid")
	local animator = humanoid and humanoid:FindFirstChildOfClass("Animator")
	if animator and humanoid.RigType == Enum.HumanoidRigType.R15 then
		local animation = Instance.new("Animation")
		animation.AnimationId = CAST_ANIMATION
		local track = animator:LoadAnimation(animation)
		track.Priority = Enum.AnimationPriority.Action
		track.Looped = false
		track:Play()
		task.delay(1.4, function()
			track:Stop()
			track:Destroy()
		end)
	end
end

local function showEvent(spot, event)
	local caster = spot.models[event.by]
	local pet = event.pet and spot.pets[event.by] and spot.pets[event.by][event.pet]
	local targets = {}
	for _, hit in event.hits do
		table.insert(targets, { model = spot.models[hit.id], damage = hit.damage, heal = hit.heal })
	end
	playCastAnimation(caster)
	-- With a pet, the effect starts once it has run to the middle of the circle.
	remotes.FightEffect:FireAllClients({ spell = event.spell, caster = caster, targets = targets, pet = pet, petGoesTo = if pet then spot.home else nil })
	local names = {}
	for _, list in { event.view.players, event.view.enemies } do
		for _, fighter in list do
			names[fighter.id] = fighter.name
		end
	end
	local spell = Data.Spells[event.spell]
	local action = if spell then `casts {spell.name}` elseif event.spell == "BurnTick" then "is burning" elseif event.spell == "HeavyHit" then "lands a heavy hit" else "attacks"
	local name = names[event.by] or "Someone"
	local message = { message = if pet and spell then `{name}'s {pet.Name} uses {spell.name}` else `{name} {action}` }
	sendState(spot, message)
	task.wait(IMPACT_SECONDS + if pet then Data.PetStepSeconds else 0)
	showFighters(spot, event.view)
	sendState(spot, message)
	-- A pet starts back 0.3 seconds after the impact. Wait until it is home before the next turn.
	task.wait(if pet then math.max(AFTER_IMPACT_SECONDS, 0.5 + Data.PetStepSeconds) else AFTER_IMPACT_SECONDS)
end

local function fight(spot, firstPlayer)
	admit(spot, firstPlayer)
	while true do
		admitQueued(spot)
		if #spot.fight.players == 0 then
			return "left"
		end
		Rules.startRound(spot.fight)
		spot.phase = "choosing"
		spot.endsAt = workspace:GetServerTimeNow() + Data.ChooseSeconds
		showFighters(spot, Rules.view(spot.fight))
		sendState(spot)
		while workspace:GetServerTimeNow() < spot.endsAt and not Rules.everyoneChose(spot.fight) do
			task.wait(0.1)
		end
		spot.phase = "resolving"
		if #spot.fight.players == 0 then
			return "left"
		end
		for _, event in Rules.playRound(spot.fight) do
			if next(spot.players) == nil then
				return "left"
			end
			showEvent(spot, event)
		end
		if #spot.fight.players == 0 then
			return "left"
		end
		local result = Rules.result(spot.fight)
		if result then
			return result
		end
	end
end

local function resetSpot(spot, wait)
	for id, model in spot.models do
		if string.sub(id, 1, 5) == "enemy" then
			FighterView.clear(model)
			model:Destroy()
		end
	end
	if spot.idleModel then
		spot.idleModel:Destroy()
	end
	for id in spot.pets do
		removePets(spot, id)
	end
	spot.models, spot.players, spot.idleModel = {}, {}, nil
	spot.circle:Destroy()
	task.wait(wait)
	spot.idleModel = Enemies.new(spot.home)
	spot.walkAgainAt = nil
	spot.busy = false
end

local function startFight(spot, player)
	spot.busy = true
	spot.phase = "moving"
	-- The fight happens on the road, as near to the monster as there is room for the circle.
	spot.home = Roaming.closestOnLine(Roaming.at(spot.idleModel, workspace:GetServerTimeNow()), spot.from, spot.to)
	spot.circle = newCircle(spot.home)
	spot.fight = Rules.new(function(n)
		return random:NextInteger(1, n)
	end)
	local ok, result = xpcall(fight, debug.traceback, spot, player)
	if not ok then
		warn("Fight stopped by an error: " .. result)
	end
	spot.phase = "over"
	if ok and result ~= "left" then
		sendState(spot, { result = result })
		task.wait(2.5)
	end
	for participant in table.clone(spot.players) do
		spotOf[participant] = nil
		if result == "won" then
			waitUntilAway[participant] = spot
		end
		release(participant, result ~= "won")
		remotes.FightState:FireClient(participant, { phase = "free" })
	end
	for queued, queuedSpot in table.clone(queuedAt) do
		if queuedSpot == spot then
			queuedAt[queued] = nil
			remotes.FightState:FireClient(queued, { phase = "free" })
		end
	end
	resetSpot(spot, if result == "won" then RESPAWN_SECONDS else 1)
end

-- Outside fights, the first equipped pet stays beside its player.
local function updateFollowers()
	for player, party in parties do
		local _, _, root = bodyOf(player)
		if root and not spotOf[player] then
			Followers.follow(player, Party.equipped(party)[1], root)
		end
	end
end

local function lookForFights()
	for _, player in Players:GetPlayers() do
		if not parties[player] or spotOf[player] or Travel.isTravelling(player) or not bodyOf(player) then
			continue
		end
		-- Nobody is pulled into a fight from a safe sidewalk.
		local safe = Areas.isSafe(player.Character.HumanoidRootPart.Position)
		for _, spot in spots do
			local distance = distanceTo(player, spot)
			if waitUntilAway[player] == spot then
				if distance > FORGET_DISTANCE then
					waitUntilAway[player] = nil
				end
			elseif queuedAt[player] == spot then
				if distance > FORGET_DISTANCE or safe then
					queuedAt[player] = nil
					remotes.FightState:FireClient(player, { phase = "free" })
				end
			elseif safe then
				continue
			elseif not spot.busy and touchesMonster(player, spot) then
				task.spawn(startFight, spot, player)
				break
			elseif spot.busy and (spot.phase == "choosing" or spot.phase == "resolving") and distance < JOIN_DISTANCE and #spot.fight.players < Data.MaxPlayers then
				queuedAt[player] = spot
				remotes.FightState:FireClient(player, { phase = "free", message = "You will join at the start of the next round" })
				break
			end
		end
	end
end

local function onAction(player, action, cardId, targetId)
	local spot = spotOf[player]
	if action == "choose" then
		-- For this action the second value is a creature id. The first choice is final.
		if not parties[player] and type(cardId) == "string" and table.find(Data.Starters, cardId) then
			parties[player] = Party.new(cardId)
			remotes.FightState:FireClient(player, { phase = "free", party = parties[player] })
		end
		return
	elseif action == "equip" then
		-- Here the values are a slot number and a creature id, or no creature to empty the slot. Pets cannot change during a fight.
		if parties[player] and not spot and Party.equip(parties[player], cardId, targetId) then
			remotes.FightParty:FireClient(player, parties[player])
		end
		return
	end
	if not spot or spot.phase ~= "choosing" then
		return
	end
	local id = idOf(player)
	if action == "cast" and type(cardId) == "number" and (targetId == nil or type(targetId) == "string") then
		Rules.cast(spot.fight, id, cardId, targetId)
	elseif action == "discard" and type(cardId) == "number" then
		Rules.discard(spot.fight, id, cardId)
	elseif action == "pass" then
		Rules.pass(spot.fight, id)
	elseif action == "leave" then
		removeFromFight(player, "You left the fight")
		return
	else
		return
	end
	sendState(spot)
end

function Runner.start(fightRemotes)
	remotes = fightRemotes
	for _, monster in Areas.monsters() do
		local home = monster.loop[1]
		table.insert(spots, { home = home, loop = monster.loop, from = monster.from, to = monster.to, models = {}, pets = {}, players = {}, idleModel = Enemies.new(home) })
	end

	local function onPlayer(player)
		local function onCharacter(character)
			local humanoid = character:WaitForChild("Humanoid", 10)
			if humanoid then
				humanoid.Died:Once(function()
					removeFromFight(player, "You left the fight")
				end)
			end
		end
		player.CharacterAdded:Connect(onCharacter)
		if player.Character then
			onCharacter(player.Character)
		end
	end
	Players.PlayerAdded:Connect(onPlayer)
	for _, player in Players:GetPlayers() do
		task.spawn(onPlayer, player)
	end
	Players.PlayerRemoving:Connect(function(player)
		removeFromFight(player)
		Followers.clear(player)
		parties[player], queuedAt[player], waitUntilAway[player] = nil, nil, nil
	end)
	remotes.FightAction.OnServerEvent:Connect(onAction)

	task.spawn(function()
		while true do
			for _, spot in spots do
				roam(spot, workspace:GetServerTimeNow())
			end
			lookForFights()
			updateFollowers()
			task.wait(0.2)
		end
	end)
end

return Runner
