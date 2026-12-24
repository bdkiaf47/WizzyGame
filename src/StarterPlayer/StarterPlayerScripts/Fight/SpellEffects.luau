-- Simple 3D effects for each spell. These are only visual; the server has already decided the result.
local Debris = game:GetService("Debris")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local Data = require(ReplicatedStorage.Shared.FightData)

local IMPACT_SECONDS = 0.7 -- matches FightRunner
local SpellEffects = {}

local function part(props)
	local p = Instance.new("Part")
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.CastShadow = false
	p.Material = Enum.Material.Neon
	for key, value in props do
		p[key] = value
	end
	p.Parent = workspace
	Debris:AddItem(p, 4)
	return p
end

local function tween(p, seconds, goal, style, direction)
	TweenService:Create(p, TweenInfo.new(seconds, style or Enum.EasingStyle.Quad, direction or Enum.EasingDirection.Out), goal):Play()
end

local function ball(position, size, color, material)
	return part({ Shape = Enum.PartType.Ball, Size = Vector3.one * size, Position = position, Color = color, Material = material })
end

local function burst(position, color, size)
	local flash = ball(position, 1, color)
	tween(flash, 0.4, { Size = Vector3.one * size, Transparency = 1 })
	for i = 1, 8 do
		local angle = i / 8 * math.pi * 2
		local spark = ball(position, 0.6, color)
		tween(spark, 0.5, { Position = position + Vector3.new(math.cos(angle), 0.6, math.sin(angle)) * size * 0.8, Size = Vector3.one * 0.1, Transparency = 1 })
	end
end

local function ring(position, color, size, seconds)
	local flat = CFrame.new(position) * CFrame.Angles(0, 0, math.rad(90))
	local p = part({ Shape = Enum.PartType.Cylinder, Size = Vector3.new(0.3, 1, 1), CFrame = flat, Color = color, Transparency = 0.2 })
	tween(p, seconds, { Size = Vector3.new(0.3, size, size), Transparency = 1 })
end

