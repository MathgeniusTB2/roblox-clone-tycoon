--!strict
-- Human player movement driven by the EXACT SAME MotionController.stepTick physics kernel as AI clones!
-- Matches grapple-colony/src/colony_physics.hpp 1:1 (asymmetric rise/fall gravity via anti-grav VectorForce,
-- coyote time, double-jump, zero-g dash, auto-lift leap, edge-triggered spring grapple, dash-cancel & leap-reset).
-- Procedural R15/R6 character animation (via non-destructive Motor6D / AnimationConstraint .Transform) and tactile client feedback
-- run purely as a read-only visual layer on top of physState without ever altering physics or inputs.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local GameConfig = require(ReplicatedStorage.Shared.GameConfig)
local MotionController = require(ReplicatedStorage.Shared.MotionController)
local P = GameConfig.PHYSICS
local M2S = GameConfig.M_TO_STUDS

local plr = Players.LocalPlayer
local remotes = ReplicatedStorage:WaitForChild("Remotes")
local StateSyncRE = remotes:WaitForChild("StateSync")
local LaunchPlayerRE = remotes:WaitForChild("LaunchPlayer")
local BoostPlayerRE = remotes:WaitForChild("BoostPlayer")
local RecallToBaseRE = remotes:WaitForChild("RecallToBase")
local AbilityUseRE = remotes:WaitForChild("AbilityUse")

type ArcState = {
	startPos: Vector3,
	destPos: Vector3,
	apexExtra: number,
	dur: number,
	elapsed: number,
}
local activeArc: ArcState? = nil
local hasDash, hasLeap, hasGrapple, tetherBoost = false, false, false, false
local dashCdMult, impulseMult, speedMult = 1.0, 1.0, 1.0
local dashQueued, leapQueued, jumpQueued, grappleHeld = false, false, false, false
local grappleSources = {}
local physState: any = nil
local facingAO: AlignOrientation? = nil
local facingAOAtt: Attachment? = nil
local physAcc = 0
local lastDashCount, lastLeapCount, lastGrapCount = 0, 0, 0

_G.AbilityCDs = {
	jumpsLeft = P.MAX_JUMPS,
	maxJumps = P.MAX_JUMPS,
	isGrounded = true,
	dashRem = 0,
	dashActive = false,
	dashCd = P.DASH_CD,
	dashCharges = 1,
	maxDashCharges = 1,
	dashReady = false,
	dashNeedsGround = false,
	leapRem = 0,
	leapReady = false,
	leapNeedsGround = false,
	hasDash = false,
	hasLeap = false,
	hasGrapple = false,
	grappleReady = false,
	grappleInRange = false,
}

local ropeAtt0: Attachment? = nil
local ropeAtt1 = Instance.new("Attachment", workspace.Terrain)
local ropeBeam: Beam? = nil

local rayParams = RaycastParams.new()
rayParams.FilterType = Enum.RaycastFilterType.Exclude
rayParams.RespectCanCollide = true

-- ============================================================================
-- Procedural R15/R6 Animation & Tactile Feedback Layer (read-only on physState)
-- ============================================================================

local BASE_FOV = 70.0
local MAX_FOV = 84.0
local MIN_FOV = 68.0
local PI = math.pi
local TWO_PI = math.pi * 2

-- Pre-cached ColorSequences / NumberSequences (zero allocations on ability fire)
local COL_ROPE_IDLE = ColorSequence.new(Color3.fromRGB(255, 76, 48))
local COL_ROPE_PULSE = ColorSequence.new({
	ColorSequenceKeypoint.new(0, Color3.fromRGB(255, 196, 112)),
	ColorSequenceKeypoint.new(0.5, Color3.fromRGB(255, 92, 52)),
	ColorSequenceKeypoint.new(1, Color3.fromRGB(255, 224, 156)),
})
local COL_TRAIL = ColorSequence.new({
	ColorSequenceKeypoint.new(0, Color3.fromRGB(160, 240, 255)),
	ColorSequenceKeypoint.new(1, Color3.fromRGB(255, 255, 255)),
})
local COL_JUMP = ColorSequence.new(Color3.fromRGB(232, 246, 255))
local COL_DASH = ColorSequence.new(Color3.fromRGB(112, 232, 255))
local COL_LEAP = ColorSequence.new(Color3.fromRGB(255, 212, 118))
local COL_LAND = ColorSequence.new(Color3.fromRGB(224, 218, 206))
local COL_SPARK = ColorSequence.new({
	ColorSequenceKeypoint.new(0, Color3.fromRGB(255, 244, 180)),
	ColorSequenceKeypoint.new(1, Color3.fromRGB(255, 86, 44)),
})

local TRANS_TRAIL = NumberSequence.new({
	NumberSequenceKeypoint.new(0, 0.25),
	NumberSequenceKeypoint.new(0.5, 0.62),
	NumberSequenceKeypoint.new(1, 1.0),
})
local WIDTH_TRAIL = NumberSequence.new({
	NumberSequenceKeypoint.new(0, 0.85),
	NumberSequenceKeypoint.new(1, 0.05),
})
local SIZE_BURST = NumberSequence.new({
	NumberSequenceKeypoint.new(0, 0.55),
	NumberSequenceKeypoint.new(0.45, 1.35),
	NumberSequenceKeypoint.new(1, 0.1),
})
local TRANS_BURST = NumberSequence.new({
	NumberSequenceKeypoint.new(0, 0.25),
	NumberSequenceKeypoint.new(1, 1.0),
})
local SIZE_SPARK = NumberSequence.new({
	NumberSequenceKeypoint.new(0, 0.65),
	NumberSequenceKeypoint.new(1, 0.05),
})

-- Canonical R15 and R6 joint tables (cached once per character spawn)
local R15_JOINTS = {
	"Root", "Waist", "Neck",
	"LeftShoulder", "RightShoulder",
	"LeftElbow", "RightElbow",
	"LeftHip", "RightHip",
	"LeftKnee", "RightKnee",
	"LeftAnkle", "RightAnkle",
}
local R6_JOINTS = {
	"RootJoint", "Neck",
	"Left Shoulder", "Right Shoulder",
	"Left Hip", "Right Hip",
}

-- Flat numeric pose buffers (zero table/object allocations per frame)
local function newPoseTable(): { [string]: number }
	return {
		bobY = 0,
		rootLean = 0,
		rootBank = 0,
		rootYaw = 0,
		waistLean = 0,
		waistBank = 0,
		waistYaw = 0,
		neckPitch = 0,
		neckYaw = 0,
		lShX = 0, lShZ = 0,
		rShX = 0, rShZ = 0,
		lElX = 0, rElX = 0,
		lHiX = 0, lHiZ = 0,
		rHiX = 0, rHiZ = 0,
		lKnX = 0, rKnX = 0,
		lAnX = 0, rAnX = 0,
	}
end

local curPose = newPoseTable()
local tgtPose = newPoseTable()

local function resetPoseTable(t: { [string]: number })
	t.bobY = 0
	t.rootLean = 0; t.rootBank = 0; t.rootYaw = 0
	t.waistLean = 0; t.waistBank = 0; t.waistYaw = 0
	t.neckPitch = 0; t.neckYaw = 0
	t.lShX = 0; t.lShZ = 0; t.rShX = 0; t.rShZ = 0
	t.lElX = 0; t.rElX = 0
	t.lHiX = 0; t.lHiZ = 0; t.rHiX = 0; t.rHiZ = 0
	t.lKnX = 0; t.rKnX = 0
	t.lAnX = 0; t.rAnX = 0
end

-- Character-scoped animation & feedback state
type RigJoint = Motor6D | AnimationConstraint
local rigChar: Model? = nil
local rigType: string = "None"
local rigJoints: { [string]: RigJoint } = {}
local rigConns: { RBXScriptConnection } = {}
local feedbackInstances: { Instance } = {}
local setupToken = 0

local trailAtt0: Attachment? = nil
local trailAtt1: Attachment? = nil
local dashTrail: Trail? = nil
local feetAtt: Attachment? = nil
local feetBurst: ParticleEmitter? = nil
local dashBurst: ParticleEmitter? = nil
local anchorSpark: ParticleEmitter? = nil

