-- Deterministic offline QA for CrystalManager ClaimCrystal validation.
-- Standalone execution: lune run tools/qa/crystal_claim_validation.luau
--
-- Extracts the production economy/claim/crystal-state source boundaries and
-- runs them against real Lune Roblox Instances and synthetic player fixtures.
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local Vector3, Color3, Enum = roblox.Vector3, roblox.Color3, roblox.Enum
local Instance = roblox.Instance

local function noImports()
	error("QA data modules cannot import host modules")
end
local GameConfig = luau.load(fs.readFile("src/ReplicatedStorage/Shared/GameConfig.luau"), {
	debugName = "QA GameConfig",
	environment = { Vector3 = Vector3, Color3 = Color3, Enum = Enum, require = noImports },
})()

local function anchor(source, label, marker)
	local found, cursor = nil, 1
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
	local e = assert(source:find("\n", b, true), "QA final assignment line missing: " .. label)
	return source:sub(a, e)
end

local crystalSource = fs.readFile("src/ServerScriptService/CrystalManager.server.luau")
local sections = {
	between(crystalSource, "economy and relic helpers", "local RELIC_BY_ID = {}", "local function rebuildSocketCache("),
	throughLine(crystalSource, "tier and flow helpers", "local function getSpec(", "_G.ServerAddFlow = serverAddFlow"),
	between(crystalSource, "crystal validation and claim handler", "local function isLiveCrystalInstance(", "local function setStarterBeaconVisible"),
	between(crystalSource, "tycoon state factory", "local function newTycoonState(", "-- Room Clear Payout Engine"),
}

local clock = 1000
local toastCalls = 0
local function stubRemote()
	return {
		OnServerEvent = { Connect = function() end },
		FireClient = function() end,
		FireAllClients = function() end,
	}
end
local ClaimPopRE = stubRemote()
ClaimPopRE.FireClient = function()
	toastCalls += 1
end
local G = {}
local env = {
	Vector3 = Vector3, Color3 = Color3, Enum = Enum,
	GameConfig = GameConfig, _G = G,
	TycoonState = {},
	ClaimPopRE = ClaimPopRE,
	RareAlertRE = stubRemote(),
	LaunchPlayerRE = stubRemote(),
	EquipRelicRE = stubRemote(),
	os = {
		clock = function() return clock end,
		time = function() return math.floor(clock) end,
	},
	warn = function() end,
}
local api = luau.load(
	table.concat(sections, "\n")
		.. "\nreturn { newState = newTycoonState, claim = _G.ClaimCrystal, isValidCrystal = isLiveCrystalInstance }\n",
	{ environment = env, debugName = "candidate CrystalManager named boundaries" }
)()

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
local function deepEqual(a, b)
	if type(a) ~= type(b) then return false end
	if type(a) ~= "table" then return a == b or (a ~= a and b ~= b) end
	for k, v in pairs(a) do
		if not deepEqual(v, b[k]) then return false end
	end
	for k in pairs(b) do
		if a[k] == nil then return false end
	end
	return true
end

local function newPlayer()
	local leaderstats = {
		Cash = { Value = 0 },
		Gems = { Value = 0 },
		Crystals = { Value = 0 },
	}
	local player = { Parent = true, leaderstats = leaderstats }
	function player:FindFirstChild(name)
		if name == "leaderstats" then return leaderstats end
		return nil
	end
	return player, leaderstats
end
local function newRealState()
	local player = newPlayer()
	local st = api.newState(player, "QA_Player", nil, false)
	st.dataLoaded = true
	return st, player
end

local holder = Instance.new("Folder")
holder.Name = "ActiveCrystalsQA"
local function newCrystal(attributes)
	local crystal = Instance.new("Part")
	crystal.Name = "QA_Crystal"
	crystal.Anchored = true
	crystal.Color = Color3.fromRGB(255, 200, 80)
	for k, v in pairs(attributes) do crystal:SetAttribute(k, v) end
	crystal.Parent = holder
	return crystal
end
local function baseAttrs(overrides)
	local attrs = { Cash = 20, Gems = 2, Tier = 1, Rarity = "Common", Claimed = false }
	for k, v in pairs(overrides or {}) do attrs[k] = v end
	return attrs
