--!strict
-- Apex Clone Tycoon v2: Safe DataStoreService Persistence (pads + Relics + Astral Shards + Perks!)

local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")

local store: any = nil
pcall(function()
	store = DataStoreService:GetDataStore("ApexCloneTycoon_v2")
end)

local savingLocks: { [number]: boolean } = {}
local loadingLocks: { [number]: boolean } = {}
local playerLoadedRev: { [number]: number } = {}
local activeSaveCount = 0
local MAX_EXACT_INT = 9007199254740991 -- 2^53 - 1 (exact IEEE-754 integer bound)
local FINAL_LOCK_WAIT_SEC = 8.0
local serverSessionId = "s_" .. tostring(math.floor(os.time())) .. "_" .. tostring(math.floor(os.clock() * 1e6) % 1000000000)

type SavePayload = {
	cash: number,
	gems: number,
	crystals: number,
	spec: string,
	owned: { string },
	relics: { string },
	equippedRelics: { string },
	astralShards: number,
	totalShardsEarned: number,
	lifetimeCash: number,
	perks: { string },
	unbankedHeat: number,
	unbankedRawCash: number,
	gemFrac: number,
	cloneGemFrac: number,
	worldSeed: (string | number)?,
	discoveredBlocks: { string },
	playerClearedBlocks: { string },
	masteredTiers: { boolean },
	roomClearCd: { [string]: number },
	lastClearedRoomId: string?,
	totalPlayerClears: number,
	bestStreak: number,
	ascensionCount: number,
	ts: number,
}

local function isFiniteNonnegNumber(v: any): boolean
	return typeof(v) == "number" and v == v and math.abs(v) ~= math.huge and v >= 0
end

local function isFiniteExactNonnegInt(v: any): boolean
	return isFiniteNonnegNumber(v) and v <= MAX_EXACT_INT and v == math.floor(v)
end

local function isFiniteAccountNumber(v: any): boolean
	return isFiniteNonnegNumber(v) and v <= MAX_EXACT_INT
end

local function isFiniteUnitFrac(v: any): boolean
	return isFiniteNonnegNumber(v) and v <= 1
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

local function validateUnbankedPair(rawVal: any, heatVal: any, allowLegacyNilRaw: boolean?): (boolean, number, number, string?)
	if rawVal == nil and heatVal == nil then
		return true, 0, 0, nil
	end
	if rawVal == nil then
		if allowLegacyNilRaw ~= false and isFiniteAccountNumber(heatVal) then
			-- Proven legacy pre-unbankedRawCash record: normalize pair atomically to 0, 0
			return true, 0, 0, nil
		end
		return false, 0, 0, if isFiniteAccountNumber(heatVal) then "missing unbankedRawCash with unbankedHeat" else "malformed unbankedHeat"
	end
	if not isFiniteAccountNumber(rawVal) then
		return false, 0, 0, "malformed unbankedRawCash"
	end
	if heatVal ~= nil and not isFiniteAccountNumber(heatVal) then
		return false, 0, 0, "malformed unbankedHeat"
	end
	local safeHeat: number = if heatVal == nil then 0 else heatVal
	if rawVal == 0 and safeHeat > 0 then
		return false, 0, 0, "unpaired unbankedHeat with zero unbankedRawCash"
	end
	return true, rawVal, safeHeat, nil
end

local function validateStringArray(tbl: any, fieldName: string): (boolean, string?)
	if tbl == nil then
		return true, nil
	end
	if typeof(tbl) ~= "table" then
		return false, "non-table " .. fieldName
	end
	local countKeys = 0
	for k, v in pairs(tbl) do
		countKeys += 1
		if typeof(k) ~= "number" or k < 1 or k % 1 ~= 0 or k == math.huge then
			return false, "non-array key in " .. fieldName
		end
		if not isNonEmptyString(v) then
			return false, "malformed element in " .. fieldName
		end
	end
	if countKeys ~= #tbl then
		return false, "sparse array in " .. fieldName
	end
	return true, nil
end

local function validateStringSet(tbl: any): boolean
	if typeof(tbl) ~= "table" then
		return false
	end
	for k, v in pairs(tbl) do
		if not isNonEmptyString(k) or typeof(v) ~= "boolean" then
			return false
		end
	end
	return true
end

local function validateMasteredTiers(tbl: any): (boolean, string?)
	if tbl == nil then
		return true, nil
	end
	if typeof(tbl) ~= "table" then
		return false, "non-table masteredTiers"
	end
	local countKeys = 0
	for k, v in pairs(tbl) do
		countKeys += 1
		if typeof(k) ~= "number" or k < 1 or k > 5 or k % 1 ~= 0 then
			return false, "invalid index in masteredTiers"
		end
		if typeof(v) ~= "boolean" then
			return false, "non-boolean element in masteredTiers"
		end
	end
	if countKeys ~= #tbl then
		return false, "sparse array in masteredTiers"
	end
	return true, nil
end

local function validateCooldownTable(tbl: any): (boolean, string?)
	if tbl == nil then
		return true, nil
	end
	if typeof(tbl) ~= "table" then
		return false, "non-table roomClearCd"
	end
	for k, exp in pairs(tbl) do
		if not isNonEmptyString(k) then
			return false, "invalid key in roomClearCd"
		end
		if not isFiniteNonnegNumber(exp) then
			return false, "invalid value in roomClearCd"
		end
	end
	return true, nil
end

