--!strict
-- 4-Bot Simultaneous QA Playtest Harness (10x 4-biome world + Events + Watchdog + Pacing Telemetry):
--   - "sync4x":    All 4 bases start fresh at T1 ($0), 4x QA speed
--   - "stagger4x": Vet(T5), Mid(T3), Low(T2), Rookie(Player1 @ T1 $0) — checks NO rookie starvation!
--   - "sync1x":    All 4 start fresh at T1 ($0), realistic 1x speed
-- Restores Player 1 stuck watchdog & triggers Core Surge / Storm smoke test during 4x runs.
-- Wave 3 telemetry: milestone pacing assertions (scaled by botSpeed), Hub & RecallToBase bank
-- tracking, high-heat (>=0.9) ratio tracking, and 12.0s post-bank Flow-grace verification.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local GameConfig = require(ReplicatedStorage.Shared.GameConfig)

local IS_QA_ALLOWED = RunService:IsStudio()

-- All three mirror authoritative values in CrystalManager.server.luau (kept local because
-- GameConfig.luau is outside task scope and no shared constant export exists).
-- FLOW_POST_BANK_GRACE and FLOW_IDLE_DECAY use unscaled os.clock() timestamps.
-- Heartbeat observations cannot prove a transition was continuous across a long sample gap.
local MAX_OBSERVATION_GAP = 0.5
local CLOCK_EPSILON = 1e-6
local FLOW_POST_BANK_GRACE = 12.0
local FLOW_IDLE_DECAY = 6.5
-- Heuristic bank detection floor: mirrors CrystalManager.server.luau bankStreak unbankedHeat reset vs Abyss half-drop.
local MIN_BANKABLE_HEAT = 0.14

type PendingFlowGrace = {
	bankId: number,
	bankAt: number,
	expectedGraceUntil: number,
	activitySeen: boolean,
	markerChanged: boolean,
	observationGap: boolean,
	minFlow: number,
	tier: number,
}

type LaunchCheck = {
	name: string,
	t: number,
	startY: number,
	dest: Vector3?,
	waitDur: number,
}

type ChamberActiveEntry = {
	model: Instance?,
}

type ChamberState = {
	active: { ChamberActiveEntry }?,
	maxClones: number?,
}

type PlayerState = {
	isVirtual: boolean?,
	cash: number?,
	gems: number?,
	player: Player?,
	ownedPads: { [string]: boolean? }?,
	unbankedHeat: number?,
	flowStacks: number?,
	flowGraceUntil: number?,
	lastFlowTime: number?,
	lastRecall: number?,
	dataLoaded: boolean?,
	lifetimeCash: number?,
	onHub: boolean?,
	baseFolder: Instance?,
	chamber: ChamberState?,
	roomClearCd: { [string]: number? }?,
	playerClearedBlocks: { [string]: boolean? }?,
	claimsByTier: { [number]: number? }?,
	armyCount: number?,
	totalShardsEarned: number?,
	ascensionCount: number?,
	hasDash: boolean?,
	hasLeap: boolean?,
	hasGrapple: boolean?,
}

type PadDef = GameConfig.PadDef

type RoomInfo = {
	id: string,
	clearPos: Vector3?,
}
type WorldInfo = {
	blocksByTier: { [number]: { RoomInfo } }?,
}
type BankSnapshot = {
	state: PlayerState,
	at: number,
	heat: number,
	flow: number,
	cash: number,
	lifetime: number,
	onHub: boolean?,
	tier: number,
	lastRecall: number?,
	lastFlowTime: number?,
	graceUntil: number?,
	graceMalformed: boolean,
	ascensionCount: number?,
	totalShardsEarned: number?,
}

type RivalBot = {
	id: number,
	name: string,
	st: PlayerState,
	model: Model,
	root: Part,
}

local function ensureFolder(parent: Instance, name: string): Folder
	local existing = parent:FindFirstChild(name)
	if existing and existing:IsA("Folder") then
		return existing
	end
	local folder = Instance.new("Folder")
	folder.Name = name
	folder.Parent = parent
	return folder
end

local function ensureRemoteEvent(parent: Folder, name: string): RemoteEvent
	local existing = parent:FindFirstChild(name)
	if existing and existing:IsA("RemoteEvent") then
		return existing
	end
	local re = Instance.new("RemoteEvent")
	re.Name = name
	re.Parent = parent
	return re
end

local remotes: Folder = ensureFolder(ReplicatedStorage, "Remotes")
local ToggleBotRE: RemoteEvent = ensureRemoteEvent(remotes, "ToggleBot")
local LaunchPlayerRE: RemoteEvent = ensureRemoteEvent(remotes, "LaunchPlayer")

local mode: string = "off"
local botSpeed: number = 0
local botOwner: Player? = nil
local rivalBots: { RivalBot } = {}
local startTime: number = 0
local lastDiag: number = 0
local lastLaunchCheck: LaunchCheck? = nil
local launcherTests: { [string]: boolean } = {}
local stuckTimer: number = 0
local lastPos: Vector3 = Vector3.zero
local triggeredEventSmoke: boolean = false

-- Wave 3 pacing & risk-reward telemetry state
local milestoneReported: { [string]: boolean } = {}
local milestoneWarnedOverdue: { [string]: boolean } = {}
local milestoneTimes: { [string]: number } = {}
local firstBankTime: number? = nil
local firstClonePadTime: number? = nil
local firstAnyPadTime: number? = nil

local prevBankSnapshot: BankSnapshot? = nil
local lastChar: Model? = nil

local totalBanks: number = 0
local hubBanks: number = 0
local recallBanks: number = 0
local unknownBanks: number = 0
local highHeatBanks: number = 0
local t2PlusBanks: number = 0
local t2PlusHighHeatBanks: number = 0
local t2PlusHubBanks: number = 0
local t2PlusHubHighHeatBanks: number = 0
local flowPreservedCount: number = 0
local flowPartialDropCount: number = 0
local flowWipeCount: number = 0
local flowGraceVerifiedCount: number = 0
local flowGraceEarlyDropCount: number = 0
local flowGraceDropEvents: number = 0
local flowGraceCancelledCount: number = 0
local flowGraceInvalidCount: number = 0
local flowGraceInconclusiveCount: number = 0
local flowAtBankInconclusiveCount: number = 0
local flowExpiredBeforeBankCount: number = 0
local pendingFlowGraces: { PendingFlowGrace } = {}
local lastHighHeatWarnHubBankCount: number = 0
local nonFreshStart: boolean = false
local startBaselineChecked: boolean = false

local function readNumericValue(obj: Instance?): number?
	if obj and obj:IsA("IntValue") then
		return obj.Value
	elseif obj and obj:IsA("NumberValue") then
		return obj.Value
	end
	return nil
end