-- Ensure persistent anchor spark on ropeAtt1 (reused across respawns)
do
	local spark = Instance.new("ParticleEmitter")
	spark.Name = "GrappleAnchorSpark"
	spark.Color = COL_SPARK
	spark.Size = SIZE_SPARK
	spark.Transparency = TRANS_BURST
	spark.Lifetime = NumberRange.new(0.18, 0.32)
	spark.Speed = NumberRange.new(6, 16)
	spark.SpreadAngle = Vector2.new(180, 180)
	spark.LightEmission = 1.0
	spark.Rate = 0
	spark.Enabled = false
	spark.Parent = ropeAtt1
	anchorSpark = spark
end

-- Animation timers & edge-detection state (strictly separate from physState)
local idlePhase = 0
local runPhase = 0
local grapplePulsePhase = 0
local flipTimer = 0
local flipDur = 0.34
local flipPitch = 0
local flipStartPitch = 0
local flipTargetPitch = 0
local leapAnimTimer = 0
local leapAnimDur = 0.52
local landTimer = 0
local landDur = 0.24
local landStrength = 0
local trailLinger = 0
local prevYawDeg = 0
local smoothYawRate = 0
local wasGrounded = true
local prevVertSpd = 0
local wasGrappling = false
local animLastJumpCount = 0
local animLastDashCount = 0
local animLastLeapCount = 0
local animLastGrapCount = 0
local fovOffset = 0
local fovBase = BASE_FOV
local fovReady = false

local function resetAnimTimers()
	idlePhase = 0
	runPhase = 0
	grapplePulsePhase = 0
	flipTimer = 0
	flipPitch = 0
	flipStartPitch = 0
	flipTargetPitch = 0
	leapAnimTimer = 0
	landTimer = 0
	landStrength = 0
	trailLinger = 0
	smoothYawRate = 0
	wasGrounded = true
	prevVertSpd = 0
	wasGrappling = false
	animLastJumpCount = 0
	animLastDashCount = 0
	animLastLeapCount = 0
	animLastGrapCount = 0
	fovOffset = 0
	fovBase = BASE_FOV
	resetPoseTable(curPose)
	resetPoseTable(tgtPose)
end

local function resetJointTransforms()
	for _, joint in pairs(rigJoints) do
		if joint and joint.Parent then
			joint.Transform = CFrame.identity
		end
	end
end

local function teardownCharacter(targetChar: Model?)
	if targetChar and rigChar and targetChar ~= rigChar then
		return
	end
	for i = #rigConns, 1, -1 do
		local c = rigConns[i]
		if c then c:Disconnect() end
	end
	table.clear(rigConns)
	resetJointTransforms()
	table.clear(rigJoints)
	rigType = "None"
	rigChar = nil

	for i = #feedbackInstances, 1, -1 do
		local inst = feedbackInstances[i]
		if inst and inst.Parent then
			inst:Destroy()
		end
	end
	table.clear(feedbackInstances)

	trailAtt0 = nil
	trailAtt1 = nil
	dashTrail = nil
	feetAtt = nil
	feetBurst = nil
	dashBurst = nil

	if ropeBeam and ropeBeam.Parent then
		ropeBeam.Enabled = false
		ropeBeam:Destroy()
	end
	if ropeAtt0 and ropeAtt0.Parent then
		ropeAtt0:Destroy()
	end
	ropeAtt0 = nil
	ropeBeam = nil
	if anchorSpark and anchorSpark.Parent then
		anchorSpark.Rate = 0
		anchorSpark.Enabled = false
	end
	if facingAO and facingAO.Parent then
		facingAO:Destroy()
	end
	facingAO = nil
	if facingAOAtt and facingAOAtt.Parent then
		facingAOAtt:Destroy()
	end
	facingAOAtt = nil
	resetAnimTimers()
end

local function isRigJoint(inst: Instance): boolean
	return inst:IsA("Motor6D") or inst:IsA("AnimationConstraint")
end

local R15_JOINT_SET: { [string]: boolean } = {}
for _, name in ipairs(R15_JOINTS) do
	R15_JOINT_SET[name] = true
end
local R6_JOINT_SET: { [string]: boolean } = {}
for _, name in ipairs(R6_JOINTS) do
	R6_JOINT_SET[name] = true
end

local function cacheRigJoints(char: Model, hum: Humanoid)
	table.clear(rigJoints)
	rigType = "None"

	-- Build a quick name lookup of Motor6D / AnimationConstraint descendants once on spawn (never per-frame)
	local found: { [string]: RigJoint } = {}
	for _, desc in ipairs(char:GetDescendants()) do
		if isRigJoint(desc) then
			local existing = found[desc.Name]
			if (not existing) or (desc:IsA("Motor6D") and not existing:IsA("Motor6D")) then
				found[desc.Name] = desc :: RigJoint
			end
		end
	end

	local isR15 = (hum.RigType == Enum.HumanoidRigType.R15) or (found["Root"] ~= nil and found["Waist"] ~= nil)
	local isR6 = (not isR15) and ((hum.RigType == Enum.HumanoidRigType.R6) or (found["RootJoint"] ~= nil))

	if isR15 then
		rigType = "R15"
		for _, name in ipairs(R15_JOINTS) do
			local m = found[name]
			if m then
				rigJoints[name] = m
			end
		end
	elseif isR6 then
		rigType = "R6"
		for _, name in ipairs(R6_JOINTS) do
			local m = found[name]
			if m then
				rigJoints[name] = m
			end
		end
	end
end

local function tryRegisterJoint(desc: Instance, hum: Humanoid)
	if not isRigJoint(desc) then return end
	local name = desc.Name
	if rigType == "None" then
		if hum.RigType == Enum.HumanoidRigType.R15 or name == "Root" or name == "Waist" then
			rigType = "R15"
		elseif hum.RigType == Enum.HumanoidRigType.R6 or name == "RootJoint" then
			rigType = "R6"
		end
	end
	if (rigType == "R15" and R15_JOINT_SET[name]) or (rigType == "R6" and R6_JOINT_SET[name]) then
		local existing = rigJoints[name]
		if (not existing) or (desc:IsA("Motor6D") and not existing:IsA("Motor6D")) then
			rigJoints[name] = desc :: RigJoint
		end
	end
end

local function unregisterJoint(desc: Instance)
	if not isRigJoint(desc) then return end
	local name = desc.Name
	if rigJoints[name] == desc then
		rigJoints[name] = nil
	end
end

local function computeFeetOffset(hrp: BasePart, hum: Humanoid): number
	if hum.HipHeight > 0.1 then
		return hrp.Size.Y * 0.5 + hum.HipHeight
	end
	-- R6 fallback (legs are 2.0 studs below Torso/HRP)
	return hrp.Size.Y * 0.5 + 2.0
end

