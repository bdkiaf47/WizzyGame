-- Makes the lights in the world. Sky, on each player's screen, turns the street lamps on and off.
local Lights = {}

local function newLight(part, position, color, brightness, range)
	local attachment = Instance.new("Attachment")
	attachment.Name = "Light"
	attachment.Position = position
	local light = Instance.new("PointLight")
	light.Color, light.Brightness, light.Range = color, brightness, range
	light.Shadows = false -- too slow for this many lamps
	light.Parent = attachment
	attachment.Parent = part
	return light
end

-- A glowing ball around the glass of a lamp.
local function newGlow(lamp, at, size, color)
	local glow = Instance.new("Part")
	glow.Name = "Glow"
	glow.Shape = Enum.PartType.Ball
	glow.Size = Vector3.one * size
	glow.CFrame = at
	glow.Material = Enum.Material.Neon
	glow.Color = color
	glow.Anchored = true
	glow.CanCollide, glow.CanQuery, glow.CanTouch, glow.CastShadow = false, false, false, false
	glow.Parent = lamp
	return glow
end

-- Position is from the middle of the lamp. Fight/Main hides the glow together with the lamp.
function Lights.addToLamp(lamp, position)
	local light = newLight(lamp, position, Color3.fromRGB(255, 176, 92), 2.4, 30)
	light:SetAttribute("Full", light.Brightness)
	light:AddTag("StreetLight")
	newGlow(lamp, lamp.CFrame * CFrame.new(position), 1.9, Color3.fromRGB(255, 150, 60)):AddTag("StreetLight")
end

function Lights.addToSewer(entrance)
	newLight(entrance, Vector3.new(0, 3, -3), Color3.fromRGB(150, 255, 90), 1.6, 24)
end

-- The lamps inside the sewer never go out. Position is in the world.
function Lights.addToSewerLamp(lamp, position)
	newLight(lamp, lamp.CFrame:PointToObjectSpace(position), Color3.fromRGB(255, 232, 140), 1.3, 44)
	newGlow(lamp, CFrame.new(position), 1.7, Color3.fromRGB(214, 226, 70))
end

-- Pale light falling through a grate in the roof onto the floor.
function Lights.addShaft(folder, floor, width)
	local top = Instance.new("Part")
	top.Name = "Shaft"
	top.Size = Vector3.one
	top.Position = floor + Vector3.new(0, 41, 0)
	top.Anchored, top.Transparency = true, 1
	top.CanCollide, top.CanQuery, top.CanTouch, top.CastShadow = false, false, false, false
	local from, to = Instance.new("Attachment"), Instance.new("Attachment")
	to.Position = Vector3.new(0, -41, 0)
	from.Parent, to.Parent = top, top
	local beam = Instance.new("Beam")
	beam.Attachment0, beam.Attachment1 = from, to
	beam.Width0, beam.Width1 = width * 1.6, width * 2.6
	beam.Color = ColorSequence.new(Color3.fromRGB(186, 220, 170))
	beam.Transparency = NumberSequence.new(0.72, 1)
	beam.LightEmission, beam.LightInfluence = 0.5, 0
	beam.FaceCamera, beam.Segments = true, 1
	beam.Parent = top
	local light = Instance.new("SpotLight")
	light.Face = Enum.NormalId.Bottom
	light.Color, light.Brightness, light.Range, light.Angle = Color3.fromRGB(190, 225, 180), 3, 58, 70
	light.Shadows = false
	light.Parent = top
	top.Parent = folder
end

return Lights
