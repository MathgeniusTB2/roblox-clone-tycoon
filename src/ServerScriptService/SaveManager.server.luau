--!strict
-- Apex Clone Tycoon v2: Safe DataStoreService Persistence (pads + Relics + Astral Shards + Perks!)

local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")

local store: any = nil
pcall(function()
	store = DataStoreService:GetDataStore("ApexCloneTycoon_v2")
end)

local savingLocks: { [number]: boolean } = {}
local activeSaveCount = 0

local function isFiniteNonnegNumber(v: any): boolean
	return typeof(v) == "number" and v == v and math.abs(v) ~= math.huge and v >= 0
end

local function sanitizeNonnegNumber(v: any, defaultVal: number): number
	if isFiniteNonnegNumber(v) then
		return v
	end
	return defaultVal
end

local function isNonEmptyString(v: any): boolean
	return typeof(v) == "string" and v ~= ""
end

local function isValidWorldSeed(v: any): boolean
	if typeof(v) == "string" then
		return v ~= ""
	elseif typeof(v) == "number" then
		return v == v and math.abs(v) ~= math.huge
	end
	return false
end

local function sanitizeStringSetToArray(tbl: any): { string }
	local out: { string } = {}
	if typeof(tbl) ~= "table" then
		return out
	end
	local seen: { [string]: boolean } = {}
	for k, ok in pairs(tbl) do
		if ok == true and isNonEmptyString(k) and not seen[k] then
			seen[k] = true
			table.insert(out, k)
		end
	end
	table.sort(out)
	return out
end

local function sanitizeStringArray(arr: any): { string }
	local out: { string } = {}
	if typeof(arr) ~= "table" then
		return out
	end
	local seen: { [string]: boolean } = {}
	for _, v in ipairs(arr) do
		if isNonEmptyString(v) and not seen[v] then
			seen[v] = true
			table.insert(out, v)
		end
	end
	return out
end

local function sanitizeStringArrayToSet(arr: any): { [string]: boolean }
	local out: { [string]: boolean } = {}
	if typeof(arr) ~= "table" then
		return out
	end
	for _, v in ipairs(arr) do
		if isNonEmptyString(v) then
			out[v] = true
		end
	end
	return out
end

local function sanitizeCooldowns(tbl: any, nowEpoch: number): { [string]: number }
	local out: { [string]: number } = {}
	if typeof(tbl) ~= "table" then
		return out
	end
	for k, exp in pairs(tbl) do
		if isNonEmptyString(k) and typeof(exp) == "number" and exp == exp and math.abs(exp) ~= math.huge and exp > nowEpoch then
			out[k] = exp
		end
	end
	return out
end

local function safeGetLeaderstatNumber(ls: any, childName: string): number
	if not ls then
		return 0
	end
	local okFind, child = pcall(function()
		return ls:FindFirstChild(childName)
	end)
	if not okFind or not child then
		return 0
	end
	local okVal, val = pcall(function()
		return child.Value
	end)
	if not okVal then
		return 0
	end
	return sanitizeNonnegNumber(val, 0)
end

local function safeSetLeaderstatNumber(ls: any, childName: string, value: number)
	if not ls then
		return
	end
	local okFind, child = pcall(function()
		return ls:FindFirstChild(childName)
	end)
	if not okFind or not child then
		return
	end
	pcall(function()
		child.Value = value
	end)
end

local function getSafePlayerInfo(plr: any): (number?, string)
	if not plr then
		return nil, "unknown"
	end
	local okUid, userId = pcall(function()
		return plr.UserId
	end)
	if not okUid or typeof(userId) ~= "number" or userId ~= userId or math.abs(userId) == math.huge then
		return nil, "unknown"
	end
	local okName, rawName = pcall(function()
		return plr.Name
	end)
	local plrName = if okName and isNonEmptyString(rawName) then rawName else ("user_" .. tostring(userId))
	return userId, plrName
end

local function retryAsync(fn: () -> any): (boolean, any)
	local delays = { 0.5, 1.5, 3.0 }
	local lastErr: any = nil
	for i = 1, #delays do
		local ok, res = pcall(fn)
		if ok then return true, res end
		lastErr = res
		task.wait(delays[i])
	end
	return false, lastErr
end