local function ensureFeedback(hrp: BasePart, hum: Humanoid)
	if not hrp or not hrp.Parent then return end
	if dashTrail and dashTrail.Parent == hrp and feetBurst and feetBurst.Parent and dashBurst and dashBurst.Parent then
		return
	end
	if #feedbackInstances > 0 then
		for i = #feedbackInstances, 1, -1 do
			local inst = feedbackInstances[i]
			if inst and inst.Parent then
				inst:Destroy()
			end
		end
		table.clear(feedbackInstances)
	end

	local feetOff = computeFeetOffset(hrp, hum)

	local t0 = Instance.new("Attachment")
	t0.Name = "AnimTrailAtt0"
	t0.Position = Vector3.new(0, 0.9, 0.25)
	t0.Parent = hrp
	table.insert(feedbackInstances, t0)
	trailAtt0 = t0

	local t1 = Instance.new("Attachment")
	t1.Name = "AnimTrailAtt1"
	t1.Position = Vector3.new(0, -0.9, 0.25)
	t1.Parent = hrp
	table.insert(feedbackInstances, t1)
	trailAtt1 = t1

	local tr = Instance.new("Trail")
	tr.Name = "AnimSpeedTrail"
	tr.Attachment0 = t0
	tr.Attachment1 = t1
	tr.Color = COL_TRAIL
	tr.Transparency = TRANS_TRAIL
	tr.WidthScale = WIDTH_TRAIL
	tr.Lifetime = 0.22
	tr.MinLength = 0.1
	tr.FaceCamera = true
	tr.LightEmission = 0.65
	tr.Enabled = false
	tr.Parent = hrp
	table.insert(feedbackInstances, tr)
	dashTrail = tr

	local fAtt = Instance.new("Attachment")
	fAtt.Name = "AnimFeetAtt"
	fAtt.Position = Vector3.new(0, -feetOff + 0.15, 0)
	fAtt.Parent = hrp
	table.insert(feedbackInstances, fAtt)
	feetAtt = fAtt

	local fBurst = Instance.new("ParticleEmitter")
	fBurst.Name = "AnimFeetBurst"
	fBurst.Color = COL_JUMP
	fBurst.Size = SIZE_BURST
	fBurst.Transparency = TRANS_BURST
	fBurst.Lifetime = NumberRange.new(0.22, 0.36)
	fBurst.Speed = NumberRange.new(5, 14)
	fBurst.SpreadAngle = Vector2.new(85, 85)
	fBurst.EmissionDirection = Enum.NormalId.Top
	fBurst.Drag = 4.5
	fBurst.LightEmission = 0.35
	fBurst.Rate = 0
	fBurst.Enabled = false
	fBurst.Parent = fAtt
	table.insert(feedbackInstances, fBurst)
	feetBurst = fBurst

	local dBurst = Instance.new("ParticleEmitter")
	dBurst.Name = "AnimDashBurst"
	dBurst.Color = COL_DASH
	dBurst.Size = SIZE_BURST
	dBurst.Transparency = TRANS_BURST
	dBurst.Lifetime = NumberRange.new(0.18, 0.30)
	dBurst.Speed = NumberRange.new(8, 18)
	dBurst.SpreadAngle = Vector2.new(45, 45)
	dBurst.EmissionDirection = Enum.NormalId.Back
	dBurst.Drag = 5.0
	dBurst.LightEmission = 0.75
	dBurst.Rate = 0
	dBurst.Enabled = false
	dBurst.Parent = hrp
	table.insert(feedbackInstances, dBurst)
	dashBurst = dBurst
end

local function emitFeetBurst(col: ColorSequence, count: number)
	if feetBurst and feetBurst.Parent then
		feetBurst.Color = col
		feetBurst:Emit(count)
	end
end

local function emitDashBurst(count: number)
	if dashBurst and dashBurst.Parent then
		dashBurst:Emit(count)
	end
end

local function applyPoseToRig()
	local p = curPose
	if rigType == "R15" then
		local root = rigJoints["Root"]
		if root and root.Parent then
			root.Transform = CFrame.new(0, p.bobY, 0) * CFrame.Angles(p.rootLean + flipPitch, p.rootYaw, p.rootBank)
		end
		local waist = rigJoints["Waist"]
		if waist and waist.Parent then
			waist.Transform = CFrame.Angles(p.waistLean, p.waistYaw, p.waistBank)
		end
		local neck = rigJoints["Neck"]
		if neck and neck.Parent then
			neck.Transform = CFrame.Angles(p.neckPitch, p.neckYaw, 0)
		end
		local lSh = rigJoints["LeftShoulder"]
		if lSh and lSh.Parent then
			lSh.Transform = CFrame.Angles(p.lShX, 0, p.lShZ)
		end
		local rSh = rigJoints["RightShoulder"]
		if rSh and rSh.Parent then
			rSh.Transform = CFrame.Angles(p.rShX, 0, p.rShZ)
		end
		local lEl = rigJoints["LeftElbow"]
		if lEl and lEl.Parent then
			lEl.Transform = CFrame.Angles(p.lElX, 0, 0)
		end
		local rEl = rigJoints["RightElbow"]
		if rEl and rEl.Parent then
			rEl.Transform = CFrame.Angles(p.rElX, 0, 0)
		end
		local lHi = rigJoints["LeftHip"]
		if lHi and lHi.Parent then
			lHi.Transform = CFrame.Angles(p.lHiX, 0, p.lHiZ)
		end
		local rHi = rigJoints["RightHip"]
		if rHi and rHi.Parent then
			rHi.Transform = CFrame.Angles(p.rHiX, 0, p.rHiZ)
		end
		local lKn = rigJoints["LeftKnee"]
		if lKn and lKn.Parent then
			lKn.Transform = CFrame.Angles(p.lKnX, 0, 0)
		end
		local rKn = rigJoints["RightKnee"]
		if rKn and rKn.Parent then
			rKn.Transform = CFrame.Angles(p.rKnX, 0, 0)
		end
		local lAn = rigJoints["LeftAnkle"]
		if lAn and lAn.Parent then
			lAn.Transform = CFrame.Angles(p.lAnX, 0, 0)
		end
		local rAn = rigJoints["RightAnkle"]
		if rAn and rAn.Parent then
			rAn.Transform = CFrame.Angles(p.rAnX, 0, 0)
		end
	elseif rigType == "R6" then
		-- Verified R6 C0-space axes:
		-- RootJoint/Neck C0 = Angles(-pi/2, 0, pi): Tx=+lean fwd, Ty=bank (-X), Tz=yaw (left), Z=vertical bob
		-- Right Shoulder/Hip C0 = Angles(0, pi/2, 0): Tz=+swing fwd, Tx=-abduct out (+X)
		-- Left Shoulder/Hip C0 = Angles(0, -pi/2, 0): Tz=-swing fwd, Tx=+abduct out (-X)
		local totalLean = p.rootLean + p.waistLean + flipPitch
		local totalBank = p.rootBank + p.waistBank
		local totalYaw = p.rootYaw + p.waistYaw
		local rootJ = rigJoints["RootJoint"]
		if rootJ and rootJ.Parent then
			rootJ.Transform = CFrame.new(0, 0, p.bobY) * CFrame.Angles(-totalLean, totalBank, totalYaw)
		end
		local neck = rigJoints["Neck"]
		if neck and neck.Parent then
			neck.Transform = CFrame.Angles(-p.neckPitch, 0, p.neckYaw)
		end
		local rSh = rigJoints["Right Shoulder"]
		if rSh and rSh.Parent then
			rSh.Transform = CFrame.Angles(-p.rShZ, 0, p.rShX)
		end
		local lSh = rigJoints["Left Shoulder"]
		if lSh and lSh.Parent then
			lSh.Transform = CFrame.Angles(p.lShZ, 0, -p.lShX)
		end
		local rHi = rigJoints["Right Hip"]
		if rHi and rHi.Parent then
			rHi.Transform = CFrame.Angles(-p.rHiZ, 0, p.rHiX)
		end
		local lHi = rigJoints["Left Hip"]
		if lHi and lHi.Parent then
			lHi.Transform = CFrame.Angles(p.lHiZ, 0, -p.lHiX)
		end
	end
end

local function smoothPose(alpha: number)
	local c = curPose
	local t = tgtPose
	c.bobY += (t.bobY - c.bobY) * alpha
	c.rootLean += (t.rootLean - c.rootLean) * alpha
	c.rootBank += (t.rootBank - c.rootBank) * alpha
	c.rootYaw += (t.rootYaw - c.rootYaw) * alpha
	c.waistLean += (t.waistLean - c.waistLean) * alpha
	c.waistBank += (t.waistBank - c.waistBank) * alpha
	c.waistYaw += (t.waistYaw - c.waistYaw) * alpha
	c.neckPitch += (t.neckPitch - c.neckPitch) * alpha
	c.neckYaw += (t.neckYaw - c.neckYaw) * alpha
	c.lShX += (t.lShX - c.lShX) * alpha
	c.lShZ += (t.lShZ - c.lShZ) * alpha
	c.rShX += (t.rShX - c.rShX) * alpha
	c.rShZ += (t.rShZ - c.rShZ) * alpha
	c.lElX += (t.lElX - c.lElX) * alpha
	c.rElX += (t.rElX - c.rElX) * alpha
	c.lHiX += (t.lHiX - c.lHiX) * alpha
	c.lHiZ += (t.lHiZ - c.lHiZ) * alpha
	c.rHiX += (t.rHiX - c.rHiX) * alpha
	c.rHiZ += (t.rHiZ - c.rHiZ) * alpha
	c.lKnX += (t.lKnX - c.lKnX) * alpha
	c.rKnX += (t.rKnX - c.rKnX) * alpha
	c.lAnX += (t.lAnX - c.lAnX) * alpha
	c.rAnX += (t.rAnX - c.rAnX) * alpha
