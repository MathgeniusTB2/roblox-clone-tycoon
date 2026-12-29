--!strict
-- Apex Clone Tycoon: Bespoke 3D Base Upgrade Visuals, Cannon Rigs & Reactive Landmarks.
--   - All 34 upgrades get a distinct, sculpted multi-part 3D model (zero generic placeholders!)
--   - Shared-pivot BulkMoveTo tags (set AFTER final CFrame/Parent/Attributes!)
--   - SmoothPlastic (Reflectance=0) enclosures for crisp interior coins/silhouettes/particles
--   - CastShadow=false on small trims/props; LightInfluence=0.12 on all plaques
--   - Balanced 6 PointLight slots across West, Center, NW, East, SE, and North

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local GameConfig = require(ReplicatedStorage.Shared.GameConfig)

local BasePropBuilder = {}

local BRASS  = Color3.fromRGB(214, 172, 74)
local COPPER = Color3.fromRGB(196, 122, 68)
local SLATE  = Color3.fromRGB(36, 44, 58)
local STEEL  = Color3.fromRGB(58, 66, 82)
local DARK   = Color3.fromRGB(22, 28, 40)
local GOLD   = Color3.fromRGB(255, 214, 86)
local CYAN   = Color3.fromRGB(68, 216, 244)
local TEAL   = Color3.fromRGB(72, 224, 196)
local VIOLET = Color3.fromRGB(182, 124, 255)
local AMBER  = Color3.fromRGB(255, 148, 56)
local EMERALD= Color3.fromRGB(92, 236, 152)
local LIMESTONE = Color3.fromRGB(208, 198, 178)

local ZONE_COLORS = {
	chamber = Color3.fromRGB(246, 192, 68),
	armory  = Color3.fromRGB(68,  206, 242),
	launch  = Color3.fromRGB(248, 132, 62),
	utility = Color3.fromRGB(98,  232, 152),
}

-- Verified plaque facing direction in baseCF local space (40° tilted bezel, zero blocked facings!)
local PLAQUE_FACING: { [string]: string } = {
	chamber_unlock = "+X", chamber_cap_1 = "+X", chamber_tier_dash = "+Z", chamber_magnet_1 = "+Z",
	chamber_tier_leap = "+X", chamber_cap_2 = "+X", chamber_tier_grap = "+X", chamber_tier_apex = "+X",
	chamber_cap_3 = "+X", chamber_overclock = "+X",
	chamber_rate_1 = "+X", chamber_life_1 = "+Z", chamber_speed_1 = "+X", chamber_echo_link = "+X",
	self_speed = "+Z", self_magnet = "-X", self_tether = "-X",
	self_dash = "+Z", self_leap = "+Z", self_grapple = "+Z",
	self_dash_cd = "+Z", self_air_boost = "+Z", self_combo = "+Z",
	launcher_t2 = "+Z", launcher_t3 = "+Z", launcher_t4 = "+Z", launcher_t5 = "+Z",
	vault_tube_1 = "-X", vault_tube_2 = "+Z", vault_tube_3 = "+Z",
	vault_scout = "-X", vault_interest = "+Z", gem_refiner = "+Z",
	gem_crown_aura = "+Z",
}

local SHORT_NAMES: { [string]: string } = {
	chamber_unlock = "CLONE CHAMBER", chamber_cap_1 = "CLONE BAY +1", chamber_rate_1 = "FAST VAT",
	chamber_tier_dash = "DASHER (T2)", chamber_echo_link = "ECHO-LINK", chamber_magnet_1 = "HIVE MAGNET",
	chamber_life_1 = "BATTERY +45%", chamber_tier_leap = "LEAPER (T3)", chamber_cap_2 = "CLONE BAY +2",
	chamber_speed_1 = "SPEED RIG", chamber_tier_grap = "GRAPPLER (T4)", chamber_tier_apex = "APEX (T5)",
	chamber_cap_3 = "MEGA BAY (8)", chamber_overclock = "OVERCLOCK",
	self_dash = "DASH BOOTS", self_speed = "STRIDER BOOTS", self_dash_cd = "TWIN COIL",
	self_magnet = "AURA MAGNET", self_leap = "LEAP PACK", self_combo = "THERMAL FLOW",
	self_air_boost = "GRAVITY COIL", self_grapple = "GRAPPLE BENCH", self_tether = "TETHER DERRICK",
	vault_tube_1 = "CASH DRIP I", vault_scout = "ORRERY TABLE", vault_tube_2 = "KINETIC REACTOR",
	vault_interest = "COMPOUND MINT", vault_tube_3 = "STEAM BOILER", gem_refiner = "GEM REFINERY",
	gem_crown_aura = "SOLAR CROWN",
}

local function mp(parent: Instance, name: string, size: Vector3, cf: CFrame, col: Color3, mat: Enum.Material?, trans: number?, shape: string?, collide: boolean?): BasePart
	local p: BasePart
	if shape == "Wedge" then
		p = Instance.new("WedgePart")
	else
		local bp = Instance.new("Part")
		if shape == "Cyl" then bp.Shape = Enum.PartType.Cylinder
		elseif shape == "Ball" then bp.Shape = Enum.PartType.Ball end
		p = bp
	end
	p.Name = name; p.Size = size; p.CFrame = cf; p.Anchored = true
	p.Color = col; p.Material = mat or Enum.Material.SmoothPlastic
	p.Transparency = trans or 0; p.Reflectance = 0.0
	p.CanCollide = (collide == true); p.CastShadow = false
	p.TopSurface = Enum.SurfaceType.Smooth; p.BottomSurface = Enum.SurfaceType.Smooth
	p.Parent = parent
	return p
end

-- Set CFrame, Parent & attributes BEFORE AddTag so client never caches origin restCF!
local function tagAnim(p: BasePart, tag: string, speed: number, amp: number, axis: string?, pivotCF: CFrame?, phase: number?)
	p:SetAttribute("AnimSpeed", speed)
	p:SetAttribute("AnimAmp", amp)
	p:SetAttribute("AnimAxis", axis or "Y")
	p:SetAttribute("AnimPhase", phase or 0)
	if pivotCF then
		p:SetAttribute("PivotCFrame", pivotCF)
	end
	CollectionService:AddTag(p, tag)
end

local function tagPulse(p: BasePart, speed: number, amp: number, mode: string?, altCol: Color3?, phase: number?)
	p:SetAttribute("AnimSpeed", speed)
	p:SetAttribute("AnimAmp", amp)
	p:SetAttribute("AnimPhase", phase or 0)
	p:SetAttribute("PulseMode", mode or "trans")
	if altCol then p:SetAttribute("PulseAltColor", altCol) end
	CollectionService:AddTag(p, "BaseAnimPulse")
end

local function addEmitter(parent: Instance, col: Color3, rate: number, speed: number, size0: number, lifeMin: number?, lifeMax: number?, spread: number?)
	local pe = Instance.new("ParticleEmitter", parent)
	pe.Color = ColorSequence.new(col)
	pe.Rate = rate; pe.Speed = NumberRange.new(speed * 0.6, speed)
	pe.Lifetime = NumberRange.new(lifeMin or 0.6, lifeMax or 1.2)
	pe.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, size0), NumberSequenceKeypoint.new(1, 0) })
	pe.LightEmission = 0.72
	pe.SpreadAngle = Vector2.new(spread or 28, spread or 28)
	return pe
end

local function addBeam(parent: Instance, pA: BasePart, offA: Vector3, pB: BasePart, offB: Vector3, col: Color3, width: number, trans: number?)
	local a0 = Instance.new("Attachment", pA); a0.Position = offA
	local a1 = Instance.new("Attachment", pB); a1.Position = offB
	local bm = Instance.new("Beam", parent)
	bm.Attachment0 = a0; bm.Attachment1 = a1
	bm.Color = ColorSequence.new(col)
	bm.Width0 = width; bm.Width1 = width
	bm.LightEmission = 0.5; bm.Transparency = NumberSequence.new(trans or 0.1)
	bm.FaceCamera = true; bm.Segments = 6
	return bm
end

