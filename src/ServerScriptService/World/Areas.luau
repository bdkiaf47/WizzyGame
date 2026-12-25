-- Builds the town, the streets and the sewer when the server starts, from their layouts and uploaded meshes.
-- Areas are far apart, so players can only get from one to another through a level transfer.
local AssetService = game:GetService("AssetService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Lights = require(script.Parent.Lights)
local SETS = {
	{ layout = require(script.Parent.TownLayout), meshes = require(script.Parent.TownMeshes) },
	{ layout = require(script.Parent.SewerLayout), meshes = require(script.Parent.SewerMeshes) },
}

local Areas = {}

-- Where each area's middle is. Far from the baseplate and from each other.
local ORIGINS = { Town = Vector3.new(4000, 0, 0), ["Street 1"] = Vector3.new(8000, 0, 0), ["Street 2"] = Vector3.new(12000, 0, 0), Sewer = Vector3.new(4000, 0, 6000) }
local TURN = CFrame.Angles(0, math.pi, 0) -- uploaded meshes face +Z
local WALL_BOTTOM, WALL_HEIGHT = -30, 110
local IN_FRONT = 30 -- studs from a transfer to where players arrive

local SHAPE = Enum.CollisionFidelity
-- How solid each piece is. Anything not listed follows its real shape. NONE can be walked through.
local NONE = "none"
local SOLID = {
	Tree = NONE, Flowers = NONE, Grass = NONE, Shell = NONE, Buoy = NONE, Town_Sea = NONE, Street1_Sea = NONE, Town_Foam1 = NONE, Town_Foam2 = NONE, Town_Slime = NONE, Lighthouse_Lamp = NONE,
	Fountain_Pool = NONE, Water_Drop = NONE, Slime_Chip = NONE, Slime_Bubble = NONE,
	Town_Grass = NONE, Street1_Grass = NONE, Street2_Grass = NONE, -- the floors are under these
	Town_Plaza = SHAPE.Box, Street1_Road = SHAPE.Box, Street1_Sidewalk1 = SHAPE.Box, Street1_Sidewalk2 = SHAPE.Box, Street2_RoadA = SHAPE.Box, Street2_RoadB = SHAPE.Box,
	Street2_Sidewalk1 = SHAPE.Box, Street2_Sidewalk2 = SHAPE.Box, Street2_Sidewalk3 = SHAPE.Box, Street2_Sidewalk4 = SHAPE.Box,
	Railing = SHAPE.Box, SeaWall = SHAPE.Box, Crate = SHAPE.Box, Bench = SHAPE.Box, Planter = SHAPE.Box, Barrel = SHAPE.Hull, Lamp = SHAPE.Hull, Bush = SHAPE.Hull,
	Rock_Small = SHAPE.Hull, Rock_Big = SHAPE.Hull, Rock_Tall = SHAPE.Hull, CrystalRock = SHAPE.Hull, Sandcastle = SHAPE.Hull, Driftwood = SHAPE.Hull, Anchor = SHAPE.Hull,
}

-- The Motion script moves these on each player's screen.
local MOVES = { "Town_Sea", "Street1_Sea", "Town_Foam1", "Town_Foam2", "Town_Slime", "Fountain", "Lighthouse_Lamp", "Sewer_Drip" }
local FLOATS = { "Sailboat", "Rowboat", "Buoy" } -- only the ones in the water
local WATER = -17.4
local COPIED = { "Fountain_Pool", "Water_Drop", "Slime_Chip", "Slime_Bubble", "Sludge_Chip", "Sludge_Bubble" } -- it makes its own copies of these

-- Every mesh and area of all the layouts together.
local boxes, uploads, areas = {}, {}, {}
for _, set in SETS do
	for name, box in set.layout.Meshes do
		boxes[name], uploads[name] = box, set.meshes
	end
	for solid, names in set.layout.Solid or {} do
		for _, name in string.split(names, " ") do
			SOLID[name] = if solid == NONE then NONE else SHAPE[solid]
		end
	end
	for area, layout in set.layout.Areas do
		areas[area] = layout
	end
end

-- Layout numbers are x right, y forward, z up. In Roblox, forward is -Z and up is Y.
local function toRoblox(x, y, z)
	return Vector3.new(x, z, -y)
end

function Areas.point(area, x, y, z)
	return ORIGINS[area] + toRoblox(x, y, z or 0)
end

local function loadMesh(name)
	local shape = SOLID[name] or SHAPE.PreciseConvexDecomposition
	local box = boxes[name]
	local size = Vector3.new(box[4], box[6], box[5])
	local part
	for attempt = 1, 3 do
		local ok, result = pcall(function()
			return AssetService:CreateMeshPartAsync(Content.fromUri(uploads[name].Pieces[name]), {
				CollisionFidelity = if shape == NONE then SHAPE.Box else shape,
				RenderFidelity = Enum.RenderFidelity.Precise,
			})
		end)
		if ok then
			part = result
			part.TextureID = uploads[name].Texture
			break
		end
		warn(`{name} did not load (try {attempt}): {result}`)
		task.wait(attempt)
	end
	if not part and size.Y < 2 then
		-- Flat ground must always exist, so nobody falls out of the world.
		part = Instance.new("Part")
		part.Color = Color3.fromRGB(150, 145, 140)
	end
	if part then
		part.Name = name
		part.Anchored = true
		part.CanCollide = shape ~= NONE
		part.CanQuery = shape ~= NONE
		part.CanTouch = false
		part.Material = Enum.Material.SmoothPlastic
		part.Size = size
	end
	return part
end

local LAMP_GLASS = Vector3.new(0, 4.3, -1.2) -- from the middle of a street lamp
local SEWER_LAMP_GLASS = Vector3.new(0, 9.6, 2.6) -- from the foot of the wall

local function place(parts, name, folder, at, yaw, scale)
	local source = parts[name]
	if not source then
		return
	end
	local box = boxes[name]
	local part = source:Clone()
	part.Size = source.Size * scale
	local home = CFrame.new(at) * CFrame.Angles(0, math.rad(yaw), 0)
	part.CFrame = home * CFrame.new(toRoblox(box[1], box[2], box[3]) * scale) * TURN
	if table.find(MOVES, name) or string.match(name, "^Sewer_Stream") or (table.find(FLOATS, name) and at.Y < WATER) then
		part:SetAttribute("Home", home)
		part:SetAttribute("Rest", part.CFrame)
		part:AddTag("Moving")
	end
	if name == "Lamp" then
		Lights.addToLamp(part, LAMP_GLASS)
	elseif name == "SewerEntrance" then
		Lights.addToSewer(part)
	elseif name == "Sewer_Lamp" then
		Lights.addToSewerLamp(part, home * SEWER_LAMP_GLASS)
	end
	part.Parent = folder
	return part
end

local function newInvisible(name, folder)
	local part = Instance.new("Part")
	part.Name = name
	part.Anchored = true
	part.Transparency = 1
	part.CanTouch = false
	part.CastShadow = false
	part.Parent = folder
	return part
end

local function addFloor(area, folder, floor)
	local from, to = Areas.point(area, floor[1], floor[2], floor[5]), Areas.point(area, floor[3], floor[4], floor[5])
	local part = newInvisible("Floor", folder)
	part.Size = Vector3.new(math.abs(to.X - from.X), 1.5, math.abs(to.Z - from.Z))
	part.Position = (from + to) / 2 - Vector3.new(0, 0.85, 0)
end

local function addWall(area, folder, wall)
	local from, to = Areas.point(area, wall[1], wall[2]), Areas.point(area, wall[3], wall[4])
	local part = newInvisible("Edge", folder)
	part.Size = Vector3.new(1, WALL_HEIGHT, (to - from).Magnitude + 1)
	part.CFrame = CFrame.lookAt((from + to) / 2, to) + Vector3.new(0, WALL_BOTTOM + WALL_HEIGHT / 2, 0)
end

-- Every transfer: where it is, where it leads, and where players arrive when they come out of it.
Areas.Transfers = {}
for area, layout in areas do
	for _, transfer in layout.transfers do
		local at = CFrame.new(Areas.point(area, transfer[1], transfer[2], transfer[3])) * CFrame.Angles(0, math.rad(transfer[4]), 0)
		table.insert(Areas.Transfers, { area = area, to = transfer.to, at = at, arrive = at * CFrame.new(0, 3.5, IN_FRONT) * CFrame.Angles(0, math.pi, 0) })
	end
end

-- Where players start, facing the fountain.
Areas.Start = CFrame.new(Areas.point("Town", 0, -45, 3.5))

-- Every monster: the loop it walks, and the line its fights happen on.
function Areas.monsters()
	local list = {}
	for area, layout in areas do
		for _, monster in layout.monsters or {} do
			local loop, line = {}, monster.fights
			for i = 1, #monster.loop, 2 do
				table.insert(loop, Areas.point(area, monster.loop[i], monster.loop[i + 1]))
			end
			table.insert(list, { area = area, loop = loop, from = Areas.point(area, line[1], line[2]), to = Areas.point(area, line[3], line[4]) })
		end
	end
	return list
end

-- The sidewalks where nobody can be attacked, as from and to corners.
local safe = {}
for area, layout in areas do
	for _, walk in layout.safe or {} do
		local a, b = Areas.point(area, walk[1], walk[2]), Areas.point(area, walk[3], walk[4])
		table.insert(safe, { a:Min(b), a:Max(b) })
	end
end

function Areas.isSafe(position)
	for _, walk in safe do
		if position.X >= walk[1].X and position.X <= walk[2].X and position.Z >= walk[1].Z and position.Z <= walk[2].Z then
			return true
		end
	end
	return false
end

-- Underground areas keep the same light all day. The Sky script finds them by the space they take up.
local function markUnderground(area, layout, folder)
	local low, high = Vector3.one * math.huge, Vector3.one * -math.huge
	for _, floor in layout.floors do
		local a, b = Areas.point(area, floor[1], floor[2]), Areas.point(area, floor[3], floor[4])
		low, high = low:Min(a):Min(b), high:Max(a):Max(b)
	end
	folder:SetAttribute("UndergroundFrom", low - Vector3.new(50, 0, 50))
	folder:SetAttribute("UndergroundTo", high + Vector3.new(50, 0, 50))
	for _, shaft in layout.shafts do
		Lights.addShaft(folder, Areas.point(area, shaft[1], shaft[2]), shaft[3])
	end
end

-- Waits until everything is in the world.
function Areas.build()
	local parts, waiting = {}, 0
	for name in boxes do
		waiting += 1
		task.spawn(function()
			parts[name] = loadMesh(name)
			waiting -= 1
		end)
	end
	while waiting > 0 do
		task.wait()
	end
	local copied = Instance.new("Folder")
	copied.Name = "MovingPieces"
	for _, name in COPIED do
		if parts[name] then
			parts[name].Parent = copied
		end
	end
	copied.Parent = ReplicatedStorage
	local all = Instance.new("Folder")
	all.Name = "Areas"
	all.Parent = workspace
	for area, layout in areas do
		local folder = Instance.new("Folder")
		folder.Name = area
		for _, name in layout.ground do
			local part = place(parts, name, folder, ORIGINS[area], 0, Vector3.one)
			local points = if name == "Town_Slime" then layout.flow else layout.flows and layout.flows[name]
			if part and points then
				local flow = {}
				for i, point in points do
					local at = Areas.point(area, point[1], point[2], point[3])
					flow[i] = `{at.X},{at.Y},{at.Z}`
				end
				part:SetAttribute("Flow", table.concat(flow, ";"))
			end
		end
		for name, places in layout.pieces do
			for _, text in string.split(places, ",") do
				local n = string.split(text, " ")
				for i, value in n do
					n[i] = tonumber(value)
				end
				local scale = n[5] or 1
				place(parts, name, folder, Areas.point(area, n[1], n[2], n[3]), n[4] or 0, Vector3.new(scale, n[7] or scale, n[6] or scale))
			end
		end
		for _, floor in layout.floors do
			addFloor(area, folder, floor)
		end
		for _, walk in layout.safe or {} do
			addFloor(area, folder, { walk[1], walk[2], walk[3], walk[4], layout.safeHeight + 0.1 })
		end
		for _, wall in layout.walls do
			addWall(area, folder, wall)
		end
		if layout.underground then
			markUnderground(area, layout, folder)
		end
		folder.Parent = all
		task.wait()
	end
	local spawnPoint = Instance.new("SpawnLocation")
	spawnPoint.Name = "TownSpawn"
	spawnPoint.Anchored = true
	spawnPoint.CanCollide = false
	spawnPoint.Transparency = 1
	spawnPoint.Size = Vector3.new(10, 1, 6)
	spawnPoint.CFrame = Areas.Start - Vector3.new(0, 4, 0)
	spawnPoint.Parent = all
end

return Areas
