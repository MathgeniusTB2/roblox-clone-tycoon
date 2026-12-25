--!strict
-- Human player movement driven by the EXACT SAME MotionController.stepTick physics kernel as AI clones!
-- Matches grapple-colony/src/colony_physics.hpp 1:1 (asymmetric rise/fall gravity via anti-grav VectorForce,
-- coyote time, double-jump, zero-g dash, auto-lift leap, edge-triggered spring grapple, dash-cancel & leap-reset).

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

local activeArc = nil
local hasDash, hasLeap, hasGrapple, tetherBoost = false, false, false, false
local dashCdMult, impulseMult, speedMult = 1.0, 1.0, 1.0
local dashQueued, leapQueued, jumpQueued, grappleHeld = false, false, false, false
local physState: any = nil
local facingAO: AlignOrientation? = nil
local physAcc = 0
local lastDashCount, lastLeapCount, lastGrapCount = 0, 0, 0

_G.AbilityCDs = { dashRem = 0, leapRem = 0, hasDash = false, hasLeap = false, hasGrapple = false, grappleReady = false }

local ropeAtt0: Attachment? = nil
local ropeAtt1 = Instance.new("Attachment", workspace.Terrain)
local ropeBeam: Beam? = nil

local rayParams = RaycastParams.new()
rayParams.FilterType = Enum.RaycastFilterType.Exclude
rayParams.RespectCanCollide = true

local function getHRP(): BasePart?
	local ch = plr.Character
	return ch and ch:FindFirstChild("HumanoidRootPart") :: BasePart?
end

local function ensureRope(hrp: BasePart): boolean
	if not hrp or not hrp.Parent then return false end
	if not ropeAtt0 or not ropeAtt0.Parent or ropeAtt0.Parent ~= hrp then
		if ropeAtt0 and ropeAtt0.Parent then ropeAtt0:Destroy() end
		ropeAtt0 = Instance.new("Attachment", hrp)
	end
	if not ropeBeam or not ropeBeam.Parent or ropeBeam.Parent ~= hrp then
		if ropeBeam and ropeBeam.Parent then ropeBeam:Destroy() end
		ropeBeam = Instance.new("Beam", hrp)
		ropeBeam.Attachment0 = ropeAtt0; ropeBeam.Attachment1 = ropeAtt1
		ropeBeam.Color = ColorSequence.new(Color3.fromRGB(255, 76, 48))
		ropeBeam.Width0 = 0.45; ropeBeam.Width1 = 0.35; ropeBeam.Enabled = false
	end
	return true
end

local function disableRope()
	if physState then physState.isGrappling = false end
	if ropeBeam and ropeBeam.Parent then ropeBeam.Enabled = false end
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
	physState.dashSpeed = P.DASH_SPEED * impulseMult
	physState.leapVel = P.LEAP_VEL * impulseMult
	physState.grappleDist = tetherBoost and 32.0 or P.GRAPPLE_DIST
	physState.grappleAccel = tetherBoost and 16.0 or P.GRAPPLE_ACCEL
	physState.dashCancel = tetherBoost
	physState.grappleResetLeap = tetherBoost
	if tetherBoost then
		physState.dashCd = math.min(physState.dashCd, 0.55 * dashCdMult)
	end
	physState.gravity = (workspace.Gravity < 190) and (P.DEFAULT_GRAVITY * (workspace.Gravity / 196.2)) or P.DEFAULT_GRAVITY
end

local function computeFeetOffset(hrp: BasePart, hum: Humanoid): number
	if hum.HipHeight > 0.1 then
		return hrp.Size.Y * 0.5 + hum.HipHeight
	end
	-- R6 fallback (legs are 2.0 studs below Torso/HRP)
	return hrp.Size.Y * 0.5 + 2.0
end

local function setupCharacter(char: Model)
	activeArc = nil; ropeAtt0 = nil; ropeBeam = nil; facingAO = nil
	dashQueued = false; leapQueued = false; jumpQueued = false; grappleHeld = false
	physAcc = 0; lastDashCount = 0; lastLeapCount = 0; lastGrapCount = 0

	local hrp = char:WaitForChild("HumanoidRootPart", 5) :: BasePart?
	local hum = char:WaitForChild("Humanoid", 5) :: Humanoid?
	if not hrp or not hum then return end

	-- Hand full movement authority to shared MotionController (exact same path as AI clones!)
	hum.PlatformStand = true
	hum.AutoRotate = false
	hum.UseJumpPower = false
	hum.JumpHeight = 0

	local aoAtt = hrp:FindFirstChild("MotionAOAtt") or Instance.new("Attachment", hrp)
	aoAtt.Name = "MotionAOAtt"
	local ao = Instance.new("AlignOrientation", hrp)
	ao.Name = "MotionFacingAO"
	ao.Mode = Enum.OrientationAlignmentMode.OneAttachment
	ao.Attachment0 = aoAtt :: Attachment
	ao.RigidityEnabled = true
	ao.MaxTorque = 1e6
	facingAO = ao

	MotionController.ensureAntiGravity(hrp)
	ensureRope(hrp)
	physState = MotionController.newState(hrp.Position, hrp.Position + Vector3.new(0, 0, -10), {
		mask = 3,
		feetOffsetStuds = computeFeetOffset(hrp, hum),
	})
	syncStateConfig()
	_G.PlayerMotionState = physState
