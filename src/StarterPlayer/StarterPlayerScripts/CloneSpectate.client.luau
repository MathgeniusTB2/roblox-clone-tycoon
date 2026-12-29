--!strict
-- Standalone clone spectate camera: compact button + V hotkey, mine/all filter,
-- Left/Right or [ / ] cycling, auto-advance on clone death, clean camera restore.

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local plr = Players.LocalPlayer

local BG = Color3.fromRGB(16, 22, 34)
local BTN_BG = Color3.fromRGB(26, 34, 48)
local STROKE = Color3.fromRGB(104, 116, 138)
local TEXT_MAIN = Color3.fromRGB(232, 236, 244)
local TEXT_DIM = Color3.fromRGB(162, 172, 190)
local TEXT_ACTIVE = Color3.fromRGB(216, 194, 138)

local function styleMuted(f: TextButton | TextLabel, bg: Color3, textCol: Color3)
	f.BackgroundColor3 = bg
	f.BackgroundTransparency = 0.08
	f.BorderSizePixel = 0
	f.TextColor3 = textCol
	f.TextStrokeTransparency = 1
	Instance.new("UICorner", f).CornerRadius = UDim.new(0, 7)
	local s = Instance.new("UIStroke", f)
	s.Color = STROKE
	s.Thickness = 1
	s.Transparency = 0.4
end

-- === UI ===
local gui = Instance.new("ScreenGui")
gui.Name = "CloneSpectateGui"
gui.ResetOnSpawn = false
gui.IgnoreGuiInset = false
gui.DisplayOrder = 2
gui.Parent = plr:WaitForChild("PlayerGui")

local toggleBtn = Instance.new("TextButton")
toggleBtn.Name = "SpectateToggle"
toggleBtn.AnchorPoint = Vector2.new(0, 1)
toggleBtn.Position = UDim2.new(0, 20, 1, -126)
toggleBtn.Size = UDim2.new(0, 0, 0, 28)
toggleBtn.AutomaticSize = Enum.AutomaticSize.X
toggleBtn.Font = Enum.Font.GothamBold
toggleBtn.TextSize = 12
toggleBtn.Text = "Spectate [V]"
toggleBtn.Parent = gui
styleMuted(toggleBtn, BG, TEXT_MAIN)
local togglePad = Instance.new("UIPadding", toggleBtn)
togglePad.PaddingLeft = UDim.new(0, 12)
togglePad.PaddingRight = UDim.new(0, 12)
togglePad.PaddingTop = UDim.new(0, 4)
togglePad.PaddingBottom = UDim.new(0, 4)

local bar = Instance.new("Frame")
bar.Name = "SpectateBar"
bar.AnchorPoint = Vector2.new(0.5, 1)
bar.Position = UDim2.new(0.5, 0, 1, -10)
bar.Size = UDim2.new(0, 520, 0, 46)
bar.BackgroundColor3 = BG
bar.BackgroundTransparency = 0.08
bar.BorderSizePixel = 0
bar.Visible = false
bar.Parent = gui
Instance.new("UICorner", bar).CornerRadius = UDim.new(0, 8)
local barStroke = Instance.new("UIStroke", bar)
barStroke.Color = STROKE
barStroke.Thickness = 1
barStroke.Transparency = 0.4

local function makeBarButton(name: string, x: number, w: number, text: string): TextButton
	local b = Instance.new("TextButton")
	b.Name = name
	b.Position = UDim2.new(0, x, 0, 4)
	b.Size = UDim2.new(0, w, 0, 26)
	b.Font = Enum.Font.GothamBold
	b.TextSize = 12
	b.Text = text
	b.AutoButtonColor = false
	b.Parent = bar
	styleMuted(b, BTN_BG, TEXT_MAIN)
	return b
end

local prevBtn = makeBarButton("Prev", 8, 64, "< Prev")
local midLbl = Instance.new("TextLabel")
midLbl.Name = "CloneInfo"
midLbl.Position = UDim2.new(0, 76, 0, 4)
midLbl.Size = UDim2.new(0, 196, 0, 26)
midLbl.BackgroundTransparency = 1
midLbl.Font = Enum.Font.GothamBold
midLbl.TextSize = 13
midLbl.TextTruncate = Enum.TextTruncate.AtEnd
midLbl.Text = "No Clones"
midLbl.TextColor3 = TEXT_MAIN
midLbl.TextStrokeTransparency = 1
midLbl.Parent = bar
local nextBtn = makeBarButton("Next", 276, 64, "Next >")
local filterBtn = makeBarButton("Filter", 344, 92, "Mine")
local exitBtn = makeBarButton("Exit", 440, 72, "Exit [V]")

