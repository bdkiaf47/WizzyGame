-- Which pets a player owns and which are in their three slots. Only the server changes this.
-- An empty slot is false. The first filled slot holds the player's first pet, the second filled slot their second, and so on.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Data = require(ReplicatedStorage.Shared.FightData)

local Party = {}

function Party.new(starter)
	local party = { owned = { starter }, slots = table.create(Data.MaxCreatures, false) }
	party.slots[1] = starter
	return party
end

-- Puts a pet in a slot, or empties the slot when there is no pet. A pet already in another slot swaps places.
-- Returns false when that is not allowed. Nothing changes in that case.
function Party.equip(party, slot, creatureId)
	if type(slot) ~= "number" or not (slot >= 1 and slot <= Data.MaxCreatures and slot % 1 == 0) then
		return false
	end
	local slots = party.slots
	if creatureId == nil then
		-- The last pet has to stay, because a player without pets has no cards.
		if not slots[slot] or #Party.equipped(party) == 1 then
			return false
		end
		slots[slot] = false
		return true
	end
	if not table.find(party.owned, creatureId) or slots[slot] == creatureId then
		return false
	end
	local from = table.find(slots, creatureId)
	if from then
		slots[from] = slots[slot]
	end
	slots[slot] = creatureId
	return true
end

-- The equipped pets in order, without the empty slots.
function Party.equipped(party)
	local list = {}
	for slot = 1, Data.MaxCreatures do
		if party.slots[slot] then
			table.insert(list, party.slots[slot])
		end
	end
	return list
end

return Party
