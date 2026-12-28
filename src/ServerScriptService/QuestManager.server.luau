--!strict
-- Apex Clone Tycoon v2: 3-Slot Rolling Mini-Quests (supports explore_blk + bank_streak!)

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local GameConfig = require(ReplicatedStorage.Shared.GameConfig)

local remotes = ReplicatedStorage:FindFirstChild("Remotes") or Instance.new("Folder", ReplicatedStorage)
remotes.Name = "Remotes"
local QuestSyncRE = remotes:FindFirstChild("QuestSync") or Instance.new("RemoteEvent", remotes)
QuestSyncRE.Name = "QuestSync"
local ClaimPopRE = remotes:FindFirstChild("ClaimPop") or Instance.new("RemoteEvent", remotes)
ClaimPopRE.Name = "ClaimPop"

local TIER3_UNLOCK_BIAS_IDS = {
	claim_beacon = true,
	shatter_guard = true,
}

local EARLY_BIAS_IDS = {
	buy_upgrade = true,
	bank_streak = true,
	chip_surge = true,
}

local MID_LATE_BIAS_IDS = {
	claim_beacon = true,
	shatter_guard = true,
	chip_surge = true,
	bank_streak = true,
	buy_upgrade = true,
}

local BIAS_ID_BY_KIND = {
	buy_pad = "buy_upgrade",
	bank_streak = "bank_streak",
	surge_hit = "chip_surge",
	beacon_cap = "claim_beacon",
	guard_break = "shatter_guard",
}

local PHYSICAL_PLAYER_QUEST_KINDS = {
	bank_streak = true,
	flow_chain = true,
	zip_ring = true,
	beacon_cap = true,
	guard_break = true,
}

local function canRollForActor(st, q)
	return PHYSICAL_PLAYER_QUEST_KINDS[q.kind] ~= true
		or (not st.isVirtual and st.player ~= nil and st.player.UserId ~= nil)
end

local function getQuestId(q)
	return (q and (q.id or BIAS_ID_BY_KIND[q.kind])) or nil
end

local function isBiasedForTier(q, pTier, st)
	if not canRollForActor(st, q) then return false end
	local id = getQuestId(q)
	if not id then return false end
	if pTier >= 3 then
		return MID_LATE_BIAS_IDS[id] == true
	end
	return EARLY_BIAS_IDS[id] == true
end

local function isSurgeQuest(q)
	return getQuestId(q) == "chip_surge" or q.kind == "surge_hit"
end

local function isBeaconQuest(q)
	return getQuestId(q) == "claim_beacon" or q.kind == "beacon_cap"
end

-- Only physical players capture beacons. A beacon already owned by this
-- player cannot award another capture until its ownership changes.
local function canCreditBeaconQuest(st, pTier, currentEventKind)
	if currentEventKind == "beacon_cap" then return true end
	local userId = st.player and st.player.UserId
	if userId == nil then return false end
	local beacons = _G.ActiveEvent and _G.ActiveEvent.beacons
	if type(beacons) ~= "table" then return false end
	for _, bc in pairs(beacons) do
		if type(bc.tier) == "number" and bc.tier <= pTier and bc.ownerId ~= userId then
			return true
		end
	end
	return false
end

