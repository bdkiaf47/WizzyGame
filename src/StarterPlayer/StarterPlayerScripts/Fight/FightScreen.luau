-- Builds the on-screen cards, buttons and messages. Calls send(action, cardId, targetId) for every choice.
local Players = game:GetService("Players")
local Data = require(game:GetService("ReplicatedStorage").Shared.FightData)

local FightScreen = {}

local DARK, PANEL, WHITE = Color3.fromRGB(28, 28, 38), Color3.fromRGB(48, 46, 66), Color3.new(1, 1, 1)
local ACCENT, MUTED = Color3.fromRGB(105, 90, 200), Color3.fromRGB(150, 150, 165)

local function create(class, props, parent)
	local instance = Instance.new(class)
	for key, value in props do
		instance[key] = value
	end
	instance.Parent = parent
	return instance
end

local function text(parent, props)
	local label = create("TextLabel", {
		BackgroundTransparency = 1, Font = Enum.Font.GothamMedium, TextSize = 16, TextColor3 = WHITE, TextWrapped = true,
	}, nil)
	for key, value in props do
		label[key] = value
	end
	label.Parent = parent
	return label
end

local function button(parent, props, onClick)
	local b = create("TextButton", {
		BackgroundColor3 = ACCENT, Font = Enum.Font.GothamBold, TextSize = 16, TextColor3 = WHITE, TextWrapped = true, AutoButtonColor = true,
	}, nil)
	for key, value in props do
		b[key] = value
	end
	create("UICorner", { CornerRadius = UDim.new(0, 8) }, b)
	b.Activated:Connect(onClick)
	b.Parent = parent
	return b
end

local function row(parent, props)
	local frame = create("Frame", { BackgroundTransparency = 1 }, nil)
	for key, value in props do
		frame[key] = value
	end
	create("UIListLayout", {
		FillDirection = Enum.FillDirection.Horizontal, HorizontalAlignment = Enum.HorizontalAlignment.Center,
		VerticalAlignment = Enum.VerticalAlignment.Bottom, Padding = UDim.new(0, 10), SortOrder = Enum.SortOrder.LayoutOrder,
	}, frame)
	frame.Parent = parent
	return frame
end

local function empty(frame)
	for _, child in frame:GetChildren() do
		if child:IsA("GuiObject") then
			child:Destroy()
		end
	end
end

