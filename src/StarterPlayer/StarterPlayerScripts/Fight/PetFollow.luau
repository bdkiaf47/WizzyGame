-- Keeps each player's first pet beside them outside fights. Only visual, and worked out on each player's screen.
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")

local PetFollow = {}

local SIDE = 3.8 -- studs to the player's left, the same as in a fight
local HEIGHT = 1.3 -- from the ground to the middle of the pet
local TOO_FAR = 25 -- after a teleport the pet appears beside the player instead of running there

local FLAT = Vector3.new(1, 0, 1)
local places = {} -- pet -> where it is and which way it faces
CollectionService:GetInstanceRemovedSignal("FollowingPet"):Connect(function(pet)
	places[pet] = nil
end)

-- Only solid ground counts, so pets and effects are ignored. Characters are left out too.
local function groundUnder(position, feet, characters)
	local params = RaycastParams.new()
	params.RespectCanCollide = true
	params.FilterDescendantsInstances = characters
	local hit = workspace:Raycast(Vector3.new(position.X, feet + 3, position.Z), Vector3.new(0, -12, 0), params)
	return if hit then hit.Position.Y else feet
end

function PetFollow.step(seconds)
	if seconds <= 0 then
		return
	end
	local characters = {}
	for _, player in Players:GetPlayers() do
		table.insert(characters, player.Character)
	end
	for _, pet in CollectionService:GetTagged("FollowingPet") do
		local owner = Players:GetPlayerByUserId(pet:GetAttribute("Owner") or 0)
		local character = owner and owner.Character
		local body = character and character:FindFirstChild("HumanoidRootPart")
		local humanoid = character and character:FindFirstChildOfClass("Humanoid")
		local root = pet.PrimaryPart
		if body and humanoid and root and pet:IsDescendantOf(workspace) then
			local look = body.CFrame.LookVector * FLAT
			look = if look.Magnitude > 0.01 then look.Unit else Vector3.zAxis
			local target = body.Position * FLAT + Vector3.new(look.Z, 0, -look.X) * SIDE
			local feet = body.Position.Y - body.Size.Y / 2 - humanoid.HipHeight
			local place = places[pet]
			if not place or (place.at - target).Magnitude > TOO_FAR then
				place = { at = target, face = look, ground = groundUnder(target, feet, characters) }
				places[pet] = place
			end
			local before = place.at
			place.at = before:Lerp(target, 1 - math.exp(-12 * seconds))
			local moved = place.at - before
			-- It looks where it runs, and the same way as its player when standing.
			local wanted = if moved.Magnitude / seconds > 2 then moved.Unit else look
			local turned = place.face:Lerp(wanted, 1 - math.exp(-10 * seconds))
			place.face = if turned.Magnitude > 0.05 then turned.Unit else wanted
			place.ground += (groundUnder(place.at, feet, characters) - place.ground) * (1 - math.exp(-15 * seconds))
			local at = place.at + Vector3.new(0, place.ground + HEIGHT, 0)
			root.CFrame = CFrame.lookAlong(at, place.face)
		end
	end
end

return PetFollow
