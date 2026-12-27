--!strict
-- 4-Bot Simultaneous QA Playtest Harness (10x 4-biome world + Events + Watchdog!):
--   - "sync4x":    All 4 bases start fresh at T1 ($0), 4x QA speed
--   - "stagger4x": Vet(T5), Mid(T3), Low(T2), Rookie(Player1 @ T1 $0) — checks NO rookie starvation!
--   - "sync1x":    All 4 start fresh at T1 ($0), realistic 1x speed
-- Restores Player 1 stuck watchdog & triggers Core Surge / Storm smoke test during 4x runs.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local GameConfig = require(ReplicatedStorage.Shared.GameConfig)

local IS_QA_ALLOWED = RunService:IsStudio()

local remotes = ReplicatedStorage:FindFirstChild("Remotes") or Instance.new("Folder", ReplicatedStorage)
remotes.Name = "Remotes"
local ToggleBotRE = remotes:FindFirstChild("ToggleBot") or Instance.new("RemoteEvent", remotes)
ToggleBotRE.Name = "ToggleBot"
local LaunchPlayerRE = remotes:FindFirstChild("LaunchPlayer") or Instance.new("RemoteEvent", remotes)
LaunchPlayerRE.Name = "LaunchPlayer"

local mode = "off"
local botSpeed = 0
local botOwner = nil
local rivalBots = {}
local startTime = 0
local lastDiag = 0
local lastLaunchCheck = nil
local launcherTests = {}
local stuckTimer = 0
local lastPos = Vector3.zero
local triggeredEventSmoke = false

local function clearRivals()
	for _, rb in ipairs(rivalBots) do
		if rb.model then rb.model:Destroy() end
		if rb.st and rb.st.chamber and rb.st.chamber.active then
			for _, c in ipairs(rb.st.chamber.active) do
				if c.model then c.model:Destroy() end
			end
		end
		if rb.st and rb.st.baseFolder and _G.ResetBase then
			_G.ResetBase(rb.st.baseFolder, rb.st)
		end
		if _G.TycoonState then _G.TycoonState[rb.id] = nil end
	end
	rivalBots = {}
end

local function makeRivalAvatar(name, color, spawnPos)
	local m = Instance.new("Model", workspace)
	m.Name = name
	local root = Instance.new("Part", m)
	root.Name = "HumanoidRootPart"; root.Size = Vector3.new(2.6, 4.2, 1.8)
	root.Anchored = true; root.CanCollide = false
	root.Color = color; root.Material = Enum.Material.Neon
	root.CFrame = CFrame.new(spawnPos)
	local bb = Instance.new("BillboardGui", root)
	bb.Size = UDim2.new(0, 140, 0, 28); bb.StudsOffset = Vector3.new(0, 3.8, 0)
	local tl = Instance.new("TextLabel", bb)
	tl.Size = UDim2.fromScale(1, 1); tl.BackgroundTransparency = 1
	tl.Font = Enum.Font.GothamBlack; tl.TextScaled = true; tl.TextColor3 = color
	tl.TextStrokeTransparency = 0.2; tl.Text = name
	return m, root
end

local function presetStateToTier(st, presetTier)
	if presetTier <= 1 then return end
	local maxCash = { [2] = 1200, [3] = 12000, [4] = 60000, [5] = math.huge }
	for _, d in ipairs(GameConfig.BASE_PADS) do
		local ok = false
		if presetTier >= 5 then
			ok = (d.currency == "Cash") or (d.id == "launcher_t5") or (d.id == "chamber_tier_apex")
		else
			ok = (d.currency == "Cash") and (d.cost <= maxCash[presetTier])
		end
		if ok and _G.BuyPad then _G.BuyPad(st, d.id, true) end
	end
end

