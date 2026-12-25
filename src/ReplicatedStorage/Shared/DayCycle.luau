-- Works out the time of day and how the world looks from the clock all servers share, so every player sees the same sky.
local DayCycle = {}

local DAY = 15 * 60
local CHANGE = 2 * 60 -- dusk and dawn
local NIGHT = 15 * 60

local DUSK_AT = DAY
local NIGHT_AT = DUSK_AT + CHANGE
local DAWN_AT = NIGHT_AT + NIGHT
DayCycle.Length = DAWN_AT + CHANGE

local rgb = Color3.fromRGB

-- Every look needs the same values. Latitude keeps the sun on the sea side of town, where it shines on the house fronts.
local SUNNY = {
	Lamps = 0,
	Lighting = { GeographicLatitude = 56, Brightness = 3, ColorShift_Top = rgb(255, 232, 196), Ambient = rgb(70, 66, 84), OutdoorAmbient = rgb(138, 132, 146), EnvironmentSpecularScale = 0.3, ShadowSoftness = 0.25 },
	Atmosphere = { Density = 0.28, Offset = 0.1, Haze = 1.1, Glare = 0.25, Color = rgb(206, 226, 240), Decay = rgb(255, 222, 190) },
	BloomEffect = { Intensity = 0.55, Size = 28, Threshold = 1.4 },
	SunRaysEffect = { Intensity = 0.08, Spread = 0.7 },
	ColorCorrectionEffect = { Saturation = 0.12, Contrast = 0.08, Brightness = 0.01, TintColor = rgb(255, 251, 245) },
	Clouds = { Cover = 0.55, Density = 0.45, Color = rgb(255, 246, 236) },
}
local GOLDEN = {
	Lamps = 0.5,
	Lighting = { GeographicLatitude = 62, Brightness = 3.4, ColorShift_Top = rgb(255, 190, 112), Ambient = rgb(62, 52, 84), OutdoorAmbient = rgb(118, 106, 142), EnvironmentSpecularScale = 0.3, ShadowSoftness = 0.3 },
	Atmosphere = { Density = 0.32, Offset = 0.1, Haze = 1.7, Glare = 0.15, Color = rgb(255, 222, 184), Decay = rgb(240, 164, 112) },
	BloomEffect = { Intensity = 0.6, Size = 30, Threshold = 1.6 },
	SunRaysEffect = { Intensity = 0.1, Spread = 0.8 },
	ColorCorrectionEffect = { Saturation = 0.14, Contrast = 0.12, Brightness = 0.01, TintColor = rgb(255, 246, 232) },
	Clouds = { Cover = 0.62, Density = 0.5, Color = rgb(255, 206, 176) },
}
local MOODY = {
	Lamps = 1,
	Lighting = { GeographicLatitude = 62, Brightness = 1.7, ColorShift_Top = rgb(255, 170, 130), Ambient = rgb(44, 46, 70), OutdoorAmbient = rgb(84, 92, 130), EnvironmentSpecularScale = 0.2, ShadowSoftness = 0.5 },
	Atmosphere = { Density = 0.36, Offset = 0, Haze = 2.2, Glare = 0, Color = rgb(120, 130, 160), Decay = rgb(92, 84, 120) },
	BloomEffect = { Intensity = 0.7, Size = 30, Threshold = 1.9 },
	SunRaysEffect = { Intensity = 0.05, Spread = 0.8 },
	ColorCorrectionEffect = { Saturation = -0.08, Contrast = 0.16, Brightness = 0, TintColor = rgb(232, 238, 255) },
	Clouds = { Cover = 0.82, Density = 0.75, Color = rgb(120, 122, 150) },
}
-- The moody look, slightly darker, with moonlight. Roblox dims everything after sunset, so some numbers here are higher.
local NIGHTTIME = table.clone(MOODY)
NIGHTTIME.Lighting = { GeographicLatitude = 62, Brightness = 3, ColorShift_Top = rgb(170, 190, 255), Ambient = rgb(56, 60, 92), OutdoorAmbient = rgb(112, 120, 166), EnvironmentSpecularScale = 0.2, ShadowSoftness = 0.5 }
NIGHTTIME.Atmosphere = { Density = 0.36, Offset = 0, Haze = 2.2, Glare = 0, Color = rgb(150, 160, 196), Decay = rgb(92, 84, 120) }
NIGHTTIME.Clouds = { Cover = 0.7, Density = 0.65, Color = rgb(150, 152, 190) }

