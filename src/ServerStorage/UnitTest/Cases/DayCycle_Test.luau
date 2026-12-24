-- Tests how long day and night are, and that the sky never jumps.
return function(t)
	local DayCycle = require(game.ReplicatedStorage.Shared.DayCycle)
	local expect = t.expect

	t.test("day and night are 15 minutes each, with dusk and dawn between them", function()
		local lengths, order = {}, {}
		for second = 0, DayCycle.Length - 1 do
			local part = DayCycle.part(second)
			if order[#order] ~= part then
				table.insert(order, part)
			end
			lengths[part] = (lengths[part] or 0) + 1
		end
		expect.deepEqual(order, { "Day", "Dusk", "Night", "Dawn" })
		expect.equal(lengths.Day, 15 * 60)
		expect.equal(lengths.Night, 15 * 60)
		expect.equal(lengths.Dusk, lengths.Dawn)
	end)

	t.test("lamps are off by day and on at night", function()
		expect.equal(DayCycle.look(450).Lamps, 0)
		expect.equal(DayCycle.look(900 + 120 + 450).Lamps, 1)
	end)

	t.test("the sky changes smoothly, also when the cycle starts over", function()
		for second = 0, DayCycle.Length do
			local a, b = DayCycle.look(second), DayCycle.look(second + 1)
			local hours = (b.Lighting.ClockTime - a.Lighting.ClockTime) % 24
			expect.truthy(hours > 0 and hours < 0.05)
			expect.truthy(math.abs(a.Lighting.Brightness - b.Lighting.Brightness) < 0.1)
			expect.truthy(math.abs(a.Atmosphere.Density - b.Atmosphere.Density) < 0.01)
			expect.truthy(math.abs(a.Lamps - b.Lamps) < 0.05)
		end
	end)
end
