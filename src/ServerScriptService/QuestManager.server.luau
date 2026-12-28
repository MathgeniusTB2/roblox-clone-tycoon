--!strict
-- Apex Clone Tycoon v2: 3-Slot Rolling Mini-Quests (supports explore_blk + bank_streak!)

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local GameConfig = require(ReplicatedStorage.Shared.GameConfig)

local remotes = ReplicatedStorage:FindFirstChild("Remotes") or Instance.new("Folder", ReplicatedStorage)
remotes.Name = "Remotes"
local QuestSyncRE = (remotes:FindFirstChild("QuestSync") or Instance.new("RemoteEvent", remotes)) :: RemoteEvent
QuestSyncRE.Name = "QuestSync"
local ClaimPopRE = (remotes:FindFirstChild("ClaimPop") or Instance.new("RemoteEvent", remotes)) :: RemoteEvent
ClaimPopRE.Name = "ClaimPop"

-- Explicit views of the shared owner, event and configuration contracts.
-- Quest templates and persisted/live quest entries deliberately share only
-- identity; the complete entry has progress and scaled rewards.
type QuestIdentity = { read id: string?, read kind: string }
type QuestTemplate = {
	read id: string?, read kind: string, read label: string, read goal: number,
	read minTier: number?, read hybrid: boolean?, read cashMult: number?,
	read gemMult: number?, read minGems: number?,
}
type Quest = {
	id: string?, kind: string, label: string, goal: number, prog: number,
	targetTier: number, rewardCash: number, rewardGems: number,
}
type QuestOwner = {
	isVirtual: boolean, player: Player?, ownedPads: { [string]: boolean }?,
	quests: { Quest }?, dataLoaded: boolean, astralShards: number?,
}
type QuestEventState = {
	surgeActive: boolean?, surgeTier: number?,
	beacons: { [string]: { tier: number, ownerId: number? } }?,
}
type QuestGlobals = {
	ActiveEvent: QuestEventState?, TycoonState: { [number]: QuestOwner }?,
	GetMaxPlayerTier: ((QuestOwner) -> number)?, GetMaxCloneTier: ((QuestOwner) -> number)?,
	CanCreditCurrentSurgeQuest: ((QuestOwner) -> boolean)?,
	HasValidEconomyLedger: ((QuestOwner) -> boolean)?,
	AddBalance: ((QuestOwner, string, number) -> number)?,
	AddGemReward: ((QuestOwner, number, boolean, number) -> number)?,
}
local questGlobals = _G :: QuestGlobals
local questTemplates = GameConfig.QUEST_POOL :: { QuestTemplate }

-- Match CrystalManager's exact integer account range. A valid shard count
-- can scale a quest reward above the maximum directly writable amount.
local MAX_ACCOUNT_INTEGER = 9007199254740991

local TIER3_UNLOCK_BIAS_IDS: { [string]: boolean } = {
	claim_beacon = true,
	shatter_guard = true,
}

local EARLY_BIAS_IDS: { [string]: boolean } = {
	buy_upgrade = true,
	bank_streak = true,
	chip_surge = true,
}

local MID_LATE_BIAS_IDS: { [string]: boolean } = {
	claim_beacon = true,
	shatter_guard = true,
	chip_surge = true,
	bank_streak = true,
	buy_upgrade = true,
}

local BIAS_ID_BY_KIND: { [string]: string } = {
	buy_pad = "buy_upgrade",
	bank_streak = "bank_streak",
	surge_hit = "chip_surge",
	beacon_cap = "claim_beacon",
	guard_break = "shatter_guard",
}

local PHYSICAL_PLAYER_QUEST_KINDS: { [string]: boolean } = {
	bank_streak = true,
	flow_chain = true,
	zip_ring = true,
	beacon_cap = true,
	guard_break = true,
}

local function canRollForActor(st: QuestOwner, q: QuestIdentity): boolean
	return PHYSICAL_PLAYER_QUEST_KINDS[q.kind] ~= true
		or (not st.isVirtual and st.player ~= nil and st.player.UserId ~= nil)
