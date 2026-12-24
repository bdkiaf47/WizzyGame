-- Moves roaming monsters smoothly on this player's screen, and darkens the screen while travelling between areas.
local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Roaming = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Roaming"))
local Ui = require(script.Parent.Parent.Interface.Ui)

local HEIGHT = 2.5 -- from the ground to the middle of a monster
local TURN_SPEED = 8

local root = Ui.screen("Travel")
local gui = root.Parent
gui.IgnoreGuiInset = true
gui.DisplayOrder = 50
local cover = Ui.create("Frame", { Name = "Cover", BackgroundColor3 = Color3.new(0, 0, 0), BackgroundTransparency = 1, Size = UDim2.fromScale(1, 1), BorderSizePixel = 0 }, root)
local title = Ui.text(root, { Name = "Title", Size = UDim2.new(1, 0, 0, 60), Position = UDim2.fromScale(0, 0.45), TextSize = 40, Font = Enum.Font.GothamBold, Text = "", TextTransparency = 1, TextStrokeTransparency = 1 })

local function fade(instance, goal, seconds)
	TweenService:Create(instance, TweenInfo.new(seconds), goal):Play()
end

-- With an area: go dark and show its name. With nothing: come back. With a message: only show that.
ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Travel").OnClientEvent:Connect(function(area, message)
	if area then
		title.Text = area
		fade(cover, { BackgroundTransparency = 0 }, 0.3)
		fade(title, { TextTransparency = 0 }, 0.3)
		return
	end
	if message then
		title.Text = message
		title.TextTransparency = 0
	end
	fade(cover, { BackgroundTransparency = 1 }, 0.6)
	task.delay(1.2, fade, title, { TextTransparency = 1 }, 0.6)
end)

RunService.PreSimulation:Connect(function(seconds)
	local now = workspace:GetServerTimeNow()
	for _, monster in CollectionService:GetTagged(Roaming.Tag) do
		local at, facing = Roaming.at(monster, now)
		if at and monster.PrimaryPart and monster:IsDescendantOf(workspace) then
			local current = monster:GetPivot().LookVector
			local look = current:Lerp(facing, 1 - math.exp(-TURN_SPEED * seconds))
			look = if look.Magnitude > 0.05 then look else Vector3.new(facing.Z, 0, -facing.X)
			monster:PivotTo(CFrame.lookAlong(at + Vector3.new(0, HEIGHT, 0), look))
		end
	end
end)
