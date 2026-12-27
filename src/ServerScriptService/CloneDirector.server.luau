--!strict
-- Apex Clone Tycoon v3: RL CloneDirector sharing the EXACT MotionController.stepTick physics as the Player!
--   - Runs real baked RX 6900 XT .col1 policies (jumper, dasher, leaper, grappler, apex) via PolicyRunner:infer
--   - NO fake parabolic room-crossing arcs during normal play! Uses only the SAME launch/return pads the player rides
--   - Anti-gravity VectorForce cancels Roblox symmetric gravity so rise/fall/dash/leap/grapple match 1:1
--   - Root-cause checkpoint recovery: entrance-closest room selection, stall/timeout detection,
--     to_pad/doorwalk alternating jump/unstick recovery, wrong-tier drop recovery, and bounded recoveryCount cap
--   - Zero dead-clone leak on Abyss floor death (KillClonePart + feet <= killY + 0.6), world swap, or timeout

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local GameConfig = require(ReplicatedStorage.Shared.GameConfig)
local PolicyRunner = require(ReplicatedStorage.Shared.PolicyRunner)
local MotionController = require(ReplicatedStorage.Shared.MotionController)
local PoliciesFolder = ReplicatedStorage:WaitForChild("Policies")

local P = GameConfig.PHYSICS
local M2S = GameConfig.M_TO_STUDS
local S2M = GameConfig.STUDS_TO_M

local STALL_CONFIG = {
	to_pad = { window = 2.0, minMove = 3.0, maxTime = 9.0 },
	doorwalk = { window = 2.0, minMove = 2.5, maxTime = 8.5 },
	ai = { window = 2.5, minMove = 3.0, maxTimeBase = 16.0, maxTimePerTier = 1.5 },
}
-- On Tier 1 (y=24..28), tierFloorY - 26.0 is below killY + 0.6 (2.6), so T1 hits Abyss death first while T2..T5 catch wrong-tier drops.
local DROP_BELOW_TIER_STUDS = 26.0
local DROP_GRACE_SEC = 0.6
local MAX_RECOVERIES = 3
local UNSTICK_HOLD_SEC = 0.85
local UNSTICK_LATERAL = 0.70
local MAX_TO_PAD_UNSTICK_ATTEMPTS = 2

local Runners = {}
local loadedNames = {}
for archId, arch in pairs(GameConfig.ARCHETYPES) do
	local mod = PoliciesFolder:FindFirstChild(arch.policyName)
	if mod then
		local ok, runner = pcall(function() return PolicyRunner.new(require(mod)) end)
		if ok and runner then Runners[archId] = runner; table.insert(loadedNames, archId)
		else warn("[CloneDirector] Failed loading policy " .. arch.policyName .. ": " .. tostring(runner)) end
	end
end
print("[CloneDirector] Loaded " .. #loadedNames .. " policies: " .. table.concat(loadedNames, ", "))

local clonesFolder = workspace:FindFirstChild("Clones") or Instance.new("Folder", workspace)
clonesFolder.Name = "Clones"
local activeClones = {}
local cloneByModel = {}

local function getSpec(st)
	local sid = (st and st.chamberSpec) or "balanced"
	return GameConfig.CHAMBER_SPECS[sid] or GameConfig.CHAMBER_SPECS.balanced
end

local function emitWaterDeath(pos)
	local burst = Instance.new("Part", workspace)
	burst.Anchored = true; burst.CanCollide = false; burst.Transparency = 1
	burst.CFrame = CFrame.new(pos)
	local pe = Instance.new("ParticleEmitter", burst)
	pe.Color = ColorSequence.new({
		ColorSequenceKeypoint.new(0, Color3.fromRGB(235, 248, 255)),
		ColorSequenceKeypoint.new(1, Color3.fromRGB(68, 188, 232)),
	})
	pe.Rate = 0; pe.Speed = NumberRange.new(12, 26); pe.Lifetime = NumberRange.new(0.45, 0.85)
	pe.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1.8), NumberSequenceKeypoint.new(1, 0) })
	pe:Emit(20)
	task.delay(1.1, function() if burst and burst.Parent then burst:Destroy() end end)
end

local function killCloneEntry(c, idxOpt)
	if not c or c.dead then return end
	c.dead = true
	if idxOpt and activeClones[idxOpt] == c then
		table.remove(activeClones, idxOpt)
	else
		for idx = #activeClones, 1, -1 do
			if activeClones[idx] == c then
				table.remove(activeClones, idx)
				break
			end
		end
	end
	if c.root and c.root.Parent then
		-- A dying arc need not become eligible for automatic client ownership.
		emitWaterDeath(c.root.Position)
	end
	if c.model then
		cloneByModel[c.model] = nil
		c.model:Destroy()
	end
	if c.st and c.st.chamber and c.st.chamber.active then
		local chAct = c.st.chamber.active
		for i = #chAct, 1, -1 do
			if chAct[i] == c then
				table.remove(chAct, i)
				break
			end
		end
		c.st.armyCount = #chAct
	end
end

_G.KillClonePart = function(hitPart)
	if not hitPart then return end
	local m = hitPart:FindFirstAncestorOfClass("Model")
	if not m then return end
	local c = cloneByModel[m]
	if c then
		local foundIdx = nil
		for idx = #activeClones, 1, -1 do
			if activeClones[idx] == c then
				foundIdx = idx
				break
			end
		end
		killCloneEntry(c, foundIdx)
	elseif m.Parent == clonesFolder then
		emitWaterDeath(hitPart.Position)
		m:Destroy()
	end
end

_G.OnWorldSwapped = function()
	for i = #activeClones, 1, -1 do
		local c = activeClones[i]
		c.dead = true
		if c.model then
			cloneByModel[c.model] = nil
			c.model:Destroy()
		end
		table.remove(activeClones, i)
	end
	for _, child in ipairs(clonesFolder:GetChildren()) do
		if child:IsA("Model") then
			cloneByModel[child] = nil
			child:Destroy()
		end
	end
	local ts = _G.TycoonState
	if ts then
		for _, st in pairs(ts) do
			if st.chamber then
				st.chamber.active = {}
				st.chamber.lastSpawn = -99
			end
			st.armyCount = 0
		end
	end
