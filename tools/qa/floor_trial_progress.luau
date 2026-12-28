--!strict
-- Pure Lune QA harness for FloorTrialProgress (run via: lune run tools/qa/floor_trial_progress.luau).
--
-- Scope note: This pure Lune harness verifies the server-authority progression
-- contract and validation invariants ONLY. It does NOT simulate or prove real
-- Roblox physics, character movement, deck geometry, or client-server transport.

local fs = require("@lune/fs")
local luau = require("@lune/luau")

local MODULE_PATH = "src/ReplicatedStorage/Shared/FloorTrialProgress.luau"
local src = fs.readFile(MODULE_PATH)
local loadFn = luau.load(src, { debugName = MODULE_PATH })
local FloorTrialProgress = loadFn()

local passed = 0
local function check(cond: boolean, msg: string)
	if not cond then
		error("FAIL: " .. msg, 2)
	end
	passed += 1
end

local function expectFail(ok: boolean, err: string?, label: string)
	check(ok == false, label .. " expected failure")
	check(type(err) == "string" and #err > 0, label .. " expected error reason")
end

-- 1. Constants & validation helpers
check(FloorTrialProgress.MIN_FLOOR == 1, "MIN_FLOOR == 1")
check(FloorTrialProgress.MAX_FLOOR == 5, "MAX_FLOOR == 5")
check(FloorTrialProgress.isFiniteInt(0, 0) == true, "isFiniteInt(0, 0)")
check(FloorTrialProgress.isFiniteInt(-1, 0) == false, "isFiniteInt(-1, 0)")
check(FloorTrialProgress.isFiniteInt(1.5, 0) == false, "isFiniteInt(1.5, 0)")
check(FloorTrialProgress.isFiniteInt(0 / 0, 0) == false, "isFiniteInt(NaN, 0)")
check(FloorTrialProgress.isFiniteInt(math.huge, 0) == false, "isFiniteInt(+Inf, 0)")
check(FloorTrialProgress.isFiniteInt(-math.huge, 0) == false, "isFiniteInt(-Inf, 0)")
check(FloorTrialProgress.isFiniteInt("1", 0) == false, "isFiniteInt('1', 0)")
check(FloorTrialProgress.isFiniteInt(true, 0) == false, "isFiniteInt(true, 0)")

check(FloorTrialProgress.isNonEmptyString("abc") == true, "isNonEmptyString('abc')")
check(FloorTrialProgress.isNonEmptyString("") == false, "isNonEmptyString('')")
check(FloorTrialProgress.isNonEmptyString("   ") == false, "isNonEmptyString('   ')")
check(FloorTrialProgress.isNonEmptyString(123) == false, "isNonEmptyString(123)")
check(FloorTrialProgress.isNonEmptyString(nil) == false, "isNonEmptyString(nil)")

check(FloorTrialProgress.isValidTick(0) == true, "isValidTick(0)")
check(FloorTrialProgress.isValidTick(10.25) == true, "isValidTick(10.25)")
check(FloorTrialProgress.isValidTick(-0.001) == false, "isValidTick(-0.001)")
check(FloorTrialProgress.isValidTick(0 / 0) == false, "isValidTick(NaN)")
check(FloorTrialProgress.isValidTick(math.huge) == false, "isValidTick(+Inf)")
check(FloorTrialProgress.isValidTick("5") == false, "isValidTick('5')")

-- 2. Initial state defaults, valid explicit floors, and invalid initial floors
local defaultState, defaultErr = FloorTrialProgress.newState(nil)
check(defaultState ~= nil and defaultErr == nil, "newState(nil) succeeds")
check(FloorTrialProgress.getUnlockedFloor(defaultState) == 1, "default unlocked floor is 1")

for f = 1, 5 do
	local st, stErr = FloorTrialProgress.newState(f)
	check(st ~= nil and stErr == nil, "newState(" .. f .. ") succeeds")
	check(FloorTrialProgress.getUnlockedFloor(st) == f, "unlocked floor equals " .. f)
end

local invalidFloors: { unknown } = { 0, 6, 1.5, -1, 0 / 0, math.huge, -math.huge, "2", true, {} }
for i, bad in ipairs(invalidFloors) do
	local st, stErr = FloorTrialProgress.newState(bad)
	check(st == nil, "newState invalid case " .. i .. " returns nil")
	check(type(stErr) == "string" and #stErr > 0, "newState invalid case " .. i .. " returns error")
end

-- 3. canAccessFloor across 1..5 and invalid inputs
for unlocked = 1, 5 do
	local st = FloorTrialProgress.newState(unlocked)
	for f = 1, 5 do
		check(
			FloorTrialProgress.canAccessFloor(st, f) == (f <= unlocked),
			"canAccessFloor(" .. unlocked .. ", " .. f .. ")"
		)
	end
	for _, bad in ipairs(invalidFloors) do
		check(FloorTrialProgress.canAccessFloor(st, bad) == false, "canAccessFloor rejects invalid floor")
	end
	check(FloorTrialProgress.canAccessFloor(st, nil) == false, "canAccessFloor rejects nil")
end

-- 4. getEffectiveCloneCap = min(owned, archCap, unlockedFloor)
for unlocked = 1, 5 do
	local st = FloorTrialProgress.newState(unlocked)
	for _, owned in ipairs({ 0, 1, 3, 5, 10 }) do
		for _, archCap in ipairs({ 0, 2, 4, 6 }) do
			local cap, err = FloorTrialProgress.getEffectiveCloneCap(st, owned, archCap)
			check(err == nil, "getEffectiveCloneCap valid inputs error nil")
			check(cap == math.min(owned, archCap, unlocked), "clone cap matches min(owned, archCap, unlocked)")
		end
	end
end

local invalidCaps: { unknown } = { -1, 1.5, 0 / 0, math.huge, -math.huge, "3", nil, true, {} }
for i, bad in ipairs(invalidCaps) do
	local cap1, err1 = FloorTrialProgress.getEffectiveCloneCap(defaultState, bad, 5)
	check(cap1 == 0 and type(err1) == "string", "clone cap rejects invalid owned case " .. i)
	local cap2, err2 = FloorTrialProgress.getEffectiveCloneCap(defaultState, 5, bad)
	check(cap2 == 0 and type(err2) == "string", "clone cap rejects invalid archCap case " .. i)
end

-- 5. Legal end-to-end progression 1 -> 2 -> 3 -> 4 -> 5
local progState = FloorTrialProgress.newState(1)
local tickClock = 100
for tier = 1, 4 do
	local sid = "session_tier_" .. tier
	local cpList = { "t" .. tier .. "_cp1", "t" .. tier .. "_cp2", "t" .. tier .. "_cp3" }
	local okBegin, beginErr = FloorTrialProgress.beginSession(progState, {
		sessionId = sid,
		playerId = "player_1",
		characterId = "char_1",
		worldId = "world_1",
		fromFloor = tier,
		targetFloor = tier + 1,
		startTick = tickClock,
		checkpointIds = cpList,
	})
	check(okBegin == true and beginErr == nil, "beginSession tier " .. tier)

	-- Caller mutation of original cpList must not affect active session
	cpList[1] = "TAMPERED"
	local snap = FloorTrialProgress.getActiveSessionSnapshot(progState)
	check(snap ~= nil and snap.checkpointIds[1] == "t" .. tier .. "_cp1", "beginSession copies checkpointIds")

	for cpIdx = 1, 3 do
		tickClock += 1.5
		local okCp, cpErr = FloorTrialProgress.recordCheckpoint(progState, {
			sessionId = sid,
			playerId = "player_1",
			characterId = "char_1",
			worldId = "world_1",
			checkpointId = "t" .. tier .. "_cp" .. cpIdx,
			tick = tickClock,
			grounded = true,
			routeSupported = true,
		})
		check(okCp == true and cpErr == nil, "recordCheckpoint tier " .. tier .. " cp " .. cpIdx)
	end

	tickClock += 2.0
	local okFin, finErr = FloorTrialProgress.finishTrial(progState, {
		sessionId = sid,
		playerId = "player_1",
		characterId = "char_1",
		worldId = "world_1",
		landedFloor = tier + 1,
		tick = tickClock,
		grounded = true,
		routeSupported = true,
	})
	check(okFin == true and finErr == nil, "finishTrial tier " .. tier)
	check(FloorTrialProgress.getUnlockedFloor(progState) == tier + 1, "unlockedFloor advanced to " .. (tier + 1))
	check(FloorTrialProgress.getActiveSessionSnapshot(progState) == nil, "activeSession cleared after finish")

	-- Duplicate / replay finishTrial on completed session must fail
	tickClock += 1
	local replayFinOk, replayFinErr = FloorTrialProgress.finishTrial(progState, {
		sessionId = sid,
		playerId = "player_1",
		characterId = "char_1",
		worldId = "world_1",
		landedFloor = tier + 1,
		tick = tickClock,
		grounded = true,
		routeSupported = true,
	})
	expectFail(replayFinOk, replayFinErr, "replay finishTrial tier " .. tier)
end

-- 6. Cannot beginSession at floor 5
local atMaxOk, atMaxErr = FloorTrialProgress.beginSession(progState, {
	sessionId = "session_after_max",
	playerId = "player_1",
	characterId = "char_1",
	worldId = "world_1",
	fromFloor = 5,
	targetFloor = 6,
	startTick = tickClock + 1,
	checkpointIds = { "cp1" },
})
expectFail(atMaxOk, atMaxErr, "beginSession at floor 5")

-- 7. Replay of completed sessionId rejected even on fresh-ish tier mismatch or matching state
local replayState = FloorTrialProgress.newState(1)
local rOk1 = FloorTrialProgress.beginSession(replayState, {
	sessionId = "once_only",
	playerId = "p",
	characterId = "c",
	worldId = "w",
	fromFloor = 1,
	targetFloor = 2,
	startTick = 10,
	checkpointIds = { "a" },
})
check(rOk1 == true, "initial once_only begin")
check(FloorTrialProgress.cancelSession(replayState, "test_cancel") == true, "cancelSession returns true")
local replayCancelOk, replayCancelErr = FloorTrialProgress.beginSession(replayState, {
	sessionId = "once_only",
	playerId = "p",
	characterId = "c",
	worldId = "w",
	fromFloor = 1,
	targetFloor = 2,
	startTick = 20,
	checkpointIds = { "a" },
})
expectFail(replayCancelOk, replayCancelErr, "replaying cancelled sessionId")

-- 8. Invalid beginSession arguments (tier skip, wrong fromFloor, bad checkpoints, bad startTick)
local badState = FloorTrialProgress.newState(1)
local function tryBegin(overrides: { [string]: unknown }, label: string)
	local req: { [string]: unknown } = {
		sessionId = "bad_" .. label,
		playerId = "p1",
		characterId = "c1",
		worldId = "w1",
		fromFloor = 1,
		targetFloor = 2,
		startTick = 10,
		checkpointIds = { "cp1", "cp2" },
	}
	for k, v in pairs(overrides) do
		req[k] = v
	end
	local ok, err = FloorTrialProgress.beginSession(badState, req)
	expectFail(ok, err, label)
end

tryBegin({ fromFloor = 2, targetFloor = 3 }, "wrong_from_floor")
tryBegin({ fromFloor = 1, targetFloor = 3 }, "skip_tier_1_to_3")
tryBegin({ fromFloor = 1, targetFloor = 1 }, "same_tier_1_to_1")
tryBegin({ checkpointIds = {} }, "empty_checkpoints")
tryBegin({ checkpointIds = { "cp1", "cp1" } }, "duplicate_checkpoints")
tryBegin({ checkpointIds = { "cp1", 42 } }, "non_string_checkpoint")
tryBegin({ checkpointIds = { "cp1", "" } }, "empty_string_checkpoint")
tryBegin({ checkpointIds = { [1] = "cp1", [3] = "cp3" } }, "holey_checkpoints")
tryBegin({ checkpointIds = { [1] = "cp1", extra = "bad" } }, "extra_key_checkpoints")
tryBegin({ startTick = -1 }, "negative_start_tick")
tryBegin({ startTick = 0 / 0 }, "nan_start_tick")
tryBegin({ startTick = math.huge }, "inf_start_tick")
tryBegin({ startTick = "10" }, "string_start_tick")
tryBegin({ sessionId = "" }, "empty_session_id")
tryBegin({ playerId = "  " }, "whitespace_player_id")
tryBegin({ characterId = nil }, "nil_character_id")
tryBegin({ worldId = 99 }, "number_world_id")

-- 9. Active session duplicate begin, out-of-order/skip/duplicate/unknown checkpoint, ticks, booleans, early finish
local s = FloorTrialProgress.newState(1)
check(FloorTrialProgress.beginSession(s, {
	sessionId = "active_1",
	playerId = "p1",
	characterId = "c1",
	worldId = "w1",
	fromFloor = 1,
	targetFloor = 2,
	startTick = 50,
	checkpointIds = { "cp1", "cp2" },
}) == true, "active_1 started")

-- Duplicate begin while active rejected
local dupBeginOk, dupBeginErr = FloorTrialProgress.beginSession(s, {
	sessionId = "active_2",
	playerId = "p1",
	characterId = "c1",
	worldId = "w1",
	fromFloor = 1,
	targetFloor = 2,
	startTick = 60,
	checkpointIds = { "cp1" },
})
expectFail(dupBeginOk, dupBeginErr, "duplicate beginSession while active")

-- Skipped checkpoint rejected
local skipOk, skipErr = FloorTrialProgress.recordCheckpoint(s, {
	sessionId = "active_1",
	playerId = "p1",
	characterId = "c1",
	worldId = "w1",
	checkpointId = "cp2",
	tick = 51,
	grounded = true,
	routeSupported = true,
})
expectFail(skipOk, skipErr, "skipped checkpoint cp2 before cp1")

-- Unknown checkpoint rejected
local unkOk, unkErr = FloorTrialProgress.recordCheckpoint(s, {
	sessionId = "active_1",
	playerId = "p1",
	characterId = "c1",
	worldId = "w1",
	checkpointId = "cp_unknown",
	tick = 51,
	grounded = true,
	routeSupported = true,
})
expectFail(unkOk, unkErr, "unknown checkpoint")

-- Non-monotone / equal / invalid ticks rejected
for _, badTick in ipairs({ 50, 49, -1, 0 / 0, math.huge, "55" }) do
	local tOk, tErr = FloorTrialProgress.recordCheckpoint(s, {
		sessionId = "active_1",
		playerId = "p1",
		characterId = "c1",
		worldId = "w1",
		checkpointId = "cp1",
		tick = badTick,
		grounded = true,
		routeSupported = true,
	})
	expectFail(tOk, tErr, "bad checkpoint tick " .. tostring(badTick))
end

-- Strict boolean checks for grounded and routeSupported on checkpoint
for _, badBool in ipairs({ false, nil, 1, "true", {} }) do
	local gOk, gErr = FloorTrialProgress.recordCheckpoint(s, {
		sessionId = "active_1",
		playerId = "p1",
		characterId = "c1",
		worldId = "w1",
		checkpointId = "cp1",
		tick = 51,
		grounded = badBool,
		routeSupported = true,
	})
	expectFail(gOk, gErr, "non-true grounded on checkpoint")
	local rsOk, rsErr = FloorTrialProgress.recordCheckpoint(s, {
		sessionId = "active_1",
		playerId = "p1",
		characterId = "c1",
		worldId = "w1",
		checkpointId = "cp1",
		tick = 51,
		grounded = true,
		routeSupported = badBool,
	})
	expectFail(rsOk, rsErr, "non-true routeSupported on checkpoint")
end

-- Accept cp1, then reject duplicate cp1 and early finish
check(FloorTrialProgress.recordCheckpoint(s, {
	sessionId = "active_1",
	playerId = "p1",
	characterId = "c1",
	worldId = "w1",
	checkpointId = "cp1",
	tick = 52,
	grounded = true,
	routeSupported = true,
}) == true, "cp1 accepted")

local dupCpOk, dupCpErr = FloorTrialProgress.recordCheckpoint(s, {
	sessionId = "active_1",
	playerId = "p1",
	characterId = "c1",
	worldId = "w1",
	checkpointId = "cp1",
	tick = 53,
	grounded = true,
	routeSupported = true,
})
expectFail(dupCpOk, dupCpErr, "duplicate cp1 rejected")

local earlyFinOk, earlyFinErr = FloorTrialProgress.finishTrial(s, {
	sessionId = "active_1",
	playerId = "p1",
	characterId = "c1",
	worldId = "w1",
	landedFloor = 2,
	tick = 53,
	grounded = true,
	routeSupported = true,
})
expectFail(earlyFinOk, earlyFinErr, "early finish before cp2 rejected")

-- Snapshot immutability
local snap2 = FloorTrialProgress.getActiveSessionSnapshot(s)
check(snap2 ~= nil, "snapshot present")
if snap2 ~= nil then
	snap2.nextCheckpointIndex = 999
	snap2.checkpointIds[2] = "MUTATED"
	snap2.lastTick = 9999
end
local snap3 = FloorTrialProgress.getActiveSessionSnapshot(s)
check(snap3 ~= nil and snap3.nextCheckpointIndex == 2, "snapshot mutation did not alter nextCheckpointIndex")
check(snap3 ~= nil and snap3.checkpointIds[2] == "cp2", "snapshot mutation did not alter checkpointIds")
check(snap3 ~= nil and snap3.lastTick == 52, "snapshot mutation did not alter lastTick")

-- Accept cp2, then test finish rejections (wrong landedFloor, bad tick, non-true bools, identity mismatch)
check(FloorTrialProgress.recordCheckpoint(s, {
	sessionId = "active_1",
	playerId = "p1",
	characterId = "c1",
	worldId = "w1",
	checkpointId = "cp2",
	tick = 54,
	grounded = true,
	routeSupported = true,
}) == true, "cp2 accepted")

local wrongLandedOk, wrongLandedErr = FloorTrialProgress.finishTrial(s, {
	sessionId = "active_1",
	playerId = "p1",
	characterId = "c1",
	worldId = "w1",
	landedFloor = 3,
	tick = 55,
	grounded = true,
	routeSupported = true,
})
expectFail(wrongLandedOk, wrongLandedErr, "wrong landedFloor 3 rejected")

local finTickOk, finTickErr = FloorTrialProgress.finishTrial(s, {
	sessionId = "active_1",
	playerId = "p1",
	characterId = "c1",
	worldId = "w1",
	landedFloor = 2,
	tick = 54,
	grounded = true,
	routeSupported = true,
})
expectFail(finTickOk, finTickErr, "non-monotone finish tick rejected")

local finGroundOk, finGroundErr = FloorTrialProgress.finishTrial(s, {
	sessionId = "active_1",
	playerId = "p1",
	characterId = "c1",
	worldId = "w1",
	landedFloor = 2,
	tick = 55,
	grounded = 1,
	routeSupported = true,
})
expectFail(finGroundOk, finGroundErr, "truthy non-boolean grounded on finish rejected")

local finSupportOk, finSupportErr = FloorTrialProgress.finishTrial(s, {
	sessionId = "active_1",
	playerId = "p1",
	characterId = "c1",
	worldId = "w1",
	landedFloor = 2,
	tick = 55,
	grounded = true,
	routeSupported = "true",
})
expectFail(finSupportOk, finSupportErr, "truthy non-boolean routeSupported on finish rejected")

local finIdOk, finIdErr = FloorTrialProgress.finishTrial(s, {
	sessionId = "active_1",
	playerId = "p1",
	characterId = "c_other",
	worldId = "w1",
	landedFloor = 2,
	tick = 55,
	grounded = true,
	routeSupported = true,
})
expectFail(finIdOk, finIdErr, "identity mismatch on finish rejected")

-- Valid finish completes cleanly
check(FloorTrialProgress.finishTrial(s, {
	sessionId = "active_1",
	playerId = "p1",
	characterId = "c1",
	worldId = "w1",
	landedFloor = 2,
	tick = 55,
	grounded = true,
	routeSupported = true,
}) == true, "valid finish accepted")

-- 10. reconcileIdentity invalidates session on playerId, characterId, or worldId change
local function testReconcile(changeField: string, label: string)
	local rs = FloorTrialProgress.newState(2)
	check(FloorTrialProgress.beginSession(rs, {
		sessionId = "rec_" .. label,
		playerId = "p1",
		characterId = "c1",
		worldId = "w1",
		fromFloor = 2,
		targetFloor = 3,
		startTick = 1,
		checkpointIds = { "cp1" },
	}) == true, "reconcile begin " .. label)

	-- Matching identity does not cancel
	local sameCancelled, sameErr = FloorTrialProgress.reconcileIdentity(rs, "p1", "c1", "w1")
	check(sameCancelled == false and sameErr == nil, "matching identity kept " .. label)

	local pid: unknown = if changeField == "playerId" then "p2" else "p1"
	local cid: unknown = if changeField == "characterId" then "c2" else "c1"
	local wid: unknown = if changeField == "worldId" then "w2" else "w1"
	local cancelled, cancelReason = FloorTrialProgress.reconcileIdentity(rs, pid, cid, wid)
	check(cancelled == true and cancelReason == "cancelled_identity_mismatch", "reconcile cancelled " .. label)
	check(FloorTrialProgress.getActiveSessionSnapshot(rs) == nil, "activeSession nil after reconcile " .. label)

	-- Stale token rejected after cancel
	local staleOk, staleErr = FloorTrialProgress.recordCheckpoint(rs, {
		sessionId = "rec_" .. label,
		playerId = "p1",
		characterId = "c1",
		worldId = "w1",
		checkpointId = "cp1",
		tick = 2,
		grounded = true,
		routeSupported = true,
	})
	expectFail(staleOk, staleErr, "stale token rejected after reconcile " .. label)
end

testReconcile("playerId", "player_change")
testReconcile("characterId", "character_change")
testReconcile("worldId", "world_change")

-- Cancel with no active session returns (false, "no_active_session")
local emptyCancelOk, emptyCancelErr = FloorTrialProgress.cancelSession(s, "none")
expectFail(emptyCancelOk, emptyCancelErr, "cancelSession with no active session")

print(string.format("FLOOR_TRIAL_PROGRESS_QA PASS: %d assertions (authority contract only, not Roblox physics)", passed))
return true
