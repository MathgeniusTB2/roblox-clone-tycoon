--!native
--!optimize 2
-- Single source of truth movement & physics engine matching grapple-colony/src/colony_physics.hpp 1:1.
-- Drives BOTH autonomous RL clones AND the human player through the exact same stepTick kernel!

local GameConfig = require(script.Parent.GameConfig)
local P = GameConfig.PHYSICS
local M2S = GameConfig.M_TO_STUDS
local S2M = GameConfig.STUDS_TO_M

local MotionController = {}
MotionController.__index = MotionController

local function clamp(x, lo, hi)
	if x < lo then return lo elseif x > hi then return hi end
	return x
end

local function sign(x)
	return (x < 0) and -1 or 1
end

function MotionController.wrapYawDeg(y)
	y = y % 360
	if y < 0 then y += 360 end
	return y
end

function MotionController.clampPitchDeg(p)
	return clamp(p, -89.0, 89.0)
end

function MotionController.forwardFromYaw(yawDeg)
	local r = math.rad(yawDeg)
	return Vector3.new(math.sin(r), 0, math.cos(r))
end

function MotionController.rightFromYaw(yawDeg)
	local r = math.rad(yawDeg)
	return Vector3.new(math.cos(r), 0, -math.sin(r))
end

-- True world-right vector in Roblox right-handed coordinates (+Y up): forward × up.
-- Use this for human player camera-relative strafe (A/D, arrows, mobile thumbstick).
function MotionController.worldRightFromYaw(yawDeg)
	local r = math.rad(yawDeg)
	return Vector3.new(-math.cos(r), 0, math.sin(r))
end

function MotionController.forwardFromPitchYaw(pitchDeg, yawDeg)
	local pr = math.rad(pitchDeg)
	local yr = math.rad(yawDeg)
	local cp = math.cos(pr)
	return Vector3.new(math.sin(yr) * cp, -math.sin(pr), math.cos(yr) * cp)
end

local function quatFromPitchYaw(pitchDeg, yawDeg)
	local hp = math.rad(pitchDeg) * 0.5
	local hy = math.rad(yawDeg) * 0.5
	local sp, cp = math.sin(hp), math.cos(hp)
	local sy, cy = math.sin(hy), math.cos(hy)
	return cy * sp, sy * cp, -sy * sp, cy * cp
end

-- Exact gravity cancellation so Roblox's symmetric G=196.2 never fights colony_physics.hpp's
-- asymmetric rise (-70.04 s/s^2) / fall (-210.12 s/s^2) / zero-g dash physics!
function MotionController.ensureAntiGravity(rootPart)
	local att = rootPart:FindFirstChild("MotionGravAtt")
	if not att then
		att = Instance.new("Attachment")
		att.Name = "MotionGravAtt"
		att.Parent = rootPart
	end
	local vf = rootPart:FindFirstChild("MotionAntiGrav")
	if not vf then
		vf = Instance.new("VectorForce")
		vf.Name = "MotionAntiGrav"
		vf.Attachment0 = att
		vf.RelativeTo = Enum.ActuatorRelativeTo.World
		vf.ApplyAtCenterOfMass = true
		vf.Parent = rootPart
	end
	vf.Force = Vector3.new(0, rootPart.AssemblyMass * workspace.Gravity, 0)
	vf.Enabled = true
	return vf
end

function MotionController.setAntiGravity(rootPart, enabled)
	if not rootPart then return end
	local vf = rootPart:FindFirstChild("MotionAntiGrav")
	if not vf and enabled then
		vf = MotionController.ensureAntiGravity(rootPart)
	end
	if vf then
		vf.Force = Vector3.new(0, rootPart.AssemblyMass * workspace.Gravity, 0)
		vf.Enabled = enabled
	end
end