end

local function getRoomLandingPos(room)
	return room and (room.landing or room.clearPos or room.policyGoal) or nil
end

local function findEntranceRoomIndex(list, destPos)
	if not list or #list == 0 then return 1 end
	if not destPos then return 1 end
	local bestIdx = 1
	local bestDist = math.huge
	for idx, room in ipairs(list) do
		local anchor = getRoomLandingPos(room)
		if anchor then
			local d = (anchor - destPos).Magnitude
			if d < bestDist then
				bestDist = d
				bestIdx = idx
			end
		end
	end
	return bestIdx
end

local function distBetween(a, b, flatOnly)
	if flatOnly then
		return Vector3.new(b.X - a.X, 0, b.Z - a.Z).Magnitude
	end
	return (b - a).Magnitude
end

local function resetProgressWindow(c, pos, goalPosOpt, flatOnly)
	c.progressAnchor = pos
	c.progressTimer = 0
	c.bestGoalDist = goalPosOpt and distBetween(pos, goalPosOpt, flatOnly) or math.huge
	c.stallActive = false
	c.unstickSide = 0
	c.unstickTimer = 0
	c.unstickAttempts = 0
end

local function updateStallState(c, pos, goalPosOpt, dt, windowSec, minMoveStuds, flatOnly)
	if not c.progressAnchor then
		resetProgressWindow(c, pos, goalPosOpt, flatOnly)
		return false
	end
	local moved = distBetween(c.progressAnchor, pos, flatOnly)
	local improvedGoal = false
	if goalPosOpt then
		local gDist = distBetween(pos, goalPosOpt, flatOnly)
		if gDist < (c.bestGoalDist - minMoveStuds) then
			c.bestGoalDist = gDist
			improvedGoal = true
		end
	end
	if moved >= minMoveStuds or improvedGoal then
		c.progressAnchor = pos
		c.progressTimer = 0
		c.stallActive = false
		return false
	end
	c.progressTimer = (c.progressTimer or 0) + dt
	if c.progressTimer >= windowSec then
		c.stallActive = true
		return true
	end
	return false
end

local function getTierFloorY(tier, targetRoom)
	if targetRoom and targetRoom.landing then
		return targetRoom.landing.Y
	end
	if targetRoom and targetRoom.clearPos then
		return targetRoom.clearPos.Y
	end
	local tierDef = GameConfig.WORLD_TIERS and GameConfig.WORLD_TIERS[tier]
	if tierDef and type(tierDef.y) == "number" then
		return tierDef.y
	end
	return nil
end

local function checkWrongTierDrop(c, dt)
	local tierFloorY = getTierFloorY(c.targetTier, c.targetRoom)
	local feetY = c.root.Position.Y - c.motion.feetOffsetStuds
	if tierFloorY and feetY < (tierFloorY - DROP_BELOW_TIER_STUDS) then
		c.dropTimer = (c.dropTimer or 0) + dt
		return c.dropTimer >= DROP_GRACE_SEC
	end
	c.dropTimer = 0
	return false
end

local function pickNextMazeRoom(c)
	local cw = _G.CurrentWorld
	local tier = c.targetTier or c.arch.tierAccess or 1
	local list = cw and cw.blocksByTier and cw.blocksByTier[tier]
	if not list or #list == 0 then return nil end
	local idx = c.roomSeqIdx or 1
	if idx > #list then idx = 1 end
	c.roomSeqIdx = idx
	return list[idx]
end

-- A scripted arc interrupts the Dash timer before normal expiry.
-- Cancel the whole movement state, not just the timer, so gravity/grounding
-- cannot remain disabled after landing at a checkpoint.
local function resetArcMotion(motion)
	if not motion then return end
	motion.isGrappling = false
	motion.canGrapple = true
	motion.canUngrapple = false
	motion.availGrapple = false
	motion.vel = Vector3.zero
	motion.oldVel = Vector3.zero
	motion.dashDurTimer = 0
	motion.dashCdTimer = 0
	motion.checkForGround = true
	motion.gravityEnabled = true
	motion.isGrounded = false
	motion.jumpTimer = 0
	motion.coyoteTimer = 0
	motion.hasLeapt = false
	motion.remainingJumps = motion.maxJumps
end

local rayParams = RaycastParams.new()
rayParams.FilterType = Enum.RaycastFilterType.Exclude
rayParams.RespectCanCollide = true

local function refreshRayParams()
	local excl = { clonesFolder }
	local cloneWorld = workspace:FindFirstChild("CloneWorld")
	local abyss = cloneWorld and cloneWorld:FindFirstChild("Abyss")
	local activeTower = cloneWorld and cloneWorld:FindFirstChild("ActiveTower")
	local props = activeTower and activeTower:FindFirstChild("InteractiveProps")
	if abyss then table.insert(excl, abyss) end
	if props then table.insert(excl, props) end
	for _, plr in ipairs(Players:GetPlayers()) do
		if plr.Character then table.insert(excl, plr.Character) end
	end
	rayParams.FilterDescendantsInstances = excl
end

-- Match the player's default cannon arc; explicit short recovery/return
-- arcs retain their own heights. Exclude actors, Abyss, and non-colliding props.
local function launchApexExtra(c, fromPos, destPos)
	local apex = math.max(36, math.min(140, (destPos.Y - fromPos.Y) * 0.35 + 28))
	refreshRayParams()
	local delta = destPos - fromPos
	if delta.Magnitude > 0.01 and workspace:Raycast(fromPos, delta, rayParams) then
		apex = math.min(190, apex + 46)
	end
	return apex
end

local function chooseLaunchPad(baseFolder, kitTier)
	if not baseFolder then return nil, 1 end
	for tier = math.clamp(kitTier or 1, 1, 5), 2, -1 do
		local cannon = baseFolder:FindFirstChild("Launcher_T" .. tier)
		if cannon and cannon:IsA("BasePart") then return cannon, tier end
	end
	local pad = baseFolder:FindFirstChild("CloneJumpPad")
	if pad and pad:IsA("BasePart") then return pad, 1 end
	return nil, 1
