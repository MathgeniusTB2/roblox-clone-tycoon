--!strict
-- Pure Lune QA harness for FloorTrialProgress.
-- Standalone execution: lune run tools/qa/floor_trial_progress.luau
--
-- Scope note: This pure Lune harness verifies the server-authority progression
-- contract and validation invariants ONLY. It does NOT simulate or prove real
-- Roblox physics, character movement, deck geometry, or client-server transport.

local fs = require("@lune/fs")
local luau = require("@lune/luau")

local MODULE_PATH = "src/ReplicatedStorage/Shared/FloorTrialProgress.luau"
local src = fs.readFile(MODULE_PATH)
-- Intentionally untyped so negative tests can pass malformed `unknown` state shapes without tripping strict call-site checks.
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

local function expectFailReason(ok: boolean, err: string?, expected: string, label: string)
	check(ok == false, label .. " expected failure")
	check(err == expected, label .. " expected reason '" .. expected .. "', got '" .. tostring(err) .. "'")
end

-- 1. Constants & validation helpers
check(FloorTrialProgress.MIN_FLOOR == 1, "MIN_FLOOR == 1")
check(FloorTrialProgress.MAX_FLOOR == 5, "MAX_FLOOR == 5")
check(FloorTrialProgress.MAX_ID_LEN == 128, "MAX_ID_LEN == 128")
check(FloorTrialProgress.MAX_REASON_LEN == 256, "MAX_REASON_LEN == 256")
check(FloorTrialProgress.MAX_CHECKPOINTS == 64, "MAX_CHECKPOINTS == 64")
check(FloorTrialProgress.isFiniteInt(0, 0) == true, "isFiniteInt(0, 0)")
check(FloorTrialProgress.isFiniteInt(-1, 0) == false, "isFiniteInt(-1, 0)")
check(FloorTrialProgress.isFiniteInt(1.5, 0) == false, "isFiniteInt(1.5, 0)")
check(FloorTrialProgress.isFiniteInt(0 / 0, 0) == false, "isFiniteInt(NaN, 0)")
check(FloorTrialProgress.isFiniteInt(math.huge, 0) == false, "isFiniteInt(+Inf, 0)")
check(FloorTrialProgress.isFiniteInt(-math.huge, 0) == false, "isFiniteInt(-Inf, 0)")
check(FloorTrialProgress.isFiniteInt("1", 0) == false, "isFiniteInt('1', 0)")
check(FloorTrialProgress.isFiniteInt(true, 0) == false, "isFiniteInt(true, 0)")
check(FloorTrialProgress.isFiniteInt(9007199254740991) == true, "isFiniteInt(MAX_SAFE_INT)")
check(FloorTrialProgress.isFiniteInt(9007199254740992) == false, "isFiniteInt(MAX_SAFE_INT + 1)")
check(FloorTrialProgress.isFiniteInt(-9007199254740991) == true, "isFiniteInt(-MAX_SAFE_INT)")
check(FloorTrialProgress.isFiniteInt(-9007199254740992) == false, "isFiniteInt(-MAX_SAFE_INT - 1)")

check(FloorTrialProgress.isNonEmptyString("abc") == true, "isNonEmptyString('abc')")
check(FloorTrialProgress.isNonEmptyString("abc", 3) == true, "isNonEmptyString('abc', 3) exact limit")
check(FloorTrialProgress.isNonEmptyString("abcd", 3) == false, "isNonEmptyString('abcd', 3) over limit")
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
check(FloorTrialProgress.isValidTick(9007199254740991) == true, "isValidTick(MAX_SAFE_INT)")
check(FloorTrialProgress.isValidTick(9007199254740992) == false, "isValidTick(MAX_SAFE_INT + 1)")

for f = 1, 5 do
	check(FloorTrialProgress.isValidFloor(f) == true, "isValidFloor(" .. f .. ")")
end
check(FloorTrialProgress.isValidFloor(0) == false, "isValidFloor(0)")
check(FloorTrialProgress.isValidFloor(6) == false, "isValidFloor(6)")
check(FloorTrialProgress.isValidFloor(-1) == false, "isValidFloor(-1)")
check(FloorTrialProgress.isValidFloor(1.5) == false, "isValidFloor(1.5)")
check(FloorTrialProgress.isValidFloor(0 / 0) == false, "isValidFloor(NaN)")
check(FloorTrialProgress.isValidFloor(math.huge) == false, "isValidFloor(+Inf)")
check(FloorTrialProgress.isValidFloor(-math.huge) == false, "isValidFloor(-Inf)")
check(FloorTrialProgress.isValidFloor("1") == false, "isValidFloor('1')")
check(FloorTrialProgress.isValidFloor(nil) == false, "isValidFloor(nil)")
check(FloorTrialProgress.isValidFloor(true) == false, "isValidFloor(true)")
check(FloorTrialProgress.isValidFloor({}) == false, "isValidFloor({})")

-- 2. Initial state defaults, valid explicit floors, and invalid initial floors
local defaultState, defaultErr = FloorTrialProgress.newState(nil)
check(defaultState ~= nil and defaultErr == nil, "newState(nil) succeeds")
check(FloorTrialProgress.getUnlockedFloor(defaultState) == 1, "default unlocked floor is 1")
check(FloorTrialProgress.getLastCancelReason(defaultState) == nil, "default lastCancelReason is nil")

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

local invalidCaps: { { label: string, value: unknown } } = {
	{ label = "negative", value = -1 },
	{ label = "float", value = 1.5 },
	{ label = "nan", value = 0 / 0 },
	{ label = "pos_inf", value = math.huge },
	{ label = "neg_inf", value = -math.huge },
	{ label = "string", value = "3" },
	{ label = "nil", value = nil },
	{ label = "bool", value = true },
	{ label = "table", value = {} },
	{ label = "max_safe_int_plus_1", value = 9007199254740992 },
}
local invalidCapsCount = 0
for _, entry in ipairs(invalidCaps) do
	invalidCapsCount += 1
	local cap1, err1 = FloorTrialProgress.getEffectiveCloneCap(defaultState, entry.value, 5)
	check(cap1 == 0 and type(err1) == "string", "clone cap rejects invalid owned case " .. entry.label)
	local cap2, err2 = FloorTrialProgress.getEffectiveCloneCap(defaultState, 5, entry.value)
	check(cap2 == 0 and type(err2) == "string", "clone cap rejects invalid archCap case " .. entry.label)
end
check(invalidCapsCount == 10, "all 10 invalidCaps cases executed")

local maxOwnedCap, maxOwnedErr = FloorTrialProgress.getEffectiveCloneCap(defaultState, 9007199254740991, 5)
check(maxOwnedCap == 1 and maxOwnedErr == nil, "clone cap accepts owned = MAX_SAFE_INT capped by unlockedFloor")
local maxArchCap, maxArchErr = FloorTrialProgress.getEffectiveCloneCap(defaultState, 5, 9007199254740991)
check(maxArchCap == 1 and maxArchErr == nil, "clone cap accepts archCap = MAX_SAFE_INT capped by unlockedFloor")
local maxBothCap, maxBothErr = FloorTrialProgress.getEffectiveCloneCap(defaultState, 9007199254740991, 9007199254740991)
check(maxBothCap == 1 and maxBothErr == nil, "clone cap accepts owned and archCap = MAX_SAFE_INT capped by unlockedFloor")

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

	-- Extra checkpoint after all checkpoints are already recorded must fail with route_already_complete
	local extraCpOk, extraCpErr = FloorTrialProgress.recordCheckpoint(progState, {
		sessionId = sid,
		playerId = "player_1",
		characterId = "char_1",
		worldId = "world_1",
		checkpointId = "t" .. tier .. "_cp3",
		tick = tickClock + 0.5,
		grounded = true,
		routeSupported = true,
	})
	expectFailReason(extraCpOk, extraCpErr, "route_already_complete", "extra checkpoint tier " .. tier)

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

	-- Replaying a completed sessionId on the next tier must fail with session_id_replayed
	if tier == 1 then
		local replayCompletedOk, replayCompletedErr = FloorTrialProgress.beginSession(progState, {
			sessionId = "session_tier_1",
			playerId = "player_1",
			characterId = "char_1",
			worldId = "world_1",
			fromFloor = 2,
			targetFloor = 3,
			startTick = tickClock + 0.5,
			checkpointIds = { "t2_replay_cp1" },
		})
		expectFailReason(
			replayCompletedOk,
			replayCompletedErr,
			"session_id_replayed",
			"replaying completed session_tier_1 for tier 2 -> 3"
		)
	end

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
	expectFailReason(replayFinOk, replayFinErr, "no_active_session", "replay finishTrial tier " .. tier)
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
expectFailReason(atMaxOk, atMaxErr, "max_floor_reached", "beginSession at floor 5")

-- 7. Replay of cancelled sessionId rejected & cancelSession default reason / clear on new begin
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
check(FloorTrialProgress.getLastCancelReason(replayState) == "test_cancel", "lastCancelReason records explicit reason")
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
expectFailReason(replayCancelOk, replayCancelErr, "session_id_replayed", "replaying cancelled sessionId")
check(FloorTrialProgress.getLastCancelReason(replayState) == "test_cancel", "failed beginSession preserves lastCancelReason")

-- Beginning a new session clears stale lastCancelReason
check(FloorTrialProgress.beginSession(replayState, {
	sessionId = "after_cancel_nil_reason",
	playerId = "p",
	characterId = "c",
	worldId = "w",
	fromFloor = 1,
	targetFloor = 2,
	startTick = 21,
	checkpointIds = { "a" },
}) == true, "beginSession after cancel succeeds")
check(FloorTrialProgress.getLastCancelReason(replayState) == nil, "lastCancelReason cleared on beginSession")
check(FloorTrialProgress.cancelSession(replayState, nil) == true, "cancelSession(nil) succeeds")
check(FloorTrialProgress.getLastCancelReason(replayState) == "explicit_cancel", "cancelSession(nil) defaults to explicit_cancel")