local function getPlayerTier(st: PlayerState): number
	local getTier = _G.GetMaxPlayerTier :: ((PlayerState) -> number?)?
	if getTier then
		return getTier(st) or 1
	end
	return 1
end

local function getPlayerCash(st: PlayerState): number
	if st.isVirtual then
		return st.cash or 0
	end
	local plr = st.player
	local ls = plr and plr:FindFirstChild("leaderstats")
	local cashObj = ls and ls:FindFirstChild("Cash")
	local cashVal = readNumericValue(cashObj)
	if cashVal ~= nil then
		return cashVal
	end
	return st.cash or 0
end

local function countOwnedPads(st: PlayerState): number
	local owned = 0
	if st.ownedPads then
		for _, v in pairs(st.ownedPads) do
			if v then owned += 1 end
		end
	end
	return owned
end

-- NOTE: Server ROOM_CLEAR_CD_PLAYER (20.0s os.time()) is unscaled during 4x runs.
local function getEquivElapsedSec(): number
	if startTime <= 0 or botSpeed <= 0 then
		return 0
	end
	return math.max(0, (os.clock() - startTime) * botSpeed)
end

local function formatMilestoneTime(key: string, useMinutes: boolean): string
	local t = milestoneTimes[key]
	if t == nil then
		return "pending"
	end
	if useMinutes then
		return string.format("%.1fm", t / 60.0)
	end
	return string.format("%.1fs", t)
end

local function clearPrevSnapshots(): ()
	prevBankSnapshot = nil
end

local function finiteTimestamp(value: number?): number?
	if type(value) == "number" and value == value and math.abs(value) < math.huge then
		return value
	end
	return nil
end

local function insideSample(value: number?, oldAt: number, now: number): boolean
	return value ~= nil and value >= oldAt - CLOCK_EPSILON and value <= now + CLOCK_EPSILON
end

-- CrystalManager expires an existing chain before arming a new bank grace.
-- Report expiry only when it is provable even with the sampled time interval.
local function previousFlowExpiry(snapshot: BankSnapshot): number?
	local activity = snapshot.lastFlowTime
	if snapshot.graceMalformed then return nil end
	if activity == nil or activity > snapshot.at + CLOCK_EPSILON then return nil end
	local grace = snapshot.graceUntil
	if grace ~= nil then return math.max(grace, activity + FLOW_POST_BANK_GRACE) end
	return activity + FLOW_IDLE_DECAY
end

local function cancelPendingFlowGraces(reason: string): ()
	if #pendingFlowGraces > 0 then
		local count = #pendingFlowGraces
		flowGraceCancelledCount += count
		warn(string.format("[TESTBOT] Flow grace checks cancelled (%d) due to %s", count, reason))
		pendingFlowGraces = {}
	end
end

local function resetTelemetry(): ()
	milestoneReported = {}
	milestoneWarnedOverdue = {}
	milestoneTimes = {}
	firstBankTime = nil
	firstClonePadTime = nil
	firstAnyPadTime = nil

	clearPrevSnapshots()
	lastChar = nil

	totalBanks = 0
	hubBanks = 0
	recallBanks = 0
	unknownBanks = 0
	highHeatBanks = 0
	t2PlusBanks = 0
	t2PlusHighHeatBanks = 0
	t2PlusHubBanks = 0
	t2PlusHubHighHeatBanks = 0
	flowPreservedCount = 0
	flowPartialDropCount = 0
	flowWipeCount = 0
	flowGraceVerifiedCount = 0
	flowGraceEarlyDropCount = 0
	flowGraceDropEvents = 0
	flowGraceCancelledCount = 0
	flowGraceInvalidCount = 0
	flowGraceInconclusiveCount = 0
	flowAtBankInconclusiveCount = 0
	flowExpiredBeforeBankCount = 0
	pendingFlowGraces = {}
	lastHighHeatWarnHubBankCount = 0
	nonFreshStart = false
	startBaselineChecked = false
end

-- Core-loop engagement metric is confirmed Hub banks during T2+ play.
-- Recall and uncertain routes are supplemental only; they cannot pass the gate.
local function getHubEngagement(): (string, string, number?)
	if t2PlusHubBanks == 0 then
		return "INCONCLUSIVE (no confirmed T2+ Hub banks)", "n/a", nil
	end
	local pct = t2PlusHubHighHeatBanks / t2PlusHubBanks * 100.0
	local status = "INCONCLUSIVE (fewer than 5 confirmed T2+ Hub banks)"
	if t2PlusHubBanks >= 5 then
		if pct >= 30.0 then status = "PASS"
		elseif pct < 10.0 then status = "WARN"
		else status = "LOW" end
	end
	return status, string.format("%.1f%%", pct), pct
end

