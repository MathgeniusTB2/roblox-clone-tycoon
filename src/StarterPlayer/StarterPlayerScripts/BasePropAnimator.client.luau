--!strict
-- Client-side shared-pivot BulkMoveTo animator for all Sky-Dock bases.
-- Zero server replication, zero welds with BulkMoveTo, unified 350-stud camera cull!

local CollectionService = game:GetService("CollectionService")
local RunService = game:GetService("RunService")

local CULL_DIST = 350.0
local CULL_DIST_SQ = CULL_DIST * CULL_DIST

local STAGE_SPEED_MULT: { [number]: number } = {
	[1] = 1.00,
	[2] = 1.08,
	[3] = 1.18,
	[4] = 1.30,
}
local STAGE_PULSE_MULT: { [number]: number } = {
	[1] = 0.90,
	[2] = 1.00,
	[3] = 1.08,
	[4] = 1.15,
}

type BaseStageRecord = {
	stage: number,
	conn: RBXScriptConnection,
	refCount: number,
}

type TransformEntry = {
	part: BasePart,
	kind: "spin" | "bob",
	pivotRestCF: CFrame,
	localOffset: CFrame,
	speed: number,
	amp: number,
	axis: string,
	phase: number,
	baseFolder: Instance?,
}

type PulseEntry = {
	part: BasePart,
	baseTrans: number,
	amp: number,
	speed: number,
	phase: number,
	mode: string,
	baseColor: Color3,
	altColor: Color3?,
	baseFolder: Instance?,
}

local baseStageCache: { [Instance]: BaseStageRecord } = {}
local transformEntries: { [BasePart]: TransformEntry } = {}
local pulseEntries: { [BasePart]: PulseEntry } = {}

local function findBaseAncestor(inst: Instance): Instance?
	local cur: Instance? = inst.Parent
	while cur do
		if cur.Name:match("^Base_%d+$") then
			return cur
		end
		cur = cur.Parent
	end
	return nil
end

local function retainBaseStage(inst: Instance): Instance?
	local bf = findBaseAncestor(inst)
	if not bf then return nil end
	local rec = baseStageCache[bf]
	if not rec then
		local raw = bf:GetAttribute("EvolutionStage")
		local initStage = (typeof(raw) == "number") and math.clamp(math.floor(raw), 1, 4) or 1
		local conn = bf:GetAttributeChangedSignal("EvolutionStage"):Connect(function()
			local r = baseStageCache[bf]
			if not r then return end
			local nextRaw = bf:GetAttribute("EvolutionStage")
			r.stage = (typeof(nextRaw) == "number") and math.clamp(math.floor(nextRaw), 1, 4) or 1
		end)
		rec = { stage = initStage, conn = conn, refCount = 0 }
		baseStageCache[bf] = rec
	end
	rec.refCount += 1
	return bf
end

local function releaseBaseStage(bf: Instance?)
	if not bf then return end
	local rec = baseStageCache[bf]
	if not rec then return end
	rec.refCount -= 1
	if rec.refCount <= 0 then
		rec.conn:Disconnect()
		baseStageCache[bf] = nil
	end
end

local function getStageFor(bf: Instance?): number
	if not bf then return 1 end
	local rec = baseStageCache[bf]
	return rec and rec.stage or 1
end

local function getPivotRestCF(part: BasePart): CFrame
	local attr = part:GetAttribute("PivotCFrame")
	if typeof(attr) == "CFrame" then
		return attr
	end
	return part.CFrame
end

local function registerTransform(inst: Instance, kind: "spin" | "bob")
	if not inst:IsA("BasePart") then return end
	-- Guard against dual Spin+Bob tags on the same part!
	if transformEntries[inst] then return end
	local pivotRestCF = getPivotRestCF(inst)
	local localOffset = pivotRestCF:ToObjectSpace(inst.CFrame)
	local speed = (inst:GetAttribute("AnimSpeed") :: number?) or 1.2
	local amp = (inst:GetAttribute("AnimAmp") :: number?) or 0.45
	local axis = (inst:GetAttribute("AnimAxis") :: string?) or "Y"
	local phase = (inst:GetAttribute("AnimPhase") :: number?) or 0.0
	local bf = retainBaseStage(inst)
	transformEntries[inst] = {
		part = inst,
		kind = kind,
		pivotRestCF = pivotRestCF,
		localOffset = localOffset,
		speed = speed,
		amp = amp,
		axis = axis,
		phase = phase,
		baseFolder = bf,
	}
end

local function unregisterTransform(inst: Instance)
	if inst:IsA("BasePart") then
		local entry = transformEntries[inst]
		if entry then
			releaseBaseStage(entry.baseFolder)
			transformEntries[inst] = nil
		end
	end
end