end

local function smoothCancelFlip(aDt: number)
	flipTimer = 0
	if flipPitch == 0 then return end
	-- Smoothly decay toward the nearest multiple of 2*PI to prevent a 1-frame snap pop
	local target = math.floor(flipPitch / TWO_PI + 0.5) * TWO_PI
	flipPitch += (target - flipPitch) * (1 - math.exp(-24 * aDt))
	if math.abs(target - flipPitch) < 0.02 then
		flipPitch = 0
	end
end

local function updateAnimAndFeedback(dt: number, hrp: BasePart, hum: Humanoid, cam: Camera)
	local aDt = math.clamp(dt, 0, 0.05)
	if aDt <= 0 then return end

	-- Read-only snapshot of physics state
	local velM = physState.vel
	local vx = velM.X * M2S
	local vy = velM.Y * M2S
	local vz = velM.Z * M2S
	local hSpd = math.sqrt(vx * vx + vz * vz)
	local localVel = hrp.CFrame:VectorToObjectSpace(Vector3.new(vx, vy, vz))
	local fwdSpd = -localVel.Z
	local strSpd = localVel.X
	local isGrounded: boolean = physState.isGrounded
	local isDashing: boolean = physState.dashDurTimer > 0
	local isGrappling: boolean = physState.isGrappling

	-- Turn rate from yawDeg delta (wrapped to [-180, 180]); use unclamped dt (capped at 0.5s) to avoid hitch spikes
	local curYaw = physState.yawDeg
	local dyaw = (curYaw - prevYawDeg + 540) % 360 - 180
	prevYawDeg = curYaw
	local rateDt = math.clamp(dt, 0.008, 0.5)
	local rawYawRate = math.clamp(dyaw / rateDt, -360, 360)
	smoothYawRate += (rawYawRate - smoothYawRate) * (1 - math.exp(-10 * aDt))

	-- Edge-triggered feedback pulses from read-only counters
	if physState.jumpFires > animLastJumpCount then
		local jumpedCount = physState.jumpFires - animLastJumpCount
		animLastJumpCount = physState.jumpFires
		local isDoubleJump = (physState.maxJumps >= 2) and (physState.remainingJumps < (physState.maxJumps - 1))
		if isDoubleJump and jumpedCount >= 1 then
			flipTimer = flipDur
			flipStartPitch = flipPitch
			flipTargetPitch = flipPitch - TWO_PI
			emitFeetBurst(COL_DASH, 10)
		else
			emitFeetBurst(COL_JUMP, 7)
		end
	end

	if physState.dashFires > animLastDashCount then
		animLastDashCount = physState.dashFires
		trailLinger = 0.14
		emitDashBurst(12)
	end

	if physState.leapFires > animLastLeapCount then
		animLastLeapCount = physState.leapFires
		leapAnimTimer = leapAnimDur
		trailLinger = 0.24
		emitFeetBurst(COL_LEAP, 14)
	end

	if physState.grappleFires > animLastGrapCount then
		animLastGrapCount = physState.grappleFires
		if anchorSpark and anchorSpark.Parent then
			anchorSpark:Emit(14)
		end
	end

	-- Landing squash edge detect
	if (not wasGrounded) and isGrounded then
		smoothCancelFlip(aDt)
		if prevVertSpd < -10.0 then
			landStrength = math.clamp((-prevVertSpd - 10.0) / 70.0, 0.18, 1.0)
			landTimer = landDur
			emitFeetBurst(COL_LAND, math.floor(5 + landStrength * 9))
		end
	end
	wasGrounded = isGrounded
	prevVertSpd = vy

	-- Advance timers
	if flipTimer > 0 then flipTimer = math.max(0, flipTimer - aDt) end
	if leapAnimTimer > 0 then leapAnimTimer = math.max(0, leapAnimTimer - aDt) end
	if landTimer > 0 then landTimer = math.max(0, landTimer - aDt) end
	if trailLinger > 0 then trailLinger = math.max(0, trailLinger - aDt) end

	-- Reset target pose
	local t = tgtPose
	resetPoseTable(t)

	local blendRate = 13.0

	if isDashing then
		-- Horizontal torpedo stretch/lean
		blendRate = 22.0
		local pitchFactor = math.clamp(vy / 80.0, -0.35, 0.55)
		t.bobY = -0.35
		t.rootLean = -1.02 + pitchFactor * 0.45
		t.waistLean = -0.18
		t.rootBank = math.clamp(-strSpd * 0.008, -0.25, 0.25)
		t.neckPitch = 0.72
		t.lShX = -1.25; t.lShZ = -0.24
		t.rShX = -1.25; t.rShZ = 0.24
		t.lElX = 0.35; t.rElX = 0.35
		t.lHiX = -0.38; t.rHiX = -0.52
		t.lKnX = -0.28; t.rKnX = -0.45
		t.lAnX = -0.35; t.rAnX = -0.35
	elseif isGrappling then
		-- Dynamic arm-reach toward grappleAnchor + athletic swing lean
		blendRate = 16.0
		local anchorWorld = physState.grappleAnchor * M2S
		local localAnchor = hrp.CFrame:PointToObjectSpace(anchorWorld)
		local reachPitch = math.atan2(localAnchor.Y, math.max(0.5, -localAnchor.Z))
		local reachYaw = math.atan2(localAnchor.X, math.max(0.5, -localAnchor.Z))
		local rArmFwd = math.clamp(1.55 + reachPitch * 0.85, 0.85, 2.75)
		local rArmOut = math.clamp(reachYaw * 0.65, -0.45, 0.85)

		t.bobY = 0.12
		t.rootLean = math.clamp(-0.36 - hSpd * 0.004, -0.68, -0.18)
		t.rootBank = math.clamp(-strSpd * 0.01 + smoothYawRate * 0.0014, -0.38, 0.38)
		t.waistYaw = math.clamp(-rArmOut * 0.35, -0.32, 0.32)
		t.neckPitch = 0.28
		t.rShX = rArmFwd; t.rShZ = rArmOut
		t.rElX = 0.12
		t.lShX = -0.65; t.lShZ = -0.48
		t.lElX = 0.55
		t.lHiX = 0.45; t.lKnX = -0.78
		t.rHiX = -0.32; t.rKnX = -0.52
	elseif leapAnimTimer > 0 then
		-- Heroic coil-to-launch upward stretch
		blendRate = 18.0
		local u = 1.0 - (leapAnimTimer / leapAnimDur)
		if u < 0.16 then
			-- Brief anticipatory coil
			local k = math.sin((u / 0.16) * PI * 0.5)
			t.bobY = -0.55 * k
			t.rootLean = -0.28 * k
			t.lShX = -0.55 * k; t.rShX = -0.55 * k
			t.lHiX = 0.65 * k; t.rHiX = 0.65 * k
			t.lKnX = -0.95 * k; t.rKnX = -0.95 * k
		else
			-- Explosive upward launch arch
			local e = math.clamp((u - 0.16) / 0.84, 0, 1)
			local env = math.sin(e * PI)
			t.bobY = 0.22 * env
			t.rootLean = -0.16 - 0.14 * env
			t.waistLean = 0.18 * env
			t.neckPitch = 0.16 * env
			t.rShX = 2.45 * env; t.rShZ = 0.16
			t.lShX = -0.55 * env; t.lShZ = -0.38
			t.lElX = 0.45; t.rElX = 0.18
			t.rHiX = 0.82 * env; t.rKnX = -1.15 * env
			t.lHiX = -0.52 * env; t.lKnX = -0.32 * env
		end
	elseif isGrounded then
		if hSpd < 1.5 then
			-- Idle breathing & subtle weight sway
			idlePhase = (idlePhase + aDt * 2.2) % TWO_PI
			local breath = math.sin(idlePhase)
			local sway = math.sin(idlePhase * 0.5)
			t.bobY = breath * 0.045
			t.waistLean = -0.02 + breath * 0.025
			t.rootBank = sway * 0.025
			t.waistBank = -sway * 0.018
			t.neckPitch = -breath * 0.02
			t.lShX = breath * 0.035; t.lShZ = -0.08 - breath * 0.02
			t.rShX = -breath * 0.035; t.rShZ = 0.08 + breath * 0.02
			t.lElX = 0.22; t.rElX = 0.22
			t.lHiZ = -0.02; t.rHiZ = 0.02
			t.lKnX = -0.04; t.rKnX = -0.04
		else
			-- Expressive speed-driven running stride with lean, banking & counter-twist
			local strideRate = math.clamp(hSpd * 0.34, 4.5, 16.5)
			runPhase = (runPhase + aDt * strideRate) % TWO_PI
			local amp = math.clamp(hSpd / 26.0, 0.22, 1.32)
			local s = math.sin(runPhase)
			local c = math.cos(runPhase)
			local absS = math.abs(s)
			local backSign = (fwdSpd < -1.0) and -1.0 or 1.0

			local leanAmt = math.clamp(fwdSpd * 0.0085, -0.22, 0.42)
			local bankAmt = math.clamp(-strSpd * 0.0085 + smoothYawRate * 0.0012, -0.32, 0.32)

			t.bobY = (absS - 0.55) * 0.30 * amp
			t.rootLean = -leanAmt * 0.65
			t.waistLean = -leanAmt * 0.55
			t.rootBank = bankAmt
			t.waistBank = -bankAmt * 0.35
			t.waistYaw = s * 0.16 * amp
			t.neckPitch = leanAmt * 0.55
			t.neckYaw = -t.waistYaw * 0.65

			-- Legs: forward swing + sharp knee bend on recovery
			local hipSwing = 0.92 * amp * backSign
			t.lHiX = s * hipSwing
			t.rHiX = -s * hipSwing
			t.lKnX = -math.max(0, c * 0.95 + 0.28) * amp
			t.rKnX = -math.max(0, -c * 0.95 + 0.28) * amp
			t.lAnX = -t.lHiX * 0.25
			t.rAnX = -t.rHiX * 0.25

			-- Arms: counter-swing with bent elbows
			local armSwing = 0.85 * amp * backSign
			t.lShX = -s * armSwing
			t.rShX = s * armSwing
			t.lShZ = -0.10 - 0.06 * amp
			t.rShZ = 0.10 + 0.06 * amp
			t.lElX = 0.42 + math.max(0, -s) * 0.62 * amp
			t.rElX = 0.42 + math.max(0, s) * 0.62 * amp
		end
	else
		-- Airborne: jump rise (tucked) vs fall descent (splayed air control)
		if vy > 3.0 then
			local riseK = math.clamp(vy / 55.0, 0.2, 1.0)
			t.rootLean = -0.14 * riseK
			t.rootBank = math.clamp(-strSpd * 0.007 + smoothYawRate * 0.001, -0.26, 0.26)
			t.lShX = 0.55 * riseK; t.lShZ = -0.35
			t.rShX = 0.45 * riseK; t.rShZ = 0.35
			t.lElX = 0.55; t.rElX = 0.55
			t.lHiX = 0.72 * riseK; t.lKnX = -1.05 * riseK
			t.rHiX = -0.22 * riseK; t.rKnX = -0.45 * riseK
		else
			local fallK = math.clamp(-vy / 85.0, 0.15, 1.0)
			t.rootLean = -0.06 - 0.22 * fallK
			t.rootBank = math.clamp(-strSpd * 0.007 + smoothYawRate * 0.001, -0.28, 0.28)
			t.lShX = 0.38; t.lShZ = -0.68 - 0.25 * fallK
			t.rShX = 0.38; t.rShZ = 0.68 + 0.25 * fallK
			t.lElX = 0.35; t.rElX = 0.35
			t.lHiX = -0.18; t.lHiZ = -0.14 - 0.08 * fallK
			t.rHiX = 0.16; t.rHiZ = 0.14 + 0.08 * fallK
			t.lKnX = -0.35; t.rKnX = -0.52
		end
	end

	-- Overlay: double-jump aerial tuck flip (snappy pitch pulse, never spins camera or un-spins rootLean!)
	if isDashing or isGrappling then
		smoothCancelFlip(aDt)
	elseif flipTimer > 0 then
		blendRate = 28.0
		local fProg = 1.0 - (flipTimer / flipDur)
		local tuck = math.sin(fProg * PI)
		flipPitch = flipStartPitch + (flipTargetPitch - flipStartPitch) * fProg
		t.waistLean = -0.38 * tuck
		t.lShX = 0.95 * tuck; t.rShX = 0.95 * tuck
		t.lElX = 0.95 * tuck; t.rElX = 0.95 * tuck
		t.lHiX = 1.15 * tuck; t.rHiX = 1.15 * tuck
		t.lKnX = -1.55 * tuck; t.rKnX = -1.55 * tuck
	else
		smoothCancelFlip(aDt)
	end

	-- Overlay: landing squash & recovery bounce proportional to impact speed
	if landTimer > 0 then
		local lProg = 1.0 - (landTimer / landDur)
		local squash = math.sin(lProg * PI) * (1.0 - lProg * 0.35) * landStrength
		t.bobY -= 0.85 * squash
		t.rootLean -= 0.26 * squash
		t.waistLean -= 0.20 * squash
		t.lShZ -= 0.32 * squash
		t.rShZ += 0.32 * squash
		t.lElX += 0.35 * squash
		t.rElX += 0.35 * squash
		t.lHiX += 0.55 * squash
		t.rHiX += 0.55 * squash
		t.lKnX -= 0.95 * squash
		t.rKnX -= 0.95 * squash
	end

	local alpha = 1.0 - math.exp(-blendRate * aDt)
	smoothPose(alpha)

	-- Trail visibility (enabled only during dash, leap, grapple, or fast fall)
	if dashTrail and dashTrail.Parent then
		dashTrail.Enabled = isDashing or (trailLinger > 0) or (leapAnimTimer > 0.12) or (isGrappling and hSpd > 38) or (not isGrounded and vy < -95)
	end

	-- Grapple rope pulse & anchor spark
	if isGrappling then
		grapplePulsePhase = (grapplePulsePhase + aDt * 14.0) % TWO_PI
		if ropeBeam and ropeBeam.Parent then
			local pulse = 0.5 + 0.5 * math.sin(grapplePulsePhase)
			ropeBeam.Width0 = 0.38 + pulse * 0.14
			ropeBeam.Width1 = 0.26 + pulse * 0.12
			ropeBeam.Color = COL_ROPE_PULSE
		end
		if anchorSpark and anchorSpark.Parent then
			if not wasGrappling then
				anchorSpark.Enabled = true
				anchorSpark.Rate = 24
			end
		end
	elseif wasGrappling then
		if ropeBeam and ropeBeam.Parent then
			ropeBeam.Width0 = 0.45
			ropeBeam.Width1 = 0.35
			ropeBeam.Color = COL_ROPE_IDLE
		end
		if anchorSpark and anchorSpark.Parent then
			anchorSpark.Rate = 0
			anchorSpark.Enabled = false
		end
	end
	wasGrappling = isGrappling

	-- Gentle, clamped dynamic Camera FOV kick (never fights CamTour Scriptable or initial framedOnce shot)
	if fovReady and cam.CameraType == Enum.CameraType.Custom then
		fovBase += (BASE_FOV - fovBase) * (1.0 - math.exp(-2.5 * aDt))
		local spdBonus = math.clamp((hSpd - 28.0) / 85.0, 0, 1) * 5.0
		local kick = 0
		if isDashing then kick = 8.0
		elseif leapAnimTimer > 0.22 then kick = 5.5
		elseif isGrappling then kick = 4.5 end
		local tgtFovOff = math.min(spdBonus + kick, 12.0)
		local fovRate = (tgtFovOff > fovOffset) and 11.0 or 6.0
		fovOffset += (tgtFovOff - fovOffset) * (1.0 - math.exp(-fovRate * aDt))
		cam.FieldOfView = math.clamp(fovBase + fovOffset, MIN_FOV, MAX_FOV)
	end
