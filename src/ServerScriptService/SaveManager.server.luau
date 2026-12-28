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
local activeSaveCount = 0
local MAX_EXACT_INT = 9007199254740991 -- 2^53 - 1 (exact IEEE-754 integer bound)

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

local function sanitizeNonnegNumber(v: any, defaultVal: number): number
	if isFiniteNonnegNumber(v) then
		return v
	end
	return defaultVal
end

local function sanitizeAccountNumber(v: any, defaultVal: number): number
	if isFiniteAccountNumber(v) then
		return v
	end
	return defaultVal
end

local function sanitizeNonnegInt(v: any, defaultVal: number): number
	if isFiniteAccountNumber(v) then
		return math.floor(v)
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

local function validateUnbankedPair(rawVal: any, heatVal: any): (boolean, number, number, string?)
	if rawVal == nil and heatVal == nil then
		return true, 0, 0, nil
	end
	if rawVal == nil then
		if isFiniteAccountNumber(heatVal) then
			-- Proven legacy pre-unbankedRawCash record: normalize pair atomically to 0, 0
			return true, 0, 0, nil
		end
		return false, 0, 0, "malformed unbankedHeat"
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
	if loadingLocks[userId] then return end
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
		tycoonState = _G.TycoonState
		st = tycoonState and tycoonState[userId]
		if loadingLocks[userId] or not st or st.isVirtual or not st.dataLoaded then
			return
		end
	elseif savingLocks[userId] then
		return
	end
	savingLocks[userId] = true
	activeSaveCount += 1
	local saveOk = false
	local saveErr: any = nil
	local abortedStale = false
	local abortedCorruptOld = false
	local pcallOk, pcallErr = pcall(function()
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
		local cashVal = safeGetLeaderstatNumber(ls, "Cash")
		local gemsVal = safeGetLeaderstatNumber(ls, "Gems")
		local crystalsVal = safeGetLeaderstatNumber(ls, "Crystals")
		local pairOk, safeUnbankedRawCash, safeUnbankedHeat, pairErr = validateUnbankedPair(st.unbankedRawCash, st.unbankedHeat)
		if not pairOk then
			warn("[SaveManager] Invalid runtime unbanked pair (" .. tostring(pairErr) .. ") for " .. plrName .. "; preserving prior stored pair")
			safeUnbankedRawCash = 0
			safeUnbankedHeat = 0
		end
		local astralShardsOk = isFiniteAccountNumber(st.astralShards)
		local totalShardsEarnedOk = isFiniteAccountNumber(st.totalShardsEarned)
		local lifetimeCashOk = isFiniteAccountNumber(st.lifetimeCash)
		local gemFracOk = isFiniteNonnegNumber(st.gemFrac)
		local cloneGemFracOk = isFiniteNonnegNumber(st.cloneGemFrac)
		local totalPlayerClearsOk = isFiniteExactNonnegInt(st.totalPlayerClears)
		local bestStreakOk = isFiniteExactNonnegInt(st.bestStreak)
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
		abortedStale = false
		abortedCorruptOld = false
		local rOk, rErr = retryAsync(function()
			return store:UpdateAsync("u_" .. tostring(userId), function(old: any)
				abortedStale = false
				abortedCorruptOld = false
				local nextPayload: SavePayload = table.clone(payload)
				if old ~= nil and typeof(old) ~= "table" then
					abortedCorruptOld = true
					return nil
				end
				if typeof(old) == "table" then
					if old.ts ~= nil and not isFiniteNonnegNumber(old.ts) then
						abortedCorruptOld = true
						return nil
					end
					if isFiniteNonnegNumber(old.ts) and old.ts > nextPayload.ts then
						abortedStale = true
						return nil
					end
					if cashVal == nil then
						if old.cash ~= nil and not isFiniteAccountNumber(old.cash) then
							abortedCorruptOld = true
							return nil
						end
						nextPayload.cash = if old.cash ~= nil then old.cash else 0
						if old.lifetimeCash ~= nil and not isFiniteAccountNumber(old.lifetimeCash) then
							abortedCorruptOld = true
							return nil
						end
						if old.lifetimeCash ~= nil then
							nextPayload.lifetimeCash = math.max(nextPayload.lifetimeCash, old.lifetimeCash)
						end
					end
					if gemsVal == nil then
						if old.gems ~= nil and not isFiniteAccountNumber(old.gems) then
							abortedCorruptOld = true
							return nil
						end
						nextPayload.gems = if old.gems ~= nil then old.gems else 0
					end
					if crystalsVal == nil then
						if old.crystals ~= nil and not isFiniteAccountNumber(old.crystals) then
							abortedCorruptOld = true
							return nil
						end
						nextPayload.crystals = if old.crystals ~= nil then old.crystals else 0
					end
					if not astralShardsOk then
						if old.astralShards ~= nil and not isFiniteAccountNumber(old.astralShards) then
							abortedCorruptOld = true
							return nil
						end
						nextPayload.astralShards = if old.astralShards ~= nil then old.astralShards else 0
					end
					if not totalShardsEarnedOk then
						if old.totalShardsEarned ~= nil and not isFiniteAccountNumber(old.totalShardsEarned) then
							abortedCorruptOld = true
							return nil
						end
						nextPayload.totalShardsEarned = if old.totalShardsEarned ~= nil then old.totalShardsEarned else 0
					end
					if not lifetimeCashOk then
						if old.lifetimeCash ~= nil and not isFiniteAccountNumber(old.lifetimeCash) then
							abortedCorruptOld = true
							return nil
						end
						nextPayload.lifetimeCash = if old.lifetimeCash ~= nil then old.lifetimeCash else 0
					end
					if not gemFracOk then
						if old.gemFrac ~= nil and not isFiniteNonnegNumber(old.gemFrac) then
							abortedCorruptOld = true
							return nil
						end
						nextPayload.gemFrac = if old.gemFrac ~= nil then old.gemFrac else 0
					end
					if not cloneGemFracOk then
						if old.cloneGemFrac ~= nil and not isFiniteNonnegNumber(old.cloneGemFrac) then
							abortedCorruptOld = true
							return nil
						end
						nextPayload.cloneGemFrac = if old.cloneGemFrac ~= nil then old.cloneGemFrac else 0
					end
					if not totalPlayerClearsOk then
						if old.totalPlayerClears ~= nil and not isFiniteExactNonnegInt(old.totalPlayerClears) then
							abortedCorruptOld = true
							return nil
						end
						nextPayload.totalPlayerClears = if old.totalPlayerClears ~= nil then old.totalPlayerClears else 0
					end
					if not bestStreakOk then
						if old.bestStreak ~= nil and not isFiniteExactNonnegInt(old.bestStreak) then
							abortedCorruptOld = true
							return nil
						end
						nextPayload.bestStreak = if old.bestStreak ~= nil then old.bestStreak else 0
					end
					if not ascensionCountOk then
						if old.ascensionCount ~= nil and not isFiniteExactNonnegInt(old.ascensionCount) then
							abortedCorruptOld = true
							return nil
						end
						nextPayload.ascensionCount = if old.ascensionCount ~= nil then old.ascensionCount else 0
					end
					if not pairOk then
						local oldPairOk, oldRaw, oldHeat = validateUnbankedPair(old.unbankedRawCash, old.unbankedHeat)
						if not oldPairOk then
							abortedCorruptOld = true
							return nil
						end
						nextPayload.unbankedRawCash = oldRaw
						nextPayload.unbankedHeat = oldHeat
					end
					nextPayload.lifetimeCash = math.max(nextPayload.lifetimeCash, nextPayload.cash)
					nextPayload.totalShardsEarned = math.max(nextPayload.totalShardsEarned, nextPayload.astralShards)
				end
				return nextPayload
			end)
		end)
		saveOk = rOk
		saveErr = rErr
		if saveOk and abortedStale then
			warn("[SaveManager] Stale save aborted for " .. plrName)
		elseif saveOk and abortedCorruptOld then
			warn("[SaveManager] Save aborted to preserve unreadable prior record for " .. plrName)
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
		while savingLocks[userId] and (os.clock() - wt) < 8.0 do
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
	local loadOk, loadErr = pcall(function()
		local ok, data = retryAsync(function()
			return store:GetAsync("u_" .. tostring(userId))
		end)
		if not ok then
			warn("[SaveManager] Load failed for " .. plrName .. ": " .. tostring(data))
			st.dataLoaded = false
			return
		end
		local tycoonState: any = _G.TycoonState
		if tycoonState and tycoonState[userId] ~= nil and tycoonState[userId] ~= st then
			warn("[SaveManager] Load discarded (session state replaced) for " .. plrName)
			return
		end
		if data ~= nil and typeof(data) ~= "table" then
			warn("[SaveManager] Corrupted non-table save for " .. plrName)
			st.dataLoaded = false
			return
		end
		-- Validate numeric account domain and container types before mutating state; distinguish absent legacy fields from malformed values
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
			local accountFields = {
				"cash", "gems", "crystals",
				"astralShards", "totalShardsEarned", "lifetimeCash",
			}
			for _, field in ipairs(accountFields) do
				local raw = data[field]
				if raw ~= nil and not isFiniteAccountNumber(raw) then
					warn("[SaveManager] Corrupted account field '" .. field .. "' for " .. plrName .. "; failing closed")
					st.dataLoaded = false
					return
				end
			end
			local fracFields = { "gemFrac", "cloneGemFrac" }
			for _, field in ipairs(fracFields) do
				local raw = data[field]
				if raw ~= nil and not isFiniteNonnegNumber(raw) then
					warn("[SaveManager] Corrupted fractional field '" .. field .. "' for " .. plrName .. "; failing closed")
					st.dataLoaded = false
					return
				end
			end
			local intFields = { "totalPlayerClears", "bestStreak", "ascensionCount" }
			for _, field in ipairs(intFields) do
				local raw = data[field]
				if raw ~= nil and not isFiniteExactNonnegInt(raw) then
					warn("[SaveManager] Corrupted integer field '" .. field .. "' for " .. plrName .. "; failing closed")
					st.dataLoaded = false
					return
				end
			end
			if data.ts ~= nil and not isFiniteNonnegNumber(data.ts) then
				warn("[SaveManager] Corrupted timestamp 'ts' for " .. plrName .. "; failing closed")
				st.dataLoaded = false
				return
			end
			if data.spec ~= nil and not isNonEmptyString(data.spec) then
				warn("[SaveManager] Corrupted field 'spec' for " .. plrName .. "; failing closed")
				st.dataLoaded = false
				return
			end
			if data.lastClearedRoomId ~= nil and not isNonEmptyString(data.lastClearedRoomId) then
				warn("[SaveManager] Corrupted field 'lastClearedRoomId' for " .. plrName .. "; failing closed")
				st.dataLoaded = false
				return
			end
			if data.worldSeed ~= nil and not isValidWorldSeed(data.worldSeed) then
				warn("[SaveManager] Corrupted field 'worldSeed' for " .. plrName .. "; failing closed")
				st.dataLoaded = false
				return
			end
			local tableFields = {
				"owned", "relics", "equippedRelics", "perks",
				"discoveredBlocks", "playerClearedBlocks", "masteredTiers", "roomClearCd",
			}
			for _, field in ipairs(tableFields) do
				local raw = data[field]
				if raw ~= nil and typeof(raw) ~= "table" then
					warn("[SaveManager] Corrupted container field '" .. field .. "' for " .. plrName .. "; failing closed")
					st.dataLoaded = false
					return
				end
			end
			local pairOk, safeRaw, safeHeat, pairErr = validateUnbankedPair(data.unbankedRawCash, data.unbankedHeat)
			if not pairOk then
				warn("[SaveManager] Invalid unbanked pair (" .. tostring(pairErr) .. ") for " .. plrName .. "; failing closed")
				st.dataLoaded = false
				return
			end
			validatedUnbankedRawCash = safeRaw
			validatedUnbankedHeat = safeHeat
			validatedCash = if data.cash ~= nil then data.cash else 0
			validatedGems = if data.gems ~= nil then data.gems else 0
			validatedCrystals = if data.crystals ~= nil then data.crystals else 0
			validatedAstralShards = if data.astralShards ~= nil then data.astralShards else 0
			if data.totalShardsEarned == nil then
				-- Proven lower bound for legacy records omitting totalShardsEarned
				validatedTotalShardsEarned = validatedAstralShards
			else
				validatedTotalShardsEarned = data.totalShardsEarned
				if validatedAstralShards > validatedTotalShardsEarned then
					warn("[SaveManager] Invalid shards domain (held > earned) for " .. plrName .. "; failing closed")
					st.dataLoaded = false
					return
				end
			end
			if data.lifetimeCash == nil then
				-- Proven lower bound for legacy records omitting lifetimeCash
				validatedLifetimeCash = validatedCash
			else
				validatedLifetimeCash = data.lifetimeCash
				if validatedCash > validatedLifetimeCash then
					warn("[SaveManager] Invalid cash domain (cash > lifetimeCash) for " .. plrName .. "; failing closed")
					st.dataLoaded = false
					return
				end
			end
			validatedGemFrac = if data.gemFrac ~= nil then data.gemFrac else 0
			validatedCloneGemFrac = if data.cloneGemFrac ~= nil then data.cloneGemFrac else 0
			validatedTotalPlayerClears = if data.totalPlayerClears ~= nil then data.totalPlayerClears else 0
			validatedBestStreak = if data.bestStreak ~= nil then data.bestStreak else 0
			validatedAscensionCount = if data.ascensionCount ~= nil then data.ascensionCount else 0
		end
		-- Pre-check leaderstats children and GameConfig before mutating state so missing dependencies fail closed cleanly
		local ls: any = nil
		local gameConfigRef: any = nil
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
		if typeof(data) == "table" then
			local cashSetOk = safeSetLeaderstatNumber(ls, "Cash", validatedCash)
			local gemsSetOk = safeSetLeaderstatNumber(ls, "Gems", validatedGems)
			local crystalsSetOk = safeSetLeaderstatNumber(ls, "Crystals", validatedCrystals)
			if not cashSetOk or not gemsSetOk or not crystalsSetOk then
				warn("[SaveManager] Failed writing leaderstats during load for " .. plrName .. "; failing closed")
				st.dataLoaded = false
				return
			end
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
						_G.BuyPad(st, d.id, true)
					end
				end
			end
			if st.compoundVault then st.nextInterestAt = os.clock() + 60 end
			st.clearedVersion = (st.clearedVersion or 0) + 1
		end
		st.dataLoaded = true
	end)
	loadingLocks[userId] = nil
	if not loadOk then
		st.dataLoaded = false
		warn("[SaveManager] Load error for " .. plrName .. ": " .. tostring(loadErr))
	end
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
