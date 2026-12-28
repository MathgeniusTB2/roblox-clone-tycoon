--!strict
-- Apex Clone Tycoon v2: Economy, Branching 4-Tree Progression, Risk-Reward Streak,
--   Block Discovery, Equippable Relics, Kinetic Reactor, Compound Vault, & Astrolabe Ascension!

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local GameConfig = require(ReplicatedStorage.Shared.GameConfig)
local BasePropBuilder = require(script.Parent.BasePropBuilder)

local remotes = ReplicatedStorage:FindFirstChild("Remotes") or Instance.new("Folder", ReplicatedStorage)
remotes.Name = "Remotes"
local function getRemote(n)
	local r = remotes:FindFirstChild(n)
	if not r then r = Instance.new("RemoteEvent", remotes); r.Name = n end
	return r
end
local RareAlertRE = getRemote("RareAlert")
local StateSyncRE = getRemote("StateSync")
local ClaimPopRE = getRemote("ClaimPop")
local LaunchPlayerRE = getRemote("LaunchPlayer")
local RecallToBaseRE = getRemote("RecallToBase")
local SetChamberSpecRE = getRemote("SetChamberSpec")
local AbilityUseRE = getRemote("AbilityUse")
local EquipRelicRE = getRemote("EquipRelic")
local AscendNowRE = getRemote("AscendNow")
local BuyPerkRE = getRemote("BuyConstellationPerk")

local TycoonState: {[number]: TycoonStateData} = {}
_G.TycoonState = TycoonState

local RELIC_BY_ID = {}
for _, r in ipairs(GameConfig.RELICS) do RELIC_BY_ID[r.id] = r end
local PERK_BY_ID = {}
for _, p in ipairs(GameConfig.CONSTELLATION_PERKS) do PERK_BY_ID[p.id] = p end

-- The server state is a record shared by real and virtual owners. Pin the
-- actual state shape at its registry boundary rather than inferring recursive
-- constraints from unrelated callbacks and mutation paths.
type TycoonStateData = {
	player: Player?, ownerName: string, baseFolder: Instance?,
	chamber: {unlocked: boolean, archetype: string, maxClones: number, interval: number, lastSpawn: number, active: {{model: Model?}}},
	chamberSpec: string, lastClearedRoomId: string?, lastFlowPos: Vector3?,
	ownedPads: {[string]: boolean}, discoveredBlocks: {[string]: boolean}, playerClearedBlocks: {[string]: boolean},
	relics: {[string]: boolean}, equippedRelics: {string}, perks: {[string]: boolean},
	masteredTiers: {boolean}, claimsByTier: {number}, roomClearCd: {[string]: number},
	cloneEarnLog: {{t: number, cash: number, gems: number}}, quests: {unknown}?,
	armyCount: number,
	ascensionCount: number,
	astralShards: number,
	bestStreak: number,
	cash: number,
	clearedVersion: number,
	cloneBatchCash: number,
	cloneBatchCount: number,
	cloneBatchGems: number,
	cloneGemFrac: number,
	combo: number,
	comboBonus: number,
	comboWindowBonus: number,
	crystals: number,
	dashCdMult: number,
	echoHeatProcs: number,
	flowStacks: number,
	gemFrac: number,
	gemRefiner: number,
	gems: number,
	impulseMult: number,
	incomeRate: number,
	kineticUntil: number,
	lastFlowTime: number,
	lastManualClaim: number,
	lastManualClear: number,
	lastPriorityToastAt: number,
	lastRecall: number,
	lifeMult: number,
	lifetimeCash: number,
	magnetMult: number,
	maxLauncherTier: number,
	nextInterestAt: number,
	playerMagnetMult: number,
	relicExploreMult: number,
	relicGemAdd: number,
	relicMagnetMult: number,
	relicRateMult: number,
	relicSpeedMult: number,
	solarAura: number,
	speedMult: number,
	totalPlayerClears: number,
	totalShardsEarned: number,
	unbankedHeat: number,
	unbankedRawCash: number,
	walkSpeedMult: number,
	compoundVault: boolean,
	dataLoaded: boolean,
	echoLink: boolean,
	hasDash: boolean,
	hasGrapple: boolean,
	hasLeap: boolean,
	hasPhoenix: boolean,
	isVirtual: boolean,
	onHub: boolean,
	surveyLens: boolean,
	tetherBoost: boolean,
	cloneBatchStart: number?,
	flowGraceUntil: number?,
	lastDashSrv: number?,
	lastGrapSrv: number?,
	lastLeapSrv: number?,
	lastPhoenix: number?,
	lastSpecSwap: number?,
	savedWorldSeed: number?,
}

local function getBalance(st: TycoonStateData, currency: string): number
	if st.isVirtual then return (currency == "Gems") and (st.gems or 0) or (st.cash or 0) end
	local ls = ((st.player and st.player:FindFirstChild("leaderstats")) :: unknown) :: {Cash: IntValue?, Gems: IntValue?, Crystals: IntValue?}?
	if not ls then return 0 end
	local account = if currency == "Gems" then ls.Gems else ls.Cash
	return if account then account.Value else 0
end

-- Cash/Gems are integer leaderstats and Luau numbers are IEEE-754 doubles.
-- 2^53-1 is the largest consecutive exact integer; using IntValue's wider
-- storage range would silently lose units before the value reaches Roblox.
local MAX_ACCOUNT_INTEGER = 9007199254740991

local function isAccountInteger(value: unknown): boolean
	return type(value) == "number" and value >= 0 and value <= MAX_ACCOUNT_INTEGER and value == math.floor(value)
end

-- A multi-currency payout must not consume a clear/drop/bank if its
-- destination ledger is already invalid or missing. Never repair save data here.
local function isGemFraction(value: unknown): boolean
	return type(value) == "number" and value >= 0 and value < 1
end

local function isBoundedNonnegative(value: unknown, cap: number): boolean
	return type(value) == "number" and value >= 0 and value <= cap
end

-- SaveManager restores raw principal and heat independently; reject invalid
-- restored streaks rather than turning corrupt save values into a capped payout.
-- Principal can be fractional (boss drops contribute one quarter of raw cash).
-- Each legitimate manual clear/drop earns at least one Cash and adds no
-- more raw principal than the largest room base reward (boss drops add
-- one quarter of an already reduced room reward). This conservative bound
-- remains valid with sub-unit payout multipliers. Cash/lifetime balances
-- can saturate, so the product is clipped to the exact account domain.
local function streakPrincipalLimit(st: TycoonStateData): number
	local largest = 0
	for _, base in ipairs(GameConfig.ECONOMY.ROOM_CLEAR_CASH) do
		if type(base) == "number" and base == base and base > largest then largest = base end
	end
	return math.min(MAX_ACCOUNT_INTEGER, (st.lifetimeCash or 0) * largest)
end

local function hasValidStreakLedger(st: TycoonStateData): boolean
	local cap = GameConfig.ECONOMY.STREAK_CAP or 4.0
	return isBoundedNonnegative(cap, MAX_ACCOUNT_INTEGER)
		and isAccountInteger(st.lifetimeCash or 0)
		and isBoundedNonnegative(st.unbankedRawCash or 0, streakPrincipalLimit(st))
		and isBoundedNonnegative(st.unbankedHeat or 0, cap)
		-- Positive heat originates from actual manual clear/drop principal;
		-- clone EchoLink only extends that chain. SaveManager can coerce
		-- a malformed principal to zero, which must not mint Gems.
		and (((st.unbankedHeat or 0) == 0) == ((st.unbankedRawCash or 0) == 0))
		and isBoundedNonnegative(st.bestStreak or 0, MAX_ACCOUNT_INTEGER)
end

-- Ascension has been the only source of Astral Shards since the initial
-- shipped configuration; lifetime entitlement and perk spending are
-- independently persisted. A missing legacy ascension count is allowed.
local function lifetimeShardEntitlement(lifetime: number): number
	local minLife = GameConfig.ECONOMY.ASCEND_MIN_LIFETIME or 100000
	if not isAccountInteger(lifetime) or type(minLife) ~= "number"
		or minLife ~= minLife or minLife <= 0 or minLife >= math.huge then return 0 end
	return math.floor(math.min(MAX_ACCOUNT_INTEGER, math.sqrt(lifetime / minLife)))
end

local function hasValidShardLedger(st: TycoonStateData): boolean
	local held, earned, ascents = st.astralShards or 0, st.totalShardsEarned or 0, st.ascensionCount or 0
	if not isAccountInteger(held) or not isAccountInteger(earned) or not isAccountInteger(ascents)
		or held > earned or ascents > earned or earned > lifetimeShardEntitlement(st.lifetimeCash or 0) then return false end
	-- Only the constellation perks spend shards. Do not demand equality:
	-- older/migrated saves may omit an already-spent perk record.
	local spent = 0
	for _, def in ipairs(GameConfig.CONSTELLATION_PERKS) do
		if st.perks and st.perks[def.id] then
			if not isAccountInteger(def.cost) or def.cost > earned - held - spent then return false end
			spent += def.cost
		end
	end
	return true
end

local function hasValidLedger(st: TycoonStateData): boolean
	if not st then return false end
	if not st.isVirtual then
		local ls = ((st.player and st.player:FindFirstChild("leaderstats")) :: unknown) :: {Cash: IntValue?, Gems: IntValue?, Crystals: IntValue?}?
		if not ls or not ls.Cash or not ls.Gems then return false end
	end
	local cash, lifetime = getBalance(st, "Cash"), st.lifetimeCash or 0
	-- Ordinary cash credits also advance lifetime; starting funds are the
	-- sole exception. The initial and current shipped START_CASH are zero,
	-- but explicitly configured starting cash must remain supported.
	local start = GameConfig.ECONOMY.START_CASH
	local allowance = if type(start) == "number" and start >= 0 then math.floor(math.min(MAX_ACCOUNT_INTEGER, start)) else 0
	return isAccountInteger(cash) and isAccountInteger(getBalance(st, "Gems"))
		and isAccountInteger(lifetime) and cash - lifetime <= allowance and isGemFraction(st.gemFrac or 0)
		and isGemFraction(st.cloneGemFrac or 0) and hasValidShardLedger(st) and hasValidStreakLedger(st)
end
-- Shared preflight for external reward producers before consuming their event.
_G.HasValidEconomyLedger = hasValidLedger

-- Saturate computed positive rewards at the representable account limit.
-- Invalid/negative arithmetic (including NaN from 0 * infinity) pays nothing.
local function hasValidClearCounters(st: TycoonStateData): boolean
	if not isAccountInteger(st.totalPlayerClears or 0) then return false end
	if st.isVirtual then return isAccountInteger(st.crystals or 0) end
	local ls = ((st.player and st.player:FindFirstChild("leaderstats")) :: unknown) :: {Crystals: IntValue?}?
	return ls ~= nil and ls.Crystals ~= nil and isAccountInteger(ls.Crystals.Value)
end

local function boundedReward(value: number, minimum: number?): number
	if value ~= value or value < 0 then return 0 end
	return math.max(minimum or 0, math.floor(math.min(value, MAX_ACCOUNT_INTEGER)))
end

local function addBankPrincipal(current: number, amount: number): number
	if amount ~= amount or amount < 0 then return current end
	return math.min(MAX_ACCOUNT_INTEGER, current + amount)
end

local function accrueStreak(st: TycoonStateData, amount: number, heat: number)
	if amount <= 0 or amount ~= amount or (st.lifetimeCash or 0) <= 0 then return end
	local nextHeat = math.min(GameConfig.ECONOMY.STREAK_CAP or 4.0, (st.unbankedHeat or 0) + heat)
	if nextHeat <= 0 then return end
	local principal = math.min(streakPrincipalLimit(st), addBankPrincipal(st.unbankedRawCash or 0, amount))
	if principal > 0 then
		st.unbankedHeat = nextHeat
		st.unbankedRawCash = principal
	end
end

