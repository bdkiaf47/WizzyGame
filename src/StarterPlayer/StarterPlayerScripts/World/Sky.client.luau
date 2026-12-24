-- Shows the time of day on this player's screen: sun, sky, clouds, screen effects and street lamps.
local CollectionService = game:GetService("CollectionService")
local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local DayCycle = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("DayCycle"))

local EVERY = 0.25 -- seconds between changes; too small to see

local function find(parent, class)
	local child = parent:FindFirstChildOfClass(class) or Instance.new(class)
	child.Parent = parent
	return child
end

local targets = { Lighting = Lighting, Clouds = find(workspace:WaitForChild("Terrain"), "Clouds") }
for _, class in { "Atmosphere", "BloomEffect", "SunRaysEffect", "ColorCorrectionEffect" } do
	targets[class] = find(Lighting, class)
end
-- These stay the same all day. Lighting.LightingStyle must be Realistic too, but scripts can't change it, so it is set in the place.
Lighting.EnvironmentDiffuseScale = 0.4
local blur = find(Lighting, "DepthOfFieldEffect") -- only things far away get a little blurry
blur.FocusDistance, blur.InFocusRadius, blur.FarIntensity, blur.NearIntensity = 60, 180, 0.12, 0

local skipped = 0

local function show()
	local look = DayCycle.look(workspace:GetServerTimeNow() + skipped)
	for name, target in targets do
		for property, value in look[name] do
			target[property] = value
		end
	end
	for _, piece in CollectionService:GetTagged("StreetLight") do
		if piece:IsA("Light") then
			piece.Brightness = piece:GetAttribute("Full") * look.Lamps
		else
			piece.Transparency = 1 - look.Lamps
		end
	end
end

-- For testing, only in Studio: N goes to the next part of the day on this screen.
if RunService:IsStudio() then
	local context = Instance.new("InputContext")
	local action = Instance.new("InputAction")
	local key = Instance.new("InputBinding")
	key.KeyCode = Enum.KeyCode.N
	key.Parent = action
	action.Parent = context
	context.Parent = script
	action.Pressed:Connect(function()
		skipped += DayCycle.untilNext(workspace:GetServerTimeNow() + skipped)
		show()
	end)
end

while true do
	show()
	task.wait(EVERY)
end
