-- The rules of a fight, with no Roblox world, timing or player objects.
-- FightRunner drives this and shows the results. Randomness is passed in so tests can control it.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Data = require(ReplicatedStorage.Shared.FightData)

local Rules = {}

local function round(n)
	return math.floor(n + 0.5)
end

local function find(list, id)
	for _, fighter in list do
		if fighter.id == id then
			return fighter
		end
	end
	return nil
end

local function living(list)
	local result = {}
	for _, fighter in list do
		if not fighter.out then
			table.insert(result, fighter)
		end
	end
	return result
end

-- random(n) returns a whole number from 1 to n.
function Rules.new(random)
	return { round = 0, players = {}, enemies = {}, random = random, nextCard = 0 }
end

local function shuffle(fight, list)
	for i = #list, 2, -1 do
		local j = fight.random(i)
		list[i], list[j] = list[j], list[i]
	end
end

-- creatureIds: the pets the player brings, first pet first.
function Rules.addPlayer(fight, id, name, creatureIds)
	assert(not find(fight.players, id), "Player is already in this fight")
	local player = {
		id = id, name = name, health = Data.PlayerHealth, maxHealth = Data.PlayerHealth,
		energy = 0, deck = {}, hand = {}, effects = {}, out = false,
	}
	for _, move in Data.movesOf(creatureIds) do
		for _ = 1, Data.CopiesPerSpell do
			fight.nextCard += 1
			table.insert(player.deck, { id = fight.nextCard, spell = move.spell, pet = move.pet })
		end
	end
	shuffle(fight, player.deck)
	table.insert(fight.players, player)
	return player
end

function Rules.addEnemy(fight, id)
	local number = #fight.enemies + 1
	local enemy = {
		id = id, name = if number == 1 then Data.Enemy.name else `{Data.Enemy.name} {number}`, health = Data.Enemy.health, maxHealth = Data.Enemy.health,
		step = 1, effects = {}, out = false,
	}
	table.insert(fight.enemies, enemy)
	return enemy
end

