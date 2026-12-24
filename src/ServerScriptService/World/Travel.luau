-- Moves players between areas: through level transfers, and back to town after a lost fight.
local Players = game:GetService("Players")
local Areas = require(script.Parent.Areas)

local Travel = {}

local FADE_SECONDS = 0.4 -- the screen is dark after this long
local WIDE, DEEP, TALL = 8, 3.5, 14 -- how close to the middle of a transfer counts as inside

local remote
local travelling = {}
local told = {} -- players who already know the way ahead is closed

function Travel.isTravelling(player)
	return travelling[player] == true
end

function Travel.go(player, area, at)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if travelling[player] or not humanoid or humanoid.Health <= 0 or not root then
		return
	end
	travelling[player] = true
	root.Anchored = true
	remote:FireClient(player, area)
	task.wait(FADE_SECONDS)
	pcall(function()
		player:RequestStreamAroundAsync(at.Position, 5)
	end)
	if root.Parent then
		character:PivotTo(at)
		root.Anchored = false
	end
	if player.Parent then
		remote:FireClient(player)
	end
	travelling[player] = nil
end

function Travel.toTown(player)
	Travel.go(player, "Town", Areas.Start)
end

-- The place players arrive when they go from one area to another.
function Travel.arrival(from, to)
	for _, transfer in Areas.Transfers do
		if transfer.area == to and transfer.to == from then
			return transfer.arrive
		end
	end
	return nil
end

local function transferAt(position)
	for _, transfer in Areas.Transfers do
		local offset = transfer.at:PointToObjectSpace(position)
		if math.abs(offset.X) < WIDE and math.abs(offset.Z) < DEEP and offset.Y > -2 and offset.Y < TALL then
			return transfer
		end
	end
	return nil
end

local function check(player)
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	-- Players in a fight are held in place, so they cannot travel.
	if not root or root.Anchored or travelling[player] then
		return
	end
	local transfer = transferAt(root.Position)
	if not transfer then
		told[player] = nil
		return
	end
	local arrive = Travel.arrival(transfer.area, transfer.to)
	if arrive then
		task.spawn(Travel.go, player, transfer.to, arrive)
	elseif not told[player] then
		told[player] = true
		remote:FireClient(player, nil, `{transfer.to}: not built yet`)
	end
end

function Travel.start(travelRemote)
	remote = travelRemote
	Players.PlayerRemoving:Connect(function(player)
		travelling[player], told[player] = nil, nil
	end)
	task.spawn(function()
		while true do
			for _, player in Players:GetPlayers() do
				check(player)
			end
			task.wait(0.1)
		end
	end)
end

return Travel