local function spawnRivals(staggered)
	clearRivals()
	local bases = workspace:FindFirstChild("CloneWorld") and workspace.CloneWorld:FindFirstChild("Bases")
	if not bases then return end
	local specs = staggered
		and {
			{ name = "Vet_T5", tier = 5, col = Color3.fromRGB(255, 224, 72) },
			{ name = "Mid_T3", tier = 3, col = Color3.fromRGB(178, 118, 255) },
			{ name = "Low_T2", tier = 2, col = Color3.fromRGB(52, 224, 240) },
		}
		or {
			{ name = "Rival_2", tier = 1, col = Color3.fromRGB(255, 92, 112) },
			{ name = "Rival_3", tier = 1, col = Color3.fromRGB(72, 232, 148) },
			{ name = "Rival_4", tier = 1, col = Color3.fromRGB(255, 204, 52) },
		}
	local idx = 1
	for _, bf in ipairs(bases:GetChildren()) do
		if (bf:GetAttribute("OwnerUserId") or 0) == 0 and idx <= #specs then
			local sp = specs[idx]
			local fakeId = -100 - idx
			bf:SetAttribute("OwnerUserId", fakeId)
			local st = _G.NewTycoonState(nil, sp.name, bf, true)
			_G.TycoonState[fakeId] = st
			_G.RefreshPadVisibility(st)
			_G.UpdateChamberVisual(st)
			presetStateToTier(st, sp.tier)
			local spawnPos = bf.Spawn.Position + Vector3.new(0, 4, 0)
			local m, root = makeRivalAvatar(sp.name, sp.col, spawnPos)
			table.insert(rivalBots, { id = fakeId, name = sp.name, st = st, model = m, root = root })
			idx += 1
		end
	end
end

ToggleBotRE.OnServerEvent:Connect(function(plr, newMode)
	if not IS_QA_ALLOWED then
		warn("[TESTBOT] Blocked unauthorized ToggleBotRE from " .. tostring(plr))
		return
	end
	if newMode ~= "off" and newMode ~= "sync4x" and newMode ~= "stagger4x" and newMode ~= "sync1x" then return end
	mode = newMode
	if mode == "off" then
		botSpeed = 0; botOwner = nil; _G.TestBotSpeed = 1
		clearRivals()
		print("[TESTBOT] STOPPED")
		return
	end
	botOwner = plr
	botSpeed = (mode == "sync1x") and 1 or 4
	_G.TestBotSpeed = (botSpeed == 4) and 4 or 1
	startTime = os.clock(); lastDiag = 0; launcherTests = {}; lastLaunchCheck = nil
	stuckTimer = 0; triggeredEventSmoke = false
	spawnRivals(mode == "stagger4x")
	print(string.format("[TESTBOT] STARTED mode=%s (%dx) with 4 total bases active!", mode, botSpeed))
end)

local function padReqMet(st, def)
	-- Match CrystalManager's authoritative paid-purchase gate: req AND reqAny.
	if def.req and st.ownedPads[def.req :: string] ~= true then return false end
	if def.reqAny then
		for _, r in ipairs(def.reqAny) do
			if st.ownedPads[r :: string] then return true end
		end
		return false
	end
	return true
end

local function findNextAffordablePad(st)
	if not st.baseFolder then return nil, nil end
	local pads = st.baseFolder:FindFirstChild("Pads")
	if not pads then return nil, nil end
	local cash = st.isVirtual and st.cash or st.player.leaderstats.Cash.Value
	local gems = st.isVirtual and st.gems or st.player.leaderstats.Gems.Value
	for _, d in ipairs(GameConfig.BASE_PADS) do
		local p = pads:FindFirstChild(d.id)
		if p and not st.ownedPads[d.id] and padReqMet(st, d) and not p:GetAttribute("Purchased") then
			local bal = (d.currency == "Gems") and gems or cash
			if bal >= d.cost then return p, d end
		end
	end
	return nil, nil
end

local function findBestRoom(st, pos, maxReach)
	local cw = _G.CurrentWorld
	if not cw or not cw.blocksByTier then return nil end
	local nowEpoch = os.time()
	for t = math.min(5, maxReach), 1, -1 do
		local list = cw.blocksByTier[t]
		if list and #list > 0 then
			local best, bs = nil, -1
			for _, rm in ipairs(list) do
				local cd = (st.roomClearCd and st.roomClearCd[rm.id .. "_p"]) or 0
				if rm.clearPos and nowEpoch >= cd then
					local d = (rm.clearPos - pos).Magnitude
					local isFirst = not (st.playerClearedBlocks and st.playerClearedBlocks[rm.id])
					local sc = (isFirst and 2.5 or 1.0) / math.max(d, 10)
					if sc > bs then bs = sc; best = rm end
				end
			end
			if best then return best end
		end
	end
	return nil
end