-- Return the actual credited/debited amount, not the requested amount.
-- Reject invalid direct writes and unaffordable debits without changing either
-- ledger. Rewards at the representable ceiling credit only available headroom.
-- Lifetime Cash is independently saturated so spending can still free balance.
local function addBalance(st: TycoonStateData, currency: string, delta: number): number
	if not st or not hasValidLedger(st) or (currency ~= "Cash" and currency ~= "Gems") or type(delta) ~= "number"
		or delta ~= delta or math.abs(delta) > MAX_ACCOUNT_INTEGER or delta ~= math.floor(delta) then return 0 end
	local account: IntValue?
	if not st.isVirtual then
		local ls = ((st.player and st.player:FindFirstChild("leaderstats")) :: unknown) :: {Cash: IntValue?, Gems: IntValue?, Crystals: IntValue?}?
		account = ls and (if currency == "Gems" then ls.Gems else ls.Cash)
		if not account then return 0 end
	end
	local current = if st.isVirtual then (if currency == "Gems" then st.gems or 0 else st.cash or 0) else (account :: IntValue).Value
	if not isAccountInteger(current) or delta < -current then return 0 end
	local applied = math.min(delta, MAX_ACCOUNT_INTEGER - current)
	local lifetime = st.lifetimeCash or 0
	if currency == "Cash" and applied > 0 and not isAccountInteger(lifetime) then return 0 end
	if st.isVirtual then
		if currency == "Gems" then st.gems = current + applied else st.cash = current + applied end
	else
		(account :: IntValue).Value = current + applied
	end
	if currency == "Cash" and applied > 0 then
		st.lifetimeCash = lifetime + math.min(applied, MAX_ACCOUNT_INTEGER - lifetime)
	end
	return applied
end
_G.AddBalance = addBalance

local function recomputeRelicStats(st: TycoonStateData)
	st.relicSpeedMult = 1.0
	st.relicGemAdd = 0.0
	st.relicRateMult = 1.0
	st.relicMagnetMult = 1.0
	st.relicExploreMult = 1.0
	st.hasPhoenix = false
	for _, rid in ipairs(st.equippedRelics or {}) do
		local def = RELIC_BY_ID[rid]
		if def then
			if def.speedMult then st.relicSpeedMult *= def.speedMult end
			if def.gemMult then st.relicGemAdd += def.gemMult end
			if def.rateMult then st.relicRateMult *= def.rateMult end
			if def.magnetMult then st.relicMagnetMult *= def.magnetMult end
			if def.exploreMult then st.relicExploreMult *= def.exploreMult end
			if def.phoenix then st.hasPhoenix = true end
		end
	end
end
_G.RecomputeRelicStats = recomputeRelicStats

local function maxRelicSlots(st: TycoonStateData)
	return (st.perks and st.perks.perk_relic_slot) and 4 or 3
end

local function firePriorityToast(st: TycoonStateData, text: string, cash: number, gems: number, col: Color3, nowOpt: number?)
	if not st or st.isVirtual or not st.player or not st.player.Parent then return end
	st.lastPriorityToastAt = nowOpt or os.clock()
	ClaimPopRE:FireClient(st.player, text, cash, gems, col)
end

-- A visitor can touch another owner's cannon before receiving a tycoon state.
-- Keep the feedback in that case; otherwise use the same priority clock as
-- every player toast so a deferred clone summary cannot cover it.
local function firePlayerPriorityToast(plr: Player, text: string, cash: number, gems: number, col: Color3)
	local st = TycoonState[plr.UserId]
	if st then
		firePriorityToast(st, text, cash, gems, col)
	elseif plr.Parent then
		ClaimPopRE:FireClient(plr, text, cash, gems, col)
	end
end

-- QuestManager awards a positive balance change and sends its own ClaimPop
-- synchronously on completion. Only observe the deltas *inside* that callback:
-- normal clone earnings are paid separately and must not delay every summary.
-- Do not depend on the quest table's private progress/replacement structure.
local function notifyQuestWithPriority(st: TycoonStateData, kind: string, value: number, tierOpt: number?)
	local notify = _G.NotifyQuestEvent
	if not notify or not hasValidLedger(st) then return end
	if st.isVirtual or not st.player or not st.player.Parent then
		notify(st, kind, value, tierOpt)
		return
	end
	local cashBefore = getBalance(st, "Cash")
	local gemsBefore = getBalance(st, "Gems")
	notify(st, kind, value, tierOpt)
	if getBalance(st, "Cash") > cashBefore or getBalance(st, "Gems") > gemsBefore then
		st.lastPriorityToastAt = os.clock()
	end
end