check(FloorTrialProgress.beginSession(replayState, {
	sessionId = "after_cancel_ws_reason",
	playerId = "p",
	characterId = "c",
	worldId = "w",
	fromFloor = 1,
	targetFloor = 2,
	startTick = 22,
	checkpointIds = { "a" },
}) == true, "beginSession after nil cancel succeeds")
check(FloorTrialProgress.getLastCancelReason(replayState) == nil, "lastCancelReason cleared on second beginSession")
check(FloorTrialProgress.cancelSession(replayState, "   ") == true, "cancelSession('   ') succeeds")
check(FloorTrialProgress.getLastCancelReason(replayState) == "explicit_cancel", "cancelSession('   ') defaults to explicit_cancel")

check(FloorTrialProgress.beginSession(replayState, {
	sessionId = "after_cancel_non_string_reason",
	playerId = "p",
	characterId = "c",
	worldId = "w",
	fromFloor = 1,
	targetFloor = 2,
	startTick = 23,
	checkpointIds = { "a" },
}) == true, "beginSession after ws cancel succeeds")
check(FloorTrialProgress.getLastCancelReason(replayState) == nil, "lastCancelReason cleared on third beginSession")
check(FloorTrialProgress.cancelSession(replayState, 123) == true, "cancelSession(123) succeeds")
check(FloorTrialProgress.getLastCancelReason(replayState) == "explicit_cancel", "cancelSession(123) defaults to explicit_cancel")

-- 7b. Direct state.activeSession = nil tamper after beginSession still rejects replaying the same sessionId
local tamperState = FloorTrialProgress.newState(1)
check(FloorTrialProgress.beginSession(tamperState, {
	sessionId = "tamper_once",
	playerId = "p",
	characterId = "c",
	worldId = "w",
	fromFloor = 1,
	targetFloor = 2,
	startTick = 10,
	checkpointIds = { "a" },
}) == true, "tamper_once begin")
tamperState.activeSession = nil
local tamperReplayOk, tamperReplayErr = FloorTrialProgress.beginSession(tamperState, {
	sessionId = "tamper_once",
	playerId = "p",
	characterId = "c",
	worldId = "w",
	fromFloor = 1,
	targetFloor = 2,
	startTick = 20,
	checkpointIds = { "a" },
})
expectFailReason(
	tamperReplayOk,
	tamperReplayErr,
	"session_id_replayed",
	"replaying sessionId after direct activeSession = nil tamper"
)

-- 7c. Full trial completion after a prior cancelSession using a fresh sessionId
local retryState = FloorTrialProgress.newState(1)
check(FloorTrialProgress.beginSession(retryState, {
	sessionId = "cancelled_first",
	playerId = "p",
	characterId = "c",
	worldId = "w",
	fromFloor = 1,
	targetFloor = 2,
	startTick = 10,
	checkpointIds = { "cp1", "cp2" },
}) == true, "cancelled_first begin")
check(FloorTrialProgress.cancelSession(retryState, "retry_needed") == true, "cancelled_first cancel")
check(FloorTrialProgress.beginSession(retryState, {
	sessionId = "fresh_after_cancel",
	playerId = "p",
	characterId = "c",
	worldId = "w",
	fromFloor = 1,
	targetFloor = 2,
	startTick = 20,
	checkpointIds = { "cp1", "cp2" },
}) == true, "fresh_after_cancel begin")
check(FloorTrialProgress.recordCheckpoint(retryState, {
	sessionId = "fresh_after_cancel",
	playerId = "p",
	characterId = "c",
	worldId = "w",
	checkpointId = "cp1",
	tick = 21,
	grounded = true,
	routeSupported = true,
}) == true, "fresh_after_cancel cp1")
check(FloorTrialProgress.recordCheckpoint(retryState, {
	sessionId = "fresh_after_cancel",
	playerId = "p",
	characterId = "c",
	worldId = "w",
	checkpointId = "cp2",
	tick = 22,
	grounded = true,
	routeSupported = true,
}) == true, "fresh_after_cancel cp2")
check(FloorTrialProgress.finishTrial(retryState, {
	sessionId = "fresh_after_cancel",
	playerId = "p",
	characterId = "c",
	worldId = "w",
	landedFloor = 2,
	tick = 23,
	grounded = true,
	routeSupported = true,
}) == true, "fresh_after_cancel finish")
check(FloorTrialProgress.getUnlockedFloor(retryState) == 2, "unlockedFloor advanced after retry completion")
local oldCancelledReplayOk, oldCancelledReplayErr = FloorTrialProgress.beginSession(retryState, {
	sessionId = "cancelled_first",
	playerId = "p",
	characterId = "c",
	worldId = "w",
	fromFloor = 2,
	targetFloor = 3,
	startTick = 24,
	checkpointIds = { "cp1" },
})
expectFailReason(
	oldCancelledReplayOk,
	oldCancelledReplayErr,
	"session_id_replayed",
	"old cancelled sessionId remains rejected after fresh session completion"
)

-- 8. Invalid beginSession arguments (tier skip, wrong fromFloor, bad checkpoints, bad startTick)
local badState = FloorTrialProgress.newState(1)
local function tryBegin(
	overrides: { [string]: unknown },
	expectedReason: string,
	label: string,
	removeKeys: { string }?
)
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
	if removeKeys ~= nil then
		for _, key in ipairs(removeKeys) do
			req[key] = nil
		end
	end
	local ok, err = FloorTrialProgress.beginSession(badState, req)
	expectFailReason(ok, err, expectedReason, label)
end

tryBegin({ fromFloor = 2, targetFloor = 3 }, "invalid_from_floor", "wrong_from_floor")
tryBegin({ fromFloor = 0, targetFloor = 2 }, "invalid_from_floor", "zero_from_floor")
tryBegin({ fromFloor = 6, targetFloor = 2 }, "invalid_from_floor", "over_max_from_floor")
tryBegin({ fromFloor = 1.5, targetFloor = 2 }, "invalid_from_floor", "fractional_from_floor")
tryBegin({}, "invalid_from_floor", "nil_from_floor", { "fromFloor" })
tryBegin({ fromFloor = 1, targetFloor = 3 }, "invalid_target_floor", "skip_tier_1_to_3")
tryBegin({ fromFloor = 1, targetFloor = 1 }, "invalid_target_floor", "same_tier_1_to_1")
tryBegin({ checkpointIds = {} }, "empty_checkpoints", "empty_checkpoints")
tryBegin({ checkpointIds = { "cp1", "cp1" } }, "duplicate_checkpoint_id", "duplicate_checkpoints")
tryBegin({ checkpointIds = { "cp1", 42 } }, "invalid_checkpoint_id", "non_string_checkpoint")
tryBegin({ checkpointIds = { "cp1", "" } }, "invalid_checkpoint_id", "empty_string_checkpoint")
tryBegin({ checkpointIds = { [1] = "cp1", [3] = "cp3" } }, "sparse_checkpoints", "holey_checkpoints")
tryBegin({ checkpointIds = { [1] = "cp1", extra = "bad" } }, "invalid_checkpoint_keys", "extra_key_checkpoints")
tryBegin({ startTick = -1 }, "invalid_start_tick", "negative_start_tick")
tryBegin({ startTick = 0 / 0 }, "invalid_start_tick", "nan_start_tick")
tryBegin({ startTick = math.huge }, "invalid_start_tick", "inf_start_tick")
tryBegin({ startTick = "10" }, "invalid_start_tick", "string_start_tick")
tryBegin({ sessionId = "" }, "invalid_session_id", "empty_session_id")
tryBegin({ playerId = "  " }, "invalid_player_id", "whitespace_player_id")
tryBegin({}, "invalid_character_id", "nil_character_id", { "characterId" })
tryBegin({ worldId = 99 }, "invalid_world_id", "number_world_id")
tryBegin({}, "invalid_checkpoints", "nil_checkpoint_ids", { "checkpointIds" })
tryBegin({ checkpointIds = "cp1" }, "invalid_checkpoints", "string_checkpoint_ids")
tryBegin({ checkpointIds = 123 }, "invalid_checkpoints", "number_checkpoint_ids")
tryBegin({ checkpointIds = { [0] = "cp0" } }, "invalid_checkpoint_keys", "zero_key_checkpoints")
tryBegin({ checkpointIds = { [-1] = "cp" } }, "invalid_checkpoint_keys", "negative_key_checkpoints")
tryBegin({ checkpointIds = { [1.5] = "cp" } }, "invalid_checkpoint_keys", "fractional_key_checkpoints")
tryBegin({ checkpointIds = { "   " } }, "invalid_checkpoint_id", "whitespace_checkpoint_id")
tryBegin({ startTick = 9007199254740992 }, "invalid_start_tick", "max_safe_int_plus_1_start_tick")
tryBegin({ startTick = 9007199254740991 }, "invalid_start_tick", "max_safe_int_start_tick")
tryBegin({ checkpointIds = setmetatable({ "cp1", "cp2" }, {}) }, "invalid_checkpoints", "metatable_checkpoint_ids")

-- 9. Active session duplicate begin, identity mismatches, out-of-order/skip/duplicate/unknown checkpoint, ticks, booleans, early finish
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
expectFailReason(dupBeginOk, dupBeginErr, "session_already_active", "duplicate beginSession while active")

-- recordCheckpoint identity mismatches (sessionId, playerId, characterId, worldId)
local cpMisSessOk, cpMisSessErr = FloorTrialProgress.recordCheckpoint(s, {
	sessionId = "wrong_session",
	playerId = "p1",
	characterId = "c1",
	worldId = "w1",
	checkpointId = "cp1",
	tick = 51,
	grounded = true,
	routeSupported = true,
})
expectFailReason(cpMisSessOk, cpMisSessErr, "session_mismatch", "recordCheckpoint sessionId mismatch")

local cpMisPlayerOk, cpMisPlayerErr = FloorTrialProgress.recordCheckpoint(s, {
	sessionId = "active_1",
	playerId = "p_other",
	characterId = "c1",
	worldId = "w1",
	checkpointId = "cp1",
	tick = 51,
	grounded = true,
	routeSupported = true,
})
expectFailReason(cpMisPlayerOk, cpMisPlayerErr, "identity_mismatch", "recordCheckpoint playerId mismatch")