end

-- Unanchoring a lone assembly resets manual ownership to automatic in Roblox;
-- always re-assert server authority on every valid unanchored root.
local function restoreServerNetworkOwnership(root, model)
	local ok, serverOwned = pcall(function()
		if not root or not model or not root.Parent or not model.Parent
			or not root:IsDescendantOf(model) or not root:IsDescendantOf(workspace) then return false end
		root.Anchored = false
		local assemblyRoot = root.AssemblyRootPart
		if not assemblyRoot or not assemblyRoot:IsDescendantOf(model) or not root:CanSetNetworkOwnership() then return false end
		root:SetNetworkOwner(nil)
		return root:GetNetworkOwnershipAuto() == false and root:GetNetworkOwner() == nil
	end)
	if not ok or serverOwned ~= true then
		warn("[CloneDirector] Unable to establish server network ownership")
		return false
	end
	return true
end

-- Shared scripted Boost/Launch/Return pads and bounded recovery arcs.
local function startPadArc(c, destPos, dur, apexExtraOpt)
	if not c or not c.root or not c.root.Parent then return end
	local pos = c.root.Position
	local flatF = Vector3.new(destPos.X - pos.X, 0, destPos.Z - pos.Z)
	local d = math.clamp(dur or 0.75, 0.45, 2.9)
	MotionController.setAntiGravity(c.root, false)
	if c.root and c.root.Parent then
		c.root.Anchored = true
	end
	if c.beam and c.beam.Parent then c.beam.Enabled = false end
	resetArcMotion(c.motion)
	c.arc = {
		startPos = pos, destPos = destPos,
		apexExtra = apexExtraOpt or launchApexExtra(c, pos, destPos),
		dur = d, elapsed = 0,
		spdEst = (destPos - pos).Magnitude / d,
		look = (flatF.Magnitude > 0.5) and flatF.Unit or Vector3.new(0, 0, -1),
	}
end

-- Shared Cannon / Launch Pad firing path for clones (mirrors Launcher_T{n} player duration & S target!)
local function launchCloneToTier(c, targetTier, originPosOpt, preserveLifeOpt)
	if not c or c.dead or c.arc or c.mode == "launching" or not c.root or not c.root.Parent then return false end
	local firstLaunch = c.mode == "to_pad"
	local tier = math.clamp(targetTier or c.arch.tierAccess or 1, 1, math.clamp(c.arch.tierAccess or 1, 1, 5))
	local destPos = (_G.GetTierEntrancePos and _G.GetTierEntrancePos(tier)) or Vector3.new(0, 28, 0)
	-- Compute flight duration from the actual actor, as the player does.
	-- Keep originPosOpt in the signature for existing cannon call sites.
	local orig = c.root.Position
	local dur = math.clamp((destPos - orig).Magnitude / 250.0, 1.0, 2.9)
	local cw = _G.CurrentWorld
	local tierList = cw and cw.blocksByTier and cw.blocksByTier[tier]
	local bestIdx = findEntranceRoomIndex(tierList, destPos)
	c.mode = "launching"
	c.targetTier = tier
	c.roomSeqIdx = bestIdx
	c.targetRoom = (tierList and tierList[bestIdx]) or nil
	c.nextRoom = nil
	c.t5WpDone = false
	c.roomTimer = 0
	c.dropTimer = 0
	if not preserveLifeOpt and firstLaunch then
		c.life = c.maxLife
	end
	resetProgressWindow(c, orig, destPos, false)
	if c.model then
		c.model:SetAttribute("Tier", tier)
	end
	startPadArc(c, destPos, dur)
	return true
end

local function recoverClone(c, idx, targetTier, viaEntrance)
	if not c or c.dead or not c.root or not c.root.Parent then
		killCloneEntry(c, idx)
		return "despawned"
	end
	c.recoveryCount = (c.recoveryCount or 0) + 1
	c.dropTimer = 0
	c.stallActive = false
	if c.recoveryCount > MAX_RECOVERIES then
		killCloneEntry(c, idx)
		return "despawned"
	end
	local tier = math.clamp(targetTier or c.targetTier or c.arch.tierAccess or 1, 1, math.clamp(c.arch.tierAccess or 1, 1, 5))
	local cw = _G.CurrentWorld
	local list = cw and cw.blocksByTier and cw.blocksByTier[tier]
	local checkpointIdx = c.roomSeqIdx or 1
	local checkpoint = list and list[checkpointIdx]
	local landing = c.mode ~= "to_pad" and checkpoint == c.targetRoom
		and checkpoint and (checkpoint.policyGoal or checkpoint.clearPos) and checkpoint.landing or nil
	if landing and not viaEntrance then
		-- Retry the actual failed checkpoint, not an already cleared room
		-- at the tier entrance. Keep the attempt budget and remaining life.
		local dest = landing + Vector3.new(0, 2, 0)
		c.mode = "launching"
		c.nextRoom = nil
		c.roomTimer = 0
		resetProgressWindow(c, c.root.Position, dest, false)
		startPadArc(c, dest, math.clamp((dest - c.root.Position).Magnitude / 250.0, 0.85, 2.9))
		return "relaunched"
	end
	if not launchCloneToTier(c, tier, c.root.Position, true) then
		killCloneEntry(c, idx)
		return "despawned"
	end
	if landing and checkpoint ~= c.targetRoom then
		-- A wrong-tier drop must return via tier S, but do not re-clear
		-- earlier rooms for rewards/lifetime. Resume the failed checkpoint.
		c.roomSeqIdx = checkpointIdx
		c.nextRoom = checkpoint
		c.mode = "returning"
	end
	return "relaunched"
end