function MotionController.newState(startPosStuds, goalPosStuds, opts)
	local optsTbl = opts or {}
	local feetOff = optsTbl.feetOffsetStuds or (0.9 * M2S)
	local humanMode = optsTbl.humanMode == true
	local st = {
		-- Stored in physics meters for 1:1 parity with colony_physics.hpp and baked .col1 policies
		pos = startPosStuds * S2M,
		vel = Vector3.zero,
		oldVel = Vector3.zero,
		goal = (goalPosStuds or startPosStuds) * S2M,
		groundNormal = Vector3.new(0, 1, 0),
		grappleAnchor = Vector3.zero,
		yawDeg = 0,
		pitchDeg = 0,
		jumpTimer = 0,
		coyoteTimer = 0,
		dashDurTimer = 0,
		dashCdTimer = 0,
		remainingJumps = optsTbl.maxJumps or P.MAX_JUMPS,
		isGrounded = true,
		groundGap = 0,
		checkForGround = true,
		gravityEnabled = true,
		isGrappling = false,
		canGrapple = true,
		canUngrapple = false,
		availGrapple = false,
		hasLeapt = false,
		obs = table.create(P.OBS_DIM, 0),
		-- Shared kit & upgrade parameters
		mask = optsTbl.mask or 3,
		maxJumps = optsTbl.maxJumps or P.MAX_JUMPS,
		jumpVel = optsTbl.jumpVel or P.JUMP_VEL,
		coyoteTime = optsTbl.coyoteTime or P.COYOTE_TIME,
		dashSpeed = optsTbl.dashSpeed or (humanMode and 52.0 or P.DASH_SPEED),
		dashDur = optsTbl.dashDur or (humanMode and 0.22 or P.DASH_DUR),
		dashCd = optsTbl.dashCd or P.DASH_CD,
		leapVel = optsTbl.leapVel or P.LEAP_VEL,
		dashCancel = optsTbl.dashCancel or false,
		grappleResetLeap = optsTbl.grappleResetLeap or false,
		grappleDist = optsTbl.grappleDist or P.GRAPPLE_DIST,
		grappleAccel = optsTbl.grappleAccel or P.GRAPPLE_ACCEL,
		speedMult = optsTbl.speedMult or 1.0,
		gravity = optsTbl.gravity or P.DEFAULT_GRAVITY,
		feetOffsetStuds = feetOff,
		feetOffsetM = feetOff * S2M,
		-- Human-mode differentiation (RL clones keep humanMode=false for exact colony_physics.hpp parity)
		humanMode = optsTbl.humanMode == true,
		maxDashCharges = optsTbl.maxDashCharges or 1,
		dashCharges = optsTbl.maxDashCharges or 1,
		dashNeedsGround = false,
		humanDashVelocity = Vector3.zero,
		humanJumpArmed = true,
		humanSupportPoint = nil,
		humanSupportNormal = nil,
		leapVert = optsTbl.leapVert or 44.0,
		leapHoriz = optsTbl.leapHoriz or 14.0,
		grappleFires = 0,
		dashFires = 0,
		leapFires = 0,
		jumpFires = 0,
	}
	local dg = st.goal - st.pos
	st.yawDeg = MotionController.wrapYawDeg(math.deg(math.atan2(dg.X, dg.Z)))
	MotionController.pushObs(st, nil)
	return st
end

function MotionController.resetObs(st, rayParams)
	local D = P.OBS_DIM
	local F = P.FRAME_OBS
	for i = 1, D do st.obs[i] = 0 end
	st.oldVel = st.vel
	MotionController.pushObs(st, rayParams)
	-- Fill initial frame only (matching reset_agent in colony_physics.hpp!)
	for i = 1, D - F do st.obs[i] = 0 end
end

local function writeDirMag(dst, k, vec, normVal)
	local m = vec.Magnitude
	if m > 1e-5 then
		local inv = 1.0 / m
		dst[k] = vec.X * inv
		dst[k + 1] = vec.Y * inv
		dst[k + 2] = vec.Z * inv
		dst[k + 3] = m / normVal
	else
		dst[k] = 0; dst[k + 1] = 0; dst[k + 2] = 0; dst[k + 3] = 0
	end
	return k + 4
end

function MotionController.updateGround(st, rootPart, rayParams, posStudsOpt)
	if not st.checkForGround or not rayParams then
		if not st.checkForGround then
			st.isGrounded = false
			st.groundGap = math.huge
		end
		st.groundNormal = Vector3.new(0, 1, 0)
		return nil
	end
	local orig = posStudsOpt or rootPart.Position
	-- Match sphere center at BASE_OFFSET_Y + GROUND_OFFSET with radius GROUND_RADIUS
	local downDist = st.feetOffsetStuds + 0.55
	local hit = workspace:Raycast(orig, Vector3.new(0, -downDist, 0), rayParams)
	st.groundGap = hit and (orig.Y - hit.Position.Y - st.feetOffsetStuds) or math.huge
	-- Human mode uses the new gap for deadband control; preserve the original
	-- RL comparison and operation order for trained clone observations.
	if st.humanMode then
		st.isGrounded = (hit ~= nil) and (st.groundGap <= 0.45)
	else
		st.isGrounded = (hit ~= nil) and (orig.Y - hit.Position.Y <= st.feetOffsetStuds + 0.45)
	end
	st.groundNormal = Vector3.new(0, 1, 0)
	return hit
end

function MotionController.updateAvailGrapple(st, rayParams)
	if (st.mask % 32 < 16) or not rayParams then
		st.availGrapple = false
		return
	end
	local fwd = MotionController.forwardFromPitchYaw(st.pitchDeg, st.yawDeg)
	st.availGrapple = workspace:Raycast(st.pos * M2S, fwd * (st.grappleDist * M2S), rayParams) ~= nil
end

