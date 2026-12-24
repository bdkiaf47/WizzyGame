-- Tests where everyone stands: players in an arc at the bottom of the circle and enemies in an arc at the top,
-- filled from the left as the players see it. Left is -X, and the enemies' side is -Z.
return function(t)
	local Runner = require(game.ServerScriptService.Fights.FightRunner)
	local TestArea = require(game.ServerScriptService.Fights.TestArea)
	local expect = t.expect

	local function checkSide(places, count, towardMiddle)
		expect.equal(#places, count)
		for i, place in places do
			local mirror = places[count + 1 - i]
			expect.truthy(place.Magnitude < TestArea.Radius - 2.5) -- fully on the stone circle
			expect.truthy(math.abs(place.X + mirror.X) < 0.01 and math.abs(place.Z - mirror.Z) < 0.01)
			if i > 1 then
				expect.truthy(place.X - places[i - 1].X > 10.5) -- room for pets on both sides
			end
		end
		-- The outer places curve in toward the other side.
		expect.truthy((places[1].Z - places[2].Z) * towardMiddle > 1)
	end

	t.test("three players stand in an arc, first one on the left", function()
		checkSide(Runner.PlayerPlaces, 3, -1)
		expect.truthy(Runner.PlayerPlaces[1].Z > 0)
	end)

	t.test("four enemies stand in an arc across from the players", function()
		checkSide(Runner.EnemyPlaces, 4, 1)
		expect.truthy(Runner.EnemyPlaces[1].Z < 0)
	end)
end