local function printPacingLine(equivSec: number, emitRatioWarn: boolean): ()
	local equivMin = equivSec / 60.0
	local overallRatioPct = (totalBanks > 0) and (highHeatBanks / totalBanks * 100.0) or 0.0
	local hubStatus, hubPctText, hubPct = getHubEngagement()
	print(string.format("[TESTBOT PACING %.1fs equiv / %.2fm] banks=%d (hub=%d recall=%d unk=%d, highHeat>=0.9: %d, %.1f%%) | T2+ all routes (supplemental): highHeat=%d/%d | T2+ confirmed Hub engagement: highHeat=%d/%d, %s [%s, target>=30%%] | flowGrace: preserved=%d partial=%d wiped=%d graceOk=%d graceFail=%d dropEvents=%d graceCancelled=%d graceInvalid=%d graceInconclusive=%d gracePending=%d expiredPreBank=%d flowAtBankInconclusive=%d",
		equivSec, equivMin, totalBanks, hubBanks, recallBanks, unknownBanks, highHeatBanks, overallRatioPct,
		t2PlusHighHeatBanks, t2PlusBanks, t2PlusHubHighHeatBanks, t2PlusHubBanks, hubPctText, hubStatus,
		flowPreservedCount, flowPartialDropCount, flowWipeCount, flowGraceVerifiedCount, flowGraceEarlyDropCount, flowGraceDropEvents, flowGraceCancelledCount, flowGraceInvalidCount, flowGraceInconclusiveCount, #pendingFlowGraces, flowExpiredBeforeBankCount, flowAtBankInconclusiveCount))
	if emitRatioWarn and t2PlusHubBanks >= 5 and hubPct ~= nil and hubPct < 10.0
		and (lastHighHeatWarnHubBankCount == 0 or (t2PlusHubBanks - lastHighHeatWarnHubBankCount) >= 5) then
		lastHighHeatWarnHubBankCount = t2PlusHubBanks
		warn(string.format("[TESTBOT] WARN LOW HIGH-HEAT HUB BANK RATIO: T2+ confirmed Hub high-heat (>=0.9) banks %d/%d (%.1f%% < 10%% warn threshold)",
			t2PlusHubHighHeatBanks, t2PlusHubBanks, hubPct))
	end
end

local function checkMilestones(ownedCount: number, equivSec: number): ()
	local equivMin = equivSec / 60.0
	local nfTag = nonFreshStart and "[NON-FRESH] " or ""
	local cdNote = (botSpeed > 1) and "; roomCdUnscaled" or ""

	-- 1. First Hub/Recall Bank & First Clone Pad (chamber_unlock specifically; pass <= 90s, warn > 150s)
	if not milestoneReported.first_bank_and_pad then
		if firstBankTime ~= nil and firstClonePadTime ~= nil then
			milestoneReported.first_bank_and_pad = true
			milestoneTimes.first_bank_and_pad = equivSec
			local anyPadInfo = ""
			if firstAnyPadTime ~= nil then
				anyPadInfo = string.format(", anyPad=%.1fs", firstAnyPadTime)
			end
			if equivSec <= 90 then
				print(string.format("%s[TESTBOT MILESTONE OK] First Bank (Hub/Recall) & First Clone Pad: %.1fs equiv (pass <= 90s; bank=%.1fs, clonePad=%.1fs%s)",
					nfTag, equivSec, firstBankTime, firstClonePadTime, anyPadInfo))
			elseif equivSec <= 150 then
				print(string.format("%s[TESTBOT MILESTONE LATE] First Bank (Hub/Recall) & First Clone Pad: %.1fs equiv (above 90s target, <= 150s warn threshold; bank=%.1fs, clonePad=%.1fs%s)",
					nfTag, equivSec, firstBankTime, firstClonePadTime, anyPadInfo))
			else
				warn(string.format("%s[TESTBOT MILESTONE WARN] First Bank (Hub/Recall) & First Clone Pad: %.1fs equiv (> 150s threshold; bank=%.1fs, clonePad=%.1fs%s)",
					nfTag, equivSec, firstBankTime, firstClonePadTime, anyPadInfo))
			end
		elseif not milestoneWarnedOverdue.first_bank_and_pad and equivSec > 150 then
			milestoneWarnedOverdue.first_bank_and_pad = true
			warn(string.format("%s[TESTBOT MILESTONE WARN] First Bank (Hub/Recall) & First Clone Pad OVERDUE at %.1fs equiv (> 150s; bank=%s, clonePad=%s, anyPad=%s)",
				nfTag, equivSec, tostring(firstBankTime ~= nil), tostring(firstClonePadTime ~= nil), tostring(firstAnyPadTime ~= nil)))
		end
	end

	-- Stage 2/3/4 thresholds (3, 15, 29 pads) come from the Phase 2 Wave 3 design doc.
	-- 2. Stage 2 Transformation (OwnedPadCount >= 3; pass <= 5m / 300s, warn > 8m / 480s)
	if not milestoneReported.stage_2 then
		if ownedCount >= 3 then
			milestoneReported.stage_2 = true
			milestoneTimes.stage_2 = equivSec
			if equivSec <= 300 then
				print(string.format("%s[TESTBOT MILESTONE OK] Stage 2 Transformation (pads=%d): %.2fm / %.1fs equiv (pass <= 5m)",
					nfTag, ownedCount, equivMin, equivSec))
			elseif equivSec <= 480 then
				print(string.format("%s[TESTBOT MILESTONE LATE] Stage 2 Transformation (pads=%d): %.2fm / %.1fs equiv (above 5m target, <= 8m warn threshold)",
					nfTag, ownedCount, equivMin, equivSec))
			else
				warn(string.format("%s[TESTBOT MILESTONE WARN] Stage 2 Transformation (pads=%d): %.2fm / %.1fs equiv (> 8m threshold%s)",
					nfTag, ownedCount, equivMin, equivSec, cdNote))
			end
		elseif not milestoneWarnedOverdue.stage_2 and equivSec > 480 then
			milestoneWarnedOverdue.stage_2 = true
			warn(string.format("%s[TESTBOT MILESTONE WARN] Stage 2 Transformation OVERDUE at %.2fm / %.1fs equiv (pads=%d < 3, > 8m threshold%s)",
				nfTag, equivMin, equivSec, ownedCount, cdNote))
		end
	end

	-- 3. Stage 3 Transformation (OwnedPadCount >= 15; pass <= 25m / 1500s, warn > 40m / 2400s)
	if not milestoneReported.stage_3 then
		if ownedCount >= 15 then
			milestoneReported.stage_3 = true
			milestoneTimes.stage_3 = equivSec
			if equivSec <= 1500 then
				print(string.format("%s[TESTBOT MILESTONE OK] Stage 3 Transformation (pads=%d): %.2fm / %.1fs equiv (pass <= 25m)",
					nfTag, ownedCount, equivMin, equivSec))
			elseif equivSec <= 2400 then
				print(string.format("%s[TESTBOT MILESTONE LATE] Stage 3 Transformation (pads=%d): %.2fm / %.1fs equiv (above 25m target, <= 40m warn threshold)",
					nfTag, ownedCount, equivMin, equivSec))
			else
				warn(string.format("%s[TESTBOT MILESTONE WARN] Stage 3 Transformation (pads=%d): %.2fm / %.1fs equiv (> 40m threshold%s)",
					nfTag, ownedCount, equivMin, equivSec, cdNote))
			end
		elseif not milestoneWarnedOverdue.stage_3 and equivSec > 2400 then
			milestoneWarnedOverdue.stage_3 = true
			warn(string.format("%s[TESTBOT MILESTONE WARN] Stage 3 Transformation OVERDUE at %.2fm / %.1fs equiv (pads=%d < 15, > 40m threshold%s)",
				nfTag, equivMin, equivSec, ownedCount, cdNote))
		end
	end

	-- 4. Stage 4 Transformation (OwnedPadCount >= 29; pass 35-65m / 2100-3900s, warn > 90m / 5400s)
	if not milestoneReported.stage_4 then
		if ownedCount >= 29 then
			milestoneReported.stage_4 = true
			milestoneTimes.stage_4 = equivSec
			if equivSec < 2100 then
				print(string.format("%s[TESTBOT MILESTONE FAST] Stage 4 Transformation (pads=%d): %.2fm / %.1fs equiv (fast / ahead of 35-65m window)",
					nfTag, ownedCount, equivMin, equivSec))
			elseif equivSec <= 3900 then
				print(string.format("%s[TESTBOT MILESTONE OK] Stage 4 Transformation (pads=%d): %.2fm / %.1fs equiv (pass 35-65m window)",
					nfTag, ownedCount, equivMin, equivSec))
			elseif equivSec <= 5400 then
				print(string.format("%s[TESTBOT MILESTONE LATE] Stage 4 Transformation (pads=%d): %.2fm / %.1fs equiv (above 65m window, <= 90m warn threshold)",
					nfTag, ownedCount, equivMin, equivSec))
			else
				warn(string.format("%s[TESTBOT MILESTONE WARN] Stage 4 Transformation (pads=%d): %.2fm / %.1fs equiv (> 90m threshold%s)",
					nfTag, ownedCount, equivMin, equivSec, cdNote))
			end
		elseif not milestoneWarnedOverdue.stage_4 and equivSec > 5400 then
			milestoneWarnedOverdue.stage_4 = true
			warn(string.format("%s[TESTBOT MILESTONE WARN] Stage 4 Transformation OVERDUE at %.2fm / %.1fs equiv (pads=%d < 29, > 90m threshold%s)",
				nfTag, equivMin, equivSec, ownedCount, cdNote))
		end
	end
end

-- Pacing and passive bank observations track Player 1 only. The sampled heat/payout
-- transition is a heuristic, not an authoritative event log; observations can miss
-- or coalesce events, so a route/timestamp that samples cannot resolve remains unknown.
local function trackBankingAndMilestones(pSt: PlayerState, char: Model, hrp: BasePart, equivSec: number, now: number): ()
	local killFloorY = GameConfig.MAP.KILL_FLOOR_Y or 2.0
	local hum = char:FindFirstChildOfClass("Humanoid")
	if (hum and hum.Health <= 0) or hrp.Position.Y <= killFloorY + 2.2 or pSt.dataLoaded == false then
		cancelPendingFlowGraces("character death, abyss, or unloaded state")
		clearPrevSnapshots()
		return
	end
	local previous = prevBankSnapshot
	if previous and (previous.state ~= pSt or now < previous.at) then
		cancelPendingFlowGraces("state or clock reset")
		clearPrevSnapshots()
		previous = nil
	end
	local current: BankSnapshot = {
		state = pSt, at = now, heat = pSt.unbankedHeat or 0, flow = pSt.flowStacks or 0,
		cash = getPlayerCash(pSt), lifetime = pSt.lifetimeCash or 0, onHub = pSt.onHub,
		tier = getPlayerTier(pSt), lastRecall = finiteTimestamp(pSt.lastRecall),
		lastFlowTime = finiteTimestamp(pSt.lastFlowTime), graceUntil = finiteTimestamp(pSt.flowGraceUntil),
		graceMalformed = pSt.flowGraceUntil ~= nil and finiteTimestamp(pSt.flowGraceUntil) == nil,
		ascensionCount = finiteTimestamp(pSt.ascensionCount),
		totalShardsEarned = finiteTimestamp(pSt.totalShardsEarned),
	}
	-- AscendNow deliberately clears Flow and grace in place, without respawning
	-- the owner or replacing their TycoonState. It increments both durable
	-- server-side counters before the reset; each ascent grants >=1 shard.
	-- Compare scalar snapshots, not the mutable shared PlayerState reference.
	-- Requiring both counters to advance avoids masking an ordinary Flow drop
	-- just because the player's tier, cash or pads changed.
	if previous and previous.ascensionCount ~= nil and current.ascensionCount ~= nil
		and previous.totalShardsEarned ~= nil and current.totalShardsEarned ~= nil then
		local ascents = current.ascensionCount - previous.ascensionCount
		local shards = current.totalShardsEarned - previous.totalShardsEarned
		if ascents > 0 and ascents % 1 == 0 and shards >= ascents and shards % 1 == 0 then
			cancelPendingFlowGraces("authoritative ascension reset")
			clearPrevSnapshots()
			previous = nil
		end
	end
	local gap = previous == nil or now - previous.at > MAX_OBSERVATION_GAP + CLOCK_EPSILON

	-- Only a fresh marker can establish a bank time: armFlowGrace sets both
	-- lastFlowTime and flowGraceUntil to the bank's wall-clock time (+12).
	-- A later ability may advance lastFlowTime, so it proves activity, not idle grace.
	local isBank = false
	local recallAt: number? = nil
	local markerBankAt: number? = nil
	if previous then
		isBank = previous.heat >= MIN_BANKABLE_HEAT and current.heat <= 0.001
			and (current.lifetime > previous.lifetime or current.cash > previous.cash)
		local stamp = current.lastRecall
		if stamp ~= nil and previous.lastRecall ~= nil and stamp > previous.lastRecall
			and insideSample(stamp, previous.at, now) then
			recallAt = stamp
		end
		local untilStamp = current.graceUntil
		local activity = current.lastFlowTime
		if isBank and untilStamp ~= nil and untilStamp ~= previous.graceUntil and activity ~= nil then
			local inferred = untilStamp - FLOW_POST_BANK_GRACE
			if insideSample(inferred, previous.at, now)
				and activity >= inferred - CLOCK_EPSILON and activity <= now + CLOCK_EPSILON then
				markerBankAt = inferred
			end
		end
	end
	-- Existing windows: retain overlapping windows for actual early-drop detection,
	-- but later activity/banks confound certification of an uninterrupted idle grace.
	-- A drop observed only after the deadline may have occurred on either side.
	if #pendingFlowGraces > 0 then
		local kept: { PendingFlowGrace } = {}
		local hadEarlyDrop = false
		for _, entry in ipairs(pendingFlowGraces) do
			local deadline = entry.expectedGraceUntil
			local elapsed = now - entry.bankAt
			local activity = current.lastFlowTime
			entry.observationGap = entry.observationGap or gap
			entry.markerChanged = entry.markerChanged or current.graceUntil ~= deadline
			entry.activitySeen = entry.activitySeen
				or activity == nil or math.abs(activity - entry.bankAt) > CLOCK_EPSILON
			if current.flow < entry.minFlow and now < deadline then
				flowGraceEarlyDropCount += 1
				hadEarlyDrop = true
				warn(string.format("[TESTBOT] WARN FLOW GRACE DROPPED EARLY: bank #%d (T%d) %d -> %d after %.3fs (<12s)", entry.bankId, entry.tier, entry.minFlow, current.flow, elapsed))
			elseif now < deadline and (current.graceUntil == nil or current.graceUntil < deadline - CLOCK_EPSILON) then
				flowGraceInvalidCount += 1
				warn(string.format("[TESTBOT] WARN FLOW GRACE MARKER LOST/SHORTENED: bank #%d (T%d) after %.3fs", entry.bankId, entry.tier, elapsed))
			elseif now >= deadline then
				if current.flow >= entry.minFlow and not entry.activitySeen and not entry.observationGap
					and not entry.markerChanged and current.graceUntil == deadline then
					flowGraceVerifiedCount += 1
				else
					flowGraceInconclusiveCount += 1
					print(string.format("[TESTBOT] FLOW GRACE INCONCLUSIVE: bank #%d (activity=%s markerChanged=%s sampleGap=%s flow=%d marker=%s; observed through %.3fs)",
						entry.bankId, tostring(entry.activitySeen), tostring(entry.markerChanged), tostring(entry.observationGap), current.flow, tostring(current.graceUntil), elapsed))
				end
			else
				table.insert(kept, entry)
			end
		end
		if hadEarlyDrop then flowGraceDropEvents += 1 end
		pendingFlowGraces = kept
	end

	if previous and isBank then
		totalBanks += 1
		-- RecallToBase records lastRecall before bankStreak, while onHub is only
		-- refreshed in the 0.5s loop. Off-hub alone is not proof of a Recall.
		-- With a long observation gap, only matching bank/Recall timestamps
		-- identify the same event. Conflicting timestamps or a marker-less
		-- Recall sampled on the Hub remain unknown (Hub bank could precede Recall).
		local observedRecall = recallAt ~= nil and (markerBankAt == nil and not gap and current.onHub == false
			or markerBankAt ~= nil and math.abs(recallAt - markerBankAt) <= CLOCK_EPSILON)
		local observedHub = recallAt == nil and current.onHub == true and previous.lastRecall ~= nil
			and previous.lastRecall == current.lastRecall and not gap
		if observedRecall then
			recallBanks += 1
		elseif observedHub then
			hubBanks += 1
		else
			unknownBanks += 1
		end
		-- The first-bank milestone specifies Hub/Recall; unknown observations
		-- are included in sampled bank totals, not a confirmed-route milestone.
		if firstBankTime == nil and (observedRecall or observedHub) then firstBankTime = equivSec end
		local isHighHeat = previous.heat >= 0.9
		if isHighHeat then highHeatBanks += 1 end
		local tier = previous.tier
		if tier >= 2 then
			t2PlusBanks += 1
			if isHighHeat then t2PlusHighHeatBanks += 1 end
			if observedHub then
				t2PlusHubBanks += 1
				if isHighHeat then t2PlusHubHighHeatBanks += 1 end
			end
		end
		if previous.flow > 0 then
			local expiry = previousFlowExpiry(previous)
			local exactBankAt = markerBankAt or recallAt
			local latestPossibleBank = exactBankAt or now
			local earliestPossibleBank = exactBankAt or previous.at
			local activeAtBank = expiry ~= nil and expiry >= latestPossibleBank and not gap
			local expiredBefore = expiry ~= nil and expiry < earliestPossibleBank and not gap
				and current.lastFlowTime == previous.lastFlowTime
			if expiredBefore and current.flow == 0 then
				flowExpiredBeforeBankCount += 1
				print(string.format("[TESTBOT] FLOW EXPIRED BEFORE BANK #%d (normal idle expiry)", totalBanks))
			elseif not activeAtBank then
				flowAtBankInconclusiveCount += 1
				print(string.format("[TESTBOT] FLOW AT BANK INCONCLUSIVE: bank #%d (expiry boundary or observation gap)", totalBanks))
			elseif current.flow == 0 then
				flowWipeCount += 1
				warn(string.format("[TESTBOT] WARN FLOW WIPE ON BANK: %d -> 0 bank #%d (T%d)", previous.flow, totalBanks, tier))
			elseif current.flow < previous.flow then
				flowPartialDropCount += 1
				warn(string.format("[TESTBOT] WARN PARTIAL FLOW DROP ON BANK: %d -> %d bank #%d (T%d)", previous.flow, current.flow, totalBanks, tier))
			else
				flowPreservedCount += 1
			end
			-- Validate marker eligibility separately from observed stack count.
			-- A missing, stale, short, or future marker must never enter graceOk.
			if current.flow > 0 then
				if recallAt ~= nil and markerBankAt ~= nil and math.abs(recallAt - markerBankAt) > CLOCK_EPSILON then
					-- A Hub bank and heatless Recall could occur in one observation.
					-- Do not call a valid marker malformed or attach it to the wrong event.
					flowGraceInconclusiveCount += 1
					print(string.format("[TESTBOT] FLOW GRACE INCONCLUSIVE: bank #%d (T%d) conflicting Recall and marker times", totalBanks, tier))
				elseif current.graceUntil == nil or markerBankAt == nil then
					if activeAtBank then
						flowGraceInvalidCount += 1
						warn(string.format("[TESTBOT] WARN INVALID FLOW GRACE MARKER: bank #%d (T%d) graceUntil=%s", totalBanks, tier, tostring(pSt.flowGraceUntil)))
					else
						flowGraceInconclusiveCount += 1
						print(string.format("[TESTBOT] FLOW GRACE INCONCLUSIVE: bank #%d (T%d) marker/chain ambiguous", totalBanks, tier))
					end
				elseif activeAtBank and current.graceUntil ~= nil and current.lastFlowTime ~= nil then
					table.insert(pendingFlowGraces, {
						bankId = totalBanks, bankAt = markerBankAt, expectedGraceUntil = current.graceUntil,
						minFlow = current.flow, tier = tier, activitySeen = current.lastFlowTime > markerBankAt + CLOCK_EPSILON,
						markerChanged = false, observationGap = gap,
					})
				else
					flowGraceInconclusiveCount += 1
					print(string.format("[TESTBOT] FLOW GRACE INCONCLUSIVE: bank #%d (T%d) eligibility unproven", totalBanks, tier))
				end
			end
		elseif current.flow > 0 then
			-- The chain may have started between samples before or after banking.
			flowAtBankInconclusiveCount += 1
			flowGraceInconclusiveCount += 1
			print(string.format("[TESTBOT] FLOW GRACE INCONCLUSIVE: bank #%d (T%d) chain began between observations", totalBanks, tier))
		end
	end
	prevBankSnapshot = current

	local ownedCount = countOwnedPads(pSt)
	if firstAnyPadTime == nil and ownedCount >= 1 then
		firstAnyPadTime = equivSec
	end
	if firstClonePadTime == nil and pSt.ownedPads and pSt.ownedPads.chamber_unlock == true then
		firstClonePadTime = equivSec
	end

	checkMilestones(ownedCount, equivSec)
end

local function clearRivals(): ()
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

local function makeRivalAvatar(name: string, color: Color3, spawnPos: Vector3): (Model, Part)
	local m: Model = Instance.new("Model")
	m.Name = name
	m.Parent = workspace
	local root: Part = Instance.new("Part")
	root.Name = "HumanoidRootPart"; root.Size = Vector3.new(2.6, 4.2, 1.8)
	root.Anchored = true; root.CanCollide = false
	root.Color = color; root.Material = Enum.Material.Neon
	root.CFrame = CFrame.new(spawnPos)
	root.Parent = m
	local bb: BillboardGui = Instance.new("BillboardGui")
	bb.Size = UDim2.new(0, 140, 0, 28); bb.StudsOffset = Vector3.new(0, 3.8, 0)
	bb.Parent = root
	local tl: TextLabel = Instance.new("TextLabel")
	tl.Size = UDim2.fromScale(1, 1); tl.BackgroundTransparency = 1
	tl.Font = Enum.Font.GothamBlack; tl.TextScaled = true; tl.TextColor3 = color
	tl.TextStrokeTransparency = 0.2; tl.Text = name
	tl.Parent = bb
	return m, root
end

local function presetStateToTier(st: PlayerState, presetTier: number): ()
	if presetTier <= 1 then return end
	local maxCash: { [number]: number } = { [2] = 1200, [3] = 12000, [4] = 60000, [5] = math.huge }
	for _, d in ipairs(GameConfig.BASE_PADS :: { PadDef }) do
		local ok: boolean = false
		if presetTier >= 5 then
			ok = (d.currency == "Cash") or (d.id == "launcher_t5") or (d.id == "chamber_tier_apex")
		else
			ok = (d.currency == "Cash") and (d.cost <= maxCash[presetTier])
		end
		if ok and _G.BuyPad then _G.BuyPad(st, d.id, true) end
	end
end

local function spawnRivals(staggered: boolean): ()
	clearRivals()
	local cloneWorld = workspace:FindFirstChild("CloneWorld")
	local bases = cloneWorld and cloneWorld:FindFirstChild("Bases")
	if not bases then return end
	local specs: { { name: string, tier: number, col: Color3 } } = staggered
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
	local idx: number = 1
	for _, bf in ipairs(bases:GetChildren()) do
		if (bf:GetAttribute("OwnerUserId") or 0) == 0 and idx <= #specs then
			local sp = specs[idx]
			local fakeId: number = -100 - idx
			bf:SetAttribute("OwnerUserId", fakeId)
			local st: PlayerState? = _G.NewTycoonState and _G.NewTycoonState(nil, sp.name, bf, true) or nil
			if st then
				if _G.TycoonState then _G.TycoonState[fakeId] = st end
				if _G.RefreshPadVisibility then _G.RefreshPadVisibility(st) end
				if _G.UpdateChamberVisual then _G.UpdateChamberVisual(st) end
				presetStateToTier(st, sp.tier)
				local spawnObj = bf:FindFirstChild("Spawn")
				local spawnPos: Vector3 = (spawnObj and spawnObj:IsA("BasePart"))
					and (spawnObj.Position + Vector3.new(0, 4, 0))
					or Vector3.new(0, 20, 0)
				local m: Model, root: Part = makeRivalAvatar(sp.name, sp.col, spawnPos)
				table.insert(rivalBots, { id = fakeId, name = sp.name, st = st, model = m, root = root })
			end
			idx += 1
		end
	end
end

local function stopBotSession(printSummary: boolean): ()
	local wasActive = (mode ~= "off" and startTime > 0 and botSpeed > 0)
	if mode == "off" and not wasActive and #rivalBots == 0 then
		return
	end
	if printSummary and wasActive then
		local prevMode = mode
		local prevSpeed = botSpeed
		local finalEquivSec = getEquivElapsedSec()
		printPacingLine(finalEquivSec, false)
		local pSt = botOwner and _G.TycoonState and _G.TycoonState[botOwner.UserId]
		local lastSt = pSt or (prevBankSnapshot and prevBankSnapshot.state)
		local ownedCount = lastSt and countOwnedPads(lastSt) or 0
		local tier = lastSt and getPlayerTier(lastSt) or 1
		local hubStatus, hubPctText = getHubEngagement()
		local flags = ""
		if nonFreshStart then
			flags ..= " [NON-FRESH]"
		end
		if prevSpeed > 1 then
			flags ..= " roomCdUnscaled=true"
		end
		print(string.format("[TESTBOT SUMMARY] mode=%s speed=%dx%s elapsed=%.1fs equiv=%.1fs (%.2fm) | P1 T%d pads=%d/%d | banks=%d (hub=%d recall=%d unk=%d) T2+ all routes (supplemental) highHeat=%d/%d | T2+ confirmed Hub engagement highHeat=%d/%d (%s [%s]) | flowPreserved=%d partial=%d flowWipes=%d graceOk=%d graceFail=%d dropEvents=%d graceCancelled=%d graceInvalid=%d graceInconclusive=%d gracePending=%d expiredPreBank=%d flowAtBankInconclusive=%d | milestones(first=%s s2=%s s3=%s s4=%s)",
			prevMode, prevSpeed, flags, math.max(0, os.clock() - startTime), finalEquivSec, finalEquivSec / 60.0,
			tier, ownedCount, #GameConfig.BASE_PADS,
			totalBanks, hubBanks, recallBanks, unknownBanks, t2PlusHighHeatBanks, t2PlusBanks, t2PlusHubHighHeatBanks, t2PlusHubBanks, hubPctText, hubStatus,
			flowPreservedCount, flowPartialDropCount, flowWipeCount, flowGraceVerifiedCount, flowGraceEarlyDropCount, flowGraceDropEvents, flowGraceCancelledCount, flowGraceInvalidCount, flowGraceInconclusiveCount, #pendingFlowGraces, flowExpiredBeforeBankCount, flowAtBankInconclusiveCount,
			formatMilestoneTime("first_bank_and_pad", false),
			formatMilestoneTime("stage_2", true),
			formatMilestoneTime("stage_3", true),
			formatMilestoneTime("stage_4", true)))
	end
	mode = "off"
	botSpeed = 0
	botOwner = nil
	_G.TestBotSpeed = 1
	startTime = 0
	lastDiag = 0
	launcherTests = {}
	lastLaunchCheck = nil
	stuckTimer = 0
	lastPos = Vector3.zero
	triggeredEventSmoke = false
	resetTelemetry()
	clearRivals()
	print("[TESTBOT] STOPPED")
end

local function checkStartBaseline(startSt: PlayerState?): ()
	if startBaselineChecked or startSt == nil or startSt.dataLoaded == false then return end
	startBaselineChecked = true
	local startPads = countOwnedPads(startSt)
	local startCash = getPlayerCash(startSt)
	local startLife = startSt.lifetimeCash or 0
	local startHeat = startSt.unbankedHeat or 0
	local startFlow = startSt.flowStacks or 0
	local nfParts: { string } = {}
	if startPads > 0 then table.insert(nfParts, string.format("pads=%d/%d", startPads, #GameConfig.BASE_PADS)) end
	if startCash > 0 then table.insert(nfParts, string.format("cash=%.0f", startCash)) end
	if startLife > 0 then table.insert(nfParts, string.format("life=%.0f", startLife)) end
	if startHeat > 0 then table.insert(nfParts, string.format("heat=%.2f", startHeat)) end
	if startFlow > 0 then table.insert(nfParts, string.format("flow=%d", startFlow)) end
	if #nfParts > 0 then
		nonFreshStart = true
		warn(string.format("[TESTBOT] WARN NON-FRESH START: P1 has existing state (%s; pacing milestones may trigger immediately)", table.concat(nfParts, ", ")))
	end
end

Players.PlayerRemoving:Connect(function(plr: Player)
	if botOwner == plr and mode ~= "off" then
		stopBotSession(true)
	end
end)

ToggleBotRE.OnServerEvent:Connect(function(plr: Player, newMode: any)
	if not IS_QA_ALLOWED then
		warn("[TESTBOT] Blocked unauthorized ToggleBotRE from " .. tostring(plr))
		return
	end
	if newMode ~= "off" and newMode ~= "sync4x" and newMode ~= "stagger4x" and newMode ~= "sync1x" then return end

	if mode ~= "off" and botOwner ~= nil and botOwner.Parent ~= nil and botOwner ~= plr then
		warn(string.format("[TESTBOT] Ignored ToggleBotRE from %s (active session owned by %s)", tostring(plr), tostring(botOwner)))
		return
	end

	if newMode == "off" then
		stopBotSession(true)
		return
	end

	if mode ~= "off" then
		stopBotSession(true)
	end

	mode = newMode
	botOwner = plr
	botSpeed = (mode == "sync1x") and 1 or 4
	_G.TestBotSpeed = (botSpeed > 1) and botSpeed or 1
	startTime = os.clock()
	lastDiag = 0
	launcherTests = {}
	lastLaunchCheck = nil
	stuckTimer = 0
	lastPos = Vector3.zero
	triggeredEventSmoke = false
	resetTelemetry()
	spawnRivals(mode == "stagger4x")
	print(string.format("[TESTBOT] STARTED mode=%s (%dx) with %d total bots active (sampled telemetry, not event ground truth)", mode, botSpeed, #rivalBots + 1))
	checkStartBaseline(_G.TycoonState and _G.TycoonState[plr.UserId])
end)

local function padReqMet(st: PlayerState, def: PadDef): boolean
	-- Match CrystalManager's authoritative paid-purchase gate: req AND reqAny.
	local ownedPads = st.ownedPads
	if not ownedPads then return false end
	if def.req and ownedPads[def.req] ~= true then return false end
	if def.reqAny then
		for _, r in ipairs(def.reqAny) do
			if ownedPads[r] then return true end
		end
		return false
	end
	return true
end

local function findNextAffordablePad(st: PlayerState): (BasePart?, PadDef?)
	if not st.baseFolder then return nil, nil end
	local pads = st.baseFolder:FindFirstChild("Pads")
	if not pads then return nil, nil end
	local ownedPads = st.ownedPads
	local cash: number = getPlayerCash(st)
	local ls = st.player and st.player:FindFirstChild("leaderstats")
	local gemsObj = ls and ls:FindFirstChild("Gems")
	local gems: number = st.isVirtual and (st.gems or 0) or (readNumericValue(gemsObj) or 0)
	for _, d in ipairs(GameConfig.BASE_PADS :: { PadDef }) do
		local p = pads:FindFirstChild(d.id)
		if p and p:IsA("BasePart") and not (ownedPads and ownedPads[d.id]) and padReqMet(st, d) and not p:GetAttribute("Purchased") then
			local bal: number = (d.currency == "Gems") and gems or cash
			if bal >= d.cost then return p, d end
		end
	end
	return nil, nil
end

local function findBestRoom(st: PlayerState, pos: Vector3, maxReach: number): RoomInfo?
	local cw = _G.CurrentWorld :: WorldInfo?
	local blocksByTier = cw and cw.blocksByTier
	if not blocksByTier then return nil end
	local nowEpoch: number = os.time()
	for t = math.min(5, maxReach), 1, -1 do
		local list = blocksByTier[t]
		if list and #list > 0 then
			local best: RoomInfo?, bs: number = nil, -1
			for _, rm in ipairs(list) do
				local cd: number = (st.roomClearCd and st.roomClearCd[rm.id .. "_p"]) or 0
				if rm.clearPos and nowEpoch >= cd then
					local d: number = (rm.clearPos - pos).Magnitude
					local isFirst: boolean = not (st.playerClearedBlocks and st.playerClearedBlocks[rm.id])
					local sc: number = (isFirst and 2.5 or 1.0) / math.max(d, 10)
					if sc > bs then bs = sc; best = rm end
				end
			end
			if best then return best end
		end
	end
	return nil
end

local function logBotLine(tag: string, st: PlayerState): ()
	local owned = countOwnedPads(st)
	local cash = math.floor(getPlayerCash(st))
	local ls = st.player and st.player:FindFirstChild("leaderstats")
	local gemsObj = ls and ls:FindFirstChild("Gems")
	local gems: number = st.isVirtual and math.floor(st.gems or 0) or math.floor(readNumericValue(gemsObj) or 0)
	local cb = st.claimsByTier or { 0, 0, 0, 0, 0 }
	local pClr = 0
	for _, ok in pairs(st.playerClearedBlocks or {}) do if ok then pClr += 1 end end
	-- NOTE: $/m and ◆/m here are wall-clock rates (whereas [TESTBOT PACING] and milestones use equivSec).
	local mins = math.max(0.05, (os.clock() - startTime) / 60.0)
	local life = st.lifetimeCash or 0
	local pend = math.max(0, math.floor(math.sqrt(life / (GameConfig.ECONOMY.ASCEND_MIN_LIFETIME or 100000))) - (st.totalShardsEarned or 0))
	print(string.format("  %-10s T%d | pads=%2d/%d | $=%6d ◆=%3d | life=%7d (%5.0f$/m wall, %.1f◆/m wall) pend=%d★ | pClr=%2d | clones=%d/%d | clears=[T1:%d T2:%d T3:%d T4:%d T5:%d]",
		tag, getPlayerTier(st), owned, #GameConfig.BASE_PADS, cash, gems, life, life / mins, gems / mins, pend, pClr,
		st.armyCount or 0, (st.chamber and st.chamber.maxClones) or 0, (cb[1] or 0), (cb[2] or 0), (cb[3] or 0), (cb[4] or 0), (cb[5] or 0)))
end

local function runDiagnostics(pSt: PlayerState): ()
	local world = workspace:FindFirstChild("CloneWorld")
	local crystals = world and world:FindFirstChild("ActiveCrystals")
	local counts = { 0, 0, 0, 0, 0 }
	if crystals then
		for _, c in ipairs(crystals:GetChildren()) do
			local tiRaw = c:GetAttribute("Tier")
			local ti: number = (type(tiRaw) == "number") and tiRaw or 1
			if counts[ti] then counts[ti] += 1 end
		end
	end
	local ev = _G.ActiveEvent
	print(string.format("[TESTBOT %.0fs %s] live=[T1:%d T2:%d T3:%d T4:%d T5:%d] event=%s surge=%s",
		os.clock() - startTime, mode, counts[1], counts[2], counts[3], counts[4], counts[5],
		ev and ev.stormLabel or "none", ev and tostring(ev.surgeActive) or "false"))
	printPacingLine(getEquivElapsedSec(), true)
	logBotLine("P1_You", pSt)
	local vetT1 = 0
	for _, rb in ipairs(rivalBots) do
		logBotLine(rb.name, rb.st)
		if getPlayerTier(rb.st) >= 4 then vetT1 += (rb.st.claimsByTier and rb.st.claimsByTier[1] or 0) end
	end
	if mode == "stagger4x" and vetT1 > 5 and ((pSt.claimsByTier and pSt.claimsByTier[1]) or 0) < 3 then
		warn(string.format("[TESTBOT] WARN ROOKIE STARVATION: Vet T4+ took %d T1 crystals while Rookie only got %d!", vetT1, (pSt.claimsByTier and pSt.claimsByTier[1]) or 0))
	end
end

local function stepRival(rb: RivalBot, dt: number): ()
	local st: PlayerState = rb.st
	local root: Part = rb.root
	local pad: BasePart?, padDef: PadDef? = findNextAffordablePad(st)
	if pad and padDef then
		local d: number = (pad.Position - root.Position).Magnitude
		if d > 5.0 then
			local step: number = math.min(d, (botSpeed > 1 and 240 or 60) * dt)
			root.CFrame = CFrame.new(root.Position + (pad.Position - root.Position).Unit * step)
		else
			local buyPad = _G.BuyPad :: ((PlayerState, string, boolean) -> boolean)?
			if buyPad then buyPad(st, padDef.id, false) end
		end
		return
	end
	local maxReach: number = getPlayerTier(st)
	local tgt: RoomInfo? = findBestRoom(st, root.Position, maxReach)
	if tgt and tgt.clearPos then
		local toT: Vector3 = tgt.clearPos - root.Position
		local d: number = toT.Magnitude
		local spd: number = (26 + (st.hasDash and 12 or 0) + (st.hasLeap and 14 or 0) + (st.hasGrapple and 22 or 0)) * (botSpeed > 1 and 4.5 or 1.0)
		local step: number = math.min(d, spd * dt)
		if d > 0.1 then root.CFrame = CFrame.new(root.Position + toT.Unit * step) end
		local clearRoom = _G.ClearRoom :: ((PlayerState, string, string) -> boolean)?
		if d <= 14.5 and clearRoom then
			clearRoom(st, tgt.id, "player")
		end
	end
end

RunService.Heartbeat:Connect(function(dt: number)
	local owner = botOwner
	if botSpeed <= 0 or owner == nil then return end
	if not owner.Parent then
		stopBotSession(true)
		return
	end
	local pSt = _G.TycoonState and _G.TycoonState[owner.UserId]
	local char = owner.Character
	local hrpObj = char and char:FindFirstChild("HumanoidRootPart")
	local hrp: BasePart? = (hrpObj and hrpObj:IsA("BasePart")) and hrpObj or nil
	if not pSt or not char or not hrp then
		cancelPendingFlowGraces("character missing")
		clearPrevSnapshots()
		stuckTimer = 0
		lastPos = Vector3.zero
		lastChar = nil
		return
	end
	if char ~= lastChar then
		cancelPendingFlowGraces("character respawn")
		clearPrevSnapshots()
		stuckTimer = 0
		lastPos = Vector3.zero
		lastChar = char
	end

	checkStartBaseline(pSt)
	local now = os.clock()
	local equivSec = getEquivElapsedSec()
	trackBankingAndMilestones(pSt, char, hrp, equivSec, now)

	if botSpeed > 1 and not triggeredEventSmoke and (now - startTime) >= 4.0 then
		triggeredEventSmoke = true
		local spawnCoreSurge = _G.SpawnCoreSurge :: ((number?) -> ())?
		local triggerStorm = _G.TriggerRandomStorm :: (() -> ())?
		if spawnCoreSurge then spawnCoreSurge(1) end
		if triggerStorm then triggerStorm() end
	end

	for _, rb in ipairs(rivalBots) do stepRival(rb, dt) end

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
			warn(string.format("[TESTBOT] P1 STUCK at (%.0f, %.0f, %.0f) T%d -> rescue arc", hrp.Position.X, hrp.Position.Y, hrp.Position.Z, getPlayerTier(pSt)))
			local spawnObj = pSt.baseFolder and pSt.baseFolder:FindFirstChild("Spawn")
			local rescue: Vector3 = (spawnObj and spawnObj:IsA("BasePart"))
				and (spawnObj.Position + Vector3.new(0, 6, 0))
				or Vector3.new(0, 20, 0)
			LaunchPlayerRE:FireClient(owner, rescue, 0.5)
		end
	else
		stuckTimer = 0
	end
	lastPos = hrp.Position

	local pad, padDef = findNextAffordablePad(pSt)
	if pad and padDef then
		local d = (pad.Position - hrp.Position).Magnitude
		if d > 5.0 then
			local step = math.min(d, (botSpeed > 1 and 240 or 60) * dt)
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
			if cannon and cannon:IsA("BasePart") and not launcherTests[ln] then
				launcherTests[ln] = true
				local getEntrance = _G.GetTierEntrancePos :: ((number) -> (Vector3, string?))?
				local dest = getEntrance and getEntrance(tier) or nil
				local waitDur = (typeof(dest) == "Vector3") and (math.clamp((dest - cannon.Position).Magnitude / 220.0, 0.9, 2.7) + 0.4) or 1.8
				lastLaunchCheck = { name = ln, t = now, startY = hrp.Position.Y, dest = (typeof(dest) == "Vector3") and dest or nil, waitDur = waitDur }
				hrp.CFrame = cannon.CFrame + Vector3.new(0, 2.2, 0)
				return
			end
		end
	end

	local maxReach = getPlayerTier(pSt)
	local tgt = findBestRoom(pSt, hrp.Position, maxReach)
	if tgt and tgt.clearPos then
		local toT = tgt.clearPos - hrp.Position
		local d = toT.Magnitude
		local spd = (26 + (pSt.hasDash and 12 or 0) + (pSt.hasLeap and 14 or 0) + (pSt.hasGrapple and 22 or 0)) * (botSpeed > 1 and 4.5 or 1.0)
		local step = math.min(d, spd * dt)
		if d > 0.1 then hrp.CFrame = CFrame.new(hrp.Position + toT.Unit * step) end
		local clearRoom = _G.ClearRoom :: ((PlayerState, string, string) -> boolean)?
		if d <= 14.5 and clearRoom then
			clearRoom(pSt, tgt.id, "player")
		end
	end
end)