function MotionController.pushObs(st, rayParams)
	local obs = st.obs
	local F = P.FRAME_OBS
	local D = P.OBS_DIM
	for i = 1, D - F do
		obs[i] = obs[i + F]
	end
	local k = D - F + 1
	local feet = Vector3.new(st.pos.X, st.pos.Y + P.BASE_OFFSET_Y, st.pos.Z)
	k = writeDirMag(obs, k, st.goal - feet, P.NORM_DIST)
	local qx, qy, qz, qw = quatFromPitchYaw(st.pitchDeg, st.yawDeg)
	obs[k] = qx; obs[k + 1] = qy; obs[k + 2] = qz; obs[k + 3] = qw; k = k + 4
	k = writeDirMag(obs, k, st.vel, P.VEL_LIMIT)
	k = writeDirMag(obs, k, st.vel - st.oldVel, 2.0 * P.VEL_LIMIT)
	obs[k] = st.isGrounded and 1 or 0; k = k + 1
	local canJump = (st.mask % 4 >= 2) and (st.remainingJumps > 0) and (st.jumpTimer <= 0)
	obs[k] = canJump and 1 or 0; k = k + 1
	local isDashing = st.dashDurTimer > 0
	local canDash = (st.mask % 8 >= 4) and not isDashing and (st.dashCdTimer <= 0)
	obs[k] = canDash and 1 or 0; k = k + 1
	obs[k] = isDashing and 1 or 0; k = k + 1

	local groundBelow = false
	if rayParams and (st.mask % 8 >= 4) then
		local ddir = MotionController.forwardFromPitchYaw(st.pitchDeg, st.yawDeg)
		local origStuds = st.pos * M2S
		local hit = workspace:Raycast(origStuds, ddir * (10.0 * M2S), rayParams)
		local endStuds = hit and (hit.Position - ddir * (0.5 * M2S)) or (origStuds + ddir * (10.0 * M2S))
		groundBelow = workspace:Raycast(endStuds, Vector3.new(0, -80.0 * M2S, 0), rayParams) ~= nil
	end
	obs[k] = groundBelow and 1 or 0; k = k + 1
	obs[k] = (st.dashCd > 1e-4) and (st.dashCdTimer / st.dashCd) or 0; k = k + 1
	obs[k] = ((st.mask % 16 >= 8) and not st.hasLeapt) and 1 or 0; k = k + 1
	obs[k] = ((st.mask % 32 >= 16) and st.canGrapple) and 1 or 0; k = k + 1
	obs[k] = st.isGrappling and 1 or 0; k = k + 1
	obs[k] = st.availGrapple and 1 or 0
	st.oldVel = st.vel
end

-- A small actual-contact tolerance, not a predicted-position debounce. A Roblox
-- collision that stopped the previous downward command can support a slightly
-- larger solver skin gap without continuing to push into it.
local HUMAN_CONTACT_EPS = 0.001
local HUMAN_SOLVER_SKIN = 0.05
local HUMAN_WALK_NORMAL_Y = 0.70
-- Bound speculative continuity work per physical command. Actual contact
-- raycasts are independent; exhausting this budget rejects the path.
local HUMAN_WALK_SAMPLE_BUDGET = 128
local function horizontalDistance(a, b)
	return Vector3.new(b.X - a.X, 0, b.Z - a.Z).Magnitude
end

local function sameWalkPlane(a, b)
	return a.Normal:Dot(b.Normal) >= 0.9999
		and math.abs((b.Position - a.Position):Dot(a.Normal)) <= HUMAN_CONTACT_EPS
end

local function planeHeight(hit, point)
	local n = hit.Normal
	return hit.Position.Y - (n.X * (point.X - hit.Position.X) + n.Z * (point.Z - hit.Position.Z)) / n.Y
end

-- Search only a bounded walkable height band from an observed local plane.
local function walkSample(from, xz, rayParams, budget)
	if budget.remaining <= 0 then return nil end
	budget.remaining -= 1
	local reach = horizontalDistance(from.Position, xz) * 1.1 + 0.055
	local origin = Vector3.new(xz.X, from.Position.Y + reach, xz.Z)
	local hit = workspace:Raycast(origin, Vector3.new(0, -2 * reach, 0), rayParams)
	return hit and hit.Normal.Y >= HUMAN_WALK_NORMAL_Y and hit or nil
end

-- Different plane normals are not themselves a step. Locate the actual
-- boundary by subdividing samples, then require the height lines intersect
-- within that tiny segment (up to numerical tolerance). Parallel shifted
-- planes and genuine discontinuities fail rather than being glued together.
local function continuousWalkPair(a, b, rayParams, depth, observe, budget)
	if sameWalkPlane(a, b) then return true end
	local distance = horizontalDistance(a.Position, b.Position)
	if distance <= 0.004 then
		local d0 = a.Position.Y - planeHeight(b, a.Position)
		local d1 = planeHeight(a, b.Position) - b.Position.Y
		return math.abs(d0) <= HUMAN_CONTACT_EPS or math.abs(d1) <= HUMAN_CONTACT_EPS or d0 * d1 < 0
	end
	if depth >= 8 then return false end
	local mid = walkSample(a, a.Position:Lerp(b.Position, 0.5), rayParams, budget)
	if not mid then return false end
	observe(mid)
	return continuousWalkPair(a, mid, rayParams, depth + 1, observe, budget)
		and continuousWalkPair(mid, b, rayParams, depth + 1, observe, budget)
end

local function continuousWalkPath(start, destination, rayParams, observedEnd, budget)
	if start.Normal.Y < HUMAN_WALK_NORMAL_Y then return nil end
	local distance = horizontalDistance(start.Position, destination)
	if distance > 12 then return nil end -- no speculative long travel
	local samples = math.max(2, math.ceil(distance / 0.5))
	local horizontal = Vector3.new(destination.X - start.Position.X, 0, destination.Z - start.Position.Z)
	local direction = distance > 1e-6 and horizontal / distance or Vector3.zero
	local minSlope = math.huge
	local function observe(hit)
		local n = hit.Normal
		minSlope = math.min(minSlope, -(n.X * direction.X + n.Z * direction.Z) / n.Y)
	end
	observe(start)
	local previous = start
	for i = 1, samples do
		local point = start.Position:Lerp(destination, i / samples)
		local hit = i == samples and observedEnd or walkSample(previous, point, rayParams, budget)
		if not hit or hit.Normal.Y < HUMAN_WALK_NORMAL_Y or not continuousWalkPair(previous, hit, rayParams, 0, observe, budget) then
			return nil
		end
		observe(hit)
		previous = hit
	end
	return previous, minSlope