local cpMisCharOk, cpMisCharErr = FloorTrialProgress.recordCheckpoint(s, {
	sessionId = "active_1",
	playerId = "p1",
	characterId = "c_other",
	worldId = "w1",
	checkpointId = "cp1",
	tick = 51,
	grounded = true,
	routeSupported = true,
})
expectFailReason(cpMisCharOk, cpMisCharErr, "identity_mismatch", "recordCheckpoint characterId mismatch")

local cpMisWorldOk, cpMisWorldErr = FloorTrialProgress.recordCheckpoint(s, {
	sessionId = "active_1",
	playerId = "p1",
	characterId = "c1",
	worldId = "w_other",
	checkpointId = "cp1",
	tick = 51,
	grounded = true,
	routeSupported = true,
})
expectFailReason(cpMisWorldOk, cpMisWorldErr, "identity_mismatch", "recordCheckpoint worldId mismatch")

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
expectFailReason(skipOk, skipErr, "unexpected_checkpoint", "skipped checkpoint cp2 before cp1")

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
expectFailReason(unkOk, unkErr, "unexpected_checkpoint", "unknown checkpoint")

-- Non-string / nil checkpointId rejected
local nilCpOk, nilCpErr = FloorTrialProgress.recordCheckpoint(s, {
	sessionId = "active_1",
	playerId = "p1",
	characterId = "c1",
	worldId = "w1",
	checkpointId = nil,
	tick = 51,
	grounded = true,
	routeSupported = true,
})
expectFailReason(nilCpOk, nilCpErr, "unexpected_checkpoint", "nil checkpointId")

local numCpOk, numCpErr = FloorTrialProgress.recordCheckpoint(s, {
	sessionId = "active_1",
	playerId = "p1",
	characterId = "c1",
	worldId = "w1",
	checkpointId = 123,
	tick = 51,
	grounded = true,
	routeSupported = true,
})
expectFailReason(numCpOk, numCpErr, "unexpected_checkpoint", "number checkpointId")

-- Non-monotone / equal / invalid ticks rejected
for _, badTick in ipairs({ 50, 49, -1, 0 / 0, math.huge, "55", 9007199254740991, 9007199254740992 }) do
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
	expectFailReason(tOk, tErr, "invalid_tick", "bad checkpoint tick " .. tostring(badTick))
end

-- Strict boolean checks for grounded and routeSupported on checkpoint
local badBools: { { label: string, value: unknown } } = {
	{ label = "false", value = false },
	{ label = "nil", value = nil },
	{ label = "number_1", value = 1 },
	{ label = "string_true", value = "true" },
	{ label = "table", value = {} },
}
local badBoolCount = 0
for _, entry in ipairs(badBools) do
	badBoolCount += 1
	local gOk, gErr = FloorTrialProgress.recordCheckpoint(s, {
		sessionId = "active_1",
		playerId = "p1",
		characterId = "c1",
		worldId = "w1",
		checkpointId = "cp1",
		tick = 51,
		grounded = entry.value,
		routeSupported = true,
	})
	expectFailReason(gOk, gErr, "not_grounded", "non-true grounded on checkpoint: " .. entry.label)
	local rsOk, rsErr = FloorTrialProgress.recordCheckpoint(s, {
		sessionId = "active_1",
		playerId = "p1",
		characterId = "c1",
		worldId = "w1",
		checkpointId = "cp1",
		tick = 51,
		grounded = true,
		routeSupported = entry.value,
	})
	expectFailReason(rsOk, rsErr, "route_not_supported", "non-true routeSupported on checkpoint: " .. entry.label)
end
check(badBoolCount == 5, "all 5 badBool cases executed")

-- Rejected recordCheckpoint calls must not mutate lastTick or nextCheckpointIndex
local snapAfterBadCp = FloorTrialProgress.getActiveSessionSnapshot(s)
check(
	snapAfterBadCp ~= nil and snapAfterBadCp.lastTick == 50 and snapAfterBadCp.nextCheckpointIndex == 1,
	"rejected recordCheckpoint calls left lastTick and nextCheckpointIndex unchanged"
)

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
expectFailReason(dupCpOk, dupCpErr, "unexpected_checkpoint", "duplicate cp1 rejected")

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
expectFailReason(earlyFinOk, earlyFinErr, "route_incomplete", "early finish before cp2 rejected")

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

-- Accept cp2, then test finish rejections (wrong landedFloor, bad tick, non-true bools, identity mismatch, route_already_complete)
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

local doneCpOk, doneCpErr = FloorTrialProgress.recordCheckpoint(s, {
	sessionId = "active_1",
	playerId = "p1",
	characterId = "c1",
	worldId = "w1",
	checkpointId = "cp2",
	tick = 54.5,
	grounded = true,
	routeSupported = true,
})
expectFailReason(doneCpOk, doneCpErr, "route_already_complete", "recordCheckpoint after all checkpoints done")

local badLandedFloors: { { label: string, value: unknown } } = {
	{ label = "zero", value = 0 },
	{ label = "floor_1", value = 1 },
	{ label = "floor_3", value = 3 },
	{ label = "floor_6", value = 6 },
	{ label = "float", value = 2.5 },
	{ label = "nan", value = 0 / 0 },
	{ label = "pos_inf", value = math.huge },
	{ label = "string", value = "2" },
	{ label = "nil", value = nil },
	{ label = "table", value = {} },
}
local badLandedCount = 0
for _, entry in ipairs(badLandedFloors) do
	badLandedCount += 1
	local wrongLandedOk, wrongLandedErr = FloorTrialProgress.finishTrial(s, {
		sessionId = "active_1",
		playerId = "p1",
		characterId = "c1",
		worldId = "w1",
		landedFloor = entry.value,
		tick = 55,
		grounded = true,
		routeSupported = true,
	})
	expectFailReason(wrongLandedOk, wrongLandedErr, "invalid_landed_floor", "invalid landedFloor on finish: " .. entry.label)
end
check(badLandedCount == 10, "all 10 badLandedFloors cases executed")

local badFinishTicks: { unknown } = { 54, 53, -1, 0 / 0, math.huge, "55", 9007199254740992 }
local badFinishTickCount = 0
for _, badTick in ipairs(badFinishTicks) do
	badFinishTickCount += 1
	local finTickOk, finTickErr = FloorTrialProgress.finishTrial(s, {
		sessionId = "active_1",
		playerId = "p1",
		characterId = "c1",
		worldId = "w1",
		landedFloor = 2,
		tick = badTick,
		grounded = true,
		routeSupported = true,
	})
	expectFailReason(finTickOk, finTickErr, "invalid_tick", "bad finish tick " .. tostring(badTick))
end
check(badFinishTickCount == 7, "all 7 badFinishTicks cases executed")

local badFinishBoolCount = 0
for _, entry in ipairs(badBools) do
	badFinishBoolCount += 1
	local finGroundOk, finGroundErr = FloorTrialProgress.finishTrial(s, {
		sessionId = "active_1",
		playerId = "p1",
		characterId = "c1",
		worldId = "w1",
		landedFloor = 2,
		tick = 55,
		grounded = entry.value,
		routeSupported = true,
	})
	expectFailReason(finGroundOk, finGroundErr, "not_grounded", "non-true grounded on finish: " .. entry.label)

	local finSupportOk, finSupportErr = FloorTrialProgress.finishTrial(s, {
		sessionId = "active_1",
		playerId = "p1",
		characterId = "c1",
		worldId = "w1",
		landedFloor = 2,
		tick = 55,
		grounded = true,
		routeSupported = entry.value,
	})
	expectFailReason(finSupportOk, finSupportErr, "route_not_supported", "non-true routeSupported on finish: " .. entry.label)
end
check(badFinishBoolCount == 5, "all 5 badFinishBool cases executed")

local finMisPlayerOk, finMisPlayerErr = FloorTrialProgress.finishTrial(s, {
	sessionId = "active_1",
	playerId = "p_other",
	characterId = "c1",
	worldId = "w1",
	landedFloor = 2,
	tick = 55,
	grounded = true,
	routeSupported = true,
})
expectFailReason(finMisPlayerOk, finMisPlayerErr, "identity_mismatch", "playerId mismatch on finish rejected")

local finMisCharOk, finMisCharErr = FloorTrialProgress.finishTrial(s, {
	sessionId = "active_1",
	playerId = "p1",
	characterId = "c_other",
	worldId = "w1",
	landedFloor = 2,
	tick = 55,
	grounded = true,
	routeSupported = true,
})
expectFailReason(finMisCharOk, finMisCharErr, "identity_mismatch", "characterId mismatch on finish rejected")

local finMisWorldOk, finMisWorldErr = FloorTrialProgress.finishTrial(s, {
	sessionId = "active_1",
	playerId = "p1",
	characterId = "c1",
	worldId = "w_other",
	landedFloor = 2,
	tick = 55,
	grounded = true,
	routeSupported = true,
})
expectFailReason(finMisWorldOk, finMisWorldErr, "identity_mismatch", "worldId mismatch on finish rejected")

local finSessOk, finSessErr = FloorTrialProgress.finishTrial(s, {
	sessionId = "wrong_session",
	playerId = "p1",
	characterId = "c1",
	worldId = "w1",
	landedFloor = 2,
	tick = 55,
	grounded = true,
	routeSupported = true,
})
expectFailReason(finSessOk, finSessErr, "session_mismatch", "session mismatch on finish rejected")

-- Rejected finishTrial calls must not mutate lastTick or nextCheckpointIndex
local snapAfterBadFin = FloorTrialProgress.getActiveSessionSnapshot(s)
check(
	snapAfterBadFin ~= nil and snapAfterBadFin.lastTick == 54 and snapAfterBadFin.nextCheckpointIndex == 3,
	"rejected finishTrial calls left lastTick and nextCheckpointIndex unchanged"
)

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

-- 9b. state_tier_drift (mutating state.unlockedFloor mid-session before recordCheckpoint and finishTrial)
local driftCpState = FloorTrialProgress.newState(1)
check(FloorTrialProgress.beginSession(driftCpState, {
	sessionId = "drift_cp_1",
	playerId = "p1",
	characterId = "c1",
	worldId = "w1",
	fromFloor = 1,
	targetFloor = 2,
	startTick = 10,
	checkpointIds = { "cp1" },
}) == true, "drift_cp_1 begun")
driftCpState.unlockedFloor = 3
local driftCpOk, driftCpErr = FloorTrialProgress.recordCheckpoint(driftCpState, {
	sessionId = "drift_cp_1",
	playerId = "p1",
	characterId = "c1",
	worldId = "w1",
	checkpointId = "cp1",
	tick = 11,
	grounded = true,
	routeSupported = true,
})
expectFailReason(driftCpOk, driftCpErr, "state_tier_drift", "recordCheckpoint with mid-session unlockedFloor mutation")

