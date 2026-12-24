-- Tests that every pet can be built and moved as one piece, and that Pet C uses its real model.
return function(t)
	local Data = require(game.ReplicatedStorage.Shared.FightData)
	local Pets = require(game.ServerScriptService.Fights.Pets)
	local expect = t.expect
	local FAR = Vector3.new(0, 500, 0)

	t.test("every pet moves as one piece and blocks nobody", function()
		for id, creature in Data.Creatures do
			local pet = Pets.new(id, FAR)
			local before = pet:FindFirstChildWhichIsA("WeldConstraint", true).Part1.Position
			pet.PrimaryPart.CFrame += Vector3.new(0, 10, 0)
			local moved = pet:FindFirstChildWhichIsA("WeldConstraint", true).Part1.Position - before
			local solid = false
			for _, part in pet:GetDescendants() do
				solid = solid or (part:IsA("BasePart") and part.CanCollide)
			end
			pet:Destroy()
			expect.equal(pet.Name, creature.name)
			expect.falsy(solid)
			expect.truthy((moved - Vector3.new(0, 10, 0)).Magnitude < 0.1)
		end
	end)

	-- The model is downloaded when the game starts, so it may take a moment.
	t.test("Pet C is the earth dragon, facing the enemies with its feet on the ground", function()
		local pet, tail
		local start = os.clock()
		repeat
			if pet then
				pet:Destroy()
				task.wait(0.5)
			end
			pet = Pets.new("PetC", FAR)
			tail = pet:FindFirstChild("Tail")
		until tail or os.clock() - start > 10
		local head, foot = pet:FindFirstChild("Head"), pet:FindFirstChild("FrontLeftLeg")
		pet:Destroy()
		expect.truthy(tail)
		expect.truthy(tail.Position.Z > FAR.Z + 1 and head.Position.Z < FAR.Z - 1)
		expect.truthy(tail.TextureID ~= "")
		expect.truthy(math.abs(foot.Position.Y - foot.Size.Y / 2 - FAR.Y) < 0.1)
	end)
end
