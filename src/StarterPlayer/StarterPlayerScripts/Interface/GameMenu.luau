-- The menu with a Character tab, a Pets tab and a Deck tab. Only the Pets tab changes something: it asks the server to equip a pet.
-- Design: obsidian-vault/WizzyGame/Presentation/Interface/Game menu.md
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")
local Data = require(ReplicatedStorage.Shared.FightData)
local Ui = require(script.Parent.Ui)

local GameMenu = {}
local TABS = { "Character", "Pets", "Deck" }

local function equipped(party)
	local list = {}
	for _, id in party.slots do
		if id then
			table.insert(list, id)
		end
	end
	return list
end

local function drawCharacter(content, party)
	local player = Players.LocalPlayer
	local picture = Ui.create("ImageLabel", {
		Name = "Avatar", Size = UDim2.fromOffset(200, 200), BackgroundColor3 = Ui.Panel, ScaleType = Enum.ScaleType.Fit,
		Image = `rbxthumb://type=Avatar&id={player.UserId}&w=420&h=420`,
	}, content)
	Ui.create("UICorner", { CornerRadius = UDim.new(0, 10) }, picture)
	Ui.text(content, { Name = "PlayerName", Position = UDim2.fromOffset(0, 208), Size = UDim2.fromOffset(200, 28), Text = player.DisplayName, Font = Enum.Font.GothamBold, TextSize = 20, TextTruncate = Enum.TextTruncate.AtEnd, TextWrapped = false })
	-- Health is always full outside a fight, and the menu is closed during one.
	Ui.text(content, { Name = "Health", Position = UDim2.fromOffset(0, 236), Size = UDim2.fromOffset(200, 24), Text = `Health {Data.PlayerHealth}/{Data.PlayerHealth}`, TextColor3 = Ui.Gold })

	Ui.text(content, { Position = UDim2.fromOffset(230, 0), Size = UDim2.fromOffset(410, 28), Text = "Your pets", Font = Enum.Font.GothamBold, TextSize = 20, TextXAlignment = Enum.TextXAlignment.Left })
	for slot = 1, Data.MaxCreatures do
		local inSlot = Data.Creatures[party.slots[slot]]
		local box = Ui.create("Frame", { Name = "Slot" .. slot, Position = UDim2.fromOffset(230, 36 + (slot - 1) * 78), Size = UDim2.fromOffset(410, 68), BackgroundColor3 = Ui.Panel, BackgroundTransparency = if inSlot then 0 else 0.6 }, content)
		Ui.create("UICorner", { CornerRadius = UDim.new(0, 10) }, box)
		if inSlot then
			Ui.text(box, { Position = UDim2.fromOffset(14, 8), Size = UDim2.new(1, -28, 0, 26), Text = inSlot.name, Font = Enum.Font.GothamBold, TextSize = 18, TextXAlignment = Enum.TextXAlignment.Left })
			Ui.text(box, { Position = UDim2.fromOffset(14, 34), Size = UDim2.new(1, -28, 0, 24), Text = inSlot.style, TextColor3 = Ui.Gold, TextXAlignment = Enum.TextXAlignment.Left })
		else
			Ui.text(box, { Size = UDim2.fromScale(1, 1), Text = "Empty", TextColor3 = Ui.Muted })
		end
	end
end

