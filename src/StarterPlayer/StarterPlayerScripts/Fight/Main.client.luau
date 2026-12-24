-- Connects the server's fight updates to the screen, menu, camera and spell effects.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local FightScreen = require(script.Parent.FightScreen)
local PetFollow = require(script.Parent.PetFollow)
local PetMotion = require(script.Parent.PetMotion)
local SpellEffects = require(script.Parent.SpellEffects)
local GameMenu = require(script.Parent.Parent.Interface.GameMenu)

local remotes = ReplicatedStorage:WaitForChild("Remotes")
local action = remotes:WaitForChild("FightAction")
local screen = FightScreen.new(function(...)
	action:FireServer(...)
end)

local menu = GameMenu.new(function(slot, creatureId)
	action:FireServer("equip", slot, creatureId)
end)
local inFight = false

-- Street lamps standing between the fight camera and the circle are hidden on this player's screen until the fight ends.
local hiddenLamps = {}
local function hideLamps(center)
	for _, lamp in hiddenLamps do
		lamp.LocalTransparencyModifier = 0
	end
	hiddenLamps = {}
	if center then
		for _, part in workspace:GetPartBoundsInBox(CFrame.new(center + Vector3.new(0, 8, 36)), Vector3.new(70, 16, 24)) do
			if part.Name == "Lamp" then
				for _, piece in { part, part:FindFirstChild("Glow") } do
					piece.LocalTransparencyModifier = 1
					table.insert(hiddenLamps, piece)
				end
			end
		end
	end
end

-- During a fight the camera shows both sides. Afterward it follows the player again.
local function moveCamera(center)
	local camera = workspace.CurrentCamera
	if center and not inFight then
		camera.CameraType = Enum.CameraType.Scriptable
		hideLamps(center)
		local view = CFrame.lookAt(center + Vector3.new(0, 22, 42), center + Vector3.new(0, 0, 9))
		TweenService:Create(camera, TweenInfo.new(0.8), { CFrame = view }):Play()
	elseif not center and inFight then
		camera.CameraType = Enum.CameraType.Custom
		hideLamps(nil)
	end
	inFight = center ~= nil
end

remotes:WaitForChild("FightState").OnClientEvent:Connect(function(state)
	moveCamera(state.center)
	screen.show(state)
	menu.update(state)
end)
remotes:WaitForChild("FightParty").OnClientEvent:Connect(menu.setParty)
remotes:WaitForChild("FightEffect").OnClientEvent:Connect(SpellEffects.play)
RunService.RenderStepped:Connect(screen.tick)
RunService.PreSimulation:Connect(function(seconds)
	PetFollow.step(seconds)
	PetMotion.step(seconds)
end)
