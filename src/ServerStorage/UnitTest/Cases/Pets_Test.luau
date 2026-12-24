-- Tests that every pet can be built and moved as one piece, that Pets A and C use their real models, and that legs move.
return function(t)
	local Data = require(game.ReplicatedStorage.Shared.FightData)
	local Pets = require(game.ServerScriptService.Fights.Pets)
	local expect = t.expect
	local FAR = Vector3.new(0, 500, 0)

	t.test("every pet moves as one piece and blocks nobody", function()
		for id, creature in Data.Creatures do
			local pet = Pets.new(id, FAR)
			local before = {}
			for _, part in pet:GetDescendants() do
				if part:IsA("BasePart") then
					before[part] = part.Position
				end
			end
			pet.PrimaryPart.CFrame += Vector3.new(0, 10, 0)
			local solid, leftBehind = false, false
			for part, position in before do
				solid = solid or part.CanCollide
				leftBehind = leftBehind or (part.Position - position - Vector3.new(0, 10, 0)).Magnitude > 0.1
			end
			pet:Destroy()
			expect.equal(pet.Name, creature.name)
			expect.falsy(solid)
			expect.falsy(leftBehind)
		end
	end)

	-- Models are downloaded when the game starts, so they may take a moment.
	local function withModel(id, pieceName)
		local pet, piece
		local start = os.clock()
		repeat
			if pet then
				pet:Destroy()
				task.wait(0.5)
			end
			pet = Pets.new(id, FAR)
			piece = pet:FindFirstChild(pieceName)
		until piece or os.clock() - start > 10
		return pet, piece
	end

	t.test("Pet A is a fox that faces the enemies, stands on the ground and has every joint", function()
		local pet, head = withModel("PetA", "Head")
		local joints, lowest = 0, math.huge
		for _, part in pet:GetChildren() do
			if part:FindFirstChild("Joint") then
				joints += 1
				lowest = math.min(lowest, part.Position.Y - part.Size.Y / 2)
			end
		end
		pet:Destroy()
		expect.truthy(head)
		expect.truthy(head.Position.Z < FAR.Z - 1)
		expect.truthy(head.TextureID ~= "")
		expect.equal(joints, 11)
		expect.truthy(math.abs(lowest - FAR.Y) < 0.1)
	end)

	t.test("legs rest when standing, and opposite legs swing together when running", function()
		local PetMotion = require(game.StarterPlayer.StarterPlayerScripts.Fight.PetMotion)
		local function forward(pose, name)
			return (pose[name] * Vector3.new(0, -1, 0)).Z
		end
		local rest, run = PetMotion.pose(1, 0, 0), PetMotion.pose(math.pi / 2, 1, 0)
		expect.truthy(math.abs(forward(rest, "UpperFrontL")) < 0.001)
		expect.truthy(math.abs(forward(rest, "LowerHindR")) < 0.001)
		expect.truthy(forward(run, "UpperFrontL") < -0.3 and forward(run, "UpperHindR") < -0.3)
		expect.truthy(forward(run, "UpperFrontR") > 0.3 and forward(run, "UpperHindL") > 0.3)
	end)

	t.test("Pet C is the earth dragon, facing the enemies with its feet on the ground", function()
		local pet, tail = withModel("PetC", "Tail")
		local head, foot = pet:FindFirstChild("Head"), pet:FindFirstChild("FrontLeftLeg")
		pet:Destroy()
		expect.truthy(tail)
		expect.truthy(tail.Position.Z > FAR.Z + 1 and head.Position.Z < FAR.Z - 1)
		expect.truthy(tail.TextureID ~= "")
		expect.truthy(math.abs(foot.Position.Y - foot.Size.Y / 2 - FAR.Y) < 0.1)
	end)
end
