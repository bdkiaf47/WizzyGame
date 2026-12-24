-- Builds each pet: a real model if it has one, otherwise a placeholder made of simple shapes.
local AssetService = game:GetService("AssetService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Data = require(ReplicatedStorage.Shared.FightData)

local Pets = {}

local BALL, BLOCK = Enum.PartType.Ball, Enum.PartType.Block

-- Each shape: where it goes, its size, and whether it uses the darker color. Pets face -Z, toward the enemies.
local LOOKS = {
	-- Horns
	PetA = { color = Color3.fromRGB(235, 110, 60), dark = Color3.fromRGB(120, 45, 30), shapes = {
		{ BALL, Vector3.new(0, 0, 0), Vector3.one * 2.4 },
		{ BLOCK, Vector3.new(-0.7, 1.3, -0.2), Vector3.new(0.4, 1.1, 0.4), true },
		{ BLOCK, Vector3.new(0.7, 1.3, -0.2), Vector3.new(0.4, 1.1, 0.4), true },
	} },
	-- Tall ears and a tail
	PetB = { color = Color3.fromRGB(165, 95, 220), dark = Color3.fromRGB(85, 40, 130), shapes = {
		{ BALL, Vector3.new(0, 0, 0), Vector3.one * 2.1 },
		{ BLOCK, Vector3.new(-0.5, 1.6, 0), Vector3.new(0.5, 1.8, 0.3) },
		{ BLOCK, Vector3.new(0.5, 1.6, 0), Vector3.new(0.5, 1.8, 0.3) },
		{ BALL, Vector3.new(0, 0, 1.4), Vector3.one * 1, true },
	} },
	-- A wide body with a shell
	PetC = { color = Color3.fromRGB(80, 190, 160), dark = Color3.fromRGB(35, 95, 90), shapes = {
		{ BLOCK, Vector3.new(0, -0.4, 0), Vector3.new(2.6, 1.4, 2.4) },
		{ BALL, Vector3.new(0, 0.5, 0.4), Vector3.one * 2.3, true },
	} },
}

-- Real models, made in Blender (assets/pets) and uploaded to Roblox. Each piece: its mesh, and its place from the middle of the body.
local MODELS = {
	PetC = { scale = 0.7, lift = 0.3, texture = "rbxassetid://70371413266120", pieces = {
		Body = { "rbxassetid://121943265774264", Vector3.zero },
		Brows = { "rbxassetid://135297177727995", Vector3.new(0, 0.38, 1.323) },
		DorsalFin = { "rbxassetid://137677573554054", Vector3.new(0, 1.41, 0.03) },
		LeftFin = { "rbxassetid://122003774259908", Vector3.new(1.449, -0.654, -0.096) },
		RightFin = { "rbxassetid://89129382314732", Vector3.new(-1.449, -0.654, -0.096) },
		TailFin = { "rbxassetid://73814573473573", Vector3.new(0, 0.5, -2.38) },
	} },
}
local TURN = CFrame.Angles(0, math.pi, 0) -- the uploaded models face +Z
local loaded = {} -- creature id -> finished pieces to copy. Until these arrive, the simple shapes are used.

for id, look in MODELS do
	task.spawn(function()
		local ok, message = pcall(function()
			local pieces = {}
			for name, piece in look.pieces do
				local p = AssetService:CreateMeshPartAsync(Content.fromUri(piece[1]), { CollisionFidelity = Enum.CollisionFidelity.Box })
				p.Name = name
				p.TextureID = look.texture
				p.Material = Enum.Material.SmoothPlastic
				p.Size *= look.scale
				p.CFrame = CFrame.new(0, look.lift, 0) * TURN * CFrame.new(piece[2] * look.scale)
				table.insert(pieces, p)
			end
			loaded[id] = pieces
		end)
		if not ok then
			warn(`The model for {id} did not load, so its placeholder is used: {message}`)
		end
	end)
end

-- Position is on the ground under the pet.
function Pets.new(creatureId, position)
	local look = LOOKS[creatureId]
	local model = Instance.new("Model")
	model.Name = Data.Creatures[creatureId].name
	local at = CFrame.new(position + Vector3.new(0, 1.3, 0))

	local root = Instance.new("Part")
	root.Name = "Root"
	root.Size = Vector3.one * 2
	root.Transparency = 1
	root.CanCollide = false
	root.Anchored = true
	root.CFrame = at
	root.Parent = model
	model.PrimaryPart = root

	-- Everything is welded to the root, so moving the root moves the whole pet.
	local function attach(p, offset)
		p.CanCollide = false
		p.Massless = true
		p.CFrame = at * offset
		local weld = Instance.new("WeldConstraint")
		weld.Part0 = root
		weld.Part1 = p
		weld.Parent = p
		p.Parent = model
	end
	local function add(shape, offset, size, color, material)
		local p = Instance.new("Part")
		p.Shape = shape
		p.Size = size
		p.Color = color
		p.Material = material
		attach(p, CFrame.new(offset))
	end
	if loaded[creatureId] then
		for _, piece in loaded[creatureId] do
			attach(piece:Clone(), piece.CFrame)
		end
	else
		for _, shape in look.shapes do
			add(shape[1], shape[2], shape[3], if shape[4] then look.dark else look.color, Enum.Material.SmoothPlastic)
		end
		for _, side in { -1, 1 } do
			add(BALL, Vector3.new(side * 0.45, 0.35, -1.1), Vector3.one * 0.4, Color3.new(1, 1, 1), Enum.Material.Neon)
			add(BLOCK, Vector3.new(side * 0.6, -1.1, -0.2), Vector3.new(0.6, 0.4, 0.9), look.dark, Enum.Material.SmoothPlastic)
		end
	end

	local gui = Instance.new("BillboardGui")
	gui.Size = UDim2.fromOffset(100, 18)
	gui.StudsOffsetWorldSpace = Vector3.new(0, 3, 0)
	gui.MaxDistance = 130
	gui.Adornee = root
	local label = Instance.new("TextLabel")
	label.BackgroundTransparency = 1
	label.Size = UDim2.fromScale(1, 1)
	label.Font = Enum.Font.GothamBold
	label.TextSize = 14
	label.TextColor3 = Color3.new(1, 1, 1)
	label.TextStrokeTransparency = 0.4
	label.Text = model.Name
	label.Parent = gui
	gui.Parent = model

	model.Parent = workspace
	return model
end

return Pets