local function getBaseCF(baseFolder: Instance): CFrame
	local fl = baseFolder:FindFirstChild("Floor") :: BasePart?
	if fl then
		-- Floor is centered at baseCF local Z=+2, Y=-1.8!
		return fl.CFrame * CFrame.new(0, fl.Size.Y * 0.5, -2)
	end
	return CFrame.new()
end

-- Build 40-degree upward-tilted dark-slate & brushed-brass pedestal plaque (tuned LightInfluence=0.12)
local function addPedestalPlaque(m: Model, originCF: CFrame, facing: string, text: string, accent: Color3, radius: number?)
	local r = radius or 4.0
	local rotY = 0
	if facing == "+Z" then rotY = 0
	elseif facing == "-Z" then rotY = math.pi
	elseif facing == "+X" then rotY = math.pi * 0.5
	elseif facing == "-X" then rotY = -math.pi * 0.5 end
	local cf = originCF * CFrame.Angles(0, rotY, 0) * CFrame.new(0, 0.72, r) * CFrame.Angles(math.rad(-40), 0, 0)
	local pl = mp(m, "Plaque", Vector3.new(4.8, 1.05, 0.18), cf, DARK, Enum.Material.Metal)
	local sg = Instance.new("SurfaceGui", pl)
	sg.Face = Enum.NormalId.Back
	sg.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud; sg.PixelsPerStud = 48
	sg.LightInfluence = 0.12; sg.AlwaysOnTop = false
	local bg = Instance.new("Frame", sg); bg.Size = UDim2.fromScale(1, 1)
	bg.BackgroundColor3 = DARK; bg.BackgroundTransparency = 0.08; bg.BorderSizePixel = 0
	Instance.new("UICorner", bg).CornerRadius = UDim.new(0, 6)
	local pad = Instance.new("UIPadding", bg)
	pad.PaddingLeft = UDim.new(0, 8); pad.PaddingRight = UDim.new(0, 8)
	pad.PaddingTop = UDim.new(0, 5); pad.PaddingBottom = UDim.new(0, 5)
	local st = Instance.new("UIStroke", bg); st.Color = accent; st.Thickness = 1.0; st.Transparency = 0.45
	local tl = Instance.new("TextLabel", bg); tl.Size = UDim2.fromScale(1, 1); tl.Position = UDim2.fromScale(0, 0)
	tl.BackgroundTransparency = 1; tl.Font = Enum.Font.GothamBold; tl.TextScaled = true
	tl.TextStrokeTransparency = 0.92; tl.TextStrokeColor3 = Color3.fromRGB(10, 14, 22)
	tl.TextColor3 = Color3.fromRGB(236, 234, 226); tl.Text = text
end

local function makePedestal(m: Model, cf: CFrame, accent: Color3, isGem: boolean, wide: number?)
	local w = wide or 7.6
	mp(m, "PedTrim", Vector3.new(w + 0.5, 0.24, w + 0.5), cf * CFrame.new(0, 0.12, 0), isGem and VIOLET or BRASS, Enum.Material.Metal)
	mp(m, "PedBase", Vector3.new(w, 0.58, w), cf * CFrame.new(0, 0.52, 0), SLATE, Enum.Material.Slate)
	mp(m, "PedAccent", Vector3.new(w - 0.5, 0.12, w - 0.5), cf * CFrame.new(0, 0.86, 0), accent, Enum.Material.Neon, 0.35)
end

-- Helper to build a clean miniature clone figure inside stasis pods / showcases
local function makeMiniFigure(m: Model, piv: CFrame, yOff: number, bodyCol: Color3, scale: number, tagKind: string?, speed: number?, amp: number?, phase: number?)
	local torso = mp(m, "FigTorso", Vector3.new(1.5 * scale, 2.2 * scale, 0.9 * scale), piv * CFrame.new(0, yOff, 0), bodyCol, Enum.Material.SmoothPlastic, 0)
	local head  = mp(m, "FigHead",  Vector3.new(1.1 * scale, 1.1 * scale, 1.1 * scale), piv * CFrame.new(0, yOff + 1.65 * scale, 0), Color3.fromRGB(240, 242, 248), Enum.Material.SmoothPlastic, 0, "Ball")
	local visor = mp(m, "FigVisor", Vector3.new(0.8 * scale, 0.34 * scale, 0.3 * scale), piv * CFrame.new(0, yOff + 1.65 * scale, -0.45 * scale), CYAN, Enum.Material.Neon, 0)
	if tagKind then
		tagAnim(torso, tagKind, speed or 2.0, amp or 0.35, "Y", piv, phase or 0)
		tagAnim(head,  tagKind, speed or 2.0, amp or 0.35, "Y", piv, phase or 0)
		tagAnim(visor, tagKind, speed or 2.0, amp or 0.35, "Y", piv, phase or 0)
	end
	return torso, head, visor
end