local driftState = FloorTrialProgress.newState(1)
check(FloorTrialProgress.beginSession(driftState, {
	sessionId = "drift_1",
	playerId = "p1",
	characterId = "c1",
	worldId = "w1",
	fromFloor = 1,
	targetFloor = 2,
	startTick = 10,
	checkpointIds = { "cp1" },
}) == true, "drift_1 begun")
check(FloorTrialProgress.recordCheckpoint(driftState, {
	sessionId = "drift_1",
	playerId = "p1",
	characterId = "c1",
	worldId = "w1",
	checkpointId = "cp1",
	tick = 11,
	grounded = true,
	routeSupported = true,
}) == true, "drift_1 cp1 accepted")
driftState.unlockedFloor = 3
local driftOk, driftErr = FloorTrialProgress.finishTrial(driftState, {
	sessionId = "drift_1",
	playerId = "p1",
	characterId = "c1",
	worldId = "w1",
	landedFloor = 2,
	tick = 12,
	grounded = true,
	routeSupported = true,
})
expectFailReason(driftOk, driftErr, "state_tier_drift", "finishTrial with mid-session unlockedFloor mutation")

-- 9c. Tampered activeSession.completed = true returns session_completed across mutators
local completedTamperState = FloorTrialProgress.newState(1)
check(FloorTrialProgress.beginSession(completedTamperState, {
	sessionId = "completed_tamper_1",
	playerId = "p1",
	characterId = "c1",
	worldId = "w1",
	fromFloor = 1,
	targetFloor = 2,
	startTick = 10,
	checkpointIds = { "cp1" },
}) == true, "completed_tamper_1 begun")
if completedTamperState.activeSession ~= nil then
	completedTamperState.activeSession.completed = true
end
local compCpOk, compCpErr = FloorTrialProgress.recordCheckpoint(completedTamperState, {
	sessionId = "completed_tamper_1",
	playerId = "p1",
	characterId = "c1",
	worldId = "w1",
	checkpointId = "cp1",
	tick = 11,
	grounded = true,
	routeSupported = true,
})
expectFailReason(compCpOk, compCpErr, "session_completed", "recordCheckpoint on tampered completed session")
local compFinOk, compFinErr = FloorTrialProgress.finishTrial(completedTamperState, {
	sessionId = "completed_tamper_1",
	playerId = "p1",
	characterId = "c1",
	worldId = "w1",
	landedFloor = 2,
	tick = 12,
	grounded = true,
	routeSupported = true,
})
expectFailReason(compFinOk, compFinErr, "session_completed", "finishTrial on tampered completed session")
local compRecOk, compRecErr = FloorTrialProgress.reconcileIdentity(completedTamperState, "p2", "c1", "w1")
expectFailReason(compRecOk, compRecErr, "session_completed", "reconcileIdentity on tampered completed session")
local compBeginOk, compBeginErr = FloorTrialProgress.beginSession(completedTamperState, {
	sessionId = "completed_tamper_2",
	playerId = "p1",
	characterId = "c1",
	worldId = "w1",
	fromFloor = 1,
	targetFloor = 2,
	startTick = 13,
	checkpointIds = { "cp1" },
})
expectFailReason(compBeginOk, compBeginErr, "session_completed", "beginSession on tampered completed session")
check(
	FloorTrialProgress.getActiveSessionSnapshot(completedTamperState) ~= nil,
	"activeSession preserved after rejected beginSession on completed session"
)
local compCancelOk, compCancelErr = FloorTrialProgress.cancelSession(completedTamperState, "late_cancel")
expectFailReason(compCancelOk, compCancelErr, "session_completed", "cancelSession on tampered completed session")
check(
	FloorTrialProgress.getActiveSessionSnapshot(completedTamperState) ~= nil,
	"activeSession preserved after rejected cancelSession on completed session"
)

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
	check(FloorTrialProgress.getLastCancelReason(rs) == "identity_mismatch", "lastCancelReason set on reconcile " .. label)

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

local function testReconcileInvalidType(label: string, pid: unknown, cid: unknown, wid: unknown)
	local rs = FloorTrialProgress.newState(2)
	check(FloorTrialProgress.beginSession(rs, {
		sessionId = "rec_badtype_" .. label,
		playerId = "p1",
		characterId = "c1",
		worldId = "w1",
		fromFloor = 2,
		targetFloor = 3,
		startTick = 1,
		checkpointIds = { "cp1" },
	}) == true, "reconcile badtype begin " .. label)

	local cancelled, cancelReason = FloorTrialProgress.reconcileIdentity(rs, pid, cid, wid)
	check(cancelled == true and cancelReason == "cancelled_identity_mismatch", "reconcile badtype cancelled " .. label)
	check(FloorTrialProgress.getActiveSessionSnapshot(rs) == nil, "activeSession nil after reconcile badtype " .. label)
	check(FloorTrialProgress.getLastCancelReason(rs) == "identity_mismatch", "lastCancelReason set on reconcile badtype " .. label)
end

testReconcileInvalidType("nil_player", nil, "c1", "w1")
testReconcileInvalidType("number_character", "p1", 123, "w1")
testReconcileInvalidType("table_world", "p1", "c1", {})

-- 11. Operations with no active session return (false, "no_active_session")
local emptyState = FloorTrialProgress.newState(1)
local emptyCancelOk, emptyCancelErr = FloorTrialProgress.cancelSession(emptyState, "none")
expectFailReason(emptyCancelOk, emptyCancelErr, "no_active_session", "cancelSession with no active session")

local emptyCpOk, emptyCpErr = FloorTrialProgress.recordCheckpoint(emptyState, {
	sessionId = "none",
	playerId = "p1",
	characterId = "c1",
	worldId = "w1",
	checkpointId = "cp1",
	tick = 1,
	grounded = true,
	routeSupported = true,
})
expectFailReason(emptyCpOk, emptyCpErr, "no_active_session", "recordCheckpoint with no active session")

local emptyFinOk, emptyFinErr = FloorTrialProgress.finishTrial(emptyState, {
	sessionId = "none",
	playerId = "p1",
	characterId = "c1",
	worldId = "w1",
	landedFloor = 2,
	tick = 1,
	grounded = true,
	routeSupported = true,
})
expectFailReason(emptyFinOk, emptyFinErr, "no_active_session", "finishTrial with no active session")

local emptyRecOk, emptyRecErr = FloorTrialProgress.reconcileIdentity(emptyState, "p1", "c1", "w1")
expectFailReason(emptyRecOk, emptyRecErr, "no_active_session", "reconcileIdentity with no active session")

