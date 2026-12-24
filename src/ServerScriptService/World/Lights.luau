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

-- Position is from the middle of the lamp.
function Lights.addToLamp(lamp, position)
	local light = newLight(lamp, position, Color3.fromRGB(255, 176, 92), 2.4, 30)
	light:SetAttribute("Full", light.Brightness)
	light:AddTag("StreetLight")
	-- A glowing ball around the glass. Fight/Main hides it together with the lamp.
	local glow = Instance.new("Part")
	glow.Name = "Glow"
	glow.Shape = Enum.PartType.Ball
	glow.Size = Vector3.one * 1.9
	glow.CFrame = lamp.CFrame * CFrame.new(position)
	glow.Material = Enum.Material.Neon
	glow.Color = Color3.fromRGB(255, 150, 60)
	glow.Anchored = true
	glow.CanCollide, glow.CanQuery, glow.CanTouch, glow.CastShadow = false, false, false, false
	glow:AddTag("StreetLight")
	glow.Parent = lamp
end

function Lights.addToSewer(entrance)
	newLight(entrance, Vector3.new(0, 3, -3), Color3.fromRGB(150, 255, 90), 1.6, 24)
end

return Lights
