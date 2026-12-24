-- Shared pieces for building screens in code, so every screen looks and scales the same.
local Players = game:GetService("Players")

local Ui = {}

Ui.Dark, Ui.Panel, Ui.White = Color3.fromRGB(28, 28, 38), Color3.fromRGB(48, 46, 66), Color3.new(1, 1, 1)
Ui.Accent, Ui.Muted, Ui.Gold = Color3.fromRGB(105, 90, 200), Color3.fromRGB(150, 150, 165), Color3.fromRGB(255, 205, 90)

function Ui.create(class, props, parent)
	local instance = Instance.new(class)
	for key, value in props do
		instance[key] = value
	end
	instance.Parent = parent
	return instance
end

function Ui.text(parent, props)
	local label = Ui.create("TextLabel", {
		BackgroundTransparency = 1, Font = Enum.Font.GothamMedium, TextSize = 16, TextColor3 = Ui.White, TextWrapped = true,
	}, nil)
	for key, value in props do
		label[key] = value
	end
	label.Parent = parent
	return label
end

function Ui.button(parent, props, onClick)
	local b = Ui.create("TextButton", {
		BackgroundColor3 = Ui.Accent, Font = Enum.Font.GothamBold, TextSize = 16, TextColor3 = Ui.White, TextWrapped = true, AutoButtonColor = true,
	}, nil)
	for key, value in props do
		b[key] = value
	end
	Ui.create("UICorner", { CornerRadius = UDim.new(0, 8) }, b)
	b.Activated:Connect(onClick)
	b.Parent = parent
	return b
end

function Ui.empty(frame)
	for _, child in frame:GetChildren() do
		if child:IsA("GuiObject") then
			child:Destroy()
		end
	end
end

-- Makes a full-screen layer. Everything inside shrinks together on small screens.
function Ui.screen(name)
	local gui = Ui.create("ScreenGui", { Name = name, ResetOnSpawn = false, ZIndexBehavior = Enum.ZIndexBehavior.Sibling }, Players.LocalPlayer:WaitForChild("PlayerGui"))
	local root = Ui.create("Frame", { Name = "Root", BackgroundTransparency = 1, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5) }, gui)
	local scale = Ui.create("UIScale", {}, root)
	local function resize()
		local size = gui.AbsoluteSize
		scale.Scale = math.clamp(math.min(size.X / 1000, size.Y / 680), 0.4, 1)
		root.Size = UDim2.fromScale(1 / scale.Scale, 1 / scale.Scale)
	end
	gui:GetPropertyChangedSignal("AbsoluteSize"):Connect(resize)
	resize()
	return root
end

return Ui
