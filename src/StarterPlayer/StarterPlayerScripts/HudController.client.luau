--!strict
-- Apex Clone Tycoon v2: Brass-Slate HUD + 10-Min World Rotation Timer + Unbanked Streak +
--   Toggleable Progression / Relics / Astrolabe Ascension Drawer (TAB or button)!
-- Phase 2 Wave 1: Collapsed top-center pills (<=2 priority lines), ev.worldMod & single
--   active gravity source in worldLbl, bm.name clone-clear toasts (5.0s batching, zero spam),
--   preserved onboarding ("Step on FREE yellow pad"), and prominent "Next Stage: X pads".

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local GameConfig: any = require(ReplicatedStorage.Shared.GameConfig)

local plr = Players.LocalPlayer
local remotes = ReplicatedStorage:WaitForChild("Remotes")
local RareAlertRE: any = remotes:WaitForChild("RareAlert")
local ClaimPopRE: any = remotes:WaitForChild("ClaimPop")
local StateSyncRE: any = remotes:WaitForChild("StateSync")
local EventSyncRE: any = remotes:WaitForChild("EventSync")
local QuestSyncRE: any = remotes:WaitForChild("QuestSync")
local RecallToBaseRE: any = remotes:WaitForChild("RecallToBase")
local SetChamberSpecRE: any = remotes:WaitForChild("SetChamberSpec")
local EquipRelicRE: any = remotes:WaitForChild("EquipRelic")
local AscendNowRE: any = remotes:WaitForChild("AscendNow")
local BuyPerkRE: any = remotes:WaitForChild("BuyConstellationPerk")

local gui = Instance.new("ScreenGui")
gui.Parent = plr:WaitForChild("PlayerGui")
gui.Name = "ApexTycoonHUD"
gui.ResetOnSpawn = false
gui.IgnoreGuiInset = false
pcall(function()
	(gui :: any).ScreenInsets = Enum.ScreenInsets.CoreUISafeInsets
end)

local BRASS = Color3.fromRGB(224, 184, 98)
local CREAM = Color3.fromRGB(248, 244, 232)

local function styleBox(f: GuiObject, strokeCol: Color3?, padX: number?, padY: number?, transp: number?): UIStroke
	f.BackgroundColor3 = Color3.fromRGB(16, 22, 34)
	f.BackgroundTransparency = transp or 0.12
	f.BorderSizePixel = 0
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0, 8)
	corner.Parent = f
	local s = Instance.new("UIStroke")
	s.Color = strokeCol or BRASS
	s.Thickness = 1.6
	s.Transparency = 0.08
	s.Parent = f
	local pad = Instance.new("UIPadding")
	pad.PaddingLeft = UDim.new(0, padX or 14)
	pad.PaddingRight = UDim.new(0, padX or 14)
	pad.PaddingTop = UDim.new(0, padY or 5)
	pad.PaddingBottom = UDim.new(0, padY or 5)
	pad.Parent = f
	return s
end

local function fmtNum(n: number): string
	if n >= 1e6 then
		return string.format("%.1fM", n / 1e6)
	end
	if n >= 1e3 then
		local s = string.format("%.1fK", n / 1e3)
		return (string.gsub(s, "%.0K", "K"))
	end
	return tostring(math.floor(n))
end

local function fmtTime(sec: number): string
	local s = math.max(0, math.floor(sec))
	return string.format("%d:%02d", math.floor(s / 60), s % 60)
end

-- Resolve human-readable room name (bm.name) from ClearPad attributes or world metadata
local function resolveRoomName(rawId: string): string
	if rawId == "" then
		return rawId
	end
	local cw = workspace:FindFirstChild("CloneWorld")
	local at = cw and cw:FindFirstChild("ActiveTower")
	local props = at and at:FindFirstChild("InteractiveProps")
	if props then
		for _, ch in ipairs(props:GetChildren()) do
			if ch:IsA("BasePart") and string.match(ch.Name, "^ClearPad_") then
				local rid = ch:GetAttribute("RoomId")
				if rid == rawId then
					local rName = ch:GetAttribute("RoomName")
						or ch:GetAttribute("DisplayName")
						or ch:GetAttribute("BlockName")
					if typeof(rName) == "string" and rName ~= "" then
						return rName
					end
					local bb = ch:FindFirstChildWhichIsA("BillboardGui")
					local bg = bb and bb:FindFirstChildOfClass("Frame")
					if bg then
						for _, g in ipairs(bg:GetChildren()) do
							if g:IsA("TextLabel") then
								local t = g.Text
								if typeof(t) == "string" and t ~= "" and not string.find(t, "CLEAR") and not string.find(t, "CLEARED") then
									return t
								end
							end
						end
					end
				end
			end
		end
	end
	-- Humanize raw roomId fallback (e.g. "T2_Aqueduct_01" -> "T2 Aqueduct 01")
	local clean = string.gsub(rawId, "_", " ")
	return clean
end

local function replaceRawRoomIdInLabel(label: string): string
	local result = string.gsub(label, "([Tt]%d+_[A-Za-z0-9_]+)", function(tok: string): string
		return resolveRoomName(tok)
	end)
	return result
end

-- Stage evolution thresholds (matching BasePropBuilder / core_loop_fun.md)
local STAGE_THRESHOLDS = { 3, 15, 29 }
local function nextStageRemaining(ownedCount: number): number
	for _, thresh in ipairs(STAGE_THRESHOLDS) do
		if ownedCount < thresh then
			return thresh - ownedCount
		end
	end
	return 0