function BasePropBuilder.buildProp(baseFolder: Instance, builtFolder: Instance, pad: BasePart, def: any)
	if not baseFolder or not builtFolder or not pad or def.kind == "launcher" then return end
	local existing = builtFolder:FindFirstChild("Prop_" .. def.id)
	if existing then existing:Destroy() end

	local baseCF = getBaseCF(baseFolder)
	local localPos = Vector3.new(def.pos.X, 0, def.pos.Z)
	local cf = baseCF * CFrame.new(localPos)
	local isGem = (def.currency == "Gems")
	local accent = isGem and GOLD or (ZONE_COLORS[def.zone] or BRASS)

	local m = Instance.new("Model", builtFolder)
	m.Name = "Prop_" .. def.id
	local id = def.id

	-- Special flush walkable altar for Solar Crown centerpiece!
	if id == "gem_crown_aura" then
		local baseDisk = mp(m, "AltarBase", Vector3.new(0.15, 11.4, 11.4), cf * CFrame.new(0, 0.08, 0) * CFrame.Angles(0, 0, math.rad(90)), SLATE, Enum.Material.Slate, 0, "Cyl", true)
		baseDisk.CanCollide = true
		mp(m, "AltarGoldRing", Vector3.new(0.16, 9.8, 9.8), cf * CFrame.new(0, 0.12, 0) * CFrame.Angles(0, 0, math.rad(90)), BRASS, Enum.Material.Metal, 0, "Cyl", false)
		mp(m, "AltarSunCore", Vector3.new(0.18, 4.4, 4.4), cf * CFrame.new(0, 0.16, 0) * CFrame.Angles(0, 0, math.rad(90)), GOLD, Enum.Material.Neon, 0.15, "Cyl", false)
		-- 4 corner mini-pylons strictly OUTSIDE 12-stud central walking lane!
		for _, sx in ipairs({ -1, 1 }) do
			for _, sz in ipairs({ -1, 1 }) do
				local px, pz = sx * 7.2, sz * 7.2
				mp(m, "AltarPylon", Vector3.new(1.4, 3.6, 1.4), cf * CFrame.new(px, 1.8, pz), SLATE, Enum.Material.Metal, 0, nil, true)
				local orb = mp(m, "AltarOrb", Vector3.new(1.2, 1.2, 1.2), cf * CFrame.new(px, 4.2, pz), GOLD, Enum.Material.Neon, 0, "Ball")
				tagPulse(orb, 2.2, 0.25, "trans", nil, (sx + sz) * 0.7)
			end
		end
		addPedestalPlaque(m, cf, "+Z", SHORT_NAMES[id] or def.label, GOLD, 6.2)
		return m
	end

	-- Standard low beveled brass-trimmed pedestal (flush at Y=0, non-trapping!)
	local wide = (id == "vault_tube_3" or id == "chamber_cap_3" or id == "chamber_overclock") and 9.4 or 7.8
	makePedestal(m, cf, accent, isGem, wide)
	addPedestalPlaque(m, cf, PLAQUE_FACING[id] or "+Z", SHORT_NAMES[id] or def.label, accent, wide * 0.54)

	-- ===== WEST WING: CLONE FOUNDRY (14 BESPOKE MODELS) =====
	if id == "chamber_unlock" then
		mp(m, "Desk", Vector3.new(4.8, 2.6, 2.4), cf * CFrame.new(0, 2.2, -1.2), STEEL, Enum.Material.Metal, 0, nil, true)
		local scr = mp(m, "Screen", Vector3.new(4.2, 1.6, 0.22), cf * CFrame.new(0, 3.2, -0.3) * CFrame.Angles(math.rad(-26), 0, 0), GOLD, Enum.Material.Neon, 0.15)
		tagPulse(scr, 2.2, 0.28, "trans")
		for _, sx in ipairs({ -1.7, 1.7 }) do
			mp(m, "BulbCap", Vector3.new(1.2, 0.5, 1.2), cf * CFrame.new(sx, 3.9, -1.6), BRASS, Enum.Material.Metal)
			mp(m, "Bulb", Vector3.new(1.0, 1.6, 1.0), cf * CFrame.new(sx, 4.8, -1.6), Color3.fromRGB(255, 224, 128), Enum.Material.Neon, 0.1, "Ball")
		end
		-- 4-stud stub pipe straight west toward chamber_rate_1 (clear of echo_link!)
		mp(m, "StubPipe", Vector3.new(4.2, 0.9, 0.9), cf * CFrame.new(-4.8, 0.65, 0), BRASS, Enum.Material.Metal, 0, "Cyl")
		addEmitter(scr, GOLD, 4, 5, 0.5, 0.5, 1.0, 35)

	elseif id == "chamber_cap_1" then
		local piv = cf * CFrame.new(0, 3.8, -0.8)
		mp(m, "PodBase", Vector3.new(1.1, 4.6, 4.6), cf * CFrame.new(0, 1.4, -0.8) * CFrame.Angles(0, 0, math.rad(90)), STEEL, Enum.Material.Metal, 0, "Cyl")
		mp(m, "PodGlass", Vector3.new(5.4, 3.9, 3.9), cf * CFrame.new(0, 4.6, -0.8) * CFrame.Angles(0, 0, math.rad(90)), Color3.fromRGB(118, 212, 238), Enum.Material.SmoothPlastic, 0.75, "Cyl")
		mp(m, "PodCap", Vector3.new(1.1, 4.8, 4.8), cf * CFrame.new(0, 7.6, -0.8) * CFrame.Angles(0, 0, math.rad(90)), BRASS, Enum.Material.Metal, 0, "Cyl")
		makeMiniFigure(m, piv, 0, Color3.fromRGB(255, 198, 72), 0.75, "BaseAnimBob", 1.8, 0.35, 0.3)

	elseif id == "chamber_rate_1" then
		mp(m, "Manifold", Vector3.new(5.6, 3.0, 3.2), cf * CFrame.new(0, 2.4, -0.8), STEEL, Enum.Material.Metal, 0, nil, true)
		for _, sx in ipairs({ -1.7, 1.7 }) do
			mp(m, "CylBody", Vector3.new(2.8, 1.9, 1.9), cf * CFrame.new(sx, 3.6, -0.8) * CFrame.Angles(0, 0, math.rad(90)), COPPER, Enum.Material.Metal, 0, "Cyl")
			local bel = mp(m, "BellowsCap", Vector3.new(0.65, 2.3, 2.3), cf * CFrame.new(sx, 5.2, -0.8) * CFrame.Angles(0, 0, math.rad(90)), BRASS, Enum.Material.Metal, 0, "Cyl")
			tagAnim(bel, "BaseAnimBob", 3.4, 0.45, "Y", nil, (sx > 0) and math.pi or 0)
		end
		mp(m, "Gauge", Vector3.new(0.45, 2.0, 2.0), cf * CFrame.new(0, 3.4, 1.0) * CFrame.Angles(0, math.pi * 0.5, 0), LIMESTONE, Enum.Material.SmoothPlastic, 0, "Cyl")
		mp(m, "Coil", Vector3.new(4.4, 0.7, 0.7), cf * CFrame.new(0, 5.4, -2.0), COPPER, Enum.Material.Metal, 0, "Cyl")

	elseif id == "chamber_tier_dash" then
		-- Wind-Gate Dash Arch (sleek cyan speed-ring portal)
		for _, sx in ipairs({ -2.6, 2.6 }) do
			mp(m, "ArchPier", Vector3.new(1.1, 6.2, 1.6), cf * CFrame.new(sx, 4.0, -0.8), SLATE, Enum.Material.Metal)
		end
		mp(m, "ArchTop", Vector3.new(6.8, 1.1, 1.9), cf * CFrame.new(0, 7.2, -0.8), BRASS, Enum.Material.Metal)
		local ring = mp(m, "DashPortal", Vector3.new(0.55, 4.6, 4.6), cf * CFrame.new(0, 4.0, -0.8) * CFrame.Angles(0, math.pi * 0.5, 0), CYAN, Enum.Material.Neon, 0.35, "Cyl")
		tagPulse(ring, 3.2, 0.25, "trans")
		makeMiniFigure(m, cf * CFrame.new(0, 3.6, -0.4) * CFrame.Angles(math.rad(-22), 0, 0), 0, CYAN, 0.72)
		addEmitter(ring, CYAN, 4, 9, 0.45, 0.4, 0.8, 18)

	elseif id == "chamber_life_1" then
		mp(m, "Rack", Vector3.new(5.4, 1.2, 3.2), cf * CFrame.new(0, 1.5, -0.8), DARK, Enum.Material.Metal)
		for i, sx in ipairs({ -1.5, 1.5 }) do
			mp(m, "CellCasing", Vector3.new(8.2, 2.2, 2.2), cf * CFrame.new(sx, 6.0, -0.8) * CFrame.Angles(0, 0, math.rad(90)), SLATE, Enum.Material.Metal, 0, "Cyl")
			local core = mp(m, "CellCore", Vector3.new(6.8, 1.5, 1.5), cf * CFrame.new(sx, 6.0, -0.2) * CFrame.Angles(0, 0, math.rad(90)), EMERALD, Enum.Material.Neon, 0.1, "Cyl")
			tagPulse(core, 2.4, 0.25, "color", GOLD, i * 1.6)
			mp(m, "CellCap", Vector3.new(0.9, 2.6, 2.6), cf * CFrame.new(sx, 10.2, -0.8) * CFrame.Angles(0, 0, math.rad(90)), BRASS, Enum.Material.Metal, 0, "Cyl")
		end
		mp(m, "CrossBar", Vector3.new(5.2, 0.7, 1.2), cf * CFrame.new(0, 10.4, -0.8), BRASS, Enum.Material.Metal)

	elseif id == "chamber_echo_link" then
		for _, sx in ipairs({ -2.4, 2.4 }) do
			mp(m, "Pylon", Vector3.new(1.2, 7.6, 1.2), cf * CFrame.new(sx, 4.7, -0.6), SLATE, Enum.Material.Metal)
			mp(m, "PylonCap", Vector3.new(1.8, 0.7, 1.8), cf * CFrame.new(sx, 8.7, -0.6), AMBER, Enum.Material.Metal)
		end
		local ember = mp(m, "EmberCore", Vector3.new(2.4, 2.4, 2.4), cf * CFrame.new(0, 5.8, -0.6), AMBER, Enum.Material.Neon, 0, "Ball")
		tagPulse(ember, 2.8, 0.35, "color", GOLD)
		addBeam(m, ember, Vector3.new(-2.4, 0, 0), ember, Vector3.new(2.4, 0, 0), AMBER, 0.45, 0.1)
		-- Clear thermal heat pipe linking Echo-Link (-46, 0) -> Grand Clone Vat (-56, -24)
		local pStart = cf.Position + Vector3.new(0, 0.75, 0)
		local pEnd = (baseCF * CFrame.new(-56, 0.75, -24)).Position
		local pipeLen = (pEnd - pStart).Magnitude - 6.0
		if pipeLen > 4 then
			local pDir = (pEnd - pStart).Unit
			local mid = pStart + pDir * ((pipeLen * 0.5) + 3.0)
			mp(m, "VatHeatPipe", Vector3.new(0.85, 0.85, pipeLen), CFrame.lookAt(mid, pEnd), AMBER, Enum.Material.Neon, 0.28)
		end
		addEmitter(ember, AMBER, 4, 6, 0.5, 0.5, 1.0, 45)

	elseif id == "chamber_magnet_1" then
		mp(m, "CraneMast", Vector3.new(1.4, 7.6, 1.4), cf * CFrame.new(0, 4.6, -1.0), STEEL, Enum.Material.Metal)
		local piv = cf * CFrame.new(0, 8.6, -1.0)
		local bar = mp(m, "MagBar", Vector3.new(5.6, 1.1, 1.2), piv, SLATE, Enum.Material.Metal)
		local pL  = mp(m, "MagPoleL", Vector3.new(1.1, 2.2, 1.2), piv * CFrame.new(-2.25, -1.4, 0), Color3.fromRGB(224, 72, 72), Enum.Material.SmoothPlastic)
		local pR  = mp(m, "MagPoleR", Vector3.new(1.1, 2.2, 1.2), piv * CFrame.new( 2.25, -1.4, 0), Color3.fromRGB(68, 152, 242), Enum.Material.SmoothPlastic)
		tagAnim(bar, "BaseAnimSpin", 1.35, 0, "Y", piv)
		tagAnim(pL,  "BaseAnimSpin", 1.35, 0, "Y", piv)
		tagAnim(pR,  "BaseAnimSpin", 1.35, 0, "Y", piv)
		addEmitter(bar, GOLD, 3, 5, 0.4, 0.5, 1.0, 90)

	elseif id == "chamber_tier_leap" then
		mp(m, "LaunchRing", Vector3.new(0.75, 5.4, 5.4), cf * CFrame.new(0, 1.25, -0.6) * CFrame.Angles(0, 0, math.rad(90)), VIOLET, Enum.Material.Neon, 0.1, "Cyl")
		for _, sx in ipairs({ -1.8, 1.8 }) do
			mp(m, "SpringPost", Vector3.new(0.9, 3.6, 0.9), cf * CFrame.new(sx, 2.6, -0.6), BRASS, Enum.Material.Metal)
		end
		makeMiniFigure(m, cf * CFrame.new(0, 6.2, -0.6), 0, VIOLET, 0.85, "BaseAnimBob", 2.6, 1.15, 0.0)

	elseif id == "chamber_cap_2" then
		for i, sx in ipairs({ -2.1, 2.1 }) do
			mp(m, "TwinBase", Vector3.new(0.9, 3.4, 3.4), cf * CFrame.new(sx, 1.3, -0.8) * CFrame.Angles(0, 0, math.rad(90)), STEEL, Enum.Material.Metal, 0, "Cyl")
			mp(m, "TwinGlass", Vector3.new(5.6, 2.9, 2.9), cf * CFrame.new(sx, 4.4, -0.8) * CFrame.Angles(0, 0, math.rad(90)), Color3.fromRGB(118, 212, 238), Enum.Material.SmoothPlastic, 0.74, "Cyl")
			mp(m, "TwinCap", Vector3.new(0.9, 3.6, 3.6), cf * CFrame.new(sx, 7.6, -0.8) * CFrame.Angles(0, 0, math.rad(90)), BRASS, Enum.Material.Metal, 0, "Cyl")
			makeMiniFigure(m, cf * CFrame.new(sx, 4.2, -0.8), 0, GOLD, 0.62, "BaseAnimBob", 2.0, 0.4, i * 1.6)
		end
		mp(m, "TwinArch", Vector3.new(5.8, 1.1, 2.2), cf * CFrame.new(0, 8.2, -0.8), BRASS, Enum.Material.Metal)

	elseif id == "chamber_speed_1" then
		-- Aerodynamic Wind-Tunnel Cowl
		mp(m, "Cowl", Vector3.new(5.8, 5.4, 5.4), cf * CFrame.new(0, 4.4, -0.6) * CFrame.Angles(0, math.pi * 0.5, 0), STEEL, Enum.Material.Metal, 0, "Cyl")
		mp(m, "CowlTrim", Vector3.new(0.6, 6.1, 6.1), cf * CFrame.new(0, 4.4, 2.1) * CFrame.Angles(0, math.pi * 0.5, 0), BRASS, Enum.Material.Metal, 0, "Cyl")
		local piv = cf * CFrame.new(0, 4.4, 2.4)
		for bi = 0, 2 do
			local bl = mp(m, "Vane_" .. bi, Vector3.new(4.6, 0.7, 0.25), piv * CFrame.Angles(0, 0, bi * math.pi / 3), CYAN, Enum.Material.Neon, 0)
			tagAnim(bl, "BaseAnimSpin", 4.5, 0, "Z", piv)
		end

	elseif id == "chamber_tier_grap" then
		-- 12t Overhead Twin-Arch Swing Rig (horizontal arch + Beam cable!)
		for _, sx in ipairs({ -3.2, 3.2 }) do
			mp(m, "GrapPier", Vector3.new(1.2, 10.6, 1.4), cf * CFrame.new(sx, 6.2, -0.6), SLATE, Enum.Material.Metal, 0, nil, true)
		end
		local beamTop = mp(m, "GrapArch", Vector3.new(8.2, 1.2, 2.0), cf * CFrame.new(0, 11.6, -0.6), AMBER, Enum.Material.Metal)
		mp(m, "GrapFin", Vector3.new(8.8, 0.55, 2.4), cf * CFrame.new(0, 12.2, -0.6), BRASS, Enum.Material.Metal)
		local fig = makeMiniFigure(m, cf * CFrame.new(0, 5.2, -0.6), 0, AMBER, 0.9, "BaseAnimBob", 2.0, 0.9, 0.2)
		addBeam(m, beamTop, Vector3.new(0, -0.5, 0), fig, Vector3.new(0, 1.8, 0), Color3.fromRGB(255, 224, 152), 0.24, 0.05)

	elseif id == "chamber_tier_apex" then
		-- 15t Apex Sovereign Shrine (stepped obsidian-brass dais, golden colossus, 3 halos)
		mp(m, "Step1", Vector3.new(6.8, 1.4, 6.8), cf * CFrame.new(0, 1.5, -0.4), DARK, Enum.Material.Basalt, 0, nil, true)
		mp(m, "Step2", Vector3.new(5.2, 1.6, 5.2), cf * CFrame.new(0, 3.0, -0.4), SLATE, Enum.Material.Metal)
		mp(m, "StepNeon", Vector3.new(5.5, 0.35, 5.5), cf * CFrame.new(0, 3.9, -0.4), GOLD, Enum.Material.Neon, 0)
		makeMiniFigure(m, cf * CFrame.new(0, 7.2, -0.4), 0, GOLD, 1.65)
		mp(m, "Crown", Vector3.new(0.65, 1.8, 1.8), cf * CFrame.new(0, 11.6, -0.4) * CFrame.Angles(0, 0, math.rad(90)), GOLD, Enum.Material.Neon, 0, "Cyl")
		for hi, tilt in ipairs({ { 18, 0, 8.8 }, { -22, 42, 10.2 }, { 10, -35, 11.4 } }) do
			local hPiv = cf * CFrame.new(0, 8.2, -0.4) * CFrame.Angles(math.rad(tilt[1]), 0, math.rad(tilt[2]))
			local halo = mp(m, "ApexHalo_" .. hi, Vector3.new(0.35, tilt[3], tilt[3]), hPiv * CFrame.Angles(0, 0, math.rad(90)), GOLD, Enum.Material.Neon, 0.35, "Cyl")
			tagAnim(halo, "BaseAnimSpin", 0.9 + hi * 0.35, 0, "Y", hPiv, hi)
		end
		addEmitter(m:FindFirstChild("Crown") :: Instance, GOLD, 5, 7, 0.7, 0.7, 1.4, 40)

	elseif id == "chamber_cap_3" then
		-- 16.5t Triple Mega-Bay Rotunda (3 cryo-pods under ribbed brass dome!)
		mp(m, "RotBase", Vector3.new(1.6, 8.8, 8.8), cf * CFrame.new(0, 1.6, 0) * CFrame.Angles(0, 0, math.rad(90)), DARK, Enum.Material.Metal, 0, "Cyl", true)
		for pi = 0, 2 do
			local pa = pi * (math.pi * 2 / 3)
			local px, pz = math.cos(pa) * 2.7, math.sin(pa) * 2.7
			mp(m, "CryoPod_" .. pi, Vector3.new(8.2, 2.7, 2.7), cf * CFrame.new(px, 6.5, pz) * CFrame.Angles(0, 0, math.rad(90)), Color3.fromRGB(118, 212, 238), Enum.Material.SmoothPlastic, 0.74, "Cyl")
			mp(m, "CryoCore_" .. pi, Vector3.new(6.8, 1.2, 1.2), cf * CFrame.new(px, 6.5, pz) * CFrame.Angles(0, 0, math.rad(90)), GOLD, Enum.Material.Neon, 0, "Cyl")
		end
		mp(m, "RotCornice", Vector3.new(1.2, 9.8, 9.8), cf * CFrame.new(0, 11.2, 0) * CFrame.Angles(0, 0, math.rad(90)), BRASS, Enum.Material.Metal, 0, "Cyl")
		mp(m, "RotDome", Vector3.new(8.6, 7.0, 8.6), cf * CFrame.new(0, 12.6, 0), SLATE, Enum.Material.Metal, 0, "Ball")
		local fin = mp(m, "RotBeacon", Vector3.new(2.2, 2.2, 2.2), cf * CFrame.new(0, 16.5, 0), AMBER, Enum.Material.Neon, 0, "Ball")
		tagAnim(fin, "BaseAnimSpin", 2.0, 0, "Y", cf * CFrame.new(0, 16.5, 0))

	elseif id == "chamber_overclock" then
		-- 20t Flagship NW Overclock Tesla Spire + PointLight #3!
		mp(m, "OctPlinth", Vector3.new(8.6, 1.8, 8.6), cf * CFrame.new(0, 1.7, 0) * CFrame.Angles(0, math.rad(22.5), 0), DARK, Enum.Material.Basalt, 0, nil, true)
		mp(m, "SpireCore", Vector3.new(14.5, 2.6, 2.6), cf * CFrame.new(0, 9.6, 0) * CFrame.Angles(0, 0, math.rad(90)), SLATE, Enum.Material.Metal, 0, "Cyl")
		for ti, ty in ipairs({ 5.2, 8.2, 11.2, 14.2 }) do
			local sz = 7.4 - ti * 0.9
			local coil = mp(m, "TeslaCoil_" .. ti, Vector3.new(0.85, sz, sz), cf * CFrame.new(0, ty, 0) * CFrame.Angles(0, 0, math.rad(90)), BRASS, Enum.Material.Metal, 0, "Cyl")
			if ti == 2 or ti == 4 then
				tagAnim(coil, "BaseAnimSpin", (ti == 2) and 1.8 or -2.6, 0, "Y")
			end
		end
		local orb = mp(m, "PlasmaOrb", Vector3.new(3.8, 3.8, 3.8), cf * CFrame.new(0, 18.2, 0), GOLD, Enum.Material.Neon, 0, "Ball")
		tagAnim(orb, "BaseAnimBob", 2.8, 0.55, "Y")
		local pl = Instance.new("PointLight", orb)
		pl.Color = Color3.fromRGB(255, 214, 112); pl.Brightness = 1.4; pl.Range = 54; pl.Shadows = false
		addEmitter(orb, Color3.fromRGB(255, 232, 128), 5, 10, 0.65, 0.4, 0.9, 60)

	-- ===== EAST WING: ACROBAT ARMORY (9 BESPOKE MODELS) =====
	elseif id == "self_dash" then
		for i, sx in ipairs({ -1.5, 1.5 }) do
			mp(m, "Greave", Vector3.new(1.5, 2.6, 2.2), cf * CFrame.new(sx, 2.2, -0.4), STEEL, Enum.Material.Metal)
			mp(m, "Fin", Vector3.new(0.35, 1.6, 2.4), cf * CFrame.new(sx + (sx > 0 and 0.9 or -0.9), 2.8, 0.2) * CFrame.Angles(math.rad(25), 0, 0), CYAN, Enum.Material.SmoothPlastic)
			local hRing = mp(m, "DashRing_" .. i, Vector3.new(0.25, 2.6, 2.6), cf * CFrame.new(sx, 1.35, -0.4) * CFrame.Angles(0, 0, math.rad(90)), CYAN, Enum.Material.Neon, 0.2, "Cyl")
			tagPulse(hRing, 3.2, 0.25, "trans", nil, i * 1.4)
		end
		addEmitter(m:FindFirstChild("DashRing_1") :: Instance, CYAN, 4, 8, 0.4, 0.4, 0.8, 30)

	elseif id == "self_speed" then
		mp(m, "Rail", Vector3.new(5.8, 0.5, 2.4), cf * CFrame.new(0, 1.15, -0.4), BRASS, Enum.Material.Metal)
		mp(m, "BootL", Vector3.new(1.2, 2.4, 2.6), cf * CFrame.new(-1.2, 2.5, -0.4), Color3.fromRGB(118, 198, 232), Enum.Material.SmoothPlastic)
		mp(m, "Wing", Vector3.new(0.3, 1.6, 3.2), cf * CFrame.new(-2.0, 3.4, 0.3) * CFrame.Angles(math.rad(28), 0, 0), GOLD, Enum.Material.Metal)
		local wr = mp(m, "WindRing", Vector3.new(0.35, 3.4, 3.4), cf * CFrame.new(0.8, 3.6, -0.4) * CFrame.Angles(0, math.pi * 0.5, 0), CYAN, Enum.Material.Neon, 0.25, "Cyl")
		tagAnim(wr, "BaseAnimBob", 2.4, 0.4, "Y")

	elseif id == "self_dash_cd" then
		for _, sx in ipairs({ -1.8, 1.8 }) do
			mp(m, "CoilBase", Vector3.new(1.6, 4.6, 1.6), cf * CFrame.new(sx, 3.2, -0.5), COPPER, Enum.Material.Metal)
			mp(m, "CoilTop", Vector3.new(2.0, 0.7, 2.0), cf * CFrame.new(sx, 5.7, -0.5), BRASS, Enum.Material.Metal)
		end
		local bus = mp(m, "BusBar", Vector3.new(4.2, 0.7, 0.7), cf * CFrame.new(0, 5.7, -0.5), TEAL, Enum.Material.Neon, 0.1)
		tagPulse(bus, 4.0, 0.25, "color", GOLD)

	elseif id == "self_magnet" then
		mp(m, "Dish", Vector3.new(0.7, 5.0, 5.0), cf * CFrame.new(0, 1.25, -0.4) * CFrame.Angles(0, 0, math.rad(90)), SLATE, Enum.Material.Metal, 0, "Cyl")
		mp(m, "Halo", Vector3.new(0.5, 3.8, 3.8), cf * CFrame.new(0, 4.6, -0.4) * CFrame.Angles(0, 0, math.rad(90)), BRASS, Enum.Material.Metal, 0, "Cyl")
		local piv = cf * CFrame.new(0, 4.6, -0.4)
		for si = 0, 2 do
			local a = si * math.pi * 2 / 3
			local sh = mp(m, "Shard_" .. si, Vector3.new(0.7, 0.7, 0.7), piv * CFrame.new(math.cos(a) * 2.5, 0, math.sin(a) * 2.5), CYAN, Enum.Material.Neon, 0, "Ball")
			tagAnim(sh, "BaseAnimSpin", 2.2, 0, "Y", piv, a)
		end

	elseif id == "self_leap" then
		mp(m, "PackFrame", Vector3.new(4.2, 3.8, 1.8), cf * CFrame.new(0, 3.2, -0.8), SLATE, Enum.Material.Metal, 0, nil, true)
		for i, sx in ipairs({ -1.2, 1.2 }) do
			mp(m, "Nozzle", Vector3.new(4.6, 1.5, 1.5), cf * CFrame.new(sx, 3.2, -0.6) * CFrame.Angles(0, 0, math.rad(90)), VIOLET, Enum.Material.Metal, 0, "Cyl")
			local ir = mp(m, "LeapRing_" .. i, Vector3.new(0.35, 2.2, 2.2), cf * CFrame.new(sx, 1.2, -0.6) * CFrame.Angles(0, 0, math.rad(90)), VIOLET, Enum.Material.Neon, 0.2, "Cyl")
			tagPulse(ir, 2.8, 0.3, "trans", nil, i * 1.4)
		end
		addEmitter(m:FindFirstChild("LeapRing_1") :: Instance, VIOLET, 4, 9, 0.5, 0.5, 1.0, 20)

	elseif id == "self_combo" then
		-- Thermal-Core Turbine Brazier (Armory tech palette!)
		mp(m, "Col", Vector3.new(2.8, 3.8, 2.8), cf * CFrame.new(0, 2.8, -0.4), SLATE, Enum.Material.Metal, 0, nil, true)
		mp(m, "RingBase", Vector3.new(0.7, 5.2, 5.2), cf * CFrame.new(0, 4.9, -0.4) * CFrame.Angles(0, 0, math.rad(90)), BRASS, Enum.Material.Metal, 0, "Cyl")
		local tRing = mp(m, "ThermRing", Vector3.new(0.6, 4.2, 4.2), cf * CFrame.new(0, 5.6, -0.4) * CFrame.Angles(0, 0, math.rad(90)), AMBER, Enum.Material.Neon, 0.1, "Cyl")
		tagAnim(tRing, "BaseAnimSpin", 2.4, 0, "Y")
		tagPulse(tRing, 2.4, 0.2, "color", CYAN)
		addEmitter(tRing, AMBER, 4, 6, 0.5, 0.5, 1.0, 35)

	elseif id == "self_air_boost" then
		mp(m, "EmitBase", Vector3.new(1.2, 4.6, 4.6), cf * CFrame.new(0, 1.5, -0.4) * CFrame.Angles(0, 0, math.rad(90)), SLATE, Enum.Material.Metal, 0, "Cyl")
		local gRing = mp(m, "GravRing", Vector3.new(0.7, 5.0, 5.0), cf * CFrame.new(0, 4.2, -0.4) * CFrame.Angles(0, 0, math.rad(90)), TEAL, Enum.Material.Neon, 0.2, "Cyl")
		tagPulse(gRing, 3.0, 0.28, "trans")
		mp(m, "CapFin", Vector3.new(1.6, 1.6, 1.6), cf * CFrame.new(0, 6.2, -0.4), CYAN, Enum.Material.Neon, 0, "Ball")

	elseif id == "self_grapple" then
		-- 9.5t Grapple Workbench (low bench silhouette!)
		mp(m, "Bench", Vector3.new(6.0, 2.8, 3.6), cf * CFrame.new(0, 2.3, -0.6), SLATE, Enum.Material.Metal, 0, nil, true)
		local spool = mp(m, "Spool", Vector3.new(2.8, 3.4, 3.4), cf * CFrame.new(-1.2, 5.2, -0.6) * CFrame.Angles(0, 0, math.rad(90)), BRASS, Enum.Material.Metal, 0, "Cyl")
		tagAnim(spool, "BaseAnimSpin", 1.8, 0, "Y")
		mp(m, "ClawStem", Vector3.new(0.8, 3.8, 0.8), cf * CFrame.new(1.8, 5.6, -0.6), STEEL, Enum.Material.Metal)
		for _, ca in ipairs({ -35, 0, 35 }) do
			mp(m, "ClawProng", Vector3.new(0.4, 2.4, 0.5), cf * CFrame.new(1.8, 8.2, -0.6) * CFrame.Angles(0, math.rad(ca * 3), math.rad(ca)), AMBER, Enum.Material.Metal)
		end

	elseif id == "self_tether" then
		-- 13t Lattice Derrick Tower (24p, 5.5t SE boom -> clear of grapple/magnet/T5 lane!)
		mp(m, "DerrickBase", Vector3.new(5.6, 1.6, 5.6), cf * CFrame.new(0, 1.7, 0), DARK, Enum.Material.Metal, 0, nil, true)
		for _, sx in ipairs({ -1.6, 1.6 }) do
			for _, sz in ipairs({ -1.6, 1.6 }) do
				mp(m, "MastLeg", Vector3.new(0.65, 11.2, 0.65), cf * CFrame.new(sx * 0.72, 7.6, sz * 0.72), STEEL, Enum.Material.Metal)
			end
		end
		for _, ty in ipairs({ 4.5, 7.5, 10.5 }) do
			mp(m, "MastRing", Vector3.new(3.2, 0.45, 3.2), cf * CFrame.new(0, ty, 0), BRASS, Enum.Material.Metal)
			mp(m, "CoilGlow", Vector3.new(2.2, 0.25, 2.2), cf * CFrame.new(0, ty + 0.3, 0), CYAN, Enum.Material.Neon, 0.1)
		end
		-- 5.5t angled SE boom (+X, +Z) -> verified 18.5t clear of self_grapple & self_magnet!
		local boomCF = cf * CFrame.new(0, 12.6, 0) * CFrame.Angles(0, math.rad(-45), 0)
		local boom = mp(m, "Boom", Vector3.new(5.8, 0.9, 1.1), boomCF * CFrame.new(2.7, 0, 0), BRASS, Enum.Material.Metal)
		local tipPos = (boomCF * CFrame.new(5.4, -0.2, 0)).Position
		local anchor = mp(m, "TetherAnchor", Vector3.new(1.8, 2.4, 1.8), CFrame.new(tipPos - Vector3.new(0, 3.6, 0)), GOLD, Enum.Material.Neon, 0, "Ball")
		tagAnim(anchor, "BaseAnimBob", 1.8, 0.7, "Y")
		addBeam(m, boom, Vector3.new(2.7, -0.4, 0), anchor, Vector3.new(0, 1.0, 0), CYAN, 0.22, 0.05)

	-- ===== SE WING: VAULT & INDUSTRY (7 BESPOKE MODELS) =====
	elseif id == "vault_tube_1" then
		mp(m, "TubeGlass", Vector3.new(6.0, 3.6, 3.6), cf * CFrame.new(0, 4.0, -0.4) * CFrame.Angles(0, 0, math.rad(90)), Color3.fromRGB(246, 206, 118), Enum.Material.SmoothPlastic, 0.75, "Cyl")
		mp(m, "TubeCap", Vector3.new(0.8, 4.2, 4.2), cf * CFrame.new(0, 7.2, -0.4) * CFrame.Angles(0, 0, math.rad(90)), BRASS, Enum.Material.Metal, 0, "Cyl")
		for ci = 0, 3 do
			mp(m, "Coin_" .. ci, Vector3.new(0.45, 2.2, 2.2), cf * CFrame.new(0, 1.4 + ci * 0.6, -0.4) * CFrame.Angles(0, 0, math.rad(90)), GOLD, Enum.Material.Metal, 0, "Cyl")
		end
		addEmitter(m:FindFirstChild("TubeCap") :: Instance, GOLD, 4, 5, 0.45, 0.5, 1.0, 35)

	elseif id == "vault_scout" then
		mp(m, "TableBase", Vector3.new(5.2, 2.6, 4.2), cf * CFrame.new(0, 2.2, -0.4), SLATE, Enum.Material.Metal, 0, nil, true)
		mp(m, "MapSurface", Vector3.new(4.8, 0.25, 3.8), cf * CFrame.new(0, 3.6, -0.4), Color3.fromRGB(218, 206, 168), Enum.Material.SmoothPlastic)
		local globe = mp(m, "OrreryGlobe", Vector3.new(2.2, 2.2, 2.2), cf * CFrame.new(0, 5.4, -0.4), CYAN, Enum.Material.SmoothPlastic, 0, "Ball")
		local oRing = mp(m, "OrreryRing", Vector3.new(0.28, 3.6, 3.6), cf * CFrame.new(0, 5.4, -0.4) * CFrame.Angles(math.rad(22), 0, math.rad(90)), BRASS, Enum.Material.Metal, 0, "Cyl")
		tagAnim(oRing, "BaseAnimSpin", 1.8, 0, "Y", globe.CFrame)

	elseif id == "vault_tube_2" then
		mp(m, "DrumGlass", Vector3.new(6.8, 5.2, 5.2), cf * CFrame.new(0, 4.4, -0.4) * CFrame.Angles(0, 0, math.rad(90)), Color3.fromRGB(118, 232, 178), Enum.Material.SmoothPlastic, 0.74, "Cyl")
		mp(m, "DrumCap", Vector3.new(1.0, 5.8, 5.8), cf * CFrame.new(0, 8.0, -0.4) * CFrame.Angles(0, 0, math.rad(90)), BRASS, Enum.Material.Metal, 0, "Cyl")
		local rPiv = cf * CFrame.new(0, 4.4, -0.4)
		local core = mp(m, "ReactorCore", Vector3.new(5.6, 1.8, 1.8), rPiv * CFrame.Angles(0, 0, math.rad(90)), EMERALD, Enum.Material.Neon, 0, "Cyl")
		local fin  = mp(m, "ReactorFin",  Vector3.new(4.2, 4.6, 0.45), rPiv, COPPER, Enum.Material.Metal)
		tagAnim(core, "BaseAnimSpin", 3.6, 0, "Y", rPiv)
		tagAnim(fin,  "BaseAnimSpin", 3.6, 0, "Y", rPiv)

	elseif id == "vault_interest" then
		mp(m, "MintFrame", Vector3.new(5.4, 4.6, 3.6), cf * CFrame.new(0, 3.2, -0.4), SLATE, Enum.Material.Metal, 0, nil, true)
		for i, sx in ipairs({ -1.3, 1.3 }) do
			local g = mp(m, "MintGear_" .. i, Vector3.new(0.55, 2.8, 2.8), cf * CFrame.new(sx, 5.8, 1.3) * CFrame.Angles(0, math.pi * 0.5, 0), BRASS, Enum.Material.Metal, 0, "Cyl")
			tagAnim(g, "BaseAnimSpin", (i == 1) and 2.2 or -2.2, 0, "Z")
		end
		for ig = 0, 2 do
			mp(m, "MintIngot_" .. ig, Vector3.new(1.5, 0.55, 0.85), cf * CFrame.new(0, 1.3 + ig * 0.55, 2.2), GOLD, Enum.Material.Metal)
		end

	elseif id == "vault_tube_3" then
		-- 10.5t wide horizontal Steam-Boiler Smokestack Generator (stays below 14t Gem Refinery!)
		mp(m, "Boiler", Vector3.new(6.8, 4.4, 4.4), cf * CFrame.new(0, 3.4, -0.4), STEEL, Enum.Material.Metal, 0, "Cyl", true)
		mp(m, "BoilerBand", Vector3.new(0.8, 4.8, 4.8), cf * CFrame.new(-1.8, 3.4, -0.4), BRASS, Enum.Material.Metal, 0, "Cyl")
		mp(m, "BoilerBand2", Vector3.new(0.8, 4.8, 4.8), cf * CFrame.new( 1.8, 3.4, -0.4), BRASS, Enum.Material.Metal, 0, "Cyl")
		local stack = mp(m, "SmokeStack", Vector3.new(6.2, 1.8, 1.8), cf * CFrame.new(-2.0, 7.4, -1.2) * CFrame.Angles(0, 0, math.rad(90)), DARK, Enum.Material.Metal, 0, "Cyl")
		local wheel = mp(m, "Flywheel", Vector3.new(0.55, 4.6, 4.6), cf * CFrame.new(3.6, 3.4, -0.4), COPPER, Enum.Material.Metal, 0, "Cyl")
		tagAnim(wheel, "BaseAnimSpin", 2.8, 0, "X")
		addEmitter(stack, Color3.fromRGB(228, 232, 240), 3, 7, 1.1, 0.8, 1.6, 20)

	elseif id == "gem_refiner" then
		-- 14t Gem Refinery Prism Tower (leads SE skyline w/ vertical emissive beam!)
		mp(m, "Hopper", Vector3.new(5.2, 3.2, 5.2), cf * CFrame.new(0, 2.5, -0.4), SLATE, Enum.Material.Metal, 0, nil, true)
		mp(m, "Chute", Vector3.new(3.2, 6.2, 3.2), cf * CFrame.new(0, 6.8, -0.4), STEEL, Enum.Material.Metal)
		mp(m, "ChuteGlow", Vector3.new(1.1, 6.0, 1.1), cf * CFrame.new(0, 6.8, 1.1), VIOLET, Enum.Material.Neon, 0.1)
		local prism = mp(m, "RefinerCrystal", Vector3.new(3.2, 4.4, 3.2), cf * CFrame.new(0, 12.2, -0.4) * CFrame.Angles(0, math.rad(45), 0), Color3.fromRGB(228, 168, 255), Enum.Material.Neon, 0)
		tagAnim(prism, "BaseAnimSpin", 1.8, 0, "Y")
		addBeam(m, prism, Vector3.new(0, 2.2, 0), prism, Vector3.new(0, 12.0, 0), VIOLET, 1.4, 0.48)
		addEmitter(prism, VIOLET, 4, 7, 0.6, 0.6, 1.2, 45)
	end

	return m