end

function MotionController.refreshHumanResources(st)
	st.coyoteTimer = 0
	st.jumpTimer = 0
	st.remainingJumps = st.maxJumps
	st.hasLeapt = false
	st.dashCharges = st.maxDashCharges
	st.dashNeedsGround = false
end

-- An actual final input release may occur between fixed ticks. Keep the
-- human latch/detach rearm identical for event-driven and sampled release.
function MotionController.releaseHumanGrappleInput(st)
	if not st.humanMode then return end
	st.canUngrapple = st.isGrappling
	st.canGrapple = not st.isGrappling
end

local function cancelHumanDash(st)
	st.dashDurTimer = 0
	st.dashCdTimer = math.max(st.dashCdTimer, st.dashCd)
	st.checkForGround = true
	st.gravityEnabled = true
	-- Match the ordinary dash exit momentum when deliberately chaining a jump.
	st.vel = st.humanDashVelocity * 0.5
	st.humanDashVelocity = Vector3.zero
end

-- Recompute only the physical command on render frames without a fixed
-- tick. No timers, resource accounting, or observed support state advance.
local function groundFollowVelocity(st, rootPart, hit, rayParams, moveVel, contactDt, budget)
	if not hit or hit.Normal.Y < HUMAN_WALK_NORMAL_Y then return nil end
	contactDt = math.clamp(contactDt, 0.001, 0.12)
	local horizontal = Vector3.new(moveVel.X, 0, moveVel.Z)
	local travel = horizontal * (M2S * contactDt)
	if travel.Magnitude <= 1e-4 then return nil end
	local endpoint, minSlope = continuousWalkPath(hit, hit.Position + travel, rayParams, nil, budget)
	if not endpoint then return nil end
	local normal = hit.Normal
	local vy = sameWalkPlane(hit, endpoint)
		and -(normal.X * horizontal.X + normal.Z * horizontal.Z) / normal.Y
		or (endpoint.Position.Y - hit.Position.Y) / (M2S * contactDt)
	-- During a facet transition the unilateral solver can push upward
	-- but cannot pull a chord down. Bound by the sampled local tangents.
	vy = math.min(vy, minSlope * horizontal.Magnitude)
	local follow = Vector3.new(horizontal.X, vy, horizontal.Z)
	if follow.Magnitude > P.VEL_LIMIT or workspace:Raycast(rootPart.Position, follow * (M2S * contactDt), rayParams) then return nil end
	return follow
end

function MotionController.refreshHumanGroundCommand(st, rootPart, rayParams, dt)
	if not st.humanMode or not st.isGrounded or not st.humanSupportPoint or not st.humanSupportNormal
		or st.dashDurTimer > 0 or st.isGrappling or st.vel.Y > 0 or not rayParams then return end
	local pos = rootPart.Position
	local hit = workspace:Raycast(pos, Vector3.new(0, -(st.feetOffsetStuds + 0.55), 0), rayParams)
	if not hit or hit.Normal.Y < HUMAN_WALK_NORMAL_Y then return end
	local gap = pos.Y - hit.Position.Y - st.feetOffsetStuds
	if gap > HUMAN_SOLVER_SKIN + HUMAN_CONTACT_EPS then return end
	local prior = { Position = st.humanSupportPoint, Normal = st.humanSupportNormal }
	local walkBudget = { remaining = HUMAN_WALK_SAMPLE_BUDGET }
	if not sameWalkPlane(prior, hit) and not continuousWalkPath(prior, hit.Position, rayParams, hit, walkBudget) then return end
	local live = rootPart.AssemblyLinearVelocity * S2M
	local follow = groundFollowVelocity(st, rootPart, hit, rayParams, live, dt, walkBudget)
	if follow then
		st.humanFollowVelocity = follow
		rootPart.AssemblyLinearVelocity = follow * M2S
	elseif st.humanFollowVelocity then
		-- Don't carry a previous slope command over a newly found edge.
		st.humanFollowVelocity = nil
		rootPart.AssemblyLinearVelocity = Vector3.new(live.X, 0, live.Z) * M2S
	end
end