local function logBotLine(tag, st)
	local owned = 0
	for _ in pairs(st.ownedPads) do owned += 1 end
	local cash = st.isVirtual and math.floor(st.cash) or st.player.leaderstats.Cash.Value
	local gems = st.isVirtual and math.floor(st.gems) or st.player.leaderstats.Gems.Value
	local cb = st.claimsByTier or { 0, 0, 0, 0, 0 }
	local pClr = 0
	for _, ok in pairs(st.playerClearedBlocks or {}) do if ok then pClr += 1 end end
	local mins = math.max(0.05, (os.clock() - startTime) / 60.0)
	local life = st.lifetimeCash or 0
	local pend = math.max(0, math.floor(math.sqrt(life / (GameConfig.ECONOMY.ASCEND_MIN_LIFETIME or 100000))) - (st.totalShardsEarned or 0))
	print(string.format("  %-10s T%d | pads=%2d/%d | $=%6d ◆=%3d | life=%7d (%5.0f$/m, %.1f◆/m) pend=%d★ | pClr=%2d | clones=%d/%d | clears=[T1:%d T2:%d T3:%d T4:%d T5:%d]",
		tag, _G.GetMaxPlayerTier(st), owned, #GameConfig.BASE_PADS, cash, gems, life, life / mins, gems / mins, pend, pClr,
		st.armyCount or 0, st.chamber.maxClones or 0, cb[1], cb[2], cb[3], cb[4], cb[5]))
end

local function runDiagnostics(pSt)
	local world = workspace:FindFirstChild("CloneWorld")
	local crystals = world and world:FindFirstChild("ActiveCrystals")
	local counts = { 0, 0, 0, 0, 0 }
	if crystals then
		for _, c in ipairs(crystals:GetChildren()) do
			local ti = c:GetAttribute("Tier") or 1
			if counts[ti] then counts[ti] += 1 end
		end
	end
	local ev = _G.ActiveEvent
	print(string.format("[TESTBOT %.0fs %s] live=[T1:%d T2:%d T3:%d T4:%d T5:%d] event=%s surge=%s",
		os.clock() - startTime, mode, counts[1], counts[2], counts[3], counts[4], counts[5],
		ev and ev.stormLabel or "none", ev and tostring(ev.surgeActive) or "false"))
	logBotLine("P1_You", pSt)
	local vetT1 = 0
	for _, rb in ipairs(rivalBots) do
		logBotLine(rb.name, rb.st)
		if _G.GetMaxPlayerTier(rb.st) >= 4 then vetT1 += (rb.st.claimsByTier[1] or 0) end
	end
	if mode == "stagger4x" and vetT1 > 5 and (pSt.claimsByTier[1] or 0) < 3 then
		warn(string.format("[TESTBOT] WARN ROOKIE STARVATION: Vet T4+ took %d T1 crystals while Rookie only got %d!", vetT1, pSt.claimsByTier[1] or 0))
	end
end

local function stepRival(rb, dt)
	local st = rb.st
	local root = rb.root
	local pad, padDef = findNextAffordablePad(st)
	if pad and padDef then
		local d = (pad.Position - root.Position).Magnitude
		if d > 5.0 then
			local step = math.min(d, (botSpeed == 4 and 240 or 60) * dt)
			root.CFrame = CFrame.new(root.Position + (pad.Position - root.Position).Unit * step)
		else
			_G.BuyPad(st, padDef.id, false)
		end
		return
	end
	local maxReach = _G.GetMaxPlayerTier(st)
	local tgt = findBestRoom(st, root.Position, maxReach)
	if tgt and tgt.clearPos then
		local toT = tgt.clearPos - root.Position
		local d = toT.Magnitude
		local spd = (26 + (st.hasDash and 12 or 0) + (st.hasLeap and 14 or 0) + (st.hasGrapple and 22 or 0)) * (botSpeed == 4 and 4.5 or 1.0)
		local step = math.min(d, spd * dt)
		if d > 0.1 then root.CFrame = CFrame.new(root.Position + toT.Unit * step) end
		if d <= 14.5 and _G.ClearRoom then
			_G.ClearRoom(st, tgt.id, "player")
		end
	end
end