end

-- Build articulated deck-mounted cannon carriage (breech strictly inside local Z<=+2.8, X in [-4.1..4.1]!)
function BasePropBuilder.buildCannonRig(baseFolder: Instance, cannonPart: BasePart, targetTier: number)
	local rigName = "CannonRig_T" .. targetTier
	local old = baseFolder:FindFirstChild(rigName)
	if old then old:Destroy() end

	local tier = GameConfig.WORLD_TIERS[targetTier]
	local cf = cannonPart.CFrame * CFrame.new(0, 0.5, 0) -- centered on deck just above trigger pad
	local m = Instance.new("Model", baseFolder)
	m.Name = rigName

	local bLen = (targetTier == 2) and 7.5 or ((targetTier == 3) and 9.0 or ((targetTier == 4) and 11.0 or 13.5))
	local bWid = (targetTier == 2) and 1.6 or ((targetTier == 3) and 2.0 or ((targetTier == 4) and 2.8 or 3.6))
	local elev = (targetTier == 2) and -24 or ((targetTier == 3) and -30 or ((targetTier == 4) and -36 or -42))

	-- Low carriage cheeks flanking the trigger pad (breech kept north of Z=+2.8!)
	for _, sx in ipairs({ -3.3, 3.3 }) do
		mp(m, "Cheek", Vector3.new(1.1, 2.6, 5.2), cf * CFrame.new(sx, 1.3, -0.4), SLATE, Enum.Material.Metal)
		mp(m, "Trunnion", Vector3.new(1.4, 1.2, 1.2), cf * CFrame.new(sx, 2.6, -1.2), BRASS, Enum.Material.Metal)
	end
	local piv = cf * CFrame.new(0, 2.8, -1.4) * CFrame.Angles(math.rad(elev), 0, 0)
	if targetTier == 3 or targetTier == 5 then
		-- Twin-barrel / Twin-rail silhouette!
		for _, sx in ipairs({ -bWid * 0.42, bWid * 0.42 }) do
			mp(m, "Barrel", Vector3.new(bWid * 0.48, bWid * 0.48, bLen), piv * CFrame.new(sx, 0, -bLen * 0.44), (targetTier == 5) and DARK or STEEL, Enum.Material.Metal)
		end
	else
		mp(m, "Barrel", Vector3.new(bLen, bWid, bWid), piv * CFrame.new(0, 0, -bLen * 0.44) * CFrame.Angles(0, math.pi * 0.5, 0), STEEL, Enum.Material.Metal, 0, "Cyl")
	end
	mp(m, "Muzzle", Vector3.new(0.7, bWid * 1.28, bWid * 1.28), piv * CFrame.new(0, 0, -bLen * 0.88) * CFrame.Angles(0, math.pi * 0.5, 0), tier.color, Enum.Material.Neon, 0.1, "Cyl")
	if targetTier >= 4 then
		for _, sx in ipairs({ -3.8, 3.8 }) do
			mp(m, "BlastShield", Vector3.new(0.45, 3.4, 3.8), cf * CFrame.new(sx, 2.0, -2.6), DARK, Enum.Material.Metal)
		end
	end
	if targetTier == 5 then
		-- 3 Accelerator rings + rotating muzzle halo + PointLight #6!
		for ri = 1, 3 do
			local ring = mp(m, "AccelRing_" .. ri, Vector3.new(0.45, bWid * 1.55, bWid * 1.55), piv * CFrame.new(0, 0, -ri * 3.4) * CFrame.Angles(0, math.pi * 0.5, 0), GOLD, Enum.Material.Neon, 0.15, "Cyl")
			if ri == 3 then
				tagAnim(ring, "BaseAnimSpin", 3.4, 0, "X", piv * CFrame.new(0, 0, -ri * 3.4))
				local pl = Instance.new("PointLight", ring)
				pl.Color = GOLD; pl.Brightness = 1.2; pl.Range = 42; pl.Shadows = false
			end
		end
	end
	-- Muzzle burst attachment part (invisible anchor for :Emit(16))
	local fx = mp(m, "MuzzleFX", Vector3.new(0.5, 0.5, 0.5), piv * CFrame.new(0, 0, -bLen * 0.94), tier.color, Enum.Material.Neon, 1.0)
	local pe = addEmitter(fx, tier.color, 0, 26, 2.2, 0.35, 0.75, 25)
	pe.Name = "LaunchBurst"

	-- Angled front nameplate facing +Z player side (LightInfluence=0.12)
	local NAMES = { [2] = "T2 · AQUEDUCTS", [3] = "T3 · BELFRY", [4] = "T4 · SHIPYARD", [5] = "T5 · ASTROLABE" }
	addPedestalPlaque(m, cf * CFrame.new(0, -0.5, 0), "+Z", NAMES[targetTier] or ("T" .. targetTier), tier.color, 4.4)
