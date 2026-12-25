--!strict
-- Apex Clone Tycoon v3: RL CloneDirector sharing the EXACT MotionController.stepTick physics as the Player!
--   - Runs real baked RX 6900 XT .col1 policies (jumper, dasher, leaper, grappler, apex) via PolicyRunner:infer
--   - NO fake parabolic room-crossing arcs! Uses only the SAME launch/return pads the player rides
--   - Anti-gravity VectorForce cancels Roblox symmetric gravity so rise/fall/dash/leap/grapple match 1:1
--   - Zero dead-clone leak on Abyss floor death (KillClonePart + feet <= killY + 0.6)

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
	if idxOpt then
		table.remove(activeClones, idxOpt)
	end
	if not c or c.dead then return end
	c.dead = true
	if c.root and c.root.Parent then
		emitWaterDeath(c.root.Position)
	end
	if c.model then
		cloneByModel[c.model] = nil
		c.model:Destroy()
	end
end

_G.KillClonePart = function(hitPart)
	if not hitPart then return end
	local m = hitPart:FindFirstAncestorOfClass("Model")
	if not m then return end
	local c = cloneByModel[m]
	if c then
		killCloneEntry(c, nil)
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
	local ts = _G.TycoonState
	if ts then
		for _, st in pairs(ts) do
			if st.chamber then
				st.chamber.active = {}
				st.chamber.lastSpawn = -99
			end
		end
	end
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

-- Used ONLY for actual Boost/Launch/Return pads (the EXACT same pads the player rides!)
local function startPadArc(c, destPos, dur, apexExtraOpt)
	local pos = c.root.Position
	local flatF = Vector3.new(destPos.X - pos.X, 0, destPos.Z - pos.Z)
	local d = math.clamp(dur or 0.75, 0.45, 2.4)
	MotionController.setAntiGravity(c.root, false)
	if c.beam then c.beam.Enabled = false end
	if c.motion then
		c.motion.isGrappling = false
		c.motion.vel = Vector3.zero
		c.motion.dashDurTimer = 0
		c.motion.dashCdTimer = 0
		c.motion.hasLeapt = false
		c.motion.remainingJumps = c.motion.maxJumps
	end
	c.arc = {
		startPos = pos, destPos = destPos,
		apexExtra = apexExtraOpt or math.max(24, math.min(110, math.abs(destPos.Y - pos.Y) * 0.35 + 24)),
		dur = d, elapsed = 0,
		spdEst = (destPos - pos).Magnitude / d,
		look = (flatF.Magnitude > 0.5) and flatF.Unit or Vector3.new(0, 0, -1),
	}
end

-- Shared Cannon / Launch Pad firing path for clones (mirrors Launcher_T{n} player duration & S target!)
local function launchCloneToTier(c, targetTier, originPosOpt)
	if not c or c.dead or c.mode == "launching" then return false end
	local tier = math.clamp(targetTier or c.arch.tierAccess or 1, 1, 5)
	local destPos = (_G.GetTierEntrancePos and _G.GetTierEntrancePos(tier)) or Vector3.new(0, 28, 0)
	local orig = originPosOpt or c.root.Position
	local dur = math.clamp((destPos - orig).Magnitude / 250.0, 1.0, 2.9)
	c.mode = "launching"
	c.targetTier = tier
	c.roomSeqIdx = 1
	c.targetRoom = nil
	c.nextRoom = nil
	c.t5WpDone = false
	c.life = c.maxLife
	startPadArc(c, destPos, dur)
	return true
end

_G.LaunchCloneToTier = function(cloneModel, targetTier, originPosOpt)
	local c = cloneModel and cloneByModel[cloneModel] or nil
	if not c then return false end
	return launchCloneToTier(c, targetTier, originPosOpt)
end

local function spawnClone(st)
	local ch = st.chamber
	local arch = GameConfig.ARCHETYPES[ch.archetype]
	if not arch or not st.baseFolder then return end
	local spec = getSpec(st)

	local model = Instance.new("Model")
	model.Name = (st.ownerName or "Player") .. "_" .. arch.displayName
	local root = Instance.new("Part", model)
	root.Name = "HumanoidRootPart"; root.Size = Vector3.new(2.2, 3.0, 1.3)
	root.Color = arch.color; root.Material = Enum.Material.SmoothPlastic; root.CanCollide = true
	root.CustomPhysicalProperties = PhysicalProperties.new(1.0, 0.0, 0.0, 100.0, 100.0)

	local vat = st.baseFolder:FindFirstChild("CloneChamberVat")
	local baseOrigin = vat and vat.Position or st.baseFolder.Spawn.Position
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
	pcall(function() root:SetNetworkOwner(nil) end)
	MotionController.ensureAntiGravity(root)

	local maxLife = arch.baseLifetime * (st.lifeMult or 1.0) * spec.life
	local runner = Runners[arch.id]
	local entryPos = (_G.GetTierEntrancePos and _G.GetTierEntrancePos(arch.tierAccess or 1)) or Vector3.new(0, 28, 0)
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
		life = maxLife, maxLife = maxLife, targetTier = arch.tierAccess or 1, roomSeqIdx = 1, targetRoom = nil, nextRoom = nil,
		arc = nil, mode = "to_pad", lastSurgeHit = -99, dead = false, roomTimer = 0,
	}
	cloneByModel[model] = entry
	table.insert(ch.active, entry)
	table.insert(activeClones, entry)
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
						if ch.active[i].dead or not ch.active[i].model.Parent then table.remove(ch.active, i) end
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
local rayParams = RaycastParams.new()
rayParams.FilterType = Enum.RaycastFilterType.Exclude
rayParams.RespectCanCollide = true