RunService.Heartbeat:Connect(function(dt)
	if botSpeed <= 0 or not botOwner or not botOwner.Parent then return end
	local pSt = _G.TycoonState and _G.TycoonState[botOwner.UserId]
	local char = botOwner.Character
	local hrp = char and char:FindFirstChild("HumanoidRootPart")
	if not pSt or not hrp then return end

	if botSpeed == 4 and not triggeredEventSmoke and (os.clock() - startTime) >= 4.0 then
		triggeredEventSmoke = true
		if _G.SpawnCoreSurge then _G.SpawnCoreSurge(1) end
		if _G.TriggerRandomStorm then _G.TriggerRandomStorm() end
	end

	for _, rb in ipairs(rivalBots) do stepRival(rb, dt) end

	local now = os.clock()
	if (now - lastDiag) >= 5.0 then
		lastDiag = now
		runDiagnostics(pSt)
	end

	if lastLaunchCheck then
		if (now - lastLaunchCheck.t) < lastLaunchCheck.waitDur then return end
		local gainedY = hrp.Position.Y - lastLaunchCheck.startY
		local destErr = lastLaunchCheck.dest and (hrp.Position - lastLaunchCheck.dest).Magnitude or 0
		if gainedY >= 12 and (not lastLaunchCheck.dest or destErr <= 22) then
			print(string.format("[TESTBOT] LAUNCHER OK: %s +%.1f studs, destErr=%.1f", lastLaunchCheck.name, gainedY, destErr))
		else
			warn(string.format("[TESTBOT] LAUNCHER FAIL: %s gainedY=+%.1f destErr=%.1f", lastLaunchCheck.name, gainedY, destErr))
		end
		lastLaunchCheck = nil
	end

	-- Restored stuck watchdog on Player 1 bot character!
	if (hrp.Position - lastPos).Magnitude < 0.5 then
		stuckTimer += dt
		if stuckTimer >= 2.5 then
			stuckTimer = 0
			warn(string.format("[TESTBOT] P1 STUCK at (%.0f, %.0f, %.0f) T%d -> rescue arc", hrp.Position.X, hrp.Position.Y, hrp.Position.Z, _G.GetMaxPlayerTier(pSt)))
			local rescue = pSt.baseFolder and (pSt.baseFolder.Spawn.Position + Vector3.new(0, 6, 0)) or Vector3.new(0, 20, 0)
			LaunchPlayerRE:FireClient(botOwner, rescue, 0.5)
		end
	else
		stuckTimer = 0
	end
	lastPos = hrp.Position

	local pad, padDef = findNextAffordablePad(pSt)
	if pad and padDef then
		local d = (pad.Position - hrp.Position).Magnitude
		if d > 5.0 then
			local step = math.min(d, (botSpeed == 4 and 240 or 60) * dt)
			hrp.CFrame = CFrame.new(hrp.Position + (pad.Position - hrp.Position).Unit * step + Vector3.new(0, 0.2, 0))
		else
			hrp.CFrame = pad.CFrame + Vector3.new(0, 3.0, 0)
		end
		return
	end

	if pSt.baseFolder then
		for tier = 2, 5 do
			local ln = "Launcher_T" .. tier
			local cannon = pSt.baseFolder:FindFirstChild(ln)
			if cannon and not launcherTests[ln] then
				launcherTests[ln] = true
				local dest = _G.GetTierEntrancePos and _G.GetTierEntrancePos(tier) or nil
				local waitDur = (typeof(dest) == "Vector3") and (math.clamp((dest - cannon.Position).Magnitude / 220.0, 0.9, 2.7) + 0.4) or 1.8
				lastLaunchCheck = { name = ln, t = now, startY = hrp.Position.Y, dest = (typeof(dest) == "Vector3") and dest or nil, waitDur = waitDur }
				hrp.CFrame = cannon.CFrame + Vector3.new(0, 2.2, 0)
				return
			end
		end
	end

	local maxReach = _G.GetMaxPlayerTier(pSt)
	local tgt = findBestRoom(pSt, hrp.Position, maxReach)
	if tgt and tgt.clearPos then
		local toT = tgt.clearPos - hrp.Position
		local d = toT.Magnitude
		local spd = (26 + (pSt.hasDash and 12 or 0) + (pSt.hasLeap and 14 or 0) + (pSt.hasGrapple and 22 or 0)) * (botSpeed == 4 and 4.5 or 1.0)
		local step = math.min(d, spd * dt)
		if d > 0.1 then hrp.CFrame = CFrame.new(hrp.Position + toT.Unit * step) end
		if d <= 14.5 and _G.ClearRoom then
			_G.ClearRoom(pSt, tgt.id, "player")
		end
	end
end)