end

local function getQuestId(q: QuestIdentity?): string?
	return (q and (q.id or BIAS_ID_BY_KIND[q.kind])) or nil
end

local function isBiasedForTier(q: QuestIdentity, pTier: number, st: QuestOwner): boolean
	if not canRollForActor(st, q) then return false end
	local id = getQuestId(q)
	if not id then return false end
	if pTier >= 3 then
		return MID_LATE_BIAS_IDS[id] == true
	end
	return EARLY_BIAS_IDS[id] == true
end

local function isSurgeQuest(q: QuestIdentity): boolean
	return getQuestId(q) == "chip_surge" or q.kind == "surge_hit"
end

local function isBeaconQuest(q: QuestIdentity): boolean
	return getQuestId(q) == "claim_beacon" or q.kind == "beacon_cap"
end

-- Only physical players capture beacons. A beacon already owned by this
-- player cannot award another capture until its ownership changes.
local function canCreditBeaconQuest(st: QuestOwner, pTier: number, currentEventKind: string?): boolean
	if currentEventKind == "beacon_cap" then return true end
	local userId = st.player and st.player.UserId
	if userId == nil then return false end
	local beacons = questGlobals.ActiveEvent and questGlobals.ActiveEvent.beacons
	if type(beacons) ~= "table" then return false end
	for _, bc in pairs(beacons) do
		if type(bc.tier) == "number" and bc.tier <= pTier and bc.ownerId ~= userId then
			return true
		end
	end
	return false
end