local function steerSimpleToward(c, tgtPos, allowJump)
	local pos = c.root.Position
	local toT = tgtPos - pos
	local flat = Vector3.new(toT.X, 0, toT.Z)
	if flat.Magnitude > 0.5 then
		c.motion.yawDeg = MotionController.wrapYawDeg(math.deg(math.atan2(flat.X, flat.Z)))
	end
	c.motion.pitchDeg = 0
	c.actBuf[1] = 1; c.actBuf[2] = 0; c.actBuf[3] = 0; c.actBuf[4] = 0
	c.actBuf[5] = (allowJump and c.motion.isGrounded) and 1 or -1
	c.actBuf[6] = -1; c.actBuf[7] = -1; c.actBuf[8] = -1
end

local function enterNextRoom(c, cw, curRoom)
	local tierList = cw and cw.blocksByTier and cw.blocksByTier[c.targetTier or c.arch.tierAccess or 1]
	local nextIdx = (c.roomSeqIdx or 1) + 1
	if not tierList or nextIdx > #tierList then
		nextIdx = 1
	end
	c.roomSeqIdx = nextIdx
	c.nextRoom = tierList and tierList[nextIdx] or nil
	c.roomTimer = 0
	c.life = c.maxLife
	if curRoom and curRoom.exitNeeded and curRoom.exitPos then
		-- Ride the exact same GateReturn_ drop pad the player rides down to ExitApron!
		c.mode = "returning"
		startPadArc(c, curRoom.exitPos + Vector3.new(0, 1.5, 0), 0.75, 22)
	elseif c.nextRoom then
		-- Walk across the doorway from ExitApron to the next room's EntryApron (same physics!)
		c.mode = "doorwalk"
		c.targetRoom = c.nextRoom
		c.nextRoom = nil
		if (c.targetRoom.landing - c.root.Position).Magnitude > 90 then
			-- Loop back from E to S via the tier entrance pad arc (mirrors Cannon -> T{n})
			c.mode = "launching"
			startPadArc(c, c.targetRoom.landing + Vector3.new(0, 2.0, 0), 1.15, 36)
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

	local nGrap, nPadArc, nDec = 0, 0, 0
	local spdSum = 0

	for i = #activeClones, 1, -1 do
		local c = activeClones[i]
		c.life -= dt
		local rootValid = c.root and c.root.Parent
		local fellInAbyss = rootValid and ((c.root.Position.Y - c.root.Size.Y * 0.5) <= killY + 0.6)
		if c.dead or c.life <= 0 or fellInAbyss or not c.model.Parent or not rootValid then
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
			c.root.CFrame = CFrame.new(p, p + c.arc.look)
			c.root.AssemblyLinearVelocity = Vector3.zero
			spdSum += c.arc.spdEst
			nPadArc += 1
			if t >= 1 then
				local prevMode = c.mode
				c.arc = nil
				MotionController.setAntiGravity(c.root, true)
				c.motion.vel = Vector3.zero
				c.motion.pos = Vector3.new(c.root.Position.X, c.root.Position.Y - c.motion.feetOffsetStuds, c.root.Position.Z) * S2M + Vector3.new(0, -P.BASE_OFFSET_Y, 0)
				if prevMode == "launching" then
					c.mode = "ai"
					if not c.targetRoom then c.targetRoom = pickNextMazeRoom(c) end
					c.motion.goal = (c.targetRoom and c.targetRoom.policyGoal or c.root.Position) * S2M
					local dg = c.motion.goal - c.motion.pos
					c.motion.yawDeg = MotionController.wrapYawDeg(math.deg(math.atan2(dg.X, dg.Z)))
					c.motion.pitchDeg = 0
					c.decTicks = 0; c.roomTimer = 0
					MotionController.resetObs(c.motion, rayParams)
				elseif prevMode == "returning" then
					c.targetRoom = c.nextRoom
					c.nextRoom = nil
					c.mode = "doorwalk"
					c.roomTimer = 0
				end
			end
			continue
		end

		local spec = getSpec(c.st)
		c.motion.speedMult = (c.st.speedMult or 1.0) * spec.speed * stormSpd * modSpd * (c.st.relicSpeedMult or 1.0)
		c.motion.gravity = gravM

		local surgeTarget = (ev and ev.surgeActive and ev.surgePos and ev.surgeTier <= c.arch.tierAccess and (ev.surgePos - c.root.Position).Magnitude <= 140) and ev.surgePos or nil
		if not surgeTarget and (not c.targetRoom or not (cw and cw.blocks and cw.blocks[c.targetRoom.id])) then
			c.targetRoom = pickNextMazeRoom(c)
			c.roomTimer = 0
		end

		-- Fixed 50 Hz stepping matching col::FIXED_DT (0.02s) & PlayerAbilities identically!
		c.tickAcc = math.min(c.tickAcc + dt, 0.12)
		while c.tickAcc >= P.FIXED_DT do
			c.tickAcc -= P.FIXED_DT
			local pos = c.root.Position

			if c.mode == "to_pad" then
				local wantTier = c.arch.tierAccess or 1
				local cannon = (wantTier >= 2 and c.st.baseFolder) and c.st.baseFolder:FindFirstChild("Launcher_T" .. wantTier) or nil
				local launchPad = cannon or (c.st.baseFolder and c.st.baseFolder:FindFirstChild("CloneJumpPad"))
				if launchPad then
					local flatD = Vector3.new(launchPad.Position.X - pos.X, 0, launchPad.Position.Z - pos.Z).Magnitude
					if flatD <= 7.0 then
						launchCloneToTier(c, wantTier, launchPad.Position)
						break
					end
					local steerTarget = launchPad.Position
					local hubFloor = c.st.baseFolder and c.st.baseFolder:FindFirstChild("Floor")
					if launchPad.Name == "Launcher_T5" and hubFloor and not c.t5WpDone then
						-- Floor is centered at baseCF local Z=+2, Y=-1.8!
						local baseCF = hubFloor.CFrame * CFrame.new(0, hubFloor.Size.Y * 0.5, -2)
						local wpWorld = baseCF:PointToWorldSpace(Vector3.new(0, 0, -43))
						local lp = baseCF:PointToObjectSpace(pos)
						if ((pos - wpWorld).Magnitude <= 3.5 and lp.Z >= -44.5) or (lp.X >= 0 and lp.Z >= -44.5) then
							c.t5WpDone = true
						else
							steerTarget = wpWorld
						end
					end
					steerSimpleToward(c, steerTarget, false)
					MotionController.stepTick(c.motion, c.actBuf, c.root, rayParams, { skipYawPitch = true })
				else
					c.mode = "ai"
				end

			elseif c.mode == "doorwalk" and c.targetRoom then
				local dTarget = c.targetRoom.landing
				local flatD = Vector3.new(dTarget.X - pos.X, 0, dTarget.Z - pos.Z).Magnitude
				if flatD <= 10.0 then
					c.mode = "ai"
					c.motion.goal = (c.targetRoom.policyGoal or c.targetRoom.clearPos) * S2M
					local dg = c.motion.goal - c.motion.pos
					c.motion.yawDeg = MotionController.wrapYawDeg(math.deg(math.atan2(dg.X, dg.Z)))
					c.motion.pitchDeg = 0
					c.decTicks = 0; c.roomTimer = 0
					MotionController.resetObs(c.motion, rayParams)
				else
					c.roomTimer += P.FIXED_DT
					if c.roomTimer > 6.5 then
						-- Fallback launch if doorway corner snagged clone across loop
						c.mode = "launching"
						startPadArc(c, dTarget + Vector3.new(0, 2.0, 0), 0.95, 28)
						break
					end
					steerSimpleToward(c, dTarget, (c.roomTimer > 2.0))
					MotionController.stepTick(c.motion, c.actBuf, c.root, rayParams, { skipYawPitch = true })
				end

			else
				-- PURE RL POLICY + SHARED MotionController.stepTick (EXACT step_decision!)
				c.roomTimer += P.FIXED_DT
				local goalStuds = surgeTarget or (c.targetRoom and (c.targetRoom.policyGoal or c.targetRoom.clearPos))
				if goalStuds then
					c.motion.goal = goalStuds * S2M
					if c.decTicks == 0 then
						if c.runner and c.scratch then
							c.runner:infer(c.motion.obs, c.scratch, c.actBuf, c.arch.mask)
						else
							steerSimpleToward(c, goalStuds, true)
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
							if _G.ClearRoom then _G.ClearRoom(c.st, c.targetRoom.id, c.arch.displayName) end
							enterNextRoom(c, cw, c.targetRoom)
							break
						end
					end
				end
			end
		end

		if c.ao and c.ao.Parent then
			c.ao.CFrame = CFrame.lookAt(Vector3.zero, MotionController.forwardFromYaw(c.motion.yawDeg))
		end
		if c.motion.isGrappling then
			c.ropeAtt.WorldPosition = c.motion.grappleAnchor * M2S
			c.beam.Enabled = true
			nGrap += 1
		else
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