-- 12. invalid_state and non-table req handling across public functions
local badStates: { { label: string, value: unknown } } = {
	{ label = "nil_state", value = nil },
	{ label = "corrupted_unlockedFloor", value = { unlockedFloor = 99, activeSession = nil, usedSessionIds = {} } },
	{ label = "non_table_usedSessionIds", value = { unlockedFloor = 1, activeSession = nil, usedSessionIds = "bad" } },
	{ label = "non_table_activeSession", value = { unlockedFloor = 1, activeSession = "bad", usedSessionIds = {} } },
	{
		label = "malformed_activeSession_missing_fields",
		value = {
			unlockedFloor = 1,
			activeSession = { sessionId = "" },
			usedSessionIds = {},
		},
	},
	{
		label = "non_string_lastCancelReason",
		value = {
			unlockedFloor = 1,
			activeSession = nil,
			usedSessionIds = {},
			lastCancelReason = 42,
		},
	},
	{
		label = "empty_lastCancelReason",
		value = {
			unlockedFloor = 1,
			activeSession = nil,
			usedSessionIds = {},
			lastCancelReason = "",
		},
	},
	{
		label = "whitespace_lastCancelReason",
		value = {
			unlockedFloor = 1,
			activeSession = nil,
			usedSessionIds = {},
			lastCancelReason = "   ",
		},
	},
	{
		label = "activeSession_targetFloor_skip",
		value = {
			unlockedFloor = 1,
			activeSession = {
				sessionId = "s_skip",
				playerId = "p1",
				characterId = "c1",
				worldId = "w1",
				fromFloor = 1,
				targetFloor = 3,
				checkpointIds = { "cp1" },
				lastTick = 10,
				nextCheckpointIndex = 1,
				completed = false,
			},
			usedSessionIds = { s_skip = true },
		},
	},
	{
		label = "activeSession_nextCheckpointIndex_oob",
		value = {
			unlockedFloor = 1,
			activeSession = {
				sessionId = "s_oob",
				playerId = "p1",
				characterId = "c1",
				worldId = "w1",
				fromFloor = 1,
				targetFloor = 2,
				checkpointIds = { "cp1" },
				lastTick = 10,
				nextCheckpointIndex = 3,
				completed = false,
			},
			usedSessionIds = { s_oob = true },
		},
	},
	{
		label = "activeSession_empty_checkpointIds",
		value = {
			unlockedFloor = 1,
			activeSession = {
				sessionId = "s_empty_cp",
				playerId = "p1",
				characterId = "c1",
				worldId = "w1",
				fromFloor = 1,
				targetFloor = 2,
				checkpointIds = {},
				lastTick = 10,
				nextCheckpointIndex = 1,
				completed = false,
			},
			usedSessionIds = { s_empty_cp = true },
		},
	},
	{
		label = "activeSession_duplicate_checkpointIds",
		value = {
			unlockedFloor = 1,
			activeSession = {
				sessionId = "s_dup_cp",
				playerId = "p1",
				characterId = "c1",
				worldId = "w1",
				fromFloor = 1,
				targetFloor = 2,
				checkpointIds = { "cp1", "cp1" },
				lastTick = 10,
				nextCheckpointIndex = 1,
				completed = false,
			},
			usedSessionIds = { s_dup_cp = true },
		},
	},
	{
		label = "activeSession_non_string_checkpointIds",
		value = {
			unlockedFloor = 1,
			activeSession = {
				sessionId = "s_badtype_cp",
				playerId = "p1",
				characterId = "c1",
				worldId = "w1",
				fromFloor = 1,
				targetFloor = 2,
				checkpointIds = { "cp1", 42 },
				lastTick = 10,
				nextCheckpointIndex = 1,
				completed = false,
			},
			usedSessionIds = { s_badtype_cp = true },
		},
	},
	{
		label = "usedSessionIds_non_string_key",
		value = {
			unlockedFloor = 1,
			activeSession = nil,
			usedSessionIds = { [1] = true },
		},
	},
	{
		label = "usedSessionIds_non_boolean_value",
		value = {
			unlockedFloor = 1,
			activeSession = nil,
			usedSessionIds = { s1 = "false" },
		},
	},
	{
		label = "usedSessionIds_empty_string_key",
		value = {
			unlockedFloor = 1,
			activeSession = nil,
			usedSessionIds = { [""] = true },
		},
	},
	{
		label = "usedSessionIds_whitespace_string_key",
		value = {
			unlockedFloor = 1,
			activeSession = nil,
			usedSessionIds = { ["   "] = true },
		},
	},
	{
		label = "usedSessionIds_inactive_false_value",
		value = {
			unlockedFloor = 1,
			activeSession = nil,
			usedSessionIds = { old_unused = false },
		},
	},
	{
		label = "activeSession_whitespace_checkpointIds",
		value = {
			unlockedFloor = 1,
			activeSession = {
				sessionId = "s_ws_cp",
				playerId = "p1",
				characterId = "c1",
				worldId = "w1",
				fromFloor = 1,
				targetFloor = 2,
				checkpointIds = { "   " },
				lastTick = 10,
				nextCheckpointIndex = 1,
				completed = false,
			},
			usedSessionIds = { s_ws_cp = true },
		},
	},
	{
		label = "activeSession_sparse_checkpointIds",
		value = {
			unlockedFloor = 1,
			activeSession = {
				sessionId = "s_sparse_cp",
				playerId = "p1",
				characterId = "c1",
				worldId = "w1",
				fromFloor = 1,
				targetFloor = 2,
				checkpointIds = { [1] = "cp1", [3] = "cp3" },
				lastTick = 10,
				nextCheckpointIndex = 1,
				completed = false,
			},
			usedSessionIds = { s_sparse_cp = true },
		},
	},
	{
		label = "activeSession_extra_key_checkpointIds",
		value = {
			unlockedFloor = 1,
			activeSession = {
				sessionId = "s_extrakey_cp",
				playerId = "p1",
				characterId = "c1",
				worldId = "w1",
				fromFloor = 1,
				targetFloor = 2,
				checkpointIds = { [1] = "cp1", extra = "bad" },
				lastTick = 10,
				nextCheckpointIndex = 1,
				completed = false,
			},
			usedSessionIds = { s_extrakey_cp = true },
		},
	},
	{
		label = "activeSession_missing_usedSessionId",
		value = {
			unlockedFloor = 1,
			activeSession = {
				sessionId = "s_missing_used",
				playerId = "p1",
				characterId = "c1",
				worldId = "w1",
				fromFloor = 1,
				targetFloor = 2,
				checkpointIds = { "cp1" },
				lastTick = 10,
				nextCheckpointIndex = 1,
				completed = false,
			},
			usedSessionIds = {},
		},
	},
	{
		label = "activeSession_false_usedSessionId",
		value = {
			unlockedFloor = 1,
			activeSession = {
				sessionId = "s_false_used",
				playerId = "p1",
				characterId = "c1",
				worldId = "w1",
				fromFloor = 1,
				targetFloor = 2,
				checkpointIds = { "cp1" },
				lastTick = 10,
				nextCheckpointIndex = 1,
				completed = false,
			},
			usedSessionIds = { s_false_used = false },
		},
	},
	{
		label = "activeSession_nextCheckpointIndex_zero",
		value = {
			unlockedFloor = 1,
			activeSession = {
				sessionId = "s_idx_zero",
				playerId = "p1",
				characterId = "c1",
				worldId = "w1",
				fromFloor = 1,
				targetFloor = 2,
				checkpointIds = { "cp1" },
				lastTick = 10,
				nextCheckpointIndex = 0,
				completed = false,
			},
			usedSessionIds = { s_idx_zero = true },
		},
	},
	{
		label = "activeSession_nextCheckpointIndex_fractional",
		value = {
			unlockedFloor = 1,
			activeSession = {
				sessionId = "s_idx_frac",
				playerId = "p1",
				characterId = "c1",
				worldId = "w1",
				fromFloor = 1,
				targetFloor = 2,
				checkpointIds = { "cp1" },
				lastTick = 10,
				nextCheckpointIndex = 1.5,
				completed = false,
			},
			usedSessionIds = { s_idx_frac = true },
		},
	},
	{
		label = "activeSession_fromFloor_5_targetFloor_6",
		value = {
			unlockedFloor = 5,
			activeSession = {
				sessionId = "s_floor_6",
				playerId = "p1",
				characterId = "c1",
				worldId = "w1",
				fromFloor = 5,
				targetFloor = 6,
				checkpointIds = { "cp1" },
				lastTick = 10,
				nextCheckpointIndex = 1,
				completed = false,
			},
			usedSessionIds = { s_floor_6 = true },
		},
	},
	{
		label = "metatable_state",
		value = setmetatable({ unlockedFloor = 1, activeSession = nil, usedSessionIds = {} }, {}),
	},
	{
		label = "metatable_usedSessionIds",
		value = {
			unlockedFloor = 1,
			activeSession = nil,
			usedSessionIds = setmetatable({}, {}),
		},
	},
	{
		label = "metatable_activeSession",
		value = {
			unlockedFloor = 1,
			activeSession = setmetatable({
				sessionId = "s_meta_sess",
				playerId = "p1",
				characterId = "c1",
				worldId = "w1",
				fromFloor = 1,
				targetFloor = 2,
				checkpointIds = { "cp1" },
				lastTick = 10,
				nextCheckpointIndex = 1,
				completed = false,
			}, {}),
			usedSessionIds = { s_meta_sess = true },
		},
	},
	{
		label = "metatable_checkpointIds",
		value = {
			unlockedFloor = 1,
			activeSession = {
				sessionId = "s_meta_cp",
				playerId = "p1",
				characterId = "c1",
				worldId = "w1",
				fromFloor = 1,
				targetFloor = 2,
				checkpointIds = setmetatable({ "cp1" }, {}),
				lastTick = 10,
				nextCheckpointIndex = 1,
				completed = false,
			},
			usedSessionIds = { s_meta_cp = true },
		},
	},
	{
		label = "activeSession_completed_non_boolean",
		value = {
			unlockedFloor = 1,
			activeSession = {
				sessionId = "s_comp_nonbool",
				playerId = "p1",
				characterId = "c1",
				worldId = "w1",
				fromFloor = 1,
				targetFloor = 2,
				checkpointIds = { "cp1" },
				lastTick = 10,
				nextCheckpointIndex = 1,
				completed = "true",
			},
			usedSessionIds = { s_comp_nonbool = true },
		},
	},
	{
		label = "activeSession_lastTick_negative",
		value = {
			unlockedFloor = 1,
			activeSession = {
				sessionId = "s_tick_neg",
				playerId = "p1",
				characterId = "c1",
				worldId = "w1",
				fromFloor = 1,
				targetFloor = 2,
				checkpointIds = { "cp1" },
				lastTick = -1,
				nextCheckpointIndex = 1,
				completed = false,
			},
			usedSessionIds = { s_tick_neg = true },
		},
	},
	{
		label = "activeSession_lastTick_nan",
		value = {
			unlockedFloor = 1,
			activeSession = {
				sessionId = "s_tick_nan",
				playerId = "p1",
				characterId = "c1",
				worldId = "w1",
				fromFloor = 1,
				targetFloor = 2,
				checkpointIds = { "cp1" },
				lastTick = 0 / 0,
				nextCheckpointIndex = 1,
				completed = false,
			},
			usedSessionIds = { s_tick_nan = true },
		},
	},
	{
		label = "activeSession_lastTick_string",
		value = {
			unlockedFloor = 1,
			activeSession = {
				sessionId = "s_tick_str",
				playerId = "p1",
				characterId = "c1",
				worldId = "w1",
				fromFloor = 1,
				targetFloor = 2,
				checkpointIds = { "cp1" },
				lastTick = "10",
				nextCheckpointIndex = 1,
				completed = false,
			},
			usedSessionIds = { s_tick_str = true },
		},
	},
	{
		label = "activeSession_lastTick_max_safe_int_plus_1",
		value = {
			unlockedFloor = 1,
			activeSession = {
				sessionId = "s_tick_maxp1",
				playerId = "p1",
				characterId = "c1",
				worldId = "w1",
				fromFloor = 1,
				targetFloor = 2,
				checkpointIds = { "cp1" },
				lastTick = 9007199254740992,
				nextCheckpointIndex = 1,
				completed = false,
			},
			usedSessionIds = { s_tick_maxp1 = true },
		},
	},
	{
		label = "activeSession_lastTick_max_safe_int",
		value = {
			unlockedFloor = 1,
			activeSession = {
				sessionId = "s_tick_max",
				playerId = "p1",
				characterId = "c1",
				worldId = "w1",
				fromFloor = 1,
				targetFloor = 2,
				checkpointIds = { "cp1" },
				lastTick = 9007199254740991,
				nextCheckpointIndex = 1,
				completed = false,
			},
			usedSessionIds = { s_tick_max = true },
		},
	},
	{
		label = "activeSession_with_lastCancelReason",
		value = {
			unlockedFloor = 1,
			activeSession = {
				sessionId = "s_with_cancel",
				playerId = "p1",
				characterId = "c1",
				worldId = "w1",
				fromFloor = 1,
				targetFloor = 2,
				checkpointIds = { "cp1" },
				lastTick = 10,
				nextCheckpointIndex = 1,
				completed = false,
			},
			usedSessionIds = { s_with_cancel = true },
			lastCancelReason = "prior_cancel",
		},
	},
}

