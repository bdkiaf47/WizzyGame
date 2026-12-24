-- Shows a fighter's health, energy and active effects in the world, where everyone nearby can see them.

local FighterView = {}
local TAG = "FightView"
local WIDTH, LINE = 10.5, 1.8 -- studs. Fighters stand at least 10.8 studs apart, so their labels never overlap.
local GAP = 3.4 -- studs from the middle of the fighter up to the label

local function create(class, props, parent)
	local instance = Instance.new(class)
	for key, value in props do
		instance[key] = value
	end
	instance.Parent = parent
	return instance
end

local function attached(model, name, props, offset)
	local root = model.PrimaryPart
	local p = create("Part", props, nil)
	p.Name = name
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.Massless = true
	p.CastShadow = false
	p.CFrame = root.CFrame * offset
	create("WeldConstraint", { Part0 = root, Part1 = p }, p)
	p.Parent = model
	return p
end

-- One simple 3D sign for each active effect.
local BUILD = {
	shield = function(model)
		return attached(model, TAG, { Shape = Enum.PartType.Ball, Size = Vector3.one * 8, Color = Color3.fromRGB(90, 190, 255), Material = Enum.Material.ForceField }, CFrame.new())
	end,
	trap = function(model)
		return attached(model, TAG, { Shape = Enum.PartType.Cylinder, Size = Vector3.new(0.2, 8, 8), Color = Color3.fromRGB(190, 70, 255), Material = Enum.Material.Neon, Transparency = 0.3 }, CFrame.new(0, -2.2, 0) * CFrame.Angles(0, 0, math.rad(90)))
	end,
	burn = function(model)
		return create("Fire", { Name = TAG, Size = 8, Heat = 12 }, model.PrimaryPart)
	end,
	powerUp = function(model)
		return create("Sparkles", { Name = TAG, SparkleColor = Color3.fromRGB(255, 200, 60) }, model.PrimaryPart)
	end,
	charging = function(model)
		return create("Highlight", { Name = TAG, FillColor = Color3.fromRGB(255, 40, 40), FillTransparency = 0.35, OutlineColor = Color3.fromRGB(255, 180, 60), DepthMode = Enum.HighlightDepthMode.Occluded }, model)
	end,
	out = function(model)
		return create("Highlight", { Name = TAG, FillColor = Color3.fromRGB(80, 80, 80), FillTransparency = 0.2, OutlineTransparency = 1, DepthMode = Enum.HighlightDepthMode.Occluded }, model)
	end,
}

local shown = {} -- model -> { gui, bar, title, health, status, signs }

local function build(model, isPlayer)
	local scale = if isPlayer then 0.6 else 1 -- players stand closer to the camera
	local gui = create("BillboardGui", {
		Name = TAG, Size = UDim2.fromScale(WIDTH * scale, LINE * 3 * scale), ClipsDescendants = false, StudsOffsetWorldSpace = Vector3.new(0, GAP + LINE * 1.5 * scale, 0),
		MaxDistance = 130, Adornee = model.PrimaryPart,
	}, model)
	local function label(line)
		return create("TextLabel", {
			BackgroundTransparency = 1, Position = UDim2.fromScale(0, line / 3), Size = UDim2.fromScale(1, 1 / 3),
			Font = Enum.Font.GothamBold, TextScaled = true, TextColor3 = Color3.new(1, 1, 1), TextStrokeTransparency = 0.4,
		}, gui)
	end
	local title = label(0)
	local back = create("Frame", { Position = UDim2.fromScale(0.04, 1 / 3), Size = UDim2.fromScale(0.92, 0.3), BackgroundColor3 = Color3.fromRGB(35, 35, 40), BorderSizePixel = 0 }, gui)
	local bar = create("Frame", { Size = UDim2.fromScale(1, 1), BackgroundColor3 = Color3.fromRGB(80, 200, 100), BorderSizePixel = 0 }, back)
	local health = label(1)
	health.Size, health.ZIndex = back.Size, 2
	health.Position = back.Position
	local status = label(2)
	local view = { gui = gui, bar = bar, title = title, health = health, status = status, scale = scale, signs = {} }
	shown[model] = view
	return view
end

local function describe(fighter)
	if fighter.out then
		return "Out"
	end
	local words = {}
	if fighter.energy then
		table.insert(words, `Energy {fighter.energy}`)
	end
	local e = fighter.effects
	if e.powerUp then table.insert(words, "Power Up") end
	if e.shield then table.insert(words, "Shield") end
	if e.trap then table.insert(words, "Trap") end
	if e.burn then table.insert(words, `Burn {e.burn}`) end
	if e.charging then table.insert(words, "CHARGING!") end
	-- Two on each line, so long lists stay readable.
	local lines = {}
	for i = 1, #words, 2 do
		table.insert(lines, table.concat(words, "  ", i, math.min(i + 1, #words)))
	end
	return table.concat(lines, "\n"), #lines
end

function FighterView.update(model, fighter)
	if not model or not model.Parent or not model.PrimaryPart then
		return
	end
	local view = shown[model] or build(model, fighter.energy ~= nil)
	view.title.Text = fighter.name
	view.health.Text = `{fighter.health}/{fighter.maxHealth}`
	view.bar.Size = UDim2.fromScale(fighter.health / fighter.maxHealth, 1)
	local text, lines = describe(fighter)
	view.status.Text = text
	lines = math.max(lines or 1, 1)
	view.status.Size = UDim2.fromScale(1, lines / 3)
	view.gui.StudsOffsetWorldSpace = Vector3.new(0, GAP + (lines + 0.5) * LINE * view.scale, 0) -- extra lines push the label up, not over the fighter
	for name, make in BUILD do
		local wanted = if name == "out" then fighter.out else fighter.effects[name]
		if wanted and not view.signs[name] then
			view.signs[name] = make(model)
		elseif not wanted and view.signs[name] then
			view.signs[name]:Destroy()
			view.signs[name] = nil
		end
	end
end

function FighterView.clear(model)
	local view = model and shown[model]
	if view then
		shown[model] = nil
		view.gui:Destroy()
		for _, sign in view.signs do
			sign:Destroy()
		end
	end
end

return FighterView
