-- Makes the sea, fountain, sewer water, dripping ooze and lighthouse move. Only for looks, so it runs on each player's screen.
-- World/Areas tags the pieces that move. Home is where a piece was modeled from, and Rest is where it stands.
local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local TAG = "Moving"
local SEA_REPEAT = 240 -- the same as REPEAT in assets/town/build.py
local STREAM_SPEED = 3.5 -- studs a second
local LAMP_SECONDS = 12 -- for one turn of the lighthouse
local TAU = math.pi * 2

local copies = Instance.new("Folder")
copies.Name = "MovingCopies"
copies.Parent = workspace

local moves = {} -- part -> { at, reach, copies, step }
local parts, places = {}, {} -- what moves this frame

local function move(part, at)
	table.insert(parts, part)
	table.insert(places, at)
end

local function copyOf(source, entry, scale)
	local part = source:Clone()
	part:RemoveTag(TAG)
	part.CastShadow = false
	part.Size *= scale or 1
	part.Parent = copies
	table.insert(entry.copies, part)
	return part
end

-- Two sheets of water drift past each other, and the higher one shows. Each jumps back unseen when its pattern repeats.
local function sea(part, entry, _, rest)
	entry.reach = 1500
	part.CastShadow = false
	local other = copyOf(part, entry)
	return function(t)
		move(part, rest + Vector3.new(t * 3 % SEA_REPEAT - SEA_REPEAT / 2, 0.22 * math.sin(t * 0.8), 3 * math.sin(t * 0.45)))
		move(other, rest + Vector3.new(SEA_REPEAT / 2 - t * 2.2 % SEA_REPEAT, 0.22 * math.sin(t * 0.8 + 2), -12 + 3 * math.sin(t * 0.37)))
	end
end

-- Lines of foam roll in, run up the sand and fade.
local function foam(part, entry, _, rest)
	part.CastShadow = false
	local late = if part.Name == "Town_Foam2" then 0.25 else 0
	local lines = { part, copyOf(part, entry) }
	local shore = if part.Name == "Town_Foam2" then 9 else 0 -- the second line was modeled this far out
	return function(t)
		for i, line in lines do
			local k = (t / 11 + i / 2 + late) % 1
			local out = 17 - 20 * (1 - (1 - k) ^ 1.6) -- studs from the shore
			move(line, rest + Vector3.new(0, 0.3 + 0.1 * math.max(0, -out), out - shore))
			line.Transparency = math.clamp(math.max(1 - k * 5, k * 4 - 3), 0, 1)
		end
	end
end

local function boat(part, _, home, rest)
	local late = home.X * 0.7 + home.Z * 0.3
	local inside = home:ToObjectSpace(rest)
	return function(t)
		local roll = CFrame.Angles(0.035 * math.sin(t * 0.9 + late), 0, 0.05 * math.sin(t * 1.2 + late))
		move(part, home * CFrame.new(0, 0.3 * math.sin(t * 0.8 + late), 0) * roll * inside)
	end
end

