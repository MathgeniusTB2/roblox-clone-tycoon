-- Deterministic, offline gameplay invariants. Executes bounded production
-- helpers/handlers against synthetic Players, rooms, models, clock, remotes and
-- DataStore. Does not run engine event loops, replication, rendering or Studio.
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local Vector3, Color3 = roblox.Vector3, roblox.Color3

local function noImports()
    error("QA data modules cannot import host modules")
end
local GameConfig = luau.load(fs.readFile("src/ReplicatedStorage/Shared/GameConfig.luau"), {
    debugName = "candidate GameConfig",
    environment = { Vector3 = Vector3, Color3 = Color3, Enum = roblox.Enum, require = noImports },
})()

-- Explicit named source boundaries, not line offsets. A production refactor
-- that removes/duplicates a boundary must update this trusted test; never skip
-- or substitute an approximate implementation. Compiling each extraction also
-- rejects unmatched/incomplete function boundaries.
local function anchor(source, label, marker)
    local found, cursor = nil, 1
    -- Only a declaration/statement at the start of a (possibly indented) line
    -- is a boundary, not a mention in a comment or a diagnostic string.
    while true do
        local at = source:find(marker, cursor, true)
        if not at then break end
        local lineStart = source:sub(1, at - 1):match(".*\n()") or 1
        if source:sub(lineStart, at - 1):match("^[ \t]*$") then
            assert(not found, "QA source boundary ambiguous: " .. label .. " :: " .. marker)
            found = at
        end
        cursor = at + #marker
    end
    assert(found, "QA source boundary missing: " .. label .. " :: " .. marker)
    return found
end
local function between(source, label, first, last)
    local a, b = anchor(source, label, first), anchor(source, label, last)
    assert(a < b, "QA source boundary order changed: " .. label)
    return source:sub(a, b - 1)
end
local function throughLine(source, label, first, last)
    local a, b = anchor(source, label, first), anchor(source, label, last)
    assert(a < b, "QA source boundary order changed: " .. label)
    local e = assert(source:find("\n", b, true), "QA final function assignment line missing: " .. label)
    return source:sub(a, e)
end
local function beforeScheduler(source, label, first, finalHandler)
    local a, b = anchor(source, label, first), anchor(source, label, finalHandler)
    assert(a < b, "QA handler order changed: " .. label)
    -- Stop before the subsequent top-level asynchronous loop. A nested task
    -- spawn starts with indentation; this must be the column-zero scheduler.
    local e = assert(source:find("\ntask.spawn(function()", b, true), "QA scheduler boundary missing: " .. label)
    local chunk = source:sub(a, e)
    -- Trailing descriptions of the scheduler are not part of the preceding
    -- function. Ignore only trailing single-line comments for this assertion;
    -- exact source is compiled unchanged below.
    local tail = chunk:gsub("%s+$", "")
    while tail:match("\n%s*%-%-[^\n]*$") do
        tail = tail:gsub("\n%s*%-%-[^\n]*$", ""):gsub("%s+$", "")
    end
    assert(tail:match("end$"), "QA final handler is not closed: " .. label)
    return chunk
end

local crystal = fs.readFile("src/ServerScriptService/CrystalManager.server.luau")
local quest = fs.readFile("src/ServerScriptService/QuestManager.server.luau")
local save = fs.readFile("src/ServerScriptService/SaveManager.server.luau")
local worldSource = fs.readFile("src/ServerScriptService/WorldGenerator.server.luau")
local clock = 1000
local checks = 0
local function check(condition, message)
    assert(condition, message)
    checks += 1
end
local function copy(value)
    if type(value) ~= "table" then return value end
    local out = {}
    for k, v in pairs(value) do out[k] = copy(v) end
    return out
end
local function count(set)
    local n = 0
    for _, v in pairs(set) do if v then n += 1 end end
    return n
end
local forbiddenDependencies = {}
local function rejectDependency(name)
    -- Production routinely catches errors with pcall. Record before raising,
    -- so even caught attempts cannot silently pass the trusted QA.
    table.insert(forbiddenDependencies, name)
    error("Unsupported SaveManager QA dependency: " .. name)
end
-- Synthetic instance boundaries are deliberately narrow, not Roblox
-- emulation. Keep one proxy per fixture so TycoonState.player and all other
-- handler arguments retain identity; Value writes update the same fixture.
local function auditedFixture(name, fields, writable, optionalReads)
    return setmetatable({}, {
        __index = function(_, key)
            if fields[key] ~= nil or (optionalReads and optionalReads[key]) then return fields[key] end
            rejectDependency(name .. "." .. tostring(key))
        end,
        __newindex = function(_, key, value)
            local allowedType = writable and writable[key]
            if allowedType and type(value) == (if allowedType == true then "number" else allowedType) then
                fields[key] = value
                return
            end
            rejectDependency(name .. " write " .. tostring(key))
        end,
    })
end
-- Proxy implementation uses host tables, but the modeled engine objects
-- report Instance via Roblox typeof() and userdata via native type().
-- Only explicitly registered fixtures use these results; ordinary game data
-- and library tables keep their real Luau types.
local engineInstances = setmetatable({}, { __mode = "k" })
local function engineFixture(name, fields, writable, optionalReads)
    local proxy = auditedFixture(name, fields, writable, optionalReads)
    engineInstances[proxy] = true
    -- Lune's real Roblox Instance rejects table iteration and length, and
    -- stringifies to its Name. Do not silently use host-table semantics.
    local mt = getmetatable(proxy)
    mt.__len = function()
        rejectDependency("length of Instance " .. name)
    end
    mt.__iter = function()
        rejectDependency("iteration of Instance " .. name)
    end
    mt.__tostring = function()
        if type(fields.Name) ~= "string" then
            rejectDependency("tostring of Instance with unmodeled Name: " .. name)
        end
        return fields.Name
    end
    return proxy
end
local function fixtureType(value)
    if type(value) == "table" and engineInstances[value] then return "userdata" end
    return type(value)
end
local function fixtureTypeof(value)
    if type(value) == "table" and engineInstances[value] then return "Instance" end
    return typeof(value)
end
local function rejectInstanceTableOperation(operation, value)
    if type(value) == "table" and engineInstances[value] then
        rejectDependency(operation .. " on Instance")
    end
end
local function fixturePairs(...)
    rejectInstanceTableOperation("pairs", ...)
    return pairs(...)
end
local function fixtureIpairs(...)
    rejectInstanceTableOperation("ipairs", ...)
    return ipairs(...)
end
local function fixtureNext(...)
    rejectInstanceTableOperation("next", ...)
    return next(...)
end
-- SaveManager only needs to distinguish plain tables from tables that
-- carry a metatable (including a protected metatable). Do not expose raw
-- host metatables: they can contain the audited fixture's backing closures.
-- This deliberately models the nil/non-nil test, not metatable inspection.
local opaqueMetatable = table.freeze({})
local function fixtureGetmetatable(...)
    if select("#", ...) ~= 1 then rejectDependency("getmetatable (argument count)") end
    local value = ...
    rejectInstanceTableOperation("getmetatable", value)
    if type(value) ~= "table" then rejectDependency("getmetatable on non-table") end
    if getmetatable(value) ~= nil then return opaqueMetatable end
    return nil