local hintLbl = Instance.new("TextLabel")
hintLbl.Name = "ControlsHint"
hintLbl.Position = UDim2.new(0, 0, 0, 30)
hintLbl.Size = UDim2.new(1, 0, 0, 13)
hintLbl.BackgroundTransparency = 1
hintLbl.Font = Enum.Font.Gotham
hintLbl.TextSize = 10
hintLbl.TextColor3 = TEXT_DIM
hintLbl.TextStrokeTransparency = 1
hintLbl.Text = "[ / ] or Left/Right: cycle clones · V: exit · Drag to orbit"
hintLbl.Parent = bar

-- === Clone discovery ===
local spectating = false
local filterMine = true
local watched: Model? = nil
local watchIndex = 1
local watchedConns: { RBXScriptConnection } = {}
local clonesFolder: Instance? = workspace:WaitForChild("Clones")

local function getClonesFolder(): Instance?
	if clonesFolder and clonesFolder.Parent == workspace then
		return clonesFolder
	end
	local f = workspace:FindFirstChild("Clones")
	clonesFolder = f
	return f
end

local function getRoot(model: Model): BasePart?
	local hrp = model:FindFirstChild("HumanoidRootPart")
	if hrp and hrp:IsA("BasePart") then
		return hrp
	end
	local pp = model.PrimaryPart
	if pp and pp:IsA("BasePart") and pp.Parent then
		return pp
	end
	for _, d in ipairs(model:GetDescendants()) do
		if d:IsA("BasePart") then
			return d
		end
	end
	return nil
end

local function getArchetype(model: Model): string
	local a = model:GetAttribute("Archetype")
	if type(a) == "string" and a ~= "" then
		return a
	end
	local name = model.Name
	local suffix = string.match(name, "_(.+)$")
	if type(suffix) == "string" and suffix ~= "" then
		return suffix
	end
	return "Clone"
end

local function getTier(model: Model): number
	local t = model:GetAttribute("Tier")
	local n = tonumber(t)
	if n and n >= 1 then
		return math.floor(n)
	end
	return 1
end