-- Pick a slot, then a pet to put in it.
local function drawPets(content, party, selected, select, equip)
	local WIDTH, STEP = 204, 218
	local count = #equipped(party)
	for slot = 1, Data.MaxCreatures do
		local inSlot = Data.Creatures[party.slots[slot]]
		local box = Ui.button(content, { Name = "Slot" .. slot, Position = UDim2.fromOffset((slot - 1) * STEP, 0), Size = UDim2.fromOffset(WIDTH, 112), Text = "", BackgroundColor3 = Ui.Panel }, function()
			select(slot)
		end)
		if slot == selected then
			Ui.create("UIStroke", { ApplyStrokeMode = Enum.ApplyStrokeMode.Border, Thickness = 2, Color = Ui.Gold }, box)
		end
		Ui.text(box, { Position = UDim2.fromOffset(8, 8), Size = UDim2.new(1, -16, 0, 20), Text = `Slot {slot}`, TextSize = 14, TextColor3 = Ui.Muted })
		Ui.text(box, { Name = "Pet", Position = UDim2.fromOffset(8, 28), Size = UDim2.new(1, -16, 0, 28), Text = if inSlot then inSlot.name else "Empty", Font = Enum.Font.GothamBold, TextSize = 20, TextColor3 = if inSlot then Ui.White else Ui.Muted })
		if inSlot and count > 1 then
			Ui.button(box, { Name = "Remove", Position = UDim2.fromOffset(42, 66), Size = UDim2.fromOffset(120, 36), Text = "Remove", BackgroundColor3 = Ui.Dark }, function()
				equip(slot, nil)
			end)
		elseif inSlot then
			Ui.text(box, { Position = UDim2.fromOffset(8, 62), Size = UDim2.new(1, -16, 0, 24), Text = inSlot.style, TextColor3 = Ui.Gold })
		end
	end

	Ui.text(content, { Position = UDim2.fromOffset(0, 126), Size = UDim2.fromOffset(640, 26), Text = `Put a pet in slot {selected}`, Font = Enum.Font.GothamBold, TextSize = 18, TextXAlignment = Enum.TextXAlignment.Left })
	for index, id in party.owned do
		local creature = Data.Creatures[id]
		local here = party.slots[selected] == id
		Ui.button(content, { Name = id, Position = UDim2.fromOffset((index - 1) * STEP, 160), Size = UDim2.fromOffset(WIDTH, 54), Text = if here then `{creature.name} (here now)` else creature.name, TextSize = 18, BackgroundColor3 = if here then Ui.Panel else Ui.Accent }, function()
			if not here then
				equip(selected, id)
			end
		end)
	end
	Ui.text(content, { Position = UDim2.fromOffset(0, 226), Size = UDim2.fromOffset(640, 44), Text = "The pet in your first filled slot walks beside you. All equipped pets fight and add their cards to your deck.", TextColor3 = Ui.Muted, TextSize = 15, TextXAlignment = Enum.TextXAlignment.Left })
end

local function drawDeck(content, party)
	local moves = Data.movesOf(equipped(party))
	Ui.text(content, { Position = UDim2.fromOffset(0, 0), Size = UDim2.fromOffset(400, 28), Text = "Your pets' cards", Font = Enum.Font.GothamBold, TextSize = 20, TextXAlignment = Enum.TextXAlignment.Left })
	Ui.text(content, { Name = "Total", Position = UDim2.fromOffset(440, 0), Size = UDim2.fromOffset(200, 28), Text = `{#moves * Data.CopiesPerSpell} cards`, TextColor3 = Ui.Muted, TextXAlignment = Enum.TextXAlignment.Right })
	local list = Ui.create("ScrollingFrame", {
		Name = "Cards", Position = UDim2.fromOffset(0, 40), Size = UDim2.fromOffset(640, 230), BackgroundTransparency = 1, BorderSizePixel = 0,
		ScrollBarThickness = 6, CanvasSize = UDim2.new(), AutomaticCanvasSize = Enum.AutomaticSize.Y,
	}, content)
	Ui.create("UIGridLayout", { CellSize = UDim2.fromOffset(198, 200), CellPadding = UDim2.fromOffset(12, 12), SortOrder = Enum.SortOrder.LayoutOrder }, list)
	for index, move in moves do
		local spell = Data.Spells[move.spell]
		local card = Ui.create("Frame", { Name = move.spell, BackgroundColor3 = Ui.Panel, LayoutOrder = index }, list)
		Ui.create("UICorner", { CornerRadius = UDim.new(0, 10) }, card)
		Ui.text(card, { Position = UDim2.fromOffset(10, 12), Size = UDim2.new(1, -20, 0, 26), Text = spell.name, Font = Enum.Font.GothamBold, TextSize = 20 })
		Ui.text(card, { Position = UDim2.fromOffset(10, 40), Size = UDim2.new(1, -20, 0, 22), Text = `{spell.cost} energy`, TextColor3 = Ui.Gold })
		Ui.text(card, { Position = UDim2.fromOffset(10, 68), Size = UDim2.new(1, -20, 0, 62), Text = spell.text })
		Ui.text(card, { Name = "Pet", Position = UDim2.fromOffset(10, 132), Size = UDim2.new(1, -20, 0, 22), Text = Data.Creatures[move.pet].name, TextSize = 14, TextColor3 = Ui.Muted })
		Ui.text(card, { Name = "Copies", Position = UDim2.fromOffset(10, 158), Size = UDim2.new(1, -20, 0, 30), Text = `x{Data.CopiesPerSpell}`, Font = Enum.Font.GothamBold, TextSize = 22 })
	end