end

-- Top-left Currency Pill (clear Cash & Gems labels!)
local curBadge = Instance.new("TextLabel")
curBadge.Parent = gui
curBadge.Position = UDim2.new(0, 18, 0, 14)
curBadge.Size = UDim2.new(0, 0, 0, 42)
curBadge.AutomaticSize = Enum.AutomaticSize.X
curBadge.RichText = true
curBadge.Font = Enum.Font.GothamBlack
curBadge.TextSize = 20
curBadge.TextColor3 = CREAM
curBadge.Text = '<font color="#62F2A8">$0</font>  ·  <font color="#FFD86B">◆ 0 Gems</font>'
styleBox(curBadge, BRASS, 18, 5, 0.05)

-- Top-right Progress/Relics/Ascension Drawer toggle button (keeps Next Stage prominent!)
local progBtn = Instance.new("TextButton")
progBtn.Parent = gui
progBtn.AnchorPoint = Vector2.new(1, 0)
progBtn.Position = UDim2.new(1, -18, 0, 14)
progBtn.Size = UDim2.new(0, 0, 0, 38)
progBtn.AutomaticSize = Enum.AutomaticSize.X
progBtn.Font = Enum.Font.GothamBlack
progBtn.TextSize = 13
progBtn.TextColor3 = Color3.fromRGB(255, 232, 142)
progBtn.Text = "★ RELICS & ASCEND  ·  Next Stage: 3 pads  [TAB]"
styleBox(progBtn, Color3.fromRGB(246, 206, 98), 16, 5, 0.05)
progBtn.BackgroundColor3 = Color3.fromRGB(36, 30, 18)

-- Top-center collapsed to MAX 2 priority lines during play:
--   Line 1 (worldLbl): worldName · ev.worldMod · swapRem (+ single active gravity source)
--   Line 2 (shared slot y=49): alertLbl > surgeLbl > eventLbl (hidden on Clear Skies)
local worldLbl = Instance.new("TextLabel")
worldLbl.Parent = gui
worldLbl.AnchorPoint = Vector2.new(0.5, 0)
worldLbl.Position = UDim2.new(0.5, 0, 0, 12)
worldLbl.Size = UDim2.new(0, 0, 0, 32)
worldLbl.AutomaticSize = Enum.AutomaticSize.X
worldLbl.RichText = true
worldLbl.Font = Enum.Font.GothamBlack
worldLbl.TextSize = 14
worldLbl.TextColor3 = CREAM
worldLbl.Text = "Charting Skies  ·  10:00"
styleBox(worldLbl, BRASS, 18, 4, 0.04)

local eventLbl = Instance.new("TextLabel")
eventLbl.Parent = gui
eventLbl.AnchorPoint = Vector2.new(0.5, 0)
eventLbl.Position = UDim2.new(0.5, 0, 0, 49)
eventLbl.Size = UDim2.new(0, 0, 0, 26)
eventLbl.AutomaticSize = Enum.AutomaticSize.X
eventLbl.Font = Enum.Font.GothamBold
eventLbl.TextSize = 13
eventLbl.TextColor3 = Color3.fromRGB(244, 224, 148)
eventLbl.Text = "Clear Skies"
eventLbl.Visible = false
local eventStroke = styleBox(eventLbl, BRASS, 16, 3, 0.05)

local surgeLbl = Instance.new("TextLabel")
surgeLbl.Parent = gui
surgeLbl.AnchorPoint = Vector2.new(0.5, 0)
surgeLbl.Position = UDim2.new(0.5, 0, 0, 49)
surgeLbl.Size = UDim2.new(0, 0, 0, 26)
surgeLbl.AutomaticSize = Enum.AutomaticSize.X
surgeLbl.Font = Enum.Font.GothamBold
surgeLbl.TextSize = 13
surgeLbl.TextColor3 = Color3.fromRGB(255, 198, 108)
surgeLbl.Visible = false
styleBox(surgeLbl, Color3.fromRGB(242, 152, 62), 14, 3, 0.10)

local alertLbl = Instance.new("TextLabel")
alertLbl.Parent = gui
alertLbl.AnchorPoint = Vector2.new(0.5, 0)
alertLbl.Position = UDim2.new(0.5, 0, 0, 49)
alertLbl.Size = UDim2.new(0, 0, 0, 28)
alertLbl.AutomaticSize = Enum.AutomaticSize.X
alertLbl.Font = Enum.Font.GothamBlack
alertLbl.TextSize = 14
alertLbl.TextColor3 = Color3.fromRGB(255, 224, 118)
alertLbl.Visible = false
styleBox(alertLbl, BRASS, 14, 4, 0.08)

-- Track contextual Line 2 state so at most ONE of (alertLbl, surgeLbl, eventLbl) is visible
local hasActiveAlert = false
local hasActiveSurge = false
local hasActiveEvent = false

local function refreshTopCenterPills()
	if hasActiveAlert then
		alertLbl.Visible = true
		surgeLbl.Visible = false
		eventLbl.Visible = false
	elseif hasActiveSurge then
		alertLbl.Visible = false
		surgeLbl.Visible = true
		eventLbl.Visible = false
	elseif hasActiveEvent then
		alertLbl.Visible = false
		surgeLbl.Visible = false
		eventLbl.Visible = true
	else
		alertLbl.Visible = false
		surgeLbl.Visible = false
		eventLbl.Visible = false
	end
