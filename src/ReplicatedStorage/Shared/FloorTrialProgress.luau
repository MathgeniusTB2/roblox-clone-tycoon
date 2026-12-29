--!strict
-- Pure strict server-authority progression logic for the floor trial system.
--
-- Scope: Defines and validates the floor unlock / trial session state machine
-- only. The final trial is a physical vertical ascent to the next larger deck
-- (not a portal, elevator, automatic inter-floor jump pad, or separate room).
-- Runtime geometry, movement, physics proof, and server replication wiring live
-- elsewhere; this module performs zero client trust and has zero Roblox-global
-- dependencies so it runs identically in Roblox and Lune.

local MIN_FLOOR = 1
local MAX_FLOOR = 5
local MAX_SAFE_INT = 9007199254740991 -- 2^53 - 1 (IEEE 754 exact integer ceiling)
local MAX_ID_LEN = 128 -- UTF-8 byte length
local MAX_REASON_LEN = 256 -- UTF-8 byte length
local MAX_CHECKPOINTS = 64

local ALLOWED_STATE_KEYS: { [string]: boolean } = {
	unlockedFloor = true,
	activeSession = true,
	usedSessionIds = true,
	lastCancelReason = true,
}

local ALLOWED_SESSION_KEYS: { [string]: boolean } = {
	sessionId = true,
	playerId = true,
	characterId = true,
	worldId = true,
	fromFloor = true,
	targetFloor = true,
	checkpointIds = true,
	lastTick = true,
	nextCheckpointIndex = true,
	completed = true,
}

export type ActiveSession = {
	sessionId: string,
	playerId: string,
	characterId: string,
	worldId: string,
	fromFloor: number,
	targetFloor: number,
	checkpointIds: { string },
	lastTick: number,
	nextCheckpointIndex: number,
	completed: boolean,
}

export type State = {
	unlockedFloor: number,
	activeSession: ActiveSession?,
	-- Note: grows with each unique sessionId and is scanned on each call (O(N) tamper resistance on plain serializable state).
	usedSessionIds: { [string]: boolean },
	lastCancelReason: string?,
}

export type BeginRequest = {
	sessionId: unknown,
	playerId: unknown,
	characterId: unknown,
	worldId: unknown,
	fromFloor: unknown,
	targetFloor: unknown,
	startTick: unknown,
	checkpointIds: unknown,
}

export type CheckpointRequest = {
	sessionId: unknown,
	playerId: unknown,
	characterId: unknown,
	worldId: unknown,
	checkpointId: unknown,
	tick: unknown,
	grounded: unknown,
	routeSupported: unknown,
}

export type FinishRequest = {
	sessionId: unknown,
	playerId: unknown,
	characterId: unknown,
	worldId: unknown,
	landedFloor: unknown,
	tick: unknown,
	grounded: unknown,
	routeSupported: unknown,
}

export type SessionSnapshot = ActiveSession

local FloorTrialProgress = {}

FloorTrialProgress.MIN_FLOOR = MIN_FLOOR
FloorTrialProgress.MAX_FLOOR = MAX_FLOOR
FloorTrialProgress.MAX_ID_LEN = MAX_ID_LEN
FloorTrialProgress.MAX_REASON_LEN = MAX_REASON_LEN
FloorTrialProgress.MAX_CHECKPOINTS = MAX_CHECKPOINTS

local function isFiniteInt(value: unknown, minVal: number?, maxVal: number?): boolean
	if type(value) ~= "number" then
		return false
	end
	if value ~= value or value <= -math.huge or value >= math.huge then
		return false
	end
	if math.floor(value) ~= value then
		return false
	end
	if value < -MAX_SAFE_INT or value > MAX_SAFE_INT then
		return false
	end
	if minVal ~= nil and value < minVal then
		return false
	end
	if maxVal ~= nil and value > maxVal then
		return false
	end
	return true
end

local function isValidFloor(floor: unknown): boolean
	return isFiniteInt(floor, MIN_FLOOR, MAX_FLOOR)
end

local function isNonEmptyString(value: unknown, maxLen: number?): boolean
	if type(value) ~= "string" then
		return false
	end
	local len = #value
	if len == 0 then
		return false
	end
	if maxLen ~= nil and len > maxLen then
		return false
	end
	if string.match(value, "%S") == nil then
		return false
	end
	return true