local function fountain(_, entry, home)
	local pieces = ReplicatedStorage:WaitForChild("MovingPieces")
	local pool, drop = pieces:WaitForChild("Fountain_Pool"), pieces:WaitForChild("Water_Drop")
	local pools = {}
	for _, basin in { { 2.35, Vector3.one }, { 8.85, Vector3.new(0.46, 0.6, 0.46) } } do
		for way = -1, 1, 2 do
			table.insert(pools, { copyOf(pool, entry, basin[2]), basin[1], way })
		end
	end
	local falling, splashes = {}, {}
	local random = Random.new(1)
	for fall = 0, 5 do
		local side = home * CFrame.Angles(0, fall * TAU / 6 + 0.3, 0)
		for i = 0, 5 do
			table.insert(falling, { copyOf(drop, entry, random:NextNumber(1, 1.7)), side * CFrame.new(0, 0, random:NextNumber(-0.45, 0.45)), i / 6 + fall * 0.13 })
		end
		for i = 0, 3 do
			table.insert(splashes, { copyOf(drop, entry, random:NextNumber(0.6, 1)), side * CFrame.new(9.1, 2, 0) * CFrame.Angles(0, i * TAU / 4 + 0.5, 0), random:NextNumber() })
		end
	end
	return function(t)
		for _, water in pools do
			move(water[1], home * CFrame.new(0, water[2] + 0.04 * math.sin(t * 2 + water[3]), 0) * CFrame.Angles(0, t * 0.22 * water[3], 0))
		end
		for _, one in falling do
			local k = (t * 0.95 + one[3]) % 1
			move(one[1], one[2] * CFrame.new(6.2 + 2.9 * k + 1.1 * math.sin(k * math.pi), 8.7 - 6.4 * (0.35 * k + 0.65 * k * k), 0) * CFrame.Angles(0, 0, 0.9 * (1 - k)))
		end
		for _, one in splashes do
			local k = (t * 1.3 + one[3]) % 1
			move(one[1], one[2] * CFrame.new(1.6 * k, 5 * k * (1 - k) - 0.5, 0))
		end
	end
end

-- Bright patches ride the stream from the tunnel to the sea, and bubbles swell up and pop.
-- The streams inside the sewer are wider, and use its own dirtier pieces.
local function stream(part, entry)
	local pieces = ReplicatedStorage:WaitForChild("MovingPieces")
	local inside = part.Name ~= "Town_Slime"
	local kind, wide = if inside then "Sludge" else "Slime", if inside then 3 else 1
	local chip, bubble = pieces:WaitForChild(kind .. "_Chip"), pieces:WaitForChild(kind .. "_Bubble")
	local points, starts, long = {}, { 0 }, 0
	for i, text in string.split(part:GetAttribute("Flow"), ";") do
		local n = string.split(text, ",")
		points[i] = Vector3.new(tonumber(n[1]), tonumber(n[2]), tonumber(n[3]))
		if i > 1 then
			long += (points[i] - points[i - 1]).Magnitude
			starts[i] = long
		end
	end
	-- The place this many studs down the stream, facing the way it runs.
	local function along(studs)
		local i = 1
		while i < #points - 1 and starts[i + 1] < studs do
			i += 1
		end
		return CFrame.lookAlong(points[i]:Lerp(points[i + 1], (studs - starts[i]) / (starts[i + 1] - starts[i])), points[i + 1] - points[i])
	end
	if inside then
		entry.reach = long / 2 + 150
	end
	local chipCount, bubbleCount = if inside then math.ceil(long / 5) else 46, if inside then math.ceil(long / 12) else 20
	local chips, bubbles = {}, {}
	local random = Random.new(2)
	for i = 1, chipCount do
		table.insert(chips, { copyOf(chip, entry, random:NextNumber(0.45, 1.05)), i / chipCount * long, random:NextNumber(-1.5, 1.5) * wide, random:NextNumber(0, TAU) })
	end
	for i = 1, bubbleCount do
		table.insert(bubbles, { copyOf(bubble, entry, random:NextNumber(0.7, 1.5)), random:NextNumber(), random:NextNumber(0.35, 0.6), i * 17 })
	end
	return function(t)
		for _, one in chips do
			local at = along((one[2] + t * STREAM_SPEED) % long)
			move(one[1], at * CFrame.new(one[3] + 0.35 * math.sin(t * 0.9 + one[4]), 0.06, 0) * CFrame.Angles(0, one[4] + 0.4 * math.sin(t * 0.6 + one[4]), 0))
		end
		for _, one in bubbles do
			local turns = t * one[3] + one[2]
			local k = turns % 1
			-- Every bubble comes up somewhere else.
			local spot = math.abs(math.sin(math.floor(turns) * 12.9 + one[4]) * 437.5) % 1
			local rise = if k < 0.85 then -0.7 + 1.1 * math.sin(k / 0.85 * math.pi / 2) else -0.9
			move(one[1], along((spot * 0.9 + 0.05) * long + k * 2) * CFrame.new((spot * 37 % 1 * 3.4 - 1.7) * wide, rise, 0))
		end
	end
