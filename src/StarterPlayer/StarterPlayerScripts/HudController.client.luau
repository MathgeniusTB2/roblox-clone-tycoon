--!strict
-- Apex Clone Tycoon v2: Brass-Slate HUD + 10-Min World Rotation Timer + Unbanked Streak +
--   Toggleable Progression / Relics / Astrolabe Ascension Drawer (TAB or button)!

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local GameConfig = require(ReplicatedStorage.Shared.GameConfig)

local plr = Players.LocalPlayer
local remotes = ReplicatedStorage:WaitForChild("Remotes")
local RareAlertRE = remotes:WaitForChild("RareAlert")
local ClaimPopRE = remotes:WaitForChild("ClaimPop")
local StateSyncRE = remotes:WaitForChild("StateSync")
local EventSyncRE = remotes:WaitForChild("EventSync")
local QuestSyncRE = remotes:WaitForChild("QuestSync")
local RecallToBaseRE = remotes:WaitForChild("RecallToBase")
local SetChamberSpecRE = remotes:WaitForChild("SetChamberSpec")
local EquipRelicRE = remotes:WaitForChild("EquipRelic")
local AscendNowRE = remotes:WaitForChild("AscendNow")
local BuyPerkRE = remotes:WaitForChild("BuyConstellationPerk")

local gui = Instance.new("ScreenGui", plr:WaitForChild("PlayerGui"))
gui.Name = "ApexTycoonHUD"; gui.ResetOnSpawn = false
gui.IgnoreGuiInset = false
pcall(function() gui.ScreenInsets = Enum.ScreenInsets.CoreUISafeInsets end)

local BRASS = Color3.fromRGB(224, 184, 98)
local CREAM = Color3.fromRGB(248, 244, 232)

local function styleBox(f, strokeCol, padX, padY, transp)
	f.BackgroundColor3 = Color3.fromRGB(16, 22, 34)
	f.BackgroundTransparency = transp or 0.12
	f.BorderSizePixel = 0
	Instance.new("UICorner", f).CornerRadius = UDim.new(0, 8)
	local s = Instance.new("UIStroke", f)
	s.Color = strokeCol or BRASS; s.Thickness = 1.6; s.Transparency = 0.08
	local pad = Instance.new("UIPadding", f)
	pad.PaddingLeft = UDim.new(0, padX or 14); pad.PaddingRight = UDim.new(0, padX or 14)
	pad.PaddingTop = UDim.new(0, padY or 5); pad.PaddingBottom = UDim.new(0, padY or 5)
	return s
end

local function fmtNum(n)
	if n >= 1e6 then return string.format("%.1fM", n / 1e6) end
	if n >= 1e3 then return string.format("%.1fK", n / 1e3):gsub("%.0K", "K") end
	return tostring(math.floor(n))
end

local function fmtTime(sec)
	sec = math.max(0, math.floor(sec))
	return string.format("%d:%02d", math.floor(sec / 60), sec % 60)
end

-- Top-left Currency Pill (clear Cash & Gems labels!)
local curBadge = Instance.new("TextLabel", gui)
curBadge.Position = UDim2.new(0, 18, 0, 14)
curBadge.Size = UDim2.new(0, 0, 0, 42)
curBadge.AutomaticSize = Enum.AutomaticSize.X
curBadge.RichText = true
curBadge.Font = Enum.Font.GothamBlack; curBadge.TextSize = 20
curBadge.TextColor3 = CREAM
curBadge.Text = '<font color="#62F2A8">$0</font>  ·  <font color="#FFD86B">◆ 0 Gems</font>'
styleBox(curBadge, BRASS, 18, 5, 0.05)

-- Top-right Progress/Relics/Ascension Drawer toggle button (distinct clickable brass button affordance!)
local progBtn = Instance.new("TextButton", gui)
progBtn.AnchorPoint = Vector2.new(1, 0)
progBtn.Position = UDim2.new(1, -18, 0, 14)
progBtn.Size = UDim2.new(0, 0, 0, 38)
progBtn.AutomaticSize = Enum.AutomaticSize.X
progBtn.Font = Enum.Font.GothamBlack; progBtn.TextSize = 13
progBtn.TextColor3 = Color3.fromRGB(255, 232, 142)
progBtn.Text = "★ RELICS & ASCEND  [TAB]"
styleBox(progBtn, Color3.fromRGB(246, 206, 98), 16, 5, 0.05)
progBtn.BackgroundColor3 = Color3.fromRGB(36, 30, 18)

