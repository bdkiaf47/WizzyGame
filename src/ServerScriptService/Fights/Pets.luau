-- Builds a placeholder model for each pet out of simple shapes, until we have real ones.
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
	local function add(shape, offset, size, color, material)
		local p = Instance.new("Part")
		p.Shape = shape
		p.Size = size
		p.Color = color
		p.Material = material
		p.CanCollide = false
		p.Massless = true
		p.CFrame = at * CFrame.new(offset)
		local weld = Instance.new("WeldConstraint")
		weld.Part0 = root
		weld.Part1 = p
		weld.Parent = p
		p.Parent = model
	end
	for _, shape in look.shapes do
		add(shape[1], shape[2], shape[3], if shape[4] then look.dark else look.color, Enum.Material.SmoothPlastic)
	end
	for _, side in { -1, 1 } do
		add(BALL, Vector3.new(side * 0.45, 0.35, -1.1), Vector3.one * 0.4, Color3.new(1, 1, 1), Enum.Material.Neon)
		add(BLOCK, Vector3.new(side * 0.6, -1.1, -0.2), Vector3.new(0.6, 0.4, 0.9), look.dark, Enum.Material.SmoothPlastic)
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