end

local framedOnce = false
plr.CharacterAdded:Connect(function(char)
	task.spawn(setupCharacter, char)
	if not framedOnce then
		framedOnce = true
		task.delay(0.35, function()
			local hrp = char:FindFirstChild("HumanoidRootPart") :: BasePart?
			local cam = workspace.CurrentCamera
			if hrp and cam and hrp.Position.Z > 450 then
				cam.FieldOfView = 78
				cam.CFrame = CFrame.lookAt(hrp.Position + Vector3.new(0, 14.0, 26.0), Vector3.new(0, 320, 0))
			end
		end)
	end
end)
if plr.Character then task.spawn(setupCharacter, plr.Character) end

LaunchPlayerRE.OnClientEvent:Connect(function(destOrVel, flightTime)
	local char = plr.Character
	local hrp = char and char:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not hrp then return end
	if typeof(flightTime) == "number" and flightTime == -1 then
		activeArc = nil; disableRope()
		hrp.CFrame = typeof(destOrVel) == "CFrame" and destOrVel or CFrame.new(destOrVel)
		hrp.AssemblyLinearVelocity = Vector3.zero
		if physState then physState.vel = Vector3.zero; physState.dashDurTimer = 0 end
		MotionController.setAntiGravity(hrp, true)
	elseif typeof(flightTime) == "number" and flightTime > 0 then
		disableRope()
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
		if physState then physState.vel = destOrVel / M2S end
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
		if kind == "boost" or kind == "ring" then
			physState.dashCdTimer = 0
			physState.hasLeapt = false
			physState.remainingJumps = physState.maxJumps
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

local function doGrappleStart()
	if hasGrapple then grappleHeld = true end
end
local function doGrappleEnd()
	grappleHeld = false
end
_G.TriggerGrappleStart = doGrappleStart
_G.TriggerGrappleEnd = doGrappleEnd

UserInputService.JumpRequest:Connect(function()
	jumpQueued = true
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
	elseif inp.KeyCode == Enum.KeyCode.R or inp.KeyCode == Enum.KeyCode.F then doGrappleStart() end
end)

UserInputService.InputEnded:Connect(function(inp)
	if inp.KeyCode == Enum.KeyCode.R or inp.KeyCode == Enum.KeyCode.F then
		doGrappleEnd()
	end
end)

local actBuf = table.create(8, 0)
RunService.Heartbeat:Connect(function(dt)
	local char = plr.Character
	local hrp = char and char:FindFirstChild("HumanoidRootPart") :: BasePart?
	local hum = char and char:FindFirstChildOfClass("Humanoid")
	local cam = workspace.CurrentCamera
	if not hrp or not hum or hum.Health <= 0 or not physState or not cam then
		if ropeBeam then ropeBeam.Enabled = false end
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
		if t >= 1 then
			activeArc = nil
			MotionController.setAntiGravity(hrp, true)
		end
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
		local md = Vector3.new(hum.MoveDirection.X, 0, hum.MoveDirection.Z).Unit
		fwdIn = md:Dot(MotionController.forwardFromYaw(physState.yawDeg))
		strIn = md:Dot(MotionController.rightFromYaw(physState.yawDeg))
	end

	-- Fixed 50 Hz stepping matching col::FIXED_DT (0.02s) identically to AI clones!
	physState.gravity = (workspace.Gravity < 190) and (P.DEFAULT_GRAVITY * (workspace.Gravity / 196.2)) or P.DEFAULT_GRAVITY
	physAcc = math.min(physAcc + dt, 0.12)
	while physAcc >= P.FIXED_DT do
		physAcc -= P.FIXED_DT
		local jumpIn = jumpQueued or (not UserInputService:GetFocusedTextBox() and UserInputService:IsKeyDown(Enum.KeyCode.Space))
		actBuf[1] = fwdIn
		actBuf[2] = strIn
		actBuf[3] = 0
		actBuf[4] = 0
		actBuf[5] = jumpIn and 1 or -1
		actBuf[6] = dashQueued and 1 or -1
		actBuf[7] = leapQueued and 1 or -1
		actBuf[8] = grappleHeld and 1 or -1
		jumpQueued = false; dashQueued = false; leapQueued = false
		MotionController.stepTick(physState, actBuf, hrp, rayParams, { skipYawPitch = true })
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

	_G.AbilityCDs.dashRem = physState.dashCdTimer
	_G.AbilityCDs.leapRem = physState.hasLeapt and 1.0 or 0
	_G.AbilityCDs.grappleReady = physState.availGrapple
end)
