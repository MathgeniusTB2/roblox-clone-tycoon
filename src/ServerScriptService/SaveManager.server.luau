--!strict
-- Apex Clone Tycoon v2: Safe DataStoreService Persistence (pads + Relics + Astral Shards + Perks!)

local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")

local store = nil
pcall(function()
	store = DataStoreService:GetDataStore("ApexCloneTycoon_v2")
end)

local savingLocks = {}
local activeSaveCount = 0

local function retryAsync(fn)
	local delays = { 0.5, 1.5, 3.0 }
	local lastErr = nil
	for i = 1, #delays do
		local ok, res = pcall(fn)
		if ok then return true, res end
		lastErr = res
		task.wait(delays[i])
	end
	return false, lastErr
end

local function savePlayer(plr, isFinal)
	if not store or not plr then return end
	local st = _G.TycoonState and _G.TycoonState[plr.UserId]
	if not st or st.isVirtual or not st.dataLoaded then return end
	if isFinal then
		local wt = os.clock()
		while savingLocks[plr.UserId] and (os.clock() - wt) < 8.0 do task.wait(0.1) end
	elseif savingLocks[plr.UserId] then
		return
	end
	savingLocks[plr.UserId] = true
	activeSaveCount += 1
	local owned = {}
	for pid, ok in pairs(st.ownedPads) do
		if ok then table.insert(owned, pid) end
	end
	local relicsList = {}
	for rid, ok in pairs(st.relics or {}) do
		if ok then table.insert(relicsList, rid) end
	end
	local perksList = {}
	for pk, ok in pairs(st.perks or {}) do
		if ok then table.insert(perksList, pk) end
	end
	local nowEpoch = os.time()
	local discList = {}
	for rid, ok in pairs(st.discoveredBlocks or {}) do if ok then table.insert(discList, rid) end end
	local pClrList = {}
	for rid, ok in pairs(st.playerClearedBlocks or {}) do if ok then table.insert(pClrList, rid) end end
	local mastery = { false, false, false, false, false }
	if typeof(st.masteredTiers) == "table" then
		for i = 1, 5 do mastery[i] = (st.masteredTiers[i] == true) end
	end
	local cds = {}
	for k, exp in pairs(st.roomClearCd or {}) do
		if typeof(exp) == "number" and exp > nowEpoch then cds[k] = exp end
	end
	local ls = plr:FindFirstChild("leaderstats")
	local payload = {
		cash = ls and ls.Cash.Value or 0,
		gems = ls and ls.Gems.Value or 0,
		crystals = ls and ls.Crystals.Value or 0,
		spec = st.chamberSpec or "balanced",
		owned = owned,
		relics = relicsList,
		equippedRelics = st.equippedRelics or {},
		astralShards = st.astralShards or 0,
		totalShardsEarned = st.totalShardsEarned or 0,
		lifetimeCash = st.lifetimeCash or 0,
		perks = perksList,
		unbankedHeat = st.unbankedHeat or 0,
		unbankedRawCash = st.unbankedRawCash or 0,
		gemFrac = st.gemFrac or 0,
		cloneGemFrac = st.cloneGemFrac or 0,
		worldSeed = st.savedWorldSeed,
		discoveredBlocks = discList,
		playerClearedBlocks = pClrList,
		masteredTiers = mastery,
		roomClearCd = cds,
		lastClearedRoomId = st.lastClearedRoomId,
		totalPlayerClears = st.totalPlayerClears or 0,
		bestStreak = st.bestStreak or 0,
		ascensionCount = st.ascensionCount or 0,
		ts = os.time(),
	}
	local ok, err = retryAsync(function()
		return store:UpdateAsync("u_" .. plr.UserId, function(old)
			if typeof(old) == "table" and (old.ts or 0) > payload.ts then return old end
			return payload
		end)
	end)
	savingLocks[plr.UserId] = nil
	activeSaveCount -= 1
	if not ok then
		warn("[SaveManager] Save skipped for " .. plr.Name .. ": " .. tostring(err))
	end
end
_G.SavePlayerData = savePlayer