_G.LaunchCloneToTier = function(cloneModel, targetTier, originPosOpt)
	local c = cloneModel and cloneByModel[cloneModel] or nil
	if not c or type(targetTier) ~= "number" or targetTier < 2 or targetTier > (c.arch.tierAccess or 1) then return false end
	-- External touches must originate at this clone owner's cannon.
	local ownBase = c.st and c.st.baseFolder
	local ownCannon = ownBase and ownBase:FindFirstChild("Launcher_T" .. targetTier)
	if not ownCannon or not ownCannon:IsA("BasePart") or typeof(originPosOpt) ~= "Vector3"
		or (ownCannon.Position - originPosOpt).Magnitude > 0.01
		or not c.root or not c.root.Parent
		or (c.root.Position - ownCannon.Position).Magnitude > 16.0 then return false end
	return launchCloneToTier(c, targetTier, originPosOpt, false)
end

local function spawnClone(st)
	local ch = st.chamber
	local arch = GameConfig.ARCHETYPES[ch.archetype]
	if not arch or not st.baseFolder then return end
	local spec = getSpec(st)
	local launchPad, initialTier = chooseLaunchPad(st.baseFolder, arch.tierAccess or 1)
	if not launchPad then return end

	local model = Instance.new("Model")
	model.Name = (st.ownerName or "Player") .. "_" .. arch.displayName
	model:SetAttribute("OwnerUserId", st.player and st.player.UserId or 0)
	model:SetAttribute("Archetype", arch.displayName)
	model:SetAttribute("Tier", initialTier)

	local root = Instance.new("Part", model)
	root.Name = "HumanoidRootPart"; root.Size = Vector3.new(2.2, 3.0, 1.3)
	root.Color = arch.color; root.Material = Enum.Material.SmoothPlastic; root.CanCollide = true
	root.CustomPhysicalProperties = PhysicalProperties.new(1.0, 0.0, 0.0, 100.0, 100.0)

	local vat = st.baseFolder:FindFirstChild("CloneChamberVat")
	local spawnPart = st.baseFolder:FindFirstChild("Spawn")
	local baseOrigin = (vat and vat.Position) or (spawnPart and spawnPart.Position) or Vector3.new(0, 23.5, 0)
	local floorY = st.baseFolder:FindFirstChild("Floor") and (st.baseFolder.Floor.Position.Y + 3.2) or 23.5
	local spPos = Vector3.new(baseOrigin.X + math.random(-5, 5), floorY, baseOrigin.Z + math.random(-5, 5))
	root.CFrame = CFrame.lookAt(spPos, Vector3.new(0, spPos.Y, 0))
	model.PrimaryPart = root

	local head = Instance.new("Part", model)
	head.Name = "Head"; head.Size = Vector3.new(1.5, 1.5, 1.5); head.Shape = Enum.PartType.Ball
	head.Color = Color3.fromRGB(240, 242, 248); head.Material = Enum.Material.SmoothPlastic
	head.CanCollide = false; head.Massless = true; head.CFrame = root.CFrame * CFrame.new(0, 2.2, 0)
	local w1 = Instance.new("WeldConstraint", head); w1.Part0 = root; w1.Part1 = head

	local visor = Instance.new("Part", model)
	visor.Name = "Visor"; visor.Size = Vector3.new(1.1, 0.45, 0.4)
	visor.Color = spec.color; visor.Material = Enum.Material.Neon
	visor.CanCollide = false; visor.Massless = true; visor.CFrame = root.CFrame * CFrame.new(0, 2.2, -0.65)
	local w2 = Instance.new("WeldConstraint", visor); w2.Part0 = root; w2.Part1 = visor

	local attCenter = Instance.new("Attachment", root)
	local ao = Instance.new("AlignOrientation", root)
	ao.Mode = Enum.OrientationAlignmentMode.OneAttachment
	ao.Attachment0 = attCenter; ao.RigidityEnabled = true; ao.MaxTorque = 1e6

	local bb = Instance.new("BillboardGui", head)
	bb.Size = UDim2.new(0, 52, 0, 8); bb.StudsOffset = Vector3.new(0, 1.8, 0)
	local bg = Instance.new("Frame", bb); bg.Size = UDim2.fromScale(1, 1); bg.BackgroundColor3 = Color3.fromRGB(16, 20, 28)
	local fill = Instance.new("Frame", bg); fill.Size = UDim2.fromScale(1, 1); fill.BackgroundColor3 = arch.color

	local a0 = Instance.new("Attachment", root); a0.Position = Vector3.new(0, 1.1, 0)
	local a1 = Instance.new("Attachment", root); a1.Position = Vector3.new(0, -1.1, 0)
	local trail = Instance.new("Trail", root)
	trail.Attachment0 = a0; trail.Attachment1 = a1
	trail.Color = ColorSequence.new(spec.color); trail.Lifetime = 0.45
	trail.Transparency = NumberSequence.new(0.1, 1.0)

	local ropeAtt = Instance.new("Attachment", workspace.Terrain)
	model.Destroying:Connect(function()
		if ropeAtt and ropeAtt.Parent then ropeAtt:Destroy() end
	end)
	local beam = Instance.new("Beam", root)
	beam.Attachment0 = a0; beam.Attachment1 = ropeAtt
	beam.Color = ColorSequence.new(Color3.fromRGB(255, 68, 48))
	beam.Width0 = 0.4; beam.Width1 = 0.28; beam.Enabled = false

	model.Parent = clonesFolder
	if not restoreServerNetworkOwnership(root, model) then
		if ropeAtt.Parent then ropeAtt:Destroy() end
		model:Destroy()
		return
	end
	MotionController.ensureAntiGravity(root)

	local maxLife = arch.baseLifetime * (st.lifeMult or 1.0) * spec.life
	local runner = Runners[arch.id]
	local entryPos = (_G.GetTierEntrancePos and _G.GetTierEntrancePos(initialTier)) or Vector3.new(0, 28, 0)
	local baseGrapDist = arch.grappleDist or P.GRAPPLE_DIST
	local motion = MotionController.newState(root.Position, entryPos, {
		mask = arch.mask,
		dashCancel = arch.dashCancel,
		grappleResetLeap = arch.grappleResetLeap,
		grappleDist = ((st.tetherBoost and baseGrapDist * 1.45) or baseGrapDist) * spec.tether,
		grappleAccel = arch.grappleAccel or P.GRAPPLE_ACCEL,
		dashCd = arch.dashCd or P.DASH_CD,
		speedMult = (st.speedMult or 1.0) * spec.speed * (st.relicSpeedMult or 1.0),
		feetOffsetStuds = root.Size.Y * 0.5,
	})

	local entry = {
		st = st, arch = arch, model = model, root = root, ao = ao, lifeFill = fill,
		beam = beam, ropeAtt = ropeAtt, motion = motion, runner = runner,
		scratch = runner and runner:createScratch() or nil,
		actBuf = table.create(8, 0),
		tickAcc = 0, decTicks = 0, t5WpDone = false,
		life = maxLife, maxLife = maxLife, targetTier = initialTier, roomSeqIdx = 1, targetRoom = nil, nextRoom = nil,
		arc = nil, mode = "to_pad", lastSurgeHit = -99, wasSurging = false, dead = false, roomTimer = 0,
		recoveryCount = 0, dropTimer = 0,
		progressAnchor = root.Position, progressTimer = 0, bestGoalDist = math.huge,
		stallActive = false, unstickSide = 0, lastUnstickSide = -1, unstickTimer = 0, unstickAttempts = 0,
	}
	cloneByModel[model] = entry
	table.insert(ch.active, entry)
	table.insert(activeClones, entry)
	st.armyCount = #ch.active