end
local function expectRejected(st, crystal, sourceLabel, label)
	local before = copy(st)
	local toastsBefore = toastCalls
	local ok, result = pcall(api.claim, st, crystal, sourceLabel)
	check(ok, label .. " must not throw: " .. tostring(result))
	check(result == false, label .. " must return false")
	check(deepEqual(st, before), label .. " must not change currency or state")
	check(toastCalls == toastsBefore, label .. " must not emit a claim toast")
end
local function expectStillLiveUnclaimed(crystal, label)
	check(crystal.Parent == holder, label .. " must stay parented")
	check(crystal:GetAttribute("Claimed") == false, label .. " Claimed must remain false")
end

-- 1. Malformed scalar, table, and non-BasePart crystal arguments are rejected
--    without throwing, mutating Claimed, or changing currency/state.
local rejectState = newRealState()
local malformedInputs = {
	{ "zero", 0 },
	{ "positive number", 42 },
	{ "negative number", -1 },
	{ "fraction", 3.14 },
	{ "NaN", 0 / 0 },
	{ "infinity", math.huge },
	{ "boolean true", true },
	{ "boolean false", false },
	{ "string", "crystal" },
	{ "table", {} },
	{ "function", function() end },
	{ "thread", coroutine.create(function() end) },
	{ "vector", Vector3.new(1, 2, 3) },
	{ "cframe", roblox.CFrame.new() },
}
for _, entry in ipairs(malformedInputs) do
	check(api.isValidCrystal(entry[2]) == false, "validation helper rejects malformed crystal " .. entry[1])
	expectRejected(rejectState, entry[2], "player", "malformed crystal " .. entry[1])
	expectRejected(rejectState, entry[2], "Jumper", "malformed crystal " .. entry[1] .. " for clone")
end

local fakeSetCalls = 0
local fakeCrystal = {
	Parent = holder,
	GetAttribute = function() return false end,
	SetAttribute = function() fakeSetCalls += 1 end,
}
check(api.isValidCrystal(fakeCrystal) == false, "validation helper rejects table crystal surrogate")
expectRejected(rejectState, fakeCrystal, "player", "table crystal surrogate")
check(fakeSetCalls == 0, "table crystal surrogate must not be mutated")

local nonPart = Instance.new("Folder")
nonPart.Parent = holder
nonPart:SetAttribute("Claimed", false)
check(api.isValidCrystal(nonPart) == false, "validation helper rejects non-BasePart instance")
expectRejected(rejectState, nonPart, "player", "non-BasePart instance")
check(nonPart.Parent == holder, "rejected non-BasePart instance must remain parented")
check(nonPart:GetAttribute("Claimed") == false, "rejected non-BasePart instance Claimed must remain false")
nonPart:Destroy()

-- 1b. Malformed crystal attributes are rejected before Claimed is set or any
--     reward/state is applied, for both manual and clone claims.
local malformedAttributeInputs = {
	{ "string Cash", { Cash = "20" } },
	{ "boolean Cash", { Cash = true } },
	{ "negative Cash", { Cash = -1 } },
	{ "fractional Cash", { Cash = 20.5 } },
	{ "oversized Cash", { Cash = 1e20 } },
	{ "NaN Cash", { Cash = 0 / 0 } },
	{ "infinite Cash", { Cash = math.huge } },
	{ "string Gems", { Gems = "2" } },
	{ "boolean Gems", { Gems = false } },
	{ "negative Gems", { Gems = -1 } },
	{ "fractional Gems", { Gems = 0.5 } },
	{ "oversized Gems", { Gems = 1e20 } },
	{ "NaN Gems", { Gems = 0 / 0 } },
	{ "infinite Gems", { Gems = math.huge } },
	{ "zero Tier", { Tier = 0 } },
	{ "high Tier", { Tier = 6 } },
	{ "fractional Tier", { Tier = 1.5 } },
	{ "string Tier", { Tier = "1" } },
	{ "NaN Tier", { Tier = 0 / 0 } },
	{ "infinite Tier", { Tier = math.huge } },
	{ "number Rarity", { Rarity = 1 } },
	{ "boolean Rarity", { Rarity = false } },
	{ "empty Rarity", { Rarity = "" } },
	{ "unknown Rarity", { Rarity = "Mythical" } },
	{ "padded Rarity", { Rarity = " Common " } },
	{ "truthy nonboolean Claimed", { Claimed = "false" } },
	{ "numeric Claimed", { Claimed = 0 } },
}
for _, entry in ipairs(malformedAttributeInputs) do
	local crystal = newCrystal(baseAttrs(entry[2]))
	expectRejected(rejectState, crystal, "player", "malformed attribute crystal " .. entry[1])
	expectRejected(rejectState, crystal, "Jumper", "malformed attribute crystal " .. entry[1] .. " for clone")
	if entry[2].Claimed == nil then
		expectStillLiveUnclaimed(crystal, "malformed attribute crystal " .. entry[1])
	else
		check(crystal.Parent == holder, "malformed attribute crystal " .. entry[1] .. " must not be destroyed")
		check(crystal:GetAttribute("Claimed") == entry[2].Claimed, "malformed attribute crystal " .. entry[1] .. " Claimed must not change")
	end
	crystal:Destroy()
