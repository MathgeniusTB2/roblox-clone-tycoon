--!strict
-- Standalone clone spectate camera: compact button + V hotkey, Mine/All filter,
-- Left/Right or [ / ] cycling, auto-advance on clone loss, clean camera restore.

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

local BAR_W = 524
local BAR_H = 46
local BAR_LEFT = 12
local BAR_TOP = 148
local HUD_RIGHT_COL = 382
local POLL_INTERVAL = 0.05
local BIND_TIMEOUT = 10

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
bar.AnchorPoint = Vector2.new(0, 0)
bar.Position = UDim2.new(0, BAR_LEFT, 0, BAR_TOP)
bar.Size = UDim2.new(0, BAR_W, 0, BAR_H)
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
local barScale = Instance.new("UIScale", bar)
barScale.Scale = 1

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

local noticeLbl = Instance.new("TextLabel")
noticeLbl.Name = "Notice"
noticeLbl.AnchorPoint = Vector2.new(0, 0)
noticeLbl.Position = UDim2.new(0, BAR_LEFT, 0, BAR_TOP + BAR_H + 6)
noticeLbl.Size = UDim2.new(0, 0, 0, 24)
noticeLbl.AutomaticSize = Enum.AutomaticSize.X
noticeLbl.Font = Enum.Font.GothamBold
noticeLbl.TextSize = 12
noticeLbl.Text = ""
noticeLbl.Visible = false
noticeLbl.Parent = gui
styleMuted(noticeLbl, BG, TEXT_MAIN)
local noticePad = Instance.new("UIPadding", noticeLbl)
noticePad.PaddingLeft = UDim.new(0, 10)
noticePad.PaddingRight = UDim.new(0, 10)
noticePad.PaddingTop = UDim.new(0, 4)
noticePad.PaddingBottom = UDim.new(0, 4)

-- === Clone discovery ===
local spectating = false
local preferredMine = true
local fallbackAll = false
local watched: Model? = nil
local watchIndex = 1
local watchedConns: { RBXScriptConnection } = {}
local folderConns: { RBXScriptConnection } = {}
local clonesFolder: Instance? = nil
local noticeSeq = 0
local lastVW = -1
local lastVH = -1
local parkedRoot: BasePart? = nil
local parkedPrevAnchored = false

local refreshBar: () -> ()
local watchClone: (Model, number) -> ()
local onWatchedLost: (Model?) -> ()
local exitSpectate: (Model?) -> ()
local enterSpectate: () -> ()

local function updateLayout(force: boolean?)
	local cam = workspace.CurrentCamera
	local vp = cam and cam.ViewportSize
	local vw = vp and vp.X or 1280
	local vh = vp and vp.Y or 720
	if not force and vw == lastVW and vh == lastVH then
		return
	end
	lastVW = vw
	lastVH = vh
	local avail = math.max(vw - BAR_LEFT - HUD_RIGHT_COL, 160)
	barScale.Scale = math.clamp(avail / BAR_W, 0.5, 1)
end

local function showNotice(text: string)
	noticeSeq += 1
	local seq = noticeSeq
	noticeLbl.Text = text
	noticeLbl.Visible = true
	task.delay(2.0, function()
		if seq == noticeSeq then
			noticeLbl.Visible = false
		end
	end)
end

local function clearFolderConns()
	for _, conn in ipairs(folderConns) do
		conn:Disconnect()
	end
	table.clear(folderConns)
end