local function rollQuest(st, usedKinds, preferBias, currentEventKind)
	local unbought = 0
	if st and st.ownedPads then
		for _, d in ipairs(GameConfig.BASE_PADS) do
			if not st.ownedPads[d.id] then unbought += 1 end
		end
	end
	local pTier = _G.GetMaxPlayerTier and _G.GetMaxPlayerTier(st) or 1
	local cTier = _G.GetMaxCloneTier and _G.GetMaxCloneTier(st) or 1
	local pool = {}
	for _, q in ipairs(GameConfig.QUEST_POOL) do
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

	local activeSurge = _G.ActiveEvent and _G.ActiveEvent.surgeActive == true
	local surgeTier = _G.ActiveEvent and _G.ActiveEvent.surgeTier
	local reachableSurge = activeSurge and type(surgeTier) == "number"
		and surgeTier >= 1 and surgeTier <= math.max(pTier, cTier)
	local canCreditSurge = reachableSurge and (currentEventKind == "surge_hit"
		or (_G.CanCreditCurrentSurgeQuest and _G.CanCreditCurrentSurgeQuest(st)))
	local canCreditBeacon = canCreditBeaconQuest(st, pTier, currentEventKind)
	-- Prefer objectives that can actually progress. An inactive surge can
	-- still be a valid future quest; avoid re-rolling an already credited
	-- active surge or already-owned/unreachable beacon when alternatives exist.
	local alternatives = {}
	for _, q in ipairs(pool) do
		if (not isSurgeQuest(q) or not activeSurge or canCreditSurge)
			and (not isBeaconQuest(q) or canCreditBeacon) then
			table.insert(alternatives, q)
		end
	end
	if #alternatives > 0 then pool = alternatives end

	local tpl = nil
	if preferBias then
		-- At T3+, the newly unlocked beacon/guardian objective takes the
		-- single preferential slot; a reachable surge can still roll normally.
		if pTier >= 3 then
			local t3UnlockPool = {}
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
			local biasedPool = {}
			local biasedSurgeFallback = {}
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
	if not tpl then
		tpl = pool[math.random(1, #pool)]
	end
	local goal = tpl.goal
	local label = tpl.label
	local targetTier = math.min(5, math.max(1, tpl.hybrid and math.max(pTier, cTier) or pTier))
	if tpl.kind == "clear_tier" then
		label = string.format(tpl.label, goal, targetTier)
	elseif tpl.kind == "bank_streak" then
		label = string.format(tpl.label, goal * 1.0)
	elseif label:find("%%d") then
		label = string.format(tpl.label, goal)
	end
	local baseCash = GameConfig.ECONOMY.ROOM_CLEAR_CASH[targetTier] or 60
	local baseGems = GameConfig.ECONOMY.ROOM_CLEAR_GEMS[targetTier] or 0
	local tplId = getQuestId(tpl)
	return {
		id = tplId,
		kind = tpl.kind, label = label, targetTier = targetTier,
		prog = 0, goal = goal,
		rewardCash = math.floor(baseCash * (tpl.cashMult or 2.0)),
		rewardGems = math.max(tpl.minGems or 1, math.floor(baseGems * (tpl.gemMult or 1.0) + 0.5)),
	}
end

local function isT3UnlockQuest(q)
	local id = getQuestId(q)
	return id ~= nil and TIER3_UNLOCK_BIAS_IDS[id] == true
end

local function hasEligibleT3Unlock(st, pTier, cTier, used, canCreditBeacon)
	if pTier < 3 then return false end
	for _, q in ipairs(GameConfig.QUEST_POOL) do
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

local function ensureQuests(st, currentEventKind)
	-- The owner state exists before its asynchronous saved tier/pads load.
	-- Never generate initial quests against a temporary T1 state.
	if not st.dataLoaded then return end
	if not st.quests then st.quests = {} end
	local pTier = _G.GetMaxPlayerTier and _G.GetMaxPlayerTier(st) or 1
	local cTier = _G.GetMaxCloneTier and _G.GetMaxCloneTier(st) or 1
	local used = {}
	local hasBiased = false
	local hasT3Unlock = false
	for _, q in ipairs(st.quests) do
		used[q.kind] = true
		if isBiasedForTier(q, pTier, st) then
			hasBiased = true
		end
		if isT3UnlockQuest(q) then
			hasT3Unlock = true
		end
	end
	while #st.quests < 3 do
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
		table.insert(st.quests, nq)
	end
end

local function pushQuests(st)
	if st.isVirtual or not st.player or not st.player.Parent then return end
	local out = {}
	for _, q in ipairs(st.quests or {}) do
		table.insert(out, { label = q.label, prog = q.prog, goal = q.goal, cash = q.rewardCash, gems = q.rewardGems })
	end
	QuestSyncRE:FireClient(st.player, out)
end

_G.NotifyQuestEvent = function(st, kind, val, tierOpt)
	if not st or not st.dataLoaded then return end
	-- EventDirector records a contribution/capture before notifying. Allow
	-- the in-flight event to count on a freshly filled slot, not its replacement.
	ensureQuests(st, kind)
	local changed = false
	for i = #st.quests, 1, -1 do
		local q = st.quests[i]
		local match = (q.kind == kind)
		if kind == "clear_tier" and match then
			match = (tierOpt == nil) or (tierOpt >= q.targetTier)
		end
		if match then
			if kind == "flow_chain" or kind == "bank_streak" then
				q.prog = math.max(q.prog, val or 0)
			else
				q.prog += (val or 1)
			end
			changed = true
			if q.prog >= q.goal then
				local shardMult = 1.0 + (st.astralShards or 0) * (GameConfig.ECONOMY.SHARD_MULT or 0.5)
				local payCash = math.floor(q.rewardCash * shardMult)
				local payGems = q.rewardGems
				if _G.AddBalance then
					_G.AddBalance(st, "Cash", payCash)
					if _G.AddGemReward then payGems = _G.AddGemReward(st, q.rewardGems, false, 0) end
				end
				if not st.isVirtual and st.player and st.player.Parent then
					ClaimPopRE:FireClient(st.player, "QUEST: " .. q.label, payCash, payGems, Color3.fromRGB(98, 255, 162))
				end
				table.remove(st.quests, i)
			end
		end
	end
	if changed then ensureQuests(st); pushQuests(st) end
end

task.spawn(function()
	while true do
		task.wait(2.5)
		local ts = _G.TycoonState
		if ts then
			for _, st in pairs(ts) do
				if st.dataLoaded then
					ensureQuests(st)
					pushQuests(st)
				end
			end
		end
	end
end)