end

-- 1c. Invalid or missing owner state rejects a live crystal untouched.
local orphanValidCrystal = newCrystal(baseAttrs())
local okNilOwner, resNilOwner = pcall(api.claim, nil, orphanValidCrystal, "player")
check(okNilOwner and resNilOwner == false, "missing owner state must reject without throwing")
check(orphanValidCrystal.Parent == holder, "missing owner state must not destroy the crystal")
check(orphanValidCrystal:GetAttribute("Claimed") == false, "missing owner state must not mark Claimed")

local unloadedState, unloadedPlayer = newRealState()
unloadedState.dataLoaded = false
local unloadedBefore = copy(unloadedState)
local okUnloaded, resUnloaded = pcall(api.claim, unloadedState, orphanValidCrystal, "player")
check(okUnloaded and resUnloaded == false, "unloaded owner state must reject without throwing")
check(deepEqual(unloadedState, unloadedBefore), "unloaded owner state must not change currency or state")
check(unloadedPlayer.leaderstats.Cash.Value == 0 and unloadedPlayer.leaderstats.Gems.Value == 0, "unloaded owner state must not pay")
check(orphanValidCrystal.Parent == holder, "unloaded owner state must not destroy the crystal")
check(orphanValidCrystal:GetAttribute("Claimed") == false, "unloaded owner state must not mark Claimed")

local okMalformedOwner, resMalformedOwner = pcall(api.claim, 42, orphanValidCrystal, "player")
check(okMalformedOwner and resMalformedOwner == false, "malformed owner state must reject without throwing")
check(orphanValidCrystal.Parent == holder, "malformed owner state must not destroy the crystal")
check(orphanValidCrystal:GetAttribute("Claimed") == false, "malformed owner state must not mark Claimed")
orphanValidCrystal:Destroy()

-- 2. Missing, unparented, destroyed, and already-claimed crystals reject cleanly.
expectRejected(rejectState, nil, "player", "missing crystal")
check(api.isValidCrystal(nil) == false, "validation helper rejects nil crystal")

local orphan = Instance.new("Part")
orphan:SetAttribute("Cash", 20)
orphan:SetAttribute("Gems", 2)
orphan:SetAttribute("Tier", 1)
orphan:SetAttribute("Rarity", "Common")
orphan:SetAttribute("Claimed", false)
check(api.isValidCrystal(orphan) == false, "validation helper rejects unparented crystal")
expectRejected(rejectState, orphan, "player", "unparented crystal")
check(orphan:GetAttribute("Claimed") == false, "unparented crystal Claimed must remain false")
check(orphan:GetAttribute("Cash") == 20, "unparented crystal Cash must remain unchanged")
orphan:Destroy()

local destroyed = newCrystal(baseAttrs())
destroyed:Destroy()
check(api.isValidCrystal(destroyed) == false, "validation helper rejects destroyed crystal")
expectRejected(rejectState, destroyed, "player", "destroyed crystal")

local claimed = newCrystal(baseAttrs({ Claimed = true }))
local claimedBefore = copy(rejectState)
local claimedToasts = toastCalls
local okClaimed, resClaimed = pcall(api.claim, rejectState, claimed, "player")
check(okClaimed and resClaimed == false, "already-claimed crystal must return false without throwing")
local okClaimedAgain, resClaimedAgain = pcall(api.claim, rejectState, claimed, "player")
check(okClaimedAgain and resClaimedAgain == false, "already-claimed crystal must stay idempotent")
check(deepEqual(rejectState, claimedBefore), "already-claimed crystal must not change state")
check(toastCalls == claimedToasts, "already-claimed crystal must not emit a toast")
check(claimed.Parent == holder, "already-claimed crystal must not be destroyed")
check(claimed:GetAttribute("Claimed") == true, "already-claimed crystal Claimed must remain true")
claimed:Destroy()

