-- Starts the server side of the game.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

-- Nobody appears until there is ground to stand on.
Players.CharacterAutoLoads = false
local oldSpawn = workspace:FindFirstChildOfClass("SpawnLocation")
if oldSpawn then
	oldSpawn.Enabled = false
end

local folder = Instance.new("Folder")
folder.Name = "Remotes"
local remotes = {}
for _, name in { "FightState", "FightEffect", "FightAction", "FightParty", "Travel" } do
	local remote = Instance.new("RemoteEvent")
	remote.Name = name
	remote.Parent = folder
	remotes[name] = remote
end
folder.Parent = ReplicatedStorage

local Areas = require(script.Parent.World.Areas)
local Travel = require(script.Parent.World.Travel)
local FightRunner = require(script.Parent.Fights.FightRunner)

Areas.build()
Travel.start(remotes.Travel)
FightRunner.start(remotes)

Players.CharacterAutoLoads = true
for _, player in Players:GetPlayers() do
	task.spawn(function()
		if player.Character then
			player.Character:PivotTo(Areas.Start)
		else
			player:LoadCharacterAsync()
		end
	end)
end