end

-- Brass-framed OBJECTIVES card (bottom-right)
local questFrame = Instance.new("Frame")
questFrame.Parent = gui
questFrame.AnchorPoint = Vector2.new(1, 1)
questFrame.Position = UDim2.new(1, -18, 1, -20)
questFrame.Size = UDim2.new(0, 356, 0, 142)
styleBox(questFrame, BRASS, 14, 10, 0.12)

local qTitle = Instance.new("TextLabel")
qTitle.Parent = questFrame
qTitle.Position = UDim2.new(0, 0, 0, 0)
qTitle.Size = UDim2.new(1, 0, 0, 20)
qTitle.BackgroundTransparency = 1
qTitle.Font = Enum.Font.GothamBlack
qTitle.TextSize = 14
qTitle.TextXAlignment = Enum.TextXAlignment.Left
qTitle.TextColor3 = Color3.fromRGB(244, 214, 126)
qTitle.Text = "OBJECTIVES"

type QuestRow = { lbl: TextLabel, fill: Frame }
local qRows: { QuestRow } = {}
for i = 1, 3 do
	local row = Instance.new("Frame")
	row.Parent = questFrame
	row.BackgroundTransparency = 1
	row.Position = UDim2.new(0, 0, 0, 25 + (i - 1) * 33)
	row.Size = UDim2.new(1, 0, 0, 28)
	local ql = Instance.new("TextLabel")
	ql.Parent = row
	ql.Size = UDim2.new(1, 0, 0, 18)
	ql.BackgroundTransparency = 1
	ql.Font = Enum.Font.GothamBold
	ql.TextSize = 13
	ql.TextTruncate = Enum.TextTruncate.AtEnd
	ql.TextXAlignment = Enum.TextXAlignment.Left
	ql.TextColor3 = CREAM
	ql.Text = "..."
	local barBg = Instance.new("Frame")
	barBg.Parent = row
	barBg.Position = UDim2.new(0, 0, 0, 20)
	barBg.Size = UDim2.new(1, 0, 0, 7)
	barBg.BackgroundColor3 = Color3.fromRGB(72, 86, 114)
	barBg.BorderSizePixel = 0
	local bCorner = Instance.new("UICorner")
	bCorner.CornerRadius = UDim.new(1, 0)
	bCorner.Parent = barBg
	local barFill = Instance.new("Frame")
	barFill.Parent = barBg
	barFill.Size = UDim2.new(0, 0, 1, 0)
	barFill.BackgroundColor3 = Color3.fromRGB(238, 198, 92)
	barFill.BorderSizePixel = 0
	local fCorner = Instance.new("UICorner")
	fCorner.CornerRadius = UDim.new(1, 0)
	fCorner.Parent = barFill
	qRows[i] = { lbl = ql, fill = barFill }
end

-- === Compact Toggleable Progression / Relics / Ascension Drawer ===
local drawer = Instance.new("Frame")
drawer.Parent = gui
drawer.AnchorPoint = Vector2.new(1, 0)
drawer.Position = UDim2.new(1, -18, 0, 58)
drawer.Size = UDim2.new(0, 356, 0, 420)
drawer.Visible = false
styleBox(drawer, BRASS, 14, 12, 0.06)

local dHeader = Instance.new("TextLabel")
dHeader.Parent = drawer
dHeader.Size = UDim2.new(1, 0, 0, 22)
dHeader.BackgroundTransparency = 1
dHeader.Font = Enum.Font.GothamBlack
dHeader.TextSize = 15
dHeader.TextXAlignment = Enum.TextXAlignment.Left
dHeader.TextColor3 = Color3.fromRGB(248, 222, 128)
dHeader.Text = "EXPEDITION & ASTROLABE"