local function bindClonesFolder(folder: Instance?)
	if clonesFolder == folder and (folder == nil or #folderConns > 0) then
		return
	end
	clearFolderConns()
	clonesFolder = folder
	if not folder then
		return
	end
	table.insert(folderConns, folder.ChildAdded:Connect(function(_child: Instance)
		if spectating then
			refreshBar()
		end
	end))
	table.insert(folderConns, folder.ChildRemoved:Connect(function(child: Instance)
		if not spectating then
			return
		end
		if child == watched then
			onWatchedLost(watched)
		else
			refreshBar()
		end
	end))
end

local function getClonesFolder(): Instance?
	if clonesFolder then
		if clonesFolder.Parent == workspace then
			return clonesFolder
		end
		clearFolderConns()
		clonesFolder = nil
	end
	local f = workspace:FindFirstChild("Clones")
	if f then
		bindClonesFolder(f)
		return f
	end
	return nil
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
	local suffix = string.match(model.Name, "_(.+)$")
	if type(suffix) == "string" and suffix ~= "" then
		return suffix
	end
	return "Clone"
end

local function getTier(model: Model): number
	local n = tonumber(model:GetAttribute("Tier"))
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

local function effectiveMine(): boolean
	return preferredMine and not fallbackAll
end

local function matchesFilter(model: Model): boolean
	return not effectiveMine() or isMine(model)
end

local function isLiveClone(model: Model): boolean
	local folder = getClonesFolder()
	if not folder or model.Parent ~= folder then
		return false
	end
	return getRoot(model) ~= nil
end

local function collectClones(mineOnly: boolean, exclude: Model?): { Model }
	local folder = getClonesFolder()
	local out: { Model } = {}
	if not folder then
		return out
	end
	for _, child in ipairs(folder:GetChildren()) do
		if child:IsA("Model") and child ~= exclude and isLiveClone(child) then
			if not mineOnly or isMine(child) then
				table.insert(out, child)
			end
		end
	end
	return out
end

local function getMatchingClones(exclude: Model?): { Model }
	return collectClones(effectiveMine(), exclude)
end

-- === Player parking ===
local function parkPlayer()
	if parkedRoot then
		return
	end
	local char = plr.Character
	local root = char and char:FindFirstChild("HumanoidRootPart")
	if root and root:IsA("BasePart") then
		parkedRoot = root
		parkedPrevAnchored = root.Anchored
		root.Anchored = true
	end
end

local function unparkPlayer()
	local root = parkedRoot
	if not root then
		return
	end
	parkedRoot = nil
	if root.Parent then
		root.Anchored = parkedPrevAnchored
	end
end

-- === Camera & restore ===
local camToken = 0
local waitToken = -1
local waitSerial = 0
local waitConn: RBXScriptConnection? = nil

local function disconnectWait()
	waitSerial += 1
	if waitConn then
		waitConn:Disconnect()
		waitConn = nil
	end
end

local function cancelWait()
	disconnectWait()
	waitToken = -1
end

local function applyWatchedCamera(model: Model?)
	if not model then
		return
	end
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

local function applyPlayerCamera(hum: Humanoid, token: number)
	if spectating or token ~= camToken then
		return
	end
	disconnectWait()
	waitToken = -1
	local cam = workspace.CurrentCamera
	if cam then
		cam.CameraSubject = hum
		cam.CameraType = Enum.CameraType.Custom
	end
end

local function startHumanoidWait(token: number, char: Model?)
	disconnectWait()
	waitToken = token
	local serial = waitSerial
	local targetChar: Model? = nil
	local attempts = 0
	local maxAttempts = math.floor(BIND_TIMEOUT / POLL_INTERVAL)

	local function attach(c: Model)
		if targetChar == c then
			return
		end
		targetChar = c
		if waitConn then
			waitConn:Disconnect()
			waitConn = nil
		end
		waitConn = c.ChildAdded:Connect(function(child: Instance)
			if spectating or token ~= camToken or serial ~= waitSerial then
				return
			end
			if child:IsA("Humanoid") then
				applyPlayerCamera(child :: Humanoid, token)
			end
		end)
	end

	local function check(): boolean
		if spectating or token ~= camToken or serial ~= waitSerial or waitToken ~= token then
			return true
		end
		local c = targetChar or plr.Character
		if c and c ~= targetChar then
			attach(c)
		end
		c = targetChar
		if c then
			local hum = c:FindFirstChildOfClass("Humanoid")
			if hum and hum:IsA("Humanoid") then
				applyPlayerCamera(hum, token)
				return true
			end
		end
		return false
	end

	local function poll()
		if check() then
			return
		end
		attempts += 1
		if attempts >= maxAttempts then
			if waitToken == token then
				waitToken = -1
			end
			return
		end
		task.delay(POLL_INTERVAL, poll)
	end

	if char then
		attach(char)
	end
	if check() then
		return
	end
	task.delay(POLL_INTERVAL, poll)
end

local function beginRestore(targetChar: Model?, token: number)
	if spectating or token ~= camToken then
		return
	end
	local cam = workspace.CurrentCamera
	if cam then
		cam.CameraType = Enum.CameraType.Custom
	end
	local char = targetChar or plr.Character
	if char then
		local hum = char:FindFirstChildOfClass("Humanoid")
		if hum and hum:IsA("Humanoid") then
			disconnectWait()
			waitToken = -1
			if cam then
				cam.CameraSubject = hum
			end
			return
		end
	end
	startHumanoidWait(token, char)
end

local function clearWatchedConns()
	for _, conn in ipairs(watchedConns) do
		conn:Disconnect()
	end
	table.clear(watchedConns)
end

refreshBar = function()
	toggleBtn.Text = spectating and "Exit Spectate [V]" or "Spectate [V]"
	toggleBtn.TextColor3 = spectating and TEXT_ACTIVE or TEXT_MAIN
	local cur = watched
	if not spectating or not cur then
		bar.Visible = false
		return
	end
	bar.Visible = true
	local list = getMatchingClones()
	local pos = table.find(list, cur)
	if pos then
		watchIndex = pos
	end
	local total = math.max(#list, 1)
	local shown = math.clamp(pos or watchIndex, 1, total)
	midLbl.Text = string.format("%s · Tier %d (%d/%d)", getArchetype(cur), getTier(cur), shown, total)
	filterBtn.Text = effectiveMine() and "Mine" or "All Clones"
end

watchClone = function(model: Model, idx: number)
	clearWatchedConns()
	watched = model
	watchIndex = idx
	applyWatchedCamera(model)
	table.insert(watchedConns, model.AncestryChanged:Connect(function(_, parent: Instance?)
		if watched == model and parent ~= clonesFolder then
			onWatchedLost(model)
		end
	end))
	table.insert(watchedConns, model.Destroying:Connect(function()
		if watched == model then
			onWatchedLost(model)
		end
	end))
	table.insert(watchedConns, model:GetAttributeChangedSignal("Tier"):Connect(refreshBar))
	table.insert(watchedConns, model:GetAttributeChangedSignal("Archetype"):Connect(refreshBar))
	table.insert(watchedConns, model:GetAttributeChangedSignal("OwnerUserId"):Connect(function()
		if not spectating or watched ~= model then
			return
		end
		if not isLiveClone(model) or not matchesFilter(model) then
			onWatchedLost(model)
		else
			refreshBar()
		end
	end))
	refreshBar()
end

exitSpectate = function(targetChar: Model?)
	if not spectating then
		return
	end
	spectating = false
	watched = nil
	fallbackAll = false
	clearWatchedConns()
	refreshBar()
	camToken += 1
	local token = camToken
	cancelWait()
	task.defer(function()
		if spectating or token ~= camToken then
			return
		end
		unparkPlayer()
		beginRestore(targetChar, token)
	end)
end

onWatchedLost = function(lost: Model?)
	if not spectating then
		return
	end
	if lost and watched ~= lost then
		refreshBar()
		return
	end
	local savedIdx = watchIndex
	watched = nil
	clearWatchedConns()
	local list = getMatchingClones(lost)
	if #list == 0 then
		exitSpectate()
		return
	end
	local nextIdx = ((math.max(savedIdx, 1) - 1) % #list) + 1
	watchClone(list[nextIdx], nextIdx)
end

enterSpectate = function()
	if spectating then
		return
	end
	fallbackAll = false
	local list: { Model }
	if preferredMine then
		list = collectClones(true, nil)
		if #list == 0 then
			local all = collectClones(false, nil)
			if #all == 0 then
				showNotice("No live clones to spectate")
				return
			end
			fallbackAll = true
			list = all
			showNotice("Showing All Clones (no live clones of yours)")
		end
	else
		list = collectClones(false, nil)
		if #list == 0 then
			showNotice("No live clones to spectate")
			return
		end
	end
	camToken += 1
	cancelWait()
	spectating = true
	parkPlayer()
	updateLayout(true)
	watchIndex = 1
	watchClone(list[1], 1)
	local token = camToken
	task.defer(function()
		if spectating and token == camToken and watched then
			applyWatchedCamera(watched)
		end
	end)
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
	local base = watchIndex
	local cur = watched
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
	if effectiveMine() then
		preferredMine = false
		fallbackAll = false
	else
		preferredMine = true
		fallbackAll = false
	end
	if not spectating then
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

plr.CharacterAdded:Connect(function(char: Model)
	if spectating then
		exitSpectate(char)
		return
	end
	if waitToken ~= -1 and waitToken == camToken then
		beginRestore(char, waitToken)
	end
end)

workspace.ChildRemoved:Connect(function(child: Instance)
	if child == clonesFolder then
		clearFolderConns()
		clonesFolder = nil
		if spectating then
			onWatchedLost(watched)
		end
	end
end)

workspace.ChildAdded:Connect(function(child: Instance)
	if child.Name == "Clones" and child:IsA("Folder") then
		bindClonesFolder(child)
	end
end)

RunService.RenderStepped:Connect(function()
	updateLayout()
	if not spectating then
		return
	end
	local model = watched
	if not model or not isLiveClone(model) or not matchesFilter(model) then
		onWatchedLost(model)
		return
	end
	local root = getRoot(model)
	if not root then
		onWatchedLost(model)
		return
	end
	applyWatchedCamera(model)
end)

bindClonesFolder(workspace:FindFirstChild("Clones"))
updateLayout(true)
refreshBar()
