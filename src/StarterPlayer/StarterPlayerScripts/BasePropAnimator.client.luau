--!strict
-- Client-side shared-pivot BulkMoveTo animator for all Sky-Dock bases.
-- Zero server replication, zero welds with BulkMoveTo, unified 350-stud camera cull!

local CollectionService = game:GetService("CollectionService")
local RunService = game:GetService("RunService")

local CULL_DIST = 350.0
local CULL_DIST_SQ = CULL_DIST * CULL_DIST

type TransformEntry = {
	part: BasePart,
	kind: "spin" | "bob",
	pivotRestCF: CFrame,
	localOffset: CFrame,
	speed: number,
	amp: number,
	axis: string,
	phase: number,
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
}

local transformEntries: { [BasePart]: TransformEntry } = {}
local pulseEntries: { [BasePart]: PulseEntry } = {}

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
	transformEntries[inst] = {
		part = inst,
		kind = kind,
		pivotRestCF = pivotRestCF,
		localOffset = localOffset,
		speed = speed,
		amp = amp,
		axis = axis,
		phase = phase,
	}
end

local function unregisterTransform(inst: Instance)
	if inst:IsA("BasePart") then
		transformEntries[inst] = nil
	end
end

local function registerPulse(inst: Instance)
	if not inst:IsA("BasePart") then return end
	local alt = inst:GetAttribute("PulseAltColor")
	pulseEntries[inst] = {
		part = inst,
		baseTrans = inst.Transparency,
		amp = (inst:GetAttribute("AnimAmp") :: number?) or 0.25,
		speed = (inst:GetAttribute("AnimSpeed") :: number?) or 2.4,
		phase = (inst:GetAttribute("AnimPhase") :: number?) or 0.0,
		mode = (inst:GetAttribute("PulseMode") :: string?) or "trans",
		baseColor = inst.Color,
		altColor = (typeof(alt) == "Color3") and alt or nil,
	}
end

local function unregisterPulse(inst: Instance)
	if inst:IsA("BasePart") then
		pulseEntries[inst] = nil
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
			transformEntries[part] = nil
			continue
		end
		local dv = e.pivotRestCF.Position - camPos
		if (dv.X * dv.X + dv.Y * dv.Y + dv.Z * dv.Z) <= CULL_DIST_SQ then
			local a = t * e.speed + e.phase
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
			pulseEntries[part] = nil
			continue
		end
		local dv = part.Position - camPos
		if (dv.X * dv.X + dv.Y * dv.Y + dv.Z * dv.Z) <= CULL_DIST_SQ then
			local s = 0.5 + 0.5 * math.sin(t * p.speed + p.phase)
			if p.mode == "color" and p.altColor then
				part.Color = p.baseColor:Lerp(p.altColor, s)
			else
				part.Transparency = math.clamp(p.baseTrans + (s - 0.5) * 2.0 * p.amp, 0.0, 0.92)
			end
		end
	end
end)