end

function BasePropBuilder.fireCannonFX(baseFolder: Instance, targetTier: number)
	local rig = baseFolder and baseFolder:FindFirstChild("CannonRig_T" .. targetTier)
	local fx = rig and rig:FindFirstChild("MuzzleFX")
	local pe = fx and fx:FindFirstChild("LaunchBurst") :: ParticleEmitter?
	if pe then pe:Emit(16) end
end

-- Toggle reactive Armory Shrines, Vault bullion/pipes, Overhead Solar Crown & local Wing Conduits!
function BasePropBuilder.applyReactiveLandmarks(baseFolder: Instance, st: any)
	if not baseFolder or not st then return end
	local owned = st.ownedPads or {}

	-- 1. Armory Pavilion 4 full-height status shrines
	local armMap = {
		Boots   = owned.self_speed == true,
		Dash    = owned.self_dash == true,
		Leap    = owned.self_leap == true,
		Grapple = owned.self_grapple == true,
	}
	for k, on in pairs(armMap) do
		local g = baseFolder:FindFirstChild("ArmoryGlow_" .. k)
		if g and g:IsA("BasePart") then
			g.Transparency = on and 0.08 or 0.85
		end
	end

	-- 2. Grand Vault bullion stages & status beacon
	local vCount = (owned.vault_tube_1 and 1 or 0) + (owned.vault_tube_2 and 1 or 0) + (owned.vault_tube_3 and 1 or 0)
		+ (owned.vault_interest and 1 or 0) + (owned.gem_refiner and 1 or 0)
	for vi = 1, 5 do
		local bar = baseFolder:FindFirstChild("VaultStage_" .. vi)
		if bar and bar:IsA("BasePart") then
			bar.Transparency = (vi <= vCount) and 0.0 or 1.0
		end
	end
	local vb = baseFolder:FindFirstChild("VaultBeacon")
	if vb and vb:IsA("BasePart") then
		vb.Color = (vCount >= 3) and EMERALD or ((vCount >= 1) and GOLD or Color3.fromRGB(92, 98, 114))
	end

	-- 3. Overhead Solar Crown Arch (ignites on gem_crown_aura!)
	local crownOn = (owned.gem_crown_aura == true)
	local crownFolder = baseFolder:FindFirstChild("SolarCrownAssembly")
	if crownFolder then
		for _, p in ipairs(crownFolder:GetChildren()) do
			if p:IsA("BasePart") then
				if p.Name == "CrownCore" then
					p.Material = crownOn and Enum.Material.Neon or Enum.Material.SmoothPlastic
					p.Color = crownOn and GOLD or Color3.fromRGB(168, 148, 102)
					p.Transparency = crownOn and 0.05 or 0.55
					local pl = p:FindFirstChildOfClass("PointLight")
					if pl then pl.Enabled = crownOn end
				elseif p.Name:match("^CrownRing_") then
					p.Material = crownOn and Enum.Material.Neon or Enum.Material.Metal
					p.Color = crownOn and GOLD or BRASS
				end
			end
		end
	end

	-- 4. Local per-wing Floor Circuit Conduits
	local conduits = baseFolder:FindFirstChild("Conduits")
	if conduits then
		for _, c in ipairs(conduits:GetChildren()) do
			if c:IsA("BasePart") then
				local fromId = c:GetAttribute("FromPad") :: string?
				local toId = c:GetAttribute("ToPad") :: string?
				local active = (fromId ~= nil and owned[fromId] == true)
				local both = (active and toId ~= nil and owned[toId] == true)
				c.Material = both and Enum.Material.Neon or Enum.Material.Metal
				c.Transparency = both and 0.05 or (active and 0.25 or 0.65)
			end
		end
	end

	-- 5. 4-Stage Base Evolution (Stage 1: 0-2, Stage 2: 3-14, Stage 3: 15-28, Stage 4: 29-34)
	local ownedCount = 0
	for _, isOwned in pairs(owned) do
		if isOwned == true then ownedCount += 1 end
	end
	local stage = 1
	if ownedCount >= 29 then
		stage = 4
	elseif ownedCount >= 15 then
		stage = 3
	elseif ownedCount >= 3 then
		stage = 2
	end
	baseFolder:SetAttribute("OwnedPadCount", ownedCount)
	baseFolder:SetAttribute("EvolutionStage", stage)

	local evoFolder = baseFolder:FindFirstChild("BaseEvolutionStages")
	if evoFolder then
		for _, part in ipairs(evoFolder:GetChildren()) do
			if part:IsA("BasePart") then
				local pName = part.Name
				if pName:match("^Stage2_") then
					local on = (stage >= 2)
					if pName:match("_Lens$") then
						part.Transparency = on and 0.08 or 1.0
					else
						part.Transparency = on and 0.0 or 1.0
					end
				elseif pName:match("^Stage3_") then
					local on = (stage >= 3)
					if pName:match("^Stage3_TurbineRing_") then
						part.Transparency = on and 0.14 or 1.0
					elseif pName == "Stage3_BannerTrim" then
						part.Transparency = on and 0.10 or 1.0
					else
						part.Transparency = on and 0.0 or 1.0
					end
				elseif pName:match("^Stage4_") then
					local on = (stage >= 4)
					if pName:match("^Stage4_RoyalTrim") then
						part.Transparency = on and 0.12 or 1.0
					else
						part.Transparency = on and 0.06 or 1.0
					end
				end
			end
		end
	end

	-- Harmonize Grand Clone Vat brass rings at Stage 4 Ascended Sky-Citadel (violet/gold -> brass below Stage 4)
	local GEM_VIOLET = Color3.fromRGB(190, 128, 255)
	local vatIdx = 0
	for _, ch in ipairs(baseFolder:GetChildren()) do
		if ch.Name == "VatRing" and ch:IsA("BasePart") then
			vatIdx += 1
			if stage >= 4 then
				ch.Material = Enum.Material.Neon
				ch.Color = (vatIdx % 2 == 1) and GOLD or GEM_VIOLET
			else
				ch.Material = Enum.Material.Metal
				ch.Color = BRASS
			end
		end
	end
end

function BasePropBuilder.resetReactiveLandmarks(baseFolder: Instance)
	if not baseFolder then return end
	for _, ch in ipairs(baseFolder:GetChildren()) do
		if ch.Name:match("^CannonRig_T") then ch:Destroy() end
	end
	BasePropBuilder.applyReactiveLandmarks(baseFolder, { ownedPads = {} })
end

return BasePropBuilder