function FightScreen.new(send)
	local gui = create("ScreenGui", { Name = "FightScreen", ResetOnSpawn = false }, Players.LocalPlayer:WaitForChild("PlayerGui"))
	local root = create("Frame", { Name = "Root", BackgroundTransparency = 1, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5) }, gui)
	local scale = create("UIScale", {}, root)
	-- Shrink everything together on small screens so the cards never cover the fight.
	local function resize()
		local size = gui.AbsoluteSize
		scale.Scale = math.clamp(math.min(size.X / 1000, size.Y / 680), 0.4, 1)
		root.Size = UDim2.fromScale(1 / scale.Scale, 1 / scale.Scale)
	end
	gui:GetPropertyChangedSignal("AbsoluteSize"):Connect(resize)
	resize()

	local heading = text(root, { AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, 12), Size = UDim2.fromOffset(600, 34), TextSize = 26, Font = Enum.Font.GothamBold, TextStrokeTransparency = 0.5 })
	local message = text(root, { AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, 48), Size = UDim2.fromOffset(700, 26), TextSize = 18, TextStrokeTransparency = 0.5 })
	local cards = row(root, { Name = "Cards", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -10), Size = UDim2.new(1, 0, 0, 186) })
	local prompt = row(root, { Name = "Prompt", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -204), Size = UDim2.new(1, 0, 0, 40) })
	local picker = create("Frame", { Name = "Picker", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.45), Size = UDim2.fromOffset(620, 330), BackgroundColor3 = DARK, BackgroundTransparency = 0.08, Visible = false }, root)
	create("UICorner", { CornerRadius = UDim.new(0, 14) }, picker)
	text(picker, { Position = UDim2.fromOffset(0, 14), Size = UDim2.new(1, 0, 0, 34), Text = "Choose your spells", TextSize = 26, Font = Enum.Font.GothamBold })

	local screen = {}
	local state = { phase = "free" }
	local setName, targeting
	local draw

	for index, name in { "Attack", "Support" } do
		local lines = {}
		for _, spell in Data.Sets[name] do
			table.insert(lines, `<b>{Data.Spells[spell].name}</b>: {Data.Spells[spell].text}`)
		end
		local x = if index == 1 then 20 else 320
		text(picker, { Position = UDim2.fromOffset(x, 62), Size = UDim2.fromOffset(280, 190), Text = table.concat(lines, "\n"), RichText = true, TextSize = 15, TextXAlignment = Enum.TextXAlignment.Left, TextYAlignment = Enum.TextYAlignment.Top })
		button(picker, { Name = name, Position = UDim2.fromOffset(x, 264), Size = UDim2.fromOffset(280, 48), Text = `Use {name}`, TextSize = 20 }, function()
			picker.Visible = false
			send("set", name)
		end)
	end

	local function find(list, id)
		for _, fighter in list do
			if fighter.id == id then
				return fighter
			end
		end
		return nil
	end

	local function choose(card)
		local spell = Data.Spells[card.spell]
		local list = spell.target == "enemy" and state.view.enemies or spell.target == "ally" and state.view.players or {}
		local options = {}
		for _, fighter in list do
			if not fighter.out then
				table.insert(options, fighter)
			end
		end
		if #options > 1 then
			targeting = { card = card, options = options }
			draw()
		else
			send("cast", card.id, options[1] and options[1].id)
		end
	end

	local function drawCard(card, index, energy, canChoose)
		local spell = Data.Spells[card.spell]
		local affordable = canChoose and spell.cost <= energy
		local holder = create("Frame", { Name = "Card" .. index, BackgroundTransparency = 1, Size = UDim2.fromOffset(150, 186), LayoutOrder = index }, cards)
		local face = button(holder, {
			Name = "Cast", Text = "", Size = UDim2.fromOffset(150, 150), BackgroundColor3 = PANEL, AutoButtonColor = affordable, Active = affordable,
		}, function()
			if affordable then
				choose(card)
			end
		end)
		local color = if affordable then WHITE else MUTED
		create("UIStroke", { ApplyStrokeMode = Enum.ApplyStrokeMode.Border, Thickness = 2, Color = if affordable then Color3.fromRGB(255, 205, 90) else Color3.fromRGB(75, 75, 90) }, face)
		text(face, { Position = UDim2.fromOffset(8, 8), Size = UDim2.fromOffset(134, 24), Text = spell.name, Font = Enum.Font.GothamBold, TextSize = 18, TextColor3 = color })
		text(face, { Position = UDim2.fromOffset(8, 34), Size = UDim2.fromOffset(134, 20), Text = `{spell.cost} energy`, TextColor3 = if affordable then Color3.fromRGB(255, 205, 90) else MUTED })
		text(face, { Position = UDim2.fromOffset(8, 58), Size = UDim2.fromOffset(134, 86), Text = spell.text, TextSize = 15, TextColor3 = color })
		if canChoose then
			button(holder, { Name = "Discard", Position = UDim2.fromOffset(25, 156), Size = UDim2.fromOffset(100, 28), Text = "Discard", TextSize = 14, BackgroundColor3 = DARK }, function()
				send("discard", card.id)
			end)
		end
	end

	function draw()
		empty(cards)
		empty(prompt)
		if state.phase == "free" then
			heading.Text = ""
			message.Text = state.message or (if setName then "Walk up to an enemy to start a fight" else "")
			picker.Visible = setName == nil
			if setName then
				button(prompt, { Name = "ChangeSpells", Size = UDim2.fromOffset(260, 38), Text = `Spells: {setName} (change)`, BackgroundColor3 = PANEL }, function()
					picker.Visible = not picker.Visible
				end)
			end
			prompt.Position = UDim2.new(0.5, 0, 1, -14)
			return
		end
		prompt.Position = UDim2.new(0.5, 0, 1, -204)
		picker.Visible = false

		local me = find(state.view.players, state.you)
		local canChoose = state.phase == "choosing" and me and not me.out and not state.chosen
		if state.result then
			heading.Text = if state.result == "won" then "You won!" else "You were defeated"
		elseif state.phase == "moving" then
			heading.Text = "Get ready!"
		else
			heading.Text = `Round {state.view.round}`
		end
		message.Text = state.message or ""
		if state.phase == "choosing" and me and me.out then
			message.Text = "You are out. Your friend is still fighting."
		elseif state.phase == "choosing" and state.chosen then
			message.Text = "Waiting for the other player"
		end
		if not me or state.result then
			return
		end

		if state.phase == "choosing" then
			for index, card in state.hand do
				drawCard(card, index, me.energy, canChoose)
			end
		end
		if canChoose and targeting then
			for index, fighter in targeting.options do
				button(prompt, { Name = "Target" .. index, Size = UDim2.fromOffset(190, 38), LayoutOrder = index, Text = if fighter.id == state.you then "Yourself" else fighter.name }, function()
					send("cast", targeting.card.id, fighter.id)
				end)
			end
			button(prompt, { Name = "Cancel", Size = UDim2.fromOffset(110, 38), LayoutOrder = 9, Text = "Cancel", BackgroundColor3 = DARK }, function()
				targeting = nil
				draw()
			end)
			return
		end
		text(prompt, { Size = UDim2.fromOffset(330, 38), LayoutOrder = 0, TextSize = 20, Font = Enum.Font.GothamBold, TextStrokeTransparency = 0.5, Text = `Health {me.health}/{me.maxHealth}    Energy {me.energy}/{Data.MaxEnergy}` })
		if canChoose then
			button(prompt, { Name = "Pass", Size = UDim2.fromOffset(190, 38), LayoutOrder = 1, Text = "Pass and save energy" }, function()
				send("pass")
			end)
		end
		if state.phase == "choosing" then
			button(prompt, { Name = "Leave", Size = UDim2.fromOffset(130, 38), LayoutOrder = 2, Text = "Leave fight", BackgroundColor3 = DARK }, function()
				send("leave")
			end)
		end
	end

	function screen.show(newState)
		-- Keep the target buttons open when an update arrives, as long as the card is still usable.
		if newState.phase ~= "choosing" or newState.chosen or (targeting and not find(newState.hand, targeting.card.id)) then
			targeting = nil
		end
		if targeting and newState.view.round ~= state.view.round then
			targeting = nil
		end
		state = newState
		setName = newState.set or setName
		draw()
	end

	-- Called every frame to keep the countdown current.
	function screen.tick()
		if state.phase == "choosing" and not state.result then
			local left = math.max(0, math.ceil(state.endsAt - workspace:GetServerTimeNow()))
			heading.Text = `Round {state.view.round}: {left} seconds to choose`
		end
	end

	draw()
	return screen
end

return FightScreen