local badStatesCount = 0
for _, entry in ipairs(badStates) do
	badStatesCount += 1
	local st: unknown = entry.value
	local label = entry.label
	local bOk, bErr = FloorTrialProgress.beginSession(st, {})
	expectFailReason(bOk, bErr, "invalid_state", "beginSession " .. label)

	local cOk, cErr = FloorTrialProgress.recordCheckpoint(st, {})
	expectFailReason(cOk, cErr, "invalid_state", "recordCheckpoint " .. label)

	local fOk, fErr = FloorTrialProgress.finishTrial(st, {})
	expectFailReason(fOk, fErr, "invalid_state", "finishTrial " .. label)

	check(FloorTrialProgress.getUnlockedFloor(st) == 1, "getUnlockedFloor fallback " .. label)
	check(FloorTrialProgress.canAccessFloor(st, 1) == false, "canAccessFloor false " .. label)

	local cap, capErr = FloorTrialProgress.getEffectiveCloneCap(st, 1, 1)
	check(cap == 0 and capErr == "invalid_state", "getEffectiveCloneCap invalid_state " .. label)

	local xOk, xErr = FloorTrialProgress.cancelSession(st, "x")
	expectFailReason(xOk, xErr, "invalid_state", "cancelSession " .. label)

	local rOk, rErr = FloorTrialProgress.reconcileIdentity(st, "p", "c", "w")
	expectFailReason(rOk, rErr, "invalid_state", "reconcileIdentity " .. label)

	check(FloorTrialProgress.getActiveSessionSnapshot(st) == nil, "getActiveSessionSnapshot nil " .. label)
	check(FloorTrialProgress.getLastCancelReason(st) == nil, "getLastCancelReason nil " .. label)