end

task.spawn(function()
	while true do
		task.wait(0.45)
		local ts = _G.TycoonState
		if ts then
			for _, st in pairs(ts) do
				local ch = st.chamber
				if ch and ch.unlocked then
					for i = #ch.active, 1, -1 do
						if ch.active[i].dead or not ch.active[i].model or not ch.active[i].model.Parent then table.remove(ch.active, i) end
					end
					st.armyCount = #ch.active
					local spec = getSpec(st)
					local relicRate = (st.relicRateMult) or 1.0
					local spdM = (_G.TestBotSpeed and _G.TestBotSpeed > 1) and _G.TestBotSpeed or 1
					if #ch.active < ch.maxClones and (os.clock() - ch.lastSpawn) >= ((ch.interval * spec.rate * relicRate) / spdM) then
						ch.lastSpawn = os.clock(); spawnClone(st)
					end
				end
			end
		end
	end
end)

local logAcc = 0

local function steerSimpleToward(c, tgtPos, allowJump, lateralOffsetOpt)
	local pos = c.root.Position
	local toT = tgtPos - pos
	local flat = Vector3.new(toT.X, 0, toT.Z)
	local dir = (flat.Magnitude > 0.5) and flat.Unit or Vector3.new(0, 0, -1)
	if lateralOffsetOpt and lateralOffsetOpt ~= 0 then
		local right = Vector3.new(-dir.Z, 0, dir.X)
		local steered = dir + right * lateralOffsetOpt
		if steered.Magnitude > 0.01 then
			dir = steered.Unit
		end
	end
	c.motion.yawDeg = MotionController.wrapYawDeg(math.deg(math.atan2(dir.X, dir.Z)))
	c.motion.pitchDeg = 0
	c.actBuf[1] = 1; c.actBuf[2] = 0; c.actBuf[3] = 0; c.actBuf[4] = 0
	c.actBuf[5] = (allowJump and c.motion.isGrounded) and 1 or -1
	c.actBuf[6] = -1; c.actBuf[7] = -1; c.actBuf[8] = -1
end

local function enterNextRoom(c, cw, curRoom, paidClear)
	local tier = c.targetTier or c.arch.tierAccess or 1
	local tierList = cw and cw.blocksByTier and cw.blocksByTier[tier]
	local nextIdx = (c.roomSeqIdx or 1) + 1
	if not tierList or nextIdx > #tierList then
		local entryPos = _G.GetTierEntrancePos and _G.GetTierEntrancePos(tier) or nil
		if tierList and entryPos then
			nextIdx = findEntranceRoomIndex(tierList, entryPos)
		else
			nextIdx = 1
		end
	end
	c.roomSeqIdx = nextIdx
	c.nextRoom = tierList and tierList[nextIdx] or nil
	c.roomTimer = 0
	c.dropTimer = 0
	-- A cooldown-denied duplicate may walk onward but must not mint
	-- fresh life or erase the failed checkpoint's bounded attempts.
	if paidClear then
		c.recoveryCount = 0
		c.life = c.maxLife
	end
	resetProgressWindow(c, c.root.Position, nil, false)
	if curRoom and curRoom.exitNeeded and curRoom.exitPos then
		-- Ride the exact same GateReturn_ drop pad the player rides down to ExitApron!
		c.mode = "returning"
		startPadArc(c, curRoom.exitPos + Vector3.new(0, 1.5, 0), 0.75, 22)
	elseif c.nextRoom then
		-- Walk across the doorway from ExitApron to the next room's EntryApron (same physics!)
		c.mode = "doorwalk"
		c.targetRoom = c.nextRoom
		c.nextRoom = nil
		local landPos = getRoomLandingPos(c.targetRoom)
		if landPos and (landPos - c.root.Position).Magnitude > 90 then
			-- Loop back from E to S via the tier entrance pad arc (mirrors Cannon -> T{n})
			c.mode = "launching"
			resetProgressWindow(c, c.root.Position, landPos, false)
			local loopDest = landPos + Vector3.new(0, 2.0, 0)
			local loopDur = math.clamp((loopDest - c.root.Position).Magnitude / 250.0, 1.0, 2.9)
			startPadArc(c, loopDest, loopDur)
		else
			resetProgressWindow(c, c.root.Position, landPos, true)
		end
	end
end

