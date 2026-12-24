-- The menu with a Character tab and a Deck tab. It only shows information; nothing here changes the game.
-- Design: obsidian-vault/WizzyGame/Presentation/Interface/Game menu.md
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")
local Data = require(ReplicatedStorage.Shared.FightData)
local Ui = require(script.Parent.Ui)

local GameMenu = {}
local TABS = { "Character", "Deck" }

local function drawCharacter(content, creature)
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
		-- Players have one creature for now, so the other slots are empty.
		local inSlot = if slot == 1 then creature else nil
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

local function drawDeck(content, creature)
	Ui.text(content, { Position = UDim2.fromOffset(0, 0), Size = UDim2.fromOffset(400, 28), Text = `{creature.name}'s cards`, Font = Enum.Font.GothamBold, TextSize = 20, TextXAlignment = Enum.TextXAlignment.Left })
	Ui.text(content, { Name = "Total", Position = UDim2.fromOffset(440, 0), Size = UDim2.fromOffset(200, 28), Text = `{#creature.moves * Data.CopiesPerSpell} cards`, TextColor3 = Ui.Muted, TextXAlignment = Enum.TextXAlignment.Right })
	local list = Ui.create("ScrollingFrame", {
		Name = "Cards", Position = UDim2.fromOffset(0, 40), Size = UDim2.fromOffset(640, 230), BackgroundTransparency = 1, BorderSizePixel = 0,
		ScrollBarThickness = 6, CanvasSize = UDim2.new(), AutomaticCanvasSize = Enum.AutomaticSize.Y,
	}, content)
	Ui.create("UIGridLayout", { CellSize = UDim2.fromOffset(198, 200), CellPadding = UDim2.fromOffset(12, 12), SortOrder = Enum.SortOrder.LayoutOrder }, list)
	for index, move in creature.moves do
		local spell = Data.Spells[move]
		local card = Ui.create("Frame", { Name = move, BackgroundColor3 = Ui.Panel, LayoutOrder = index }, list)
		Ui.create("UICorner", { CornerRadius = UDim.new(0, 10) }, card)
		Ui.text(card, { Position = UDim2.fromOffset(10, 12), Size = UDim2.new(1, -20, 0, 26), Text = spell.name, Font = Enum.Font.GothamBold, TextSize = 20 })
		Ui.text(card, { Position = UDim2.fromOffset(10, 40), Size = UDim2.new(1, -20, 0, 22), Text = `{spell.cost} energy`, TextColor3 = Ui.Gold })
		Ui.text(card, { Position = UDim2.fromOffset(10, 68), Size = UDim2.new(1, -20, 0, 84), Text = spell.text })
		Ui.text(card, { Name = "Copies", Position = UDim2.fromOffset(10, 158), Size = UDim2.new(1, -20, 0, 30), Text = `x{Data.CopiesPerSpell}`, Font = Enum.Font.GothamBold, TextSize = 22 })
	end
end

local DRAW = { Character = drawCharacter, Deck = drawDeck }

function GameMenu.new()
	local root = Ui.screen("GameMenu")
	local menu = {}
	local creatureId, fighting = nil, false
	local open, tab = false, "Character"
	local draw

	local function toggle()
		open = not open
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
		local available = creatureId ~= nil and not fighting
		open = open and available
		context.Enabled = available
		opener.Visible = available and not open
		panel.Visible = open
		Ui.empty(content)
		if open then
			for name, tabButton in tabButtons do
				tabButton.BackgroundColor3 = if name == tab then Ui.Accent else Ui.Panel
			end
			DRAW[tab](content, Data.Creatures[creatureId])
		end
	end

	-- Called with every fight update, so the menu knows the player's creature and when to hide.
	function menu.update(state)
		local wasFighting, hadCreature = fighting, creatureId
		fighting = state.phase ~= "free"
		creatureId = state.creature or creatureId
		if fighting ~= wasFighting or creatureId ~= hadCreature then
			draw()
		end
	end

	return menu
end

return GameMenu