end
check(badStatesCount == #badStates and badStatesCount >= 35, "all " .. tostring(#badStates) .. " badStates cases executed")

-- Non-table req arguments on valid state
local reqState = FloorTrialProgress.newState(1)
local badReqs: { { label: string, value: unknown } } = {
	{ label = "nil", value = nil },
	{ label = "string", value = "bad" },
	{ label = "number", value = 123 },
	{ label = "bool", value = true },
	{ label = "metatable", value = setmetatable({}, {}) },
}
local badReqCount = 0
for _, entry in ipairs(badReqs) do
	badReqCount += 1
	local bOk, bErr = FloorTrialProgress.beginSession(reqState, entry.value)
	expectFailReason(bOk, bErr, "invalid_request", "beginSession non-table req: " .. entry.label)

	local cOk, cErr = FloorTrialProgress.recordCheckpoint(reqState, entry.value)
	expectFailReason(cOk, cErr, "invalid_request", "recordCheckpoint non-table req: " .. entry.label)

	local fOk, fErr = FloorTrialProgress.finishTrial(reqState, entry.value)
	expectFailReason(fOk, fErr, "invalid_request", "finishTrial non-table req: " .. entry.label)
end
check(badReqCount == 5, "all 5 badReq cases executed")

-- 13. String length and checkpoint count caps: exact-limit PASS & overlong rejections
local maxIdLen = FloorTrialProgress.MAX_ID_LEN
local maxReasonLen = FloorTrialProgress.MAX_REASON_LEN
local maxCheckpoints = FloorTrialProgress.MAX_CHECKPOINTS

local exactSessionId = string.rep("s", maxIdLen)
local exactPlayerId = string.rep("p", maxIdLen)
local exactCharId = string.rep("c", maxIdLen)
local exactWorldId = string.rep("w", maxIdLen)
local exactCpId = string.rep("k", maxIdLen)
local exactReason = string.rep("r", maxReasonLen)

local overSessionId = string.rep("s", maxIdLen + 1)
local overPlayerId = string.rep("p", maxIdLen + 1)
local overCharId = string.rep("c", maxIdLen + 1)
local overWorldId = string.rep("w", maxIdLen + 1)
local overCpId = string.rep("k", maxIdLen + 1)
local overReason = string.rep("r", maxReasonLen + 1)

local exactRoute: { string } = {}
for i = 1, maxCheckpoints do
	exactRoute[i] = "cp_" .. i
end
local overRoute: { string } = {}
for i = 1, maxCheckpoints + 1 do
	overRoute[i] = "cp_" .. i
end

-- 13a. beginSession overlong rejections
local capState = FloorTrialProgress.newState(1)
local overBeginCases: { { label: string, overrides: { [string]: unknown }, expected: string } } = {
	{ label = "overlong_sessionId", overrides = { sessionId = overSessionId }, expected = "session_id_too_long" },
	{ label = "overlong_playerId", overrides = { playerId = overPlayerId }, expected = "player_id_too_long" },
	{ label = "overlong_characterId", overrides = { characterId = overCharId }, expected = "character_id_too_long" },
	{ label = "overlong_worldId", overrides = { worldId = overWorldId }, expected = "world_id_too_long" },
	{ label = "overlong_checkpointId", overrides = { checkpointIds = { overCpId } }, expected = "checkpoint_id_too_long" },
	{ label = "over_max_checkpoints", overrides = { checkpointIds = overRoute }, expected = "too_many_checkpoints" },
}
local overBeginCount = 0
for _, entry in ipairs(overBeginCases) do
	overBeginCount += 1
	local req: { [string]: unknown } = {
		sessionId = "cap_" .. entry.label,
		playerId = "p1",
		characterId = "c1",
		worldId = "w1",
		fromFloor = 1,
		targetFloor = 2,
		startTick = 10,
		checkpointIds = { "cp1" },
	}
	for k, v in pairs(entry.overrides) do
		req[k] = v
	end
	local bOk, bErr = FloorTrialProgress.beginSession(capState, req)
	expectFailReason(bOk, bErr, entry.expected, "beginSession " .. entry.label)
end
check(overBeginCount == 6, "all 6 overBeginCases executed")
check(FloorTrialProgress.getActiveSessionSnapshot(capState) == nil, "rejected overlong beginSession left no activeSession")

-- 13b. Exact-limit PASS cases for IDs (MAX_ID_LEN), checkpointId (MAX_ID_LEN), and reason (MAX_REASON_LEN)
local exactIdState = FloorTrialProgress.newState(1)
local exBeginOk, exBeginErr = FloorTrialProgress.beginSession(exactIdState, {
	sessionId = exactSessionId,
	playerId = exactPlayerId,
	characterId = exactCharId,
	worldId = exactWorldId,
	fromFloor = 1,
	targetFloor = 2,
	startTick = 10,
	checkpointIds = { exactCpId },
})
check(exBeginOk == true and exBeginErr == nil, "beginSession accepts exact MAX_ID_LEN IDs and checkpointId")

local exRecOk, exRecErr = FloorTrialProgress.reconcileIdentity(exactIdState, exactPlayerId, exactCharId, exactWorldId)
check(exRecOk == false and exRecErr == nil, "reconcileIdentity accepts exact MAX_ID_LEN matching identity")

-- Overlong rejections on recordCheckpoint
local overCpCases: { { label: string, overrides: { [string]: unknown }, expected: string } } = {
	{ label = "overlong_sessionId", overrides = { sessionId = overSessionId }, expected = "session_id_too_long" },
	{ label = "overlong_playerId", overrides = { playerId = overPlayerId }, expected = "player_id_too_long" },
	{ label = "overlong_characterId", overrides = { characterId = overCharId }, expected = "character_id_too_long" },
	{ label = "overlong_worldId", overrides = { worldId = overWorldId }, expected = "world_id_too_long" },
	{ label = "overlong_checkpointId", overrides = { checkpointId = overCpId }, expected = "checkpoint_id_too_long" },
}
local overCpCount = 0
for _, entry in ipairs(overCpCases) do
	overCpCount += 1
	local req: { [string]: unknown } = {
		sessionId = exactSessionId,
		playerId = exactPlayerId,
		characterId = exactCharId,
		worldId = exactWorldId,
		checkpointId = exactCpId,
		tick = 11,
		grounded = true,
		routeSupported = true,
	}
	for k, v in pairs(entry.overrides) do
		req[k] = v
	end
	local cOk, cErr = FloorTrialProgress.recordCheckpoint(exactIdState, req)
	expectFailReason(cOk, cErr, entry.expected, "recordCheckpoint " .. entry.label)
end
check(overCpCount == 5, "all 5 overCpCases executed")

-- Overlong rejections on reconcileIdentity (must preserve active session)
local overRecCases: { { label: string, pid: unknown, cid: unknown, wid: unknown, expected: string } } = {
	{ label = "overlong_playerId", pid = overPlayerId, cid = exactCharId, wid = exactWorldId, expected = "player_id_too_long" },
	{ label = "overlong_characterId", pid = exactPlayerId, cid = overCharId, wid = exactWorldId, expected = "character_id_too_long" },
	{ label = "overlong_worldId", pid = exactPlayerId, cid = exactCharId, wid = overWorldId, expected = "world_id_too_long" },
}
local overRecCount = 0
for _, entry in ipairs(overRecCases) do
	overRecCount += 1
	local rOk, rErr = FloorTrialProgress.reconcileIdentity(exactIdState, entry.pid, entry.cid, entry.wid)
	expectFailReason(rOk, rErr, entry.expected, "reconcileIdentity " .. entry.label)
	check(FloorTrialProgress.getActiveSessionSnapshot(exactIdState) ~= nil, "activeSession preserved after " .. entry.label)
end
check(overRecCount == 3, "all 3 overRecCases executed")

-- Exact-limit recordCheckpoint succeeds
local exCpOk, exCpErr = FloorTrialProgress.recordCheckpoint(exactIdState, {
	sessionId = exactSessionId,
	playerId = exactPlayerId,
	characterId = exactCharId,
	worldId = exactWorldId,
	checkpointId = exactCpId,
	tick = 11,
	grounded = true,
	routeSupported = true,
})
check(exCpOk == true and exCpErr == nil, "recordCheckpoint accepts exact MAX_ID_LEN IDs and checkpointId")

-- Overlong rejections on finishTrial (must preserve active session and unlockedFloor)
local overFinCases: { { label: string, overrides: { [string]: unknown }, expected: string } } = {
	{ label = "overlong_sessionId", overrides = { sessionId = overSessionId }, expected = "session_id_too_long" },
	{ label = "overlong_playerId", overrides = { playerId = overPlayerId }, expected = "player_id_too_long" },
	{ label = "overlong_characterId", overrides = { characterId = overCharId }, expected = "character_id_too_long" },
	{ label = "overlong_worldId", overrides = { worldId = overWorldId }, expected = "world_id_too_long" },
}
local overFinCount = 0
for _, entry in ipairs(overFinCases) do
	overFinCount += 1
	local req: { [string]: unknown } = {
		sessionId = exactSessionId,
		playerId = exactPlayerId,
		characterId = exactCharId,
		worldId = exactWorldId,
		landedFloor = 2,
		tick = 12,
		grounded = true,
		routeSupported = true,
	}
	for k, v in pairs(entry.overrides) do
		req[k] = v
	end
	local fOk, fErr = FloorTrialProgress.finishTrial(exactIdState, req)
	expectFailReason(fOk, fErr, entry.expected, "finishTrial " .. entry.label)
	check(FloorTrialProgress.getActiveSessionSnapshot(exactIdState) ~= nil, "activeSession preserved after finishTrial " .. entry.label)
	check(FloorTrialProgress.getUnlockedFloor(exactIdState) == 1, "unlockedFloor unchanged after finishTrial " .. entry.label)
end
check(overFinCount == 4, "all 4 overFinCases executed")

-- Overlong cancel reason rejected without cancelling, exact MAX_REASON_LEN succeeds
local overCancelOk, overCancelErr = FloorTrialProgress.cancelSession(exactIdState, overReason)
expectFailReason(overCancelOk, overCancelErr, "cancel_reason_too_long", "cancelSession rejects overlong reason")
check(FloorTrialProgress.getActiveSessionSnapshot(exactIdState) ~= nil, "activeSession preserved after overlong cancel reason")
check(FloorTrialProgress.getLastCancelReason(exactIdState) == nil, "lastCancelReason unchanged after overlong cancel reason")

local exCancelOk, exCancelErr = FloorTrialProgress.cancelSession(exactIdState, exactReason)
check(exCancelOk == true and exCancelErr == nil, "cancelSession accepts exact MAX_REASON_LEN reason")
check(FloorTrialProgress.getLastCancelReason(exactIdState) == exactReason, "lastCancelReason stores exact MAX_REASON_LEN reason")

-- Exact-limit MAX_ID_LEN positive finishTrial succeeds
local exactFinState = FloorTrialProgress.newState(1)
local exFinBeginOk, exFinBeginErr = FloorTrialProgress.beginSession(exactFinState, {
	sessionId = exactSessionId,
	playerId = exactPlayerId,
	characterId = exactCharId,
	worldId = exactWorldId,
	fromFloor = 1,
	targetFloor = 2,
	startTick = 10,
	checkpointIds = { exactCpId },
})
check(exFinBeginOk == true and exFinBeginErr == nil, "exactFinState beginSession accepts exact MAX_ID_LEN IDs")
local exFinCpOk, exFinCpErr = FloorTrialProgress.recordCheckpoint(exactFinState, {
	sessionId = exactSessionId,
	playerId = exactPlayerId,
	characterId = exactCharId,
	worldId = exactWorldId,
	checkpointId = exactCpId,
	tick = 11,
	grounded = true,
	routeSupported = true,
})
check(exFinCpOk == true and exFinCpErr == nil, "exactFinState recordCheckpoint accepts exact MAX_ID_LEN IDs")
local exFinOk, exFinErr = FloorTrialProgress.finishTrial(exactFinState, {
	sessionId = exactSessionId,
	playerId = exactPlayerId,
	characterId = exactCharId,
	worldId = exactWorldId,
	landedFloor = 2,
	tick = 12,
	grounded = true,
	routeSupported = true,
})
check(exFinOk == true and exFinErr == nil, "finishTrial accepts exact MAX_ID_LEN IDs")
check(FloorTrialProgress.getUnlockedFloor(exactFinState) == 2, "unlockedFloor advanced after exact MAX_ID_LEN finishTrial")
check(FloorTrialProgress.getActiveSessionSnapshot(exactFinState) == nil, "activeSession cleared after exact MAX_ID_LEN finishTrial")

-- Positive finishTrial at tick == MAX_SAFE_INT succeeds
local maxSafeInt = 9007199254740991
local maxTickFinState = FloorTrialProgress.newState(1)
local mtBeginOk, mtBeginErr = FloorTrialProgress.beginSession(maxTickFinState, {
	sessionId = "max_tick_finish",
	playerId = "p1",
	characterId = "c1",
	worldId = "w1",
	fromFloor = 1,
	targetFloor = 2,
	startTick = maxSafeInt - 2,
	checkpointIds = { "cp1" },
})
check(mtBeginOk == true and mtBeginErr == nil, "maxTickFinState beginSession at MAX_SAFE_INT - 2")
local mtCpOk, mtCpErr = FloorTrialProgress.recordCheckpoint(maxTickFinState, {
	sessionId = "max_tick_finish",
	playerId = "p1",
	characterId = "c1",
	worldId = "w1",
	checkpointId = "cp1",
	tick = maxSafeInt - 1,
	grounded = true,
	routeSupported = true,
})
check(mtCpOk == true and mtCpErr == nil, "maxTickFinState recordCheckpoint at MAX_SAFE_INT - 1")
local mtFinOk, mtFinErr = FloorTrialProgress.finishTrial(maxTickFinState, {
	sessionId = "max_tick_finish",
	playerId = "p1",
	characterId = "c1",
	worldId = "w1",
	landedFloor = 2,
	tick = maxSafeInt,
	grounded = true,
	routeSupported = true,
})
check(mtFinOk == true and mtFinErr == nil, "finishTrial accepts tick == MAX_SAFE_INT")
check(FloorTrialProgress.getUnlockedFloor(maxTickFinState) == 2, "unlockedFloor advanced after tick == MAX_SAFE_INT finishTrial")
check(FloorTrialProgress.getActiveSessionSnapshot(maxTickFinState) == nil, "activeSession cleared after tick == MAX_SAFE_INT finishTrial")

-- Length-vs-whitespace precedence regression tests (length error MUST win over invalid/whitespace error)
local overWsId = string.rep(" ", maxIdLen + 1)
local overWsReason = string.rep(" ", maxReasonLen + 1)
local wsPrecState = FloorTrialProgress.newState(1)
local overWsBeginCases: { { label: string, overrides: { [string]: unknown }, expected: string } } = {
	{ label = "sessionId", overrides = { sessionId = overWsId }, expected = "session_id_too_long" },
	{ label = "playerId", overrides = { playerId = overWsId }, expected = "player_id_too_long" },
	{ label = "characterId", overrides = { characterId = overWsId }, expected = "character_id_too_long" },
	{ label = "worldId", overrides = { worldId = overWsId }, expected = "world_id_too_long" },
	{ label = "checkpointId", overrides = { checkpointIds = { overWsId } }, expected = "checkpoint_id_too_long" },
}
for _, entry in ipairs(overWsBeginCases) do
	local req: { [string]: unknown } = {
		sessionId = "ws_prec_" .. entry.label,
		playerId = "p1",
		characterId = "c1",
		worldId = "w1",
		fromFloor = 1,
		targetFloor = 2,
		startTick = 10,
		checkpointIds = { "cp1" },
	}
	for k, v in pairs(entry.overrides) do
		req[k] = v
	end
	local bOk, bErr = FloorTrialProgress.beginSession(wsPrecState, req)
	expectFailReason(bOk, bErr, entry.expected, "beginSession overlong whitespace " .. entry.label .. " length precedes whitespace")
end

check(FloorTrialProgress.beginSession(wsPrecState, {
	sessionId = "ws_prec_active",
	playerId = "p1",
	characterId = "c1",
	worldId = "w1",
	fromFloor = 1,
	targetFloor = 2,
	startTick = 10,
	checkpointIds = { "cp1" },
}) == true, "wsPrecState beginSession active")

local overWsCpCases: { { label: string, overrides: { [string]: unknown }, expected: string } } = {
	{ label = "sessionId", overrides = { sessionId = overWsId }, expected = "session_id_too_long" },
	{ label = "playerId", overrides = { playerId = overWsId }, expected = "player_id_too_long" },
	{ label = "characterId", overrides = { characterId = overWsId }, expected = "character_id_too_long" },
	{ label = "worldId", overrides = { worldId = overWsId }, expected = "world_id_too_long" },
	{ label = "checkpointId", overrides = { checkpointId = overWsId }, expected = "checkpoint_id_too_long" },
}
for _, entry in ipairs(overWsCpCases) do
	local req: { [string]: unknown } = {
		sessionId = "ws_prec_active",
		playerId = "p1",
		characterId = "c1",
		worldId = "w1",
		checkpointId = "cp1",
		tick = 11,
		grounded = true,
		routeSupported = true,
	}
	for k, v in pairs(entry.overrides) do
		req[k] = v
	end
	local cOk, cErr = FloorTrialProgress.recordCheckpoint(wsPrecState, req)
	expectFailReason(cOk, cErr, entry.expected, "recordCheckpoint overlong whitespace " .. entry.label .. " length precedes mismatch")
end

local overWsFinCases: { { label: string, overrides: { [string]: unknown }, expected: string } } = {
	{ label = "sessionId", overrides = { sessionId = overWsId }, expected = "session_id_too_long" },
	{ label = "playerId", overrides = { playerId = overWsId }, expected = "player_id_too_long" },
	{ label = "characterId", overrides = { characterId = overWsId }, expected = "character_id_too_long" },
	{ label = "worldId", overrides = { worldId = overWsId }, expected = "world_id_too_long" },
}
for _, entry in ipairs(overWsFinCases) do
	local req: { [string]: unknown } = {
		sessionId = "ws_prec_active",
		playerId = "p1",
		characterId = "c1",
		worldId = "w1",
		landedFloor = 2,
		tick = 12,
		grounded = true,
		routeSupported = true,
	}
	for k, v in pairs(entry.overrides) do
		req[k] = v
	end
	local fOk, fErr = FloorTrialProgress.finishTrial(wsPrecState, req)
	expectFailReason(fOk, fErr, entry.expected, "finishTrial overlong whitespace " .. entry.label .. " length precedes mismatch")
end

local wsRecPOk, wsRecPErr = FloorTrialProgress.reconcileIdentity(wsPrecState, overWsId, "c1", "w1")
expectFailReason(wsRecPOk, wsRecPErr, "player_id_too_long", "reconcileIdentity overlong whitespace playerId length precedes mismatch")
local wsRecCOk, wsRecCErr = FloorTrialProgress.reconcileIdentity(wsPrecState, "p1", overWsId, "w1")
expectFailReason(wsRecCOk, wsRecCErr, "character_id_too_long", "reconcileIdentity overlong whitespace characterId length precedes mismatch")
local wsRecWOk, wsRecWErr = FloorTrialProgress.reconcileIdentity(wsPrecState, "p1", "c1", overWsId)
expectFailReason(wsRecWOk, wsRecWErr, "world_id_too_long", "reconcileIdentity overlong whitespace worldId length precedes mismatch")
check(FloorTrialProgress.getActiveSessionSnapshot(wsPrecState) ~= nil, "wsPrecState activeSession preserved after overlong whitespace reconcileIdentity")

local wsCancelOk, wsCancelErr = FloorTrialProgress.cancelSession(wsPrecState, overWsReason)
expectFailReason(wsCancelOk, wsCancelErr, "cancel_reason_too_long", "cancelSession overlong whitespace reason length precedes default fallback")
check(FloorTrialProgress.getActiveSessionSnapshot(wsPrecState) ~= nil, "wsPrecState activeSession preserved after overlong whitespace cancelSession")

-- 13c. Exact MAX_CHECKPOINTS route (64 checkpoints) begins, records all, and finishes cleanly
local maxCpState = FloorTrialProgress.newState(1)
local maxCpBeginOk, maxCpBeginErr = FloorTrialProgress.beginSession(maxCpState, {
	sessionId = "max_cp_route",
	playerId = "p1",
	characterId = "c1",
	worldId = "w1",
	fromFloor = 1,
	targetFloor = 2,
	startTick = 1,
	checkpointIds = exactRoute,
})
check(maxCpBeginOk == true and maxCpBeginErr == nil, "beginSession accepts exact MAX_CHECKPOINTS route")
local maxCpRecorded = 0
for i = 1, maxCheckpoints do
	maxCpRecorded += 1
	local ok, err = FloorTrialProgress.recordCheckpoint(maxCpState, {
		sessionId = "max_cp_route",
		playerId = "p1",
		characterId = "c1",
		worldId = "w1",
		checkpointId = exactRoute[i],
		tick = 1 + i,
		grounded = true,
		routeSupported = true,
	})
	check(ok == true and err == nil, "recordCheckpoint max route index " .. i)
end
check(maxCpRecorded == maxCheckpoints, "all " .. maxCheckpoints .. " checkpoints recorded")
local maxCpFinOk, maxCpFinErr = FloorTrialProgress.finishTrial(maxCpState, {
	sessionId = "max_cp_route",
	playerId = "p1",
	characterId = "c1",
	worldId = "w1",
	landedFloor = 2,
	tick = 1 + maxCheckpoints + 1,
	grounded = true,
	routeSupported = true,
})
check(maxCpFinOk == true and maxCpFinErr == nil, "finishTrial succeeds after exact MAX_CHECKPOINTS route")
check(FloorTrialProgress.getUnlockedFloor(maxCpState) == 2, "unlockedFloor advanced after exact MAX_CHECKPOINTS route")

-- 14. Overlong fields and extra unexpected table keys rejected by isValidState and all public functions
local strictTamperStates: { { label: string, value: unknown } } = {
	{
		label = "overlong_lastCancelReason",
		value = {
			unlockedFloor = 1,
			activeSession = nil,
			usedSessionIds = {},
			lastCancelReason = overReason,
		},
	},
	{
		label = "overlong_usedSessionIds_key",
		value = {
			unlockedFloor = 1,
			activeSession = nil,
			usedSessionIds = { [overSessionId] = true },
		},
	},
	{
		label = "overlong_activeSession_sessionId",
		value = {
			unlockedFloor = 1,
			activeSession = {
				sessionId = overSessionId,
				playerId = "p1",
				characterId = "c1",
				worldId = "w1",
				fromFloor = 1,
				targetFloor = 2,
				checkpointIds = { "cp1" },
				lastTick = 10,
				nextCheckpointIndex = 1,
				completed = false,
			},
			usedSessionIds = { [overSessionId] = true },
		},
	},
	{
		label = "overlong_activeSession_playerId",
		value = {
			unlockedFloor = 1,
			activeSession = {
				sessionId = "s_over_pid",
				playerId = overPlayerId,
				characterId = "c1",
				worldId = "w1",
				fromFloor = 1,
				targetFloor = 2,
				checkpointIds = { "cp1" },
				lastTick = 10,
				nextCheckpointIndex = 1,
				completed = false,
			},
			usedSessionIds = { s_over_pid = true },
		},
	},
	{
		label = "overlong_activeSession_characterId",
		value = {
			unlockedFloor = 1,
			activeSession = {
				sessionId = "s_over_cid",
				playerId = "p1",
				characterId = overCharId,
				worldId = "w1",
				fromFloor = 1,
				targetFloor = 2,
				checkpointIds = { "cp1" },
				lastTick = 10,
				nextCheckpointIndex = 1,
				completed = false,
			},
			usedSessionIds = { s_over_cid = true },
		},
	},
	{
		label = "overlong_activeSession_worldId",
		value = {
			unlockedFloor = 1,
			activeSession = {
				sessionId = "s_over_wid",
				playerId = "p1",
				characterId = "c1",
				worldId = overWorldId,
				fromFloor = 1,
				targetFloor = 2,
				checkpointIds = { "cp1" },
				lastTick = 10,
				nextCheckpointIndex = 1,
				completed = false,
			},
			usedSessionIds = { s_over_wid = true },
		},
	},
	{
		label = "overlong_activeSession_checkpointId",
		value = {
			unlockedFloor = 1,
			activeSession = {
				sessionId = "s_over_cpid",
				playerId = "p1",
				characterId = "c1",
				worldId = "w1",
				fromFloor = 1,
				targetFloor = 2,
				checkpointIds = { overCpId },
				lastTick = 10,
				nextCheckpointIndex = 1,
				completed = false,
			},
			usedSessionIds = { s_over_cpid = true },
		},
	},
	{
		label = "over_max_activeSession_checkpointIds",
		value = {
			unlockedFloor = 1,
			activeSession = {
				sessionId = "s_over_route",
				playerId = "p1",
				characterId = "c1",
				worldId = "w1",
				fromFloor = 1,
				targetFloor = 2,
				checkpointIds = overRoute,
				lastTick = 10,
				nextCheckpointIndex = 1,
				completed = false,
			},
			usedSessionIds = { s_over_route = true },
		},
	},
	{
		label = "extra_string_key_on_state",
		value = {
			unlockedFloor = 1,
			activeSession = nil,
			usedSessionIds = {},
			injected = true,
		},
	},
	{
		label = "extra_numeric_key_on_state",
		value = {
			unlockedFloor = 1,
			activeSession = nil,
			usedSessionIds = {},
			[1] = "injected",
		},
	},
	{
		label = "extra_string_key_on_activeSession",
		value = {
			unlockedFloor = 1,
			activeSession = {
				sessionId = "s_extra_sess",
				playerId = "p1",
				characterId = "c1",
				worldId = "w1",
				fromFloor = 1,
				targetFloor = 2,
				checkpointIds = { "cp1" },
				lastTick = 10,
				nextCheckpointIndex = 1,
				completed = false,
				injected = true,
			},
			usedSessionIds = { s_extra_sess = true },
		},
	},
	{
		label = "extra_numeric_key_on_activeSession",
		value = {
			unlockedFloor = 1,
			activeSession = {
				sessionId = "s_extra_num_sess",
				playerId = "p1",
				characterId = "c1",
				worldId = "w1",
				fromFloor = 1,
				targetFloor = 2,
				checkpointIds = { "cp1" },
				lastTick = 10,
				nextCheckpointIndex = 1,
				completed = false,
				[1] = "injected",
			},
			usedSessionIds = { s_extra_num_sess = true },
		},
	},
}

local strictTamperCount = 0
for _, entry in ipairs(strictTamperStates) do
	strictTamperCount += 1
	local st: unknown = entry.value
	local label = entry.label
	local bOk, bErr = FloorTrialProgress.beginSession(st, {})
	expectFailReason(bOk, bErr, "invalid_state", "beginSession " .. label)

	local cOk, cErr = FloorTrialProgress.recordCheckpoint(st, {})
	expectFailReason(cOk, cErr, "invalid_state", "recordCheckpoint " .. label)

	local fOk, fErr = FloorTrialProgress.finishTrial(st, {})
	expectFailReason(fOk, fErr, "invalid_state", "finishTrial " .. label)

	local xOk, xErr = FloorTrialProgress.cancelSession(st, "x")
	expectFailReason(xOk, xErr, "invalid_state", "cancelSession " .. label)

	local rOk, rErr = FloorTrialProgress.reconcileIdentity(st, "p", "c", "w")
	expectFailReason(rOk, rErr, "invalid_state", "reconcileIdentity " .. label)

	check(FloorTrialProgress.getUnlockedFloor(st) == 1, "getUnlockedFloor fallback " .. label)
	check(FloorTrialProgress.canAccessFloor(st, 1) == false, "canAccessFloor false " .. label)
	check(FloorTrialProgress.getActiveSessionSnapshot(st) == nil, "getActiveSessionSnapshot nil " .. label)
	check(FloorTrialProgress.getLastCancelReason(st) == nil, "getLastCancelReason nil " .. label)

	local cap, capErr = FloorTrialProgress.getEffectiveCloneCap(st, 1, 1)
	check(cap == 0 and capErr == "invalid_state", "getEffectiveCloneCap invalid_state " .. label)
end
check(strictTamperCount == 12, "all 12 strictTamperStates cases executed")

print(string.format("FLOOR_TRIAL_PROGRESS_QA PASS: %d assertions (authority contract only, not Roblox physics)", passed))
return true