-- 3. Genuine manual player claim rewards once and remains idempotent.
local manualState, manualPlayer = newRealState()
local manualCrystal = newCrystal(baseAttrs({ Cash = 20, Gems = 2, Tier = 1, Rarity = "Epic", Claimed = false }))
check(api.isValidCrystal(manualCrystal) == true, "validation helper accepts genuine crystal")
local manualToasts = toastCalls
clock = 1000
local okManual, resManual = pcall(api.claim, manualState, manualCrystal, "player")
check(okManual and resManual == true, "valid player crystal must be claimed")
check(manualCrystal.Parent == nil, "claimed player crystal must be destroyed")
check(manualPlayer.leaderstats.Cash.Value == 20, "player cash reward must be preserved")
check(manualPlayer.leaderstats.Gems.Value == 2, "player gem reward must be preserved")
check(manualPlayer.leaderstats.Crystals.Value == 1, "player crystal count must increment")
check(manualState.claimsByTier[1] == 1, "player tier claim count must increment")
check(manualState.lifetimeCash == 20, "player lifetime cash must update with reward")
check(math.abs(manualState.unbankedHeat - 0.01) < 1e-9, "player streak heat must update")
check(manualState.unbankedRawCash == 5, "player unbanked raw cash must update")
check(manualState.gemFrac == 0, "player gem fraction must settle to zero")
check(toastCalls == manualToasts + 1, "player claim must emit one priority toast")
local manualAfterClaim = copy(manualState)
local manualToastsAfterClaim = toastCalls
local okManualAgain, resManualAgain = pcall(api.claim, manualState, manualCrystal, "player")
check(okManualAgain and resManualAgain == false, "re-claiming destroyed crystal must fail idempotently")
check(deepEqual(manualState, manualAfterClaim), "idempotent manual re-claim must not change any state")
check(toastCalls == manualToastsAfterClaim, "idempotent manual re-claim must not emit a toast")
check(manualPlayer.leaderstats.Cash.Value == 20, "idempotent re-claim must not pay cash again")
check(manualPlayer.leaderstats.Gems.Value == 2, "idempotent re-claim must not pay gems again")
check(manualPlayer.leaderstats.Crystals.Value == 1, "idempotent re-claim must not count again")

-- Missing optional attributes still use the legacy defaults without changing normal awards.
local defaultsState, defaultsPlayer = newRealState()
local defaultsCrystal = newCrystal({})
clock = 1500
local okDefaults, resDefaults = pcall(api.claim, defaultsState, defaultsCrystal, "player")
check(okDefaults and resDefaults == true, "crystal with default attributes must be claimable")
check(defaultsCrystal.Parent == nil, "claimed default-attribute crystal must be destroyed")
check(defaultsPlayer.leaderstats.Cash.Value == 20, "default Cash attribute must keep 20 reward")
check(defaultsPlayer.leaderstats.Gems.Value == 0, "default Gems attribute must keep 0 reward")
check(defaultsPlayer.leaderstats.Crystals.Value == 1, "default-attribute crystal count must increment")
check(defaultsState.claimsByTier[1] == 1, "default Tier must count as T1")
check(defaultsState.unbankedHeat == 0.01, "default Tier must keep T1 heat")