local dStats = Instance.new("TextLabel")
dStats.Parent = drawer
dStats.Position = UDim2.new(0, 0, 0, 24)
dStats.Size = UDim2.new(1, 0, 0, 34)
dStats.BackgroundTransparency = 1
dStats.Font = Enum.Font.GothamBold
dStats.TextSize = 12
dStats.TextWrapped = true
dStats.TextXAlignment = Enum.TextXAlignment.Left
dStats.TextColor3 = CREAM
dStats.Text = "Discovered: 0/38 rooms  ·  Tech: 0/" .. tostring(#GameConfig.BASE_PADS) .. "\nAstral Shards: 0 (Global x1.0)"

local dRelicHdr = Instance.new("TextLabel")
dRelicHdr.Parent = drawer
dRelicHdr.Position = UDim2.new(0, 0, 0, 64)
dRelicHdr.Size = UDim2.new(1, 0, 0, 18)
dRelicHdr.BackgroundTransparency = 1
dRelicHdr.Font = Enum.Font.GothamBlack
dRelicHdr.TextSize = 12
dRelicHdr.TextXAlignment = Enum.TextXAlignment.Left
dRelicHdr.TextColor3 = BRASS
dRelicHdr.Text = "RELICS (Click owned to equip/unequip)"

type ButtonEntry = { btn: TextButton, stroke: UIStroke, def: any }
local relicBtns: { [string]: ButtonEntry } = {}
for i, r in ipairs(GameConfig.RELICS) do
	local row = math.floor((i - 1) / 2)
	local col = (i - 1) % 2
	local b = Instance.new("TextButton")
	b.Parent = drawer
	b.Position = UDim2.new(col * 0.51, 0, 0, 86 + row * 40)
	b.Size = UDim2.new(0.49, 0, 0, 34)
	b.Font = Enum.Font.GothamBold
	b.TextSize = 11
	b.TextWrapped = true
	b.BackgroundColor3 = Color3.fromRGB(28, 34, 48)
	b.TextColor3 = Color3.fromRGB(140, 152, 174)
	b.BorderSizePixel = 0
	local rc = Instance.new("UICorner")
	rc.CornerRadius = UDim.new(0, 6)
	rc.Parent = b
	local st = Instance.new("UIStroke")
	st.Color = r.color
	st.Thickness = 1.1
	st.Transparency = 0.65
	st.Parent = b
	b.Text = r.name .. "\n(Locked)"
	b.Activated:Connect(function()
		EquipRelicRE:FireServer(r.id)
	end)
	relicBtns[r.id] = { btn = b, stroke = st, def = r }
end

local ascendBtn = Instance.new("TextButton")
ascendBtn.Parent = drawer
ascendBtn.Position = UDim2.new(0, 0, 0, 214)
ascendBtn.Size = UDim2.new(1, 0, 0, 36)
ascendBtn.Font = Enum.Font.GothamBlack
ascendBtn.TextSize = 13
ascendBtn.BackgroundColor3 = Color3.fromRGB(64, 48, 22)
ascendBtn.TextColor3 = Color3.fromRGB(255, 224, 118)
ascendBtn.BorderSizePixel = 0
local ac = Instance.new("UICorner")
ac.CornerRadius = UDim.new(0, 7)
ac.Parent = ascendBtn
local ascStroke = Instance.new("UIStroke")
ascStroke.Color = BRASS
ascStroke.Thickness = 1.5
ascStroke.Parent = ascendBtn
ascendBtn.Text = "ASCEND AT $100K LIFETIME CASH"
ascendBtn.Activated:Connect(function()
	AscendNowRE:FireServer()
end)

local dPerkHdr = Instance.new("TextLabel")
dPerkHdr.Parent = drawer
dPerkHdr.Position = UDim2.new(0, 0, 0, 258)
dPerkHdr.Size = UDim2.new(1, 0, 0, 18)
dPerkHdr.BackgroundTransparency = 1
dPerkHdr.Font = Enum.Font.GothamBlack
dPerkHdr.TextSize = 12
dPerkHdr.TextXAlignment = Enum.TextXAlignment.Left
dPerkHdr.TextColor3 = BRASS
dPerkHdr.Text = "CONSTELLATION PERKS (Astral Shards)"

local perkBtns: { [string]: ButtonEntry } = {}
for i, pk in ipairs(GameConfig.CONSTELLATION_PERKS) do
	local b = Instance.new("TextButton")
	b.Parent = drawer
	b.Position = UDim2.new(0, 0, 0, 280 + (i - 1) * 30)
	b.Size = UDim2.new(1, 0, 0, 26)
	b.Font = Enum.Font.GothamBold
	b.TextSize = 11
	b.TextXAlignment = Enum.TextXAlignment.Left
	b.BackgroundColor3 = Color3.fromRGB(24, 30, 44)
	b.TextColor3 = CREAM
	b.BorderSizePixel = 0
	local pc = Instance.new("UICorner")
	pc.CornerRadius = UDim.new(0, 5)
	pc.Parent = b
	local p = Instance.new("UIPadding")
	p.PaddingLeft = UDim.new(0, 8)
	p.Parent = b
	local st = Instance.new("UIStroke")
	st.Color = pk.color
	st.Thickness = 1.0
	st.Transparency = 0.55
	st.Parent = b
	b.Text = string.format("%s (%d★) · %s", pk.name, pk.cost, pk.desc)
	b.Activated:Connect(function()
		BuyPerkRE:FireServer(pk.id)
	end)
	perkBtns[pk.id] = { btn = b, stroke = st, def = pk }
end

local function toggleDrawer()
	drawer.Visible = not drawer.Visible
end
progBtn.Activated:Connect(toggleDrawer)
UserInputService.InputBegan:Connect(function(inp: InputObject, gpe: boolean)
	if not gpe and inp.KeyCode == Enum.KeyCode.Tab then
		toggleDrawer()
	end
end)

-- Center Grapple reticle dot
local reticle = Instance.new("Frame")
reticle.Parent = gui
reticle.AnchorPoint = Vector2.new(0.5, 0.5)
reticle.Position = UDim2.fromScale(0.5, 0.5)
reticle.Size = UDim2.new(0, 8, 0, 8)
reticle.BackgroundColor3 = Color3.fromRGB(255, 132, 78)
reticle.Visible = false
local retCorner = Instance.new("UICorner")
retCorner.CornerRadius = UDim.new(1, 0)
retCorner.Parent = reticle

-- Bottom-left Recall, Spec, & Status pills
local recallBtn = Instance.new("TextButton")
recallBtn.Parent = gui
recallBtn.AnchorPoint = Vector2.new(0, 1)
recallBtn.Position = UDim2.new(0, 20, 1, -64)
recallBtn.Size = UDim2.new(0, 0, 0, 26)
recallBtn.AutomaticSize = Enum.AutomaticSize.X
recallBtn.Font = Enum.Font.GothamBold
recallBtn.TextSize = 12
recallBtn.TextColor3 = Color3.fromRGB(244, 212, 118)
recallBtn.Text = "RECALL & BANK (B)"
styleBox(recallBtn, Color3.fromRGB(212, 176, 92), 12, 3)
recallBtn.Visible = false
recallBtn.Activated:Connect(function()
	RecallToBaseRE:FireServer()
end)

local SPECS = {
	{ id = "balanced",  label = "Clones: Balanced",   col = Color3.fromRGB(224, 230, 240) },
	{ id = "harvester", label = "Clones: Harvester",  col = Color3.fromRGB(132, 232, 168) },
	{ id = "sprinter",  label = "Clones: Sprinter",   col = Color3.fromRGB(122, 224, 242) },
	{ id = "hunter",    label = "Clones: Sky Hunter", col = Color3.fromRGB(248, 162,  98) },
}
local specIdx = 1
local specBtn = Instance.new("TextButton")
specBtn.Parent = gui
specBtn.AnchorPoint = Vector2.new(0, 1)
specBtn.Position = UDim2.new(0, 20, 1, -96)
specBtn.Size = UDim2.new(0, 0, 0, 26)
specBtn.AutomaticSize = Enum.AutomaticSize.X
specBtn.Font = Enum.Font.GothamBold
specBtn.TextSize = 12
specBtn.TextColor3 = SPECS[1].col
specBtn.Text = SPECS[1].label
styleBox(specBtn, Color3.fromRGB(152, 166, 192), 12, 3)
specBtn.Visible = false
specBtn.Activated:Connect(function()
	specIdx = (specIdx % #SPECS) + 1
	local sp = SPECS[specIdx]
	specBtn.Text = sp.label
	specBtn.TextColor3 = sp.col
	SetChamberSpecRE:FireServer(sp.id)
end)

local popLbl = Instance.new("TextLabel")
popLbl.Parent = gui
popLbl.AnchorPoint = Vector2.new(0.5, 1)
popLbl.Position = UDim2.new(0.5, 0, 1, -98)
popLbl.Size = UDim2.new(0, 0, 0, 26)
popLbl.AutomaticSize = Enum.AutomaticSize.X
popLbl.BackgroundTransparency = 1
popLbl.Font = Enum.Font.GothamBlack
popLbl.TextSize = 15
popLbl.TextStrokeTransparency = 0.45
popLbl.Text = ""
local popToken = 0

local flowLbl = Instance.new("TextLabel")
flowLbl.Parent = gui
flowLbl.AnchorPoint = Vector2.new(0.5, 1)
flowLbl.Position = UDim2.new(0.5, 0, 1, -58)
flowLbl.Size = UDim2.new(0, 0, 0, 26)
flowLbl.AutomaticSize = Enum.AutomaticSize.X
flowLbl.Font = Enum.Font.GothamBlack
flowLbl.TextSize = 13
flowLbl.TextColor3 = Color3.fromRGB(255, 224, 118)
flowLbl.Visible = false
styleBox(flowLbl, Color3.fromRGB(242, 152, 62), 12, 3)

local infoLbl = Instance.new("TextLabel")
infoLbl.Parent = gui
infoLbl.AnchorPoint = Vector2.new(0, 1)
infoLbl.Position = UDim2.new(0, 20, 1, -20)
infoLbl.Size = UDim2.new(0, 0, 0, 38)
infoLbl.AutomaticSize = Enum.AutomaticSize.X
infoLbl.Font = Enum.Font.GothamBold
infoLbl.TextSize = 14
infoLbl.TextColor3 = CREAM
infoLbl.Text = "Step on FREE yellow pad"
styleBox(infoLbl, BRASS, 18, 6, 0.05)

local kitLbl = Instance.new("TextLabel")
kitLbl.Parent = gui
kitLbl.AnchorPoint = Vector2.new(1, 1)
kitLbl.Position = UDim2.new(1, -18, 1, -170)
kitLbl.Size = UDim2.new(0, 0, 0, 32)
kitLbl.AutomaticSize = Enum.AutomaticSize.X
kitLbl.Font = Enum.Font.GothamBold
kitLbl.TextSize = 13
kitLbl.TextColor3 = Color3.fromRGB(246, 224, 152)
kitLbl.Text = "Manual Bonus x1.80"
kitLbl.Visible = false
styleBox(kitLbl, BRASS, 14, 4, 0.14)

local lastSync: { [string]: any } = {}
local clearedRooms: { [string]: boolean } = {}
local lastClearedVer = -1

-- Rolling 5.0s clone earnings batch window (keeps per-clone spam out of center popLbl)
type CloneSample = { t: number, cash: number, gems: number, roomName: string }
local cloneSamples: { CloneSample } = {}
local lastCloneBatchFlush = 0.0
local CLONE_BATCH_WINDOW = 5.0

local function pruneCloneSamples(nowT: number): (number, number, number, string)
	local cutoff = nowT - CLONE_BATCH_WINDOW
	local keep: { CloneSample } = {}
	local sumCash = 0
	local sumGems = 0
	local lastName = ""
	for _, s in ipairs(cloneSamples) do
		if s.t >= cutoff then
			table.insert(keep, s)
			sumCash += s.cash
			sumGems += s.gems
			if s.roomName ~= "" then
				lastName = s.roomName
			end
		end
	end
	cloneSamples = keep
	return sumCash, sumGems, #keep, lastName
end

local function updateClearPadVisual(pad: Instance?)
	if not pad or not pad:IsA("BasePart") or not string.match(pad.Name, "^ClearPad_") then
		return
	end
	local roomId = pad:GetAttribute("RoomId")
	local baseCash = pad:GetAttribute("BaseCash")
	local baseGems = pad:GetAttribute("BaseGems") or 0
	local padTier = pad:GetAttribute("Tier") or 1
	if typeof(roomId) ~= "string" or typeof(baseCash) ~= "number" then
		return
	end
	local cleared = clearedRooms[roomId] == true
	pad.Color = cleared and Color3.fromRGB(82, 238, 148) or Color3.fromRGB(255, 212, 82)
	local bb = pad:FindFirstChildWhichIsA("BillboardGui")
	local bg = bb and bb:FindFirstChildOfClass("Frame")
	local tl = bg and bg:FindFirstChildOfClass("TextLabel")
	if tl then
		local sCMin: number = lastSync.stormCashMin or 1
		local sCMax: number = lastSync.stormCashMax or 5
		local sGMin: number = lastSync.stormGemMin or 1
		local sGMax: number = lastSync.stormGemMax or 5
		local tierNum: number = if typeof(padTier) == "number" then padTier else 1
		local gemsNum: number = if typeof(baseGems) == "number" then baseGems else 0
		local pStormC = (tierNum >= sCMin and tierNum <= sCMax) and (lastSync.stormCashMult or 1.0) or 1.0
		local pStormG = (tierNum >= sGMin and tierNum <= sGMax) and (lastSync.stormGemMult or 1.0) or 1.0
		local comboM: number = lastSync.comboMult or 1.0
		local modG: number = lastSync.modGem or 1.0
		local gemRef: number = lastSync.gemRefiner or 0
		local relGem: number = lastSync.relicGemAdd or 0
		local hasGold = lastSync.hasGolden == true
		local gemFrac: number = lastSync.gemFrac or 0
		local estGems = math.floor(gemFrac + gemsNum * (cleared and 1.0 or 1.5) * (1.0 + gemRef + relGem) * modG * pStormG * (hasGold and 1.5 or 1.0) + ((not cleared and hasGold) and 1.0 or 0.0) + 1e-6)
		local gemTag = (estGems > 0) and (" +" .. tostring(estGems) .. "◆") or ""
		if cleared then
			local estCash = math.floor(baseCash * comboM * pStormC)
			tl.Text = "CLEARED ✓  $" .. fmtNum(estCash) .. gemTag
			tl.TextColor3 = Color3.fromRGB(118, 248, 174)
		else
			local surveyM: number = lastSync.surveyLens and 1.5 or 1.0
			local expM: number = lastSync.exploreMult or 1.0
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
	if not props then
		return
	end
	for _, ch in ipairs(props:GetChildren()) do
		if string.match(ch.Name, "^ClearPad_") then
			updateClearPadVisual(ch)
		end
	end
end

task.spawn(function()
	local cw = workspace:WaitForChild("CloneWorld")
	local function hookPad(obj: Instance)
		if obj:IsA("BasePart") and string.match(obj.Name, "^ClearPad_") then
			updateClearPadVisual(obj)
			obj:GetAttributeChangedSignal("BaseCash"):Connect(function()
				updateClearPadVisual(obj)
			end)
			obj:GetAttributeChangedSignal("RoomId"):Connect(function()
				updateClearPadVisual(obj)
			end)
			obj.ChildAdded:Connect(function()
				task.defer(function()
					updateClearPadVisual(obj)
				end)
			end)
		end
	end
	cw.DescendantAdded:Connect(hookPad)
	for _, obj in ipairs(cw:GetDescendants()) do
		hookPad(obj)
	end
end)

RunService.RenderStepped:Connect(function()
	local cds: any = (_G :: any).AbilityCDs
	if cds then
		reticle.Visible = (cds.hasGrapple == true)
		reticle.BackgroundTransparency = (cds.grappleReady == true) and 0.0 or 0.68
	end
	local fs: number = lastSync.flowStacks or 0
	local streak: number = lastSync.streakMult or 1.0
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
		local keys: { string } = {}
		if lastSync.hasDash then
			local r: number = (cds and cds.dashRem) or 0
			table.insert(keys, r > 0.05 and string.format("Q %.1fs", r) or "Q Dash")
		end
		if lastSync.hasLeap then
			local r: number = (cds and cds.leapRem) or 0
			table.insert(keys, r > 0.05 and string.format("E %.1fs", r) or "E Leap")
		end
		if lastSync.hasGrapple then
			table.insert(keys, "R Grapple")
		end
		local showKit = ((lastSync.cash or 0) > 0) or (lastSync.hasDash == true) or (lastSync.hasLeap == true) or (lastSync.hasGrapple == true)
		kitLbl.Visible = showKit
		local kStr = #keys > 0 and ("  ·  " .. table.concat(keys, " · ")) or ""
		kitLbl.Text = string.format("Active Mult x%.2f%s", lastSync.comboMult or 1.0, kStr)
	end
end)

EventSyncRE.OnClientEvent:Connect(function(ev: any)
	if ev.worldName then
		local tCol = (ev.swapRem and ev.swapRem <= 30) and "#FF8A65" or "#FFD86B"
		local wParts: { string } = { tostring(ev.worldName) }
		local worldMod = (typeof(ev.worldMod) == "string" and ev.worldMod ~= "") and ev.worldMod or ""
		local stormLabel = (typeof(ev.stormLabel) == "string" and ev.stormLabel ~= "") and ev.stormLabel or "Clear Skies"
		local stormIsLowGrav = string.find(string.lower(stormLabel), "gravity") ~= nil
		local modIsLowGrav = (ev.worldModId == "low_grav_gale") or (string.find(string.lower(worldMod), "gravity") ~= nil)
		if worldMod ~= "" then
			table.insert(wParts, worldMod)
		end
		-- Surface a single active gravity source on Line 1 without duplicating modifiers
		if stormIsLowGrav and not modIsLowGrav then
			table.insert(wParts, "Low-Grav Storm")
		end
		table.insert(wParts, string.format('<font color="%s">%s</font>', tCol, fmtTime(ev.swapRem or 0)))
		worldLbl.Text = table.concat(wParts, "  ·  ")
	end

	local stormLbl = (typeof(ev.stormLabel) == "string" and ev.stormLabel ~= "") and ev.stormLabel or "Clear Skies"
	local bParts: { string } = {}
	if stormLbl ~= "Clear Skies" then
		table.insert(bParts, stormLbl)
	end
	if ev.beaconT3 then
		table.insert(bParts, "T3:" .. tostring(ev.beaconT3))
	end
	if ev.beaconT5 then
		table.insert(bParts, "T5:" .. tostring(ev.beaconT5))
	end
	if #bParts > 0 then
		local lbl = table.concat(bParts, "  ·  ")
		eventLbl.Text = lbl
		if string.find(lbl, "Gems") then
			eventLbl.TextColor3 = Color3.fromRGB(255, 224, 112)
			eventStroke.Color = Color3.fromRGB(242, 198, 78)
		elseif string.find(lbl, "Cash") then
			eventLbl.TextColor3 = Color3.fromRGB(122, 246, 178)
			eventStroke.Color = Color3.fromRGB(92, 222, 152)
		elseif string.find(lbl, "Gravity") then
			eventLbl.TextColor3 = Color3.fromRGB(198, 168, 255)
			eventStroke.Color = Color3.fromRGB(162, 128, 238)
		elseif string.find(lbl, "Tailwind") then
			eventLbl.TextColor3 = Color3.fromRGB(118, 232, 255)
			eventStroke.Color = Color3.fromRGB(78, 206, 238)
		else
			eventLbl.TextColor3 = CREAM
			eventStroke.Color = BRASS
		end
		hasActiveEvent = true
	else
		eventLbl.Text = "Clear Skies"
		hasActiveEvent = false
	end

	if ev.surgeText and ev.surgeText ~= "" then
		local distStr = ""
		local hrp = plr.Character and plr.Character:FindFirstChild("HumanoidRootPart")
		local cam = workspace.CurrentCamera
		if typeof(ev.surgePos) == "Vector3" and hrp and hrp:IsA("BasePart") and cam then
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
		surgeLbl.Text = tostring(ev.surgeText) .. distStr
		hasActiveSurge = true
	else
		hasActiveSurge = false
	end
	refreshTopCenterPills()
end)

QuestSyncRE.OnClientEvent:Connect(function(list: any)
	for i = 1, 3 do
		local q = list[i]
		local row = qRows[i]
		if q then
			local reward = "+$" .. fmtNum(q.cash) .. (q.gems > 0 and (" +" .. tostring(q.gems) .. "◆") or "")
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
RareAlertRE.OnClientEvent:Connect(function(msg: string, col: Color3)
	alertToken += 1
	local myTok = alertToken
	alertLbl.Text = msg
	alertLbl.TextColor3 = col
	hasActiveAlert = true
	refreshTopCenterPills()
	task.delay(5.5, function()
		if alertToken == myTok then
			hasActiveAlert = false
			refreshTopCenterPills()
		end
	end)
end)

ClaimPopRE.OnClientEvent:Connect(function(label: string, cash: number, gems: number, col: Color3)
	local cleanLabel = replaceRawRoomIdInLabel(tostring(label))
	local isCloneClear = string.find(string.lower(cleanLabel), "clone") ~= nil
	if isCloneClear then
		local nowT = os.clock()
		local displayName = cleanLabel
		-- Extract readable room/block name if server formatted "Clone cleared <bm.name>"
		local afterClear = string.match(cleanLabel, "[Cc]lear%w*%s+(.+)")
		if afterClear and afterClear ~= "" then
			displayName = resolveRoomName(afterClear)
		end
		table.insert(cloneSamples, { t = nowT, cash = cash or 0, gems = gems or 0, roomName = displayName })
		local sumCash, sumGems, count, lastName = pruneCloneSamples(nowT)
		-- Batch per-clone earnings every 5.0s instead of spamming popLbl per clone
		if nowT - lastCloneBatchFlush >= CLONE_BATCH_WINDOW and count > 0 then
			lastCloneBatchFlush = nowT
			popToken += 1
			local myTok = popToken
			local batchTail = (sumCash > 0 or sumGems > 0)
				and ("  +$" .. fmtNum(sumCash) .. (sumGems > 0 and (" +" .. tostring(sumGems) .. "◆") or ""))
				or ""
			local who = (count > 1) and string.format("Clones x%d (%s)", count, lastName) or ("Clone: " .. lastName)
			popLbl.Text = who .. batchTail
			popLbl.TextColor3 = col
			task.delay(2.2, function()
				if popToken == myTok then
					popLbl.Text = ""
				end
			end)
		end
		return
	end
	popToken += 1
	local myTok = popToken
	local tail = (cash > 0 or gems > 0) and ("  +$" .. fmtNum(cash) .. (gems > 0 and (" +" .. tostring(gems) .. "◆") or "")) or ""
	popLbl.Text = cleanLabel .. tail
	popLbl.TextColor3 = col
	task.delay(2.2, function()
		if popToken == myTok then
			popLbl.Text = ""
		end
	end)
end)

StateSyncRE.OnClientEvent:Connect(function(st: any)
	lastSync = st
	if (st.clearedVersion or 0) ~= lastClearedVer then
		lastClearedVer = st.clearedVersion or 0
		clearedRooms = {}
		for _, rid in ipairs(st.clearedRooms or {}) do
			clearedRooms[rid] = true
		end
	end
	refreshAllClearPads()
	curBadge.Text = string.format('<font color="#62F2A8">$%s</font>  ·  <font color="#FFD86B">◆ %s Gems</font>', fmtNum(st.cash or 0), fmtNum(st.gems or 0))
	local pend: number = st.pendingShards or 0
	local ownedCount: number = st.ownedCount or 0
	local stageRem = nextStageRemaining(ownedCount)
	local pendTag = (pend > 0) and string.format(" (+%d★)", pend) or ""
	local stageTag = (stageRem > 0) and string.format("  ·  Next Stage: %d pads", stageRem) or ""
	progBtn.Text = string.format("★ RELICS & ASCEND%s%s  [TAB]", pendTag, stageTag)

	local hasClones = (st.chamberMax or 0) > 0
	specBtn.Visible = hasClones
	recallBtn.Visible = hasClones or st.hasDash or st.hasLeap or st.hasGrapple or ((st.streakMult or 1) >= 1.15)
	local pClr: number = st.playerCleared or 0
	local totalB: number = st.totalBlocks or 33
	local affCount: number = st.affordablePads or 0
	local goalStr = ""
	if affCount > 0 then
		goalStr = string.format("  ·  Hub: %d ready!", affCount)
	elseif st.nextUpgrade then
		local nu = st.nextUpgrade
		local leftStr = (nu.currency == "Gems") and (fmtNum(nu.remaining) .. "◆") or ("$" .. fmtNum(nu.remaining))
		goalStr = string.format("  ·  Next: %s (%s left)", nu.label, leftStr)
	end

	local sumCash, sumGems = pruneCloneSamples(os.clock())
	local cloneCashRate: number = if typeof(st.cloneCashRate) == "number" then st.cloneCashRate else (sumCash / CLONE_BATCH_WINDOW)
	local cloneGemRate: number = if typeof(st.cloneGemRate) == "number" then st.cloneGemRate else (sumGems / CLONE_BATCH_WINDOW * 60)
	local rateStr = ""
	if hasClones and (cloneCashRate > 0 or cloneGemRate > 0) then
		rateStr = string.format(" (+$%s/s, +%d◆/m)", fmtNum(cloneCashRate), math.floor(cloneGemRate))
	end

	if hasClones then
		infoLbl.Text = string.format("Clones (%s): %d/%d%s  ·  You: %d/%d%s", st.chamberTier or "Runner", st.army or 0, st.chamberMax or 0, rateStr, pClr, totalB, goalStr)
	elseif ownedCount == 0 and not st.hasStarterGear then
		infoLbl.Text = "Step on FREE yellow pad"
	else
		infoLbl.Text = string.format("Unlock Clone Chamber at Hub  ·  You: %d/%d%s", pClr, totalB, goalStr)
	end

	local mParts: { string } = {}
	local mt = st.masteredTiers or {}
	for i = 1, 5 do
		table.insert(mParts, "T" .. tostring(i) .. (mt[i] and "✓" or "·"))
	end
	dStats.Text = string.format("You: %d/%d · All: %d/%d · %s\nTech: %d/%d · ★%d (x%.1f) · Clears:%d · Best:x%.1f · Asc:%d",
		pClr, totalB, st.discovered or 0, totalB, table.concat(mParts, " "),
		ownedCount, #GameConfig.BASE_PADS, st.astralShards or 0, 1.0 + (st.astralShards or 0) * 0.5,
		st.totalPlayerClears or 0, math.max(1.0, st.bestStreak or 1.0), st.ascensionCount or 0)

	local ownedSet: { [string]: boolean } = {}
	local eqSet: { [string]: boolean } = {}
	for _, rid in ipairs(st.relics or {}) do
		ownedSet[rid] = true
	end
	for _, rid in ipairs(st.equippedRelics or {}) do
		eqSet[rid] = true
	end
	for rid, ui in pairs(relicBtns) do
		if eqSet[rid] then
			ui.btn.BackgroundColor3 = Color3.fromRGB(48, 56, 36)
			ui.btn.TextColor3 = ui.def.color
			ui.stroke.Transparency = 0.0
			ui.btn.Text = ui.def.name .. "\n[EQUIPPED] " .. ui.def.desc
		elseif ownedSet[rid] then
			ui.btn.BackgroundColor3 = Color3.fromRGB(32, 38, 52)
			ui.btn.TextColor3 = CREAM
			ui.stroke.Transparency = 0.35
			ui.btn.Text = ui.def.name .. "\n" .. ui.def.desc
		else
			ui.btn.BackgroundColor3 = Color3.fromRGB(22, 26, 36)
			ui.btn.TextColor3 = Color3.fromRGB(118, 128, 148)
			ui.stroke.Transparency = 0.72
			ui.btn.Text = ui.def.name .. "\n(Drop)"
		end
	end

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
			specIdx = idx
			specBtn.Text = sp.label
			specBtn.TextColor3 = sp.col
			break
		end
	end
end)