local function throw(from, to, color, size, material)
	local p = ball(from, size, color, material or Enum.Material.Neon)
	tween(p, IMPACT_SECONDS, { Position = to }, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
	task.delay(IMPACT_SECONDS, function()
		p:Destroy()
		burst(to, color, size * 3)
	end)
	return p
end

local function rise(position, color)
	for i = 1, 10 do
		local angle = i / 10 * math.pi * 2
		local start = position + Vector3.new(math.cos(angle) * 2.5, -2.5, math.sin(angle) * 2.5)
		local spark = ball(start, 0.7, color)
		tween(spark, 1.2, { Position = start + Vector3.new(0, 7, 0), Transparency = 1 })
	end
end

local function number(model, text, color)
	local position = model:GetPivot().Position + Vector3.new(0, 3, 0)
	local anchor = part({ Size = Vector3.one * 0.1, Position = position, Transparency = 1 })
	local gui = Instance.new("BillboardGui")
	gui.Size = UDim2.fromOffset(120, 50)
	local label = Instance.new("TextLabel")
	label.BackgroundTransparency = 1
	label.Size = UDim2.fromScale(1, 1)
	label.Font = Enum.Font.GothamBlack
	label.TextSize = 34
	label.TextColor3 = color
	label.TextStrokeTransparency = 0
	label.Text = text
	label.Parent = gui
	gui.Parent = anchor
	tween(anchor, 1.3, { Position = position + Vector3.new(0, 4, 0) })
	Debris:AddItem(anchor, 1.3)
end

local GOLD, FIRE, ROCK = Color3.fromRGB(255, 200, 60), Color3.fromRGB(255, 110, 30), Color3.fromRGB(130, 115, 100)
local BLUE, PURPLE, GREEN = Color3.fromRGB(90, 190, 255), Color3.fromRGB(190, 70, 255), Color3.fromRGB(90, 230, 120)
local ICE, SHADOW = Color3.fromRGB(170, 235, 255), Color3.fromRGB(90, 30, 110)

-- Each receives where the caster and one target are.
local PLAY = {
	QuickHit = function(from, to)
		throw(from, to, BLUE, 1.3)
	end,
	PowerUp = function(_, to)
		rise(to, GOLD)
		ring(to - Vector3.new(0, 2.3, 0), GOLD, 9, 0.9)
	end,
	AreaHit = function(_, to)
		-- Shards burst out of the ground under every enemy.
		task.delay(IMPACT_SECONDS - 0.15, function()
			for i = 1, 6 do
				local angle = i / 6 * math.pi * 2
				local base = to + Vector3.new(math.cos(angle) * 2.4, -5, math.sin(angle) * 2.4)
				local shard = part({ Size = Vector3.new(0.9, 5, 0.9), Position = base, Color = ICE, Material = Enum.Material.Ice })
				tween(shard, 0.2, { Position = base + Vector3.new(0, 4.5, 0) }, Enum.EasingStyle.Back)
				task.delay(0.6, tween, shard, 0.3, { Transparency = 1 })
			end
			ring(to - Vector3.new(0, 2.3, 0), ICE, 14, 0.6)
		end)
	end,
	Burn = function(from, to)
		local p = throw(from, to, FIRE, 2)
		local fire = Instance.new("Fire")
		fire.Size = 6
		fire.Parent = p
	end,
	BigHit = function(_, to)
		local rock = ball(to + Vector3.new(0, 28, 0), 7, ROCK, Enum.Material.Rock)
		tween(rock, IMPACT_SECONDS, { Position = to }, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
		task.delay(IMPACT_SECONDS, function()
			burst(to, ROCK, 10)
			ring(to - Vector3.new(0, 2.3, 0), GOLD, 20, 0.6)
			tween(rock, 0.4, { Transparency = 1 })
		end)
	end,
	Shield = function(_, to)
		local bubble = part({ Shape = Enum.PartType.Ball, Size = Vector3.one * 14, Position = to, Color = BLUE, Material = Enum.Material.ForceField })
		tween(bubble, IMPACT_SECONDS, { Size = Vector3.one * 8 })
		Debris:AddItem(bubble, IMPACT_SECONDS)
	end,
	Trap = function(_, to)
		local disc = part({ Shape = Enum.PartType.Cylinder, Size = Vector3.new(0.3, 8, 8), CFrame = CFrame.new(to + Vector3.new(0, 10, 0)) * CFrame.Angles(0, 0, math.rad(90)), Color = PURPLE, Transparency = 0.2 })
		tween(disc, IMPACT_SECONDS, { CFrame = CFrame.new(to - Vector3.new(0, 2.2, 0)) * CFrame.Angles(0, 0, math.rad(90)) }, nil, Enum.EasingDirection.In)
		Debris:AddItem(disc, IMPACT_SECONDS)
	end,
	Heal = function(from, to)
		throw(from + Vector3.new(0, 4, 0), to, GREEN, 1)
		rise(to, GREEN)
	end,
	GroupHeal = function(_, to)
		rise(to, GREEN)
		ring(to - Vector3.new(0, 2.3, 0), GREEN, 18, 1)
	end,
	LightHit = function(from, to)
		throw(from, to, SHADOW, 1.6)
	end,
	HeavyHit = function(from, to)
		throw(from + Vector3.new(0, 4, 0), to, Color3.fromRGB(255, 50, 50), 4)
	end,
	BurnTick = function(_, to)
		task.delay(IMPACT_SECONDS, burst, to, FIRE, 6)
	end,
}

-- The pet runs to the middle, lunges if it is attacking, then runs back to its spot.
local function sendPet(pet, middle, attacks)
	local root = pet.PrimaryPart
	local home = root.CFrame
	local there = home.Rotation + Vector3.new(middle.X, home.Y, middle.Z)
	tween(root, Data.PetStepSeconds, { CFrame = there }, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut)
	if attacks then
		task.delay(Data.PetStepSeconds, function()
			TweenService:Create(root, TweenInfo.new(0.15, Enum.EasingStyle.Quad, Enum.EasingDirection.Out, 0, true), { CFrame = there * CFrame.new(0, 0, -3) }):Play()
		end)
	end
	task.delay(Data.PetStepSeconds + IMPACT_SECONDS + 0.3, tween, root, Data.PetStepSeconds, { CFrame = home }, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut)
end

function SpellEffects.play(event)
	local play = PLAY[event.spell]
	local source = event.caster
	if event.petGoesTo then
		if event.pet and event.pet.PrimaryPart then
			source = event.pet
			local target = Data.Spells[event.spell].target
			sendPet(event.pet, event.petGoesTo, target == "enemy" or target == "allEnemies")
		end
		task.wait(Data.PetStepSeconds)
	end
	-- Anything too far away to be loaded arrives as nil and is skipped.
	for _, target in event.targets do
		local model = target.model
		if play and model and model.Parent then
			local to = model:GetPivot().Position
			play(if source then source:GetPivot().Position else to, to)
			task.delay(IMPACT_SECONDS, function()
				if target.damage then
					number(model, `-{target.damage}`, Color3.fromRGB(255, 90, 80))
				elseif target.heal then
					number(model, `+{target.heal}`, GREEN)
				end
			end)
		end
	end
end

return SpellEffects
