-- Tests the three pet slots: equipping, swapping, removing, and everything a player must not be able to do.
return function(t)
	local Party = require(game.ServerScriptService.Fights.Party)
	local expect = t.expect

	local function full()
		return { owned = { "PetA", "PetB", "PetC" }, slots = { "PetA", "PetB", false } }
	end

	t.test("a new player has only their starter, in the first slot", function()
		local party = Party.new("PetB")
		expect.deepEqual(party, { owned = { "PetB" }, slots = { "PetB", false, false } })
	end)

	t.test("equipping fills a slot, and a pet already equipped swaps places", function()
		local party = full()
		expect.truthy(Party.equip(party, 3, "PetC"))
		expect.deepEqual(party.slots, { "PetA", "PetB", "PetC" })
		expect.truthy(Party.equip(party, 1, "PetC"))
		expect.deepEqual(party.slots, { "PetC", "PetB", "PetA" })
	end)

	t.test("the first filled slot holds the first pet", function()
		local party = full()
		expect.truthy(Party.equip(party, 1, nil))
		expect.deepEqual(party.slots, { false, "PetB", false })
		expect.deepEqual(Party.equipped(party), { "PetB" })
	end)

	t.test("the last pet cannot be removed, but can change slots", function()
		local party = Party.new("PetA")
		expect.falsy(Party.equip(party, 1, nil))
		expect.truthy(Party.equip(party, 3, "PetA"))
		expect.deepEqual(party.slots, { false, false, "PetA" })
	end)

	t.test("refuses pets the player does not own and slots that do not exist", function()
		local party = Party.new("PetA")
		for _, slot in { 0, 4, 1.5, -1, 0 / 0, math.huge, "1", {} } do
			expect.falsy(Party.equip(party, slot, "PetA"))
			expect.falsy(Party.equip(party, slot, nil))
		end
		for _, pet in { "PetB", "Dragon", 1, {}, true, false } do
			expect.falsy(Party.equip(party, 2, pet))
		end
		expect.deepEqual(party.slots, { "PetA", false, false })
	end)
end
