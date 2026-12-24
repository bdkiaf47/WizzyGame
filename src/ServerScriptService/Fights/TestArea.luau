-- Builds the placeholder outdoor area and enemy models when the game starts.
-- Everything here is created by code so it can be recreated from the repository.
local TestArea = {}

TestArea.Ground = 0.1
TestArea.Radius = 28.5 -- of each fight circle
TestArea.Start = CFrame.new(0, 5, 8)
TestArea.EnemyHomes = { Vector3.new(0, 0.1, -60), Vector3.new(-65, 0.1, -25), Vector3.new(65, 0.1, -25) }

local function part(parent, props)
	local p = Instance.new("Part")
	p.Anchored = true
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	for key, value in props do
		p[key] = value
	end
	p.Parent = parent
	return p
end

function TestArea.build()
	local folder = Instance.new("Folder")
	folder.Name = "TestArea"
	part(folder, {
		Name = "Grass", Size = Vector3.new(230, 1, 190), Position = Vector3.new(0, TestArea.Ground - 0.5, -25),
		Color = Color3.fromRGB(92, 140, 80), Material = Enum.Material.Grass,
	})
	for _, home in TestArea.EnemyHomes do
		part(folder, {
			Name = "FightCircle", Shape = Enum.PartType.Cylinder, Size = Vector3.new(0.2, TestArea.Radius * 2, TestArea.Radius * 2),
			CFrame = CFrame.new(home) * CFrame.Angles(0, 0, math.rad(90)),
			Color = Color3.fromRGB(150, 140, 120), Material = Enum.Material.Cobblestone, CanCollide = false,
		})
	end
	local random = Random.new(7)
	for i = 1, 36 do
		-- Trees go around the edge, clear of the paths and fight circles.
		local angle = i / 36 * math.pi * 2
		local base = Vector3.new(math.cos(angle) * random:NextNumber(98, 108), TestArea.Ground, -25 + math.sin(angle) * random:NextNumber(78, 88))
		local height = random:NextNumber(9, 15)
		part(folder, {
			Name = "Trunk", Size = Vector3.new(2, height, 2), Position = base + Vector3.new(0, height / 2, 0),
			Color = Color3.fromRGB(105, 75, 50), Material = Enum.Material.Wood,
		})
		part(folder, {
			Name = "Leaves", Shape = Enum.PartType.Ball, Size = Vector3.one * random:NextNumber(9, 13), Position = base + Vector3.new(0, height, 0),
			Color = Color3.fromRGB(60, random:NextInteger(105, 145), 65), Material = Enum.Material.Grass, CanCollide = false,
		})
	end
	folder.Parent = workspace
end

-- Position is where the enemy's feet go. Enemies face the players' side (+Z).
function TestArea.enemyCFrame(position)
	return CFrame.new(position + Vector3.new(0, 2.5, 0)) * CFrame.Angles(0, math.pi, 0)
end

function TestArea.newEnemy(position)
	local model = Instance.new("Model")
	model.Name = "TestEnemy"
	local body, dark = Color3.fromRGB(110, 85, 150), Color3.fromRGB(70, 55, 100)
	local root = part(model, { Name = "Root", Size = Vector3.new(4, 5, 3), Transparency = 1, CanCollide = false })
	local function add(name, offset, props)
		props.Name = name
		props.CFrame = CFrame.new(offset)
		props.CanCollide = false
		return part(model, props)
	end
	add("Body", Vector3.new(0, -0.4, 0), { Shape = Enum.PartType.Ball, Size = Vector3.one * 4, Color = body, Material = Enum.Material.Slate })
	add("Head", Vector3.new(0, 2.1, -0.4), { Shape = Enum.PartType.Ball, Size = Vector3.one * 2.4, Color = body, Material = Enum.Material.Slate })
	for _, side in { -1, 1 } do
		add("Eye", Vector3.new(side * 0.5, 2.3, -1.5), { Shape = Enum.PartType.Ball, Size = Vector3.one * 0.45, Color = Color3.fromRGB(255, 220, 90), Material = Enum.Material.Neon })
		add("Fist", Vector3.new(side * 2.6, -0.8, -0.8), { Shape = Enum.PartType.Ball, Size = Vector3.one * 1.6, Color = dark, Material = Enum.Material.Slate })
		add("Foot", Vector3.new(side * 1, -2.1, -0.2), { Size = Vector3.new(1.3, 0.8, 1.8), Color = dark, Material = Enum.Material.Slate })
	end
	model.PrimaryPart = root
	model:PivotTo(TestArea.enemyCFrame(position))
	model.Parent = workspace
	return model
end

return TestArea
