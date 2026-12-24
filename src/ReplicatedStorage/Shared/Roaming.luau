-- Where a roaming monster is right now. The server and every player's screen work it out the same way.
local Roaming = {}

Roaming.Tag = "RoamingMonster"
Roaming.Speed = 6 -- studs a second

-- Starts a walk between two points on the ground, and returns how many seconds it takes.
function Roaming.walk(model, from, to, now)
	local seconds = math.max((to - from).Magnitude / Roaming.Speed, 0.01)
	model:SetAttribute("WalkFrom", from)
	model:SetAttribute("WalkTo", to)
	model:SetAttribute("WalkStart", now)
	model:SetAttribute("WalkSeconds", seconds)
	model:AddTag(Roaming.Tag)
	return seconds
end

-- The point on the ground, and the direction it faces. Nothing if it is not roaming.
function Roaming.at(model, now)
	local from, to = model:GetAttribute("WalkFrom"), model:GetAttribute("WalkTo")
	local start, seconds = model:GetAttribute("WalkStart"), model:GetAttribute("WalkSeconds")
	if not (from and to and start and seconds) then
		return nil
	end
	local way = to - from
	return from:Lerp(to, math.clamp((now - start) / seconds, 0, 1)), if way.Magnitude > 0.1 then way.Unit else Vector3.zAxis
end

-- The point on a line closest to a position.
function Roaming.closestOnLine(position, from, to)
	local way = to - from
	return from + way * math.clamp((position - from):Dot(way) / way:Dot(way), 0, 1)
end

return Roaming
