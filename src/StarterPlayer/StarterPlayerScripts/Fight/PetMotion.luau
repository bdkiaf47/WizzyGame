-- Moves the legs, head and tail of pets that have joints. Only visual, and worked out on each player's screen.
-- The legs follow how fast the pet is really moving, so they work for any movement.
local CollectionService = game:GetService("CollectionService")

local PetMotion = {}

local FULL_SPEED = 8 -- studs a second at which the legs swing all the way
local STEPS_PER_STUD = 0.3
local MAX_STEPS = 3.5 -- a second, so a fast dash does not blur the legs
-- Opposite legs swing together, like a trotting fox.
local LEGS = { FrontL = 0, HindR = 0, FrontR = math.pi, HindL = math.pi }

local moving = {} -- pet -> where it was, how far through a step it is, and how hard it is running
CollectionService:GetInstanceRemovedSignal("MovingPet"):Connect(function(pet)
	moving[pet] = nil
end)

-- How far each piece turns from its resting pose. cycle: how far through a step. run: 0 standing to 1 running. now: seconds.
function PetMotion.pose(cycle, run, now)
	local pose = {
		Body = CFrame.new(0, 0.18 * run * math.abs(math.sin(cycle)), 0) * CFrame.Angles(0.05 * run * math.sin(cycle * 2), 0, 0),
		Head = CFrame.Angles(0.03 * math.sin(now * 1.7) - 0.06 * run * math.sin(cycle * 2), 0, 0),
		Tail = CFrame.Angles(0.06 * math.sin(now * 2.3) + 0.12 * run * math.sin(cycle * 2), 0.16 * math.sin(now * 1.9), 0),
	}
	for leg, offset in LEGS do
		local swing = cycle + offset
		pose["Upper" .. leg] = CFrame.Angles(0.65 * run * math.sin(swing), 0, 0)
		pose["Lower" .. leg] = CFrame.Angles(-0.8 * run * math.max(0, math.cos(swing)), 0, 0) -- the knee folds while the leg comes forward
	end
	return pose
end

-- A more natural step: each paw tucks up as it comes forward, and the knee gives a little while the paw is on the ground.
-- The numbers are tuned for the shadow cat, so its front and back paws never touch and stay on the ground.
function PetMotion.kneePose(cycle, run, now)
	local pose = PetMotion.pose(cycle, run, now)
	pose.Body = CFrame.new(0, 0.05 * run * (1 + math.abs(math.sin(cycle))), 0) * CFrame.Angles(0.05 * run * math.sin(cycle * 2), 0, 0)
	for leg, offset in LEGS do
		local swing = cycle + offset
		local hind = leg == "HindL" or leg == "HindR"
		local lift = math.max(0, math.cos(swing + (if hind then 0.3 else -0.25))) -- back paws lift early, front paws late
		local give = math.max(0, -math.cos(swing))
		pose["Upper" .. leg] = CFrame.Angles(run * (0.45 * math.sin(swing) + 0.4 * lift + 0.12 * give), 0, 0)
		pose["Lower" .. leg] = CFrame.Angles(-run * ((if hind then 1.05 else 1.5) * lift + 0.25 * give), 0, 0)
	end
	return pose
end

function PetMotion.step(seconds)
	if seconds <= 0 then
		return
	end
	for _, pet in CollectionService:GetTagged("MovingPet") do
		local root = pet.PrimaryPart
		if root and pet:IsDescendantOf(workspace) then
			local at = root.Position
			local state = moving[pet] or { at = at, cycle = 0, run = 0 }
			moving[pet] = state
			local moved = (at - state.at) * Vector3.new(1, 0, 1)
			local speed = moved.Magnitude / seconds
			local direction = if moved:Dot(root.CFrame.LookVector) < 0 then -1 else 1 -- legs step backward when the pet does
			state.at = at
			state.run += (math.min(speed / FULL_SPEED, 1) - state.run) * math.min(seconds * 14, 1)
			state.cycle += direction * math.min(speed * STEPS_PER_STUD, MAX_STEPS) * 2 * math.pi * seconds
			-- A pet with big feet has a Stride below 1, for shorter steps.
			local pose = if pet:GetAttribute("BendsKnees") then PetMotion.kneePose else PetMotion.pose
			for name, turn in pose(state.cycle, state.run * (pet:GetAttribute("Stride") or 1), os.clock()) do
				local piece = pet:FindFirstChild(name)
				local joint = piece and piece:FindFirstChild("Joint")
				if joint then
					joint.Transform = turn
				end
			end
		end
	end
end

return PetMotion
