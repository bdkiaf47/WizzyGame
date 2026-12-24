-- Builds the town and the streets from TownLayout and the meshes in TownMeshes when the server starts.
-- Areas are far apart, so players can only get from one to another through a level transfer.
local AssetService = game:GetService("AssetService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Layout = require(script.Parent.TownLayout)
local Look = require(script.Parent.Look)
local Meshes = require(script.Parent.TownMeshes)

local Areas = {}

-- Where each area's middle is. Far from the baseplate and from each other.
local ORIGINS = { Town = Vector3.new(4000, 0, 0), ["Street 1"] = Vector3.new(8000, 0, 0), ["Street 2"] = Vector3.new(12000, 0, 0) }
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
local MOVES = { "Town_Sea", "Street1_Sea", "Town_Foam1", "Town_Foam2", "Town_Slime", "Fountain", "Lighthouse_Lamp" }
local FLOATS = { "Sailboat", "Rowboat", "Buoy" } -- only the ones in the water
local WATER = -17.4
local COPIED = { "Fountain_Pool", "Water_Drop", "Slime_Chip", "Slime_Bubble" } -- it makes its own copies of these

-- Layout numbers are x right, y forward, z up. In Roblox, forward is -Z and up is Y.
local function toRoblox(x, y, z)
	return Vector3.new(x, z, -y)
end

function Areas.point(area, x, y, z)
	return ORIGINS[area] + toRoblox(x, y, z or 0)
end

local function loadMesh(name)
	local shape = SOLID[name] or SHAPE.PreciseConvexDecomposition
	local box = Layout.Meshes[name]
	local size = Vector3.new(box[4], box[6], box[5])
	local part
	for attempt = 1, 3 do
		local ok, result = pcall(function()
			return AssetService:CreateMeshPartAsync(Content.fromUri(Meshes.Pieces[name]), {
				CollisionFidelity = if shape == NONE then SHAPE.Box else shape,
				RenderFidelity = Enum.RenderFidelity.Precise,
			})
		end)
		if ok then
			part = result
			part.TextureID = Meshes.Texture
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

local function place(parts, name, folder, at, yaw, scale)
	local source = parts[name]
	if not source then
		return
	end
	local box = Layout.Meshes[name]
	local part = source:Clone()
	part.Size = source.Size * scale
	local home = CFrame.new(at) * CFrame.Angles(0, math.rad(yaw), 0)
	part.CFrame = home * CFrame.new(toRoblox(box[1], box[2], box[3]) * scale) * TURN
	if table.find(MOVES, name) or (table.find(FLOATS, name) and at.Y < WATER) then
		part:SetAttribute("Home", home)
		part:SetAttribute("Rest", part.CFrame)
		part:AddTag("Moving")
	end
	if name == "Lamp" then
		Look.addGlow(part, LAMP_GLASS)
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
for area, layout in Layout.Areas do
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
	for area, layout in Layout.Areas do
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

-- Waits until everything is in the world.
function Areas.build()
	Look.apply()
	local parts, waiting = {}, 0
	for name in Layout.Meshes do
		waiting += 1
		task.spawn(function()
			parts[name] = loadMesh(name)
			waiting -= 1
		end)
	end
	while waiting > 0 do
		task.wait()
	end
	-- Every copy of a piece gets its light too.
	if parts.Lamp then
		Look.addLight(parts.Lamp, LAMP_GLASS, Color3.fromRGB(255, 176, 92), 2.4, 30)
	end
	if parts.SewerEntrance then
		Look.addLight(parts.SewerEntrance, Vector3.new(0, 3, -3), Color3.fromRGB(150, 255, 90), 1.6, 24)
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
	for area, layout in Layout.Areas do
		local folder = Instance.new("Folder")
		folder.Name = area
		for _, name in layout.ground do
			local part = place(parts, name, folder, ORIGINS[area], 0, Vector3.one)
			if part and name == "Town_Slime" then
				local flow = {}
				for i, point in layout.flow do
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
		for _, wall in layout.walls do
			addWall(area, folder, wall)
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