-- 4. Genuine clone claim keeps clone payout and telemetry, without manual heat.
local cloneState, clonePlayer = newRealState()
local cloneCrystal = newCrystal(baseAttrs({ Cash = 40, Gems = 10, Tier = 2, Rarity = "Rare", Claimed = false }))
local cloneToasts = toastCalls
clock = 2000
local okClone, resClone = pcall(api.claim, cloneState, cloneCrystal, "Jumper")
check(okClone and resClone == true, "valid clone crystal must be claimed")
check(cloneCrystal.Parent == nil, "claimed clone crystal must be destroyed")
check(clonePlayer.leaderstats.Cash.Value == 10, "clone cash reward must be preserved")
check(clonePlayer.leaderstats.Gems.Value == 2, "clone gem reward must be preserved")
check(clonePlayer.leaderstats.Crystals.Value == 1, "clone crystal count must increment")
check(cloneState.claimsByTier[2] == 1, "clone tier claim count must increment")
check(cloneState.lifetimeCash == 10, "clone lifetime cash must update with reward")
check(cloneState.cloneBatchCount == 1, "clone batch count must update")
check(#cloneState.cloneEarnLog == 1, "clone earning log must record the claim")
check(cloneState.cloneEarnLog[1].cash == 10 and cloneState.cloneEarnLog[1].gems == 2, "clone log values must match reward")
check(cloneState.unbankedHeat == 0, "clone claim must not add manual streak heat")
check(cloneState.lastManualClaim == -999, "clone claim must not update manual claim clock")
check(toastCalls == cloneToasts, "clone claim must not emit a manual priority toast")
local cloneAfterClaim = copy(cloneState)
local okCloneAgain, resCloneAgain = pcall(api.claim, cloneState, cloneCrystal, "Jumper")
check(okCloneAgain and resCloneAgain == false, "re-claiming destroyed clone crystal must fail idempotently")
check(deepEqual(cloneState, cloneAfterClaim), "idempotent clone re-claim must not change any state")
check(clonePlayer.leaderstats.Cash.Value == 10, "idempotent clone re-claim must not pay cash again")
check(clonePlayer.leaderstats.Gems.Value == 2, "idempotent clone re-claim must not pay gems again")
check(clonePlayer.leaderstats.Crystals.Value == 1, "idempotent clone re-claim must not count again")

-- 5. Virtual actors keep their direct-state reward and claim count behavior,
--    and reject malformed crystal inputs without state changes.
local virtualState = api.newState(nil, "QA_Virtual", nil, true)
expectRejected(virtualState, 42, "Jumper", "virtual actor malformed crystal")
local virtualMalformedCrystal = newCrystal(baseAttrs({ Cash = "40" }))
expectRejected(virtualState, virtualMalformedCrystal, "Jumper", "virtual actor malformed attribute crystal")
expectStillLiveUnclaimed(virtualMalformedCrystal, "virtual actor malformed attribute crystal")
virtualMalformedCrystal:Destroy()
local virtualCrystal = newCrystal(baseAttrs({ Cash = 40, Gems = 10, Tier = 2, Rarity = "Rare", Claimed = false }))
clock = 3000
local okVirtual, resVirtual = pcall(api.claim, virtualState, virtualCrystal, "Jumper")
check(okVirtual and resVirtual == true, "valid virtual crystal must be claimed")
check(virtualCrystal.Parent == nil, "claimed virtual crystal must be destroyed")
check(virtualState.cash == 10, "virtual clone cash reward must be preserved")
check(virtualState.gems == 2, "virtual clone gem reward must be preserved")
check(virtualState.crystals == 1, "virtual clone crystal count must increment")
check(virtualState.lifetimeCash == 10, "virtual clone lifetime cash must update")
check(virtualState.claimsByTier[2] == 1, "virtual clone tier claim count must increment")
local virtualAfterClaim = copy(virtualState)
local okVirtualAgain, resVirtualAgain = pcall(api.claim, virtualState, virtualCrystal, "Jumper")
check(okVirtualAgain and resVirtualAgain == false, "re-claiming destroyed virtual crystal must fail idempotently")
check(deepEqual(virtualState, virtualAfterClaim), "idempotent virtual re-claim must not change any state")

local virtualManual = api.newState(nil, "QA_VirtualPlayer", nil, true)
local virtualManualCrystal = newCrystal(baseAttrs({ Cash = 20, Gems = 2, Tier = 1, Rarity = "Common", Claimed = false }))
clock = 4000
local okVirtualManual, resVirtualManual = pcall(api.claim, virtualManual, virtualManualCrystal, "player")
check(okVirtualManual and resVirtualManual == true, "valid virtual manual crystal must be claimed")
check(virtualManual.cash == 20 and virtualManual.gems == 2, "virtual manual rewards must be preserved")
check(virtualManual.crystals == 1, "virtual manual crystal count must increment")
check(virtualManual.claimsByTier[1] == 1, "virtual manual tier claim count must increment")
local virtualManualAfter = copy(virtualManual)
local okVirtualManualAgain, resVirtualManualAgain = pcall(api.claim, virtualManual, virtualManualCrystal, "player")
check(okVirtualManualAgain and resVirtualManualAgain == false, "re-claiming destroyed virtual manual crystal must fail idempotently")
check(deepEqual(virtualManual, virtualManualAfter), "idempotent virtual manual re-claim must not change any state")

holder:Destroy()
print(string.format("CRYSTAL_CLAIM_VALIDATION PASS: %d assertions", checks))
return true
