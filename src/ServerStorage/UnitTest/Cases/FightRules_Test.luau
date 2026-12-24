-- Tests the fight rules against the design notes "First playable version" and "Starting creature and cards".
return function(t)
	local Rules = require(game.ServerScriptService.Fights.FightRules)
	local expect = t.expect

	-- A fight where random choices always pick the last option, which leaves decks unshuffled.
	local function start(creatureId, second)
		local fight = Rules.new(function(n) return n end)
		Rules.addPlayer(fight, "p1", "One", { creatureId })
		Rules.addEnemy(fight, "e1")
		if second then
			Rules.addPlayer(fight, "p2", "Two", { second })
			Rules.addEnemy(fight, "e2")
		end
		Rules.startRound(fight)
		return fight
	end
	local function give(player, spell, energy)
		local card = { id = 1000 + #player.hand, spell = spell }
		table.insert(player.hand, card)
		player.energy = energy or 6
		return card.id
	end
	-- Casts one spell from player 1 and finishes the round.
	local function castNow(fight, spell, target)
		local id = give(fight.players[1], spell)
		assert(Rules.cast(fight, "p1", id, target), "cast refused")
		return Rules.playRound(fight)
	end

	-- First round: 1 energy, 5 cards from a 9 card deck.
	t.test("first round gives 1 energy and 5 cards", function()
		local p = start("PetA").players[1]
		expect.equal(p.energy, 1)
		expect.equal(#p.hand, 5)
		expect.equal(#p.deck, 4)
	end)

	-- Every starting creature has 3 moves, 3 copies of each card, and a way to do damage.
	t.test("each starter makes a 9 card deck that can win", function()
		local Data = require(game.ReplicatedStorage.Shared.FightData)
		expect.equal(#Data.Starters, 3)
		for _, id in Data.Starters do
			local p = Rules.addPlayer(Rules.new(function(n) return n end), "p1", "One", { id })
			local copies, canDamage = {}, false
			for _, card in p.deck do
				copies[card.spell] = (copies[card.spell] or 0) + 1
				local spell = Data.Spells[card.spell]
				canDamage = canDamage or spell.damage ~= nil or spell.burnDamage ~= nil
			end
			local expected = {}
			for _, move in Data.Creatures[id].moves do expected[move] = 3 end
			expect.equal(#Data.Creatures[id].moves, 3)
			expect.deepEqual(copies, expected)
			expect.truthy(canDamage)
		end
	end)

	-- Pets A and C both know Quick Hit, so three pets make 8 different cards, never more than 3 of each.
	t.test("three pets share one deck, and the earlier pet uses a shared move", function()
		local p = Rules.addPlayer(Rules.new(function(n) return n end), "p1", "One", { "PetC", "PetB", "PetA" })
		local quickHits = 0
		for _, card in p.deck do
			if card.spell == "QuickHit" then
				quickHits += 1
				expect.equal(card.pet, "PetC")
			end
		end
		expect.equal(#p.deck, 24)
		expect.equal(quickHits, 3)
	end)

	t.test("the pet whose card is played acts", function()
		local fight = Rules.new(function(n) return n end)
		local p = Rules.addPlayer(fight, "p1", "One", { "PetA", "PetB" })
		Rules.addEnemy(fight, "e1")
		Rules.startRound(fight)
		p.energy = 6
		local card = p.hand[1]
		assert(Rules.cast(fight, "p1", card.id, "e1"), "cast refused")
		local events = Rules.playRound(fight)
		expect.equal(events[1].pet, card.pet)
		expect.equal(events[1].pet, "PetB")
		expect.equal(events[2].pet, nil)
	end)

	-- Energy stops at 6.
	t.test("energy is capped at 6", function()
		local f = start("PetA")
		for _ = 1, 10 do Rules.startRound(f) end
		expect.equal(f.players[1].energy, 6)
	end)

	-- Discarded cards never come back: a 9 card deck gives 5, then 4, then nothing.
	t.test("discarded cards stay gone", function()
		local f = start("PetA")
		local p = f.players[1]
		local sizes = {}
		for _ = 1, 3 do
			table.insert(sizes, #p.hand)
			while #p.hand > 0 do Rules.discard(f, "p1", p.hand[1].id) end
			Rules.startRound(f)
		end
		expect.deepEqual(sizes, { 5, 4, 0 })
	end)

	-- Played cards never come back either. The deck starts with 3 Big Hits on top of 3 Power Ups.
	t.test("played cards stay gone", function()
		local f = start("PetA")
		f.enemies[1].health = 1000
		local p = f.players[1]
		p.maxHealth, p.health = 1000, 1000
		for _ = 1, 9 do
			p.energy = 6
			expect.truthy(Rules.cast(f, "p1", p.hand[1].id, "e1"))
			Rules.playRound(f)
			Rules.startRound(f)
		end
		expect.equal(#p.hand, 0)
	end)

	-- With no cards left a player stays in the fight, can only pass, and can still be hit.
	t.test("a player with no cards can still pass", function()
		local f = start("PetA")
		local p = f.players[1]
		p.deck, p.hand = {}, {}
		expect.truthy(Rules.pass(f, "p1"))
		Rules.playRound(f)
		expect.equal(p.health, 92)
		expect.equal(Rules.result(f), nil)
	end)

	-- One player faces 1 enemy, two face 2 and three face 4.
	t.test("enemies grow with the number of players", function()
		local f = Rules.new(function(n) return n end)
		local totals = {}
		for i = 1, 3 do
			Rules.addPlayer(f, "p" .. i, "Player", { "PetA" })
			for _ = 1, Rules.enemiesNeeded(f) do Rules.addEnemy(f, "e" .. #f.enemies + 1) end
			table.insert(totals, #f.enemies)
		end
		expect.deepEqual(totals, { 1, 2, 4 })
	end)

	-- Enemies stay when a player leaves, and coming back does not bring more, even if some were defeated.
	t.test("leaving and rejoining does not change the enemies", function()
		local f = Rules.new(function(n) return n end)
		for i = 1, 3 do Rules.addPlayer(f, "p" .. i, "Player", { "PetA" }) end
		for i = 1, 4 do Rules.addEnemy(f, "e" .. i) end
		f.enemies[1].out = true
		Rules.removePlayer(f, "p3")
		expect.equal(#f.enemies, 4)
		expect.equal(Rules.enemiesNeeded(f), 0)
		Rules.addPlayer(f, "p3", "Player", { "PetA" })
		expect.equal(Rules.enemiesNeeded(f), 0)
	end)

	-- Refused choices: too expensive, not owned, bad target, choosing twice.
	t.test("refuses choices that are not allowed", function()
		local f = start("PetA")
		local p = f.players[1]
		expect.falsy(Rules.cast(f, "p1", give(p, "BigHit", 2), "e1"))
		expect.falsy(Rules.cast(f, "p1", 9999, "e1"))
		local id = give(p, "QuickHit")
		expect.falsy(Rules.cast(f, "p1", id, "p1"))
		expect.falsy(Rules.cast(f, "p1", id, nil))
		expect.truthy(Rules.cast(f, "p1", id, "e1"))
		expect.falsy(Rules.cast(f, "p1", id, "e1"))
		expect.falsy(Rules.pass(f, "p1"))
	end)

	-- Casting costs energy and does the listed damage.
	t.test("quick hit does 15 and costs 1", function()
		local f = start("PetA")
		castNow(f, "QuickHit", "e1")
		expect.equal(f.enemies[1].health, 55)
		expect.equal(f.players[1].energy, 5)
	end)

	-- Power Up and Trap both add 50% to one hit, then are used up.
	t.test("power up and trap combine once", function()
		local f = start("PetA")
		f.enemies[1].health = 1000
		f.players[1].effects.powerUp = true
		f.enemies[1].effects.trap = true
		castNow(f, "AreaHit")
		expect.equal(f.enemies[1].health, 955)
		Rules.startRound(f)
		castNow(f, "AreaHit")
		expect.equal(f.enemies[1].health, 935)
	end)

	-- Burn ticks for 4 rounds starting now, and ignores and keeps Trap.
	t.test("burn does 10 for 4 rounds and leaves trap alone", function()
		local f = start("PetA")
		f.enemies[1].health = 1000
		f.enemies[1].effects.trap = true
		castNow(f, "Burn", "e1")
		for _ = 1, 5 do Rules.startRound(f) Rules.playRound(f) end
		expect.equal(f.enemies[1].health, 960)
		expect.truthy(f.enemies[1].effects.trap)
	end)

	-- Shield halves one hit only.
	t.test("shield halves the next hit", function()
		local f = start("PetC")
		castNow(f, "Shield", "p1")
		expect.equal(f.players[1].health, 96)
		Rules.startRound(f)
		Rules.playRound(f)
		expect.equal(f.players[1].health, 88)
	end)

	-- Healing cannot go above full health.
	t.test("healing stops at full health", function()
		local f = start("PetC")
		f.players[1].health = 90
		local events = castNow(f, "Heal", "p1")
		expect.equal(events[1].hits[1].heal, 10)
	end)

	-- Pattern: 8, 8, 20, with a warning before the heavy hit.
	t.test("enemy repeats 8, 8, 20 and charges before the heavy hit", function()
		local f = start("PetA")
		local health, charging = {}, {}
		for _ = 1, 4 do
			Rules.playRound(f)
			table.insert(health, f.players[1].health)
			table.insert(charging, f.enemies[1].effects.charging == true)
			Rules.startRound(f)
		end
		expect.deepEqual(health, { 92, 84, 64, 56 })
		expect.deepEqual(charging, { false, true, false, false })
	end)

	-- Defeating the last enemy ends the round before it can act.
	t.test("winning stops the enemy from acting", function()
		local f = start("PetA")
		f.enemies[1].health = 10
		castNow(f, "QuickHit", "e1")
		expect.equal(Rules.result(f), "won")
		expect.equal(f.players[1].health, 100)
	end)

	-- If the first player defeats the target, the second player's spell hits the other enemy.
	t.test("spells move to another enemy if the target is gone", function()
		local f = start("PetA", "PetC")
		f.enemies[1].health = 5
		local a, b = give(f.players[1], "QuickHit"), give(f.players[2], "QuickHit")
		Rules.cast(f, "p1", a, "e1")
		Rules.cast(f, "p2", b, "e1")
		expect.truthy(Rules.everyoneChose(f))
		Rules.playRound(f)
		expect.equal(f.enemies[2].health, 55)
	end)

	-- The fight goes on while one player remains, and is lost when none do.
	t.test("lost only when every player is out", function()
		local f = start("PetA", "PetC")
		f.players[2].health = 1
		Rules.playRound(f)
		expect.truthy(f.players[2].out)
		expect.equal(Rules.result(f), nil)
		Rules.startRound(f)
		Rules.pass(f, "p1")
		expect.truthy(Rules.everyoneChose(f))
		f.players[1].health = 1
		Rules.playRound(f)
		expect.equal(Rules.result(f), "lost")
	end)
end
