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
	-- The shadow cat. The crystals have no joint, so they float steadily while its body bounces.
	PetB = { knees = true, stride = 0.8, scale = 1.3, lift = -1.3, texture = "rbxassetid://110276692824925", pieces = {
		Body = { "rbxassetid://101905890831678", Vector3.new(0, 1.1461, -0.1229), Vector3.new(0, 1.08, 0), "Root" },
		Head = { "rbxassetid://85523701858244", Vector3.new(0, 1.9175, -0.674), Vector3.new(0, 1.46, -0.58), "Body" },
		Tail = { "rbxassetid://124128276779451", Vector3.new(0.0105, 1.6246, 1.1533), Vector3.new(0, 1.1361, 0.6384), "Body" },
		UpperFrontL = { "rbxassetid://112683639767524", Vector3.new(-0.2543, 0.9846, -0.5519), Vector3.new(-0.265, 1.06, -0.55), "Body" },
		UpperFrontR = { "rbxassetid://112357616428989", Vector3.new(0.2543, 0.9846, -0.5519), Vector3.new(0.265, 1.06, -0.55), "Body" },
		UpperHindL = { "rbxassetid://136663204673575", Vector3.new(-0.2563, 0.9203, 0.4503), Vector3.new(-0.265, 1.1, 0.46), "Body" },
		UpperHindR = { "rbxassetid://115409986843814", Vector3.new(0.2563, 0.9203, 0.4503), Vector3.new(0.265, 1.1, 0.46), "Body" },
		LowerFrontL = { "rbxassetid://113475911996502", Vector3.new(-0.2663, 0.3984, -0.6471), Vector3.new(-0.265, 0.72, -0.55), "UpperFrontL" },
		LowerFrontR = { "rbxassetid://115439881332616", Vector3.new(0.2663, 0.3984, -0.6471), Vector3.new(0.265, 0.72, -0.55), "UpperFrontR" },
		LowerHindL = { "rbxassetid://90719618342664", Vector3.new(-0.2668, 0.3743, 0.5962), Vector3.new(-0.265, 0.6, 0.52), "UpperHindL" },
		LowerHindR = { "rbxassetid://105011229852860", Vector3.new(0.2668, 0.3743, 0.5962), Vector3.new(0.265, 0.6, 0.52), "UpperHindR" },
		Crystals = { "rbxassetid://109431291443309", Vector3.new(-0.063, 1.2182, 0.2673) },
	} },
	-- The earth dragon. Its feet are big, so it takes short steps.
	PetC = { turn = true, stride = 0.32, scale = 0.78, lift = -1.3, texture = "rbxassetid://116889882640265", pieces = {
		Body = { "rbxassetid://117869940484255", Vector3.new(0.0059, 2.3399, 0.0823), Vector3.new(0, 1.2, 0.1), "Root" },
		Head = { "rbxassetid://92022889420946", Vector3.new(0, 2.9262, -1.6939), Vector3.new(0, 2.15, -1.13), "Body" },
		Tail = { "rbxassetid://76131050760812", Vector3.new(0.0013, 1.5477, 2.6118), Vector3.new(0, 1.42, 1.29), "Body" },
		UpperFrontL = { "rbxassetid://103258110183074", Vector3.new(-0.9633, 1.2741, -0.7676), Vector3.new(-0.86, 1.42, -0.72), "Body" },
		UpperFrontR = { "rbxassetid://93235779057633", Vector3.new(0.961, 1.2725, -0.7676), Vector3.new(0.86, 1.42, -0.72), "Body" },
		UpperHindL = { "rbxassetid://106134331546195", Vector3.new(-0.9898, 1.2529, 0.8499), Vector3.new(-0.9, 1.36, 0.86), "Body" },
		UpperHindR = { "rbxassetid://93960893562870", Vector3.new(0.9897, 1.2257, 0.8499), Vector3.new(0.9, 1.36, 0.86), "Body" },
		LowerFrontL = { "rbxassetid://107565036770801", Vector3.new(-1.02, 0.49, -1.1096), Vector3.new(-0.9996, 0.82, -0.89), "UpperFrontL" },
		LowerFrontR = { "rbxassetid://85116043548010", Vector3.new(1.02, 0.5022, -1.1131), Vector3.new(0.9996, 0.82, -0.89), "UpperFrontR" },
		LowerHindL = { "rbxassetid://111289797673666", Vector3.new(-1.06, 0.4919, 0.7984), Vector3.new(-1.0388, 0.82, 1.01), "UpperHindL" },
		LowerHindR = { "rbxassetid://90498425312334", Vector3.new(1.06, 0.4942, 0.7996), Vector3.new(1.0388, 0.82, 1.01), "UpperHindR" },
	} },
}
local TURN = CFrame.Angles(0, math.pi, 0) -- for meshes that were uploaded facing +Z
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
				p.CFrame = CFrame.new(piece[2] * look.scale + Vector3.new(0, look.lift, 0)) * (if look.turn then TURN else CFrame.identity)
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
		model:SetAttribute("Stride", real.stride)
		model:SetAttribute("BendsKnees", real.knees)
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