-- Top-center World Rotation + Event + Surge pills (concise, high-contrast opaque slate!)
local worldLbl = Instance.new("TextLabel", gui)
worldLbl.AnchorPoint = Vector2.new(0.5, 0)
worldLbl.Position = UDim2.new(0.5, 0, 0, 12)
worldLbl.Size = UDim2.new(0, 0, 0, 32)
worldLbl.AutomaticSize = Enum.AutomaticSize.X
worldLbl.RichText = true
worldLbl.Font = Enum.Font.GothamBlack; worldLbl.TextSize = 14
worldLbl.TextColor3 = CREAM
worldLbl.Text = "Charting Skies  ·  10:00"
styleBox(worldLbl, BRASS, 18, 4, 0.04)

local eventLbl = Instance.new("TextLabel", gui)
eventLbl.AnchorPoint = Vector2.new(0.5, 0)
eventLbl.Position = UDim2.new(0.5, 0, 0, 49)
eventLbl.Size = UDim2.new(0, 0, 0, 26)
eventLbl.AutomaticSize = Enum.AutomaticSize.X
eventLbl.Font = Enum.Font.GothamBold; eventLbl.TextSize = 13
eventLbl.TextColor3 = Color3.fromRGB(244, 224, 148)
eventLbl.Text = "Clear Skies"
local eventStroke = styleBox(eventLbl, BRASS, 16, 3, 0.05)

local surgeLbl = Instance.new("TextLabel", gui)
surgeLbl.AnchorPoint = Vector2.new(0.5, 0)
surgeLbl.Position = UDim2.new(0.5, 0, 0, 80)
surgeLbl.Size = UDim2.new(0, 0, 0, 26)
surgeLbl.AutomaticSize = Enum.AutomaticSize.X
surgeLbl.Font = Enum.Font.GothamBold; surgeLbl.TextSize = 13
surgeLbl.TextColor3 = Color3.fromRGB(255, 198, 108)
surgeLbl.Visible = false
styleBox(surgeLbl, Color3.fromRGB(242, 152, 62), 14, 3, 0.10)

local alertLbl = Instance.new("TextLabel", gui)
alertLbl.AnchorPoint = Vector2.new(0.5, 0)
alertLbl.Position = UDim2.new(0.5, 0, 0, 112)
alertLbl.Size = UDim2.new(0, 0, 0, 28)
alertLbl.AutomaticSize = Enum.AutomaticSize.X
alertLbl.Font = Enum.Font.GothamBlack; alertLbl.TextSize = 14
alertLbl.TextColor3 = Color3.fromRGB(255, 224, 118)
alertLbl.Visible = false
styleBox(alertLbl, BRASS, 14, 4, 0.08)

-- Brass-framed OBJECTIVES card (bottom-right)
local questFrame = Instance.new("Frame", gui)
questFrame.AnchorPoint = Vector2.new(1, 1)
questFrame.Position = UDim2.new(1, -18, 1, -20)
questFrame.Size = UDim2.new(0, 356, 0, 142)
styleBox(questFrame, BRASS, 14, 10, 0.12)

local qTitle = Instance.new("TextLabel", questFrame)
qTitle.Position = UDim2.new(0, 0, 0, 0); qTitle.Size = UDim2.new(1, 0, 0, 20)
qTitle.BackgroundTransparency = 1; qTitle.Font = Enum.Font.GothamBlack; qTitle.TextSize = 14
qTitle.TextXAlignment = Enum.TextXAlignment.Left; qTitle.TextColor3 = Color3.fromRGB(244, 214, 126)
qTitle.Text = "OBJECTIVES"

local qRows = {}
for i = 1, 3 do
	local row = Instance.new("Frame", questFrame)
	row.BackgroundTransparency = 1
	row.Position = UDim2.new(0, 0, 0, 25 + (i - 1) * 33)
	row.Size = UDim2.new(1, 0, 0, 28)
	local ql = Instance.new("TextLabel", row)
	ql.Size = UDim2.new(1, 0, 0, 18)
	ql.BackgroundTransparency = 1; ql.Font = Enum.Font.GothamBold; ql.TextSize = 13
	ql.TextTruncate = Enum.TextTruncate.AtEnd
	ql.TextXAlignment = Enum.TextXAlignment.Left; ql.TextColor3 = CREAM
	ql.Text = "..."
	local barBg = Instance.new("Frame", row)
	barBg.Position = UDim2.new(0, 0, 0, 20); barBg.Size = UDim2.new(1, 0, 0, 7)
	barBg.BackgroundColor3 = Color3.fromRGB(72, 86, 114); barBg.BorderSizePixel = 0
	Instance.new("UICorner", barBg).CornerRadius = UDim.new(1, 0)
	local barFill = Instance.new("Frame", barBg)
	barFill.Size = UDim2.new(0, 0, 1, 0)
	barFill.BackgroundColor3 = Color3.fromRGB(238, 198, 92); barFill.BorderSizePixel = 0
	Instance.new("UICorner", barFill).CornerRadius = UDim.new(1, 0)
	qRows[i] = { lbl = ql, fill = barFill }