RunService.Heartbeat:Connect(function(dt)
	local killY = GameConfig.MAP.KILL_FLOOR_Y or 2.0
	local now = os.clock()
	local ev = _G.ActiveEvent
	local cw = _G.CurrentWorld
	local modSpd = (cw and cw.modifier and cw.modifier.speedMult) or 1.0
	local stormSpd = (ev and ev.stormSpeedMult) or 1.0
	local gravM = (workspace.Gravity < 190) and (P.DEFAULT_GRAVITY * (workspace.Gravity / 196.2)) or P.DEFAULT_GRAVITY

	-- Exclude clones, players, Abyss, and non-colliding InteractiveProps from raycasts
	refreshRayParams()

	local nGrap, nPadArc, nDec = 0, 0, 0
	local spdSum = 0

	for i = #activeClones, 1, -1 do
		local c = activeClones[i]
		c.life -= dt
		local rootValid = c.root and c.root.Parent
		local fellInAbyss = rootValid and ((c.root.Position.Y - c.root.Size.Y * 0.5) <= killY + 0.6)
		if c.dead or c.life <= 0 or fellInAbyss or not c.model or not c.model.Parent or not rootValid then
			killCloneEntry(c, i)
			continue
		end
		c.lifeFill.Size = UDim2.fromScale(math.clamp(c.life / c.maxLife, 0, 1), 1)

		-- Handle shared Boost/Launch/Return pad travel arcs
		if c.arc then
			c.arc.elapsed += dt
			local t = math.clamp(c.arc.elapsed / c.arc.dur, 0, 1)
			local p = c.arc.startPos:Lerp(c.arc.destPos, t)
			p = p + Vector3.new(0, 4 * c.arc.apexExtra * t * (1 - t), 0)
			c.root.CFrame = CFrame.lookAt(p, p + c.arc.look)
			c.root.AssemblyLinearVelocity = Vector3.zero
			spdSum += c.arc.spdEst
			nPadArc += 1
			if t >= 1 then
				local prevMode = c.mode
				c.arc = nil
				if prevMode == "returning" then
					local nextTarget = c.nextRoom
					local landPos = getRoomLandingPos(nextTarget)
					if landPos and (landPos - c.root.Position).Magnitude > 90 then
						c.targetRoom = nextTarget
						c.nextRoom = nil
						c.roomTimer = 0; c.dropTimer = 0
						c.mode = "launching"
						resetProgressWindow(c, c.root.Position, landPos, false)
						local loopDest = landPos + Vector3.new(0, 2.0, 0)
						local loopDur = math.clamp((loopDest - c.root.Position).Magnitude / 250.0, 1.0, 2.9)
						startPadArc(c, loopDest, loopDur)
						continue
					end
				end
				if c.root and c.root.Parent then
					if not restoreServerNetworkOwnership(c.root, c.model) then
						killCloneEntry(c, i)
						continue
					end
					c.root.AssemblyLinearVelocity = Vector3.zero
					c.root.AssemblyAngularVelocity = Vector3.zero
					MotionController.setAntiGravity(c.root, true)
				end
				resetArcMotion(c.motion)
				c.motion.pos = Vector3.new(c.root.Position.X, c.root.Position.Y - c.motion.feetOffsetStuds, c.root.Position.Z) * S2M + Vector3.new(0, -P.BASE_OFFSET_Y, 0)
				MotionController.updateGround(c.motion, c.root, rayParams, c.root.Position)
				if prevMode == "launching" then
					c.mode = "ai"
					if not c.targetRoom then c.targetRoom = pickNextMazeRoom(c) end
					local goalStuds = (c.targetRoom and (c.targetRoom.policyGoal or c.targetRoom.clearPos)) or c.root.Position
					c.motion.goal = goalStuds * S2M
					local dg = c.motion.goal - c.motion.pos
					c.motion.yawDeg = MotionController.wrapYawDeg(math.deg(math.atan2(dg.X, dg.Z)))
					c.motion.pitchDeg = 0
					c.decTicks = 0; c.roomTimer = 0; c.dropTimer = 0
					resetProgressWindow(c, c.root.Position, goalStuds, false)
					MotionController.resetObs(c.motion, rayParams)
				elseif prevMode == "returning" then
					c.targetRoom = c.nextRoom
					c.nextRoom = nil
					c.roomTimer = 0; c.dropTimer = 0
					local landPos = getRoomLandingPos(c.targetRoom)
					c.mode = "doorwalk"
					resetProgressWindow(c, c.root.Position, landPos, true)
				end
			end
			continue
		end

		local spec = getSpec(c.st)
		c.motion.speedMult = (c.st.speedMult or 1.0) * spec.speed * stormSpd * modSpd * (c.st.relicSpeedMult or 1.0)
		c.motion.gravity = gravM

		local surgeTarget = (ev and ev.surgeActive and ev.surgePos and ev.surgeTier <= (c.targetTier or c.arch.tierAccess) and (ev.surgePos - c.root.Position).Magnitude <= 140) and ev.surgePos or nil
		local isSurging = surgeTarget ~= nil
		if isSurging ~= c.wasSurging then
			c.wasSurging = isSurging
			if c.mode == "ai" then
				c.roomTimer = 0
				local newGoal = surgeTarget or (c.targetRoom and (c.targetRoom.policyGoal or c.targetRoom.clearPos))
				resetProgressWindow(c, c.root.Position, newGoal, false)
			end
		end
		if c.mode ~= "to_pad" and not surgeTarget and (not c.targetRoom or not (cw and cw.blocks and cw.blocks[c.targetRoom.id])) then
			c.targetRoom = pickNextMazeRoom(c)
			c.roomTimer = 0
			local flatOnly = (c.mode == "doorwalk")
			local newGoal = (flatOnly and getRoomLandingPos(c.targetRoom)) or (c.targetRoom and (c.targetRoom.policyGoal or c.targetRoom.clearPos)) or nil
			resetProgressWindow(c, c.root.Position, newGoal, flatOnly)
			if c.mode == "ai" and newGoal and c.motion then
				c.motion.goal = newGoal * S2M
				local dg = c.motion.goal - c.motion.pos
				c.motion.yawDeg = MotionController.wrapYawDeg(math.deg(math.atan2(dg.X, dg.Z)))
				c.motion.pitchDeg = 0
				c.decTicks = 0
				MotionController.resetObs(c.motion, rayParams)
			end
		end

		-- Fixed 50 Hz stepping matching col::FIXED_DT (0.02s) & PlayerAbilities identically!
		c.tickAcc = math.min(c.tickAcc + dt, 0.12)
		while c.tickAcc >= P.FIXED_DT do
			c.tickAcc -= P.FIXED_DT
			local pos = c.root.Position

			if c.mode == "to_pad" then
				-- A T1 pad cannot bypass a missing higher-tier cannon.
				local launchPad, launchTier = chooseLaunchPad(c.st.baseFolder, c.arch.tierAccess or 1)
				if launchPad then
					local flatD = Vector3.new(launchPad.Position.X - pos.X, 0, launchPad.Position.Z - pos.Z).Magnitude
					if flatD <= 7.0 and math.abs(launchPad.Position.Y - pos.Y) <= 10.0 then
						launchCloneToTier(c, launchTier, launchPad.Position, false)
						break
					end
					c.roomTimer += P.FIXED_DT
					local steerTarget = launchPad.Position
					local hubFloor = c.st.baseFolder and c.st.baseFolder:FindFirstChild("Floor")
					if launchPad.Name == "Launcher_T5" and hubFloor and not c.t5WpDone then
						-- Floor is centered at baseCF local Z=+2, Y=-1.8!
						local baseCF = hubFloor.CFrame * CFrame.new(0, hubFloor.Size.Y * 0.5, -2)
						local wpWorld = baseCF:PointToWorldSpace(Vector3.new(0, 0, -43))
						local lp = baseCF:PointToObjectSpace(pos)
						if (distBetween(pos, wpWorld, true) <= 3.5 and lp.Z >= -44.5) or (lp.X >= 0 and lp.Z >= -44.5) then
							c.t5WpDone = true
							resetProgressWindow(c, pos, launchPad.Position, true)
						else
							steerTarget = wpWorld
						end
					end
					local stalled = false
					if c.unstickTimer <= 0 then
						stalled = updateStallState(c, pos, steerTarget, P.FIXED_DT, STALL_CONFIG.to_pad.window, STALL_CONFIG.to_pad.minMove, true)
					end
					if c.roomTimer > STALL_CONFIG.to_pad.maxTime then
						recoverClone(c, i, launchTier)
						break
					end
					if stalled and c.unstickTimer <= 0 then
						if (c.unstickAttempts or 0) >= MAX_TO_PAD_UNSTICK_ATTEMPTS then
							recoverClone(c, i, launchTier)
							break
						end
						c.unstickAttempts = (c.unstickAttempts or 0) + 1
						c.unstickSide = (c.lastUnstickSide == 1) and -UNSTICK_LATERAL or UNSTICK_LATERAL
						c.lastUnstickSide = (c.unstickSide > 0) and 1 or -1
						c.unstickTimer = UNSTICK_HOLD_SEC
						c.progressTimer = 0
						c.progressAnchor = pos
						c.stallActive = false
					end
					if c.unstickTimer > 0 then
						c.unstickTimer = math.max(0, c.unstickTimer - P.FIXED_DT)
						steerSimpleToward(c, steerTarget, true, c.unstickSide)
					else
						steerSimpleToward(c, steerTarget, false, 0)
					end
					MotionController.stepTick(c.motion, c.actBuf, c.root, rayParams, { skipYawPitch = true })
				else
					-- No owned pad exists: despawn instead of fabricating a
					-- transfer from the hub to an inaccessible maze.
					killCloneEntry(c, i)
					break
				end

			elseif c.mode == "doorwalk" then
				if not c.targetRoom then
					c.targetRoom = pickNextMazeRoom(c)
					if not c.targetRoom then
						c.mode = "ai"
						c.motion.goal = c.motion.pos
						c.motion.pitchDeg = 0
						c.decTicks = 0; c.roomTimer = 0; c.dropTimer = 0
						MotionController.resetObs(c.motion, rayParams)
						resetProgressWindow(c, pos, nil, false)
						break
					end
				end
				if checkWrongTierDrop(c, P.FIXED_DT) then
					recoverClone(c, i, c.targetTier, true)
					break
				end
				local dTarget = getRoomLandingPos(c.targetRoom)
				if not dTarget then
					c.mode = "ai"
					c.motion.goal = c.motion.pos
					c.motion.pitchDeg = 0
					c.decTicks = 0; c.roomTimer = 0; c.dropTimer = 0
					MotionController.resetObs(c.motion, rayParams)
					resetProgressWindow(c, pos, nil, false)
					break
				end
				local flatD = Vector3.new(dTarget.X - pos.X, 0, dTarget.Z - pos.Z).Magnitude
				if flatD <= 10.0 and math.abs(dTarget.Y - pos.Y) <= 10.0 then
					c.mode = "ai"
					local goalStuds = c.targetRoom.policyGoal or c.targetRoom.clearPos
					if not goalStuds then
						recoverClone(c, i, c.targetTier)
						break
					end
					c.motion.goal = goalStuds * S2M
					local dg = c.motion.goal - c.motion.pos
					c.motion.yawDeg = MotionController.wrapYawDeg(math.deg(math.atan2(dg.X, dg.Z)))
					c.motion.pitchDeg = 0
					c.decTicks = 0; c.roomTimer = 0; c.dropTimer = 0
					resetProgressWindow(c, pos, goalStuds, false)
					MotionController.resetObs(c.motion, rayParams)
				else
					c.roomTimer += P.FIXED_DT
					local stalled = false
					if c.unstickTimer <= 0 then
						stalled = updateStallState(c, pos, dTarget, P.FIXED_DT, STALL_CONFIG.doorwalk.window, STALL_CONFIG.doorwalk.minMove, true)
					end
					if stalled and c.unstickTimer <= 0 and (c.unstickAttempts or 0) < 2 then
						c.unstickAttempts = (c.unstickAttempts or 0) + 1
						c.unstickSide = (c.lastUnstickSide == 1) and -UNSTICK_LATERAL or UNSTICK_LATERAL
						c.lastUnstickSide = (c.unstickSide > 0) and 1 or -1
						c.unstickTimer = UNSTICK_HOLD_SEC
						c.progressTimer = 0
						c.progressAnchor = pos
						c.stallActive = false
						stalled = false
					end
					if stalled or c.roomTimer > STALL_CONFIG.doorwalk.maxTime then
						if (c.recoveryCount or 0) >= MAX_RECOVERIES then
							recoverClone(c, i, c.targetTier)
						else
							-- Local pad-hop directly to dTarget preserving c.targetRoom and c.roomSeqIdx!
							c.recoveryCount = (c.recoveryCount or 0) + 1
							c.mode = "launching"
							c.roomTimer = 0
							c.dropTimer = 0
							c.stallActive = false
							c.unstickTimer = 0
							c.unstickAttempts = 0
							resetProgressWindow(c, pos, dTarget, false)
							local hopDest = dTarget + Vector3.new(0, 2.0, 0)
							local hopDur = math.clamp((hopDest - pos).Magnitude / 250.0, 0.85, 2.9)
							startPadArc(c, hopDest, hopDur)
						end
						break
					end
					local allowJump = (c.roomTimer > 1.2) or (c.unstickTimer > 0)
					local lateral = 0
					if c.unstickTimer > 0 then
						c.unstickTimer = math.max(0, c.unstickTimer - P.FIXED_DT)
						lateral = c.unstickSide
					end
					steerSimpleToward(c, dTarget, allowJump, lateral)
					MotionController.stepTick(c.motion, c.actBuf, c.root, rayParams, { skipYawPitch = true })
				end

			else
				-- PURE RL POLICY + SHARED MotionController.stepTick (EXACT step_decision!)
				if not surgeTarget then c.roomTimer += P.FIXED_DT end
				if checkWrongTierDrop(c, P.FIXED_DT) then
					recoverClone(c, i, c.targetTier, true)
					break
				end

				local goalStuds = surgeTarget or (c.targetRoom and (c.targetRoom.policyGoal or c.targetRoom.clearPos))
				if goalStuds then
					c.motion.goal = goalStuds * S2M
					if c.decTicks == 0 then
						if c.runner and c.scratch then
							c.runner:infer(c.motion.obs, c.scratch, c.actBuf, c.arch.mask)
						else
							steerSimpleToward(c, goalStuds, true, 0)
						end
					end
					MotionController.stepTick(c.motion, c.actBuf, c.root, rayParams, nil)
					c.decTicks += 1
					if c.decTicks >= P.ACTION_REPEAT then
						c.decTicks = 0
						MotionController.pushObs(c.motion, rayParams)
						nDec += 1
					end

					if surgeTarget and (pos - surgeTarget).Magnitude <= 28 and (now - c.lastSurgeHit) >= 0.8 and _G.DamageCoreSurge then
						c.lastSurgeHit = now
						_G.DamageCoreSurge(c.st, 6 + c.arch.tierAccess * 2)
					elseif (not surgeTarget) and c.targetRoom then
						local feet = Vector3.new(c.root.Position.X, c.root.Position.Y - c.motion.feetOffsetStuds, c.root.Position.Z)
						local clearTarget = c.targetRoom.clearPos or goalStuds
						local grab = math.max(12.5, c.arch.claimRadius * (c.st.magnetMult or 1.0) * spec.magnet)
						if (feet - clearTarget).Magnitude <= grab or (feet - goalStuds).Magnitude <= 7.5 then
							local paidClear = _G.ClearRoom and _G.ClearRoom(c.st, c.targetRoom.id, c.arch.displayName) == true
							enterNextRoom(c, cw, c.targetRoom, paidClear)
							break
						end
					end

					local postPos = c.root.Position
					local isStalled = updateStallState(c, postPos, goalStuds, P.FIXED_DT, STALL_CONFIG.ai.window, STALL_CONFIG.ai.minMove, false)
					local activelyAttackingSurge = surgeTarget ~= nil and (((postPos - surgeTarget).Magnitude <= 28) or ((now - c.lastSurgeHit) < 2.5))
					local maxAiTime = STALL_CONFIG.ai.maxTimeBase + (c.targetTier or 1) * STALL_CONFIG.ai.maxTimePerTier
					local timedOut = (not surgeTarget) and (c.roomTimer > maxAiTime)
					if (isStalled and not activelyAttackingSurge) or timedOut then
						recoverClone(c, i, c.targetTier)
						break
					end
				else
					c.motion.isGrappling = false
					if c.beam then c.beam.Enabled = false end
					local tier = c.targetTier or c.arch.tierAccess or 1
					local tierList = cw and cw.blocksByTier and cw.blocksByTier[tier]
					if not tierList or #tierList == 0 then
						killCloneEntry(c, i)
						break
					end
					recoverClone(c, i, tier)
					break
				end
			end
		end

		if c.dead then continue end
		if c.ao and c.ao.Parent then
			c.ao.CFrame = CFrame.lookAt(Vector3.zero, MotionController.forwardFromYaw(c.motion.yawDeg))
		end
		if c.motion.isGrappling and c.ropeAtt and c.ropeAtt.Parent and c.beam and c.beam.Parent then
			c.ropeAtt.WorldPosition = c.motion.grappleAnchor * M2S
			c.beam.Enabled = true
			nGrap += 1
		elseif c.beam and c.beam.Parent then
			c.beam.Enabled = false
		end
		local v = c.root.AssemblyLinearVelocity
		spdSum += Vector3.new(v.X, 0, v.Z).Magnitude
	end

	logAcc += dt
	if logAcc >= 5.0 and #activeClones > 0 then
		logAcc = 0
		print(string.format("[CloneDirector] clones=%d avg_spd=%.1f grap=%d pad_arcs=%d dec=%d",
			#activeClones, spdSum / #activeClones, nGrap, nPadArc, nDec))
	end
end)