local function registerPulse(inst: Instance)
	if not inst:IsA("BasePart") then return end
	if pulseEntries[inst] then return end
	local alt = inst:GetAttribute("PulseAltColor")
	local bf = retainBaseStage(inst)
	pulseEntries[inst] = {
		part = inst,
		baseTrans = math.clamp(inst.Transparency, 0.0, 0.92),
		amp = (inst:GetAttribute("AnimAmp") :: number?) or 0.25,
		speed = (inst:GetAttribute("AnimSpeed") :: number?) or 2.4,
		phase = (inst:GetAttribute("AnimPhase") :: number?) or 0.0,
		mode = (inst:GetAttribute("PulseMode") :: string?) or "trans",
		baseColor = inst.Color,
		altColor = (typeof(alt) == "Color3") and alt or nil,
		baseFolder = bf,
	}
end

local function unregisterPulse(inst: Instance)
	if inst:IsA("BasePart") then
		local entry = pulseEntries[inst]
		if entry then
			releaseBaseStage(entry.baseFolder)
			pulseEntries[inst] = nil
		end
	end
end

local function bindTag(tagName: string, onAdd: (Instance) -> (), onRem: (Instance) -> ())
	for _, inst in ipairs(CollectionService:GetTagged(tagName)) do
		onAdd(inst)
	end
	CollectionService:GetInstanceAddedSignal(tagName):Connect(onAdd)
	CollectionService:GetInstanceRemovedSignal(tagName):Connect(onRem)
end

bindTag("BaseAnimSpin", function(inst) registerTransform(inst, "spin") end, unregisterTransform)
bindTag("BaseAnimBob",  function(inst) registerTransform(inst, "bob")  end, unregisterTransform)
bindTag("BaseAnimPulse", registerPulse, unregisterPulse)

local moveParts: { BasePart } = {}
local moveCFs: { CFrame } = {}

RunService.Heartbeat:Connect(function()
	local cam = workspace.CurrentCamera
	if not cam then return end
	local camPos = cam.CFrame.Position
	local t = os.clock()

	table.clear(moveParts)
	table.clear(moveCFs)

	local n = 0
	for part, e in pairs(transformEntries) do
		if not part or not part.Parent then
			releaseBaseStage(e.baseFolder)
			transformEntries[part] = nil
			continue
		end
		local dv = e.pivotRestCF.Position - camPos
		if (dv.X * dv.X + dv.Y * dv.Y + dv.Z * dv.Z) <= CULL_DIST_SQ then
			local st = getStageFor(e.baseFolder)
			local spdMult = STAGE_SPEED_MULT[st] or 1.0
			local a = t * e.speed * spdMult + e.phase
			local nextPivot: CFrame
			if e.kind == "spin" then
				if e.axis == "X" then
					nextPivot = e.pivotRestCF * CFrame.Angles(a, 0, 0)
				elseif e.axis == "Z" then
					nextPivot = e.pivotRestCF * CFrame.Angles(0, 0, a)
				else
					nextPivot = e.pivotRestCF * CFrame.Angles(0, a, 0)
				end
			else
				-- Vertical world-Up bob so tilted parts never drift diagonally!
				local dy = math.sin(a) * e.amp
				nextPivot = CFrame.new(e.pivotRestCF.Position + Vector3.new(0, dy, 0)) * e.pivotRestCF.Rotation
			end
			n += 1
			moveParts[n] = part
			moveCFs[n] = nextPivot * e.localOffset
		end
	end

	if n > 0 then
		workspace:BulkMoveTo(moveParts, moveCFs, Enum.BulkMoveMode.FireCFrameChanged)
	end

	for part, p in pairs(pulseEntries) do
		if not part or not part.Parent then
			releaseBaseStage(p.baseFolder)
			pulseEntries[part] = nil
			continue
		end
		local dv = part.Position - camPos
		if (dv.X * dv.X + dv.Y * dv.Y + dv.Z * dv.Z) <= CULL_DIST_SQ then
			local st = getStageFor(p.baseFolder)
			local spdMult = STAGE_SPEED_MULT[st] or 1.0
			local ampMult = STAGE_PULSE_MULT[st] or 1.0
			local raw = 0.5 + 0.5 * math.sin(t * p.speed * spdMult + p.phase)
			-- Smoothstep easing for flicker-free gentle pulses clamped strictly within [0.0, 0.92]
			local s = raw * raw * (3.0 - 2.0 * raw)
			if p.mode == "color" and p.altColor then
				part.Color = p.baseColor:Lerp(p.altColor, s)
			elseif p.mode == "trans_color" then
				if p.altColor then
					part.Color = p.baseColor:Lerp(p.altColor, s)
				end
				part.Transparency = math.clamp(p.baseTrans + (s - 0.5) * 2.0 * (p.amp * ampMult), 0.0, 0.92)
			else
				part.Transparency = math.clamp(p.baseTrans + (s - 0.5) * 2.0 * (p.amp * ampMult), 0.0, 0.92)
			end
		end
	end
end)