-- Inside the sewer it is always this dark, with no sun or moon. Its lamps give most of the light.
DayCycle.Underground = {
	Lamps = 1,
	Lighting = { ClockTime = 12, GeographicLatitude = 62, Brightness = 0, ColorShift_Top = rgb(0, 0, 0), Ambient = rgb(165, 172, 140), OutdoorAmbient = rgb(165, 172, 140), EnvironmentSpecularScale = 0, ShadowSoftness = 0.5 },
	Atmosphere = { Density = 0.3, Offset = 0, Haze = 2.4, Glare = 0, Color = rgb(74, 86, 44), Decay = rgb(40, 48, 24) },
	BloomEffect = { Intensity = 0.7, Size = 30, Threshold = 1.7 },
	SunRaysEffect = { Intensity = 0, Spread = 0.8 },
	ColorCorrectionEffect = { Saturation = 0.05, Contrast = 0.05, Brightness = 0.01, TintColor = rgb(246, 255, 226) },
	Clouds = { Cover = 0.7, Density = 0.65, Color = rgb(60, 66, 50) },
}

-- When each look is reached (in seconds), and the hour then. Between two of them, everything changes evenly.
local STEPS = {
	{ 0, 8.6, SUNNY },
	{ DUSK_AT, 15.4, SUNNY },
	{ DUSK_AT + CHANGE / 2, 16.3, GOLDEN },
	{ NIGHT_AT, 17.2, MOODY },
	{ NIGHT_AT + 60, 18.1, NIGHTTIME },
	{ DAWN_AT - 60, 29.9, NIGHTTIME },
	{ DAWN_AT - 35, 30.275, MOODY }, -- soft light before the sun comes up
	{ DAWN_AT, 30.8, MOODY },
	{ DAWN_AT + CHANGE / 2, 31.7, GOLDEN },
	{ DayCycle.Length, 32.6, SUNNY },
}

local function mix(a, b, amount)
	if type(a) == "table" then
		local mixed = {}
		for name, value in a do
			mixed[name] = mix(value, b[name], amount)
		end
		return mixed
	elseif typeof(a) == "Color3" then
		return a:Lerp(b, amount)
	end
	return a + (b - a) * amount
end

function DayCycle.part(seconds)
	seconds %= DayCycle.Length
	return if seconds < DUSK_AT then "Day" elseif seconds < NIGHT_AT then "Dusk" elseif seconds < DAWN_AT then "Night" else "Dawn"
end

-- How many seconds until the next part of the day starts.
function DayCycle.untilNext(seconds)
	seconds %= DayCycle.Length
	for _, start in { DUSK_AT, NIGHT_AT, DAWN_AT } do
		if seconds < start then
			return start - seconds
		end
	end
	return DayCycle.Length - seconds
end

-- What every setting should be. Lamps goes from 0 (off) to 1 (on).
function DayCycle.look(seconds)
	seconds %= DayCycle.Length
	for i = 2, #STEPS do
		local from, to = STEPS[i - 1], STEPS[i]
		if seconds < to[1] then
			local amount = (seconds - from[1]) / (to[1] - from[1])
			local look = mix(from[3], to[3], amount)
			look.Lighting.ClockTime = mix(from[2], to[2], amount) % 24
			return look
		end
	end
end

return DayCycle
