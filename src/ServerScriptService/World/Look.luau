-- How the world looks: dusk over the sea under heavy clouds, with warm street lamps, and the effects over the whole screen.
local Lighting = game:GetService("Lighting")

local Look = {}

-- Lighting.LightingStyle must be Realistic too. Scripts in a running game can't change it, so it is set in the place.
local SKY = {
	ClockTime = 17.2,
	GeographicLatitude = 62, -- puts the sun over the sea, so it shines on the house fronts
	Brightness = 1.7,
	ColorShift_Top = Color3.fromRGB(255, 170, 130),
	Ambient = Color3.fromRGB(44, 46, 70),
	OutdoorAmbient = Color3.fromRGB(84, 92, 130),
	EnvironmentDiffuseScale = 0.4,
	EnvironmentSpecularScale = 0.2,
	ShadowSoftness = 0.5,
}

-- Uses the one that is already there, or makes it.
local EFFECTS = {
	Atmosphere = { Density = 0.36, Offset = 0, Haze = 2.2, Glare = 0, Color = Color3.fromRGB(120, 130, 160), Decay = Color3.fromRGB(92, 84, 120) },
	BloomEffect = { Enabled = true, Intensity = 0.7, Size = 30, Threshold = 1.9 },
	SunRaysEffect = { Enabled = true, Intensity = 0.05, Spread = 0.8 },
	-- Only things far away get a little blurry.
	DepthOfFieldEffect = { Enabled = true, FocusDistance = 60, InFocusRadius = 180, FarIntensity = 0.12, NearIntensity = 0 },
	ColorCorrectionEffect = { Enabled = true, Saturation = -0.08, Contrast = 0.16, Brightness = 0, TintColor = Color3.fromRGB(232, 238, 255) },
}
local CLOUDS = { Enabled = true, Cover = 0.82, Density = 0.75, Color = Color3.fromRGB(120, 122, 150) }

local function set(instance, values)
	for name, value in values do
		instance[name] = value
	end
end

local function setChild(parent, class, values)
	local child = parent:FindFirstChildOfClass(class) or Instance.new(class)
	set(child, values)
	child.Parent = parent
end

function Look.apply()
	set(Lighting, SKY)
	for class, values in EFFECTS do
		setChild(Lighting, class, values)
	end
	setChild(workspace.Terrain, "Clouds", CLOUDS)
end

-- A small light without shadows, which are too slow for this many lamps. Position is from the middle of the part.
function Look.addLight(part, position, color, brightness, range)
	local attachment = Instance.new("Attachment")
	attachment.Name = "Light"
	attachment.Position = position
	local light = Instance.new("PointLight")
	light.Color, light.Brightness, light.Range = color, brightness, range
	light.Shadows = false
	light.Parent = attachment
	attachment.Parent = part
end

-- A glowing ball around the glass of a street lamp. Fight/Main hides it together with the lamp.
function Look.addGlow(lamp, position)
	local glow = Instance.new("Part")
	glow.Name = "Glow"
	glow.Shape = Enum.PartType.Ball
	glow.Size = Vector3.one * 1.9
	glow.CFrame = lamp.CFrame * CFrame.new(position)
	glow.Material = Enum.Material.Neon
	glow.Color = Color3.fromRGB(255, 150, 60)
	glow.Anchored = true
	glow.CanCollide, glow.CanQuery, glow.CanTouch, glow.CastShadow = false, false, false, false
	glow.Parent = lamp
end

return Look