local function loadPlayer(plr, st)
	if not store or not plr or not st or st.isVirtual then
		if st then st.dataLoaded = true end
		return
	end
	local ok, data = retryAsync(function()
		return store:GetAsync("u_" .. plr.UserId)
	end)
	if not ok then
		warn("[SaveManager] Load failed for " .. plr.Name .. ": " .. tostring(data))
		st.dataLoaded = false
		return
	end
	st.dataLoaded = true
	-- Capture world seed AFTER async GetAsync yield so mid-load rotation cannot misalign state
	local curSeed = _G.CurrentWorld and _G.CurrentWorld.seed
	st.savedWorldSeed = curSeed
	st.masteredTiers = { false, false, false, false, false }
	st.discoveredBlocks = {}
	st.playerClearedBlocks = {}
	st.roomClearCd = {}
	if typeof(data) ~= "table" then return end
	local ls = plr:FindFirstChild("leaderstats")
	if ls then
		ls.Cash.Value = tonumber(data.cash) or 0
		ls.Gems.Value = tonumber(data.gems) or 0
		ls.Crystals.Value = tonumber(data.crystals) or 0
	end
	if typeof(data.spec) == "string" then st.chamberSpec = data.spec end
	st.astralShards = tonumber(data.astralShards) or 0
	st.totalShardsEarned = tonumber(data.totalShardsEarned) or 0
	st.lifetimeCash = tonumber(data.lifetimeCash) or 0
	st.gemFrac = math.max(0, tonumber(data.gemFrac) or 0)
	st.cloneGemFrac = math.max(0, tonumber(data.cloneGemFrac) or 0)
	st.totalPlayerClears = tonumber(data.totalPlayerClears) or 0
	st.bestStreak = tonumber(data.bestStreak) or 0
	st.ascensionCount = tonumber(data.ascensionCount) or 0
	-- Atomic legacy migration: only restore unbankedHeat when unbankedRawCash exists
	if data.unbankedRawCash ~= nil then
		st.unbankedRawCash = math.max(0, tonumber(data.unbankedRawCash) or 0)
		st.unbankedHeat = math.max(0, tonumber(data.unbankedHeat) or 0)
	else
		st.unbankedRawCash = 0
		st.unbankedHeat = 0
	end
	if curSeed and data.worldSeed == curSeed then
		if typeof(data.discoveredBlocks) == "table" then
			for _, rid in ipairs(data.discoveredBlocks) do st.discoveredBlocks[rid] = true end
		end
		if typeof(data.playerClearedBlocks) == "table" then
			for _, rid in ipairs(data.playerClearedBlocks) do st.playerClearedBlocks[rid] = true end
		end
		if typeof(data.masteredTiers) == "table" then
			for i = 1, 5 do st.masteredTiers[i] = (data.masteredTiers[i] == true) end
		end
		if typeof(data.roomClearCd) == "table" then
			local nowEpoch = os.time()
			for k, exp in pairs(data.roomClearCd) do
				if typeof(exp) == "number" and exp > nowEpoch then st.roomClearCd[k] = exp end
			end
		end
		if typeof(data.lastClearedRoomId) == "string" then
			st.lastClearedRoomId = data.lastClearedRoomId
		end
	end
	st.relics = {}
	if typeof(data.relics) == "table" then
		for _, rid in ipairs(data.relics) do st.relics[rid] = true end
	end
	st.equippedRelics = (typeof(data.equippedRelics) == "table") and data.equippedRelics or {}
	st.perks = {}
	if typeof(data.perks) == "table" then
		for _, pk in ipairs(data.perks) do st.perks[pk] = true end
	end
	if typeof(data.owned) == "table" and _G.BuyPad then
		local ReplicatedStorage = game:GetService("ReplicatedStorage")
		local GameConfig = require(ReplicatedStorage.Shared.GameConfig)
		local ownedSet = {}
		for _, pid in ipairs(data.owned) do ownedSet[pid] = true end
		for _, d in ipairs(GameConfig.BASE_PADS) do
			if ownedSet[d.id] then _G.BuyPad(st, d.id, true) end
		end
	end
	if st.compoundVault then st.nextInterestAt = os.clock() + 60 end
	st.clearedVersion = (st.clearedVersion or 0) + 1
end
_G.LoadPlayerData = loadPlayer

game:BindToClose(function()
	local plist = Players:GetPlayers()
	local rem = #plist
	if rem == 0 then return end
	for _, plr in ipairs(plist) do
		task.spawn(function()
			savePlayer(plr, true)
			rem -= 1
		end)
	end
	local t0 = os.clock()
	while (rem > 0 or activeSaveCount > 0) and (os.clock() - t0) < 25 do task.wait(0.1) end
end)

task.spawn(function()
	while true do
		task.wait(60)
		for _, plr in ipairs(Players:GetPlayers()) do savePlayer(plr) end
	end
end)