end

-- ============================================================================
-- Original Core Physics / Remotes / Input Wiring (Preserved 100%)
-- ============================================================================

local function getHRP(): BasePart?
	local ch = plr.Character
	return ch and ch:FindFirstChild("HumanoidRootPart") :: BasePart?
end

local function ensureRope(hrp: BasePart): boolean
	if not hrp or not hrp.Parent then return false end
	if not ropeAtt0 or not ropeAtt0.Parent or ropeAtt0.Parent ~= hrp then
		if ropeAtt0 and ropeAtt0.Parent then ropeAtt0:Destroy() end
		local att = Instance.new("Attachment")
		att.Parent = hrp
		ropeAtt0 = att
	end
	if not ropeBeam or not ropeBeam.Parent or ropeBeam.Parent ~= hrp then
		if ropeBeam and ropeBeam.Parent then ropeBeam:Destroy() end
		local beam = Instance.new("Beam")
		beam.Attachment0 = ropeAtt0; beam.Attachment1 = ropeAtt1
		beam.Color = COL_ROPE_IDLE
		beam.Width0 = 0.45; beam.Width1 = 0.35; beam.Enabled = false
		beam.Parent = hrp
		ropeBeam = beam
	end
	return true
end

local function disableRope()
	if physState then physState.isGrappling = false end
	if ropeBeam and ropeBeam.Parent then ropeBeam.Enabled = false end
	if anchorSpark and anchorSpark.Parent then
		anchorSpark.Rate = 0
		anchorSpark.Enabled = false
	end