local function validateStoredRecord(data: any): (boolean, string?)
	if data == nil then
		return true, nil
	end
	if typeof(data) ~= "table" then
		return false, "non-table record"
	end
	local accountFields = {
		"astralShards", "totalShardsEarned", "lifetimeCash",
		"bestStreak",
	}
	for _, field in ipairs(accountFields) do
		local raw = data[field]
		if raw ~= nil and not isFiniteAccountNumber(raw) then
			return false, "corrupted account field '" .. field .. "'"
		end
	end
	local fracFields = { "gemFrac", "cloneGemFrac" }
	for _, field in ipairs(fracFields) do
		local raw = data[field]
		if raw ~= nil and not isFiniteUnitFrac(raw) then
			return false, "corrupted fractional field '" .. field .. "'"
		end
	end
	local intFields = { "cash", "gems", "crystals", "totalPlayerClears", "ascensionCount" }
	for _, field in ipairs(intFields) do
		local raw = data[field]
		if raw ~= nil and not isFiniteExactNonnegInt(raw) then
			return false, "corrupted integer field '" .. field .. "'"
		end
	end
	if data.ts ~= nil and not isFiniteNonnegNumber(data.ts) then
		return false, "corrupted timestamp 'ts'"
	end
	if data.spec ~= nil and not isNonEmptyString(data.spec) then
		return false, "corrupted field 'spec'"
	end
	if data.lastClearedRoomId ~= nil and not isNonEmptyString(data.lastClearedRoomId) then
		return false, "corrupted field 'lastClearedRoomId'"
	end
	if data.worldSeed ~= nil and not isValidWorldSeed(data.worldSeed) then
		return false, "corrupted field 'worldSeed'"
	end
	local stringArrayFields = {
		"owned", "relics", "equippedRelics", "perks",
		"discoveredBlocks", "playerClearedBlocks",
	}
	for _, field in ipairs(stringArrayFields) do
		local okArr, arrErr = validateStringArray(data[field], field)
		if not okArr then
			return false, arrErr
		end
	end
	local okMastery, masteryErr = validateMasteredTiers(data.masteredTiers)
	if not okMastery then
		return false, masteryErr
	end
	local okCd, cdErr = validateCooldownTable(data.roomClearCd)
	if not okCd then
		return false, cdErr
	end
	local pairOk, _, _, pairErr = validateUnbankedPair(data.unbankedRawCash, data.unbankedHeat)
	if not pairOk then
		return false, "invalid unbanked pair (" .. tostring(pairErr) .. ")"
	end
	if data.astralShards ~= nil and data.totalShardsEarned ~= nil and data.astralShards > data.totalShardsEarned then
		return false, "invalid shards domain (held > earned)"
	end
	if data.cash ~= nil and data.lifetimeCash ~= nil and data.cash > data.lifetimeCash then
		return false, "invalid cash domain (cash > lifetimeCash)"
	end
	return true, nil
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

local function sanitizeEquippedRelics(arr: any, ownedSet: { [string]: boolean }): { string }
	local out: { string } = {}
	if typeof(arr) ~= "table" then
		return out
	end
	local seen: { [string]: boolean } = {}
	for _, v in ipairs(arr) do
		if isNonEmptyString(v) and ownedSet[v] and not seen[v] then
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

local function sanitizeStringArrayDedup(arr: any): { string }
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

local function sanitizeCooldowns(tbl: any, nowEpoch: number): { [string]: number }
	local out: { [string]: number } = {}
	if typeof(tbl) ~= "table" or nowEpoch <= 0 then
		return out
	end
	for k, exp in pairs(tbl) do
		if isNonEmptyString(k) and typeof(exp) == "number" and exp == exp and math.abs(exp) ~= math.huge and exp > nowEpoch and exp <= nowEpoch + 31536000 then
			out[k] = exp
		end
	end
	return out
end

local function safeGetLeaderstatNumber(ls: any, childName: string): number?
	if not ls then
		return nil
	end
	local okFind, child = pcall(function()
		return ls:FindFirstChild(childName)
	end)
	if not okFind or not child then
		return nil
	end
	local okVal, val = pcall(function()
		return child.Value
	end)
	if not okVal then
		return nil
	end
	return if isFiniteAccountNumber(val) then val else nil
end

local function safeGetLeaderstatInt(ls: any, childName: string): number?
	local val = safeGetLeaderstatNumber(ls, childName)
	return if val ~= nil and isFiniteExactNonnegInt(val) then val else nil
end

local function safeSetLeaderstatNumber(ls: any, childName: string, value: number): boolean
	if not ls then
		return false
	end
	local okFind, child = pcall(function()
		return ls:FindFirstChild(childName)
	end)
	if not okFind or not child then
		return false
	end
	local okSet = pcall(function()
		child.Value = value
	end)
	return okSet
end

local function readMetaRev(info: any): number
	if not info then
		return 0
	end
	local okMeta, meta = pcall(function()
		return info:GetMetadata()
	end)
	if not okMeta or typeof(meta) ~= "table" then
		return 0
	end
	local rev = meta.rev
	return if isFiniteExactNonnegInt(rev) then rev else 0
end

local function readUserIdsCopy(info: any): { number }
	local out: { number } = {}
	if not info then
		return out
	end
	local okIds, ids = pcall(function()
		return info:GetUserIds()
	end)
	if not okIds or typeof(ids) ~= "table" then
		return out
	end
	for _, id in ipairs(ids) do
		if typeof(id) == "number" and id > 0 and id % 1 == 0 and id < math.huge then
			table.insert(out, id)
		end
	end
	return out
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
	local delays = { 0.5, 1.5 }
	local maxAttempts = 3
	local lastErr: any = nil
	for i = 1, maxAttempts do
		local ok, res = pcall(fn)
		if ok then return true, res end
		lastErr = res
		if i < maxAttempts then
			task.wait(delays[i])
		end
	end
	return false, lastErr
end

