-- Tests that every pet can be built and moved as one piece, that all three use their real models, and that legs move.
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

	-- Checks that a pet faces the enemies, stands on the ground and has every joint, and returns the pet's stride.
	local function checkMovingPet(id)
		local pet, head = withModel(id, "Head")
		local joints, lowest = 0, math.huge
		for _, part in pet:GetChildren() do
			if part:FindFirstChild("Joint") then
				joints += 1
				lowest = math.min(lowest, part.Position.Y - part.Size.Y / 2)
			end
		end
		local stride = pet:GetAttribute("Stride")
		local tail = pet:FindFirstChild("Tail")
		pet:Destroy()
		expect.truthy(head)
		expect.truthy(head.Position.Z < FAR.Z - 0.5 and tail.Position.Z > FAR.Z + 1)
		expect.truthy(head.TextureID ~= "")
		expect.equal(joints, 11)
		expect.truthy(math.abs(lowest - FAR.Y) < 0.1)
		return stride
	end

	t.test("Pet A is the fox, with full steps", function()
		expect.equal(checkMovingPet("PetA"), nil)
	end)

	t.test("Pet B is the shadow cat, with slightly short steps and its crystals", function()
		expect.equal(checkMovingPet("PetB"), 0.8)
		local pet, crystals = withModel("PetB", "Crystals")
		pet:Destroy()
		expect.truthy(crystals)
	end)

	-- Longer steps would push its big feet through each other.
	t.test("Pet C is the earth dragon, with short steps", function()
		expect.equal(checkMovingPet("PetC"), 0.32)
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

	t.test("only Pet B bends its knees far, and only on the legs coming forward", function()
		local PetMotion = require(game.StarterPlayer.StarterPlayerScripts.Fight.PetMotion)
		for id in Data.Creatures do
			local pet = withModel(id, "Head")
			local bends = pet:GetAttribute("BendsKnees")
			pet:Destroy()
			expect.equal(bends, if id == "PetB" then true else nil)
		end
		local function bend(pose, name)
			local _, angle = pose[name]:ToAxisAngle()
			return math.abs(angle)
		end
		local rest, step = PetMotion.kneePose(0, 0, 0), PetMotion.kneePose(0, 1, 0)
		expect.truthy(bend(rest, "LowerFrontL") < 0.001 and bend(rest, "LowerHindR") < 0.001)
		expect.truthy(bend(step, "LowerFrontL") > 0.9 and bend(step, "LowerHindR") > 0.9)
		expect.truthy(bend(step, "LowerFrontR") < 0.3 and bend(step, "LowerHindL") < 0.3)
	end)
end