local function savePlayer(plr: any, isFinal: boolean?)
	if not store or not plr then return end
	local userId, plrName = getSafePlayerInfo(plr)
	if not userId then return end
	local tycoonState: any = _G.TycoonState
	local st = tycoonState and tycoonState[userId]
	if not st or st.isVirtual or not st.dataLoaded then return end
	if isFinal then
		local wt = os.clock()
		while savingLocks[userId] and (os.clock() - wt) < 8.0 do
			task.wait(0.1)
		end
		if savingLocks[userId] then
			warn("[SaveManager] Final save skipped (lock timeout) for " .. plrName)
			return
		end
	elseif savingLocks[userId] then
		return
	end
	savingLocks[userId] = true
	activeSaveCount += 1
	local saveOk = false
	local saveErr: any = nil
	local pcallOk, pcallErr = pcall(function()
		local owned = sanitizeStringSetToArray(st.ownedPads)
		local relicsList = sanitizeStringSetToArray(st.relics)
		local equippedRelics = sanitizeStringArray(st.equippedRelics)
		local perksList = sanitizeStringSetToArray(st.perks)
		local nowEpoch = sanitizeNonnegNumber(os.time(), 0)
		local discList = sanitizeStringSetToArray(st.discoveredBlocks)
		local pClrList = sanitizeStringSetToArray(st.playerClearedBlocks)
		local mastery = { false, false, false, false, false }
		if typeof(st.masteredTiers) == "table" then
			for i = 1, 5 do
				mastery[i] = (st.masteredTiers[i] == true)
			end
		end
		local cds = sanitizeCooldowns(st.roomClearCd, nowEpoch)
		local okLs, ls = pcall(function()
			return plr:FindFirstChild("leaderstats")
		end)
		if not okLs then
			ls = nil
		end
		local safeUnbankedRawCash = 0
		local safeUnbankedHeat = 0
		if isFiniteNonnegNumber(st.unbankedRawCash) then
			safeUnbankedRawCash = st.unbankedRawCash
			safeUnbankedHeat = sanitizeNonnegNumber(st.unbankedHeat, 0)
		end
		local spec = if isNonEmptyString(st.chamberSpec) then st.chamberSpec else "balanced"
		local worldSeed = if isValidWorldSeed(st.savedWorldSeed) then st.savedWorldSeed else nil
		local lastClearedRoomId = if isNonEmptyString(st.lastClearedRoomId) then st.lastClearedRoomId else nil
		local payload: { [string]: any } = {
			cash = safeGetLeaderstatNumber(ls, "Cash"),
			gems = safeGetLeaderstatNumber(ls, "Gems"),
			crystals = safeGetLeaderstatNumber(ls, "Crystals"),
			spec = spec,
			owned = owned,
			relics = relicsList,
			equippedRelics = equippedRelics,
			astralShards = sanitizeNonnegNumber(st.astralShards, 0),
			totalShardsEarned = sanitizeNonnegNumber(st.totalShardsEarned, 0),
			lifetimeCash = sanitizeNonnegNumber(st.lifetimeCash, 0),
			perks = perksList,
			unbankedHeat = safeUnbankedHeat,
			unbankedRawCash = safeUnbankedRawCash,
			gemFrac = sanitizeNonnegNumber(st.gemFrac, 0),
			cloneGemFrac = sanitizeNonnegNumber(st.cloneGemFrac, 0),
			worldSeed = worldSeed,
			discoveredBlocks = discList,
			playerClearedBlocks = pClrList,
			masteredTiers = mastery,
			roomClearCd = cds,
			lastClearedRoomId = lastClearedRoomId,
			totalPlayerClears = sanitizeNonnegNumber(st.totalPlayerClears, 0),
			bestStreak = sanitizeNonnegNumber(st.bestStreak, 0),
			ascensionCount = sanitizeNonnegNumber(st.ascensionCount, 0),
			ts = nowEpoch,
		}
		local rOk, rErr = retryAsync(function()
			return store:UpdateAsync("u_" .. tostring(userId), function(old: any)
				if typeof(old) == "table" and isFiniteNonnegNumber(old.ts) and old.ts > payload.ts then
					return old
				end
				return payload
			end)
		end)
		saveOk = rOk
		saveErr = rErr
	end)
	savingLocks[userId] = nil
	activeSaveCount = math.max(0, activeSaveCount - 1)
	if not pcallOk then
		warn("[SaveManager] Save error for " .. plrName .. ": " .. tostring(pcallErr))
	elseif not saveOk then
		warn("[SaveManager] Save skipped for " .. plrName .. ": " .. tostring(saveErr))
	end