end

-- Now and then a fat drop falls from the ooze on the sewer's roof to the floor.
local function drip(part, entry, home)
	entry.reach = 180
	local drop = copyOf(ReplicatedStorage:WaitForChild("MovingPieces"):WaitForChild("Sludge_Bubble"), entry, 0.9)
	local late = (home.X * 0.37 + home.Z * 0.73) % 5
	return function(t)
		local seconds = (t + late) % 5
		local fallen = if seconds < 2 then 6 + seconds / 4 else 6.5 + 60 * (seconds - 2) ^ 2
		move(drop, home + Vector3.new(0, -math.min(fallen, 34), 0))
	end
end

local function lamp(part, _, home, rest)
	local inside = home:ToObjectSpace(rest)
	local middle = Instance.new("Attachment")
	middle.Parent = part
	for way = -1, 1, 2 do
		local far = Instance.new("Attachment")
		far.Position = Vector3.new(way * 150, -8, 0)
		far.Parent = part
		local beam = Instance.new("Beam")
		beam.Attachment0, beam.Attachment1 = middle, far
		beam.Width0, beam.Width1 = 4, 30
		beam.Color = ColorSequence.new(Color3.fromRGB(215, 255, 225))
		beam.Transparency = NumberSequence.new(0.45, 1)
		beam.LightEmission, beam.LightInfluence = 0.6, 0
		beam.FaceCamera = true
		beam.Segments = 1
		beam.Parent = part
	end
	return function(t)
		move(part, home * CFrame.Angles(0, t / LAMP_SECONDS * TAU, 0) * inside)
	end
end

local KINDS = {
	Town_Sea = sea, Street1_Sea = sea, Town_Foam1 = foam, Town_Foam2 = foam, Town_Slime = stream,
	Sailboat = boat, Rowboat = boat, Buoy = boat, Fountain = fountain, Lighthouse_Lamp = lamp, Sewer_Drip = drip,
}
for i = 1, 10 do
	KINDS["Sewer_Stream" .. i] = stream
end

local function remove(part)
	local entry = moves[part]
	moves[part] = nil
	for _, copy in if entry then entry.copies else {} do
		copy:Destroy()
	end
end

local function add(part)
	local home, rest = part:GetAttribute("Home"), part:GetAttribute("Rest")
	if moves[part] or not (home and rest and KINDS[part.Name]) or not part:IsDescendantOf(workspace) then
		return
	end
	for _, child in part:GetChildren() do
		child:Destroy()
	end
	local entry = { at = rest.Position, reach = 700, copies = {} }
	moves[part] = entry
	entry.step = KINDS[part.Name](part, entry, home, rest)
	-- It may have been removed while its pieces loaded.
	if moves[part] ~= entry then
		for _, copy in entry.copies do
			copy:Destroy()
		end
	end
end

CollectionService:GetInstanceAddedSignal(TAG):Connect(add)
CollectionService:GetInstanceRemovedSignal(TAG):Connect(remove)
for _, part in CollectionService:GetTagged(TAG) do
	task.spawn(add, part)
end

RunService.PreRender:Connect(function()
	local t = workspace:GetServerTimeNow() % 86400
	local eye = workspace.CurrentCamera.CFrame.Position
	table.clear(parts)
	table.clear(places)
	for _, entry in moves do
		if entry.step and (entry.at - eye).Magnitude < entry.reach then
			entry.step(t)
		end
	end
	workspace:BulkMoveTo(parts, places, Enum.BulkMoveMode.FireCFrameChanged)
end)