end

-- === Compact Toggleable Progression / Relics / Ascension Drawer ===
local drawer = Instance.new("Frame", gui)
drawer.AnchorPoint = Vector2.new(1, 0)
drawer.Position = UDim2.new(1, -18, 0, 58)
drawer.Size = UDim2.new(0, 356, 0, 420)
drawer.Visible = false
styleBox(drawer, BRASS, 14, 12, 0.06)

local dHeader = Instance.new("TextLabel", drawer)
dHeader.Size = UDim2.new(1, 0, 0, 22); dHeader.BackgroundTransparency = 1
dHeader.Font = Enum.Font.GothamBlack; dHeader.TextSize = 15; dHeader.TextXAlignment = Enum.TextXAlignment.Left
dHeader.TextColor3 = Color3.fromRGB(248, 222, 128); dHeader.Text = "EXPEDITION & ASTROLABE"

local dStats = Instance.new("TextLabel", drawer)
dStats.Position = UDim2.new(0, 0, 0, 24); dStats.Size = UDim2.new(1, 0, 0, 34)
dStats.BackgroundTransparency = 1; dStats.Font = Enum.Font.GothamBold; dStats.TextSize = 12
dStats.TextWrapped = true; dStats.TextXAlignment = Enum.TextXAlignment.Left; dStats.TextColor3 = CREAM
dStats.Text = "Discovered: 0/38 rooms  ·  Tech: 0/" .. #GameConfig.BASE_PADS .. "\nAstral Shards: 0 (Global x1.0)"

local dRelicHdr = Instance.new("TextLabel", drawer)
dRelicHdr.Position = UDim2.new(0, 0, 0, 64); dRelicHdr.Size = UDim2.new(1, 0, 0, 18)
dRelicHdr.BackgroundTransparency = 1; dRelicHdr.Font = Enum.Font.GothamBlack; dRelicHdr.TextSize = 12
dRelicHdr.TextXAlignment = Enum.TextXAlignment.Left; dRelicHdr.TextColor3 = BRASS
dRelicHdr.Text = "RELICS (Click owned to equip/unequip)"

local relicBtns = {}
for i, r in ipairs(GameConfig.RELICS) do
	local row = math.floor((i - 1) / 2)
	local col = (i - 1) % 2
	local b = Instance.new("TextButton", drawer)
	b.Position = UDim2.new(col * 0.51, 0, 0, 86 + row * 40)
	b.Size = UDim2.new(0.49, 0, 0, 34)
	b.Font = Enum.Font.GothamBold; b.TextSize = 11; b.TextWrapped = true
	b.BackgroundColor3 = Color3.fromRGB(28, 34, 48); b.TextColor3 = Color3.fromRGB(140, 152, 174)
	b.BorderSizePixel = 0
	Instance.new("UICorner", b).CornerRadius = UDim.new(0, 6)
	local st = Instance.new("UIStroke", b); st.Color = r.color; st.Thickness = 1.1; st.Transparency = 0.65
	b.Text = r.name .. "\n(Locked)"
	b.Activated:Connect(function() EquipRelicRE:FireServer(r.id) end)
	relicBtns[r.id] = { btn = b, stroke = st, def = r }
end

local ascendBtn = Instance.new("TextButton", drawer)
ascendBtn.Position = UDim2.new(0, 0, 0, 214); ascendBtn.Size = UDim2.new(1, 0, 0, 36)
ascendBtn.Font = Enum.Font.GothamBlack; ascendBtn.TextSize = 13
ascendBtn.BackgroundColor3 = Color3.fromRGB(64, 48, 22); ascendBtn.TextColor3 = Color3.fromRGB(255, 224, 118)
ascendBtn.BorderSizePixel = 0
Instance.new("UICorner", ascendBtn).CornerRadius = UDim.new(0, 7)
local ascStroke = Instance.new("UIStroke", ascendBtn); ascStroke.Color = BRASS; ascStroke.Thickness = 1.5
ascendBtn.Text = "ASCEND AT $100K LIFETIME CASH"
ascendBtn.Activated:Connect(function() AscendNowRE:FireServer() end)

