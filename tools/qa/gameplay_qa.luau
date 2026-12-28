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
local function fakeRemote()
    local r = { calls = 0 }
    r.OnServerEvent = { Connect = function(_, handler)
        assert(not r.handler, "Unexpected duplicate event handler")
        r.handler = handler
    end }
    r.FireClient = function(self, ...) self.calls += 1 end
    r.FireAllClients = r.FireClient
    return r
end
local function fakeBase()
    return { FindFirstChild = function() return nil end, GetChildren = function() return {} end }
end
local function fakePlayer(id)
    local ls = { Cash = { Value = 0 }, Gems = { Value = 0 }, Crystals = { Value = 0 } }
    return {
        UserId = id, Name = "SyntheticQA", Parent = true, leaderstats = ls,
        FindFirstChild = function(_, n) return if n == "leaderstats" then ls else nil end,
    }, ls
end

local G, states = {}, {}
G.TycoonState = states
local remotes = {}
for _, name in ipairs({"ClaimPopRE", "RareAlertRE", "EquipRelicRE", "LaunchPlayerRE", "AscendNowRE", "BuyPerkRE", "QuestSyncRE"}) do
    remotes[name] = fakeRemote()
end
local stored = {}
local store = {
    GetAsync = function(_, k) return copy(stored[k]) end,
    UpdateAsync = function(_, k, update)
        stored[k] = copy(update(copy(stored[k])))
        return copy(stored[k])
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
    store = store, savingLocks = {}, activeSaveCount = 0,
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
    between(save, "save/load callbacks", "local function retryAsync(", "game:BindToClose(function("),
}
local api = luau.load(table.concat(sections, "\n") .. [[
return {new=newTycoonState,buy=tryBuyPad,balance=getBalance,add=addBalance,
    bank=bankStreak,relic=rollRelicDrop,req=padReqMet,playerTier=getMaxPlayerTier,
    cloneTier=getMaxCloneTier,gem=addGemReward,ensureQuests=ensureQuests,
    save=savePlayer,load=loadPlayer,pending=pendingAstralShards}
]], { environment = env, debugName = "candidate gameplay handlers (named boundaries)" })()
for _, name in ipairs({"new", "buy", "balance", "add", "bank", "relic", "req", "playerTier", "cloneTier", "gem", "ensureQuests", "save", "load", "pending"}) do
    assert(type(api[name]) == "function", "QA missing extracted function: " .. name)
end
assert(type(remotes.AscendNowRE.handler) == "function" and type(G.ClearRoom) == "function" and type(G.NotifyQuestEvent) == "function", "QA source callbacks not captured")

local function fresh(id, isVirtual)
    local player, ls = fakePlayer(id)
    local st = api.new(player, "SyntheticQA", fakeBase(), isVirtual)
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
local model = { Parent = true, destroyed = 0 }
local root = { Parent = model }
function model:Destroy() self.destroyed += 1; self.Parent = nil; root.Parent = nil end
oldChamber.active = { { st = st, model = model, root = root } }
st.armyCount = 1
remotes.AscendNowRE.handler(player)
check(not st.chamber.unlocked and st.chamber.maxClones == 0 and #st.chamber.active == 0, "Ascension must reset chamber")
check(st.astralShards >= 1 and ls.Cash.Value == 0 and ls.Gems.Value == 0, "Ascension balances/shards")
assert(model.destroyed == 1 and not model.Parent and not root.Parent and #oldChamber.active == 0 and st.armyCount == 0,
    string.format("ASCENSION_REGRESSION FAIL: previous model destroys=%d old active=%d armyCount=%d", model.destroyed, #oldChamber.active, st.armyCount))
checks += 1
print("ASCENSION_REGRESSION PASS: previous live model destroyed; old active list and HUD count cleared")

local prior, priorPlayer, priorLs = fresh(106, false)
api.add(prior, "Cash", ascendMin * 4)
prior.totalShardsEarned = 1
prior.perks.perk_dash = true
buyFixture(prior, assert(pads.self_dash)); buyFixture(prior, assert(pads.chamber_unlock))
check(prior.ownedPads.self_dash and prior.chamber.unlocked, "Previous prestige purchase setup")
remotes.AscendNowRE.handler(priorPlayer)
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
api.save(pp, true)
local restored, rp, rls = fresh(103, false)
api.load(rp, restored)
check(restored.ownedPads.self_dash and restored.hasDash and restored.ownedPads.chamber_unlock and restored.chamber.unlocked and rls.Cash.Value == savedCash, "Save replay pads/effects/balance")
check(restored.playerClearedBlocks.T1R1 and not G.ClearRoom(restored, "T1R1", "player"), "Same-world cooldown restored")
G.CurrentWorld = makeWorld(43)
local rotated, rotp = fresh(103, false)
api.load(rotp, rotated)
check(not rotated.playerClearedBlocks.T1R1 and not next(rotated.roomClearCd) and G.ClearRoom(rotated, "T1R1", "player"), "New world resets cooldown/mastery")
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
print(string.format("GAMEPLAY_QA PASS: %d assertions, %d mixed events across 12 seeds", checks, totals.actions), totals)
return true
