-- Builds the placeholder enemy model.
local Enemies = {}

Enemies.Height = 2.5 -- from the ground to the middle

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

-- Position is where the enemy's feet go. In a fight, enemies face the players' side (+Z).
function Enemies.fightingAt(position)
	return CFrame.new(position + Vector3.new(0, Enemies.Height, 0)) * CFrame.Angles(0, math.pi, 0)
end

function Enemies.new(position)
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
	model:PivotTo(Enemies.fightingAt(position))
	model.Parent = workspace
	return model
end

return Enemies