end
_G.SavePlayerData = savePlayer

local function loadPlayer(plr: any, st: any)
	if not store or not plr or not st or st.isVirtual then
		if st then st.dataLoaded = true end
		return
	end
	local userId, plrName = getSafePlayerInfo(plr)
	if not userId then
		st.dataLoaded = false
		return
	end
	local ok, data = retryAsync(function()
		return store:GetAsync("u_" .. tostring(userId))
	end)
	if not ok then
		warn("[SaveManager] Load failed for " .. plrName .. ": " .. tostring(data))
		st.dataLoaded = false
		return
	end
	st.dataLoaded = true
	-- Capture world seed AFTER async GetAsync yield so mid-load rotation cannot misalign state
	local currentWorld: any = _G.CurrentWorld
	local curSeed = currentWorld and currentWorld.seed
	st.savedWorldSeed = if isValidWorldSeed(curSeed) then curSeed else nil
	st.masteredTiers = { false, false, false, false, false }
	st.discoveredBlocks = {}
	st.playerClearedBlocks = {}
	st.roomClearCd = {}
	if typeof(data) ~= "table" then return end
	local okLs, ls = pcall(function()
		return plr:FindFirstChild("leaderstats")
	end)
	if okLs and ls then
		safeSetLeaderstatNumber(ls, "Cash", sanitizeNonnegNumber(data.cash, 0))
		safeSetLeaderstatNumber(ls, "Gems", sanitizeNonnegNumber(data.gems, 0))
		safeSetLeaderstatNumber(ls, "Crystals", sanitizeNonnegNumber(data.crystals, 0))
	end
	if isNonEmptyString(data.spec) then st.chamberSpec = data.spec end
	st.astralShards = sanitizeNonnegNumber(data.astralShards, 0)
	st.totalShardsEarned = sanitizeNonnegNumber(data.totalShardsEarned, 0)
	st.lifetimeCash = sanitizeNonnegNumber(data.lifetimeCash, 0)
	st.gemFrac = sanitizeNonnegNumber(data.gemFrac, 0)
	st.cloneGemFrac = sanitizeNonnegNumber(data.cloneGemFrac, 0)
	st.totalPlayerClears = sanitizeNonnegNumber(data.totalPlayerClears, 0)
	st.bestStreak = sanitizeNonnegNumber(data.bestStreak, 0)
	st.ascensionCount = sanitizeNonnegNumber(data.ascensionCount, 0)
	-- Atomic legacy migration: only restore unbankedHeat when unbankedRawCash is a valid finite non-negative number
	if isFiniteNonnegNumber(data.unbankedRawCash) then
		st.unbankedRawCash = data.unbankedRawCash
		st.unbankedHeat = sanitizeNonnegNumber(data.unbankedHeat, 0)
	else
		st.unbankedRawCash = 0
		st.unbankedHeat = 0
	end
	if isValidWorldSeed(curSeed) and isValidWorldSeed(data.worldSeed) and data.worldSeed == curSeed then
		st.discoveredBlocks = sanitizeStringArrayToSet(data.discoveredBlocks)
		st.playerClearedBlocks = sanitizeStringArrayToSet(data.playerClearedBlocks)
		if typeof(data.masteredTiers) == "table" then
			for i = 1, 5 do st.masteredTiers[i] = (data.masteredTiers[i] == true) end
		end
		local nowEpoch = sanitizeNonnegNumber(os.time(), 0)
		st.roomClearCd = sanitizeCooldowns(data.roomClearCd, nowEpoch)
		if isNonEmptyString(data.lastClearedRoomId) then
			st.lastClearedRoomId = data.lastClearedRoomId
		end
	end
	st.relics = sanitizeStringArrayToSet(data.relics)
	st.equippedRelics = sanitizeStringArray(data.equippedRelics)
	st.perks = sanitizeStringArrayToSet(data.perks)
	if typeof(data.owned) == "table" and _G.BuyPad then
		local ReplicatedStorage = game:GetService("ReplicatedStorage")
		local GameConfig = require(ReplicatedStorage.Shared.GameConfig)
		local ownedSet = sanitizeStringArrayToSet(data.owned)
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
			pcall(savePlayer, plr, true)
			rem = math.max(0, rem - 1)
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