end
-- The standard table library consumes ordinary tables, not Instances.
-- Guard only its table operands (not values such as table.find's needle or
-- table.insert's value, which may legitimately be Instances).
local function guardFirstTable(operation, builtin)
    return function(...)
        rejectInstanceTableOperation(operation, ...)
        return builtin(...)
    end
end
local saveTable = table.clone(table)
for _, name in ipairs({
    "clear", "clone", "concat", "find", "foreach", "foreachi", "freeze",
    "getn", "insert", "isfrozen", "maxn", "remove", "sort", "unpack",
}) do
    saveTable[name] = guardFirstTable("table." .. name, table[name])
end
saveTable.move = function(...)
    rejectInstanceTableOperation("table.move source", ...)
    if select("#", ...) >= 5 then
        rejectInstanceTableOperation("table.move destination", select(5, ...))
    end
    return table.move(...)
end
-- table.create and table.pack do not consume table operands; keep them
-- untouched. The standard library is read-only, as is this modeled copy.
table.freeze(saveTable)
local saveUnpack = guardFirstTable("unpack", unpack)
local function validateReceiver(method, actual, expected)
    if actual ~= expected then rejectDependency(method .. " (invalid receiver)") end
end
local function fakeRemote(name)
    -- Keep test counters/handlers out of the modeled RemoteEvent itself.
    -- The signal is an audited connection surface, not an Instance.
    local record = { calls = 0 }
    local signal
    signal = auditedFixture(name .. ".OnServerEvent", {
        Connect = function(self, handler)
            validateReceiver(name .. ".OnServerEvent.Connect", self, signal)
            assert(type(handler) == "function" and not record.handler, "Unexpected duplicate/invalid event handler")
            record.handler = handler
        end,
    })
    local remote
    remote = engineFixture(name, {
        Name = name:gsub("RE$", ""),
        OnServerEvent = signal,
        FireClient = function(self, ...)
            validateReceiver(name .. ".FireClient", self, remote)
            record.calls += 1
        end,
        FireAllClients = function(self, ...)
            validateReceiver(name .. ".FireAllClients", self, remote)
            record.calls += 1
        end,
    }, { Name = "string" })
    return remote, record
end
local function directChildName(method, ...)
    local n = select("#", ...)
    local name, recursive = ...
    if n < 1 or n > 2 or type(name) ~= "string" or (recursive ~= nil and recursive ~= false) then
        rejectDependency(method .. " (unsupported arguments or recursive search)")
    end
    return name
end
local function modeledChild(method, children, knownNames, ...)
    local name = directChildName(method, ...)
    if not knownNames[name] then
        rejectDependency(method .. " (unmodeled child " .. name .. ")")
    end
    -- Nil is meaningful only for an explicitly modeled name whose fixture
    -- is absent. Never interpret an unsupported engine child as missing.
    return children[name]
end
local function fakeBase(ownerId)
    -- The geometry-free CrystalManager fixtures intentionally lack these
    -- visual children used by the extracted production handlers. Real
    -- connected players have OwnerUserId assigned by CrystalManager.
    local knownAbsent = {
        Spawn = true, Pads = true, SpecConsole = true,
        CloneChamberCore = true, CloneChamberVat = true,
        BuiltProps = true, NextAffBeacon = true,
    }
    local base
    base = engineFixture("baseFolder", {
        FindFirstChild = function(self, ...)
            validateReceiver("baseFolder.FindFirstChild", self, base)
            return modeledChild("baseFolder.FindFirstChild", {}, knownAbsent, ...)
        end,
        GetChildren = function(self, ...)
            validateReceiver("baseFolder.GetChildren", self, base)
            if select("#", ...) ~= 0 then rejectDependency("baseFolder.GetChildren (arguments)") end
            return {}
        end,
        GetAttribute = function(self, ...)
            validateReceiver("baseFolder.GetAttribute", self, base)
            local name = ...
            if select("#", ...) ~= 1 or name ~= "OwnerUserId" or ownerId == nil then
                rejectDependency("baseFolder.GetAttribute (unmodeled attribute " .. tostring(name) .. ")")
            end
            return ownerId
        end,
    })
    return base
end
-- Connected players are children of the one shared Players service, not
-- a boolean stand-in. Fixture backing fields build the real relationships
-- without allowing candidate code to reparent simulated Instances.
local playersFields = { Name = "Players" }
local mockPlayers = engineFixture("Players", playersFields)
local statNames = { Cash = true, Gems = true, Crystals = true }
local playerChildNames = { leaderstats = true }
local function fakePlayer(id, connected, missing)
    missing = missing or {}
    local playerFields = {
        UserId = id, Name = "SyntheticQA",
        Parent = if connected == false then nil else mockPlayers,
    }
    local player = engineFixture("Player", playerFields, nil, { Character = true, Parent = true })
    local ls
    if not missing.leaderstats then
        local lsFields = { Name = "leaderstats", Parent = player }
        ls = engineFixture("leaderstats", lsFields)
        local statFields = {}
        for _, stat in ipairs({"Cash", "Gems", "Crystals"}) do
            if not missing[stat] then
                statFields[stat] = engineFixture("leaderstats." .. stat,
                    { Name = stat, Value = 0, Parent = ls }, { Value = true })
                lsFields[stat] = statFields[stat]
            end
        end
        lsFields.FindFirstChild = function(self, ...)
            validateReceiver("leaderstats.FindFirstChild", self, ls)
            return modeledChild("leaderstats.FindFirstChild", statFields, statNames, ...)
        end
    end
    local playerChildren = { leaderstats = ls }
    playerFields.leaderstats = ls
    playerFields.FindFirstChild = function(self, ...)
        validateReceiver("Player.FindFirstChild", self, player)
        return modeledChild("Player.FindFirstChild", playerChildren, playerChildNames, ...)
    end
    return player, ls
end

local G, states = {}, {}
G.TycoonState = states
local remotes, remoteRecords = {}, {}
for _, name in ipairs({"ClaimPopRE", "RareAlertRE", "EquipRelicRE", "LaunchPlayerRE", "AscendNowRE", "BuyPerkRE", "QuestSyncRE"}) do
    remotes[name], remoteRecords[name] = fakeRemote(name)
end
-- This offline fixture accepts the lossless JSON-compatible subset used
-- by Tycoon profiles. Roblox also documents buffers, numeric-key conversion,
-- and discouraged non-finite numbers; those behaviors are not modeled here.
-- The traversal bounds are fixture safety budgets, not Roblox service limits.
local function serializationError(value)
    local active = {}
    local visited = 0
    local function walk(v, depth)
        visited += 1
        if depth > 64 or visited > 100000 then
            return "payload exceeds QA serialization traversal budget"
        end
        local kind = type(v)
        if kind == "boolean" then return nil end
        if kind == "number" then
            if v ~= v or math.abs(v) == math.huge then return "non-finite number outside QA payload subset" end
            return nil
        end
        if kind == "string" then
            return if utf8.len(v) == nil then "invalid UTF-8 string" else nil
        end
        if kind ~= "table" then return "unsupported payload type: " .. kind end
        if getmetatable(v) ~= nil then return "table with metatable outside QA payload subset" end
        if active[v] then return "cyclic payload table" end
        active[v] = true
        local countKeys, maxIndex = 0, 0
        local arrayKeys, mapKeys = false, false
        for key, entry in pairs(v) do
            countKeys += 1
            if type(key) == "string" then
                if utf8.len(key) == nil then return "invalid UTF-8 table key" end
                mapKeys = true
            elseif type(key) == "number" and key >= 1 and key % 1 == 0 and key < math.huge then
                arrayKeys = true
                maxIndex = math.max(maxIndex, key)
            else
                return "table key outside QA payload subset"
            end
            if mapKeys and arrayKeys then return "mixed table keys outside QA payload subset" end
            local reason = walk(entry, depth + 1)
            if reason then return reason end
        end
        if arrayKeys and maxIndex ~= countKeys then return "sparse numeric table outside QA payload subset" end
        active[v] = nil
        return nil
    end
    return walk(value, 0)
end
local function requireSerializable(value, label)
    local reason = serializationError(value)
    if reason then rejectDependency(label .. ": " .. reason) end
end
local stored, storedInfo = {}, {}
local transformActive = false
-- Model the documented existing-key snapshot and simple metadata/user-ID
-- returns. No claim of network, concurrent retries, real versions or limits.
local function keyInfo(key)
    if stored[key] == nil then return nil end
    local info = assert(storedInfo[key], "QA existing key has no key info")
    local snapshot = copy(info)
    local proxy
    proxy = engineFixture("DataStoreKeyInfo", {
        CreatedTime = snapshot.created,
        UpdatedTime = snapshot.updated,
        Version = snapshot.version,
        GetUserIds = function(self, ...)
            validateReceiver("DataStoreKeyInfo.GetUserIds", self, proxy)
            if select("#", ...) ~= 0 then rejectDependency("DataStoreKeyInfo.GetUserIds (arguments)") end
            return copy(snapshot.userIds)
        end,
        GetMetadata = function(self, ...)
            validateReceiver("DataStoreKeyInfo.GetMetadata", self, proxy)
            if select("#", ...) ~= 0 then rejectDependency("DataStoreKeyInfo.GetMetadata (arguments)") end
            return copy(snapshot.metadata)
        end,
    })
    return proxy
end
local function validatedUserIds(value)
    if value == nil then return {} end
    if type(value) ~= "table" then rejectDependency("UpdateAsync user IDs must be an array") end
    local countIds = 0
    for index, id in pairs(value) do
        if type(index) ~= "number" or index < 1 or index % 1 ~= 0 or
            type(id) ~= "number" or id <= 0 or id % 1 ~= 0 or id == math.huge then
            rejectDependency("UpdateAsync unsupported user-ID array")
        end
        countIds += 1
    end
    if countIds ~= #value then rejectDependency("UpdateAsync sparse user-ID array") end
    requireSerializable(value, "UpdateAsync user IDs")
    return copy(value)
end
local function validatedMetadata(value)
    if value == nil then return {} end
    if type(value) ~= "table" then rejectDependency("UpdateAsync metadata must be a table") end
    for key, entry in pairs(value) do
        local kind = type(entry)
        if type(key) ~= "string" or (kind ~= "string" and kind ~= "boolean" and kind ~= "number")
            or (kind == "number" and (entry ~= entry or math.abs(entry) == math.huge)) then
            rejectDependency("UpdateAsync unsupported metadata entry")
        end
    end
    requireSerializable(value, "UpdateAsync metadata")
    return copy(value)
end
local store = {
    GetAsync = function(_, key)
        if transformActive then rejectDependency("DataStore.GetAsync inside UpdateAsync transform") end
        return copy(stored[key]), keyInfo(key)
    end,
    UpdateAsync = function(_, key, update)
        if transformActive then rejectDependency("DataStore.UpdateAsync inside UpdateAsync transform") end
        local previous, previousInfo = copy(stored[key]), keyInfo(key)
        local violationsBefore = #forbiddenDependencies
        transformActive = true
        local result = table.pack(pcall(update, previous, previousInfo))
        transformActive = false
        if not result[1] then error(result[2]) end
        if #forbiddenDependencies ~= violationsBefore then error("Unsupported dependency inside UpdateAsync transform") end
        if result.n > 4 then rejectDependency("UpdateAsync unsupported transform return values") end
        local nextValue = result[2]
        -- A nil transform cancels both the value and metadata update.
        if nextValue == nil then return nil end
        -- Reject unsupported data before recursively copying or changing either
        -- the value or its metadata/version. Candidate pcall cannot hide it.
        requireSerializable(nextValue, "DataStore UpdateAsync payload")
        local userIds = validatedUserIds(result[3])
        local metadata = validatedMetadata(result[4])
        local oldInfo = storedInfo[key]
        local now = math.floor(clock * 1000)
        local revision = if oldInfo then oldInfo.revision + 1 else 1
        stored[key] = copy(nextValue)
        storedInfo[key] = {
            created = if oldInfo then oldInfo.created else now,
            updated = now, revision = revision, version = "qa-" .. tostring(revision),
            userIds = userIds, metadata = metadata,
        }
        return copy(stored[key]), keyInfo(key)
    end,
}
local configModule = {}
local env = {
    Vector3 = Vector3, CFrame = roblox.CFrame, Color3 = Color3, Enum = roblox.Enum,
    GameConfig = GameConfig, _G = G, TycoonState = states, baseConns = {},
    BasePropBuilder = { resetReactiveLandmarks = function() end },
    updateChamberVisual = function() end, updateSpecVisual = function() end,
    refreshPadVisibility = function() end, spawnBuiltProp = function() end,
    buildLauncherPad = function() end,
    task = { wait = function(dt) clock += dt or 0 end },
    os = { clock = function() return clock end, time = function() return math.floor(clock) end },
    game = { GetService = function(_, name)
        assert(name == "ReplicatedStorage", "Unexpected engine service in QA: " .. tostring(name))
        return { Shared = { GameConfig = configModule } }
    end },
    require = function(module)
        assert(module == configModule, "Unexpected module import in QA handlers")
        return GameConfig
    end,
}
for name, remote in pairs(remotes) do env[name] = remote end
local sections = {
    between(crystal, "economy and relics", "local RELIC_BY_ID = {}", "local function rebuildSocketCache("),
    throughLine(crystal, "tier/flow helpers", "local function getSpec(", "_G.ServerAddFlow = serverAddFlow"),
    between(crystal, "reset visual/chamber cleanup", "local function resetBaseVisuals(", "local function resetBase("),
    beforeScheduler(crystal, "purchase/ascension/clear callbacks", "local ARCHETYPE_RANK =", "_G.ClearRoom = function("),
    -- Start at the last remote binding so lexical declarations before rollQuest
    -- are included. The already-injected ClaimPopRE mock accepts its Name assignment.
    beforeScheduler(quest, "quest callbacks", 'ClaimPopRE.Name = "ClaimPop"', "_G.NotifyQuestEvent = function("),
}
local api = luau.load(table.concat(sections, "\n") .. [[
return {new=newTycoonState,buy=tryBuyPad,balance=getBalance,add=addBalance,
    bank=bankStreak,relic=rollRelicDrop,req=padReqMet,playerTier=getMaxPlayerTier,
    cloneTier=getMaxCloneTier,gem=addGemReward,ensureQuests=ensureQuests,
    pending=pendingAstralShards}
]], { environment = env, debugName = "candidate gameplay handlers (named boundaries)" })()
-- Keep the complete lexical prefix of this module, including its own local
-- store, locks and any helpers preceding retryAsync. Stop before shutdown
-- registration; neither that callback nor the following scheduler is run.
-- A separate lexical chunk prevents accidental coupling to other modules.
-- This is the SaveManager runtime contract exercised by this offline suite,
-- not a universal Roblox sandbox or protection against hostile candidate code.
-- Only modeled hooks are exposed; shared state references remain live.
local saveGlobalKeys = {
    TycoonState = true, CurrentWorld = true, BuyPad = true,
    SavePlayerData = true, LoadPlayerData = true,
}
local saveGlobals = setmetatable({}, {
    __index = function(_, key)
        if saveGlobalKeys[key] then return G[key] end
        rejectDependency("_G." .. tostring(key))
    end,
    __newindex = function(_, key, value)
        if (key == "SavePlayerData" or key == "LoadPlayerData") and type(value) == "function" then
            G[key] = value
            return
        end
        rejectDependency("_G write " .. tostring(key))
    end,
})
local saveEnv = {
    _G = saveGlobals,
    os = auditedFixture("os", {
        clock = function(...)
            if select("#", ...) ~= 0 then rejectDependency("os.clock (arguments)") end
            return env.os.clock()
        end,
        time = function(...)
            if select("#", ...) ~= 0 then rejectDependency("os.time (arguments)") end
            return env.os.time()
        end,
    }),
}
local storeRequests = {}
local function strictMock(name, methods)
    -- Keep methods behind the proxy as well: writes to existing members must
    -- pass through the same read-only audit as writes to unknown members.
    return engineFixture(name, methods)
end
local function validateStoreKey(key)
    if type(key) ~= "string" or not key:match("^u_%-?%d+$") then
        rejectDependency("DataStore key outside player namespace: " .. tostring(key))
    end
end
local mockStore
mockStore = strictMock("DataStore", {
    GetAsync = function(self, ...)
        validateReceiver("DataStore.GetAsync", self, mockStore)
        if select("#", ...) ~= 1 then rejectDependency("DataStore.GetAsync (argument count/options)") end
        local key = ...
        validateStoreKey(key)
        return store.GetAsync(self, key)
    end,
    UpdateAsync = function(self, ...)
        validateReceiver("DataStore.UpdateAsync", self, mockStore)
        if select("#", ...) ~= 2 then rejectDependency("DataStore.UpdateAsync (argument count/options)") end
        local key, transform = ...
        validateStoreKey(key)
        if type(transform) ~= "function" then rejectDependency("DataStore.UpdateAsync (non-function transform)") end
        return store.UpdateAsync(self, key, transform)
    end,
})
-- Prove the synthetic store's nil transform mimics Roblox cancellation, using
-- an isolated fixture key that is removed before loading candidate handlers.
local abortKey = "u_-987654321"
assert(stored[abortKey] == nil, "QA abort fixture key already in use")
local emptyValue, emptyInfo = mockStore:GetAsync(abortKey)
assert(emptyValue == nil and emptyInfo == nil, "QA missing key must return nil value and key info")
local initialValue, initialInfo = mockStore:UpdateAsync(abortKey, function(previous, info)
    assert(previous == nil and info == nil, "QA new-key transform must receive nil value and key info")
    return { cash = 113 }, { 123 }, { fixture = "retained" }
end)
assert(initialValue.cash == 113 and initialInfo:GetUserIds()[1] == 123 and initialInfo:GetMetadata().fixture == "retained",
    "QA updated value and metadata must be returned")
assert(fixtureType(initialInfo) == "userdata" and fixtureTypeof(initialInfo) == "Instance"
    and fixtureType(initialValue) == "table" and fixtureTypeof(initialValue) == "table",
    "QA DataStoreKeyInfo and stored value must expose their distinct types")
assert(mockStore:UpdateAsync(abortKey, function(previous, info)
    assert(previous.cash == 113 and info:GetUserIds()[1] == 123 and info:GetMetadata().fixture == "retained",
        "QA existing transform must receive value and key info")
    return nil
end) == nil, "QA cancelled update must return nil")
local cancelledValue, cancelledInfo = mockStore:GetAsync(abortKey)
assert(cancelledValue.cash == 113 and cancelledInfo.Version == initialInfo.Version
    and cancelledInfo:GetMetadata().fixture == "retained" and cancelledInfo:GetUserIds()[1] == 123,
    "QA cancelled update must preserve value and metadata")
assert(not pcall(function() mockStore:UpdateAsync(abortKey, function() error("QA transform failure") end) end),
    "QA transform failure must propagate")
local afterError = mockStore:GetAsync(abortKey)
assert(afterError.cash == 113, "QA transform failure must preserve record and clear transform guard")
-- Exercise the exact validator on representative valid/invalid values and
-- prove a failed write does not partially modify the prior key or metadata.
local sharedLeaf = { nested = { true, "valid café" } }
assert(serializationError({ array = { 1, false, "é" }, a = sharedLeaf, b = sharedLeaf }) == nil,
    "QA serializer must accept nested dense arrays/maps and repeated noncyclic tables")
local cyclicPayload = {}; cyclicPayload.self = cyclicPayload
local invalidPayloads = {
    { bad = function() end }, { bad = math.huge }, { bad = 0 / 0 },
    { bad = string.char(255) }, { [string.char(255)] = 1 },
    cyclicPayload, { [true] = 1 }, { [1] = 1, [3] = 3 },
    { 1, named = 2 }, setmetatable({}, {}),
}
for _, invalid in ipairs(invalidPayloads) do
    assert(serializationError(invalid) ~= nil, "QA serializer accepted unsupported fixture data")
end
local probeLedgerSize = #forbiddenDependencies
local invalidOk = pcall(function()
    mockStore:UpdateAsync(abortKey, function() return { cash = math.huge }, { 777 }, { fixture = "changed" } end)
end)
assert(not invalidOk and #forbiddenDependencies == probeLedgerSize + 1
    and forbiddenDependencies[#forbiddenDependencies]:find("DataStore UpdateAsync payload", 1, true),
    "QA invalid payload must fail and record its rejection")
local invalidValue, invalidInfo = mockStore:GetAsync(abortKey)
assert(invalidValue.cash == 113 and invalidInfo.Version == initialInfo.Version
    and invalidInfo:GetMetadata().fixture == "retained" and invalidInfo:GetUserIds()[1] == 123,
    "QA invalid payload must preserve existing value, version, user IDs and metadata")
-- This is the one known harness self-test rejection, before candidate code
-- executes. Consume only that verified ledger entry; candidate failures remain.
table.remove(forbiddenDependencies)
local _, replacedInfo = mockStore:UpdateAsync(abortKey, function(previous) return previous end)
assert(next(replacedInfo:GetMetadata()) == nil and next(replacedInfo:GetUserIds()) == nil,
    "QA omitted transform metadata and user IDs must clear existing associations")
stored[abortKey], storedInfo[abortKey] = nil, nil
local mockDataStoreService
local dataStoreServiceFields = {
    Name = "DataStoreService",
    GetDataStore = function(self, storeName, scope, ...)
        validateReceiver("DataStoreService.GetDataStore", self, mockDataStoreService)
        local optionsCount = select("#", ...)
        table.insert(storeRequests, { name = storeName, scope = scope, optionsCount = optionsCount })
        if storeName ~= "ApexCloneTycoon_v2" or (scope ~= nil and scope ~= "global") or optionsCount ~= 0 then
            rejectDependency("DataStoreService.GetDataStore(" .. tostring(storeName) .. ", " .. tostring(scope) .. ", options=" .. tostring(optionsCount) .. ")")
        end
        return mockStore
    end,
}
mockDataStoreService = strictMock("DataStoreService", dataStoreServiceFields)
local mockConfigModule
local configModuleFields = {
    Name = "GameConfig",
    IsA = function(self, ...)
        validateReceiver("GameConfig.IsA", self, mockConfigModule)
        local className = ...
        if select("#", ...) ~= 1 or type(className) ~= "string" then rejectDependency("GameConfig.IsA (arguments)") end
        return className == "ModuleScript" or className == "LuaSourceContainer" or className == "Instance"
    end,
}
mockConfigModule = strictMock("GameConfig ModuleScript", configModuleFields)
local mockShared
local sharedFields = {
    Name = "Shared",
    GameConfig = mockConfigModule,
    FindFirstChild = function(self, ...)
        validateReceiver("Shared.FindFirstChild", self, mockShared)
        return modeledChild("Shared.FindFirstChild", { GameConfig = mockConfigModule }, { GameConfig = true }, ...)
    end,
}
mockShared = strictMock("ReplicatedStorage.Shared", sharedFields)
configModuleFields.Parent = mockShared
local mockReplicatedStorage
local replicatedStorageFields = {
    Name = "ReplicatedStorage",
    Shared = mockShared,
    FindFirstChild = function(self, ...)
        validateReceiver("ReplicatedStorage.FindFirstChild", self, mockReplicatedStorage)
        return modeledChild("ReplicatedStorage.FindFirstChild", { Shared = mockShared }, { Shared = true }, ...)
    end,
}
mockReplicatedStorage = strictMock("ReplicatedStorage", replicatedStorageFields)
sharedFields.Parent = mockReplicatedStorage
local mockGame
mockGame = strictMock("game", { GetService = function(self, ...)
    validateReceiver("game.GetService", self, mockGame)
    local name = ...
    if select("#", ...) ~= 1 or type(name) ~= "string" then rejectDependency("game.GetService (arguments)") end
    if name == "DataStoreService" then return mockDataStoreService end
    if name == "Players" then return mockPlayers end
    if name == "ReplicatedStorage" then return mockReplicatedStorage end
    rejectDependency("game.GetService(" .. tostring(name) .. ")")
end })
saveEnv.game = mockGame
playersFields.Parent = mockGame
dataStoreServiceFields.Parent = mockGame
replicatedStorageFields.Parent = mockGame
-- Other engine relationships (including the script global and DataStore
-- object parenting) are deliberately not modeled and fail closed if used.
-- Only synchronous deterministic waits are supported. Any access to spawn,
-- defer, delay, cancel, BindToClose, or another unmodeled method is rejected
-- and recorded even if the candidate catches the exception.
saveEnv.task = auditedFixture("task", { wait = function(...)
    if transformActive then rejectDependency("task.wait inside UpdateAsync transform") end
    local dt = ...
    if select("#", ...) > 1 or (dt ~= nil and (type(dt) ~= "number" or dt ~= dt or dt < 0 or dt == math.huge)) then
        rejectDependency("task.wait (unsupported arguments)")
    end
    -- Approximate the next Heartbeat at 60 Hz. Roblox returns elapsed
    -- seconds, including for zero/default waits; do not return a fake nil.
    local elapsed = math.max(dt or 0, 1 / 60)
    clock += elapsed
    return elapsed
end })
local clockBeforeWaitProbe = clock
assert(saveEnv.task.wait() == 1 / 60 and saveEnv.task.wait(0) == 1 / 60 and saveEnv.task.wait(0.1) == 0.1,
    "QA task.wait must return elapsed seconds")
assert(math.abs(clock - clockBeforeWaitProbe - (2 / 60 + 0.1)) < 1e-8, "QA task.wait must advance the synthetic clock")
clock = clockBeforeWaitProbe
saveEnv.require = function(...)
    local module = ...
    if select("#", ...) ~= 1 or module ~= mockConfigModule then rejectDependency("require (unexpected module or arguments)") end
    return GameConfig
end
-- Type probes use real proxy identity, including nested leaderstats and
-- service objects; they do not alter gameplay RNG, state or store contents.
local typeProbePlayer, typeProbeStats = fakePlayer(-987654321)
local baseProbe = fakeBase(typeProbePlayer.UserId)
assert(fixtureTypeof(baseProbe) == "Instance" and fixtureType(baseProbe) == "userdata"
    and baseProbe:GetAttribute("OwnerUserId") == typeProbePlayer.UserId
    and #baseProbe:GetChildren() == 0 and baseProbe:FindFirstChild("Pads") == nil,
    "QA owned geometry-free base must be an Instance with its real owner and explicitly absent visual children")
for _, instance in ipairs({typeProbePlayer, typeProbeStats, typeProbeStats.Cash,
        mockGame, mockStore, mockDataStoreService, mockPlayers, mockConfigModule, mockShared, mockReplicatedStorage}) do
    assert(fixtureType(instance) == "userdata" and fixtureTypeof(instance) == "Instance", "QA engine fixture type mismatch")
end
assert(fixtureTypeof(typeProbePlayer.Character) == "nil" and fixtureTypeof(typeProbePlayer.UserId) == "number",
    "QA characterless player properties must retain their real scalar/nil types")
assert(tostring(typeProbePlayer) == typeProbePlayer.Name and tostring(typeProbeStats) == "leaderstats"
    and tostring(typeProbeStats.Cash) == "Cash" and tostring(mockPlayers) == "Players"
    and tostring(mockShared) == "Shared" and tostring(mockConfigModule) == "GameConfig",
    "QA known Instance names must match Roblox tostring semantics")
local ordinaryIterationProbe = { 4, 8 }
local ordinaryTotal = 0
for _, value in fixturePairs(ordinaryIterationProbe) do ordinaryTotal += value end
for _, value in fixtureIpairs(ordinaryIterationProbe) do ordinaryTotal += value end
assert(ordinaryTotal == 24 and fixtureNext(ordinaryIterationProbe) ~= nil and #ordinaryIterationProbe == 2,
    "QA ordinary tables must retain real iteration and length semantics")
local ordinaryTableProbe = saveTable.create(1, typeProbePlayer)
saveTable.insert(ordinaryTableProbe, typeProbePlayer)
local ordinaryMoved = {}
saveTable.move(ordinaryTableProbe, 1, 2, 1, ordinaryMoved)
assert(saveTable.find(ordinaryMoved, typeProbePlayer) == 1 and saveTable.clone(ordinaryMoved)[2] == typeProbePlayer
    and saveTable.pack(typeProbePlayer).n == 1 and saveUnpack(ordinaryMoved) == typeProbePlayer
    and saveTable.isfrozen(saveTable), "QA normal table operations must allow Instance element values")
local disconnectedProbe = fakePlayer(-987654322, false)
local missingFolder = fakePlayer(-987654323, true, { leaderstats = true })
local missingStatPlayer, missingStatFolder = fakePlayer(-987654324, true, { Cash = true })
assert(missingFolder:FindFirstChild("leaderstats") == nil
    and missingStatPlayer:FindFirstChild("leaderstats") == missingStatFolder
    and missingStatFolder:FindFirstChild("Cash") == nil
    and missingStatFolder:FindFirstChild("Gems") ~= nil,
    "QA known missing folder/stat must return nil without treating unmodeled children as absent")
assert(typeProbePlayer.Parent == mockPlayers and fixtureTypeof(typeProbePlayer.Parent) == "Instance"
    and disconnectedProbe.Parent == nil,
    "QA connected player parent must be the shared Players service; disconnected parent must be nil")
assert(typeProbeStats.Parent == typeProbePlayer and typeProbeStats.Cash.Parent == typeProbeStats
    and typeProbeStats.Gems.Parent == typeProbeStats and typeProbeStats.Crystals.Parent == typeProbeStats,
    "QA player, leaderstats and stat fixtures must preserve parent identity")
assert(mockPlayers.Parent == mockGame and mockDataStoreService.Parent == mockGame
    and mockReplicatedStorage.Parent == mockGame and mockShared.Parent == mockReplicatedStorage
    and mockConfigModule.Parent == mockShared, "QA known service and configuration hierarchy must preserve parent identity")
for _, value in ipairs({{}, saveEnv.task, saveEnv.os, saveGlobals, GameConfig}) do
    assert(fixtureType(value) == "table" and fixtureTypeof(value) == "table", "QA plain table incorrectly tagged as Instance")
end
-- A metatable-bearing table (even with a false/protected metatable) must
-- not be mistaken for a plain table, and no actual metatable can escape.
local probeMetatable = { hidden = function() error("unexpected metatable access") end }
local protectedMetatable = { __metatable = { hidden = probeMetatable.hidden } }
assert(fixtureGetmetatable({}) == nil and fixtureGetmetatable(table.freeze({})) == nil,
    "QA plain tables must report nil metatable")
for _, value in ipairs({
    setmetatable({}, probeMetatable), setmetatable({}, protectedMetatable),
    setmetatable({}, { __metatable = false }), saveGlobals, saveEnv.os, saveEnv.task,
}) do
    local meta = fixtureGetmetatable(value)
    assert(meta == opaqueMetatable and meta ~= getmetatable(value),
        "QA metatable presence probe must not expose host/protected metatables")
    assert(table.isfrozen(meta) and next(meta) == nil and meta.hidden == nil,
        "QA opaque metatable must reveal no backing fields or callbacks")
    assert(not pcall(function() meta.hidden = true end), "QA opaque metatable must be immutable")
end
-- A candidate can catch errors. Each unsupported call must still leave a
-- ledger entry, and these deliberate probes remove only their own entries.
local function rejectMetatableProbe(expected, ...)
    local before = #forbiddenDependencies
    local ok = pcall(fixtureGetmetatable, ...)
    assert(not ok and #forbiddenDependencies == before + 1
        and forbiddenDependencies[before + 1] == expected,
        "QA unsupported metatable probe must fail closed and be audited")
    table.remove(forbiddenDependencies)
end
rejectMetatableProbe("getmetatable on Instance", typeProbePlayer)
rejectMetatableProbe("getmetatable on Instance", mockStore)
rejectMetatableProbe("getmetatable on non-table", function() end)
rejectMetatableProbe("getmetatable on non-table", Vector3.new(1, 2, 3))
rejectMetatableProbe("getmetatable on non-table", "unknown")
rejectMetatableProbe("getmetatable on non-table", 0)
rejectMetatableProbe("getmetatable on non-table", nil)
rejectMetatableProbe("getmetatable (argument count)")
rejectMetatableProbe("getmetatable (argument count)", {}, {})
local function assertSaveDependencies()
    assert(#forbiddenDependencies == 0, "Unexpected SaveManager QA dependencies: " .. table.concat(forbiddenDependencies, ", "))
    assert(#storeRequests == 1 and storeRequests[1].name == "ApexCloneTycoon_v2"
        and (storeRequests[1].scope == nil or storeRequests[1].scope == "global")
        and storeRequests[1].optionsCount == 0, "QA SaveManager DataStore initialization changed")
end
local shutdown = anchor(save, "save/load callbacks", "game:BindToClose(function(")
local saveChunk = luau.load(save:sub(1, shutdown - 1) .. [[

return {save=savePlayer,load=loadPlayer}
]], { environment = {}, debugName = "candidate SaveManager (module prefix)" })
-- Lune copies the supplied environment and gives the loaded chunk its own
-- builtin fallback. Install the guard on that actual lexical environment
-- (not the input table) to catch unknown globals even inside pcall. Only
-- ordinary Luau helpers and the explicit SaveManager fixtures are available.
local saveBuiltins = {
    assert = assert, error = error, ipairs = fixtureIpairs, pairs = fixturePairs, next = fixtureNext,
    pcall = pcall, xpcall = xpcall, type = fixtureType, typeof = fixtureTypeof,
    tonumber = tonumber, tostring = tostring, select = select, unpack = saveUnpack,
    getmetatable = fixtureGetmetatable,
    math = math, string = string, table = saveTable, bit32 = bit32,
    print = print, warn = warn,
}
-- Lune also installs raw entries such as _G in a loaded environment.
-- Remove them: otherwise an assignment to an existing modeled global would
-- bypass __newindex. Keep every supported binding in the separate backing
-- tables so both existing and unknown global writes are audited.
local loadedSaveEnv = getfenv(saveChunk)
table.clear(loadedSaveEnv)
setmetatable(loadedSaveEnv, {
    __index = function(_, name)
        local fixture = saveEnv[name]
        if fixture ~= nil then return fixture end
        local builtin = saveBuiltins[name]
        if builtin ~= nil then return builtin end
        rejectDependency("global " .. tostring(name))
    end,
    __newindex = function(_, name)
        rejectDependency("global write " .. tostring(name))
    end,
})
local persistence = saveChunk()
-- Initialization uses pcall in production; assert the mock was successfully
-- acquired even if the production code would otherwise swallow a mismatch.
assertSaveDependencies()
local function assertPersistenceHooks()
    assert(type(persistence.save) == "function" and G.SavePlayerData == persistence.save,
        "QA SaveManager did not register the actual SavePlayerData handler")
    assert(type(persistence.load) == "function" and G.LoadPlayerData == persistence.load,
        "QA SaveManager did not register the actual LoadPlayerData handler")
end
assertPersistenceHooks()
for _, name in ipairs({"new", "buy", "balance", "add", "bank", "relic", "req", "playerTier", "cloneTier", "gem", "ensureQuests", "pending"}) do
    assert(type(api[name]) == "function", "QA missing extracted function: " .. name)
end
assert(type(remoteRecords.AscendNowRE.handler) == "function" and type(G.ClearRoom) == "function" and type(G.NotifyQuestEvent) == "function", "QA source callbacks not captured")

local function fresh(id, isVirtual)
    local player, ls = fakePlayer(id)
    local st = api.new(player, "SyntheticQA", fakeBase(if isVirtual then nil else id), isVirtual)
    st.dataLoaded = true
    states[id] = st
    return st, player, ls
end
local function makeWorld(seed)
    local w = { seed = seed, modifier = { cashMult = 1, gemMult = 1 }, blocks = {}, blocksByTier = {} }
    for tier = 1, #GameConfig.WORLD_TIERS do
        w.blocksByTier[tier] = {}
        for room = 1, 4 do
            local id = string.format("T%dR%d", tier, room)
            local pos = Vector3.new(room * 10, 100 + tier * 10, 0)
            local b = { id = id, name = id, tier = tier, clearPos = pos, policyGoal = pos }
            w.blocks[id] = b
            table.insert(w.blocksByTier[tier], b)
        end
    end
    return w
end
local function balances(st) return api.balance(st, "Cash"), api.balance(st, "Gems") end
G.CurrentWorld = makeWorld(42)
local pads = {}
local totalCashCost, totalGemCost, maximumClones = 0, 0, 0
for _, d in ipairs(GameConfig.BASE_PADS) do
    check(not pads[d.id], "Duplicate pad id")
    pads[d.id] = d
    check(d.cost >= 0 and (d.currency == "Cash" or d.currency == "Gems"), "Pad cost/currency")
    if d.currency == "Cash" then totalCashCost += d.cost else totalGemCost += d.cost end
    maximumClones = math.max(maximumClones, d.maxClones or 0)
end
for _, d in ipairs(GameConfig.BASE_PADS) do
    if d.req then check(pads[d.req] ~= nil, "Missing pad prerequisite") end
    for _, x in ipairs(d.reqAny or {}) do check(pads[x] ~= nil, "Missing alternate prerequisite") end
end
local function fund(st, d)
    if d.cost > 0 then api.add(st, d.currency, d.cost) end
end
-- Independent data-derived predicate: explicit req AND the alternative group
-- when both are configured. Never use the tested server predicate to decide
-- which prerequisite purchases the fixture itself must make.
local function expectedReq(st, d)
    if d.req and st.ownedPads[d.req] ~= true then return false end
    if d.reqAny then
        for _, id in ipairs(d.reqAny) do if st.ownedPads[id] then return true end end
        return false
    end
    return true
end
local function buyFixture(st, d, visiting)
    if st.ownedPads[d.id] then return end
    local function ensureFunds()
        local shortage = d.cost - api.balance(st, d.currency)
        if shortage > 0 then api.add(st, d.currency, shortage) end
    end
    visiting = visiting or {}
    check(not visiting[d.id], "Fixture prerequisite cycle: " .. d.id)
    visiting[d.id] = true
    if not expectedReq(st, d) then
        ensureFunds()
        local cash, gems = balances(st)
        check(not api.req(st, d) and not api.buy(st, d.id, false), "Locked fixture purchase accepted: " .. d.id)
        local ac, ag = balances(st)
        check(ac == cash and ag == gems and not st.ownedPads[d.id], "Locked fixture purchase changed state: " .. d.id)
    end
    if d.req then buyFixture(st, assert(pads[d.req]), visiting) end
    if d.reqAny then
        local hasAlternative = false
        for _, id in ipairs(d.reqAny) do if st.ownedPads[id] then hasAlternative = true; break end end
        if not hasAlternative then buyFixture(st, assert(pads[d.reqAny[1]]), visiting) end
    end
    check(expectedReq(st, d) and api.req(st, d), "Fixture prerequisite chain not met: " .. d.id)
    ensureFunds()
    check(api.buy(st, d.id, false), "Config-derived fixture purchase failed: " .. d.id)
    visiting[d.id] = nil
end
local ascendMin = GameConfig.ECONOMY.ASCEND_MIN_LIFETIME or 100000

-- Focused fail-closed ascension regression. This intentionally does not extract
-- CloneDirector's internal tick-loop/indentation: the reset handler must destroy
-- every old model and clear the original ownership list immediately, regardless
-- of how a future clone loop prunes its now-invalid entries.
local st, player, ls = fresh(101, false)
api.add(st, "Cash", ascendMin)
buyFixture(st, assert(pads.chamber_unlock))
check(st.chamber.unlocked, "Unlock initial chamber")
local oldChamber = st.chamber
-- Model/root are live engine fixtures too, but their actual container is
-- not relevant to this reset regression: preserve nonnil parent identity.
local modelFields = { Parent = engineFixture("clone model container", {}) }
local model = engineFixture("clone Model", modelFields, nil, { Parent = true })
local rootFields = { Parent = model }
local root = engineFixture("clone root Part", rootFields, nil, { Parent = true })
local destroyed = 0
modelFields.Destroy = function(self, ...)
    validateReceiver("clone Model.Destroy", self, model)
    if select("#", ...) ~= 0 then rejectDependency("clone Model.Destroy (arguments)") end
    destroyed += 1
    modelFields.Parent, rootFields.Parent = nil, nil
end
oldChamber.active = { { st = st, model = model, root = root } }
st.armyCount = 1
remoteRecords.AscendNowRE.handler(player)
check(not st.chamber.unlocked and st.chamber.maxClones == 0 and #st.chamber.active == 0, "Ascension must reset chamber")
check(st.astralShards >= 1 and ls.Cash.Value == 0 and ls.Gems.Value == 0, "Ascension balances/shards")
assert(destroyed == 1 and not model.Parent and not root.Parent and #oldChamber.active == 0 and st.armyCount == 0,
    string.format("ASCENSION_REGRESSION FAIL: previous model destroys=%d old active=%d armyCount=%d", destroyed, #oldChamber.active, st.armyCount))
checks += 1
print("ASCENSION_REGRESSION PASS: previous live model destroyed; old active list and HUD count cleared")

local prior, priorPlayer, priorLs = fresh(106, false)
api.add(prior, "Cash", ascendMin * 4)
prior.totalShardsEarned = 1
prior.perks.perk_dash = true
buyFixture(prior, assert(pads.self_dash)); buyFixture(prior, assert(pads.chamber_unlock))
check(prior.ownedPads.self_dash and prior.chamber.unlocked, "Previous prestige purchase setup")
remoteRecords.AscendNowRE.handler(priorPlayer)
check(prior.ownedPads.self_dash and prior.hasDash and count(prior.ownedPads) == 1 and not prior.chamber.unlocked and priorLs.Cash.Value == 0, "Prestige perk retention and reset")

-- All configured pad prices/prerequisites are tested as data, not fixed to
-- current economy numbers so intentional balance changes don't break a fixture.
local buyer = fresh(102, true)
api.add(buyer, "Cash", totalCashCost + 1)
api.add(buyer, "Gems", totalGemCost + 1)
local qhook = G.NotifyQuestEvent
G.NotifyQuestEvent = nil -- isolate exact transaction debit from quest payout
-- Exercise every configured gate and price independently, including combined
-- gates even if the full graph's iteration happens to buy both prerequisites
-- together. Directly supplied owned flags here represent hypothetical gate
-- states, not free gameplay purchases; the tested buy handler must refuse
-- missing requirements and insufficient funds without altering balances.
for idx, d in ipairs(GameConfig.BASE_PADS) do
    local caseNo = 0
    local function fixture()
        caseNo += 1
        local f = fresh(3000 + idx * 100 + caseNo, true)
        fund(f, d)
        return f
    end
    local function refused(f, label)
        local c, g = balances(f)
        check(not api.buy(f, d.id, false), label .. ": " .. d.id)
        local cc, gg = balances(f)
        check(c == cc and g == gg and not f.ownedPads[d.id], label .. " changed state: " .. d.id)
    end
    local function paid(f)
        check(expectedReq(f, d) and api.req(f, d), "Valid prerequisite state rejected: " .. d.id)
        if d.cost > 0 then
            local balance = api.balance(f, d.currency)
            api.add(f, d.currency, (d.cost - 1) - balance)
            refused(f, "Insufficient funds")
            api.add(f, d.currency, 1)
        end
        local c, g = balances(f)
        check(api.buy(f, d.id, false), "Exactly funded gate purchase failed: " .. d.id)
        local cc, gg = balances(f)
        check(cc == c - (d.currency == "Cash" and d.cost or 0) and gg == g - (d.currency == "Gems" and d.cost or 0), "Exact gated purchase debit: " .. d.id)
    end
    if d.req or d.reqAny then
        local none = fixture()
        check(not expectedReq(none, d) and not api.req(none, d), "Gate accepted no prerequisites: " .. d.id)
        refused(none, "No prerequisite")
    end
    if d.req and d.reqAny then
        local onlyMandatory = fixture(); onlyMandatory.ownedPads[d.req] = true
        check(not api.req(onlyMandatory, d), "Combined gate accepted mandatory alone: " .. d.id)
        refused(onlyMandatory, "Combined mandatory alone")
        for _, alt in ipairs(d.reqAny) do
            local onlyAlt = fixture(); onlyAlt.ownedPads[alt] = true
            check(not api.req(onlyAlt, d), "Combined gate accepted alternate alone: " .. d.id .. " / " .. alt)
            refused(onlyAlt, "Combined alternate alone: " .. alt)
            local both = fixture(); both.ownedPads[alt] = true; both.ownedPads[d.req] = true
            paid(both)
        end
    elseif d.reqAny then
        for _, alt in ipairs(d.reqAny) do
            local onlyAlt = fixture(); onlyAlt.ownedPads[alt] = true
            paid(onlyAlt)
        end
    else
        local valid = fixture()
        if d.req then valid.ownedPads[d.req] = true end
        paid(valid)
    end
end
local firstGated
for _, d in ipairs(GameConfig.BASE_PADS) do if d.req or d.reqAny then firstGated = d; break end end
assert(firstGated, "Expected a gated tech tree")
local b0, g0 = balances(buyer)
check(not api.buy(buyer, firstGated.id, false), "Prerequisite must reject early buy")
local bc, bg = balances(buyer)
check(bc == b0 and bg == g0, "Rejected purchase changed balance")
local bought = 0
for _ = 1, #GameConfig.BASE_PADS do
    local progress = false
    for _, d in ipairs(GameConfig.BASE_PADS) do
        check(api.req(buyer, d) == expectedReq(buyer, d), "Server prerequisite differs from independent data: " .. d.id)
        if not buyer.ownedPads[d.id] and expectedReq(buyer, d) then
            local cash, gems = balances(buyer)
            check(api.buy(buyer, d.id, false), "Eligible affordable purchase failed: " .. d.id)
            local ac, ag = balances(buyer)
            check(ac == cash - (d.currency == "Cash" and d.cost or 0) and ag == gems - (d.currency == "Gems" and d.cost or 0), "Exact pad debit: " .. d.id)
            check(not api.buy(buyer, d.id, false), "Duplicate pad purchase: " .. d.id)
            local dc, dg = balances(buyer)
            check(ac == dc and ag == dg, "Duplicate purchase spent resources")
            bought += 1
            progress = true
        end
    end
    if not progress then break end
end
check(bought == #GameConfig.BASE_PADS and api.playerTier(buyer) == #GameConfig.WORLD_TIERS and api.cloneTier(buyer) == #GameConfig.WORLD_TIERS and buyer.chamber.maxClones == maximumClones, "Tech graph reachable, full kits/cap")
G.NotifyQuestEvent = qhook
print("GAMEPLAY_QA purchase graph passed", bought, "pads")

local pstate, pp, pls = fresh(103, false)
fund(pstate, pads.self_dash); fund(pstate, pads.chamber_unlock)
api.add(pstate, "Cash", 1000); api.add(pstate, "Gems", 12)
buyFixture(pstate, pads.self_dash); buyFixture(pstate, pads.chamber_unlock)
check(pstate.ownedPads.self_dash and pstate.chamber.unlocked, "Save fixture pads")
pstate.savedWorldSeed = 42
check(G.ClearRoom(pstate, "T1R1", "player"), "Save fixture clear")
local savedCash = pls.Cash.Value
G.SavePlayerData(pp, true)
local firstKey, secondKey = "u_103", "u_10003"
local firstRecord = stored[firstKey]
check(type(firstRecord) == "table" and firstRecord.cash == savedCash and firstRecord.gems == pls.Gems.Value,
    "First player saved at their own key")
local second, sp, sls = fresh(10003, false)
api.add(second, "Cash", savedCash + 1234)
api.add(second, "Gems", 77)
second.astralShards = 17
second.savedWorldSeed = 42
local secondCash, secondGems = sls.Cash.Value, sls.Gems.Value
G.SavePlayerData(sp, true)
check(type(stored[secondKey]) == "table" and stored[secondKey].cash == secondCash and stored[secondKey].gems == secondGems
    and stored[secondKey].astralShards == 17 and stored[firstKey].cash == savedCash,
    "Second player saves independently without overwriting the first")
local function loadFixture(player, state)
    state.dataLoaded = false
    G.LoadPlayerData(player, state)
    check(state.dataLoaded == true, "Successful load must mark player ready")
end
local restored, rp, rls = fresh(103, false)
loadFixture(rp, restored)
check(restored.ownedPads.self_dash and restored.hasDash and restored.ownedPads.chamber_unlock and restored.chamber.unlocked and rls.Cash.Value == savedCash, "Save replay pads/effects/balance")
check(restored.playerClearedBlocks.T1R1 and not G.ClearRoom(restored, "T1R1", "player"), "Same-world cooldown restored")
local secondRestored, srp, srls = fresh(10003, false)
loadFixture(srp, secondRestored)
check(secondRestored.dataLoaded and srls.Cash.Value == secondCash and srls.Gems.Value == secondGems
    and secondRestored.astralShards == 17 and not secondRestored.ownedPads.self_dash
    and not secondRestored.playerClearedBlocks.T1R1, "Second player loads only their own progress")
api.add(secondRestored, "Cash", 77)
G.SavePlayerData(srp, true)
check(stored[secondKey].cash == srls.Cash.Value and stored[firstKey].cash == savedCash
    and stored[firstKey].gems == firstRecord.gems, "Updating one player leaves the other record unchanged")
-- A future timestamp makes a subsequent older save stale. Old production
-- preserves the record by returning old; newer production cancels via nil.
-- Both must preserve the record and leave the second player untouched.
stored[firstKey].ts = math.floor(clock) + 60
local newerTimestamp = stored[firstKey].ts
api.add(restored, "Cash", 999)
G.SavePlayerData(rp, true)
check(stored[firstKey].cash == savedCash and stored[firstKey].ts == newerTimestamp
    and stored[secondKey].cash == srls.Cash.Value, "Stale save cannot overwrite either player's current data")
G.CurrentWorld = makeWorld(43)
local rotated, rotp = fresh(103, false)
loadFixture(rotp, rotated)
check(not rotated.playerClearedBlocks.T1R1 and not next(rotated.roomClearCd) and G.ClearRoom(rotated, "T1R1", "player"), "New world resets cooldown/mastery")
local missing, mp, mls = fresh(10004, false)
loadFixture(mp, missing)
check(stored["u_10004"] == nil and mls.Cash.Value == 0 and mls.Gems.Value == 0
    and not missing.ownedPads.self_dash and not next(missing.playerClearedBlocks),
    "Successful missing-key load leaves default player data and no stored record")
print("GAMEPLAY_QA save/load passed (synthetic store)")

local fstate = fresh(104, true)
local paid = 0
for _ = 1, 1000 do paid += api.gem(fstate, 0.013, false, 0) end
check(paid == 13 and math.abs(fstate.gemFrac) < 1e-6 and fstate.cloneGemFrac == 0, "Player fraction conservation")
for _ = 1, 10 do api.gem(fstate, 0.1, true, 0) end
check(fstate.gems == 14 and fstate.cloneGemFrac < 1e-6, "Clone/player fraction separation")
for _ = 1, #GameConfig.RELICS + 2 do api.relic(fstate, "QA") end
check(count(fstate.relics) == #GameConfig.RELICS and #fstate.equippedRelics <= 3, "Relic uniqueness and cap")
local prevGems = fstate.gems
api.relic(fstate, "QA")
check(fstate.gems == prevGems + 6, "Duplicate relic conversion")

G.CurrentWorld = makeWorld(44)
local ws, wp, wls = fresh(105, false)
ws.savedWorldSeed = 44
check(G.ClearRoom(ws, "T1R1", "player"), "Pre-shift player clear")
clock += 30
buyFixture(ws, pads.chamber_unlock)
check(ws.chamber.unlocked and G.ClearRoom(ws, "T1R2", "Runner"), "Pre-shift clone clear")
local preCash = wls.Cash.Value
local shiftEnv = { _G = G, Players = { GetPlayers = function() return {wp} end }, GameConfig = GameConfig,
    ClaimPopRE = remotes.ClaimPopRE, LaunchPlayerRE = remotes.LaunchPlayerRE,
    Color3 = Color3, Vector3 = Vector3, os = env.os, require = noImports,
}
local rotate = luau.load("return function(seed)\n" .. between(worldSource, "world bounty/reset", "local oldWorld = _G.CurrentWorld", "local oldCrystals = world:FindFirstChild") .. "\nend", { environment = shiftEnv })()
rotate(45)
check(wls.Cash.Value > preCash and not next(ws.discoveredBlocks) and not next(ws.playerClearedBlocks) and not next(ws.roomClearCd) and ws.savedWorldSeed == 45, "World shift bounty/reset")
local firstCash = wls.Cash.Value
rotate(46)
check(wls.Cash.Value == firstCash, "Empty discoveries cannot earn again")
print("GAMEPLAY_QA rewards and world shift passed")

-- Bounded reproducible progression stress: seed and action index on failures.
local totals = { actions = 0, purchases = 0, player = 0, clones = 0, banks = 0, deaths = 0, flows = 0 }
for seed = 1, 12 do
    math.randomseed(seed)
    local r, plr = fresh(200 + seed, true)
    clock = 10000 + seed * 100000
    G.CurrentWorld = makeWorld(seed)
    r.savedWorldSeed = seed
    local prevLife = 0
    for step = 1, 1500 do
        clock += math.random(1, 8)
        totals.actions += 1
        local x = math.random(1, 100)
        local where = string.format("seed=%d step=%d", seed, step)
        if x <= 34 then
            local tier = math.random(1, api.playerTier(r))
            local id = "T" .. tier .. "R" .. math.random(1, 4)
            local beforeCash, beforeGems = balances(r)
            if G.ClearRoom(r, id, "player") then totals.player += 1 else
                local c, g = balances(r)
                check(c == beforeCash and g == beforeGems, where .. ": rejected clear paid")
            end
        elseif x <= 52 and r.chamber.unlocked then
            local tier = math.random(1, api.cloneTier(r))
            if G.ClearRoom(r, "T" .. tier .. "R" .. math.random(1, 4), r.chamber.archetype) then totals.clones += 1 end
        elseif x <= 72 then
            local eligible = {}
            for _, d in ipairs(GameConfig.BASE_PADS) do
                if not r.ownedPads[d.id] and api.req(r, d) and api.balance(r, d.currency) >= d.cost then table.insert(eligible, d) end
            end
            if #eligible > 0 then
                check(api.buy(r, eligible[math.random(1, #eligible)].id, false), where .. ": eligible buy failed")
                totals.purchases += 1
            end
        elseif x <= 79 then
            api.bank(r, true); totals.banks += 1
            local c, g = balances(r)
            api.bank(r, true)
            local c2, g2 = balances(r)
            check(c == c2 and g == g2, where .. ": repeat bank paid")
        elseif x <= 86 then G.OnPlayerAbyssDeath(plr); totals.deaths += 1
        elseif x <= 94 then G.ServerAddFlow(plr.UserId, 1); totals.flows += 1
        else api.ensureQuests(r) end
        local cash, gems = balances(r)
        check(cash >= 0 and gems >= 0 and cash == cash and gems == gems, where .. ": invalid balances")
        check((r.lifetimeCash or 0) >= prevLife, where .. ": lifetime cash reversed")
        prevLife = r.lifetimeCash or 0
        check(r.unbankedHeat >= 0 and r.unbankedHeat <= GameConfig.ECONOMY.STREAK_CAP + 1e-6 and r.flowStacks <= GameConfig.EVENTS.FLOW_MAX, where .. ": heat/flow caps")
        check(r.combo >= 0 and r.combo <= GameConfig.ECONOMY.COMBO_CAP, where .. ": combo cap")
        check(r.gemFrac >= 0 and r.gemFrac < 1 + 1e-6 and r.cloneGemFrac >= 0 and r.cloneGemFrac < 1 + 1e-6, where .. ": reward fractions")
        check(r.chamber.maxClones >= 0 and r.chamber.maxClones <= maximumClones, where .. ": clone cap")
        if r.quests then
            check(#r.quests == 3, where .. ": quest slots")
            local kinds = {}
            for _, q in ipairs(r.quests) do
                check(not kinds[q.kind] and q.prog < q.goal and q.goal > 0, where .. ": quest uniqueness/progress")
                kinds[q.kind] = true
            end
        end
    end
end
assertSaveDependencies()
assertPersistenceHooks()
print(string.format("GAMEPLAY_QA PASS: %d assertions, %d mixed events across 12 seeds", checks, totals.actions), totals)
return true
