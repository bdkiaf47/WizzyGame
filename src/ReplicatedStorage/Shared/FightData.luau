-- Numbers, moves and creatures. All of them are placeholders.
-- Design: "First playable version" and "Starting creature and cards" in the design vault.
local FightData = {}

FightData.MaxPlayers = 3
FightData.EnemiesForPlayers = { 1, 2, 4 } -- how many enemies one, two and three players face
FightData.ChooseSeconds = 30
FightData.HandSize = 5
FightData.CopiesPerSpell = 3
FightData.MaxEnergy = 6
FightData.PlayerHealth = 100
FightData.MaxCreatures = 3
FightData.PetStepSeconds = 1 -- how long a pet takes to run to the middle, and to run back

FightData.Enemy = {
	name = "Test Enemy",
	health = 70,
	-- Repeats forever. The enemy visibly charges before a heavy hit.
	pattern = { { spell = "LightHit", damage = 8 }, { spell = "LightHit", damage = 8 }, { spell = "HeavyHit", damage = 20, heavy = true } },
}

-- target: enemy, ally (includes yourself), self, allEnemies or allAllies
FightData.Spells = {
	QuickHit = { name = "Quick Hit", cost = 1, target = "enemy", damage = 15, text = "15 damage to one enemy" },
	PowerUp = { name = "Power Up", cost = 1, target = "self", text = "Your next damage spell does 50% more" },
	AreaHit = { name = "Area Hit", cost = 2, target = "allEnemies", damage = 20, text = "20 damage to every enemy" },
	Burn = { name = "Burn", cost = 2, target = "enemy", burnDamage = 10, burnRounds = 4, text = "10 damage each round for 4 rounds" },
	BigHit = { name = "Big Hit", cost = 3, target = "enemy", damage = 55, text = "55 damage to one enemy" },
	Shield = { name = "Shield", cost = 1, target = "ally", text = "Halves the next hit one player takes" },
	Trap = { name = "Trap", cost = 1, target = "enemy", text = "The next hit on one enemy does 50% more" },
	Heal = { name = "Heal", cost = 2, target = "ally", heal = 35, text = "Restores 35 health to one player" },
	GroupHeal = { name = "Group Heal", cost = 3, target = "allAllies", heal = 25, text = "Restores 25 health to every player" },
}

-- The creatures a player can start with. Every one needs a move that does damage, so it can win alone.
FightData.Creatures = {
	PetA = { name = "Pet A", style = "Attacker", moves = { "QuickHit", "PowerUp", "BigHit" } },
	PetB = { name = "Pet B", style = "Trickster", moves = { "Burn", "Trap", "AreaHit" } },
	PetC = { name = "Pet C", style = "Protector", moves = { "QuickHit", "Shield", "Heal" } },
}
FightData.Starters = { "PetA", "PetB", "PetC" }

-- Every move these pets bring, and the pet that uses it. If two pets share a move, it belongs to the earlier one.
function FightData.movesOf(creatureIds)
	local moves, seen = {}, {}
	for _, id in creatureIds do
		for _, spell in FightData.Creatures[id].moves do
			if not seen[spell] then
				seen[spell] = true
				table.insert(moves, { spell = spell, pet = id })
			end
		end
	end
	return moves
end

return FightData