end

local function isValidTick(tick: unknown): boolean
	if type(tick) ~= "number" then
		return false
	end
	if tick ~= tick or tick < 0 or tick > MAX_SAFE_INT then
		return false
	end
	return true
end

local function isPlainTable(value: unknown): boolean
	return type(value) == "table" and getmetatable(value :: { [unknown]: unknown }) == nil
end

local function hasOnlyAllowedKeys(tbl: { [unknown]: unknown }, allowed: { [string]: boolean }): boolean
	for k in pairs(tbl) do
		if type(k) ~= "string" or not allowed[k] then
			return false
		end
	end
	return true
end

-- Uniform ID/reason validation precedence: check UTF-8 byte length (#value > maxLen)
-- BEFORE content checks (whitespace scan or equality) so O(1) bounds reject
-- oversized inputs before O(n) pattern scanning across all validators.
local function validateIdLength(value: unknown, errCode: string): string?
	if type(value) == "string" and #value > MAX_ID_LEN then
		return errCode
	end
	return nil
end

local function validateRequiredId(value: unknown, tooLongErr: string, invalidErr: string): (string?, string?)
	if type(value) ~= "string" then
		return nil, invalidErr
	end
	if #value > MAX_ID_LEN then
		return nil, tooLongErr
	end
	if not isNonEmptyString(value) then
		return nil, invalidErr
	end
	return value, nil
end

local function validateCheckpointIds(raw: unknown): (boolean, number, string?)
	if not isPlainTable(raw) then
		return false, 0, "invalid_checkpoints"
	end

	local keyCount = 0
	local maxKey = 0
	local tbl = raw :: { [unknown]: unknown }
	for k in pairs(tbl) do
		if type(k) ~= "number" or not isFiniteInt(k, 1) then
			return false, 0, "invalid_checkpoint_keys"
		end
		keyCount += 1
		if k > maxKey then
			maxKey = k
		end
	end
	if keyCount == 0 then
		return false, 0, "empty_checkpoints"
	end
	if keyCount > MAX_CHECKPOINTS then
		return false, 0, "too_many_checkpoints"
	end
	if maxKey ~= keyCount then
		return false, 0, "sparse_checkpoints"
	end

	local seen: { [string]: boolean } = {}
	local arr = raw :: { unknown }
	for i = 1, maxKey do
		local id, idErr = validateRequiredId(arr[i], "checkpoint_id_too_long", "invalid_checkpoint_id")
		if id == nil then
			return false, 0, idErr
		end
		if seen[id] then
			return false, 0, "duplicate_checkpoint_id"
		end
		seen[id] = true
	end

	return true, maxKey, nil
end

local function isValidState(state: unknown): boolean
	if not isPlainTable(state) then
		return false
	end
	if not hasOnlyAllowedKeys(state :: { [unknown]: unknown }, ALLOWED_STATE_KEYS) then
		return false
	end
	local s = state :: State
	if not isValidFloor(s.unlockedFloor) then
		return false
	end
	if not isPlainTable(s.usedSessionIds) then
		return false
	end
	for k, v in pairs(s.usedSessionIds) do
		if not isNonEmptyString(k, MAX_ID_LEN) or v ~= true then
			return false
		end
	end
	if s.lastCancelReason ~= nil and not isNonEmptyString(s.lastCancelReason, MAX_REASON_LEN) then
		return false
	end
	local session = s.activeSession
	if session ~= nil then
		if s.lastCancelReason ~= nil then
			return false
		end
		if not isPlainTable(session) then
			return false
		end
		if not hasOnlyAllowedKeys((session :: unknown) :: { [unknown]: unknown }, ALLOWED_SESSION_KEYS) then
			return false
		end
		if not isNonEmptyString(session.sessionId, MAX_ID_LEN) then
			return false
		end
		if s.usedSessionIds[session.sessionId] ~= true then
			return false
		end
		if not isNonEmptyString(session.playerId, MAX_ID_LEN) then
			return false
		end
		if not isNonEmptyString(session.characterId, MAX_ID_LEN) then
			return false
		end
		if not isNonEmptyString(session.worldId, MAX_ID_LEN) then
			return false
		end
		if not isValidFloor(session.fromFloor) then
			return false
		end
		if not isValidFloor(session.targetFloor) then
			return false
		end
		if session.targetFloor ~= session.fromFloor + 1 then
			return false
		end
		local cpOk, cpCount = validateCheckpointIds(session.checkpointIds)
		if not cpOk then
			return false
		end
		if not isValidTick(session.lastTick) or session.lastTick >= MAX_SAFE_INT then
			return false
		end
		if not isFiniteInt(session.nextCheckpointIndex, 1, cpCount + 1) then
			return false
		end
		if type(session.completed) ~= "boolean" then
			return false
		end
	end
	return true
end

local function copyAndValidateCheckpoints(raw: unknown): ({ string }?, string?)
	local ok, count, err = validateCheckpointIds(raw)
	if not ok then
		return nil, err
	end
	local list = raw :: { string }
	local copied: { string } = table.create(count, "")
	for i = 1, count do
		copied[i] = list[i]
	end
	return copied, nil
end

local function matchesSessionIdentity(
	session: ActiveSession,
	playerId: unknown,
	characterId: unknown,
	worldId: unknown
): boolean
	return type(playerId) == "string"
		and playerId == session.playerId
		and type(characterId) == "string"
		and characterId == session.characterId
		and type(worldId) == "string"
		and worldId == session.worldId
end

local function validateIdentityMatch(
	session: ActiveSession,
	sessionId: unknown,
	playerId: unknown,
	characterId: unknown,
	worldId: unknown
): (boolean, string?)
	local lenErr = validateIdLength(sessionId, "session_id_too_long")
		or validateIdLength(playerId, "player_id_too_long")
		or validateIdLength(characterId, "character_id_too_long")
		or validateIdLength(worldId, "world_id_too_long")
	if lenErr ~= nil then
		return false, lenErr
	end
	if type(sessionId) ~= "string" or sessionId ~= session.sessionId then
		return false, "session_mismatch"
	end
	if not matchesSessionIdentity(session, playerId, characterId, worldId) then
		return false, "identity_mismatch"
	end
	return true, nil
end

FloorTrialProgress.isFiniteInt = isFiniteInt
FloorTrialProgress.isValidFloor = isValidFloor
FloorTrialProgress.isNonEmptyString = isNonEmptyString
FloorTrialProgress.isValidTick = isValidTick

function FloorTrialProgress.newState(initialUnlockedFloor: unknown): (State?, string?)
	local floor = MIN_FLOOR
	if initialUnlockedFloor ~= nil then
		if type(initialUnlockedFloor) ~= "number" or not isValidFloor(initialUnlockedFloor) then
			return nil, "invalid_initial_floor"
		end
		floor = initialUnlockedFloor
	end
	local state: State = {
		unlockedFloor = floor,
		activeSession = nil,
		usedSessionIds = {},
		lastCancelReason = nil,
	}
	return state, nil
end

function FloorTrialProgress.getUnlockedFloor(state: State): number
	if not isValidState(state) then
		return MIN_FLOOR
	end
	return state.unlockedFloor
end

function FloorTrialProgress.getLastCancelReason(state: State): string?
	if not isValidState(state) then
		return nil
	end
	return state.lastCancelReason
end

function FloorTrialProgress.canAccessFloor(state: State, floor: unknown): boolean
	if not isValidState(state) then
		return false
	end
	if type(floor) ~= "number" or not isValidFloor(floor) then
		return false
	end
	return floor <= state.unlockedFloor
end

function FloorTrialProgress.getEffectiveCloneCap(state: State, owned: unknown, archCap: unknown): (number, string?)
	if not isValidState(state) then
		return 0, "invalid_state"
	end
	if type(owned) ~= "number" or not isFiniteInt(owned, 0) then
		return 0, "invalid_owned_count"
	end
	if type(archCap) ~= "number" or not isFiniteInt(archCap, 0) then
		return 0, "invalid_arch_cap"
	end
	return math.min(owned, archCap, state.unlockedFloor), nil
end

function FloorTrialProgress.beginSession(state: State, req: BeginRequest): (boolean, string?)
	if not isValidState(state) then
		return false, "invalid_state"
	end
	if not isPlainTable(req) then
		return false, "invalid_request"
	end
	if state.activeSession ~= nil then
		if state.activeSession.completed then
			return false, "session_completed"
		end
		return false, "session_already_active"
	end
	if state.unlockedFloor >= MAX_FLOOR then
		return false, "max_floor_reached"
	end

	local sessionId, sessionIdErr = validateRequiredId(req.sessionId, "session_id_too_long", "invalid_session_id")
	if sessionId == nil then
		return false, sessionIdErr
	end
	if state.usedSessionIds[sessionId] then
		return false, "session_id_replayed"
	end

	local playerId, playerIdErr = validateRequiredId(req.playerId, "player_id_too_long", "invalid_player_id")
	if playerId == nil then
		return false, playerIdErr
	end
	local characterId, characterIdErr = validateRequiredId(req.characterId, "character_id_too_long", "invalid_character_id")
	if characterId == nil then
		return false, characterIdErr
	end
	local worldId, worldIdErr = validateRequiredId(req.worldId, "world_id_too_long", "invalid_world_id")
	if worldId == nil then
		return false, worldIdErr
	end

	local fromFloor = req.fromFloor
	if type(fromFloor) ~= "number" or not isValidFloor(fromFloor) or fromFloor ~= state.unlockedFloor then
		return false, "invalid_from_floor"
	end
	local targetFloor = req.targetFloor
	if type(targetFloor) ~= "number" or not isValidFloor(targetFloor) or targetFloor ~= state.unlockedFloor + 1 then
		return false, "invalid_target_floor"
	end

	local startTick = req.startTick
	if type(startTick) ~= "number" or not isValidTick(startTick) or startTick >= MAX_SAFE_INT then
		return false, "invalid_start_tick"
	end

	local copiedCheckpoints, cpErr = copyAndValidateCheckpoints(req.checkpointIds)
	if copiedCheckpoints == nil then
		return false, cpErr
	end

	state.usedSessionIds[sessionId] = true
	state.lastCancelReason = nil
	state.activeSession = {
		sessionId = sessionId,
		playerId = playerId,
		characterId = characterId,
		worldId = worldId,
		fromFloor = fromFloor,
		targetFloor = targetFloor,
		checkpointIds = copiedCheckpoints,
		lastTick = startTick,
		nextCheckpointIndex = 1,
		completed = false,
	}
	return true, nil
end

function FloorTrialProgress.recordCheckpoint(state: State, req: CheckpointRequest): (boolean, string?)
	if not isValidState(state) then
		return false, "invalid_state"
	end
	if not isPlainTable(req) then
		return false, "invalid_request"
	end
	local session = state.activeSession
	if session == nil then
		return false, "no_active_session"
	end
	if session.completed then
		return false, "session_completed"
	end

	local idOk, idErr = validateIdentityMatch(session, req.sessionId, req.playerId, req.characterId, req.worldId)
	if not idOk then
		return false, idErr
	end

	if state.unlockedFloor ~= session.fromFloor then
		return false, "state_tier_drift"
	end

	local tick = req.tick
	if type(tick) ~= "number" or not isValidTick(tick) or tick <= session.lastTick or tick >= MAX_SAFE_INT then
		return false, "invalid_tick"
	end

	local expectedId = session.checkpointIds[session.nextCheckpointIndex]
	if expectedId == nil then
		return false, "route_already_complete"
	end
	local cpLenErr = validateIdLength(req.checkpointId, "checkpoint_id_too_long")
	if cpLenErr ~= nil then
		return false, cpLenErr
	end
	local checkpointId = req.checkpointId
	if type(checkpointId) ~= "string" or checkpointId ~= expectedId then
		return false, "unexpected_checkpoint"
	end

	if type(req.grounded) ~= "boolean" or req.grounded ~= true then
		return false, "not_grounded"
	end
	if type(req.routeSupported) ~= "boolean" or req.routeSupported ~= true then
		return false, "route_not_supported"
	end

	session.lastTick = tick
	session.nextCheckpointIndex += 1
	return true, nil
end

function FloorTrialProgress.finishTrial(state: State, req: FinishRequest): (boolean, string?)
	if not isValidState(state) then
		return false, "invalid_state"
	end
	if not isPlainTable(req) then
		return false, "invalid_request"
	end
	local session = state.activeSession
	if session == nil then
		return false, "no_active_session"
	end
	if session.completed then
		return false, "session_completed"
	end

	local idOk, idErr = validateIdentityMatch(session, req.sessionId, req.playerId, req.characterId, req.worldId)
	if not idOk then
		return false, idErr
	end

	if state.unlockedFloor ~= session.fromFloor then
		return false, "state_tier_drift"
	end

	local tick = req.tick
	if type(tick) ~= "number" or not isValidTick(tick) or tick <= session.lastTick then
		return false, "invalid_tick"
	end

	if session.nextCheckpointIndex <= #session.checkpointIds then
		return false, "route_incomplete"
	end

	local landedFloor = req.landedFloor
	if type(landedFloor) ~= "number" or not isValidFloor(landedFloor) or landedFloor ~= session.targetFloor then
		return false, "invalid_landed_floor"
	end

	if type(req.grounded) ~= "boolean" or req.grounded ~= true then
		return false, "not_grounded"
	end
	if type(req.routeSupported) ~= "boolean" or req.routeSupported ~= true then
		return false, "route_not_supported"
	end

	session.lastTick = tick
	session.completed = true
	state.usedSessionIds[session.sessionId] = true
	state.unlockedFloor = session.targetFloor
	state.activeSession = nil
	return true, nil
end

local function cancelSessionInternal(state: State, reason: unknown): (boolean, string?)
	local session = state.activeSession
	if session == nil then
		return false, "no_active_session"
	end
	if session.completed then
		return false, "session_completed"
	end
	if type(reason) == "string" and #reason > MAX_REASON_LEN then
		return false, "cancel_reason_too_long"
	end
	state.usedSessionIds[session.sessionId] = true
	state.activeSession = nil
	if type(reason) == "string" and isNonEmptyString(reason) then
		state.lastCancelReason = reason
	else
		state.lastCancelReason = "explicit_cancel"
	end
	return true, nil
end

function FloorTrialProgress.cancelSession(state: State, reason: unknown): (boolean, string?)
	if not isValidState(state) then
		return false, "invalid_state"
	end
	return cancelSessionInternal(state, reason)
end

-- Reconciles caller identity against the active session.
-- Returns (true, "cancelled_identity_mismatch") when cancelled due to mismatch,
-- (false, nil) when identity matches, or (false, reason) on invalid state, no active session, completed session, overlong ID, or cancel failure.
function FloorTrialProgress.reconcileIdentity(
	state: State,
	playerId: unknown,
	characterId: unknown,
	worldId: unknown
): (boolean, string?)
	if not isValidState(state) then
		return false, "invalid_state"
	end
	local session = state.activeSession
	if session == nil then
		return false, "no_active_session"
	end
	if session.completed then
		return false, "session_completed"
	end
	local lenErr = validateIdLength(playerId, "player_id_too_long")
		or validateIdLength(characterId, "character_id_too_long")
		or validateIdLength(worldId, "world_id_too_long")
	if lenErr ~= nil then
		return false, lenErr
	end
	if not matchesSessionIdentity(session, playerId, characterId, worldId) then
		local cancelled, cancelErr = cancelSessionInternal(state, "identity_mismatch")
		if not cancelled then
			return false, cancelErr or "cancel_failed"
		end
		return true, "cancelled_identity_mismatch"
	end
	return false, nil
end

function FloorTrialProgress.getActiveSessionSnapshot(state: State): SessionSnapshot?
	if not isValidState(state) then
		return nil
	end
	local session = state.activeSession
	if session == nil then
		return nil
	end
	local copiedCheckpoints: { string } = table.create(#session.checkpointIds, "")
	for i = 1, #session.checkpointIds do
		copiedCheckpoints[i] = session.checkpointIds[i]
	end
	return {
		sessionId = session.sessionId,
		playerId = session.playerId,
		characterId = session.characterId,
		worldId = session.worldId,
		fromFloor = session.fromFloor,
		targetFloor = session.targetFloor,
		checkpointIds = copiedCheckpoints,
		lastTick = session.lastTick,
		nextCheckpointIndex = session.nextCheckpointIndex,
		completed = session.completed,
	}
end

return FloorTrialProgress
