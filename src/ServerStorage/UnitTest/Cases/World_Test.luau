-- Tests the way between areas, and where monsters roam and fight.
return function(t)
	local Areas = require(game.ServerScriptService.World.Areas)
	local Travel = require(game.ServerScriptService.World.Travel)
	local Runner = require(game.ServerScriptService.Fights.FightRunner)
	local Roaming = require(game.ReplicatedStorage.Shared.Roaming)
	local Layout = require(game.ServerScriptService.World.TownLayout)
	local Meshes = require(game.ServerScriptService.World.TownMeshes)
	local expect = t.expect

	t.test("the town and both streets lead to each other and back", function()
		for _, street in { "Street 1", "Street 2" } do
			expect.truthy(Travel.arrival("Town", street))
			expect.truthy(Travel.arrival(street, "Town"))
		end
		expect.falsy(Travel.arrival("Street 1", "Street 2"))
	end)

	t.test("nobody arrives inside a transfer", function()
		for _, transfer in Areas.Transfers do
			for _, other in Areas.Transfers do
				expect.truthy((transfer.arrive.Position - other.at.Position).Magnitude > 20)
			end
		end
	end)

	t.test("every piece has an uploaded mesh", function()
		for name in Layout.Meshes do
			expect.truthy(Meshes.Pieces[name])
		end
	end)

	t.test("every street has monsters, and two fights never overlap", function()
		local monsters, streets = Areas.monsters(), {}
		for i, monster in monsters do
			streets[monster.area] = true
			for j, other in monsters do
				if i < j then
					local a = Roaming.closestOnLine(other.from, monster.from, monster.to)
					local b = Roaming.closestOnLine(a, other.from, other.to)
					expect.truthy((a - b).Magnitude >= Runner.Radius * 2)
				end
			end
		end
		expect.deepEqual(streets, { ["Street 1"] = true, ["Street 2"] = true })
	end)

	t.test("a monster walks from one point to the next and stops there", function()
		local model = Instance.new("Model")
		expect.equal(Roaming.at(model, 0), nil)
		local seconds = Roaming.walk(model, Vector3.zero, Vector3.new(12, 0, 0), 100)
		expect.equal(seconds, 12 / Roaming.Speed)
		expect.truthy((Roaming.at(model, 100 + seconds / 2) - Vector3.new(6, 0, 0)).Magnitude < 0.01)
		expect.truthy((Roaming.at(model, 500) - Vector3.new(12, 0, 0)).Magnitude < 0.01)
		model:Destroy()
	end)
end