end

local function syncStateConfig()
	if not physState then return end
	local mask = 3 -- move + jump always unlocked for player
	if hasDash then mask += 4 end
	if hasLeap then mask += 8 end
	if hasGrapple then mask += 16 end
	physState.mask = mask
	physState.speedMult = speedMult
	physState.dashCd = P.DASH_CD * dashCdMult
	physState.dashSpeed = (physState.humanMode and 52.0 or P.DASH_SPEED) * impulseMult
	physState.dashDur = physState.humanMode and 0.22 or P.DASH_DUR
	physState.leapVel = P.LEAP_VEL * impulseMult
	physState.leapVert = 44.0 * impulseMult
	physState.leapHoriz = 14.0 * impulseMult
	physState.grappleDist = tetherBoost and 32.0 or P.GRAPPLE_DIST
	physState.grappleAccel = tetherBoost and 16.0 or P.GRAPPLE_ACCEL
	physState.dashCancel = tetherBoost
	physState.grappleResetLeap = tetherBoost
	if tetherBoost then
		physState.dashCd = math.min(physState.dashCd, 0.55 * dashCdMult)
	end
	physState.gravity = (math.abs(workspace.Gravity - 196.2) > 0.1) and (P.DEFAULT_GRAVITY * (workspace.Gravity / 196.2)) or P.DEFAULT_GRAVITY
end

local function setupCharacter(char: Model)
	setupToken += 1
	local myToken = setupToken
	teardownCharacter(nil)

	activeArc = nil; ropeAtt0 = nil; ropeBeam = nil; facingAO = nil; facingAOAtt = nil
	dashQueued = false; leapQueued = false; jumpQueued = false; grappleHeld = false
	table.clear(grappleSources)
	physAcc = 0; lastDashCount = 0; lastLeapCount = 0; lastGrapCount = 0

	local hrp = char:WaitForChild("HumanoidRootPart", 5) :: BasePart?
	local hum = char:WaitForChild("Humanoid", 5) :: Humanoid?
	if myToken ~= setupToken or not hrp or not hum or not char.Parent then return end

	-- Hand full movement authority to shared MotionController (exact same path as AI clones!)
	hum.PlatformStand = true
	hum.AutoRotate = false
	hum.UseJumpPower = false
	hum.JumpHeight = 0

	local aoAtt = hrp:FindFirstChild("MotionAOAtt")
	if not aoAtt then
		local newAtt = Instance.new("Attachment")
		newAtt.Name = "MotionAOAtt"
		newAtt.Parent = hrp
		aoAtt = newAtt
	else
		aoAtt.Name = "MotionAOAtt"
	end
	facingAOAtt = aoAtt :: Attachment
	local ao = Instance.new("AlignOrientation")
	ao.Name = "MotionFacingAO"
	ao.Mode = Enum.OrientationAlignmentMode.OneAttachment
	ao.Attachment0 = aoAtt :: Attachment
	ao.RigidityEnabled = true
	ao.MaxTorque = 1e6
	ao.Parent = hrp
	facingAO = ao

	MotionController.ensureAntiGravity(hrp)
	ensureRope(hrp)

	rigChar = char
	cacheRigJoints(char, hum)
	ensureFeedback(hrp, hum)

	table.insert(rigConns, char.DescendantAdded:Connect(function(desc)
		if rigChar == char then
			tryRegisterJoint(desc, hum)
		end
	end))
	table.insert(rigConns, char.DescendantRemoving:Connect(function(desc)
		if rigChar == char then
			unregisterJoint(desc)
		end
	end))
	table.insert(rigConns, hum:GetPropertyChangedSignal("HipHeight"):Connect(function()
		if rigChar == char and feetAtt and feetAtt.Parent and hrp and hrp.Parent then
			feetAtt.Position = Vector3.new(0, -computeFeetOffset(hrp, hum) + 0.15, 0)
		end
	end))
	table.insert(rigConns, hum.Died:Connect(function()
		resetAnimTimers()
		resetJointTransforms()
		if dashTrail and dashTrail.Parent then dashTrail.Enabled = false end
		if ropeBeam and ropeBeam.Parent then ropeBeam.Enabled = false end
		if anchorSpark and anchorSpark.Parent then
			anchorSpark.Rate = 0
			anchorSpark.Enabled = false
		end
	end))
	table.insert(rigConns, char.AncestryChanged:Connect(function(_, parent)
		if parent == nil then
			teardownCharacter(char)
		end
	end))

	physState = MotionController.newState(hrp.Position, hrp.Position + Vector3.new(0, 0, -10), {
		mask = 3,
		feetOffsetStuds = computeFeetOffset(hrp, hum),
		humanMode = true,
	})
	syncStateConfig()
	prevYawDeg = physState.yawDeg
	wasGrounded = physState.isGrounded
	_G.PlayerMotionState = physState
end

local framedOnce = false
plr.CharacterRemoving:Connect(function(char)
	teardownCharacter(char)
end)
plr.CharacterAdded:Connect(function(char)
	task.spawn(setupCharacter, char)
	if not framedOnce then
		framedOnce = true
		task.delay(0.35, function()
			if not char.Parent or plr.Character ~= char then return end
			local hrp = char:FindFirstChild("HumanoidRootPart") :: BasePart?
			local cam = workspace.CurrentCamera
			if hrp and cam and cam.CameraType == Enum.CameraType.Custom and hrp.Position.Z > 450 then
				cam.FieldOfView = 78
				cam.CFrame = CFrame.lookAt(hrp.Position + Vector3.new(0, 14.0, 26.0), Vector3.new(0, 320, 0))
				fovBase = cam.FieldOfView
				fovOffset = 0
			end
			fovReady = true
		end)
	else
		fovReady = true
	end
end)
if plr.Character then
	fovReady = true
	task.spawn(setupCharacter, plr.Character)
end

local function clearDashAndRefreshResources(st: any, refreshKit: boolean)
	if not refreshKit and st.dashDurTimer > 0 then
		st.dashCdTimer = math.max(st.dashCdTimer, st.dashCd)
	end
	st.dashDurTimer = 0
	st.humanDashVelocity = Vector3.zero
	-- A forced motion transition is not a release of a conflicting held Space.
	st.humanSupportPoint = nil
	st.humanSupportNormal = nil
	st.humanSupportGap = nil
	st.humanFollowVelocity = nil
	st.checkForGround = true
	st.gravityEnabled = true
	if refreshKit then
		st.dashCdTimer = 0
		MotionController.refreshHumanResources(st)
	end
end