local dPerkHdr = Instance.new("TextLabel", drawer)
dPerkHdr.Position = UDim2.new(0, 0, 0, 258); dPerkHdr.Size = UDim2.new(1, 0, 0, 18)
dPerkHdr.BackgroundTransparency = 1; dPerkHdr.Font = Enum.Font.GothamBlack; dPerkHdr.TextSize = 12
dPerkHdr.TextXAlignment = Enum.TextXAlignment.Left; dPerkHdr.TextColor3 = BRASS
dPerkHdr.Text = "CONSTELLATION PERKS (Astral Shards)"

local perkBtns = {}
for i, pk in ipairs(GameConfig.CONSTELLATION_PERKS) do
	local b = Instance.new("TextButton", drawer)
	b.Position = UDim2.new(0, 0, 0, 280 + (i - 1) * 30)
	b.Size = UDim2.new(1, 0, 0, 26)
	b.Font = Enum.Font.GothamBold; b.TextSize = 11; b.TextXAlignment = Enum.TextXAlignment.Left
	b.BackgroundColor3 = Color3.fromRGB(24, 30, 44); b.TextColor3 = CREAM
	b.BorderSizePixel = 0
	Instance.new("UICorner", b).CornerRadius = UDim.new(0, 5)
	local p = Instance.new("UIPadding", b); p.PaddingLeft = UDim.new(0, 8)
	local st = Instance.new("UIStroke", b); st.Color = pk.color; st.Thickness = 1.0; st.Transparency = 0.55
	b.Text = string.format("%s (%d★) · %s", pk.name, pk.cost, pk.desc)
	b.Activated:Connect(function() BuyPerkRE:FireServer(pk.id) end)
	perkBtns[pk.id] = { btn = b, stroke = st, def = pk }
end

local function toggleDrawer() drawer.Visible = not drawer.Visible end
progBtn.Activated:Connect(toggleDrawer)
UserInputService.InputBegan:Connect(function(inp, gpe)
	if not gpe and inp.KeyCode == Enum.KeyCode.Tab then toggleDrawer() end
end)

-- Center Grapple reticle dot
local reticle = Instance.new("Frame", gui)
reticle.AnchorPoint = Vector2.new(0.5, 0.5); reticle.Position = UDim2.fromScale(0.5, 0.5)
reticle.Size = UDim2.new(0, 8, 0, 8); reticle.BackgroundColor3 = Color3.fromRGB(255, 132, 78)
reticle.Visible = false
Instance.new("UICorner", reticle).CornerRadius = UDim.new(1, 0)

-- Bottom-left Recall, Spec, & Status pills
local recallBtn = Instance.new("TextButton", gui)
recallBtn.AnchorPoint = Vector2.new(0, 1); recallBtn.Position = UDim2.new(0, 20, 1, -64)
recallBtn.Size = UDim2.new(0, 0, 0, 26); recallBtn.AutomaticSize = Enum.AutomaticSize.X
recallBtn.Font = Enum.Font.GothamBold; recallBtn.TextSize = 12
recallBtn.TextColor3 = Color3.fromRGB(244, 212, 118); recallBtn.Text = "RECALL & BANK (B)"
styleBox(recallBtn, Color3.fromRGB(212, 176, 92), 12, 3)
recallBtn.Visible = false
recallBtn.Activated:Connect(function() RecallToBaseRE:FireServer() end)