-- Exact single fixed physics tick (FIXED_DT = 0.02s) matching col::step_tick 1:1.
-- opts.skipYawPitch = true for human players whose yaw/pitch come directly from Camera CFrame!
function MotionController.stepTick(st, act, rootPart, rayParams, opts)
	local fwdIn = clamp(act[1] or 0, -1, 1)
	local strIn = clamp(act[2] or 0, -1, 1)
	local yawIn = clamp(act[3] or 0, -1, 1)
	local pitchIn = clamp(act[4] or 0, -1, 1)
	local jumpIn = (st.mask % 4 >= 2) and ((act[5] or -1) > 0)
	local dashIn = (st.mask % 8 >= 4) and ((act[6] or -1) > 0)
	local leapIn = (st.mask % 16 >= 8) and ((act[7] or -1) > 0)
	local grappleIn = (st.mask % 32 >= 16) and ((act[8] or -1) > 0)

	local feetOff = st.feetOffsetStuds
	-- Sync capsule center position (feet + 0.9m) from live Roblox rootPart
	local rpPos = rootPart.Position
	st.pos = Vector3.new(rpPos.X, rpPos.Y - feetOff, rpPos.Z) * S2M + Vector3.new(0, -P.BASE_OFFSET_Y, 0)
	-- Keep st.vel authoritative across ticks; only sync horizontal velocity down from liveVelM
	-- when a real wall collision blocks motion (never let 1-tick velocity lag eat Leap/Dash bursts!).
	local liveVelM = rootPart.AssemblyLinearVelocity * S2M
	local humanGroundHit = nil
	local walkBudget = st.humanMode and { remaining = HUMAN_WALK_SAMPLE_BUDGET } or nil
	local hadHumanGround = st.humanMode and st.isGrounded and st.humanSupportPoint ~= nil
	if st.humanMode and rayParams then
		-- The engine's current capsule position, not our predicted endpoint, owns
		-- support and resource refresh. This is safe even for multiple fixed ticks
		-- in one Heartbeat before Roblox has advanced the assembly.
		humanGroundHit = MotionController.updateGround(st, rootPart, rayParams, rpPos)
		-- Retain solver skin only on the previously confirmed support plane.
		-- On a slope both hit Y and live Y velocity change during ordinary
		-- grounded travel. Compare signed plane distance and normal velocity,
		-- not height or vertical speed. Distinct lower ledges still re-acquire.
		local normal = humanGroundHit and humanGroundHit.Normal
		local sameSupport = normal ~= nil and st.humanSupportPoint ~= nil and st.humanSupportNormal ~= nil
			and normal:Dot(st.humanSupportNormal) >= 0.9999
			and math.abs((humanGroundHit.Position - st.humanSupportPoint):Dot(st.humanSupportNormal)) <= 0.001
		local retainedSupport = false
		if hadHumanGround and normal and st.humanSupportNormal and st.humanSupportGap ~= nil
			and math.abs(st.groundGap - st.humanSupportGap) <= 2 * HUMAN_CONTACT_EPS then
			local prior = { Position = st.humanSupportPoint, Normal = st.humanSupportNormal }
			local continuous = sameSupport or continuousWalkPath(prior, humanGroundHit.Position, rayParams, humanGroundHit, walkBudget) ~= nil
			-- Secant motion through a real facet boundary need not be tangent
			-- to the final normal. Accept only actual unchanged contact skin
			-- along the observed continuous path and solver/command evidence.
			retainedSupport = continuous and (math.abs(liveVelM:Dot(normal)) < 0.01
				or (st.humanFollowVelocity ~= nil and math.abs((liveVelM - st.humanFollowVelocity):Dot(normal)) < 0.02))
		end
		local solverSupported = normal ~= nil and st.groundGap <= HUMAN_SOLVER_SKIN + HUMAN_CONTACT_EPS
			and (retainedSupport or (math.abs(liveVelM:Dot(normal)) < 0.01 and (st.vel.Y < -1e-4 or sameSupport)))
		st.isGrounded = humanGroundHit ~= nil and st.checkForGround and st.vel.Y <= 0
			and (st.groundGap <= HUMAN_CONTACT_EPS or solverSupported)
		if st.isGrounded then
			MotionController.refreshHumanResources(st)
		end
	end
	if st.isGrounded and liveVelM.Y > -0.5 and st.vel.Y < 0 then
		st.vel = Vector3.new(st.vel.X, 0, st.vel.Z)
	end
	if rayParams and st.dashDurTimer <= 0 and not st.isGrappling then
		local hSpdSq = st.vel.X * st.vel.X + st.vel.Z * st.vel.Z
		if hSpdSq > 16.0 then
			local dx, dz = liveVelM.X - st.vel.X, liveVelM.Z - st.vel.Z
			if (dx * dx + dz * dz) > 64.0 and (liveVelM.X * liveVelM.X + liveVelM.Z * liveVelM.Z) < hSpdSq * 0.45 then
				local hDir = Vector3.new(st.vel.X, 0, st.vel.Z).Unit
				if workspace:Raycast(rpPos, hDir * 2.8, rayParams) then
					st.vel = Vector3.new(liveVelM.X, st.vel.Y, liveVelM.Z)
				end
			end
		end
	end

	local acc = Vector3.zero
	local grounded = st.isGrounded

	-- 1. Move (exact MOVE_ACCEL + MOVE_TURNAROUND + MOVE_FRICTION!)
	local inMag = math.sqrt(fwdIn * fwdIn + strIn * strIn)
	local inNorm = st.humanMode and math.max(inMag, 1.0) or math.max(inMag, 1e-7)
	local mf = (math.abs(fwdIn) > 1e-7) and (fwdIn / inNorm) or 0
	local ms = (math.abs(strIn) > 1e-7) and (strIn / inNorm) or 0
	local trFwd = MotionController.forwardFromYaw(st.yawDeg)
	local trRight = MotionController.rightFromYaw(st.yawDeg)
	local gn = st.groundNormal
	local mvFwd = trRight:Cross(gn)
	-- Human players use true Roblox right-handed strafe (trFwd × gn = worldRightFromYaw).
	-- RL clones (humanMode = false) retain exact colony_physics.hpp (-trFwd × gn) parity.
	local mvStr = st.humanMode and trFwd:Cross(gn) or (-trFwd):Cross(gn)
	local curFwd = mvFwd:Dot(st.vel)
	local curStr = mvStr:Dot(st.vel)
	local moveAccel = P.MOVE_ACCEL * (st.speedMult or 1.0)
	if math.abs(mf) > 1e-7 then
		local mag = moveAccel * mf
		if grounded and math.abs(curFwd) > 0 and sign(curFwd) * sign(mf) < 0 then
			mag *= P.MOVE_TURNAROUND
		end
		acc += mvFwd * mag
	end
	if math.abs(ms) > 1e-7 then
		local mag = moveAccel * ms
		if grounded and math.abs(curStr) > 0 and sign(curStr) * sign(ms) < 0 then
			mag *= P.MOVE_TURNAROUND
		end
		acc += mvStr * mag
	end
	if grounded then
		if math.abs(mf) <= 1e-7 then
			st.vel += mvFwd * (math.min(math.abs(curFwd), P.MOVE_FRICTION) * -sign(curFwd))
		end
		if math.abs(ms) <= 1e-7 then
			st.vel += mvStr * (math.min(math.abs(curStr), P.MOVE_FRICTION) * -sign(curStr))
		end
	end

	-- 2. Yaw & Pitch (skipped for human players driven directly by Camera look!)
	if not (opts and opts.skipYawPitch) then
		if math.abs(yawIn) >= 1e-4 then
			st.yawDeg = MotionController.wrapYawDeg(st.yawDeg + yawIn * P.ROTATE_SPEED * P.FIXED_DT)
		end
		if math.abs(pitchIn) >= 1e-4 then
			st.pitchDeg = MotionController.clampPitchDeg(st.pitchDeg - pitchIn * P.ROTATE_SPEED * P.FIXED_DT)
		end
	end

	-- Human launch ordering is E > Q > Jump > R; only an eligible launch
	-- takes priority. Later fresh presses remain valid chains. A later valid
	-- Jump explicitly exits a human dash (full cooldown + gravity); it cannot
	-- add a vertical zero-g boost to an active Q or waste a jump on dash start.
	local humanLeapStarting = st.humanMode and leapIn and not st.hasLeapt
	local canUseDash = st.dashDurTimer <= 0 and st.dashCdTimer <= 0 and (not st.humanMode or st.dashCharges > 0)
		and not humanLeapStarting
	local humanDashStarting = st.humanMode and dashIn and canUseDash
	if st.humanMode then
		-- Filtered intent can disappear during text focus while Space is still
		-- physically down. Only a real release re-arms the suppressed hold.
		local jumpHeld = jumpIn or (opts and opts.humanJumpHeld == true)
		if not jumpHeld then
			st.humanJumpArmed = true
		elseif humanLeapStarting or humanDashStarting then
			-- E/Q are queued once while Space remains held across fixed substeps.
			-- Consume the conflicting hold until actual release, even if the
			-- dash expires, a leap cancels it, or a later grapple refreshes resources.
			st.humanJumpArmed = false
		end
	end
	local heldConflictingJump = st.humanMode and not st.humanJumpArmed
	-- 3. Jump (exact JUMP_VEL + coyote time + double-jump!)
	local canUseJump = jumpIn and st.remainingJumps > 0 and st.jumpTimer <= 0
		and not humanDashStarting and not humanLeapStarting and not heldConflictingJump
	local humanJumpStarting = st.humanMode and canUseJump
	if canUseJump then
		if st.humanMode and st.dashDurTimer > 0 then
			cancelHumanDash(st)
		end
		st.jumpTimer = 0.40
		st.remainingJumps -= 1
		st.coyoteTimer = 0
		st.vel = Vector3.new(st.vel.X, st.jumpVel, st.vel.Z)
		acc = Vector3.new(acc.X, 0, acc.Z)
		st.jumpFires += 1
	end

	-- 4. Dash (humanMode: flat precision horizontal gap-crosser + air charge; RL clone: exact colony_physics.hpp parity)
	if dashIn and canUseDash then
		-- Human Q disables gravity, not the actual support sensor. A flat
		-- dash can remain on a floor or genuinely leave a bridge. RL keeps
		-- the original dash grounding behavior.
		st.checkForGround = st.humanMode
		st.gravityEnabled = false
		local ddir = st.humanMode
			and MotionController.forwardFromYaw(st.yawDeg)
			or MotionController.forwardFromPitchYaw(st.pitchDeg, st.yawDeg)
		if st.humanMode then
			-- Q replaces momentum, locks its horizontal heading at launch, and
			-- detaches any old spring. A new R latch may chain out on a later tick.
			local bonus = st.dashCancel and st.isGrappling and 1.15 or 1.0
			st.isGrappling = false
			st.canUngrapple = false
			st.humanDashVelocity = ddir * (st.dashSpeed * bonus)
			st.vel = st.humanDashVelocity
			if not grounded then
				st.dashCharges = math.max(0, st.dashCharges - 1)
				if st.dashCharges <= 0 then
					st.dashNeedsGround = true
				end
			end
		end
		-- RL policy path retains the original additive pitched dash exactly.
		if not st.humanMode then
			if st.dashCancel and st.isGrappling then
				st.isGrappling = false
				st.vel += ddir * (st.dashSpeed * 1.15)
			else
				st.vel += ddir * st.dashSpeed
			end
		end
		st.dashDurTimer = st.dashDur
		st.dashFires += 1
	end

	-- 5. Leap (humanMode: committed vertical ledge-vaulter parabola; RL clone: exact colony_physics.hpp parity)
	if leapIn and not st.hasLeapt then
		st.hasLeapt = true
		if st.humanMode then
			-- Ensure gravity stays active for a natural vertical parabola (not zero-g)
			-- If canceling an active Dash, start full cooldown so players cannot bypass Dash CD
			if st.dashDurTimer > 0 then
				cancelHumanDash(st)
			end
			st.checkForGround = true
			st.gravityEnabled = true
			local f = MotionController.forwardFromYaw(st.yawDeg)
			local lVert = st.leapVert or 44.0
			local lHoriz = st.leapHoriz or 14.0
			st.vel = Vector3.new(f.X * lHoriz, lVert, f.Z * lHoriz)
		else
			local ldir = MotionController.forwardFromPitchYaw(st.pitchDeg, st.yawDeg)
			if ldir.Y < 0.5 then
				local f = MotionController.forwardFromYaw(st.yawDeg)
				ldir = Vector3.new(f.X, 0.5, f.Z)
			end
			st.vel = Vector3.new(
				st.vel.X - math.abs(ldir.X) * st.vel.X,
				0,
				st.vel.Z - math.abs(ldir.Z) * st.vel.Z
			) + ldir * st.leapVel
		end
		acc = Vector3.zero
		st.leapFires += 1
	end

	-- 6. Grapple (exact edge-triggered raycast spring pull; humanMode always grants full chain reset on latch)
	if grappleIn and (humanLeapStarting or humanDashStarting or humanJumpStarting) then
		-- Consume the conflicting R press for the whole hold, not just this
		-- fixed substep. Otherwise a following substep can relatch/detach and
		-- immediately refund the launch resources without a fresh press.
		st.canGrapple = false
		st.canUngrapple = false
	elseif not grappleIn and st.humanMode then
		MotionController.releaseHumanGrappleInput(st)
	elseif not grappleIn and st.isGrappling then
		st.canUngrapple = true
	elseif not grappleIn and not st.isGrappling then
		st.canGrapple = true
	elseif grappleIn then
		if st.canUngrapple then
			st.isGrappling = false
			st.canUngrapple = false
		end
		if st.canGrapple and rayParams then
			local fwd = MotionController.forwardFromPitchYaw(st.pitchDeg, st.yawDeg)
			local hit = workspace:Raycast(st.pos * M2S, fwd * (st.grappleDist * M2S), rayParams)
			if hit then
				st.grappleAnchor = hit.Position * S2M
				st.isGrappling = true
				st.canGrapple = false
				st.grappleFires += 1
				if st.humanMode or st.grappleResetLeap then
					st.hasLeapt = false
					st.remainingJumps = st.maxJumps
					if st.humanMode then
						-- A real latch grants a fresh chain, not residual
						-- cooldown or coyote debt from a previous surface.
						MotionController.refreshHumanResources(st)
						st.dashDurTimer = 0
						st.humanDashVelocity = Vector3.zero
						st.checkForGround = true
						st.gravityEnabled = true
						st.dashCdTimer = 0
					end
				end
			end
		end
	end

	-- 7/8. Human dash heading and speed profile are independent of prior
	-- momentum, steering, camera changes and spring force. Keep the existing
	-- drag decay (same stationary dash range); leave the RL integration exact.
	local humanDashActiveThisTick = st.humanMode and st.dashDurTimer > 0
	if humanDashActiveThisTick then
		st.humanDashVelocity *= math.max(0, 1 - P.MOVE_DRAG * P.FIXED_DT)
		st.vel = st.humanDashVelocity
	else
		local restingGrounded = st.humanMode and st.isGrounded and st.vel.Y <= 0 and not st.isGrappling and acc.Y <= 0
		if st.gravityEnabled and not restingGrounded then
			local gBase = st.gravity or P.DEFAULT_GRAVITY
			local g = (st.vel.Y < 0) and (gBase * P.FALL_MULT) or gBase
			acc += Vector3.new(0, g, 0)
		end
		acc += st.vel * (-P.MOVE_DRAG)
		if st.isGrappling then
			acc += (st.grappleAnchor - st.pos) * st.grappleAccel
		end
		st.vel += acc * P.FIXED_DT
	end
	local vMag = st.vel.Magnitude
	if vMag > P.VEL_LIMIT then
		st.vel = st.vel * (P.VEL_LIMIT / vMag)
	end
	local moveVel = st.vel

	-- 9. Timers & refreshes
	if st.jumpTimer > 0 then st.jumpTimer = math.max(0, st.jumpTimer - P.FIXED_DT) end
	if st.coyoteTimer > 0 then
		st.coyoteTimer -= P.FIXED_DT
		if st.coyoteTimer <= 0 then
			st.coyoteTimer = 0
			if st.remainingJumps > 0 then st.remainingJumps -= 1 end
		end
	end
	if st.dashDurTimer > 0 then
		st.dashDurTimer -= P.FIXED_DT
		if st.dashDurTimer <= 0 or (st.humanMode and st.dashDurTimer < 1e-6) then
			st.dashDurTimer = 0
			if st.humanMode then
				st.humanDashVelocity = Vector3.zero
			end
			st.checkForGround = true
			st.gravityEnabled = true
			st.vel = st.vel * 0.5
			st.dashCdTimer = st.dashCd
		end
	end
	if st.dashCdTimer > 0 then st.dashCdTimer = math.max(0, st.dashCdTimer - P.FIXED_DT) end

	local nextRpPos = rpPos + moveVel * (M2S * P.FIXED_DT)
	if st.humanMode then
		-- Never refresh on a projected contact. Cap this frame's descent to the
		-- actual remaining gap, not zero at a still-floating predicted endpoint.
		-- Measure descent below the actual footprint. A projected horizontal
		-- endpoint can be across an impassable wall or on a raised ledge:
		-- capping against that surface can suspend the actor above the real floor.
		-- Roblox resolves horizontal travel and new-footprint collisions itself.
		if st.checkForGround and rayParams and moveVel.Y <= 0 and not st.isGrappling then
			-- Multiple fixed ticks can occur in one rendered/physics frame. Use
			-- the caller's bounded frame horizon for this contact command only;
			-- all gameplay timers and RL math still use FIXED_DT.
			local contactDt = math.clamp((opts and opts.contactDt) or P.FIXED_DT, P.FIXED_DT, 0.12)
			local down = math.max(0, -moveVel.Y * M2S * contactDt)
			local hit = workspace:Raycast(rpPos, Vector3.new(0, -(feetOff + 0.55 + down), 0), rayParams)
			if hit then
				local gap = rpPos.Y - hit.Position.Y - feetOff
				local contactVel = -math.max(0, gap) / (M2S * contactDt)
				if moveVel.Y < contactVel then
					moveVel = Vector3.new(moveVel.X, contactVel, moveVel.Z)
					st.vel = Vector3.new(st.vel.X, math.max(st.vel.Y, contactVel), st.vel.Z)
				end
			end
		end
		st.isGrounded = st.isGrounded and st.checkForGround and moveVel.Y <= 0 and not st.isGrappling
		st.humanSupportPoint = st.isGrounded and humanGroundHit and humanGroundHit.Position or nil
		st.humanSupportNormal = st.isGrounded and humanGroundHit and humanGroundHit.Normal or nil
		st.humanSupportGap = st.isGrounded and st.groundGap or nil
		st.humanFollowVelocity = nil
		if st.isGrounded then
			-- Only exceptional deep penetration at the *current* footprint snaps.
			-- Small solver skin offsets never cause cyclic CFrame corrections.
			if humanGroundHit and st.groundGap < -0.35 then
				local _, ry, _ = rootPart.CFrame:ToOrientation()
				rootPart.CFrame = CFrame.new(rpPos.X, humanGroundHit.Position.Y + feetOff, rpPos.Z) * CFrame.Angles(0, ry, 0)
				st.groundGap = 0
			end
			if moveVel.Y < 0 then moveVel = Vector3.new(moveVel.X, 0, moveVel.Z) end
			if st.vel.Y < 0 then st.vel = Vector3.new(st.vel.X, 0, st.vel.Z) end
			MotionController.refreshHumanResources(st)
			-- The solver does not pull a PlatformStand anti-gravity actor down
			-- a ramp. Follow only bounded, actually sampled continuous ground,
			-- including connected wedges/flat seams. The endpoint supplies a
			-- secant command, never projected grounding, refresh, or snapping.
			if rayParams and not humanDashActiveThisTick then
				local follow = groundFollowVelocity(st, rootPart, humanGroundHit, rayParams, moveVel, (opts and opts.contactDt) or P.FIXED_DT, walkBudget)
				if follow then
					moveVel = follow
					st.humanFollowVelocity = follow
				end
			end
		elseif (hadHumanGround or grounded) and not st.isGrappling
			and st.remainingJumps == st.maxJumps and st.coyoteTimer <= 0 then
			-- Coyote grace belongs to departure from actual support, not
			-- every airborne full jump count (e.g. a grapple chain refill).
			st.coyoteTimer = st.coyoteTime
		end
	else
		-- RL post-step contact and applied velocity remain the original policy math.
		local gHit = MotionController.updateGround(st, rootPart, rayParams, nextRpPos)
		if not st.isGrounded and st.remainingJumps == st.maxJumps and st.coyoteTimer <= 0 then
			st.coyoteTimer = st.coyoteTime
		end
		if st.isGrounded and st.vel.Y <= 0 then
			st.coyoteTimer = 0
			st.jumpTimer = 0
			st.remainingJumps = st.maxJumps
			st.hasLeapt = false
			if gHit and st.checkForGround then
				local targetY = gHit.Position.Y + feetOff
				if rpPos.Y < targetY - 0.05 then
					local _, ry, _ = rootPart.CFrame:ToOrientation()
					rootPart.CFrame = CFrame.new(rpPos.X, targetY, rpPos.Z) * CFrame.Angles(0, ry, 0)
					st.groundGap = 0
				end
				if st.vel.Y < 0 then
					st.vel = Vector3.new(st.vel.X, 0, st.vel.Z)
				end
			end
		end
	end
	MotionController.updateAvailGrapple(st, rayParams)

	-- Keep Roblox gravity canceled & push exact shared step velocity!
	MotionController.setAntiGravity(rootPart, true)
	rootPart.AssemblyLinearVelocity = moveVel * M2S
end

-- Step one RL decision (4 x 0.02s fixed ticks + obs stack push)
function MotionController.stepDecision(st, act, rootPart, rayParams)
	for _ = 1, P.ACTION_REPEAT do
		MotionController.stepTick(st, act, rootPart, rayParams, nil)
	end
	MotionController.pushObs(st, rayParams)
end

return MotionController