LaunchPlayerRE.OnClientEvent:Connect(function(destOrVel, flightTime)
	local char = plr.Character
	local hrp = char and char:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not hrp then return end
	if typeof(flightTime) == "number" and flightTime == -1 then
		activeArc = nil; disableRope()
		hrp.CFrame = typeof(destOrVel) == "CFrame" and destOrVel or CFrame.new(destOrVel)
		hrp.AssemblyLinearVelocity = Vector3.zero
		if physState then
			physState.vel = Vector3.zero
			clearDashAndRefreshResources(physState, true)
			physState.isGrounded = false
			physState.groundGap = math.huge
			-- The next fixed tick confirms support at the new position.
		end
		MotionController.setAntiGravity(hrp, true)
	elseif typeof(flightTime) == "number" and flightTime > 0 then
		disableRope()
		if physState then
			clearDashAndRefreshResources(physState, true)
			physState.isGrounded = false
			physState.groundGap = math.huge
		end
		MotionController.setAntiGravity(hrp, false)
		local apex = math.max(36, math.min(140, (destOrVel.Y - hrp.Position.Y) * 0.35 + 28))
		local rp = RaycastParams.new(); rp.FilterType = Enum.RaycastFilterType.Exclude
		local excl: { Instance } = { char }
		local cw = workspace:FindFirstChild("CloneWorld")
		local ab = cw and cw:FindFirstChild("Abyss")
		if ab then table.insert(excl, ab) end
		rp.FilterDescendantsInstances = excl
		if workspace:Raycast(hrp.Position, (destOrVel - hrp.Position), rp) then
			apex = math.min(190, apex + 46)
		end
		activeArc = {
			startPos = hrp.Position, destPos = destOrVel,
			apexExtra = apex, dur = flightTime, elapsed = 0,
		}
	else
		activeArc = nil
		if physState then
			clearDashAndRefreshResources(physState, false)
			physState.isGrounded = false
			physState.groundGap = math.huge
			physState.vel = destOrVel / M2S
		end
		hrp.AssemblyLinearVelocity = destOrVel
	end
end)

BoostPlayerRE.OnClientEvent:Connect(function(vel, kind)
	local hrp = getHRP()
	if not hrp then return end
	if kind == "knockback" and activeArc then return end
	activeArc = nil
	if physState then
		physState.vel = vel / M2S
		physState.isGrounded = false
		physState.groundGap = math.huge
		if kind == "boost" or kind == "ring" then
			clearDashAndRefreshResources(physState, true)
		else
			clearDashAndRefreshResources(physState, false)
		end
	end
	hrp.AssemblyLinearVelocity = vel
end)

StateSyncRE.OnClientEvent:Connect(function(info)
	hasDash = info.hasDash or false; hasLeap = info.hasLeap or false
	hasGrapple = info.hasGrapple or false; tetherBoost = info.tetherBoost or false
	dashCdMult = info.dashCdMult or 1.0; impulseMult = info.impulseMult or 1.0
	speedMult = info.speedMult or 1.0
	_G.AbilityCDs.hasDash = hasDash; _G.AbilityCDs.hasLeap = hasLeap; _G.AbilityCDs.hasGrapple = hasGrapple
	syncStateConfig()
end)

local function doDash()
	if hasDash then dashQueued = true end
end
_G.TriggerDash = doDash

local function doLeap()
	if hasLeap then leapQueued = true end
end
_G.TriggerLeap = doLeap

local function doGrappleStart(source)
	if hasGrapple then
		grappleSources[source] = true
		grappleHeld = true
	end
end
local function doGrappleEnd(source)
	grappleSources[source] = nil
	local wasHeld = grappleHeld
	grappleHeld = next(grappleSources) ~= nil
	-- Only the last R/F/virtual release is a fresh edge; a release and
	-- repress between fixed ticks must still rearm the appropriate action.
	if wasHeld and not grappleHeld and physState then
		MotionController.releaseHumanGrappleInput(physState)
	end
end
_G.TriggerGrappleStart = function() doGrappleStart("virtual") end
_G.TriggerGrappleEnd = function() doGrappleEnd("virtual") end

UserInputService.JumpRequest:Connect(function()
	if not UserInputService:GetFocusedTextBox() then jumpQueued = true end
end)