local function savePlayer(plr: any, isFinal: boolean?)
	if not store or not plr then return end
	local userId, plrName = getSafePlayerInfo(plr)
	if not userId then return end
	if isFinal then
		local wt = os.clock()
		while (savingLocks[userId] or loadingLocks[userId]) and (os.clock() - wt) < FINAL_LOCK_WAIT_SEC do
			task.wait(0.1)
		end
		if savingLocks[userId] then
			warn("[SaveManager] Final save skipped (save lock timeout) for " .. plrName)
			return
		end
		if loadingLocks[userId] then
			warn("[SaveManager] Final save skipped (load lock timeout) for " .. plrName)
			return
		end
	else
		if loadingLocks[userId] or savingLocks[userId] then return end
	end
	local tycoonState: any = _G.TycoonState
	local st = tycoonState and tycoonState[userId]
	if not st or st.isVirtual or not st.dataLoaded then
		if isFinal then
			warn("[SaveManager] Final save skipped (state missing or dataLoaded=false) for " .. plrName)
		end
		return
	end
	savingLocks[userId] = true
	activeSaveCount += 1
	local saveOk = false
	local saveErr: any = nil
	local abortedStale = false
	local abortedCorruptOld = false
	local committedRev: number? = nil
	local pcallOk, pcallErr = pcall(function()
		local ownedOk = validateStringSet(st.ownedPads)
		local relicsOk = validateStringSet(st.relics)
		local eqArrOk = validateStringArray(st.equippedRelics, "equippedRelics")
		local equippedOk = typeof(st.equippedRelics) == "table" and eqArrOk
		local perksOk = validateStringSet(st.perks)
		local discOk = validateStringSet(st.discoveredBlocks)
		local pClrOk = validateStringSet(st.playerClearedBlocks)
		local masteryArrOk = validateMasteredTiers(st.masteredTiers)
		local masteryOk = typeof(st.masteredTiers) == "table" and masteryArrOk
		local cdsValid = false
		if typeof(st.roomClearCd) == "table" then
			cdsValid = validateCooldownTable(st.roomClearCd)
		end
		local cdsOk = typeof(st.roomClearCd) == "table" and cdsValid
		local specOk = isNonEmptyString(st.chamberSpec)
		local worldSeedOk = st.savedWorldSeed == nil or isValidWorldSeed(st.savedWorldSeed)
		local lastRoomOk = st.lastClearedRoomId == nil or isNonEmptyString(st.lastClearedRoomId)
		if not (ownedOk and relicsOk and equippedOk and perksOk and discOk and pClrOk and masteryOk and cdsOk and specOk and worldSeedOk and lastRoomOk) then
			warn("[SaveManager] Invalid runtime container/string field(s) for " .. plrName .. "; preserving prior stored values")
		end

		local owned = sanitizeStringSetToArray(st.ownedPads)
		local relicsList = sanitizeStringSetToArray(st.relics)
		local relicsSet = sanitizeStringArrayToSet(relicsList)
		local equippedRelics = sanitizeEquippedRelics(st.equippedRelics, relicsSet)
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
		local cashVal = safeGetLeaderstatInt(ls, "Cash")
		local gemsVal = safeGetLeaderstatInt(ls, "Gems")
		local crystalsVal = safeGetLeaderstatInt(ls, "Crystals")
		local pairOk, safeUnbankedRawCash, safeUnbankedHeat, pairErr = validateUnbankedPair(st.unbankedRawCash, st.unbankedHeat, false)
		if not pairOk then
			warn("[SaveManager] Invalid runtime unbanked pair (" .. tostring(pairErr) .. ") for " .. plrName .. "; preserving prior stored pair")
			safeUnbankedRawCash = 0
			safeUnbankedHeat = 0
		end
		local astralShardsOk = isFiniteAccountNumber(st.astralShards)
		local totalShardsEarnedOk = isFiniteAccountNumber(st.totalShardsEarned)
		local lifetimeCashOk = isFiniteAccountNumber(st.lifetimeCash)
		local gemFracOk = isFiniteUnitFrac(st.gemFrac)
		local cloneGemFracOk = isFiniteUnitFrac(st.cloneGemFrac)
		local totalPlayerClearsOk = isFiniteExactNonnegInt(st.totalPlayerClears)
		local bestStreakOk = isFiniteAccountNumber(st.bestStreak)
		local ascensionCountOk = isFiniteExactNonnegInt(st.ascensionCount)
		local safeAstralShards = if astralShardsOk then st.astralShards else 0
		local safeTotalShardsEarned = math.max(if totalShardsEarnedOk then st.totalShardsEarned else 0, safeAstralShards)
		local safeLifetimeCash = math.max(if lifetimeCashOk then st.lifetimeCash else 0, cashVal or 0)
		if (st.astralShards ~= nil and not astralShardsOk)
			or (st.totalShardsEarned ~= nil and not totalShardsEarnedOk)
			or (st.lifetimeCash ~= nil and not lifetimeCashOk)
			or (st.gemFrac ~= nil and not gemFracOk)
			or (st.cloneGemFrac ~= nil and not cloneGemFracOk)
			or (st.totalPlayerClears ~= nil and not totalPlayerClearsOk)
			or (st.bestStreak ~= nil and not bestStreakOk)
			or (st.ascensionCount ~= nil and not ascensionCountOk)
		then
			warn("[SaveManager] Invalid runtime numeric field(s) for " .. plrName .. "; preserving prior stored values")
		end
		local spec = if isNonEmptyString(st.chamberSpec) then st.chamberSpec else "balanced"
		local worldSeed = if isValidWorldSeed(st.savedWorldSeed) then st.savedWorldSeed else nil
		local lastClearedRoomId = if isNonEmptyString(st.lastClearedRoomId) then st.lastClearedRoomId else nil
		local payload: SavePayload = {
			cash = cashVal or 0,
			gems = gemsVal or 0,
			crystals = crystalsVal or 0,
			spec = spec,
			owned = owned,
			relics = relicsList,
			equippedRelics = equippedRelics,
			astralShards = safeAstralShards,
			totalShardsEarned = safeTotalShardsEarned,
			lifetimeCash = safeLifetimeCash,
			perks = perksList,
			unbankedHeat = safeUnbankedHeat,
			unbankedRawCash = safeUnbankedRawCash,
			gemFrac = if gemFracOk then st.gemFrac else 0,
			cloneGemFrac = if cloneGemFracOk then st.cloneGemFrac else 0,
			worldSeed = worldSeed,
			discoveredBlocks = discList,
			playerClearedBlocks = pClrList,
			masteredTiers = mastery,
			roomClearCd = cds,
			lastClearedRoomId = lastClearedRoomId,
			totalPlayerClears = if totalPlayerClearsOk then st.totalPlayerClears else 0,
			bestStreak = if bestStreakOk then st.bestStreak else 0,
			ascensionCount = if ascensionCountOk then st.ascensionCount else 0,
			ts = nowEpoch,
		}
		local expectedRev = playerLoadedRev[userId] or 0
		abortedStale = false
		abortedCorruptOld = false
		committedRev = nil
		local rOk, rErr = retryAsync(function()
			return store:UpdateAsync("u_" .. tostring(userId), function(old: any, oldInfo: any)
				abortedStale = false
				abortedCorruptOld = false
				committedRev = nil
				local nextPayload: SavePayload = table.clone(payload)
				local oldOk = validateStoredRecord(old)
				if not oldOk then
					abortedCorruptOld = true
					return nil
				end
				local prevRev = readMetaRev(oldInfo)
				if typeof(old) == "table" then
					if isFiniteNonnegNumber(old.ts) and old.ts > nextPayload.ts then
						abortedStale = true
						return nil
					end
					if prevRev > expectedRev then
						abortedStale = true
						return nil
					end
					if cashVal == nil then
						nextPayload.cash = if isFiniteExactNonnegInt(old.cash) then old.cash else 0
						if old.lifetimeCash ~= nil then
							nextPayload.lifetimeCash = math.max(nextPayload.lifetimeCash, old.lifetimeCash)
						end
					end
					if gemsVal == nil then
						nextPayload.gems = if isFiniteExactNonnegInt(old.gems) then old.gems else 0
					end
					if crystalsVal == nil then
						nextPayload.crystals = if isFiniteExactNonnegInt(old.crystals) then old.crystals else 0
					end
					if not astralShardsOk then
						nextPayload.astralShards = if old.astralShards ~= nil then old.astralShards else 0
					end
					if not totalShardsEarnedOk then
						nextPayload.totalShardsEarned = if old.totalShardsEarned ~= nil then old.totalShardsEarned else 0
					end
					if not lifetimeCashOk then
						nextPayload.lifetimeCash = if old.lifetimeCash ~= nil then old.lifetimeCash else 0
					end
					if not gemFracOk then
						nextPayload.gemFrac = if isFiniteUnitFrac(old.gemFrac) then old.gemFrac else 0
					end
					if not cloneGemFracOk then
						nextPayload.cloneGemFrac = if isFiniteUnitFrac(old.cloneGemFrac) then old.cloneGemFrac else 0
					end
					if not totalPlayerClearsOk then
						nextPayload.totalPlayerClears = if isFiniteExactNonnegInt(old.totalPlayerClears) then old.totalPlayerClears else 0
					end
					if not bestStreakOk then
						nextPayload.bestStreak = if old.bestStreak ~= nil then old.bestStreak else 0
					end
					if not ascensionCountOk then
						nextPayload.ascensionCount = if isFiniteExactNonnegInt(old.ascensionCount) then old.ascensionCount else 0
					end
					if not pairOk then
						local _, oldRaw, oldHeat = validateUnbankedPair(old.unbankedRawCash, old.unbankedHeat)
						nextPayload.unbankedRawCash = oldRaw
						nextPayload.unbankedHeat = oldHeat
					end
					if not ownedOk and old.owned ~= nil then
						nextPayload.owned = sanitizeStringArrayDedup(old.owned)
					end
					if not relicsOk and old.relics ~= nil then
						nextPayload.relics = sanitizeStringArrayDedup(old.relics)
					end
					if not equippedOk and old.equippedRelics ~= nil then
						local restoredRelicsSet = sanitizeStringArrayToSet(nextPayload.relics)
						nextPayload.equippedRelics = sanitizeEquippedRelics(old.equippedRelics, restoredRelicsSet)
					elseif not relicsOk then
						local restoredRelicsSet = sanitizeStringArrayToSet(nextPayload.relics)
						nextPayload.equippedRelics = sanitizeEquippedRelics(st.equippedRelics, restoredRelicsSet)
					end
					if not perksOk and old.perks ~= nil then
						nextPayload.perks = sanitizeStringArrayDedup(old.perks)
					end
					if not discOk and old.discoveredBlocks ~= nil then
						nextPayload.discoveredBlocks = sanitizeStringArrayDedup(old.discoveredBlocks)
					end
					if not pClrOk and old.playerClearedBlocks ~= nil then
						nextPayload.playerClearedBlocks = sanitizeStringArrayDedup(old.playerClearedBlocks)
					end
					if not masteryOk and old.masteredTiers ~= nil then
						nextPayload.masteredTiers = table.clone(old.masteredTiers)
					end
					if not cdsOk and old.roomClearCd ~= nil then
						nextPayload.roomClearCd = sanitizeCooldowns(old.roomClearCd, nowEpoch)
					end
					if not specOk and old.spec ~= nil then
						nextPayload.spec = old.spec
					end
					if not worldSeedOk and old.worldSeed ~= nil then
						nextPayload.worldSeed = old.worldSeed
						nextPayload.discoveredBlocks = sanitizeStringArrayDedup(old.discoveredBlocks)
						nextPayload.playerClearedBlocks = sanitizeStringArrayDedup(old.playerClearedBlocks)
						local oldMastery = { false, false, false, false, false }
						if typeof(old.masteredTiers) == "table" then
							for i = 1, 5 do
								oldMastery[i] = (old.masteredTiers[i] == true)
							end
						end
						nextPayload.masteredTiers = oldMastery
						nextPayload.roomClearCd = if typeof(old.roomClearCd) == "table" then sanitizeCooldowns(old.roomClearCd, nowEpoch) else {}
					end
					if not lastRoomOk and old.lastClearedRoomId ~= nil then
						nextPayload.lastClearedRoomId = old.lastClearedRoomId
					end
					nextPayload.lifetimeCash = math.max(nextPayload.lifetimeCash, nextPayload.cash)
					nextPayload.totalShardsEarned = math.max(nextPayload.totalShardsEarned, nextPayload.astralShards)
				end
				local nextRev = prevRev + 1
				committedRev = nextRev
				local nextUserIds = readUserIdsCopy(oldInfo)
				local nextMeta: { [string]: any } = {
					rev = nextRev,
					ts = nextPayload.ts,
					sid = serverSessionId,
				}
				return nextPayload, nextUserIds, nextMeta
			end)
		end)
		saveOk = rOk
		saveErr = rErr
		if saveOk and abortedStale then
			warn("[SaveManager] Stale save aborted for " .. plrName)
		elseif saveOk and abortedCorruptOld then
			warn("[SaveManager] Save aborted to preserve unreadable prior record for " .. plrName)
		elseif saveOk and committedRev ~= nil then
			playerLoadedRev[userId] = committedRev
		end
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

type TableSnapshot = {
	ref: { [any]: any },
	values: { [any]: any },
	nested: { [any]: TableSnapshot },
	originalKeys: { [any]: boolean },
}

type PropEntry = {
	inst: any,
	prop: string,
	value: any,
}

type AttrEntry = {
	inst: any,
	attr: string,
	value: any,
}

type VisualSnapshot = {
	baseFolder: any,
	builtPropsFolder: any,
	hadBuiltProps: boolean,
	existingBuiltProps: { [any]: boolean },
	existingLaunchers: { [any]: boolean },
	props: { PropEntry },
	attrs: { AttrEntry },
}

local function captureTableSnapshot(tbl: { [any]: any }, seen: { [any]: TableSnapshot }): TableSnapshot
	local existing = seen[tbl]
	if existing then
		return existing
	end
	local snap: TableSnapshot = {
		ref = tbl,
		values = {},
		nested = {},
		originalKeys = {},
	}
	seen[tbl] = snap
	for k, v in pairs(tbl) do
		snap.originalKeys[k] = true
		if typeof(v) == "table" and getmetatable(v) == nil then
			snap.nested[k] = captureTableSnapshot(v, seen)
		else
			snap.values[k] = v
		end
	end
	return snap
end

local function restoreTableSnapshot(snap: TableSnapshot, restored: { [TableSnapshot]: boolean })
	if restored[snap] then
		return
	end
	restored[snap] = true
	local tbl = snap.ref
	local toRemove: { any } = {}
	for k in pairs(tbl) do
		if not snap.originalKeys[k] then
			table.insert(toRemove, k)
		end
	end
	for _, k in ipairs(toRemove) do
		tbl[k] = nil
	end
	for k, v in pairs(snap.values) do
		tbl[k] = v
	end
	for k, childSnap in pairs(snap.nested) do
		tbl[k] = childSnap.ref
		restoreTableSnapshot(childSnap, restored)
	end
end

local function captureProp(props: { PropEntry }, inst: any, prop: string)
	if not inst then
		return
	end
	local ok, val = pcall(function()
		return inst[prop]
	end)
	if ok then
		table.insert(props, { inst = inst, prop = prop, value = val })
	end
end

local function captureAttr(attrs: { AttrEntry }, inst: any, attr: string)
	if not inst then
		return
	end
	local ok, val = pcall(function()
		return inst:GetAttribute(attr)
	end)
	if ok then
		table.insert(attrs, { inst = inst, attr = attr, value = val })
	end
end

local function captureVisualSnapshot(baseFolder: any): VisualSnapshot?
	if not baseFolder then
		return nil
	end
	local snap: VisualSnapshot = {
		baseFolder = baseFolder,
		builtPropsFolder = nil,
		hadBuiltProps = false,
		existingBuiltProps = {},
		existingLaunchers = {},
		props = {},
		attrs = {},
	}
	pcall(function()
		local okChildren, baseChildren = pcall(function()
			return baseFolder:GetChildren()
		end)
		if okChildren and typeof(baseChildren) == "table" then
			for _, child in ipairs(baseChildren) do
				local okName, name = pcall(function()
					return child.Name
				end)
				if okName and typeof(name) == "string" and string.match(name, "^Launcher_T") then
					snap.existingLaunchers[child] = true
				end
			end
		end
		local okBuilt, builtProps = pcall(function()
			return baseFolder:FindFirstChild("BuiltProps")
		end)
		if okBuilt and builtProps then
			snap.hadBuiltProps = true
			snap.builtPropsFolder = builtProps
			local okBpChildren, bpChildren = pcall(function()
				return builtProps:GetChildren()
			end)
			if okBpChildren and typeof(bpChildren) == "table" then
				for _, child in ipairs(bpChildren) do
					snap.existingBuiltProps[child] = true
				end
			end
		end
		local okPads, padsFolder = pcall(function()
			return baseFolder:FindFirstChild("Pads")
		end)
		if okPads and padsFolder then
			local okPadChildren, padChildren = pcall(function()
				return padsFolder:GetChildren()
			end)
			if okPadChildren and typeof(padChildren) == "table" then
				for _, pad in ipairs(padChildren) do
					captureAttr(snap.attrs, pad, "Purchased")
					captureAttr(snap.attrs, pad, "Visible")
					captureProp(snap.props, pad, "Transparency")
					local okBtn, btnTop = pcall(function()
						return pad:FindFirstChild("BtnTop")
					end)
					if okBtn and btnTop then
						captureProp(snap.props, btnTop, "Transparency")
					end
					local okTrim, padTrim = pcall(function()
						return pad:FindFirstChild("PadTrim")
					end)
					if okTrim and padTrim then
						captureProp(snap.props, padTrim, "Transparency")
					end
					local okLabel, labelGui = pcall(function()
						return pad:FindFirstChild("LabelGui")
					end)
					if okLabel and labelGui then
						captureProp(snap.props, labelGui, "Enabled")
					end
					local okBeacon, beacon = pcall(function()
						return pad:FindFirstChild("StarterBeacon")
					end)
					if okBeacon and beacon then
						local okBeaconChildren, beaconChildren = pcall(function()
							return beacon:GetDescendants()
						end)
						if not okBeaconChildren or typeof(beaconChildren) ~= "table" then
							okBeaconChildren, beaconChildren = pcall(function()
								return beacon:GetChildren()
							end)
						end
						if okBeaconChildren and typeof(beaconChildren) == "table" then
							for _, part in ipairs(beaconChildren) do
								local okPart, isPart = pcall(function()
									return part:IsA("BasePart")
								end)
								if okPart and isPart then
									captureProp(snap.props, part, "Transparency")
								end
							end
						end
					end
				end
			end
		end
		local okCore, core = pcall(function()
			return baseFolder:FindFirstChild("CloneChamberCore")
		end)
		if okCore and core then
			captureProp(snap.props, core, "Color")
			captureProp(snap.props, core, "Transparency")
		end
		local okVat, vat = pcall(function()
			return baseFolder:FindFirstChild("CloneChamberVat")
		end)
		if okVat and vat then
			local okVatGui, vatGui = pcall(function()
				return vat:FindFirstChild("VatGui")
			end)
			if okVatGui and vatGui then
				local okFrame, frame = pcall(function()
					return vatGui:FindFirstChild("Frame")
				end)
				if okFrame and frame then
					local okTitle, title = pcall(function()
						return frame:FindFirstChild("Title")
					end)
					if okTitle and title then
						captureProp(snap.props, title, "Text")
						captureProp(snap.props, title, "TextColor3")
					end
					local okStroke, stroke = pcall(function()
						return frame:FindFirstChild("UIStroke")
					end)
					if okStroke and stroke then
						captureProp(snap.props, stroke, "Color")
					end
				end
			end
		end
	end)
	return snap
end

local function restoreVisualSnapshot(snap: VisualSnapshot?)
	if not snap then
		return
	end
	pcall(function()
		local baseFolder = snap.baseFolder
		local okChildren, baseChildren = pcall(function()
			return baseFolder:GetChildren()
		end)
		if okChildren and typeof(baseChildren) == "table" then
			for _, child in ipairs(baseChildren) do
				local okName, name = pcall(function()
					return child.Name
				end)
				if okName and typeof(name) == "string" and string.match(name, "^Launcher_T") and not snap.existingLaunchers[child] then
					pcall(function()
						child:Destroy()
					end)
				end
			end
		end
		local okBuilt, builtProps = pcall(function()
			return baseFolder:FindFirstChild("BuiltProps")
		end)
		if okBuilt and builtProps then
			if snap.hadBuiltProps and builtProps == snap.builtPropsFolder then
				local okBpChildren, bpChildren = pcall(function()
					return builtProps:GetChildren()
				end)
				if okBpChildren and typeof(bpChildren) == "table" then
					for _, child in ipairs(bpChildren) do
						if not snap.existingBuiltProps[child] then
							pcall(function()
								child:Destroy()
							end)
						end
					end
				end
			elseif snap.hadBuiltProps and builtProps ~= snap.builtPropsFolder then
				pcall(function()
					builtProps:Destroy()
				end)
				pcall(function()
					if snap.builtPropsFolder then
						snap.builtPropsFolder.Parent = baseFolder
					end
				end)
			elseif not snap.hadBuiltProps then
				pcall(function()
					builtProps:Destroy()
				end)
			end
		elseif snap.hadBuiltProps and snap.builtPropsFolder then
			pcall(function()
				snap.builtPropsFolder.Parent = baseFolder
			end)
		end
		for _, entry in ipairs(snap.attrs) do
			pcall(function()
				entry.inst:SetAttribute(entry.attr, entry.value)
			end)
		end
		for _, entry in ipairs(snap.props) do
			pcall(function()
				entry.inst[entry.prop] = entry.value
			end)
		end
	end)
end

local function resetPadDerivedState(st: any)
	if typeof(st.ownedPads) == "table" then
		table.clear(st.ownedPads)
	else
		st.ownedPads = {}
	end
	if typeof(st.chamber) == "table" then
		st.chamber.unlocked = false
		st.chamber.archetype = "jumper"
		st.chamber.maxClones = 0
		st.chamber.interval = 6.0
	end
	st.incomeRate = 0
	st.lifeMult = 1.0
	st.speedMult = 1.0
	st.magnetMult = 1.0
	st.hasDash = false
	st.hasLeap = false
	st.hasGrapple = false
	st.tetherBoost = false
	st.walkSpeedMult = 1.0
	st.dashCdMult = 1.0
	st.playerMagnetMult = 1.0
	st.comboBonus = 0
	st.comboWindowBonus = 0
	st.impulseMult = 1.0
	st.gemRefiner = 0
	st.solarAura = 1.0
	st.echoLink = false
	st.surveyLens = false
	st.compoundVault = false
	st.nextInterestAt = math.huge
	st.maxLauncherTier = 1
end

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
	if loadingLocks[userId] then
		warn("[SaveManager] Load already in progress for " .. plrName)
		return
	end
	if savingLocks[userId] then
		local wt = os.clock()
		while savingLocks[userId] and (os.clock() - wt) < FINAL_LOCK_WAIT_SEC do
			task.wait(0.1)
		end
		if savingLocks[userId] then
			warn("[SaveManager] Load skipped (save lock timeout) for " .. plrName)
			return
		end
		if loadingLocks[userId] then
			warn("[SaveManager] Load already in progress for " .. plrName)
			return
		end
	end
	loadingLocks[userId] = true
	local stateMutated = false
	local rolledBack = false
	local rollbackFn: ((skipVisualRestore: boolean?) -> ())? = nil
	local loadOk, loadErr = pcall(function()
		local loadedInfo: any = nil
		local ok, data = retryAsync(function()
			local d, info = store:GetAsync("u_" .. tostring(userId))
			loadedInfo = info
			return d
		end)
		if not ok then
			warn("[SaveManager] Load failed for " .. plrName .. ": " .. tostring(data))
			st.dataLoaded = false
			return
		end
		local tycoonState: any = _G.TycoonState
		if tycoonState and tycoonState[userId] ~= st then
			warn("[SaveManager] Load discarded (session state replaced or cleared) for " .. plrName)
			return
		end
		local validOk, validErr = validateStoredRecord(data)
		if not validOk then
			warn("[SaveManager] Corrupted save (" .. tostring(validErr) .. ") for " .. plrName .. "; failing closed")
			st.dataLoaded = false
			return
		end
		-- Validate domain relations before mutating leaderstats or state
		local validatedCash = 0
		local validatedGems = 0
		local validatedCrystals = 0
		local validatedAstralShards = 0
		local validatedTotalShardsEarned = 0
		local validatedLifetimeCash = 0
		local validatedGemFrac = 0
		local validatedCloneGemFrac = 0
		local validatedTotalPlayerClears = 0
		local validatedBestStreak = 0
		local validatedAscensionCount = 0
		local validatedUnbankedRawCash = 0
		local validatedUnbankedHeat = 0
		if typeof(data) == "table" then
			local _, safeRaw, safeHeat = validateUnbankedPair(data.unbankedRawCash, data.unbankedHeat)
			validatedUnbankedRawCash = safeRaw
			validatedUnbankedHeat = safeHeat
			validatedCash = if data.cash ~= nil then data.cash else 0
			validatedGems = if data.gems ~= nil then data.gems else 0
			validatedCrystals = if data.crystals ~= nil then data.crystals else 0
			validatedAstralShards = if data.astralShards ~= nil then data.astralShards else 0
			validatedTotalShardsEarned = if data.totalShardsEarned ~= nil then math.max(data.totalShardsEarned, validatedAstralShards) else validatedAstralShards
			validatedLifetimeCash = if data.lifetimeCash ~= nil then math.max(data.lifetimeCash, validatedCash) else validatedCash
			validatedGemFrac = if data.gemFrac ~= nil then data.gemFrac else 0
			validatedCloneGemFrac = if data.cloneGemFrac ~= nil then data.cloneGemFrac else 0
			validatedTotalPlayerClears = if data.totalPlayerClears ~= nil then data.totalPlayerClears else 0
			validatedBestStreak = if data.bestStreak ~= nil then data.bestStreak else 0
			validatedAscensionCount = if data.ascensionCount ~= nil then data.ascensionCount else 0
		end
		-- Pre-check leaderstats children and GameConfig before mutating state so missing dependencies fail closed cleanly
		local ls: any = nil
		local gameConfigRef: any = nil
		local prevCash: number? = nil
		local prevGems: number? = nil
		local prevCrystals: number? = nil
		local hasOwnedPads = typeof(data) == "table" and typeof(data.owned) == "table" and #data.owned > 0
		if typeof(data) == "table" then
			local okLs, foundLs = pcall(function()
				return plr:FindFirstChild("leaderstats")
			end)
			if not okLs or not foundLs then
				warn("[SaveManager] Missing leaderstats during load for " .. plrName .. "; failing closed")
				st.dataLoaded = false
				return
			end
			local okChildren, hasAll = pcall(function()
				return foundLs:FindFirstChild("Cash") ~= nil
					and foundLs:FindFirstChild("Gems") ~= nil
					and foundLs:FindFirstChild("Crystals") ~= nil
			end)
			if not okChildren or not hasAll then
				warn("[SaveManager] Missing leaderstats currency children during load for " .. plrName .. "; failing closed")
				st.dataLoaded = false
				return
			end
			ls = foundLs
			if hasOwnedPads then
				if not _G.BuyPad then
					warn("[SaveManager] Missing _G.BuyPad while restoring owned pads for " .. plrName .. "; failing closed")
					st.dataLoaded = false
					return
				end
				local okFindCfg, mod = pcall(function()
					local ReplicatedStorage = game:GetService("ReplicatedStorage")
					local shared = ReplicatedStorage:FindFirstChild("Shared")
					return shared and shared:FindFirstChild("GameConfig")
				end)
				local okCfg: boolean, GameConfig: any = false, nil
				if okFindCfg and mod and mod:IsA("ModuleScript") then
					okCfg, GameConfig = pcall(require, mod)
				end
				if not okCfg or typeof(GameConfig) ~= "table" or typeof(GameConfig.BASE_PADS) ~= "table" then
					warn("[SaveManager] Missing GameConfig while restoring owned pads for " .. plrName .. "; failing closed")
					st.dataLoaded = false
					return
				end
				gameConfigRef = GameConfig
			end
			prevCash = safeGetLeaderstatNumber(ls, "Cash")
			prevGems = safeGetLeaderstatNumber(ls, "Gems")
			prevCrystals = safeGetLeaderstatNumber(ls, "Crystals")
		end
		-- Deep-snapshot state and visual instances and arm rollback BEFORE mutating leaderstats or st
		local stateSnapshot = captureTableSnapshot(st, {})
		local visualSnapshot = captureVisualSnapshot(st.baseFolder)
		local function rollbackLoadState(skipVisualRestore: boolean?)
			if ls and not skipVisualRestore then
				if prevCash ~= nil then safeSetLeaderstatNumber(ls, "Cash", prevCash) end
				if prevGems ~= nil then safeSetLeaderstatNumber(ls, "Gems", prevGems) end
				if prevCrystals ~= nil then safeSetLeaderstatNumber(ls, "Crystals", prevCrystals) end
			end
			restoreTableSnapshot(stateSnapshot, {})
			if not skipVisualRestore then
				restoreVisualSnapshot(visualSnapshot)
			end
		end
		rollbackFn = rollbackLoadState
		stateMutated = true
		if typeof(data) == "table" then
			local cashSetOk = safeSetLeaderstatNumber(ls, "Cash", validatedCash)
			local gemsSetOk = cashSetOk and safeSetLeaderstatNumber(ls, "Gems", validatedGems)
			local crystalsSetOk = gemsSetOk and safeSetLeaderstatNumber(ls, "Crystals", validatedCrystals)
			if not cashSetOk or not gemsSetOk or not crystalsSetOk then
				rollbackLoadState()
				rolledBack = true
				warn("[SaveManager] Failed writing leaderstats during load for " .. plrName .. "; failing closed")
				st.dataLoaded = false
				return
			end
		end
		-- Capture world seed AFTER async GetAsync yield so mid-load rotation cannot misalign state
		local currentWorld: any = _G.CurrentWorld
		local curSeed = currentWorld and currentWorld.seed
		st.savedWorldSeed = if isValidWorldSeed(curSeed) then curSeed else nil
		st.masteredTiers = { false, false, false, false, false }
		st.discoveredBlocks = {}
		st.playerClearedBlocks = {}
		st.roomClearCd = {}
		st.lastClearedRoomId = nil
		st.relics = {}
		st.equippedRelics = {}
		st.perks = {}
		st.astralShards = 0
		st.totalShardsEarned = 0
		st.lifetimeCash = 0
		st.gemFrac = 0
		st.cloneGemFrac = 0
		st.totalPlayerClears = 0
		st.bestStreak = 0
		st.ascensionCount = 0
		st.unbankedRawCash = 0
		st.unbankedHeat = 0
		st.chamberSpec = "balanced"
		resetPadDerivedState(st)
		if typeof(data) == "table" then
			if isNonEmptyString(data.spec) then st.chamberSpec = data.spec end
			st.astralShards = validatedAstralShards
			st.totalShardsEarned = validatedTotalShardsEarned
			st.lifetimeCash = validatedLifetimeCash
			st.gemFrac = validatedGemFrac
			st.cloneGemFrac = validatedCloneGemFrac
			st.totalPlayerClears = validatedTotalPlayerClears
			st.bestStreak = validatedBestStreak
			st.ascensionCount = validatedAscensionCount
			st.unbankedRawCash = validatedUnbankedRawCash
			st.unbankedHeat = validatedUnbankedHeat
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
				else
					st.lastClearedRoomId = nil
				end
			else
				st.lastClearedRoomId = nil
			end
			st.relics = sanitizeStringArrayToSet(data.relics)
			st.equippedRelics = sanitizeEquippedRelics(data.equippedRelics, st.relics)
			st.perks = sanitizeStringArrayToSet(data.perks)
			if hasOwnedPads and gameConfigRef and _G.BuyPad then
				local ownedSet = sanitizeStringArrayToSet(data.owned)
				for _, d in ipairs(gameConfigRef.BASE_PADS) do
					if typeof(d) == "table" and isNonEmptyString(d.id) and ownedSet[d.id] then
						local curState: any = _G.TycoonState
						if curState and curState[userId] ~= st then
							rollbackLoadState(true)
							rolledBack = true
							warn("[SaveManager] Load discarded during pad restore (session state replaced or cleared) for " .. plrName)
							st.dataLoaded = false
							return
						end
						local okBuy, buyErr = pcall(_G.BuyPad, st, d.id, true)
						local curStateAfter: any = _G.TycoonState
						if curStateAfter and curStateAfter[userId] ~= st then
							rollbackLoadState(true)
							rolledBack = true
							warn("[SaveManager] Load discarded during pad restore (session state replaced or cleared) for " .. plrName)
							st.dataLoaded = false
							return
						end
						local buySucceeded = okBuy and (buyErr ~= false or (typeof(st.ownedPads) == "table" and st.ownedPads[d.id] == true))
						if not buySucceeded then
							rollbackLoadState()
							rolledBack = true
							warn("[SaveManager] Failed restoring owned pad '" .. d.id .. "' for " .. plrName .. ": " .. tostring(buyErr) .. "; rolled back and failed closed")
							st.dataLoaded = false
							return
						end
					end
				end
			end
			local postBuyState: any = _G.TycoonState
			if postBuyState and postBuyState[userId] ~= st then
				rollbackLoadState(true)
				rolledBack = true
				warn("[SaveManager] Load discarded after pad restore (session state replaced or cleared) for " .. plrName)
				st.dataLoaded = false
				return
			end
			if st.compoundVault then st.nextInterestAt = os.clock() + 60 end
			st.clearedVersion = (st.clearedVersion or 0) + 1
		end
		playerLoadedRev[userId] = readMetaRev(loadedInfo)
		stateMutated = false
		st.dataLoaded = true
	end)
	if not loadOk then
		if stateMutated and not rolledBack and rollbackFn then
			local curStateOuter: any = _G.TycoonState
			local sessionReplaced = curStateOuter ~= nil and curStateOuter[userId] ~= st
			pcall(rollbackFn, sessionReplaced)
		end
		st.dataLoaded = false
		warn("[SaveManager] Load error for " .. plrName .. ": " .. tostring(loadErr))
	end
	loadingLocks[userId] = nil
end
_G.LoadPlayerData = loadPlayer

game:BindToClose(function()
	local plist = Players:GetPlayers()
	local rem = #plist
	if rem == 0 and activeSaveCount == 0 then return end
	for _, plr in ipairs(plist) do
		task.spawn(function()
			pcall(savePlayer, plr, true)
			rem = math.max(0, rem - 1)
		end)
	end
	local t0 = os.clock()
	while (rem > 0 or activeSaveCount > 0) and (os.clock() - t0) < 25 do task.wait(0.1) end
end)

Players.PlayerRemoving:Connect(function(plr: Player)
	local userId = getSafePlayerInfo(plr)
	if not userId then return end
	task.delay(30, function()
		if not savingLocks[userId] and not loadingLocks[userId] then
			local tycoonState: any = _G.TycoonState
			if not tycoonState or tycoonState[userId] == nil then
				playerLoadedRev[userId] = nil
			end
		end
	end)
end)

task.spawn(function()
	while true do
		task.wait(60)
		for _, plr in ipairs(Players:GetPlayers()) do
			task.spawn(function()
				pcall(savePlayer, plr)
			end)
		end
	end
end)