local SPECS = {
	{ id = "balanced",  label = "Clones: Balanced",   col = Color3.fromRGB(224, 230, 240) },
	{ id = "harvester", label = "Clones: Harvester",  col = Color3.fromRGB(132, 232, 168) },
	{ id = "sprinter",  label = "Clones: Sprinter",   col = Color3.fromRGB(122, 224, 242) },
	{ id = "hunter",    label = "Clones: Sky Hunter", col = Color3.fromRGB(248, 162,  98) },
}
local specIdx = 1
local specBtn = Instance.new("TextButton", gui)
specBtn.AnchorPoint = Vector2.new(0, 1); specBtn.Position = UDim2.new(0, 20, 1, -96)
specBtn.Size = UDim2.new(0, 0, 0, 26); specBtn.AutomaticSize = Enum.AutomaticSize.X
specBtn.Font = Enum.Font.GothamBold; specBtn.TextSize = 12
specBtn.TextColor3 = SPECS[1].col; specBtn.Text = SPECS[1].label
styleBox(specBtn, Color3.fromRGB(152, 166, 192), 12, 3)
specBtn.Visible = false
specBtn.Activated:Connect(function()
	specIdx = (specIdx % #SPECS) + 1
	local sp = SPECS[specIdx]
	specBtn.Text = sp.label; specBtn.TextColor3 = sp.col
	SetChamberSpecRE:FireServer(sp.id)
end)

local popLbl = Instance.new("TextLabel", gui)
popLbl.AnchorPoint = Vector2.new(0.5, 1)
popLbl.Position = UDim2.new(0.5, 0, 1, -98); popLbl.Size = UDim2.new(0, 0, 0, 26)
popLbl.AutomaticSize = Enum.AutomaticSize.X
popLbl.BackgroundTransparency = 1; popLbl.Font = Enum.Font.GothamBlack; popLbl.TextSize = 15
popLbl.TextStrokeTransparency = 0.45; popLbl.Text = ""
local popToken = 0

local flowLbl = Instance.new("TextLabel", gui)
flowLbl.AnchorPoint = Vector2.new(0.5, 1)
flowLbl.Position = UDim2.new(0.5, 0, 1, -58); flowLbl.Size = UDim2.new(0, 0, 0, 26)
flowLbl.AutomaticSize = Enum.AutomaticSize.X
flowLbl.Font = Enum.Font.GothamBlack; flowLbl.TextSize = 13
flowLbl.TextColor3 = Color3.fromRGB(255, 224, 118)
flowLbl.Visible = false
styleBox(flowLbl, Color3.fromRGB(242, 152, 62), 12, 3)

local infoLbl = Instance.new("TextLabel", gui)
infoLbl.AnchorPoint = Vector2.new(0, 1)
infoLbl.Position = UDim2.new(0, 20, 1, -20); infoLbl.Size = UDim2.new(0, 0, 0, 38)
infoLbl.AutomaticSize = Enum.AutomaticSize.X
infoLbl.Font = Enum.Font.GothamBold; infoLbl.TextSize = 14
infoLbl.TextColor3 = CREAM
infoLbl.Text = "Clear rooms, earn movement gear"
styleBox(infoLbl, BRASS, 18, 6, 0.05)

local kitLbl = Instance.new("TextLabel", gui)
kitLbl.AnchorPoint = Vector2.new(1, 1)
kitLbl.Position = UDim2.new(1, -18, 1, -170); kitLbl.Size = UDim2.new(0, 0, 0, 32)
kitLbl.AutomaticSize = Enum.AutomaticSize.X
kitLbl.Font = Enum.Font.GothamBold; kitLbl.TextSize = 13
kitLbl.TextColor3 = Color3.fromRGB(246, 224, 152)
kitLbl.Text = "Manual Bonus x1.80"
kitLbl.Visible = false
styleBox(kitLbl, BRASS, 14, 4, 0.14)

local lastSync = {}
local clearedRooms = {}
local lastClearedVer = -1

local function updateClearPadVisual(pad)
	if not pad or not pad:IsA("BasePart") or not pad.Name:match("^ClearPad_") then return end
	local roomId = pad:GetAttribute("RoomId")
	local baseCash = pad:GetAttribute("BaseCash")
	local baseGems = pad:GetAttribute("BaseGems") or 0
	local padTier = pad:GetAttribute("Tier") or 1
	if not roomId or not baseCash then return end
	local cleared = clearedRooms[roomId] == true
	pad.Color = cleared and Color3.fromRGB(82, 238, 148) or Color3.fromRGB(255, 212, 82)
	local bb = pad:FindFirstChildWhichIsA("BillboardGui")
	local bg = bb and bb:FindFirstChildOfClass("Frame")
	local tl = bg and bg:FindFirstChildOfClass("TextLabel")
	if tl then
		local sCMin = lastSync.stormCashMin or 1
		local sCMax = lastSync.stormCashMax or 5
		local sGMin = lastSync.stormGemMin or 1
		local sGMax = lastSync.stormGemMax or 5
		local pStormC = (padTier >= sCMin and padTier <= sCMax) and (lastSync.stormCashMult or 1.0) or 1.0
		local pStormG = (padTier >= sGMin and padTier <= sGMax) and (lastSync.stormGemMult or 1.0) or 1.0
		local comboM = lastSync.comboMult or 1.0
		local modG = lastSync.modGem or 1.0
		local gemRef = lastSync.gemRefiner or 0
		local relGem = lastSync.relicGemAdd or 0
		local hasGold = lastSync.hasGolden == true
		local gemFrac = lastSync.gemFrac or 0
		local estGems = math.floor(gemFrac + baseGems * (cleared and 1.0 or 1.5) * (1.0 + gemRef + relGem) * modG * pStormG * (hasGold and 1.5 or 1.0) + ((not cleared and hasGold) and 1.0 or 0.0) + 1e-6)
		local gemTag = (estGems > 0) and (" +" .. estGems .. "◆") or ""
		if cleared then
			local estCash = math.floor(baseCash * comboM * pStormC)
			tl.Text = "CLEARED ✓  $" .. fmtNum(estCash) .. gemTag
			tl.TextColor3 = Color3.fromRGB(118, 248, 174)
		else
			local surveyM = lastSync.surveyLens and 1.5 or 1.0
			local expM = lastSync.exploreMult or 1.0
			local estCash = math.floor(baseCash * comboM * pStormC * (GameConfig.ECONOMY.FIRST_CLEAR_MULT or 2.2) * surveyM * expM)
			tl.Text = "1ST CLEAR  $" .. fmtNum(estCash) .. gemTag
			tl.TextColor3 = Color3.fromRGB(255, 232, 118)
		end
	end
end

local function refreshAllClearPads()
	local cw = workspace:FindFirstChild("CloneWorld")
	local at = cw and cw:FindFirstChild("ActiveTower")
	local props = at and at:FindFirstChild("InteractiveProps")
	if not props then return end
	for _, ch in ipairs(props:GetChildren()) do
		if ch.Name:match("^ClearPad_") then updateClearPadVisual(ch) end
	end
end

task.spawn(function()
	local cw = workspace:WaitForChild("CloneWorld")
	local function hookPad(obj)
		if obj:IsA("BasePart") and obj.Name:match("^ClearPad_") then
			updateClearPadVisual(obj)
			obj:GetAttributeChangedSignal("BaseCash"):Connect(function() updateClearPadVisual(obj) end)
			obj:GetAttributeChangedSignal("RoomId"):Connect(function() updateClearPadVisual(obj) end)
			obj.ChildAdded:Connect(function() task.defer(function() updateClearPadVisual(obj) end) end)
		end
	end
	cw.DescendantAdded:Connect(hookPad)
	for _, obj in ipairs(cw:GetDescendants()) do hookPad(obj) end
end)

RunService.RenderStepped:Connect(function()
	local cds = _G.AbilityCDs
	if cds then
		reticle.Visible = (cds.hasGrapple == true)
		reticle.BackgroundTransparency = (cds.grappleReady == true) and 0.0 or 0.68
	end
	local fs = lastSync.flowStacks or 0
	local streak = lastSync.streakMult or 1.0
	if streak >= 1.15 then
		flowLbl.Visible = true
		flowLbl.Text = string.format("STREAK x%.2f  ·  BANK @ HUB (B)", streak)
	elseif fs > 0 then
		flowLbl.Visible = true
		flowLbl.Text = string.format("FLOW x%d (+%d%%)", fs, fs * 10)
	else
		flowLbl.Visible = false
	end
	local nowT = os.clock()
	if nowT - (lastSync._kitT or 0) >= 0.1 then
		lastSync._kitT = nowT
		local keys = {}
		if lastSync.hasDash then
			local r = cds and cds.dashRem or 0
			table.insert(keys, r > 0.05 and string.format("Q %.1fs", r) or "Q Dash")
		end
		if lastSync.hasLeap then
			local r = cds and cds.leapRem or 0
			table.insert(keys, r > 0.05 and string.format("E %.1fs", r) or "E Leap")
		end
		if lastSync.hasGrapple then table.insert(keys, "R Grapple") end
		local showKit = ((lastSync.cash or 0) > 0) or (lastSync.hasDash == true) or (lastSync.hasLeap == true) or (lastSync.hasGrapple == true)
		kitLbl.Visible = showKit
		local kStr = #keys > 0 and ("  ·  " .. table.concat(keys, " · ")) or ""
		kitLbl.Text = string.format("Active Mult x%.2f%s", lastSync.comboMult or 1.0, kStr)
	end
end)

EventSyncRE.OnClientEvent:Connect(function(ev)
	if ev.worldName then
		local tCol = (ev.swapRem and ev.swapRem <= 30) and "#FF8A65" or "#FFD86B"
		worldLbl.Text = string.format('%s  ·  <font color="%s">%s</font>', ev.worldName, tCol, fmtTime(ev.swapRem or 0))
	end
	local bParts = { ev.stormLabel or "Clear Skies" }
	if ev.beaconT3 then table.insert(bParts, "T3:" .. ev.beaconT3) end
	if ev.beaconT5 then table.insert(bParts, "T5:" .. ev.beaconT5) end
	local lbl = table.concat(bParts, "  ·  ")
	eventLbl.Text = lbl
	if lbl:find("Gems") then
		eventLbl.TextColor3 = Color3.fromRGB(255, 224, 112); eventStroke.Color = Color3.fromRGB(242, 198, 78)
	elseif lbl:find("Cash") then
		eventLbl.TextColor3 = Color3.fromRGB(122, 246, 178); eventStroke.Color = Color3.fromRGB(92, 222, 152)
	elseif lbl:find("Gravity") then
		eventLbl.TextColor3 = Color3.fromRGB(198, 168, 255); eventStroke.Color = Color3.fromRGB(162, 128, 238)
	elseif lbl:find("Tailwind") then
		eventLbl.TextColor3 = Color3.fromRGB(118, 232, 255); eventStroke.Color = Color3.fromRGB(78, 206, 238)
	else
		eventLbl.TextColor3 = CREAM; eventStroke.Color = BRASS
	end
	if ev.surgeText and ev.surgeText ~= "" then
		local distStr = ""
		local hrp = plr.Character and plr.Character:FindFirstChild("HumanoidRootPart")
		local cam = workspace.CurrentCamera
		if typeof(ev.surgePos) == "Vector3" and hrp and cam then
			local diff = ev.surgePos - hrp.Position
			local arrow = "▲"
			local flatD = Vector3.new(diff.X, 0, diff.Z)
			if flatD.Magnitude > 4 then
				local fwd = Vector3.new(cam.CFrame.LookVector.X, 0, cam.CFrame.LookVector.Z)
				local right = Vector3.new(cam.CFrame.RightVector.X, 0, cam.CFrame.RightVector.Z)
				if fwd.Magnitude > 0.01 and right.Magnitude > 0.01 then
					local fDot = fwd.Unit:Dot(flatD.Unit)
					local rDot = right.Unit:Dot(flatD.Unit)
					arrow = (fDot >= 0.6) and "▲" or ((fDot <= -0.6) and "▼" or ((rDot > 0) and "►" or "◄"))
				end
			end
			distStr = string.format(" · %s %dm", arrow, math.floor(diff.Magnitude / 3.57))
		end
		surgeLbl.Text = ev.surgeText .. distStr
		surgeLbl.Visible = true
	else
		surgeLbl.Visible = false
	end
end)

QuestSyncRE.OnClientEvent:Connect(function(list)
	for i = 1, 3 do
		local q = list[i]
		local row = qRows[i]
		if q then
			local reward = "+$" .. fmtNum(q.cash) .. (q.gems > 0 and (" +" .. q.gems .. "◆") or "")
			row.lbl.Text = string.format("%s  (%d/%d)  %s", q.label, q.prog, q.goal, reward)
			local frac = math.clamp((q.prog or 0) / math.max(1, q.goal or 1), 0, 1)
			row.fill.Size = UDim2.new(frac, 0, 1, 0)
		else
			row.lbl.Text = "-"
			row.fill.Size = UDim2.new(0, 0, 1, 0)
		end
	end
end)

local alertToken = 0
RareAlertRE.OnClientEvent:Connect(function(msg, col)
	alertToken += 1
	local myTok = alertToken
	alertLbl.Text = msg; alertLbl.TextColor3 = col; alertLbl.Visible = true
	task.delay(5.5, function() if alertToken == myTok then alertLbl.Visible = false end end)
end)

ClaimPopRE.OnClientEvent:Connect(function(label, cash, gems, col)
	popToken += 1
	local myTok = popToken
	local tail = (cash > 0 or gems > 0) and ("  +$" .. fmtNum(cash) .. (gems > 0 and (" +" .. gems .. "◆") or "")) or ""
	popLbl.Text = label .. tail; popLbl.TextColor3 = col
	task.delay(2.2, function() if popToken == myTok then popLbl.Text = "" end end)
end)

StateSyncRE.OnClientEvent:Connect(function(st)
	lastSync = st
	if (st.clearedVersion or 0) ~= lastClearedVer then
		lastClearedVer = st.clearedVersion or 0
		clearedRooms = {}
		for _, rid in ipairs(st.clearedRooms or {}) do clearedRooms[rid] = true end
	end
	refreshAllClearPads()
	curBadge.Text = string.format('<font color="#62F2A8">$%s</font>  ·  <font color="#FFD86B">◆ %s Gems</font>', fmtNum(st.cash or 0), fmtNum(st.gems or 0))
	local pend = st.pendingShards or 0
	progBtn.Text = (pend > 0) and string.format("★ RELICS & ASCEND (+%d★)  [TAB]", pend) or "★ RELICS & ASCEND  [TAB]"
	local hasClones = (st.chamberMax or 0) > 0
	specBtn.Visible = hasClones
	recallBtn.Visible = hasClones or st.hasDash or st.hasLeap or st.hasGrapple or ((st.streakMult or 1) >= 1.15)
	local pClr = st.playerCleared or 0
	local totalB = st.totalBlocks or 33
	local affCount = st.affordablePads or 0
	local goalStr = ""
	if affCount > 0 then
		goalStr = string.format("  ·  Hub: %d ready!", affCount)
	elseif st.nextUpgrade then
		local nu = st.nextUpgrade
		local leftStr = (nu.currency == "Gems") and (fmtNum(nu.remaining) .. "◆") or ("$" .. fmtNum(nu.remaining))
		goalStr = string.format("  ·  Next: %s (%s left)", nu.label, leftStr)
	end
	infoLbl.Text = hasClones
		and string.format("Clones (%s): %d/%d  ·  You: %d/%d  ·  All: %d/%d%s", st.chamberTier or "Runner", st.army or 0, st.chamberMax or 0, pClr, totalB, st.discovered or 0, totalB, goalStr)
		or string.format("%s  ·  You: %d/%d%s", st.hasStarterGear and "Unlock Clone Chamber at Hub" or "Clear rooms, buy movement gear", pClr, totalB, goalStr)

	local mParts = {}
	local mt = st.masteredTiers or {}
	for i = 1, 5 do table.insert(mParts, "T" .. i .. (mt[i] and "✓" or "·")) end
	dStats.Text = string.format("You: %d/%d · All: %d/%d · %s\nTech: %d/%d · ★%d (x%.1f) · Clears:%d · Best:x%.1f · Asc:%d",
		pClr, totalB, st.discovered or 0, totalB, table.concat(mParts, " "),
		st.ownedCount or 0, #GameConfig.BASE_PADS, st.astralShards or 0, 1.0 + (st.astralShards or 0) * 0.5,
		st.totalPlayerClears or 0, math.max(1.0, st.bestStreak or 1.0), st.ascensionCount or 0)

	local ownedSet, eqSet = {}, {}
	for _, rid in ipairs(st.relics or {}) do ownedSet[rid] = true end
	for _, rid in ipairs(st.equippedRelics or {}) do eqSet[rid] = true end
	for rid, ui in pairs(relicBtns) do
		if eqSet[rid] then
			ui.btn.BackgroundColor3 = Color3.fromRGB(48, 56, 36)
			ui.btn.TextColor3 = ui.def.color; ui.stroke.Transparency = 0.0
			ui.btn.Text = ui.def.name .. "\n[EQUIPPED] " .. ui.def.desc
		elseif ownedSet[rid] then
			ui.btn.BackgroundColor3 = Color3.fromRGB(32, 38, 52)
			ui.btn.TextColor3 = CREAM; ui.stroke.Transparency = 0.35
			ui.btn.Text = ui.def.name .. "\n" .. ui.def.desc
		else
			ui.btn.BackgroundColor3 = Color3.fromRGB(22, 26, 36)
			ui.btn.TextColor3 = Color3.fromRGB(118, 128, 148); ui.stroke.Transparency = 0.72
			ui.btn.Text = ui.def.name .. "\n(Drop)"
		end
	end

	local pend = st.pendingShards or 0
	if pend > 0 then
		ascendBtn.Text = string.format("ASCEND NOW (+%d Astral Shards ★)", pend)
		ascendBtn.BackgroundColor3 = Color3.fromRGB(122, 86, 26)
	else
		ascendBtn.Text = string.format("ASCEND (Life $%s / $100K)", fmtNum(st.lifetimeCash or 0))
		ascendBtn.BackgroundColor3 = Color3.fromRGB(42, 38, 32)
	end

	for pkId, ui in pairs(perkBtns) do
		if st.perks and st.perks[pkId] then
			ui.btn.BackgroundColor3 = Color3.fromRGB(38, 58, 46)
			ui.btn.TextColor3 = Color3.fromRGB(132, 246, 178)
			ui.btn.Text = ui.def.name .. " [OWNED] · " .. ui.def.desc
		else
			ui.btn.BackgroundColor3 = Color3.fromRGB(24, 30, 44)
			ui.btn.TextColor3 = ((st.astralShards or 0) >= ui.def.cost) and CREAM or Color3.fromRGB(138, 148, 168)
			ui.btn.Text = string.format("%s (%d★) · %s", ui.def.name, ui.def.cost, ui.def.desc)
		end
	end

	for idx, sp in ipairs(SPECS) do
		if sp.id == st.chamberSpec then
			specIdx = idx; specBtn.Text = sp.label; specBtn.TextColor3 = sp.col
			break
		end
	end
end)
