-- Numbers and spells for the first playable version.
-- Design: obsidian-vault/WizzyGame/Project/First playable version.md
local FightData = {}

FightData.MaxPlayers = 2
FightData.ChooseSeconds = 30
FightData.HandSize = 5
FightData.CopiesPerSpell = 3
FightData.MaxEnergy = 6
FightData.PlayerHealth = 100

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

FightData.Sets = {
	Attack = { "QuickHit", "PowerUp", "AreaHit", "Burn", "BigHit" },
	Support = { "QuickHit", "Shield", "Trap", "Heal", "GroupHeal" },
}

return FightData
