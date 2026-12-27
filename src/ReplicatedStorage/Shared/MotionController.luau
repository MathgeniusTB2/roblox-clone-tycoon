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
		st.isGrounded = (hit ~= nil) and (st.groundGap <= 0.05)
		st.groundNormal = (st.isGrounded and hit ~= nil and hit.Normal.Y > 0.35) and hit.Normal.Unit or Vector3.new(0, 1, 0)
	else
		st.isGrounded = (hit ~= nil) and (orig.Y - hit.Position.Y <= st.feetOffsetStuds + 0.45)
		st.groundNormal = Vector3.new(0, 1, 0)
	end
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
	-- In humanMode, raycast actual current ground at rpPos BEFORE the liveVelM.Y clamp,
	-- Step 1 (friction/turnaround), Step 4 (air-dash charge spend), Step 7 (gravity suppression),
	-- and Step 9 (resource refresh) so grounding never lags by 1 tick or clamps downward velocity
	-- / lets an airborne player dash for free on stale isGrounded.
	local curHit, curGap, curGrounded = nil, math.huge, false
	if st.humanMode and st.checkForGround and rayParams then
		curHit = workspace:Raycast(rpPos, Vector3.new(0, -(feetOff + 0.55), 0), rayParams)
		curGap = curHit and (rpPos.Y - curHit.Position.Y - feetOff) or math.huge
		curGrounded = (curHit ~= nil) and (curGap <= 0.05)
		st.groundNormal = (curGrounded and curHit ~= nil and curHit.Normal.Y > 0.35) and curHit.Normal.Unit or Vector3.new(0, 1, 0)
	elseif st.humanMode then
		st.groundNormal = Vector3.new(0, 1, 0)
	end
	local grounded = st.humanMode and curGrounded or st.isGrounded

	-- Keep st.vel authoritative across ticks; only sync horizontal velocity down from liveVelM
	-- when a real wall collision blocks motion (never let 1-tick velocity lag eat Leap/Dash bursts!).
	local liveVelM = rootPart.AssemblyLinearVelocity * S2M
	if grounded and liveVelM.Y > -0.5 and st.vel.Y < 0 then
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

	-- 1. Move (exact MOVE_ACCEL + MOVE_TURNAROUND + MOVE_FRICTION!)
	local inMag = math.sqrt(fwdIn * fwdIn + strIn * strIn)
	local inNorm = st.humanMode and math.max(inMag, 1.0) or math.max(inMag, 1e-7)
	local mf = (math.abs(fwdIn) > 1e-7) and (fwdIn / inNorm) or 0
	local ms = (math.abs(strIn) > 1e-7) and (strIn / inNorm) or 0
	local trFwd = MotionController.forwardFromYaw(st.yawDeg)
	local trRight = MotionController.rightFromYaw(st.yawDeg)
	local gn = st.groundNormal
	local mvFwd = trRight:Cross(gn)
	local mvStr
	if st.humanMode then
		if mvFwd.Magnitude > 1e-5 then mvFwd = mvFwd.Unit end
		-- Derive human strafe from normalized mvFwd × gn so mvFwd and mvStr are
		-- strictly orthonormal on tilted slopes while matching worldRightFromYaw on flat ground.
		mvStr = mvFwd:Cross(gn)
		if mvStr.Magnitude > 1e-5 then mvStr = mvStr.Unit end
	else
		-- RL clones (humanMode = false) retain exact colony_physics.hpp (-trFwd × gn) parity.
		mvStr = (-trFwd):Cross(gn)
	end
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

	-- 3. Jump (exact JUMP_VEL + coyote time + double-jump!)
	local jumpedThisTick = false
	local dashCdJustStarted = false
	if jumpIn and st.remainingJumps > 0 and st.jumpTimer <= 0 then
		jumpedThisTick = true
		if st.humanMode and st.dashDurTimer > 0 then
			st.dashCdTimer = math.max(st.dashCdTimer, st.dashCd)
			st.dashDurTimer = 0
			st.checkForGround = true
			st.gravityEnabled = true
			dashCdJustStarted = true
		end
		st.jumpTimer = 0.40
		st.remainingJumps -= 1
		st.coyoteTimer = 0
		st.vel = Vector3.new(st.vel.X, st.jumpVel, st.vel.Z)
		acc = Vector3.new(acc.X, 0, acc.Z)
		st.jumpFires += 1
	end

	-- 4. Dash (humanMode: flat precision horizontal gap-crosser + air charge; RL clone: exact colony_physics.hpp parity)
	-- Same-tick precedence in humanMode: Jump > Leap > Dash so simultaneous Q+E never spends both resources.
	local willLeapThisTick = st.humanMode and leapIn and not st.hasLeapt and not jumpedThisTick
	local canUseDash = st.dashDurTimer <= 0 and st.dashCdTimer <= 0 and (not st.humanMode or (st.dashCharges > 0 and not jumpedThisTick and not willLeapThisTick))
	if dashIn and canUseDash then
		st.checkForGround = false
		st.gravityEnabled = false
		local ddir = st.humanMode
			and MotionController.forwardFromYaw(st.yawDeg)
			or MotionController.forwardFromPitchYaw(st.pitchDeg, st.yawDeg)
		if st.humanMode then
			-- Zero all vertical velocity (both rising and falling) for a crisp flat horizontal torpedo gap-crosser
			st.vel = Vector3.new(st.vel.X, 0, st.vel.Z)
			if not grounded then
				st.dashCharges = math.max(0, st.dashCharges - 1)
				if st.dashCharges <= 0 then
					st.dashNeedsGround = true
				end
			end
		end
		if st.dashCancel and st.isGrappling then
			st.isGrappling = false
			st.vel += ddir * (st.dashSpeed * 1.15)
		else
			st.vel += ddir * st.dashSpeed
		end
		st.dashDurTimer = st.dashDur
		st.dashFires += 1
	end

	-- 5. Leap (humanMode: committed vertical ledge-vaulter parabola; RL clone: exact colony_physics.hpp parity)
	if leapIn and not st.hasLeapt and not (st.humanMode and jumpedThisTick) then
		st.hasLeapt = true
		if st.humanMode then
			-- Ensure gravity stays active for a natural vertical parabola (not zero-g)
			-- If canceling an active Dash, start full cooldown so players cannot bypass Dash CD
			if st.dashDurTimer > 0 then
				st.dashCdTimer = math.max(st.dashCdTimer, st.dashCd)
				st.dashDurTimer = 0
				dashCdJustStarted = true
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
	if not grappleIn and st.isGrappling then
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
						st.coyoteTimer = 0
						st.jumpTimer = 0
						st.dashDurTimer = 0
						st.checkForGround = true
						st.gravityEnabled = true
						st.dashCharges = st.maxDashCharges
						st.dashNeedsGround = false
						st.dashCdTimer = 0
					end
				end
			end
		end
	end

	-- 7. Gravity, Drag, Grapple pull (reuses curHit, curGap, curGrounded sampled before Step 1)
	local restingGrounded = st.humanMode and curGrounded and st.vel.Y <= 0 and not st.isGrappling and acc.Y <= 0
	if st.gravityEnabled and not restingGrounded then
		local gBase = st.gravity or P.DEFAULT_GRAVITY
		local g = (st.vel.Y < 0) and (gBase * P.FALL_MULT) or gBase
		acc += Vector3.new(0, g, 0)
	end
	acc += st.vel * (-P.MOVE_DRAG)
	if st.isGrappling then
		acc += (st.grappleAnchor - st.pos) * st.grappleAccel
	end

	-- 8. Integrate velocity & capture pre-dash-end step velocity (matches col::step_tick moving pos before halving vel!)
	st.vel += acc * P.FIXED_DT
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
		if st.dashDurTimer <= 0 then
			st.dashDurTimer = 0
			st.checkForGround = true
			st.gravityEnabled = true
			st.vel = st.vel * 0.5
			st.dashCdTimer = st.dashCd
			dashCdJustStarted = true
		end
	end
	if st.dashCdTimer > 0 and not dashCdJustStarted then st.dashCdTimer = math.max(0, st.dashCdTimer - P.FIXED_DT) end

	-- Ground check + resource refresh
	local nextRpPos = rpPos + moveVel * (M2S * P.FIXED_DT)
	if st.humanMode then
		local nextHit = (st.checkForGround and rayParams)
			and workspace:Raycast(nextRpPos, Vector3.new(0, -(feetOff + 0.55), 0), rayParams)
			or nil
		local nextGap = nextHit and (nextRpPos.Y - nextHit.Position.Y - feetOff) or math.huge
		-- A predicted hit is physically reachable only if its surface is at or below current feet (+ 0.05 tolerance).
		-- Prevents a blocked capsule next to a higher ledge wall from clamping downward vy to 0.
		local reachableNextHit = (nextHit ~= nil) and (nextHit.Position.Y <= (rpPos.Y - feetOff) + 0.05)

		local wasGroundedBefore = st.isGrounded
		st.isGrounded = curGrounded
		st.groundGap = curGap

		if wasGroundedBefore and not st.isGrounded and not st.isGrappling and st.remainingJumps == st.maxJumps and st.coyoteTimer <= 0 then
			st.coyoteTimer = st.coyoteTime
		end
		if curGrounded and st.vel.Y <= 0 then
			st.coyoteTimer = 0
			st.jumpTimer = 0
			st.remainingJumps = st.maxJumps
			st.hasLeapt = false
			st.dashCharges = st.maxDashCharges
			st.dashNeedsGround = false
			if st.vel.Y < 0 then
				st.vel = Vector3.new(st.vel.X, 0, st.vel.Z)
			end
			if moveVel.Y < 0 then
				moveVel = Vector3.new(moveVel.X, 0, moveVel.Z)
			end
			local targetY = curHit.Position.Y + feetOff
			if rpPos.Y < targetY - 0.35 then
				local _, ry, _ = rootPart.CFrame:ToOrientation()
				rootPart.CFrame = CFrame.new(rpPos.X, targetY, rpPos.Z) * CFrame.Angles(0, ry, 0)
				st.groundGap = 0
			end
		elseif st.checkForGround and moveVel.Y < 0 and reachableNextHit and nextGap < 0 then
			local reachableTargetY = nextHit.Position.Y + feetOff
			moveVel = Vector3.new(moveVel.X, (reachableTargetY - rpPos.Y) / (M2S * P.FIXED_DT), moveVel.Z)
		end
	else
		-- RL clones (humanMode = false): exact original ebdd5d65 ground check & snap behavior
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
				local snapDeadband = 0.05
				if rpPos.Y < targetY - snapDeadband then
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