local function isMine(model: Model): boolean
	local ownerId = tonumber(model:GetAttribute("OwnerUserId"))
	if ownerId then
		return ownerId == plr.UserId
	end
	local name = model.Name
	local minePrefix = plr.Name .. "_"
	local dispPrefix = plr.DisplayName .. "_"
	return string.sub(name, 1, #minePrefix) == minePrefix or string.sub(name, 1, #dispPrefix) == dispPrefix
end

local function isLiveClone(model: Model): boolean
	local folder = getClonesFolder()
	if not folder or model.Parent ~= folder then
		return false
	end
	return getRoot(model) ~= nil
end

local function getMatchingClones(exclude: Model?): { Model }
	local folder = getClonesFolder()
	local out: { Model } = {}
	if not folder then
		return out
	end
	for _, child in ipairs(folder:GetChildren()) do
		if child:IsA("Model") and child ~= exclude and isLiveClone(child) then
			if not filterMine or isMine(child) then
				table.insert(out, child)
			end
		end
	end
	return out
end

-- === Camera & state ===
local function restoreCamera(targetChar: Model?)
	local cam = workspace.CurrentCamera
	if not cam then
		return
	end
	local char = targetChar or plr.Character
	local hum: Humanoid? = nil
	if char then
		hum = char:FindFirstChildOfClass("Humanoid")
	end
	if hum then
		cam.CameraSubject = hum
	elseif char then
		task.spawn(function()
			local h = char:WaitForChild("Humanoid", 5)
			if h and h:IsA("Humanoid") and not spectating then
				local c = workspace.CurrentCamera
				if c then
					c.CameraSubject = h
					c.CameraType = Enum.CameraType.Custom
				end
			end
		end)
	end
	cam.CameraType = Enum.CameraType.Custom
end

local function clearWatchedConns()
	for _, conn in ipairs(watchedConns) do
		conn:Disconnect()
	end
	table.clear(watchedConns)
end

local function setCameraToModel(model: Model)
	local cam = workspace.CurrentCamera
	if not cam then
		return
	end
	local root = getRoot(model)
	if root then
		cam.CameraSubject = root
	end
	cam.CameraType = Enum.CameraType.Custom
end

local onWatchedLost: (Model?) -> ()
local watchClone: (Model, number) -> ()

local function refreshBar()
	toggleBtn.Text = spectating and "Spectating [V]" or "Spectate [V]"
	toggleBtn.TextColor3 = spectating and TEXT_ACTIVE or TEXT_MAIN
	local cur = watched
	if not spectating or not cur then
		bar.Visible = false
		return
	end
	bar.Visible = true
	local list = getMatchingClones()
	local pos: number? = table.find(list, cur)
	if pos then
		watchIndex = pos
	end
	local total = math.max(#list, 1)
	local shown = math.clamp(pos or watchIndex, 1, total)
	midLbl.Text = string.format("%s · Tier %d (%d/%d)", getArchetype(cur), getTier(cur), shown, total)
	filterBtn.Text = filterMine and "Mine" or "All Clones"
end

watchClone = function(model: Model, idx: number)
	clearWatchedConns()
	watched = model
	watchIndex = idx
	setCameraToModel(model)
	table.insert(watchedConns, model.AncestryChanged:Connect(function(_, parent)
		if parent == nil and watched == model then
			onWatchedLost(model)
		end
	end))
	table.insert(watchedConns, model:GetAttributeChangedSignal("Tier"):Connect(refreshBar))
	table.insert(watchedConns, model:GetAttributeChangedSignal("Archetype"):Connect(refreshBar))
	table.insert(watchedConns, model:GetAttributeChangedSignal("OwnerUserId"):Connect(refreshBar))
	refreshBar()
end

local function exitSpectate(targetChar: Model?)
	if not spectating then
		return
	end
	spectating = false
	watched = nil
	clearWatchedConns()
	refreshBar()
	restoreCamera(targetChar)
	task.defer(function()
		if not spectating then
			restoreCamera(targetChar)
		end
	end)
end

local function enterSpectate()
	if spectating then
		return
	end
	local list = getMatchingClones()
	if #list == 0 then
		return
	end
	spectating = true
	watchIndex = 1
	watchClone(list[1], 1)
end

onWatchedLost = function(exclude: Model?)
	if not spectating then
		return
	end
	local savedIdx = watchIndex
	watched = nil
	clearWatchedConns()
	local list = getMatchingClones(exclude)
	if #list == 0 then
		exitSpectate()
		return
	end
	local nextIdx = ((math.max(savedIdx, 1) - 1) % #list) + 1
	watchClone(list[nextIdx], nextIdx)
end

local function cycleClone(dir: number)
	if not spectating then
		return
	end
	local list = getMatchingClones()
	if #list == 0 then
		exitSpectate()
		return
	end
	local cur = watched
	local base = watchIndex
	if cur then
		local p = table.find(list, cur)
		if p then
			base = p
		end
	end
	local nextPos = ((base - 1 + dir) % #list) + 1
	watchClone(list[nextPos], nextPos)
end

local function toggleFilter()
	filterMine = not filterMine
	if not spectating then
		refreshBar()
		return
	end
	local list = getMatchingClones()
	if #list == 0 then
		exitSpectate()
		return
	end
	local cur = watched
	local keep: number? = nil
	if cur then
		keep = table.find(list, cur)
	end
	if keep and cur then
		watchClone(cur, keep)
	else
		local nextPos = ((math.max(watchIndex, 1) - 1) % #list) + 1
		watchClone(list[nextPos], nextPos)
	end
end

local function toggleSpectate()
	if spectating then
		exitSpectate()
	else
		enterSpectate()
	end
end

-- === Wire UI ===
toggleBtn.Activated:Connect(toggleSpectate)
prevBtn.Activated:Connect(function()
	cycleClone(-1)
end)
nextBtn.Activated:Connect(function()
	cycleClone(1)
end)
filterBtn.Activated:Connect(toggleFilter)
exitBtn.Activated:Connect(function()
	exitSpectate()
end)

UserInputService.InputBegan:Connect(function(input, gameProcessed)
	if gameProcessed or UserInputService:GetFocusedTextBox() then
		return
	end
	local key = input.KeyCode
	if key == Enum.KeyCode.V then
		toggleSpectate()
	elseif spectating then
		if key == Enum.KeyCode.Left or key == Enum.KeyCode.LeftBracket then
			cycleClone(-1)
		elseif key == Enum.KeyCode.Right or key == Enum.KeyCode.RightBracket then
			cycleClone(1)
		end
	end
end)

plr.CharacterAdded:Connect(function(char)
	if spectating then
		exitSpectate(char)
	end
end)

workspace.ChildRemoved:Connect(function(child)
	if child == clonesFolder then
		if spectating then
			onWatchedLost(nil)
		end
	end
end)

workspace.ChildAdded:Connect(function(child)
	if child.Name == "Clones" then
		clonesFolder = child
	end
end)

RunService.RenderStepped:Connect(function()
	if not spectating then
		return
	end
	local model = watched
	if not model or not isLiveClone(model) or (filterMine and not isMine(model)) then
		onWatchedLost(nil)
		return
	end
	local root = getRoot(model)
	if not root then
		onWatchedLost(nil)
		return
	end
	local cam = workspace.CurrentCamera
	if cam then
		if cam.CameraSubject ~= root then
			cam.CameraSubject = root
		end
		if cam.CameraType ~= Enum.CameraType.Custom then
			cam.CameraType = Enum.CameraType.Custom
		end
	end
end)

refreshBar()