local function rollQuest(st: QuestOwner, usedKinds: { [string]: boolean }, preferBias: boolean, currentEventKind: string?): Quest?
	local unbought = 0
	if st and st.ownedPads then
		for _, d in ipairs(GameConfig.BASE_PADS) do
			if not st.ownedPads[d.id] then unbought += 1 end
		end
	end
	local pTier = questGlobals.GetMaxPlayerTier and questGlobals.GetMaxPlayerTier(st) or 1
	local cTier = questGlobals.GetMaxCloneTier and questGlobals.GetMaxCloneTier(st) or 1
	local pool: { QuestTemplate } = {}
	for _, q in ipairs(questTemplates) do
		local okBuy = (q.kind ~= "buy_pad") or (unbought >= 2)
		local eligTier = q.hybrid and math.max(pTier, cTier) or pTier
		local okTier = (eligTier >= (q.minTier or 1))
		if not usedKinds[q.kind] and okBuy and okTier and canRollForActor(st, q) then
			table.insert(pool, q)
		end
	end
	-- The real quest pool always offers at least three feasible templates
	-- even to a fully upgraded virtual rival. If configuration shrinks,
	-- leave a slot empty rather than inventing an impossible/duplicate task.
	if #pool == 0 then return nil end

	local activeSurge = questGlobals.ActiveEvent and questGlobals.ActiveEvent.surgeActive == true
	local surgeTier = questGlobals.ActiveEvent and questGlobals.ActiveEvent.surgeTier
	local reachableSurge = activeSurge and type(surgeTier) == "number"
		and surgeTier >= 1 and surgeTier <= math.max(pTier, cTier)
	local canCreditSurge = reachableSurge and (currentEventKind == "surge_hit"
		or (questGlobals.CanCreditCurrentSurgeQuest and questGlobals.CanCreditCurrentSurgeQuest(st)))
	local canCreditBeacon = canCreditBeaconQuest(st, pTier, currentEventKind)
	-- Prefer objectives that can actually progress. An inactive surge can
	-- still be a valid future quest; avoid re-rolling an already credited
	-- active surge or already-owned/unreachable beacon when alternatives exist.
	local alternatives: { QuestTemplate } = {}
	for _, q in ipairs(pool) do
		if (not isSurgeQuest(q) or not activeSurge or canCreditSurge)
			and (not isBeaconQuest(q) or canCreditBeacon) then
			table.insert(alternatives, q)
		end
	end
	if #alternatives > 0 then pool = alternatives end

	local tpl: QuestTemplate? = nil
	if preferBias then
		-- At T3+, the newly unlocked beacon/guardian objective takes the
		-- single preferential slot; a reachable surge can still roll normally.
		if pTier >= 3 then
			local t3UnlockPool: { QuestTemplate } = {}
			for _, q in ipairs(pool) do
				local id = getQuestId(q)
				if id and TIER3_UNLOCK_BIAS_IDS[id] == true and (not isBeaconQuest(q) or canCreditBeacon) then
					table.insert(t3UnlockPool, q)
				end
			end
			if #t3UnlockPool > 0 then
				tpl = t3UnlockPool[math.random(1, #t3UnlockPool)]
			end
		end
		if not tpl and canCreditSurge then
			for _, q in ipairs(pool) do
				if isSurgeQuest(q) then tpl = q; break end
			end
		end
		if not tpl then
			local biasedPool: { QuestTemplate } = {}
			local biasedSurgeFallback: { QuestTemplate } = {}
			for _, q in ipairs(pool) do
				if isBiasedForTier(q, pTier, st) and (not isBeaconQuest(q) or canCreditBeacon) then
					if isSurgeQuest(q) and not canCreditSurge then
						table.insert(biasedSurgeFallback, q)
					else
						table.insert(biasedPool, q)
					end
				end
			end
			if #biasedPool > 0 then
				tpl = biasedPool[math.random(1, #biasedPool)]
			elseif #biasedSurgeFallback > 0 then
				tpl = biasedSurgeFallback[math.random(1, #biasedSurgeFallback)]
			end
		end
	end
	local selected: QuestTemplate = tpl or pool[math.random(1, #pool)]
	local goal = selected.goal
	local label = selected.label
	local targetTier = math.min(5, math.max(1, selected.hybrid and math.max(pTier, cTier) or pTier))
	if selected.kind == "clear_tier" then
		label = string.format(selected.label, goal, targetTier)
	elseif selected.kind == "bank_streak" then
		label = string.format(selected.label, goal * 1.0)
	elseif label:find("%%d") then
		label = string.format(selected.label, goal)
	end
	local baseCash = GameConfig.ECONOMY.ROOM_CLEAR_CASH[targetTier] or 60
	local baseGems = GameConfig.ECONOMY.ROOM_CLEAR_GEMS[targetTier] or 0
	local tplId = getQuestId(selected)
	return {
		id = tplId,
		kind = selected.kind, label = label, targetTier = targetTier,
		prog = 0, goal = goal,
		rewardCash = math.floor(baseCash * (selected.cashMult or 2.0)),
		rewardGems = math.max(selected.minGems or 1, math.floor(baseGems * (selected.gemMult or 1.0) + 0.5)),
	}
end

local function isT3UnlockQuest(q: QuestIdentity): boolean
	local id = getQuestId(q)
	return id ~= nil and TIER3_UNLOCK_BIAS_IDS[id] == true
end

local function hasEligibleT3Unlock(st: QuestOwner, pTier: number, cTier: number, used: { [string]: boolean }, canCreditBeacon: boolean): boolean
	if pTier < 3 then return false end
	for _, q in ipairs(questTemplates) do
		local qid = getQuestId(q)
		if qid and TIER3_UNLOCK_BIAS_IDS[qid] == true and not used[q.kind]
			and (not isBeaconQuest(q) or canCreditBeacon) and canRollForActor(st, q) then
			local eligTier = q.hybrid and math.max(pTier, cTier) or pTier
			if eligTier >= (q.minTier or 1) then
				return true
			end
		end
	end
	return false
end

local function ensureQuests(st: QuestOwner, currentEventKind: string?)
	-- The owner state exists before its asynchronous saved tier/pads load.
	-- Never generate initial quests against a temporary T1 state.
	if not st.dataLoaded then return end
	local quests: { Quest } = st.quests or {}
	st.quests = quests
	local pTier = questGlobals.GetMaxPlayerTier and questGlobals.GetMaxPlayerTier(st) or 1
	local cTier = questGlobals.GetMaxCloneTier and questGlobals.GetMaxCloneTier(st) or 1
	local used: { [string]: boolean } = {}
	local hasBiased = false
	local hasT3Unlock = false
	for _, q in ipairs(quests) do
		used[q.kind] = true
		if isBiasedForTier(q, pTier, st) then
			hasBiased = true
		end
		if isT3UnlockQuest(q) then
			hasT3Unlock = true
		end
	end
	while #quests < 3 do
		local preferBias
		if pTier >= 3 and not hasT3Unlock
			and hasEligibleT3Unlock(st, pTier, cTier, used, canCreditBeaconQuest(st, pTier, currentEventKind)) then
			preferBias = true
		else
			preferBias = not hasBiased
		end
		local nq = rollQuest(st, used, preferBias, currentEventKind)
		if not nq then break end
		used[nq.kind] = true
		if isBiasedForTier(nq, pTier, st) then
			hasBiased = true
		end
		if isT3UnlockQuest(nq) then
			hasT3Unlock = true
		end
		table.insert(quests, nq)
	end
end

local function pushQuests(st: QuestOwner)
	if st.isVirtual or not st.player or not st.player.Parent then return end
	local out = {}
	for _, q in ipairs(st.quests or {}) do
		table.insert(out, { label = q.label, prog = q.prog, goal = q.goal, cash = q.rewardCash, gems = q.rewardGems })
	end
	QuestSyncRE:FireClient(st.player, out)
end

_G.NotifyQuestEvent = function(st: QuestOwner?, kind: string, val: number?, tierOpt: number?)
	if not st or not st.dataLoaded then return end
	-- The economy owner validates both currencies, lifetime cash, fractions
	-- and shard ledgers. Require every synchronous payout helper before
	-- progressing or rolling any quest; zero credited at the cap is valid.
	local hasValidLedger = questGlobals.HasValidEconomyLedger
	local addBalance = questGlobals.AddBalance
	local addGemReward = questGlobals.AddGemReward
	if not hasValidLedger or not addBalance or not addGemReward or not hasValidLedger(st) then return end
	-- EventDirector records a contribution/capture before notifying. Allow
	-- the in-flight event to count on a freshly filled slot, not its replacement.
	ensureQuests(st, kind)
	local quests = st.quests
	if not quests then return end
	local changed = false
	for i = #quests, 1, -1 do
		local q = quests[i]
		local match = (q.kind == kind)
		if kind == "clear_tier" and match then
			match = (tierOpt == nil) or (tierOpt >= q.targetTier)
		end
		if match then
			local nextProgress = if kind == "flow_chain" or kind == "bank_streak"
				then math.max(q.prog, val or 0) else q.prog + (val or 1)
			if nextProgress >= q.goal then
				local shardMult = 1.0 + (st.astralShards or 0) * (GameConfig.ECONOMY.SHARD_MULT or 0.5)
				local requestedCash = math.floor(math.min(q.rewardCash * shardMult, MAX_ACCOUNT_INTEGER))
				-- The ledger was checked before this non-yielding event;
				-- both calls preserve its validity, including when saturated.
				local payCash = addBalance(st, "Cash", requestedCash)
				local payGems = addGemReward(st, q.rewardGems, false, 0)
				table.remove(quests, i)
				if not st.isVirtual and st.player and st.player.Parent then
					ClaimPopRE:FireClient(st.player, "QUEST: " .. q.label, payCash, payGems, Color3.fromRGB(98, 255, 162))
				end
			else
				q.prog = nextProgress
			end
			changed = true
		end
	end
	if changed then ensureQuests(st); pushQuests(st) end
end

task.spawn(function()
	while true do
		task.wait(2.5)
		local ts = questGlobals.TycoonState
		if ts then
			for _, st in pairs(ts) do
				local hasValidLedger = questGlobals.HasValidEconomyLedger
				if st.dataLoaded and hasValidLedger and hasValidLedger(st) then
					ensureQuests(st)
					pushQuests(st)
				end
			end
		end
	end
end)