end

local DRAW = { Character = drawCharacter, Pets = drawPets, Deck = drawDeck }

-- equip(slot, creatureId) asks the server for a change. No creature empties the slot.
function GameMenu.new(equip)
	local root = Ui.screen("GameMenu")
	local menu = {}
	local party, fighting = nil, false
	local selected = 1
	local open, tab = false, "Character"
	local draw

	local function toggle()
		open = not open
		draw()
	end

	local function select(slot)
		selected = slot
		draw()
	end

	local opener = Ui.button(root, { Name = "Open", AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0, 14, 0.42, 0), Size = UDim2.fromOffset(110, 48), TextSize = 18, Visible = false }, toggle)
	local panel = Ui.create("Frame", { Name = "Panel", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromOffset(680, 370), BackgroundColor3 = Ui.Dark, BackgroundTransparency = 0.05, Active = true, Visible = false }, root)
	Ui.create("UICorner", { CornerRadius = UDim.new(0, 14) }, panel)
	local content = Ui.create("Frame", { Name = "Content", Position = UDim2.fromOffset(20, 80), Size = UDim2.fromOffset(640, 274), BackgroundTransparency = 1 }, panel)
	local tabButtons = {}
	for index, name in TABS do
		tabButtons[name] = Ui.button(panel, { Name = name, Position = UDim2.fromOffset(20 + (index - 1) * 150, 18), Size = UDim2.fromOffset(140, 44), Text = name, TextSize = 18 }, function()
			tab = name
			draw()
		end)
	end
	Ui.button(panel, { Name = "Close", AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, -18, 0, 18), Size = UDim2.fromOffset(44, 44), Text = "X", TextSize = 20, BackgroundColor3 = Ui.Panel }, toggle)

	local context = Ui.create("InputContext", { Name = "GameMenuInput", Enabled = false }, nil)
	local action = Ui.create("InputAction", { Name = "ToggleMenu", Type = Enum.InputActionType.Bool }, context)
	Ui.create("InputBinding", { Name = "Keyboard", KeyCode = Enum.KeyCode.M }, action)
	context.Parent = ReplicatedStorage
	action.Pressed:Connect(function()
		-- Typing an M in chat must not open the menu.
		if not UserInputService:GetFocusedTextBox() then
			toggle()
		end
	end)

	local function nameOpener()
		opener.Text = if UserInputService.PreferredInput == Enum.PreferredInput.KeyboardAndMouse then "Menu (M)" else "Menu"
	end
	UserInputService:GetPropertyChangedSignal("PreferredInput"):Connect(nameOpener)
	nameOpener()

	function draw()
		local available = party ~= nil and not fighting
		open = open and available
		context.Enabled = available
		opener.Visible = available and not open
		panel.Visible = open
		Ui.empty(content)
		if open then
			for name, tabButton in tabButtons do
				tabButton.BackgroundColor3 = if name == tab then Ui.Accent else Ui.Panel
			end
			DRAW[tab](content, party, selected, select, equip)
		end
	end

	function menu.setParty(newParty)
		party = newParty
		draw()
	end

	-- Called with every fight update, so the menu knows the player's pets and when to hide.
	function menu.update(state)
		local wasFighting = fighting
		fighting = state.phase ~= "free"
		party = state.party or party
		if fighting ~= wasFighting or state.party then
			draw()
		end
	end

	return menu
end

return GameMenu
