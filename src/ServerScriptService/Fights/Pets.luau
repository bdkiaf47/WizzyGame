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

-- Real models, made in Blender (assets/pets) and uploaded to Roblox. Each piece: its mesh, and its place in the model.
-- A piece that can bend also has the place it bends at, and the piece it hangs from. PetMotion moves those on each player's screen.
local MODELS = {
	PetA = { scale = 1.3, lift = -1.3, texture = "rbxassetid://114008509428303", pieces = {
		Body = { "rbxassetid://109919306708867", Vector3.new(0, 1.4984, -0.1793), Vector3.new(0, 1.05, 0), "Root" },
		Head = { "rbxassetid://105332390837612", Vector3.new(0, 1.89, -0.9275), Vector3.new(0, 1.5, -0.66), "Body" },
		Tail = { "rbxassetid://80110456901879", Vector3.new(0, 1.4459, 1.2891), Vector3.new(0, 1.07, 0.62), "Body" },
		UpperFrontL = { "rbxassetid://137970421491756", Vector3.new(-0.3178, 0.9526, -0.5358), Vector3.new(-0.325, 1.02, -0.55), "Body" },
		UpperFrontR = { "rbxassetid://95929162247119", Vector3.new(0.3178, 0.9526, -0.5358), Vector3.new(0.325, 1.02, -0.55), "Body" },
		UpperHindL = { "rbxassetid://107975607948872", Vector3.new(-0.3104, 0.8837, 0.4621), Vector3.new(-0.325, 1.06, 0.42), "Body" },
		UpperHindR = { "rbxassetid://82112668329370", Vector3.new(0.3104, 0.8837, 0.4621), Vector3.new(0.325, 1.06, 0.42), "Body" },
		LowerFrontL = { "rbxassetid://129171104231833", Vector3.new(-0.3449, 0.3925, -0.6193), Vector3.new(-0.325, 0.7, -0.52), "UpperFrontL" },
		LowerFrontR = { "rbxassetid://129054896187445", Vector3.new(0.3449, 0.3925, -0.6193), Vector3.new(0.325, 0.7, -0.52), "UpperFrontR" },
		LowerHindL = { "rbxassetid://136718082842068", Vector3.new(-0.3449, 0.3817, 0.6889), Vector3.new(-0.325, 0.62, 0.6), "UpperHindL" },
		LowerHindR = { "rbxassetid://129080221455615", Vector3.new(0.3449, 0.3817, 0.6889), Vector3.new(0.325, 0.62, 0.6), "UpperHindR" },
	} },
	-- The earth dragon
	PetC = { turn = true, scale = 0.7, lift = 0.133, texture = "rbxassetid://133999192004276", pieces = {
		Body = { "rbxassetid://132162346977298", Vector3.zero },
		Head = { "rbxassetid://85503091422270", Vector3.new(0.005, 0.72, 1.963) },
		Tail = { "rbxassetid://127830549715496", Vector3.new(0.004, -0.562, -2.507) },
		FrontLeftLeg = { "rbxassetid://101149918311002", Vector3.new(1.025, -1.107, 1.036) },
		FrontRightLeg = { "rbxassetid://137578262805048", Vector3.new(-1.015, -1.1, 1.036) },
		BackLeftLeg = { "rbxassetid://87027809148717", Vector3.new(1.049, -1.131, -0.545) },
		BackRightLeg = { "rbxassetid://81031743181210", Vector3.new(-1.039, -1.131, -0.546) },
	} },
}
local TURN = CFrame.Angles(0, math.pi, 0) -- for uploaded models that face +Z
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
				p.CFrame = CFrame.new(0, look.lift, 0) * (if look.turn then TURN else CFrame.identity) * CFrame.new(piece[2] * look.scale)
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
		local real = MODELS[creatureId]
		for _, piece in loaded[creatureId] do
			local p = piece:Clone()
			if real.pieces[p.Name][3] then
				p.CanCollide = false
				p.Massless = true
				p.CFrame = at * piece.CFrame
				p.Parent = model
			else
				attach(p, piece.CFrame)
			end
		end
		for name, piece in real.pieces do
			if piece[3] then
				local p, hangsFrom = model[name], model[piece[4]]
				local bend = at * CFrame.new(piece[3] * real.scale + Vector3.new(0, real.lift, 0))
				local joint = Instance.new("Motor6D")
				joint.Name = "Joint"
				joint.C0 = hangsFrom.CFrame:ToObjectSpace(bend)
				joint.C1 = p.CFrame:ToObjectSpace(bend)
				joint.Part0 = hangsFrom
				joint.Part1 = p
				joint.Parent = p
				model:AddTag("MovingPet")
			end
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
