-- Starts the server side of the game.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local folder = Instance.new("Folder")
folder.Name = "Remotes"
local remotes = {}
for _, name in { "FightState", "FightEffect", "FightAction", "FightParty" } do
	local remote = Instance.new("RemoteEvent")
	remote.Name = name
	remote.Parent = folder
	remotes[name] = remote
end
folder.Parent = ReplicatedStorage

require(script.Parent.Fights.FightRunner).start(remotes)
