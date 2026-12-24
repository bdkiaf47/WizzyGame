-- The pet that walks beside each player outside fights. PetFollow moves it smoothly on every player's screen.
local Pets = require(script.Parent.Pets)

local Followers = {}

local BESIDE = CFrame.new(-3.8, 0, 0) -- on the player's left, the same as in a fight
local MOVED = 10 -- studs. The server only needs a rough position, so the pet is loaded for players near its owner.

local following = {} -- player -> { creature, pet }

function Followers.clear(player)
	if following[player] then
		following[player].pet:Destroy()
		following[player] = nil
	end
end

-- Makes sure this pet, and only this one, is beside the player.
function Followers.follow(player, creatureId, root)
	local place = (root.CFrame * BESIDE).Position
	local current = following[player]
	-- Falling out of the world can destroy the pet. It is made again then.
	if current and current.creature == creatureId and current.pet.Parent and current.pet.PrimaryPart then
		if (current.pet.PrimaryPart.Position - place).Magnitude > MOVED then
			current.pet:PivotTo(CFrame.new(place))
		end
		return
	end
	Followers.clear(player)
	local pet = Pets.new(creatureId, place - Vector3.new(0, 3, 0))
	pet:SetAttribute("Owner", player.UserId)
	pet:AddTag("FollowingPet")
	following[player] = { creature = creatureId, pet = pet }
end

return Followers