local function rollRelicDrop(st: TycoonStateData, sourceLabel: string?)
	if not st or not hasValidLedger(st) then return end
	local unowned = {}
	for _, r in ipairs(GameConfig.RELICS) do
		if not (st.relics and st.relics[r.id]) then table.insert(unowned, r) end
	end
	if #unowned == 0 then
		-- Duplicate drop turns into crisp Gem bonus
		local credited = addBalance(st, "Gems", 6)
		if credited > 0 then firePriorityToast(st, "RELIC DUPLICATE (" .. (sourceLabel or "Drop") .. ")", 0, credited, Color3.fromRGB(255, 224, 96)) end
		return
	end
	local chosen = unowned[math.random(1, #unowned)]
	st.relics = st.relics or {}
	st.relics[chosen.id] = true
	st.equippedRelics = st.equippedRelics or {}
	if #st.equippedRelics < maxRelicSlots(st) then
		table.insert(st.equippedRelics, chosen.id)
		recomputeRelicStats(st)
	end
	if not st.isVirtual and st.player and st.player.Parent then
		RareAlertRE:FireClient(st.player, string.format("RELIC FOUND: %s (%s)!", chosen.name, chosen.desc), chosen.color)
	end
end
_G.RollRelicDrop = rollRelicDrop

EquipRelicRE.OnServerEvent:Connect(function(plr, rid)
	local st = TycoonState[plr.UserId]
	if not st or not st.dataLoaded or typeof(rid) ~= "string" or not RELIC_BY_ID[rid] then return end
	if not (st.relics and st.relics[rid]) then return end
	st.equippedRelics = st.equippedRelics or {}
	local idx = table.find(st.equippedRelics, rid)
	if idx then
		table.remove(st.equippedRelics, idx)
	else
		if #st.equippedRelics >= maxRelicSlots(st) then
			table.remove(st.equippedRelics, 1)
		end
		table.insert(st.equippedRelics, rid)
	end
	recomputeRelicStats(st)
end)

local function pendingAstralShards(st: TycoonStateData)
	if not isAccountInteger(st.lifetimeCash or 0) or not hasValidShardLedger(st) then return 0 end
	local totalFromLife = lifetimeShardEntitlement(st.lifetimeCash or 0)
	return math.min(math.max(0, totalFromLife - (st.totalShardsEarned or 0)), MAX_ACCOUNT_INTEGER - (st.astralShards or 0))
end

_G.TryPhoenixSave = function(plr: Player)
	local st = TycoonState[plr.UserId]
	if not st or not st.hasPhoenix then return false end
	local now = os.clock()
	if (now - (st.lastPhoenix or -999)) < 75 then return false end
	st.lastPhoenix = now
	local dest = (st.baseFolder and st.baseFolder:FindFirstChild("Spawn"))
		and (((st.baseFolder :: unknown) :: {Spawn: BasePart}).Spawn.Position + Vector3.new(0, 12, 0))
		or Vector3.new(0, 48, 0)
	LaunchPlayerRE:FireClient(plr, dest, 0.9)
	firePriorityToast(st, "PHOENIX COIL SAVED YOUR STREAK!", 0, 0, Color3.fromRGB(255, 118, 72), now)
	return true
end

type OptionalEconomyBoolKey = "SOLAR_AURA_APPLIES_TO_GEMS" | "SOLAR_AURA_APPLIES_TO_MASTERY"
type OptionalEconomyNumberKey = "BANK_EFFICIENCY" | "SELF_COMBO_MULT_BONUS"
type OptionalEconomyKey = OptionalEconomyBoolKey | OptionalEconomyNumberKey
type WarnBucketName = "config" | "solarAura"
type WarnBucket = {
	seen: { [string]: boolean },
	count: number,
	capWarned: boolean,
}

local MAX_WARNED_PER_BUCKET = 32
local MAX_WARN_VALUE_LEN = 80
local warnBuckets: { config: WarnBucket, solarAura: WarnBucket } = {
	config = { seen = {}, count = 0, capWarned = false },
	solarAura = { seen = {}, count = 0, capWarned = false },
}

local function safeToString(value: unknown): string
	local ok, str = pcall(tostring, value)
	if not ok or type(str) ~= "string" then
		return "<unstringifiable " .. typeof(value) .. ">"
	end
	if #str > MAX_WARN_VALUE_LEN then
		return string.sub(str, 1, MAX_WARN_VALUE_LEN) .. "...(truncated)"
	end
	return str
end

local function shouldWarnOnce(bucketName: WarnBucketName, dedupKey: string): boolean
	local bucket = if bucketName == "config" then warnBuckets.config else warnBuckets.solarAura
	if bucket.seen[dedupKey] then
		return false
	end
	if bucket.count >= MAX_WARNED_PER_BUCKET then
		if not bucket.capWarned then
			bucket.capWarned = true
			warn(string.format("[CrystalManager] Warning dedup cap reached for %s (%d); suppressing further distinct warnings", bucketName, MAX_WARNED_PER_BUCKET))
		end
		return false
	end
	bucket.seen[dedupKey] = true
	bucket.count += 1
	return true
end

local function warnOnceValue(bucketName: WarnBucketName, scope: string, targetLabel: string, value: unknown, fallbackStr: string)
	local valueType = typeof(value)
	local valueStr = safeToString(value)
	local dedupKey = scope .. ":" .. valueType .. ":" .. valueStr
	if not shouldWarnOnce(bucketName, dedupKey) then
		return
	end
	local displayStr = if valueType == "string" or string.match(valueStr, '[%c"\\]') ~= nil then string.format("%q", valueStr) else valueStr
	warn(string.format("[CrystalManager] Invalid %s = %s (%s); falling back to %s", targetLabel, displayStr, valueType, fallbackStr))
end

local function warnMalformedEconomyTable(value: unknown)
	warnOnceValue("config", "ECONOMY", "GameConfig.ECONOMY", value, "{}")
end

local function warnEconomyFallback(key: OptionalEconomyKey, value: unknown, defaultValue: unknown)
	warnOnceValue("config", key, "GameConfig.ECONOMY." .. key, value, safeToString(defaultValue))
end

local function warnSolarAuraFallback(value: unknown)
	warnOnceValue("solarAura", "solarAura", "st.solarAura", value, "1.0")
end

-- Only widens GameConfig.ECONOMY to { [string]: unknown } for reading the 4 optional keys
-- not yet declared in GameConfig.luau; all other GameConfig.ECONOMY reads stay strictly typed.
local function readOptionalEconomyKey(key: OptionalEconomyKey): unknown
	local econ: unknown = GameConfig.ECONOMY
	if type(econ) ~= "table" then
		if econ ~= nil then
			warnMalformedEconomyTable(econ)
		end
		return nil
	end
	return (econ :: { [string]: unknown })[key]
end

local function economyBool(key: OptionalEconomyBoolKey, defaultValue: boolean): boolean
	local value = readOptionalEconomyKey(key)
	if type(value) == "boolean" then
		return value
	end
	if value ~= nil then
		warnEconomyFallback(key, value, defaultValue)
	end
	return defaultValue
end

local function nonnegativeFinite(value: unknown): boolean
	return type(value) == "number" and value == value and value >= 0 and value < math.huge
end

local function economyNonnegNumber(key: OptionalEconomyNumberKey, defaultValue: number, maxValue: number?): number
	local value = readOptionalEconomyKey(key)
	if not nonnegativeFinite(value) then
		if value ~= nil then
			warnEconomyFallback(key, value, defaultValue)
		end
		return defaultValue
	end
	local num = value :: number
	if maxValue ~= nil and num > maxValue then
		warnEconomyFallback(key, value, defaultValue)
		return defaultValue
	end
	return num
end

-- `main` uses `st.solarAura or 1.0` without clamping finite values in (0, 1).
-- Guarding only non-finite/non-positive values prevents NaN/Inf/0/-x wipeouts
-- while remaining compatible with any positive multiplier (including (0, 1)).
local function getSolarAuraMult(st: any): number
	if type(st) ~= "table" then
		return 1.0
	end
	local aura: unknown = st.solarAura
	if aura == nil then
		return 1.0
	end
	if type(aura) ~= "number" or aura ~= aura or aura <= 0 or aura >= math.huge then
		warnSolarAuraFallback(aura)
		return 1.0
	end
	return aura
end

-- When `applySolarAura` is true, `solarAura` scales `exactGems` only (not `flatBonus`).
local function addGemRewardInternal(st: any, exactGems: number?, useCloneFrac: boolean?, flatBonus: number?, applySolarAura: boolean): number
	if not st or not hasValidLedger(st) then return 0 end
	local hasGolden = (st.perks and st.perks.perk_golden) == true
	local mult = (1.0 + (st.gemRefiner or 0) + (st.relicGemAdd or 0)) * (hasGolden and 1.5 or 1.0)
	if applySolarAura then
		mult *= getSolarAuraMult(st)
	end
	local addExact = (exactGems or 0) * mult + (flatBonus or 0)
	if addExact ~= addExact or addExact <= 0 then return 0 end
	local key = useCloneFrac and "cloneGemFrac" or "gemFrac"
	local fraction = st[key] or 0
	if not isGemFraction(fraction) then return 0 end
	local total = math.min(MAX_ACCOUNT_INTEGER, fraction + addExact)
	local gain = boundedReward(total + 1e-6)
	-- Do not consume the fractional ledger on an invalid account write.
	-- At the account ceiling excess whole gems are discarded, not deferred.
	if not st.isVirtual then
		local ls = ((st.player and st.player:FindFirstChild("leaderstats")) :: unknown) :: {Cash: IntValue?, Gems: IntValue?, Crystals: IntValue?}?
		if not ls or not ls.Gems then return 0 end
	end
	if not isAccountInteger(getBalance(st, "Gems")) then return 0 end
	local remainder = math.max(0, total - gain)
	if gain > 0 then gain = addBalance(st, "Gems", gain) end
	st[key] = remainder
	return gain
end

local function addGemReward(st: any, exactGems: number?, useCloneFrac: boolean?, flatBonus: number?): number
	if not st then return 0 end
	return addGemRewardInternal(st, exactGems, useCloneFrac, flatBonus, economyBool("SOLAR_AURA_APPLIES_TO_GEMS", false))
end
_G.AddGemReward = addGemReward

local FLOW_POST_BANK_GRACE = 12.0
local FLOW_IDLE_DECAY = 6.5
local CLONE_SUMMARY_WINDOW = 5.0
-- The existing HUD uses a single 2.2s ClaimPop slot. A clone summary
-- waits for that slot even if busy longer than 12s; rolling rates still update
-- in StateSync every 0.5s, and earned amounts are paid immediately.
local PRIORITY_TOAST_GUARD = 2.3

local function fmtRateCash(n: number): string
	if n >= 1e6 then
		return string.format("$%.1fM/s", n / 1e6)
	elseif n >= 1e3 then
		return string.format("$%.1fK/s", n / 1e3)
	elseif n >= 1 then
		return string.format("$%.0f/s", n)
	elseif n > 0 then
		return string.format("$%.1f/s", n)
	end
	return "$0/s"
end

local function recordCloneEarning(st: TycoonStateData, cashGain: number?, gemGain: number?, now: number?)
	local t = now or os.clock()
	if st.cloneBatchStart == nil then
		st.cloneBatchStart = t
	end
	st.cloneEarnLog = st.cloneEarnLog or {}
	table.insert(st.cloneEarnLog, { t = t, cash = cashGain or 0, gems = gemGain or 0 })
	st.cloneBatchCash = (st.cloneBatchCash or 0) + (cashGain or 0)
	st.cloneBatchGems = (st.cloneBatchGems or 0) + (gemGain or 0)
	st.cloneBatchCount = (st.cloneBatchCount or 0) + 1
end

local function pruneCloneEarnings(st: TycoonStateData, now: number)
	local log = st.cloneEarnLog
	if not log or #log == 0 then
		return 0, 0
	end
	local cutoff = now - CLONE_SUMMARY_WINDOW
	local keepIdx = 1
	local sumCash, sumGems = 0, 0
	for i = 1, #log do
		local e = log[i]
		if e.t >= cutoff then
			if keepIdx ~= i then
				log[keepIdx] = e
			end
			sumCash += e.cash
			sumGems += e.gems
			keepIdx += 1
		end
	end
	for i = #log, keepIdx, -1 do
		log[i] = nil
	end
	return sumCash / CLONE_SUMMARY_WINDOW, sumGems * (60.0 / CLONE_SUMMARY_WINDOW)
end

local function flushCloneSummaryToast(st: TycoonStateData, now: number)
	if not st or st.isVirtual or not st.player or not st.player.Parent then return end
	local bCount = st.cloneBatchCount or 0
	if bCount <= 0 or st.cloneBatchStart == nil then return end
	local elapsed = now - st.cloneBatchStart
	if elapsed < CLONE_SUMMARY_WINDOW then return end
	if (now - (st.lastPriorityToastAt or -999)) < PRIORITY_TOAST_GUARD then return end
	elapsed = math.max(CLONE_SUMMARY_WINDOW, elapsed)
	local bCash = st.cloneBatchCash or 0
	local bGems = st.cloneBatchGems or 0
	local cashPerSec = bCash / elapsed
	local gemsPerMin = bGems * (60.0 / elapsed)
	st.cloneBatchStart = nil
	st.cloneBatchCash = 0
	st.cloneBatchGems = 0
	st.cloneBatchCount = 0
	if bCash > 0 or bGems > 0 then
		local label = string.format("CLONES (%d) · %s · %.1f◆/min", bCount, fmtRateCash(cashPerSec), gemsPerMin)
		ClaimPopRE:FireClient(st.player, label, bCash, bGems, Color3.fromRGB(132, 232, 168))
	end
end

local function expireFlow(st: TycoonStateData, now: number)
	if (st.flowStacks or 0) <= 0 then
		st.flowGraceUntil = nil
		return
	end
	local grace = st.flowGraceUntil
	if grace ~= nil and now <= grace then return end
	-- A bank protects this active chain until twelve seconds of actual
	-- inactivity, including meaningful Flow activity across the fixed grace
	-- boundary. Keep the bank marker until this chain expires or resets.
	-- Never-banked/new chains retain the ordinary idle decay.
	local idleLimit = if grace ~= nil then FLOW_POST_BANK_GRACE else FLOW_IDLE_DECAY
	if (now - (st.lastFlowTime or -999)) > idleLimit then
		st.flowStacks = 0
		st.flowGraceUntil = nil
	end
end

local function armFlowGrace(st: TycoonStateData, now: number)
	if (st.flowStacks or 0) > 0 then
		st.lastFlowTime = now
		st.flowGraceUntil = now + FLOW_POST_BANK_GRACE
	end
end

local function padReqMet(st: TycoonStateData, def: GameConfig.PadDef)
	-- A mandatory prerequisite and an alternative group are independent gates.
	if def.req and st.ownedPads[def.req] ~= true then return false end
	if def.reqAny then
		for _, r in ipairs(def.reqAny) do
			if st.ownedPads[r] then return true end
		end
		return false
	end
	return true
end

-- lastManualClaim is set only by a server-accepted different-room player clear.
-- Unlike lastManualClear (EchoLink chain state), banking leaves it intact.
local function economyActivityWithin(st: TycoonStateData, now, window)
	local last = st.lastManualClaim
	return nonnegativeFinite(window) and nonnegativeFinite(last) and last <= now and now - last <= window
end

local function cloneEconomyMultiplier(st: TycoonStateData, now)
	local econ = GameConfig.ECONOMY
	local grace, floor = econ.CLONE_AFK_GRACE_SEC, econ.CLONE_AFK_DECAY_FLOOR
	if grace == nil and floor == nil then return 1.0 end
	-- A partial or invalid opted-in policy must not silently grant full AFK pay.
	if not nonnegativeFinite(grace) or not nonnegativeFinite(floor) or floor > 1 then return 0 end
	if economyActivityWithin(st, now, grace) then return 1.0 end
	return floor
end

local function bankStreak(st: TycoonStateData, viaRecall, nowOpt: number?)
	if not hasValidLedger(st) then return end
	local heat = st.unbankedHeat or 0
	if heat < 0.14 then return end
	local bonusMult = 1.0 + math.min(GameConfig.ECONOMY.STREAK_CAP or 4.0, heat)
	local exploreMult = st.relicExploreMult or 1.0
	local shardMult = 1.0 + (st.astralShards or 0) * (GameConfig.ECONOMY.SHARD_MULT or 0.5)
	-- BANK_EFFICIENCY is a [0, 1] ratio; values outside [0, 1] warn once per distinct invalid value and fall back to 0.65.
	local bankEff = economyNonnegNumber("BANK_EFFICIENCY", 0.65, 1.0)
	local bankCash = boundedReward((st.unbankedRawCash or 0) * (bonusMult - 1.0) * bankEff * exploreMult * shardMult)
	local bankGems = (heat >= 0.9) and addGemReward(st, heat * 0.75, false, 0) or 0
	st.bestStreak = math.max(st.bestStreak or 0, bonusMult)
	local now = nowOpt or os.clock()
	expireFlow(st, now)
	armFlowGrace(st, now)
	st.unbankedHeat = 0
	st.unbankedRawCash = 0
	st.lastManualClear = -999
	st.echoHeatProcs = 0
	if bankCash > 0 then bankCash = addBalance(st, "Cash", bankCash) end
	notifyQuestWithPriority(st, "bank_streak", math.floor(bonusMult))
	if bankCash > 0 or bankGems > 0 then
		firePriorityToast(st, string.format("VAULT BANKED x%.2f STREAK%s", bonusMult, viaRecall and "!" or " @ HUB!"), bankCash, bankGems, Color3.fromRGB(255, 224, 96), now)
	end
end
_G.BankPlayerStreak = bankStreak

_G.OnPlayerAbyssDeath = function(plr: Player)
	local st = TycoonState[plr.UserId]
	if not st or not hasValidStreakLedger(st) then return end
	if (st.unbankedHeat or 0) > 0.05 then
		st.unbankedHeat = st.unbankedHeat * 0.5
		st.unbankedRawCash = (st.unbankedRawCash or 0) * 0.5
		firePriorityToast(st, "ABYSS FALL: -50% UNBANKED STREAK!", 0, 0, Color3.fromRGB(255, 96, 82))
	end
	st.flowStacks = 0
	st.flowGraceUntil = nil
end

local function rebuildSocketCache()
	-- Random world crystal clutter removed: income now comes directly from clearing rooms!
	local world = workspace:FindFirstChild("CloneWorld")
	local crystalsFolder = world and world:FindFirstChild("ActiveCrystals")
	if crystalsFolder then crystalsFolder:ClearAllChildren() end
end
_G.RefillWorldCrystals = rebuildSocketCache

local function getSpec(st: TycoonStateData)
	local sid = (st and st.chamberSpec) or "balanced"
	return GameConfig.CHAMBER_SPECS[sid] or GameConfig.CHAMBER_SPECS.balanced
end
_G.GetChamberSpec = getSpec

local function getMaxPlayerTier(st: TycoonStateData)
	local t = st.maxLauncherTier or 1
	if st.tetherBoost == true then t = math.max(t, 5)
	elseif st.hasGrapple == true then t = math.max(t, 4)
	elseif st.hasLeap == true then t = math.max(t, 3)
	elseif st.hasDash == true then t = math.max(t, 2) end
	return t
end
_G.GetMaxPlayerTier = getMaxPlayerTier

local function getMaxCloneTier(st: TycoonStateData)
	if st.chamber and st.chamber.unlocked and st.chamber.archetype then
		local arch = GameConfig.ARCHETYPES[st.chamber.archetype]
		return arch and arch.tierAccess or 1
	end
	return 1
end
_G.GetMaxCloneTier = getMaxCloneTier

local function resolveState(ownerOrSt: unknown): TycoonStateData?
	if typeof(ownerOrSt) == "table" and (ownerOrSt :: {ownedPads: unknown}).ownedPads then return ownerOrSt :: TycoonStateData end
	if typeof(ownerOrSt) == "Instance" and ownerOrSt:IsA("Player") then return TycoonState[ownerOrSt.UserId] end
	return nil
end

local function serverAddFlow(userId: number, amount: number?)
	local st = TycoonState[userId]
	if not st then return end
	local now = os.clock()
	expireFlow(st, now)
	st.flowStacks = math.min(GameConfig.EVENTS.FLOW_MAX or 10, (st.flowStacks or 0) + (amount or 1))
	st.lastFlowTime = now
	if st.flowStacks >= 4 then
		notifyQuestWithPriority(st, "flow_chain", st.flowStacks)
	end
end
_G.ServerAddFlow = serverAddFlow

AbilityUseRE.OnServerEvent:Connect(function(plr, kind)
	local st = TycoonState[plr.UserId]
	local hrp = plr.Character and plr.Character:FindFirstChild("HumanoidRootPart")
	if not st or not hrp or typeof(kind) ~= "string" then return end
	local now = os.clock()
	local cdMult = st.dashCdMult or 1.0
	local movedEnough = (not st.lastFlowPos) or ((hrp.Position - st.lastFlowPos).Magnitude >= 14.0) or (math.abs(hrp.Position.Y - st.lastFlowPos.Y) >= 8.0)
	if not movedEnough then return end
	if kind == "dash" and st.hasDash and (now - (st.lastDashSrv or -99)) >= (0.85 * cdMult) then
		st.lastDashSrv = now; st.lastFlowPos = hrp.Position; serverAddFlow(plr.UserId, 1)
	elseif kind == "leap" and st.hasLeap and (now - (st.lastLeapSrv or -99)) >= (1.35 * cdMult) then
		st.lastLeapSrv = now; st.lastFlowPos = hrp.Position; serverAddFlow(plr.UserId, 1)
	elseif kind == "grapple" and st.hasGrapple and (now - (st.lastGrapSrv or -99)) >= 0.8 then
		st.lastGrapSrv = now; st.lastFlowPos = hrp.Position; serverAddFlow(plr.UserId, 1)
	end
end)

_G.ClaimCrystal = function(ownerOrSt, crystal, sourceLabel)
	local st = resolveState(ownerOrSt)
	if not st or not st.dataLoaded or not hasValidLedger(st) or not hasValidClearCounters(st) or not crystal or not crystal.Parent or crystal:GetAttribute("Claimed") then return false end
	crystal:SetAttribute("Claimed", true)
	local baseCash = crystal:GetAttribute("Cash") or 20
	local baseGems = crystal:GetAttribute("Gems") or 0
	local cTier = crystal:GetAttribute("Tier") or 1
	local rar = crystal:GetAttribute("Rarity") or "Common"

	local cw = _G.CurrentWorld
	local modCash = (cw and cw.modifier and cw.modifier.cashMult) or 1.0
	local modGem = (cw and cw.modifier and cw.modifier.gemMult) or 1.0
	local stormCash, stormGem = 1.0, 1.0
	if _G.GetStormMults then stormCash, stormGem = _G.GetStormMults(cTier) end
	local shardMult = 1.0 + (st.astralShards or 0) * (GameConfig.ECONOMY.SHARD_MULT or 0.5)

	local now = os.clock()
	local cashGain, gemGain, multTag
	if sourceLabel == "player" then
		expireFlow(st, now)
		local win = GameConfig.ECONOMY.COMBO_WINDOW + (st.comboWindowBonus or 0)
		if (now - (st.lastManualClaim or -999)) > win then st.combo = 0 end
		-- Do not refresh lastManualClaim on boss-shard pickups; only room clears advance combo
		if st.ownedPads and st.ownedPads.vault_tube_2 then
			st.kineticUntil = now + 20.0
		end
		local aura = st.solarAura or 1.0
		local flowBonus = (st.flowStacks or 0) * (GameConfig.EVENTS.FLOW_BONUS_PER_STACK or 0.10)
		local rawCash = baseCash * (1.0 + (st.combo or 0) + (st.comboBonus or 0) + flowBonus) * aura * modCash * stormCash
		cashGain = boundedReward(rawCash * shardMult, 1)
		gemGain = addGemReward(st, baseGems * modGem * stormGem, false, 0)

		multTag = "DROP"
	else
		local spec = getSpec(st)
		local activityMult = cloneEconomyMultiplier(st, now)
		cashGain = boundedReward(baseCash * GameConfig.ECONOMY.CLONE_CLEAR_MULT * spec.payout * (st.solarAura or 1.0) * modCash * stormCash * shardMult * activityMult, activityMult == 1.0 and 1 or 0)
		gemGain = addGemReward(st, baseGems * GameConfig.ECONOMY.CLONE_GEM_MULT * (spec.gemMult or 1.0) * modGem * stormGem * activityMult, true, 0)
		multTag = sourceLabel or "Clone"
	end

	cashGain = addBalance(st, "Cash", cashGain)
	if sourceLabel == "player" then
		accrueStreak(st, baseCash * 0.25, (GameConfig.ECONOMY.STREAK_BOSS_DROP_HEAT_PER_TIER or 0.01) * cTier)
		local flTag = ((st.flowStacks or 0) > 0) and string.format(" FLOW%d", st.flowStacks) or ""
		multTag = string.format("DROP (x%.2f)%s", cashGain / math.max(1, baseCash), flTag)
	end
	if st.claimsByTier then st.claimsByTier[cTier] = (st.claimsByTier[cTier] or 0) + 1 end
	if st.isVirtual then st.crystals = math.min(MAX_ACCOUNT_INTEGER, (st.crystals or 0) + 1)
	elseif st.player and st.player.Parent then
		local counter = ((st.player :: unknown) :: {leaderstats: {Crystals: IntValue}}).leaderstats.Crystals
		counter.Value = math.min(MAX_ACCOUNT_INTEGER, counter.Value + 1)
		if sourceLabel == "player" then
			firePriorityToast(st, multTag .. " grabbed " .. rar, cashGain, gemGain, crystal.Color, now)
		else
			recordCloneEarning(st, cashGain, gemGain, now)
		end
	end
	crystal:Destroy()
	return true
end

-- Starter beacon belongs to the chamber purchase pad, not the world.
local function setStarterBeaconVisible(pad: Instance, visible: boolean)
	local sb = pad:FindFirstChild("StarterBeacon")
	if sb then
		for _, g in ipairs(sb:GetChildren()) do
			if g:IsA("BasePart") then g.Transparency = visible and 0.18 or 1 end
		end
	end
end

local function refreshPadVisibility(st: TycoonStateData)
	if not st.baseFolder then return end
	local pads = st.baseFolder:FindFirstChild("Pads")
	if not pads then return end
	for _, d in ipairs(GameConfig.BASE_PADS :: {GameConfig.PadDef}) do
		local pad = pads:FindFirstChild(d.id)
		if pad and not pad:GetAttribute("Purchased") then
			local shouldShow = padReqMet(st, d)
			if pad:GetAttribute("Visible") ~= shouldShow then
				pad:SetAttribute("Visible", shouldShow);
				(pad :: BasePart).Transparency = shouldShow and 0 or 1
				local topBtn = pad:FindFirstChild("BtnTop"); if topBtn then (topBtn :: BasePart).Transparency = shouldShow and 0 or 1 end
				local tr = pad:FindFirstChild("PadTrim"); if tr then (tr :: BasePart).Transparency = shouldShow and 0.05 or 1 end
				local gui = pad:FindFirstChild("LabelGui"); if gui then (gui :: BillboardGui).Enabled = shouldShow end
			end
			setStarterBeaconVisible(pad, shouldShow)
		end
	end
end
_G.RefreshPadVisibility = refreshPadVisibility

local function updateSpecVisual(st: TycoonStateData)
	if not st.baseFolder then return end
	local sc = st.baseFolder:FindFirstChild("SpecConsole")
	if not sc then return end
	for _, p in ipairs(sc:GetChildren()) do
		if p:IsA("BasePart") then
			local active = (p:GetAttribute("SpecId") == (st.chamberSpec or "balanced"))
			p.Transparency = 0.0
			local rim = p:FindFirstChild("SpecRim")
			if rim and rim:IsA("BasePart") then rim.Transparency = active and 0.05 or 0.72 end
		end
	end
end

local function updateChamberVisual(st: TycoonStateData)
	if not st.baseFolder then return end
	local core = st.baseFolder:FindFirstChild("CloneChamberCore")
	local vat = st.baseFolder:FindFirstChild("CloneChamberVat")
	if not vat then return end
	local ch = st.chamber
	if not ch or not ch.unlocked then
		if core then (core :: BasePart).Color = Color3.fromRGB(90, 96, 112); (core :: BasePart).Transparency = 0.55 end
		local gui = vat:FindFirstChild("VatGui")
		local frame = gui and gui:FindFirstChildOfClass("Frame")
		if frame and frame:FindFirstChild("Title") then
			((frame :: unknown) :: {Title: TextLabel}).Title.Text = "CLONE CHAMBER\nLOCKED";
			((frame :: unknown) :: {Title: TextLabel}).Title.TextColor3 = Color3.fromRGB(185, 195, 212)
		end
		return
	end
	local arch = GameConfig.ARCHETYPES[ch.archetype] or GameConfig.ARCHETYPES.jumper
	if core then (core :: BasePart).Color = arch.color; (core :: BasePart).Transparency = 0.08 end
	local gui = vat:FindFirstChild("VatGui")
	local frame = gui and gui:FindFirstChildOfClass("Frame")
	if frame then
		if frame:FindFirstChild("Title") then
			((frame :: unknown) :: {Title: TextLabel}).Title.Text = string.format("%s CHAMBER\nMax %d · %.1fs", string.upper(arch.displayName), ch.maxClones, ch.interval);
			((frame :: unknown) :: {Title: TextLabel}).Title.TextColor3 = arch.color
		end
		local stroke = frame:FindFirstChildOfClass("UIStroke")
		if stroke then stroke.Color = arch.color end
	end
end
_G.UpdateChamberVisual = updateChamberVisual

local function spawnBuiltProp(st: TycoonStateData, pad, def)
	if not st.baseFolder or not pad or def.kind == "launcher" then return end
	local built = st.baseFolder:FindFirstChild("BuiltProps")
	if not built then return end
	BasePropBuilder.buildProp(st.baseFolder, built, pad, def)
	BasePropBuilder.applyReactiveLandmarks(st.baseFolder, st)
end

local baseConns = {}
local function disconnectBaseConns(baseFolder)
	local list = baseConns[baseFolder]
	if list then
		for _, conn in ipairs(list) do conn:Disconnect() end
		baseConns[baseFolder] = nil
	end
end

local function resetBaseVisuals(baseFolder: Instance?, ownerSt: TycoonStateData?)
	if ownerSt and ownerSt.chamber and ownerSt.chamber.active then
		for _, c in ipairs(ownerSt.chamber.active) do
			if c.model then c.model:Destroy() end
		end
		ownerSt.chamber.active = {}
	end
	if not baseFolder then return end
	for _, ch in ipairs(baseFolder:GetChildren()) do
		if ch.Name:match("^Launcher_T") then ch:Destroy() end
	end
	local built = baseFolder:FindFirstChild("BuiltProps")
	if built then built:ClearAllChildren() end
	local nb = baseFolder:FindFirstChild("NextAffBeacon")
	if nb then nb:Destroy() end
	BasePropBuilder.resetReactiveLandmarks(baseFolder)
	local pads = baseFolder:FindFirstChild("Pads")
	if pads then
		for _, pad in ipairs(pads:GetChildren()) do
			local pid = pad:GetAttribute("PadId")
			local isRoot = false
			for _, d in ipairs(GameConfig.BASE_PADS :: {GameConfig.PadDef}) do
				if d.id == pid then isRoot = (d.req == nil and d.reqAny == nil); break end
			end
			pad:SetAttribute("Purchased", false)
			pad:SetAttribute("Visible", isRoot);
			(pad :: BasePart).Transparency = isRoot and 0 or 1
			local top = pad:FindFirstChild("BtnTop"); if top then (top :: BasePart).Transparency = isRoot and 0 or 1 end
			local tr = pad:FindFirstChild("PadTrim"); if tr then (tr :: BasePart).Transparency = isRoot and 0.05 or 1 end
			local gui = pad:FindFirstChild("LabelGui"); if gui then (gui :: BillboardGui).Enabled = isRoot end
			setStarterBeaconVisible(pad :: Instance, isRoot)
		end
	end
	local core = baseFolder:FindFirstChild("CloneChamberCore")
	if core then (core :: BasePart).Color = Color3.fromRGB(90, 96, 112); (core :: BasePart).Transparency = 0.55 end
	local vat = baseFolder:FindFirstChild("CloneChamberVat")
	local gui = vat and vat:FindFirstChild("VatGui")
	local frame = gui and gui:FindFirstChildOfClass("Frame")
	if frame and frame:FindFirstChild("Title") then
		((frame :: unknown) :: {Title: TextLabel}).Title.Text = "CLONE CHAMBER\nLOCKED";
		((frame :: unknown) :: {Title: TextLabel}).Title.TextColor3 = Color3.fromRGB(185, 195, 212)
	end
end

local function resetBase(baseFolder: Instance?, ownerSt: TycoonStateData?)
	resetBaseVisuals(baseFolder, ownerSt)
	if not baseFolder then return end
	disconnectBaseConns(baseFolder)
	baseFolder:SetAttribute("OwnerUserId", 0)
end
_G.ResetBase = resetBase

local function buildLauncherPad(baseFolder, pad, targetTier)
	if baseFolder:FindFirstChild("Launcher_T" .. targetTier) then return end
	local tier = GameConfig.WORLD_TIERS[targetTier]
	local cannon = Instance.new("Part", baseFolder)
	cannon.Name = "Launcher_T" .. targetTier
	cannon.Size = Vector3.new(8.2, 0.65, 8.2); cannon.CFrame = pad.CFrame - Vector3.new(0, 0.25, 0)
	cannon.Anchored = true; cannon.CanCollide = true; cannon.CastShadow = false
	cannon.Material = Enum.Material.Neon; cannon.Color = tier.color; cannon.Transparency = 0.22
	cannon:SetAttribute("TargetTier", targetTier)
	BasePropBuilder.buildCannonRig(baseFolder, cannon, targetTier)

	local cooldowns = {}
	cannon.Touched:Connect(function(hit)
		local char = hit.Parent
		local plr = Players:GetPlayerFromCharacter(char)
		if not plr and char and char.Parent then char = char.Parent; plr = Players:GetPlayerFromCharacter(char) end
		if plr then
			local hrp = char and char:FindFirstChild("HumanoidRootPart")
			if not hrp then return end
			local now = os.clock()
			if (now - (cooldowns[plr.UserId] or 0)) < 0.8 then return end
			cooldowns[plr.UserId] = now
			local ownerId = baseFolder:GetAttribute("OwnerUserId") or 0
			if ownerId ~= 0 and plr.UserId ~= ownerId then
				firePlayerPriorityToast(plr, "OWNER ONLY: Unlock your own T" .. targetTier .. " Cannon!", 0, 0, Color3.fromRGB(255, 118, 72))
				return
			end
			local destPos, deckName
			if _G.GetTierEntrancePos then
				destPos, deckName = _G.GetTierEntrancePos(targetTier)
			elseif _G.PickRandomTierDeck then
				destPos, deckName = _G.PickRandomTierDeck(targetTier)
			end
			if not destPos then return end
			deckName = deckName or ("T" .. tostring(targetTier) .. " Start")
			local dist = (destPos - hrp.Position).Magnitude
			BasePropBuilder.fireCannonFX(baseFolder, targetTier)
			LaunchPlayerRE:FireClient(plr, destPos, math.clamp(dist / 250.0, 1.0, 2.9))
			firePlayerPriorityToast(plr, "LAUNCHED -> " .. deckName .. " (START)!", 0, 0, tier.color)
			serverAddFlow(plr.UserId, 1)
			return
		end
		-- Allow AI clones to fire through the exact same cannon to targetTier maze start (S)!
		local clonesFolder = workspace:FindFirstChild("Clones")
		local m = hit:FindFirstAncestorOfClass("Model")
		if clonesFolder and m and m.Parent == clonesFolder and _G.LaunchCloneToTier then
			BasePropBuilder.fireCannonFX(baseFolder, targetTier)
			_G.LaunchCloneToTier(m, targetTier, cannon.Position)
		end
	end)
end
_G.BuildLauncherPad = buildLauncherPad

local ARCHETYPE_RANK = { jumper = 1, dasher = 2, leaper = 3, grappler = 4, apex = 5 }
local function applyPadEffect(st: TycoonStateData, def: GameConfig.PadDef)
	if def.kind == "chamber" then
		local ch = st.chamber; ch.unlocked = true
		if def.archetype and (ARCHETYPE_RANK[def.archetype] or 0) >= (ARCHETYPE_RANK[ch.archetype] or 0) then
			ch.archetype = def.archetype
		end
		if def.maxClones then ch.maxClones = math.max(ch.maxClones, def.maxClones) end
		if def.interval then ch.interval = math.min(ch.interval, def.interval) end
		if def.lifeMult then st.lifeMult *= def.lifeMult end
		if def.speedMult then st.speedMult *= def.speedMult end
		if def.magnetMult then st.magnetMult *= def.magnetMult end
		updateChamberVisual(st)
	elseif def.kind == "income" then st.incomeRate += (def.rate :: number)
	elseif def.kind == "selfGear" then
		if def.gear == "dash" then st.hasDash = true
		elseif def.gear == "leap" then st.hasLeap = true
		elseif def.gear == "grapple" then st.hasGrapple = true
		elseif def.gear == "tether" then st.tetherBoost = true
		elseif def.gear == "speed" then st.walkSpeedMult = (st.walkSpeedMult or 1.0) * 1.30
		elseif def.gear == "cooldown" then st.dashCdMult = (st.dashCdMult or 1.0) * 0.65
		elseif def.gear == "magnet" then st.playerMagnetMult = (st.playerMagnetMult or 1.0) * 1.55
		elseif def.gear == "combo" then
			-- A bonus bigger than the exact currency domain cannot be represented
			-- by even a one-unit payout. Reject that tuning; keep fractional tuning.
			local bonus = economyNonnegNumber("SELF_COMBO_MULT_BONUS", 0.30, MAX_ACCOUNT_INTEGER)
			st.comboBonus = math.min(MAX_ACCOUNT_INTEGER, (st.comboBonus or 0) + bonus)
			st.comboWindowBonus = (st.comboWindowBonus or 0) + 6.0
		elseif def.gear == "impulse" then st.impulseMult = (st.impulseMult or 1.0) * 1.20 end
	elseif def.kind == "utility" then
		if def.effect == "gemRefiner" then st.gemRefiner = (st.gemRefiner or 0) + (def.mult or 0.30)
		elseif def.effect == "solarAura" then st.solarAura = (st.solarAura or 1.0) * (def.mult or 1.45)
		elseif def.effect == "echoLink" then st.echoLink = true
		elseif def.effect == "surveyLens" then st.surveyLens = true
		elseif def.effect == "compound" then st.compoundVault = true; st.nextInterestAt = os.clock() + 60 end
	elseif def.kind == "launcher" then
		st.maxLauncherTier = math.max(st.maxLauncherTier or 1, def.targetTier :: number)
		if st.baseFolder then
			local pads = st.baseFolder:FindFirstChild("Pads")
			local pad = pads and pads:FindFirstChild(def.id)
			if pad then buildLauncherPad(st.baseFolder, pad :: BasePart, def.targetTier :: number) end
		end
	end
end
_G.ApplyPadEffect = applyPadEffect

local function tryBuyPad(st: TycoonStateData, padId, freeGrant)
	if not st or not st.baseFolder then return false end
	if not freeGrant and (not st.dataLoaded or not hasValidLedger(st)) then return false end
	local def = nil
	for _, d in ipairs(GameConfig.BASE_PADS :: {GameConfig.PadDef}) do if d.id == padId then def = d; break end end
	if not def or st.ownedPads[def.id] then return false end
	if not freeGrant and not padReqMet(st, def) then return false end
	if not freeGrant then
		if not isAccountInteger(def.cost) or getBalance(st, def.currency) < def.cost then return false end
		if addBalance(st, def.currency, -def.cost) ~= -def.cost then return false end
	end
	st.ownedPads[def.id] = true
	local pads = st.baseFolder:FindFirstChild("Pads")
	local pad = pads and pads:FindFirstChild(def.id)
	if pad then
		pad:SetAttribute("Purchased", true); pad:SetAttribute("Visible", false);
		(pad :: BasePart).Transparency = 1
		local topBtn = pad:FindFirstChild("BtnTop"); if topBtn then (topBtn :: BasePart).Transparency = 1 end
		local tr = pad:FindFirstChild("PadTrim"); if tr then (tr :: BasePart).Transparency = 1 end
		local bg = pad:FindFirstChild("LabelGui"); if bg then (bg :: BillboardGui).Enabled = false end
		setStarterBeaconVisible(pad, false)
		spawnBuiltProp(st, pad :: BasePart, def)
	end
	applyPadEffect(st, def)
	refreshPadVisibility(st)
	if not freeGrant then notifyQuestWithPriority(st, "buy_pad", 1) end
	return true
end
_G.BuyPad = tryBuyPad

AscendNowRE.OnServerEvent:Connect(function(plr)
	local st = TycoonState[plr.UserId]
	if not st or not st.dataLoaded or not hasValidLedger(st) or st.ascensionCount >= MAX_ACCOUNT_INTEGER then return end
	local gain = pendingAstralShards(st)
	if gain <= 0 then
		firePriorityToast(st, "Reach $100K lifetime Cash to Ascend!", 0, 0, Color3.fromRGB(255, 132, 92))
		return
	end
	st.astralShards = (st.astralShards or 0) + gain
	st.totalShardsEarned = (st.totalShardsEarned or 0) + gain
	st.ascensionCount = (st.ascensionCount or 0) + 1
	if _G.ClearPlayerBeacons then _G.ClearPlayerBeacons(plr.UserId) end
	local ls = plr:FindFirstChild("leaderstats")
	if ls then ls.Cash.Value = 0; ls.Gems.Value = 0 end
	st.cash = 0; st.gems = 0
	(st :: { ownedPads: { [string]: boolean } }).ownedPads = {}
	-- Retire the old chamber models before replacing its active-clone registry.
	-- Their destroyed roots/models are pruned by CloneDirector on its next tick.
	resetBaseVisuals(st.baseFolder, st)
	st.chamber = { unlocked = false, archetype = "jumper", maxClones = 0, interval = 6.0, lastSpawn = -99, active = {} }
	st.armyCount = 0
	st.incomeRate = 0; st.hasDash = false; st.hasLeap = false; st.hasGrapple = false; st.tetherBoost = false
	st.walkSpeedMult = 1.0; st.dashCdMult = 1.0; st.impulseMult = 1.0; st.playerMagnetMult = 1.0
	st.comboBonus = 0; st.comboWindowBonus = 0; st.gemRefiner = 0; st.solarAura = 1.0
	st.lifeMult = 1.0; st.speedMult = 1.0; st.magnetMult = 1.0; st.maxLauncherTier = 1
	st.echoLink = false; st.surveyLens = false; st.compoundVault = false
	st.unbankedHeat = 0; st.unbankedRawCash = 0; st.flowStacks = 0
	st.lastFlowTime = -999; st.flowGraceUntil = nil; st.lastFlowPos = nil
	st.cloneEarnLog = {}; st.cloneBatchStart = nil; st.cloneBatchCash = 0; st.cloneBatchGems = 0; st.cloneBatchCount = 0; st.lastPriorityToastAt = -999
	st.combo = 0; st.lastManualClaim = -999; st.lastManualClear = -999; st.lastClearedRoomId = nil; st.echoHeatProcs = 0
	st.kineticUntil = 0; st.gemFrac = 0; st.cloneGemFrac = 0
	st.roomClearCd = {}; st.discoveredBlocks = {}; st.playerClearedBlocks = {}
	st.masteredTiers = { false, false, false, false, false }
	st.quests = {}; st.claimsByTier = { 0, 0, 0, 0, 0 }; st.nextInterestAt = math.huge
	st.clearedVersion = (st.clearedVersion or 0) + 1
	recomputeRelicStats(st)
	if st.perks and st.perks.perk_dash then
		tryBuyPad(st, "self_dash", true)
	end
	refreshPadVisibility(st); updateChamberVisual(st); updateSpecVisual(st)
	if _G.PushStateSync then _G.PushStateSync(st) end
	if _G.SavePlayerData then _G.SavePlayerData(plr, true) end
	RareAlertRE:FireAllClients(string.format("%s ASCENDED! +%d Astral Shards (Global x%.1f!)", plr.Name, gain, 1 + st.astralShards * 0.5), Color3.fromRGB(255, 224, 108))
end)

BuyPerkRE.OnServerEvent:Connect(function(plr, perkId)
	local st = TycoonState[plr.UserId]
	local def = typeof(perkId) == "string" and PERK_BY_ID[perkId] or nil
	if not st or not st.dataLoaded or not def or not hasValidLedger(st) or not isAccountInteger(def.cost) then return end
	st.perks = st.perks or {}
	if st.perks[perkId] then return end
	if (st.astralShards or 0) < def.cost then return end
	if perkId == "perk_dash" and not st.ownedPads.self_dash then
		if not tryBuyPad(st, "self_dash", true) then return end
	end
	st.astralShards -= def.cost
	st.perks[perkId] = true
	if _G.SavePlayerData then _G.SavePlayerData(plr, true) end
	firePriorityToast(st, "PERK UNLOCKED: " .. def.name, 0, 0, def.color)
end)

local function newTycoonState(plrOrNil: Player?, ownerName: string, baseFolder: Instance?, isVirtual: boolean?): TycoonStateData
	return {
		player = plrOrNil, ownerName = ownerName, isVirtual = isVirtual or false, baseFolder = baseFolder,
		ownedPads = {},
		chamber = { unlocked = false, archetype = "jumper", maxClones = 0, interval = 6.0, lastSpawn = -99, active = {} },
		chamberSpec = "balanced", flowStacks = 0, lastFlowTime = -999, flowGraceUntil = nil, lastFlowPos = nil, lastRecall = -999,
		cloneEarnLog = {}, cloneBatchStart = nil, cloneBatchCash = 0, cloneBatchGems = 0, cloneBatchCount = 0, lastPriorityToastAt = -999,
		incomeRate = 0, hasDash = false, hasLeap = false, hasGrapple = false, tetherBoost = false,
		walkSpeedMult = 1.0, dashCdMult = 1.0, impulseMult = 1.0, playerMagnetMult = 1.0,
		comboBonus = 0, comboWindowBonus = 0, gemRefiner = 0, solarAura = 1.0,
		echoLink = false, surveyLens = false, compoundVault = false, kineticUntil = 0, nextInterestAt = math.huge,
		lifeMult = 1.0, speedMult = 1.0, magnetMult = 1.0, maxLauncherTier = 1,
		combo = 0, lastManualClaim = -999, lastManualClear = -999, lastClearedRoomId = nil, echoHeatProcs = 0, armyCount = 0,
		unbankedHeat = 0, unbankedRawCash = 0, onHub = true,
		gemFrac = 0, cloneGemFrac = 0,
		discoveredBlocks = {}, playerClearedBlocks = {},
		masteredTiers = { false, false, false, false, false },
		roomClearCd = {}, clearedVersion = 0, savedWorldSeed = nil, lastDashSrv = nil, lastGrapSrv = nil, lastLeapSrv = nil, lastPhoenix = nil, lastSpecSwap = nil,
		dataLoaded = (isVirtual == true),
		totalPlayerClears = 0, bestStreak = 0, ascensionCount = 0,
		relics = {}, equippedRelics = {},
		relicSpeedMult = 1.0, relicGemAdd = 0.0, relicRateMult = 1.0, relicMagnetMult = 1.0, relicExploreMult = 1.0, hasPhoenix = false,
		astralShards = 0, totalShardsEarned = 0, lifetimeCash = 0, perks = {},
		cash = boundedReward(GameConfig.ECONOMY.START_CASH), gems = 0, crystals = 0,
		claimsByTier = { 0, 0, 0, 0, 0 },
	}
end
_G.NewTycoonState = newTycoonState

-- Room Clear Payout Engine (primary gameplay reward replacing random crystal/discovery freebies!)
-- sourceLabel: "player" for human player; archetype displayName string for clones.
_G.ClearRoom = function(ownerOrSt, roomId, sourceLabel)
	local st = resolveState(ownerOrSt)
	local cw = _G.CurrentWorld
	local bm = cw and cw.blocks and cw.blocks[roomId]
	if not st or not st.dataLoaded or not hasValidLedger(st) or not hasValidClearCounters(st) or not bm then return false end
	local now = os.clock()
	local nowEpoch = os.time()
	local isPlayer = (sourceLabel == "player")
	st.roomClearCd = st.roomClearCd or {}
	local cdKey = roomId .. (isPlayer and "_p" or "_c")
	local cdDur = isPlayer and (GameConfig.ECONOMY.ROOM_CLEAR_CD_PLAYER or 20.0) or (GameConfig.ECONOMY.ROOM_CLEAR_CD_CLONE or 28.0)
	if nowEpoch < (st.roomClearCd[cdKey] or 0) then return false end
	st.roomClearCd[cdKey] = nowEpoch + cdDur

	local ti = bm.tier or 1
	local baseCash = GameConfig.ECONOMY.ROOM_CLEAR_CASH[ti] or 60
	local baseGems = GameConfig.ECONOMY.ROOM_CLEAR_GEMS[ti] or 0
	local firstClear = false
	st.discoveredBlocks = st.discoveredBlocks or {}
	st.playerClearedBlocks = st.playerClearedBlocks or {}
	st.masteredTiers = st.masteredTiers or { false, false, false, false, false }

	local modCash = (cw.modifier and cw.modifier.cashMult) or 1.0
	local modGem = (cw.modifier and cw.modifier.gemMult) or 1.0
	local shardMult = 1.0 + (st.astralShards or 0) * (GameConfig.ECONOMY.SHARD_MULT or 0.5)
	local stormCash, stormGem = 1.0, 1.0
	if _G.GetStormMults then stormCash, stormGem = _G.GetStormMults(ti) end
	local hasGolden = (st.perks and st.perks.perk_golden) == true

	local cashGain, gemGain, tag
	local advanceStreak = false
	if isPlayer then
		expireFlow(st, now)
		st.discoveredBlocks[roomId] = true
		if not st.playerClearedBlocks[roomId] then
			st.playerClearedBlocks[roomId] = true
			firstClear = true
		end
		-- Anti-AFK single-pad rule: moving to a different room advances combo, heat, and echoLink window
		local movedRoom = (roomId ~= st.lastClearedRoomId)
		local win = GameConfig.ECONOMY.COMBO_WINDOW + (st.comboWindowBonus or 0)
		local effCombo = 0
		if movedRoom then
			if (now - (st.lastManualClaim or -999)) <= win then
				st.combo = math.min(GameConfig.ECONOMY.COMBO_CAP, (st.combo or 0) + GameConfig.ECONOMY.COMBO_STEP)
			else
				st.combo = 0
			end
			effCombo = st.combo
			st.lastManualClaim = now
			st.lastManualClear = now
			st.echoHeatProcs = 0
			advanceStreak = true
			st.lastClearedRoomId = roomId
		else
			effCombo = 0
			st.combo = 0
		end
		st.totalPlayerClears = math.min(MAX_ACCOUNT_INTEGER, (st.totalPlayerClears or 0) + 1)
		if st.ownedPads and st.ownedPads.vault_tube_2 then st.kineticUntil = now + 20.0 end

		local firstMult = firstClear and (GameConfig.ECONOMY.FIRST_CLEAR_MULT or 2.2) or 1.0
		local surveyMult = (firstClear and st.surveyLens) and 1.5 or 1.0
		local exploreMult = firstClear and (st.relicExploreMult or 1.0) or 1.0
		local flowBonus = (st.flowStacks or 0) * (GameConfig.EVENTS.FLOW_BONUS_PER_STACK or 0.10)
		local mult = (1.0 + effCombo + (st.comboBonus or 0) + flowBonus) * (st.solarAura or 1.0) * modCash * stormCash * shardMult * firstMult * surveyMult * exploreMult
		cashGain = boundedReward(baseCash * mult, 1)
		local exactGems = baseGems * (firstClear and 1.5 or 1.0) * modGem * stormGem
		local flatBonus = (firstClear and hasGolden) and 1.0 or 0
		gemGain = addGemReward(st, exactGems, false, flatBonus)
		st.clearedVersion = (st.clearedVersion or 0) + 1
		tag = firstClear and ("FIRST CLEAR: " .. bm.name) or ("CLEARED: " .. bm.name)

		if firstClear then
			local tierRooms = cw.blocksByTier and cw.blocksByTier[ti]
			if tierRooms and #tierRooms > 0 and not st.masteredTiers[ti] then
				local allDone = true
				for _, r in ipairs(tierRooms) do
					if not st.playerClearedBlocks[r.id] then allDone = false; break end
				end
				if allDone then
					st.masteredTiers[ti] = true
					-- SOLAR_AURA_APPLIES_TO_GEMS governs non-mastery gem payouts;
					-- SOLAR_AURA_APPLIES_TO_MASTERY governs both mastery cash and mastery gems once, never double-multiplied.
					local masteryAura = economyBool("SOLAR_AURA_APPLIES_TO_MASTERY", false) and getSolarAuraMult(st) or 1.0
					local mCash = boundedReward(baseCash * (GameConfig.ECONOMY.TIER_MASTERY_CASH_MULT or 3.0) * shardMult * modCash * stormCash * masteryAura)
					local mGems = addGemRewardInternal(st, math.max(2, baseGems * (GameConfig.ECONOMY.TIER_MASTERY_GEM_MULT or 2.0)) * modGem * stormGem * masteryAura, false, 0, false)
					mCash = addBalance(st, "Cash", mCash)
					if not st.isVirtual and st.player and st.player.Parent then
						RareAlertRE:FireClient(st.player, string.format("TIER %d MASTERED! +$%d +%d◆", ti, mCash, mGems), GameConfig.WORLD_TIERS[ti].color)
					end
					if ti >= 3 then rollRelicDrop(st, "T" .. ti .. " Mastery") end
				end
			end
		end
	else
		st.discoveredBlocks[roomId] = true
		local spec = getSpec(st)
		local activityMult = cloneEconomyMultiplier(st, now)
		cashGain = boundedReward(baseCash * (GameConfig.ECONOMY.CLONE_CLEAR_MULT or 0.25) * spec.payout * (st.solarAura or 1.0) * modCash * stormCash * shardMult * activityMult, activityMult == 1.0 and 1 or 0)
		gemGain = addGemReward(st, baseGems * (GameConfig.ECONOMY.CLONE_GEM_MULT or 0.20) * (spec.gemMult or 1.0) * modGem * stormGem * activityMult, true, 0)
		if st.echoLink and (st.unbankedRawCash or 0) > 0 and not st.onHub and (now - (st.lastManualClear or -999)) <= 45.0 and (st.echoHeatProcs or 0) < 4 then
			st.unbankedHeat = math.min(GameConfig.ECONOMY.STREAK_CAP or 4.0, (st.unbankedHeat or 0) + 0.05)
			st.echoHeatProcs = (st.echoHeatProcs or 0) + 1
		end
		tag = (sourceLabel or "Clone") .. " cleared " .. bm.name
	end

	cashGain = addBalance(st, "Cash", cashGain)
	if advanceStreak then
		accrueStreak(st, baseCash, (GameConfig.ECONOMY.STREAK_PER_GRAB or 0.25) + (ti - 1) * (GameConfig.ECONOMY.STREAK_TIER_BONUS or 0.25))
	end
	if st.claimsByTier then st.claimsByTier[ti] = (st.claimsByTier[ti] or 0) + 1 end
	notifyQuestWithPriority(st, "clear_rooms", 1, ti)
	notifyQuestWithPriority(st, "clear_tier", 1, ti)
	if st.isVirtual then
		st.crystals = math.min(MAX_ACCOUNT_INTEGER, (st.crystals or 0) + 1)
	elseif st.player and st.player.Parent then
		local counter = ((st.player :: unknown) :: {leaderstats: {Crystals: IntValue}}).leaderstats.Crystals
		counter.Value = math.min(MAX_ACCOUNT_INTEGER, counter.Value + 1)
		if isPlayer then
			firePriorityToast(st, tag, cashGain, gemGain, firstClear and Color3.fromRGB(98, 255, 162) or GameConfig.WORLD_TIERS[ti].color, now)
		else
			recordCloneEarning(st, cashGain, gemGain, now)
		end
	end
	return true
end

-- Room Clear trigger loop + Boss Drop crystal pickup (NO random socket spawning!)
task.spawn(function()
	local world = workspace:WaitForChild("CloneWorld")
	local crystals = world:WaitForChild("ActiveCrystals")
	while true do
		task.wait(0.15)
		local cw = _G.CurrentWorld
		local list = crystals:GetChildren()
		for _, plr in ipairs(Players:GetPlayers()) do
			local st = TycoonState[plr.UserId]
			local hrp = plr.Character and plr.Character:FindFirstChild("HumanoidRootPart")
			if st and hrp then
				local grabR = GameConfig.MAP.PLAYER_CLAIM_RADIUS * (st.playerMagnetMult or 1.0) * (st.relicMagnetMult or 1.0)
				for _, c in ipairs(list) do
					if c.Parent and not c:GetAttribute("Claimed") and (hrp.Position - c.Position).Magnitude <= grabR then
						_G.ClaimCrystal(st, c, "player")
					end
				end
				if cw and cw.blocks and st.dataLoaded and plr:GetAttribute("BaseAssigned") and os.clock() >= (plr:GetAttribute("SpawnProtectedUntil") or 0) then
					local clearR = math.min(18.0, 14.5 * math.sqrt(math.min(1.55, (st.playerMagnetMult or 1.0) * (st.relicMagnetMult or 1.0))))
					local at = world:FindFirstChild("ActiveTower")
					local geo = at and at:FindFirstChild("Geometry")
					local wallRp = nil
					if geo then
						wallRp = RaycastParams.new()
						wallRp.FilterType = Enum.RaycastFilterType.Include
						wallRp.FilterDescendantsInstances = { geo }
						wallRp.RespectCanCollide = true
					end
					for id, bm in pairs(cw.blocks) do
						if bm.clearPos then
							local dx = hrp.Position.X - bm.clearPos.X
							local dz = hrp.Position.Z - bm.clearPos.Z
							local dy = math.abs(hrp.Position.Y - bm.clearPos.Y)
							if (dx * dx + dz * dz) <= (clearR * clearR) and dy <= 8.0 then
								local targetPt = bm.clearPos + Vector3.new(0, 1.5, 0)
								if not wallRp or workspace:Raycast(hrp.Position, targetPt - hrp.Position, wallRp) == nil then
									_G.ClearRoom(st, id, "player")
								end
							end
						end
					end
				end
			end
		end
	end
end)

local function setupPlayer(plr)
	local ls = Instance.new("Folder", plr); ls.Name = "leaderstats"
	local cash = Instance.new("IntValue", ls); cash.Name = "Cash"; cash.Value = boundedReward(GameConfig.ECONOMY.START_CASH)
	local gems = Instance.new("IntValue", ls); gems.Name = "Gems"; gems.Value = 0
	local cr = Instance.new("IntValue", ls); cr.Name = "Crystals"; cr.Value = 0

	local world = workspace:WaitForChild("CloneWorld")
	local chosen = nil
	for _, bf in ipairs(world:WaitForChild("Bases"):GetChildren()) do
		if (bf:GetAttribute("OwnerUserId") or 0) == 0 then
			bf:SetAttribute("OwnerUserId", plr.UserId); chosen = bf; break
		end
	end

	local st = newTycoonState(plr, plr.Name, chosen, false)
	TycoonState[plr.UserId] = st

	if chosen then
		disconnectBaseConns(chosen)
		local conns = {}
		baseConns[chosen] = conns
		local sp = chosen:FindFirstChild("Spawn")
		if sp and sp:IsA("SpawnLocation") then plr.RespawnLocation = sp end
		local function moveCharToBase(char)
			if not char or not char.Parent or not sp then return end
			local hrp = char:WaitForChild("HumanoidRootPart", 5)
			local hum = char:FindFirstChildOfClass("Humanoid") or char:WaitForChild("Humanoid", 5)
			if not hrp or not hum or hum.Health <= 0 then return end
			plr:SetAttribute("SpawnProtectedUntil", os.clock() + 2.5)
			hrp.AssemblyLinearVelocity = Vector3.zero; hrp.AssemblyAngularVelocity = Vector3.zero
			char:PivotTo(sp.CFrame + Vector3.new(0, 4.5, 0))
			st.flowStacks = 0
			st.flowGraceUntil = nil
			plr:SetAttribute("BaseAssigned", true)
		end
		local function placeCharacter(char)
			moveCharToBase(char)
			task.delay(0.25, function()
				local hrp = char and char.Parent and char:FindFirstChild("HumanoidRootPart")
				if hrp and sp and (hrp.Position.Y < 10 or (hrp.Position - sp.Position).Magnitude > 100) then
					moveCharToBase(char)
				end
			end)
		end
		table.insert(conns, plr.CharacterAdded:Connect(placeCharacter))
		plr:SetAttribute("SpawnProtectedUntil", os.clock() + 3.0)
		task.spawn(function()
			if plr.Character then
				local existingHum = plr.Character:FindFirstChildOfClass("Humanoid")
				if existingHum and existingHum.Health > 0 then placeCharacter(plr.Character) else plr:LoadCharacter() end
			else
				plr:LoadCharacter()
			end
		end)
		refreshPadVisibility(st); updateChamberVisual(st); updateSpecVisual(st)
		local wt0 = os.clock()
		while not _G.CurrentWorld and (os.clock() - wt0) < 10.0 do
			if not plr.Parent or TycoonState[plr.UserId] ~= st then disconnectBaseConns(chosen); return end
			task.wait(0.1)
		end
		if not plr.Parent or TycoonState[plr.UserId] ~= st then disconnectBaseConns(chosen); return end
		if not _G.CurrentWorld then
			st.dataLoaded = false
			plr:Kick("World failed to initialize; please rejoin.")
			disconnectBaseConns(chosen)
			return
		end
		if _G.LoadPlayerData then _G.LoadPlayerData(plr, st) end
		if not plr.Parent or TycoonState[plr.UserId] ~= st then disconnectBaseConns(chosen); return end
		recomputeRelicStats(st); updateSpecVisual(st)
		BasePropBuilder.applyReactiveLandmarks(chosen, st)

		local padWarnCd = {}
		for _, pad in ipairs(chosen:WaitForChild("Pads"):GetChildren()) do
			table.insert(conns, pad.Touched:Connect(function(hit)
				local hitPlr = Players:GetPlayerFromCharacter(hit.Parent)
				if not hitPlr and hit.Parent and hit.Parent.Parent then hitPlr = Players:GetPlayerFromCharacter(hit.Parent.Parent) end
				if hitPlr ~= plr then return end
				if pad:GetAttribute("Purchased") or not pad:GetAttribute("Visible") then return end
				if not st.dataLoaded then
					firePlayerPriorityToast(plr, "SAVES OFFLINE - PLEASE REJOIN!", 0, 0, Color3.fromRGB(255, 118, 72))
					return
				end
				local pid = pad:GetAttribute("PadId")
				if tryBuyPad(st, pid, false) then
					-- Speed/ability multipliers sync via StateSyncRE to shared MotionController
				else
					local now = os.clock()
					if (now - (padWarnCd[pid] or -99)) >= 1.5 then
						padWarnCd[pid] = now
						for _, d in ipairs(GameConfig.BASE_PADS :: {GameConfig.PadDef}) do
							if d.id == pid then
								local need = math.max(0, d.cost - getBalance(st, d.currency))
								local unit = (d.currency == "Gems") and (tostring(need) .. "◆") or ("$" .. tostring(need))
								firePlayerPriorityToast(plr, "NEED " .. unit .. " MORE!", 0, 0, Color3.fromRGB(255, 108, 78))
								break
							end
						end
					end
				end
			end))
		end

		local specConsole = chosen:FindFirstChild("SpecConsole")
		if specConsole then
			for _, spPad in ipairs(specConsole:GetChildren()) do
				table.insert(conns, spPad.Touched:Connect(function(hit)
					local hitPlr = Players:GetPlayerFromCharacter(hit.Parent)
					if not hitPlr and hit.Parent and hit.Parent.Parent then hitPlr = Players:GetPlayerFromCharacter(hit.Parent.Parent) end
					if hitPlr ~= plr then return end
					local sid = spPad:GetAttribute("SpecId")
					if sid and GameConfig.CHAMBER_SPECS[sid] and st.chamberSpec ~= sid then
						st.chamberSpec = sid; updateSpecVisual(st)
						firePlayerPriorityToast(plr, "SPEC: " .. GameConfig.CHAMBER_SPECS[sid].label, 0, 0, GameConfig.CHAMBER_SPECS[sid].color)
					end
				end))
			end
		end
	end
end

RecallToBaseRE.OnServerEvent:Connect(function(plr)
	local st = TycoonState[plr.UserId]
	local hrp = plr.Character and plr.Character:FindFirstChild("HumanoidRootPart")
	if not st or not st.dataLoaded or not st.baseFolder or not hrp or not hasValidLedger(st) then return end
	local now = os.clock()
	if (now - (st.lastRecall or -999)) < 3.0 then return end
	local cloneWorld = workspace:FindFirstChild("CloneWorld")
	local bases = cloneWorld and cloneWorld:FindFirstChild("Bases")
	local activeTower = cloneWorld and cloneWorld:FindFirstChild("ActiveTower")
	local geo = activeTower and activeTower:FindFirstChild("Geometry")
	if not bases or not geo then return end
	local killY = GameConfig.MAP.KILL_FLOOR_Y or 2.0
	local rp = RaycastParams.new()
	rp.FilterType = Enum.RaycastFilterType.Include
	rp.FilterDescendantsInstances = { geo, bases }
	rp.RespectCanCollide = true
	local hit = workspace:Raycast(hrp.Position, Vector3.new(0, -6.5, 0), rp)
	if not hit or hrp.Position.Y <= (killY + 18) or math.abs(hrp.AssemblyLinearVelocity.Y) > 12 then
		firePlayerPriorityToast(plr, "Land safely to Recall & Bank!", 0, 0, Color3.fromRGB(255, 132, 92))
		return
	end
	st.lastRecall = now
	st.lastFlowPos = nil
	if (st.unbankedHeat or 0) >= 0.14 then
		bankStreak(st, true, now)
	end
	(LaunchPlayerRE :: RemoteEvent):FireClient(plr, ((st.baseFolder :: unknown) :: {Spawn: BasePart}).Spawn.CFrame + Vector3.new(0, 4, 0), -1)
end)

SetChamberSpecRE.OnServerEvent:Connect(function(plr, sid)
	local st = TycoonState[plr.UserId]
	local now = os.clock()
	if st and st.dataLoaded and (now - (st.lastSpecSwap or -999)) >= 0.3 and typeof(sid) == "string" and GameConfig.CHAMBER_SPECS[sid] then
		st.lastSpecSwap = now; st.chamberSpec = sid; updateSpecVisual(st)
	end
end)

Players.PlayerAdded:Connect(setupPlayer)
for _, p in ipairs(Players:GetPlayers()) do task.spawn(setupPlayer, p) end
Players.PlayerRemoving:Connect(function(plr)
	if _G.ClearPlayerBeacons then _G.ClearPlayerBeacons(plr.UserId) end
	if _G.SavePlayerData then _G.SavePlayerData(plr, true) end
	local st = TycoonState[plr.UserId]
	if st then
		st.cloneEarnLog = {}
		st.cloneBatchStart = nil
		st.cloneBatchCash = 0
		st.cloneBatchGems = 0
		st.cloneBatchCount = 0
		resetBase(st.baseFolder, st)
	end
	TycoonState[plr.UserId] = nil
end)

local function pushStateSync(st: TycoonStateData)
	if not st or st.isVirtual or not st.player or not st.player.Parent then return end
	local now = os.clock()
	local isStudio = RunService:IsStudio()
	local win = GameConfig.ECONOMY.COMBO_WINDOW + (st.comboWindowBonus or 0)
	local activeCombo = ((now - (st.lastManualClaim or -999)) <= win) and (st.combo or 0) or 0
	local flowBonus = (st.flowStacks or 0) * (GameConfig.EVENTS.FLOW_BONUS_PER_STACK or 0.10)
	local ch = st.chamber
	local arch = ch and GameConfig.ARCHETYPES[ch.archetype] or GameConfig.ARCHETYPES.jumper
	local cw = _G.CurrentWorld
	local modCash = (cw and cw.modifier and cw.modifier.cashMult) or 1.0
	local modGem = (cw and cw.modifier and cw.modifier.gemMult) or 1.0
	local shardMult = 1.0 + (st.astralShards or 0) * (GameConfig.ECONOMY.SHARD_MULT or 0.5)
	local ev = _G.ActiveEvent
	local ownedRelics = {}
	for rid, has in pairs(st.relics or {}) do if has then table.insert(ownedRelics, rid) end end
	local clearedRooms = {}
	local playerCleared = 0
	for rid, ok in pairs(st.playerClearedBlocks or {}) do
		if ok then playerCleared += 1; table.insert(clearedRooms, rid) end
	end
	local discCount = 0
	for _, ok in pairs(st.discoveredBlocks or {}) do if ok then discCount += 1 end end
	local cashBal = getBalance(st, "Cash")
	local gemBal = getBalance(st, "Gems")
	local affordablePads = 0
	local nextUpgrade = nil
	local bestSort = math.huge
	for _, d in ipairs(GameConfig.BASE_PADS :: {GameConfig.PadDef}) do
		if not st.ownedPads[d.id] and padReqMet(st, d) then
			local bal = (d.currency == "Gems") and gemBal or cashBal
			if bal >= d.cost then affordablePads += 1 end
			local sortKey = (d.currency == "Gems") and (d.cost * 400) or d.cost
			if sortKey < bestSort then
				bestSort = sortKey
				nextUpgrade = { label = d.label, cost = d.cost, currency = d.currency, remaining = math.max(0, d.cost - bal) }
			end
		end
	end
	local cloneCashPerSec, cloneGemsPerMin = pruneCloneEarnings(st, now)
	StateSyncRE:FireClient(st.player, {
		cash = cashBal,
		gems = gemBal,
		isStudio = isStudio,
		army = st.armyCount,
		chamberTier = ch.unlocked and arch.displayName or "Locked",
		chamberMax = ch.maxClones,
		chamberSpec = st.chamberSpec or "balanced",
		lifeMult = st.lifeMult,
		flowStacks = st.flowStacks or 0,
		cloneCashPerSec = cloneCashPerSec,
		cloneGemsPerMin = cloneGemsPerMin,
		streakMult = 1.0 + (st.unbankedHeat or 0),
		activeCombo = activeCombo,
		comboStep = GameConfig.ECONOMY.COMBO_STEP,
		comboCap = GameConfig.ECONOMY.COMBO_CAP,
		comboMult = (1.0 + activeCombo + (st.comboBonus or 0) + flowBonus) * (st.solarAura or 1.0) * shardMult * modCash,
		modCash = modCash,
		modGem = modGem,
		stormCashMult = (ev and ev.stormCashMult) or 1.0,
		stormCashMin = (ev and ev.stormCashMin) or 1,
		stormCashMax = (ev and ev.stormCashMax) or 5,
		stormGemMult = (ev and ev.stormGemMult) or 1.0,
		stormGemMin = (ev and ev.stormGemMin) or 1,
		stormGemMax = (ev and ev.stormGemMax) or 5,
		surveyLens = st.surveyLens == true,
		exploreMult = st.relicExploreMult or 1.0,
		hasGolden = (st.perks and st.perks.perk_golden) == true,
		gemRefiner = st.gemRefiner or 0,
		relicGemAdd = st.relicGemAdd or 0,
		gemFrac = st.gemFrac or 0,
		hasDash = st.hasDash, hasLeap = st.hasLeap, hasGrapple = st.hasGrapple,
		hasStarterGear = st.ownedPads.self_dash == true or st.ownedPads.self_speed == true,
		tetherBoost = st.tetherBoost, dashCdMult = st.dashCdMult, impulseMult = st.impulseMult,
		speedMult = (st.walkSpeedMult or 1.0) * (st.relicSpeedMult or 1.0),
		clearedVersion = st.clearedVersion or 0,
		clearedRooms = clearedRooms,
		playerCleared = playerCleared,
		discovered = discCount,
		masteredTiers = st.masteredTiers or { false, false, false, false, false },
		totalPlayerClears = st.totalPlayerClears or 0,
		bestStreak = st.bestStreak or 0,
		ascensionCount = st.ascensionCount or 0,
		totalBlocks = cw and cw.totalBlocks or 33,
		affordablePads = affordablePads,
		nextUpgrade = nextUpgrade,
		relics = ownedRelics,
		equippedRelics = st.equippedRelics or {},
		maxRelicSlots = maxRelicSlots(st),
		astralShards = st.astralShards or 0,
		pendingShards = pendingAstralShards(st),
		lifetimeCash = st.lifetimeCash or 0,
		perks = st.perks or {},
		ownedCount = (function() local n=0; for _ in pairs(st.ownedPads) do n+=1 end; return n end)(),
	})
end
_G.PushStateSync = pushStateSync

task.spawn(function()
	while true do
		task.wait(0.5)
		local now = os.clock()
		local killY = GameConfig.MAP.KILL_FLOOR_Y or 2.0
		for _, plr in ipairs(Players:GetPlayers()) do
			local ch = plr.Character
			local hrp = ch and ch:FindFirstChild("HumanoidRootPart")
			local hum = ch and ch:FindFirstChildOfClass("Humanoid")
			if hrp and hum and hum.Health > 0 and hrp.Position.Y <= killY + 2.2
				and plr:GetAttribute("BaseAssigned") and os.clock() >= (plr:GetAttribute("SpawnProtectedUntil") or 0) then
				if not (_G.TryPhoenixSave and _G.TryPhoenixSave(plr)) then
					if _G.OnPlayerAbyssDeath then _G.OnPlayerAbyssDeath(plr) end
					hum.Health = 0
				end
			end
		end
		for _, st in pairs(TycoonState) do
			local hrp = st.player and st.player.Character and st.player.Character:FindFirstChild("HumanoidRootPart")
			local hubFloor = st.baseFolder and st.baseFolder:FindFirstChild("Floor")
			local onHub = false
			if hrp and hubFloor then
				-- Floor is centered at baseCF local Z=+2, Y=-1.8! Shift back to baseCF datum!
				local floorPart = hubFloor :: BasePart
				local baseCF = floorPart.CFrame * CFrame.new(0, floorPart.Size.Y * 0.5, -2)
				local loc = baseCF:PointToObjectSpace((hrp :: BasePart).Position)
				local mp = GameConfig.MAP
				local inMain = (loc.X >= mp.BASE_X_MIN and loc.X <= mp.BASE_X_MAX and loc.Z >= mp.BASE_Z_MIN and loc.Z <= mp.BASE_Z_MAX)
				local inBelv = (loc.X >= mp.BELV_X_MIN and loc.X <= mp.BELV_X_MAX and loc.Z > mp.BASE_Z_MAX and loc.Z <= mp.BELV_Z_MAX)
				local inApron = (loc.X >= mp.APRON_X_MIN and loc.X <= mp.APRON_X_MAX and loc.Z >= mp.APRON_Z_MIN and loc.Z < mp.BASE_Z_MIN)
				onHub = (inMain or inBelv or inApron) and (loc.Y >= mp.BASE_Y_MIN and loc.Y <= mp.BASE_Y_MAX)
			end
			-- Next-affordable 12-stud beacon shaft (FREE strictly beats paid pads!)
			if st.baseFolder and not st.isVirtual and st.dataLoaded then
				local cashBal = getBalance(st, "Cash")
				local gemBal = getBalance(st, "Gems")
				local bestPad, bestKey = nil, math.huge
				local pads = st.baseFolder:FindFirstChild("Pads")
				if pads then
					for _, d in ipairs(GameConfig.BASE_PADS :: {GameConfig.PadDef}) do
						if not st.ownedPads[d.id] and padReqMet(st, d) then
							local bal = (d.currency == "Gems") and gemBal or cashBal
							if bal >= d.cost then
								local key = (d.cost == 0) and -1 or ((d.currency == "Gems") and (d.cost * 400) or d.cost)
								if key < bestKey then
									local p = pads:FindFirstChild(d.id)
									if p then bestKey = key; bestPad = p end
								end
							end
						end
					end
				end
				local nb = st.baseFolder:FindFirstChild("NextAffBeacon")
				if bestPad then
					if not nb then
						nb = Instance.new("Part", st.baseFolder)
						nb.Name = "NextAffBeacon"; nb.Shape = Enum.PartType.Cylinder
						nb.Size = Vector3.new(12.0, 2.2, 2.2); nb.Anchored = true; nb.CanCollide = false; nb.CastShadow = false
						nb.Material = Enum.Material.Neon; nb.Color = Color3.fromRGB(255, 224, 96); nb.Transparency = 0.58
					end
					(nb :: BasePart).CFrame = (bestPad :: BasePart).CFrame * CFrame.new(0, 6.2, 0) * CFrame.Angles(0, 0, math.rad(90))
				elseif nb then
					nb:Destroy()
				end
			end
			st.onHub = onHub
			if onHub and (st.unbankedHeat or 0) >= 0.14 then
				bankStreak(st, false, now)
			end
			expireFlow(st, now)
			flushCloneSummaryToast(st, now)
			pushStateSync(st)
		end
	end
end)

-- Passive income policy. Existing GameConfig retains the legacy kinetic boost and
-- interest behavior until the explicit redesigned economy fields are introduced.
local function tickPassiveEconomy(st: TycoonStateData, now: number, modCash: number)
	if not st.dataLoaded or not hasValidLedger(st) then return end
	local econ = GameConfig.ECONOMY
	local shardMult = 1.0 + (st.astralShards or 0) * (econ.SHARD_MULT or 0.5)
	local tubeWindow = econ.TUBE_KINETIC_WINDOW_SEC
	local tubeNewPolicy = tubeWindow ~= nil
	if st.incomeRate > 0 and (not tubeNewPolicy or economyActivityWithin(st, now, tubeWindow)) then
		-- New pad rates are labelled as active rates; no extra legacy 2x multiplier.
		local kinetic = (not tubeNewPolicy and now < (st.kineticUntil or 0)) and 2.0 or 1.0
		local mult = kinetic * (st.solarAura or 1.0) * shardMult * modCash
		addBalance(st, "Cash", boundedReward(st.incomeRate * mult))
	end
	if st.compoundVault and now >= (st.nextInterestAt or math.huge) then
		-- Advance even while inactive: no catch-up interest for AFK time.
		st.nextInterestAt = now + 60
		local window, capMult, configuredRate = econ.INTEREST_KINETIC_WINDOW_SEC, econ.INTEREST_CAP_TIER_MULT, econ.INTEREST_RATE_PER_MIN
		local legacy = window == nil and capMult == nil and configuredRate == nil
		-- Opt-in is atomic: never silently combine a partial policy with legacy
		-- unlimited AFK activity, minimum cap or interest rate.
		if not legacy then
			if not nonnegativeFinite(window) or not nonnegativeFinite(capMult) or not nonnegativeFinite(configuredRate) then return end
			if not economyActivityWithin(st, now, window) then return end
		end
		local bal = getBalance(st, "Cash")
		local maxTier = math.max(getMaxPlayerTier(st), getMaxCloneTier(st))
		local roomCash = econ.ROOM_CLEAR_CASH[maxTier] or 60
		local cap = legacy and math.max(2500, math.floor(roomCash * 1.5)) or math.floor(roomCash * capMult * shardMult)
		local rate = legacy and 0.05 or configuredRate
		local interest = boundedReward(math.min(cap, bal * rate))
		if interest > 0 then addBalance(st, "Cash", interest) end
	end
end

task.spawn(function()
	while true do
		task.wait(1.0)
		local now = os.clock()
		local cw = _G.CurrentWorld
		local modCash = (cw and cw.modifier and cw.modifier.cashMult) or 1.0
		for _, st in pairs(TycoonState) do
			tickPassiveEconomy(st, now, modCash)
		end
	end
end)