-- Studio-only Camera Tour (press V in Studio to inspect 6 real in-engine Roblox POVs!)
if RunService:IsStudio() then
	local tourViews = {
		{ name = "1. Hero Establishing SE",    eye = Vector3.new(620, 290, 560),   tgt = Vector3.new(28, 220, -25) },
		{ name = "2. North Bridge Aqueduct",   eye = Vector3.new(0, 46, -240),     tgt = Vector3.new(0, 88, 0) },
		{ name = "3. T2 Aqueduct & Weir",      eye = Vector3.new(-250, 128, -380), tgt = Vector3.new(70, 72, -210) },
		{ name = "4. T3 Belfry & Arena",       eye = Vector3.new(-260, 240, 120),  tgt = Vector3.new(-86, 178, 200) },
		{ name = "5. T4 Shipyard Abyss Swing", eye = Vector3.new(165, 295, 420),   tgt = Vector3.new(245, 240, 140) },
		{ name = "6. T5 Fractured Astrolabe",  eye = Vector3.new(230, 455, 210),   tgt = Vector3.new(28, 395, 7) },
	}
	local tourIdx = 0
	UserInputService.InputBegan:Connect(function(inp, gpe)
		if gpe or inp.KeyCode ~= Enum.KeyCode.V then return end
		local cam = workspace.CurrentCamera
		if not cam then return end
		tourIdx = (tourIdx + 1) % (#tourViews + 1)
		if tourIdx == 0 then
			cam.CameraType = Enum.CameraType.Custom
		else
			local v = tourViews[tourIdx]
			cam.CameraType = Enum.CameraType.Scriptable
			cam.CFrame = CFrame.lookAt(v.eye, v.tgt)
			print("[CamTour] " .. v.name)
		end
	end)
end

UserInputService.InputBegan:Connect(function(inp, gpe)
	if gpe then return end
	if inp.KeyCode == Enum.KeyCode.B then RecallToBaseRE:FireServer(); return end
	if inp.KeyCode == Enum.KeyCode.Q then doDash()
	elseif inp.KeyCode == Enum.KeyCode.E then doLeap()
	elseif inp.KeyCode == Enum.KeyCode.R or inp.KeyCode == Enum.KeyCode.F then doGrappleStart(inp.KeyCode) end
end)

UserInputService.InputEnded:Connect(function(inp)
	if inp.KeyCode == Enum.KeyCode.R or inp.KeyCode == Enum.KeyCode.F then
		doGrappleEnd(inp.KeyCode)
	elseif inp.KeyCode == Enum.KeyCode.Space and physState and not physState.humanJumpArmed then
		-- Recognize release even if no fixed tick runs between two presses.
		-- Do not replay a JumpRequest queued during the suppressed hold.
		physState.humanJumpArmed = true
		jumpQueued = false
	end
end)

local function syncAbilityCDs()
	if not physState then return end
	local cds = _G.AbilityCDs
	cds.jumpsLeft = physState.remainingJumps
	cds.maxJumps = physState.maxJumps
	cds.isGrounded = physState.isGrounded
	cds.dashRem = physState.dashCdTimer
	cds.dashActive = physState.dashDurTimer > 0
	cds.dashCd = physState.dashCd
	cds.dashCharges = physState.dashCharges
	cds.maxDashCharges = physState.maxDashCharges
	cds.dashNeedsGround = physState.dashNeedsGround == true
	cds.dashReady = hasDash and (physState.dashDurTimer <= 0) and (physState.dashCdTimer <= 0) and ((physState.dashCharges or 0) > 0)
	cds.leapRem = physState.hasLeapt and 1.0 or 0
	cds.leapNeedsGround = physState.hasLeapt == true
	cds.leapReady = hasLeap and (not physState.hasLeapt)
	cds.hasDash = hasDash
	cds.hasLeap = hasLeap
	cds.hasGrapple = hasGrapple
	cds.grappleInRange = physState.availGrapple == true
	cds.grappleReady = hasGrapple and (physState.availGrapple == true) and (physState.canGrapple == true) and (not physState.isGrappling)
end

local actBuf = table.create(8, 0)
RunService.Heartbeat:Connect(function(dt)
	local char = plr.Character
	local hrp = char and char:FindFirstChild("HumanoidRootPart") :: BasePart?
	local hum = char and char:FindFirstChildOfClass("Humanoid")
	local cam = workspace.CurrentCamera
	if not hrp or not hum or hum.Health <= 0 or not physState or not cam then
		if ropeBeam and ropeBeam.Parent then ropeBeam.Enabled = false end
		if dashTrail and dashTrail.Parent then dashTrail.Enabled = false end
		if anchorSpark and anchorSpark.Parent then
			anchorSpark.Rate = 0
			anchorSpark.Enabled = false
		end
		return
	end

	-- Keep launch/cannon/GateReturn parabolic arcs identical to clones
	if activeArc then
		activeArc.elapsed += dt
		local t = math.clamp(activeArc.elapsed / activeArc.dur, 0, 1)
		local p = activeArc.startPos:Lerp(activeArc.destPos, t)
		p = p + Vector3.new(0, 4 * activeArc.apexExtra * t * (1 - t), 0)
		local look = cam.CFrame.LookVector
		local flatLook = Vector3.new(look.X, 0, look.Z)
		if flatLook.Magnitude < 0.05 then flatLook = Vector3.new(0, 0, -1) end
		hrp.CFrame = CFrame.new(p, p + flatLook.Unit)
		hrp.AssemblyLinearVelocity = Vector3.zero
		physState.vel = Vector3.zero
		local aDt = math.clamp(dt, 0, 0.05)
		leapAnimTimer = 0
		landTimer = 0
		trailLinger = 0
		smoothCancelFlip(aDt)
		wasGrounded = physState.isGrounded
		prevVertSpd = 0
		prevYawDeg = physState.yawDeg
		wasGrappling = false
		smoothYawRate = 0
		animLastJumpCount = physState.jumpFires
		animLastDashCount = physState.dashFires
		animLastLeapCount = physState.leapFires
		animLastGrapCount = physState.grappleFires
		if rigChar == char and rigType ~= "None" then
			local pt = tgtPose
			resetPoseTable(pt)
			pt.rootLean = -0.35 - 0.25 * math.sin(t * PI)
			pt.lShX = -0.85; pt.rShX = -0.85
			pt.lShZ = -0.35; pt.rShZ = 0.35
			pt.lHiX = 0.45; pt.rHiX = -0.35
			pt.lKnX = -0.85; pt.rKnX = -0.45
			smoothPose(1.0 - math.exp(-14.0 * aDt))
		end
		if fovReady and cam.CameraType == Enum.CameraType.Custom then
			fovBase += (BASE_FOV - fovBase) * (1.0 - math.exp(-2.5 * aDt))
			fovOffset += (0 - fovOffset) * (1.0 - math.exp(-6.0 * aDt))
			cam.FieldOfView = math.clamp(fovBase + fovOffset, MIN_FOV, MAX_FOV)
		end
		if dashTrail and dashTrail.Parent then dashTrail.Enabled = true end
		if t >= 1 then
			activeArc = nil
			trailLinger = 0.12
			clearDashAndRefreshResources(physState, false)
			physState.vel = Vector3.zero
			MotionController.setAntiGravity(hrp, true)
		end
		syncAbilityCDs()
		return
	end

	local excl: { Instance } = { char }
	local cw = workspace:FindFirstChild("CloneWorld")
	local abyss = cw and cw:FindFirstChild("Abyss")
	local at = cw and cw:FindFirstChild("ActiveTower")
	local props = at and at:FindFirstChild("InteractiveProps")
	local clones = workspace:FindFirstChild("Clones")
	if abyss then table.insert(excl, abyss) end
	if props then table.insert(excl, props) end
	if clones then table.insert(excl, clones) end
	rayParams.FilterDescendantsInstances = excl

	-- Read camera aim (exact colony_physics.hpp convention: pitch < 0 looks UP!)
	local look = cam.CFrame.LookVector
	physState.yawDeg = MotionController.wrapYawDeg(math.deg(math.atan2(look.X, look.Z)))
	physState.pitchDeg = MotionController.clampPitchDeg(math.deg(-math.asin(math.clamp(look.Y, -0.999, 0.999))))
	if facingAO and facingAO.Parent then
		facingAO.CFrame = CFrame.lookAt(Vector3.zero, MotionController.forwardFromYaw(physState.yawDeg))
	end

	-- Read WASD / arrows / mobile thumbstick into camera-relative (fwd, strafe)
	local fwdIn, strIn = 0, 0
	if not UserInputService:GetFocusedTextBox() then
		if UserInputService:IsKeyDown(Enum.KeyCode.W) or UserInputService:IsKeyDown(Enum.KeyCode.Up) then fwdIn += 1 end
		if UserInputService:IsKeyDown(Enum.KeyCode.S) or UserInputService:IsKeyDown(Enum.KeyCode.Down) then fwdIn -= 1 end
		if UserInputService:IsKeyDown(Enum.KeyCode.D) or UserInputService:IsKeyDown(Enum.KeyCode.Right) then strIn += 1 end
		if UserInputService:IsKeyDown(Enum.KeyCode.A) or UserInputService:IsKeyDown(Enum.KeyCode.Left) then strIn -= 1 end
	end
	if fwdIn == 0 and strIn == 0 and hum.MoveDirection.Magnitude > 0.05 then
		local mdFlat = Vector3.new(hum.MoveDirection.X, 0, hum.MoveDirection.Z)
		if mdFlat.Magnitude > 0.05 then
			local stickMag = math.clamp(mdFlat.Magnitude, 0, 1)
			local md = mdFlat.Unit * stickMag
			fwdIn = md:Dot(MotionController.forwardFromYaw(physState.yawDeg))
			strIn = md:Dot(MotionController.worldRightFromYaw(physState.yawDeg))
		end
	end

	-- Fixed 50 Hz stepping matching col::FIXED_DT (0.02s) identically to AI clones!
	physState.gravity = (math.abs(workspace.Gravity - 196.2) > 0.1) and (P.DEFAULT_GRAVITY * (workspace.Gravity / 196.2)) or P.DEFAULT_GRAVITY
	physAcc = math.min(physAcc + dt, 0.12)
	local stepped = false
	while physAcc >= P.FIXED_DT do
		stepped = true
		physAcc -= P.FIXED_DT
		local rawSpaceHeld = UserInputService:IsKeyDown(Enum.KeyCode.Space)
		local jumpIn = not UserInputService:GetFocusedTextBox() and (jumpQueued or rawSpaceHeld)
		actBuf[1] = fwdIn
		actBuf[2] = strIn
		actBuf[3] = 0
		actBuf[4] = 0
		actBuf[5] = jumpIn and 1 or -1
		actBuf[6] = dashQueued and 1 or -1
		actBuf[7] = leapQueued and 1 or -1
		actBuf[8] = grappleHeld and 1 or -1
		jumpQueued = false; dashQueued = false; leapQueued = false
		MotionController.stepTick(physState, actBuf, hrp, rayParams, { skipYawPitch = true, contactDt = dt, humanJumpHeld = rawSpaceHeld })
	end
	if not stepped then
		MotionController.refreshHumanGroundCommand(physState, hrp, rayParams, dt)
	end

	if physState.dashFires > lastDashCount then
		lastDashCount = physState.dashFires
		AbilityUseRE:FireServer("dash")
	end
	if physState.leapFires > lastLeapCount then
		lastLeapCount = physState.leapFires
		AbilityUseRE:FireServer("leap")
	end
	if physState.grappleFires > lastGrapCount then
		lastGrapCount = physState.grappleFires
		AbilityUseRE:FireServer("grapple")
	end

	if physState.isGrappling and ensureRope(hrp) and ropeBeam then
		ropeAtt1.WorldPosition = physState.grappleAnchor * M2S
		ropeBeam.Enabled = true
	elseif ropeBeam then
		ropeBeam.Enabled = false
	end

	-- Procedural R15/R6 character animation & tactile feedback (strictly read-only on physState)
	if rigChar == char then
		updateAnimAndFeedback(dt, hrp, hum, cam)
	end

	syncAbilityCDs()
end)

-- Write procedural Motor6D.Transform in Stepped so it cleanly overrides Animator right before physics/render.
RunService.Stepped:Connect(function()
	local char = plr.Character
	if not char or not char.Parent or rigChar ~= char or rigType == "None" then
		return
	end
	local hrp = char:FindFirstChild("HumanoidRootPart") :: BasePart?
	local hum = char:FindFirstChildOfClass("Humanoid")
	if not hrp or not hum or hum.Health <= 0 then
		return
	end
	applyPoseToRig()
end)