-- How many enemies must be added for the current number of players. Defeated enemies count, so
-- leaving and coming back never brings more.
function Rules.enemiesNeeded(fight)
	return math.max(0, (Data.EnemiesForPlayers[#fight.players] or 0) - #fight.enemies)
end

-- A player who leaves is removed completely. The enemies stay.
function Rules.removePlayer(fight, id)
	local player = find(fight.players, id)
	if player then
		player.out = true
		table.remove(fight.players, table.find(fight.players, player))
	end
end

function Rules.startRound(fight)
	fight.round += 1
	for _, player in fight.players do
		player.choice = nil
		if not player.out then
			player.energy = math.min(Data.MaxEnergy, player.energy + 1)
			-- Played and discarded cards are gone, so the deck and hand can run out.
			while #player.hand < Data.HandSize and #player.deck > 0 do
				table.insert(player.hand, table.remove(player.deck))
			end
		end
	end
end

local function cardIndex(player, cardId)
	for index, card in player.hand do
		if card.id == cardId then
			return index
		end
	end
	return nil
end

local function chooser(fight, id)
	local player = find(fight.players, id)
	if player and not player.out and not player.choice then
		return player
	end
	return nil
end

function Rules.pass(fight, id)
	local player = chooser(fight, id)
	if player then
		player.choice = { pass = true }
	end
	return player ~= nil
end

function Rules.discard(fight, id, cardId)
	local player = chooser(fight, id)
	local index = player and cardIndex(player, cardId)
	if not index then
		return false
	end
	table.remove(player.hand, index)
	return true
end

-- Returns false when the choice is not allowed. Nothing changes in that case.
function Rules.cast(fight, id, cardId, targetId)
	local player = chooser(fight, id)
	local index = player and cardIndex(player, cardId)
	if not index then
		return false
	end
	local spell = Data.Spells[player.hand[index].spell]
	if spell.cost > player.energy then
		return false
	end
	if spell.target == "enemy" or spell.target == "ally" then
		local target = find(spell.target == "enemy" and fight.enemies or fight.players, targetId)
		if not target or target.out then
			return false
		end
	end
	player.choice = { cardId = cardId, targetId = targetId }
	return true
end

function Rules.everyoneChose(fight)
	for _, player in fight.players do
		if not player.out and not player.choice then
			return false
		end
	end
	return true
end

function Rules.result(fight)
	if #living(fight.enemies) == 0 then
		return "won"
	elseif #living(fight.players) == 0 then
		return "lost"
	end
	return nil
end

-- What everyone may see. Hands stay private.
function Rules.view(fight)
	local function copy(list)
		local result = {}
		for _, fighter in list do
			table.insert(result, {
				id = fighter.id, name = fighter.name, health = fighter.health, maxHealth = fighter.maxHealth,
				energy = fighter.energy, out = fighter.out, effects = table.clone(fighter.effects),
				chosen = fighter.choice ~= nil,
			})
		end
		return result
	end
	return { round = fight.round, players = copy(fight.players), enemies = copy(fight.enemies) }
end

local function hurt(target, amount)
	amount = math.min(target.health, round(amount))
	target.health -= amount
	if target.health == 0 then
		target.out = true
		target.effects = {}
	end
	return { id = target.id, damage = amount }
end

local function castSpell(fight, player, card, targetId)
	local spell = Data.Spells[card.spell]
	local targets
	if spell.target == "enemy" then
		-- If an earlier spell already defeated the target, hit another enemy instead.
		local target = find(fight.enemies, targetId)
		targets = { if target and not target.out then target else living(fight.enemies)[1] }
	elseif spell.target == "ally" then
		local target = find(fight.players, targetId)
		targets = { if target and not target.out then target else player }
	elseif spell.target == "self" then
		targets = { player }
	else
		targets = living(spell.target == "allEnemies" and fight.enemies or fight.players)
	end

	player.energy -= spell.cost
	local power = 1
	if spell.damage and player.effects.powerUp then
		power = 1.5
		player.effects.powerUp = nil
	end

	local hits = {}
	for _, target in targets do
		local hit = { id = target.id }
		if spell.damage then
			local amount = spell.damage * power
			if target.effects.trap then
				amount *= 1.5
				target.effects.trap = nil
			end
			hit = hurt(target, amount)
		elseif spell.heal then
			local before = target.health
			target.health = math.min(target.maxHealth, before + spell.heal)
			hit.heal = target.health - before
		elseif spell.burnRounds then
			target.effects.burn = spell.burnRounds
		elseif card.spell == "PowerUp" then
			target.effects.powerUp = true
		elseif card.spell == "Shield" then
			target.effects.shield = true
		elseif card.spell == "Trap" then
			target.effects.trap = true
		end
		table.insert(hits, hit)
	end
	return hits
end

-- Plays the whole round and returns what happened, in order, for the runner to show.
function Rules.playRound(fight)
	local events = {}
	local function record(spell, by, hits, pet)
		table.insert(events, { spell = spell, by = by, hits = hits, pet = pet, view = Rules.view(fight) })
	end

	for _, player in fight.players do
		local choice = player.choice
		if choice and choice.cardId and not player.out and not Rules.result(fight) then
			local card = table.remove(player.hand, cardIndex(player, choice.cardId))
			record(card.spell, player.id, castSpell(fight, player, card, choice.targetId), card.pet)
		end
	end

	for _, enemy in fight.enemies do
		local targets = living(fight.players)
		if not enemy.out and #targets > 0 then
			local action = Data.Enemy.pattern[enemy.step]
			local target = targets[fight.random(#targets)]
			local amount = action.damage
			if target.effects.shield then
				amount /= 2
				target.effects.shield = nil
			end
			enemy.step = enemy.step % #Data.Enemy.pattern + 1
			enemy.effects.charging = Data.Enemy.pattern[enemy.step].heavy
			record(action.spell, enemy.id, { hurt(target, amount) })
		end
	end

	if not Rules.result(fight) then
		for _, enemy in fight.enemies do
			if not enemy.out and enemy.effects.burn then
				enemy.effects.burn = if enemy.effects.burn > 1 then enemy.effects.burn - 1 else nil
				record("BurnTick", enemy.id, { hurt(enemy, Data.Spells.Burn.burnDamage) })
			end
		end
	end
	return events
end

return Rules
