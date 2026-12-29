--!strict
-- Apex Clone Tycoon v2 (Iter 10): Seamless Horizon Ocean, Dressed Archipelago, Elevated Sky-Dock Hubs,
--   3D Armory Gear Models, Clone Chamber Hologram, Unified Signage & Sloped Viaduct Causeways!

local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local GameConfig = require(ReplicatedStorage.Shared.GameConfig)

local remotes = ReplicatedStorage:FindFirstChild("Remotes") or Instance.new("Folder", ReplicatedStorage)
remotes.Name = "Remotes"
local function getRE(n)
	local r = remotes:FindFirstChild(n)
	if not r then r = Instance.new("RemoteEvent", remotes); r.Name = n end
	return r
end
local LaunchPlayerRE = getRE("LaunchPlayer")

pcall(function() Lighting.LightingStyle = Enum.LightingStyle.Realistic end)
Lighting.GlobalShadows = true
Lighting.ShadowSoftness = 0.65
Lighting.ClockTime = 15.2
Lighting.GeographicLatitude = 22
Lighting.Brightness = 2.65
Lighting.ExposureCompensation = -0.05
Lighting.Ambient = Color3.fromRGB(98, 108, 126)
Lighting.OutdoorAmbient = Color3.fromRGB(150, 158, 176)
Lighting.ColorShift_Top = Color3.fromRGB(255, 224, 174)
Lighting.ColorShift_Bottom = Color3.fromRGB(88, 124, 162)
Lighting.EnvironmentDiffuseScale = 0.92
Lighting.EnvironmentSpecularScale = 1.0
for _, old in ipairs(Lighting:GetChildren()) do
	if old:IsA("Atmosphere") or old:IsA("Sky") or old:IsA("BloomEffect") or old:IsA("ColorCorrectionEffect") or old:IsA("SunRaysEffect") then
		old:Destroy()
	end
end
do
	-- Clean aerial perspective melting ocean into sky horizon without washing out citadel contrast!
	local atmo = Instance.new("Atmosphere", Lighting)
	atmo.Density = 0.25; atmo.Offset = 0.08; atmo.Haze = 1.55; atmo.Glare = 0.0
	atmo.Color = Color3.fromRGB(184, 214, 236); atmo.Decay = Color3.fromRGB(122, 160, 198)
	local sky = Instance.new("Sky", Lighting)
	sky.SkyboxRt = "rbxassetid://679786411"
	sky.SkyboxDn = "rbxassetid://680029379"
	sky.SkyboxUp = "rbxassetid://679787023"
	sky.SkyboxFt = "rbxassetid://679786832"
	sky.SkyboxBk = "rbxassetid://679786546"
	sky.SkyboxLf = "rbxassetid://679786679"
	sky.SunAngularSize = 4; sky.MoonAngularSize = 7
	local bloom = Instance.new("BloomEffect", Lighting)
	bloom.Intensity = 0.03; bloom.Size = 8; bloom.Threshold = 2.8
	local cc = Instance.new("ColorCorrectionEffect", Lighting)
	cc.Saturation = 0.06; cc.Contrast = 0.06; cc.Brightness = -0.02
	cc.TintColor = Color3.fromRGB(255, 249, 238)
	local sr = Instance.new("SunRaysEffect", Lighting)
	sr.Intensity = 0.0; sr.Spread = 0.3
end

local world = workspace:FindFirstChild("CloneWorld")
if world then world:Destroy() end
world = Instance.new("Folder"); world.Name = "CloneWorld"; world.Parent = workspace

local envFolder = Instance.new("Folder", world); envFolder.Name = "Environment"
local abyssFolder = Instance.new("Folder", world); abyssFolder.Name = "Abyss"
local basesFolder = Instance.new("Folder", world); basesFolder.Name = "Bases"
local crystalsFolder = Instance.new("Folder", world); crystalsFolder.Name = "ActiveCrystals"

local BRASS = Color3.fromRGB(214, 172, 74)

local function makePart(parent, name, size, cf, color, material, transparency, shape)
	local p
	if shape == "Wedge" then
		p = Instance.new("WedgePart")
	else
		p = Instance.new("Part")
		if shape == "Cylinder" then p.Shape = Enum.PartType.Cylinder
		elseif shape == "Sphere" then p.Shape = Enum.PartType.Ball end
	end
	p.Name = name; p.Size = size; p.CFrame = cf; p.Anchored = true
	p.Color = color; p.Material = material or Enum.Material.SmoothPlastic
	p.Transparency = transparency or 0
	p.TopSurface = Enum.SurfaceType.Smooth; p.BottomSurface = Enum.SurfaceType.Smooth
	p.Parent = parent
	return p
end

local function playerFromHit(hit)
	local ch = hit.Parent
	local plr = Players:GetPlayerFromCharacter(ch)
	if not plr and ch and ch.Parent then ch = ch.Parent; plr = Players:GetPlayerFromCharacter(ch) end
	return plr, ch
end

local function addParticles(parent, color, rate, speed)
	local pe = Instance.new("ParticleEmitter", parent)
	pe.Color = ColorSequence.new(color)
	pe.Rate = rate; pe.Speed = NumberRange.new(speed * 0.6, speed)
	pe.Lifetime = NumberRange.new(0.6, 1.2)
	pe.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1.1), NumberSequenceKeypoint.new(1, 0) })
	pe.LightEmission = 0.65
end

-- === NON-COLLIDING LETHAL ABYSS TRIGGER (ROOT CAUSE FIX FOR FLOOR DEATH!) ===
local killY = GameConfig.MAP.KILL_FLOOR_Y or 2.0
local function onAbyssTouch(hit)
	local ch = hit.Parent
	if not ch then return end
	local clonesRoot = workspace:FindFirstChild("Clones")
	if clonesRoot and hit:IsDescendantOf(clonesRoot) then
		if _G.KillClonePart then _G.KillClonePart(hit) end
		return
	end
	local plr = Players:GetPlayerFromCharacter(ch)
	if not plr and ch.Parent then ch = ch.Parent; plr = Players:GetPlayerFromCharacter(ch) end
	if plr and ch and plr:GetAttribute("BaseAssigned") and os.clock() >= (plr:GetAttribute("SpawnProtectedUntil") or 0) then
		if _G.TryPhoenixSave and _G.TryPhoenixSave(plr) then return end
		local hum = ch:FindFirstChildOfClass("Humanoid")
		if hum and hum.Health > 0 then
			if _G.OnPlayerAbyssDeath then _G.OnPlayerAbyssDeath(plr) end
			hum.Health = 0
		end
	end
end

for tx = -2, 2 do
	for tz = -2, 2 do
		local name = (tx == 0 and tz == 0) and "KillFloor" or ("AbyssTile_" .. tx .. "_" .. tz)
		local tile = makePart(abyssFolder, name, Vector3.new(2048, 6, 2048),
			CFrame.new(tx * 2048, killY - 3.0, tz * 2048),
			Color3.fromRGB(22, 92, 134), Enum.Material.SmoothPlastic, 1.0)
		tile.CanCollide = false; tile.CanTouch = true
		tile:SetAttribute("Lethal", true); tile.CastShadow = false
		tile.Touched:Connect(onAbyssTouch)
	end
end

-- === SEAMLESS ZERO-BLOWOUT OCEAN (OceanRipples CLEANLY 0.60 STUDS ABOVE OceanBase!) ===
local oceanTexA, oceanTexB = {}, {}
do
	local ter = workspace.Terrain
	ter:Clear()
	-- Base sheet top = (killY - 1.2) + 0.5 = 1.30 (Reflectance=0 eliminates white sun hotspot!)
	local ocean = makePart(abyssFolder, "OceanBase", Vector3.new(2048, 1, 2048),
		CFrame.new(0, killY - 1.2, 0), Color3.fromRGB(36, 138, 168), Enum.Material.SmoothPlastic, 0.0)
	ocean.CanCollide = false; ocean.CastShadow = false; ocean.Reflectance = 0.0
	local sm = Instance.new("SpecialMesh", ocean)
	sm.MeshType = Enum.MeshType.Brick; sm.Scale = Vector3.new(16, 1, 16)

	-- 5x5 tiled ripple sheets (10,240 x 10,240 studs!) cleanly at Y=1.90 (0.60 studs ABOVE OceanBase -> ZERO seam!)
	for rx = -2, 2 do
		for rz = -2, 2 do
			local waveOverlay = makePart(abyssFolder, "OceanRipples_" .. rx .. "_" .. rz, Vector3.new(2048, 0.1, 2048),
				CFrame.new(rx * 2048, killY - 0.15, rz * 2048), Color3.fromRGB(48, 152, 182), Enum.Material.SmoothPlastic, 1.0)
			waveOverlay.CanCollide = false; waveOverlay.CastShadow = false
			local ta = Instance.new("Texture", waveOverlay)
			ta.Texture = "rbxassetid://10325897063"
			ta.Color3 = Color3.fromRGB(168, 228, 250)
			ta.Face = Enum.NormalId.Top
			ta.StudsPerTileU = 118; ta.StudsPerTileV = 118
			ta.Transparency = 0.62
			table.insert(oceanTexA, ta)
			local tb = Instance.new("Texture", waveOverlay)
			tb.Texture = "rbxassetid://10325897063"
			tb.Color3 = Color3.fromRGB(204, 244, 255)
			tb.Face = Enum.NormalId.Top
			tb.StudsPerTileU = 210; tb.StudsPerTileV = 210
			tb.Transparency = 0.80
			table.insert(oceanTexB, tb)
		end
	end

	-- Sculpted low-profile Mediterranean coastal islands (organic terrain beaches + emerald terraced ridges + tapered cypresses!)
	local rng = Random.new(202)
	for ii = 1, 14 do
		local ang = (ii / 14) * math.pi * 2 + rng:NextNumber(-0.18, 0.18)
		local dist = rng:NextNumber(1240, 2280)
		local ix, iz = math.cos(ang) * dist, math.sin(ang) * dist
		local rad = rng:NextNumber(125, 215)
		local pk = rng:NextNumber(42, 92)
		-- Low organic rocky cylinder rings + wide lush green summit cap (zero blocky rectangles, zero pale grey domes!)
		local sandBase = makePart(envFolder, "IslBeach_" .. ii, Vector3.new(10, rad * 2.25, rad * 2.25),
			CFrame.new(ix, killY - 3.6, iz) * CFrame.Angles(0, 0, math.rad(90)), Color3.fromRGB(218, 200, 158), Enum.Material.Sand, 0, "Cylinder")
		sandBase.CanCollide = false; sandBase.CastShadow = false
		local cliffA = makePart(envFolder, "IslCliffA_" .. ii, Vector3.new(pk * 0.65, rad * 1.65, rad * 1.65),
			CFrame.new(ix, killY + pk * 0.22, iz) * CFrame.Angles(0, 0, math.rad(90)), Color3.fromRGB(78, 80, 86), Enum.Material.Basalt, 0, "Cylinder")
		cliffA.CanCollide = false; cliffA.CastShadow = false
		local cliffB = makePart(envFolder, "IslCliffB_" .. ii, Vector3.new(pk * 0.55, rad * 1.15, rad * 1.15),
			CFrame.new(ix + rng:NextNumber(-24, 24), killY + pk * 0.58, iz + rng:NextNumber(-24, 24)) * CFrame.Angles(0, 0, math.rad(90)), Color3.fromRGB(92, 94, 96), Enum.Material.Rock, 0, "Cylinder")
		cliffB.CanCollide = false; cliffB.CastShadow = false
		local grassTop = makePart(envFolder, "IslGrass_" .. ii, Vector3.new(10, rad * 1.18, rad * 1.18),
			CFrame.new(ix, killY + pk * 0.88, iz) * CFrame.Angles(0, 0, math.rad(90)), Color3.fromRGB(58, 122, 68), Enum.Material.Grass, 0, "Cylinder")
		grassTop.CanCollide = false; grassTop.CastShadow = false
		local foam = makePart(envFolder, "IslandFoam_" .. ii, Vector3.new(0.4, rad * 2.55, rad * 2.55),
			CFrame.new(ix, killY - 0.05, iz) * CFrame.Angles(0, 0, math.rad(90)),
			Color3.fromRGB(224, 246, 255), Enum.Material.SmoothPlastic, 0.64, "Cylinder")
		foam.CanCollide = false; foam.CastShadow = false
		-- Stylized tapered Mediterranean cypress trees (3 tiered spheres per tree, zero hot-dog logs!)
		local deckTop = killY + pk * 0.88 + 5
		for ti = 1, 8 do
			local ta = ti * 0.79 + ii
			local td = rad * rng:NextNumber(0.08, 0.42)
			local tx, tz = ix + math.cos(ta) * td, iz + math.sin(ta) * td
			local hScale = rng:NextNumber(0.85, 1.45)
			local tr = makePart(envFolder, "IslTrunk", Vector3.new(11 * hScale, 2.8, 2.8), CFrame.new(tx, deckTop + 5 * hScale, tz) * CFrame.Angles(0, 0, math.rad(90)), Color3.fromRGB(108, 86, 64), Enum.Material.Wood, 0, "Cylinder")
			tr.CanCollide = false; tr.CastShadow = false
			for ci, cl in ipairs({ { 12, 16 }, { 21, 12 }, { 28, 7.5 } }) do
				local lf = makePart(envFolder, "IslLeaf_" .. ci, Vector3.new(cl[2] * hScale, cl[2] * hScale * 1.15, cl[2] * hScale),
					CFrame.new(tx, deckTop + cl[1] * hScale, tz), Color3.fromRGB(52, 114, 66), Enum.Material.Grass, 0, "Sphere")
				lf.CanCollide = false; lf.CastShadow = false
			end
		end
		if ii % 3 == 1 then
			local ly = deckTop + 4
			makePart(envFolder, "LighthouseBase", Vector3.new(14, 18, 18), CFrame.new(ix, ly, iz) * CFrame.Angles(0, 0, math.rad(90)), Color3.fromRGB(168, 160, 146), Enum.Material.Limestone, 0, "Cylinder").CanCollide = false
			makePart(envFolder, "LighthouseTower", Vector3.new(44, 12, 12), CFrame.new(ix, ly + 26, iz) * CFrame.Angles(0, 0, math.rad(90)), Color3.fromRGB(238, 232, 218), Enum.Material.Limestone, 0, "Cylinder").CanCollide = false
			makePart(envFolder, "LighthouseStripe", Vector3.new(10, 13, 13), CFrame.new(ix, ly + 32, iz) * CFrame.Angles(0, 0, math.rad(90)), Color3.fromRGB(196, 82, 62), Enum.Material.SmoothPlastic, 0, "Cylinder").CanCollide = false
			local lLamp = makePart(envFolder, "LighthouseBeacon", Vector3.new(9, 10, 10), CFrame.new(ix, ly + 50, iz) * CFrame.Angles(0, 0, math.rad(90)), Color3.fromRGB(255, 218, 128), Enum.Material.Neon, 0.08, "Cylinder")
			lLamp.CanCollide = false; lLamp.CastShadow = false
			makePart(envFolder, "LighthouseCap", Vector3.new(7, 13, 13), CFrame.new(ix, ly + 56, iz) * CFrame.Angles(0, 0, math.rad(90)), Color3.fromRGB(48, 56, 72), Enum.Material.Metal, 0, "Cylinder").CanCollide = false
		end
	end

	local clouds = Instance.new("Clouds", ter)
	clouds.Cover = 0.44; clouds.Density = 0.48; clouds.Color = Color3.fromRGB(246, 242, 236)

	-- 3 Heroic Sloops w/ crisp V-shaped foamy wakes!
	for si = 1, 3 do
		local ang = math.rad(si * 120 + 28)
		local d = 840
		local bx, bz = math.cos(ang) * d, math.sin(ang) * d
		local scf = CFrame.new(bx, killY + 2.0, bz) * CFrame.Angles(0, ang + 1.15, 0)
		makePart(envFolder, "OceanBoatHull_" .. si, Vector3.new(12.0, 4.8, 36.0), scf, Color3.fromRGB(118, 82, 50), Enum.Material.WoodPlanks).CanCollide = false
		makePart(envFolder, "OceanBoatBow_" .. si, Vector3.new(11.0, 4.8, 14.0), scf * CFrame.new(0, 0, -21.0), Color3.fromRGB(118, 82, 50), Enum.Material.WoodPlanks, 0, "Wedge").CanCollide = false
		makePart(envFolder, "OceanBoatTrim_" .. si, Vector3.new(12.8, 0.85, 37.0), scf * CFrame.new(0, 2.3, 0), BRASS, Enum.Material.Metal).CanCollide = false
		makePart(envFolder, "OceanBoatMast_" .. si, Vector3.new(1.5, 36.0, 1.5), scf * CFrame.new(0, 18.0, -2.0), Color3.fromRGB(88, 66, 44), Enum.Material.Wood).CanCollide = false
		makePart(envFolder, "OceanBoatMain_" .. si, Vector3.new(0.6, 26.0, 20.0), scf * CFrame.new(0, 21.0, 7.0) * CFrame.Angles(0, math.rad(12), 0), Color3.fromRGB(246, 238, 220), Enum.Material.Fabric).CanCollide = false
		makePart(envFolder, "OceanBoatJib_" .. si, Vector3.new(0.5, 19.0, 15.0), scf * CFrame.new(0, 16.0, -11.0) * CFrame.Angles(0, math.rad(-10), 0), Color3.fromRGB(242, 232, 212), Enum.Material.Fabric, 0, "Wedge").CanCollide = false
		-- V-shaped ocean wakes trailing smoothly behind hull!
		for _, ws in ipairs({ -1, 1 }) do
			local wake = makePart(envFolder, "BoatWake_" .. si, Vector3.new(2.2, 0.25, 68.0),
				scf * CFrame.new(ws * 11.5, -1.9, 44.0) * CFrame.Angles(0, math.rad(ws * -15), 0),
				Color3.fromRGB(224, 246, 255), Enum.Material.SmoothPlastic, 0.52)
			wake.CanCollide = false; wake.CastShadow = false
		end
	end
end

local spinParts = {}
RunService.Heartbeat:Connect(function()
	local t = os.clock()
	for _, sp in ipairs(spinParts) do
		if sp.part and sp.part.Parent then
			sp.part.CFrame = CFrame.new(sp.origin.Position) * CFrame.Angles(0, t * sp.speed, 0) * (sp.origin - sp.origin.Position)
		end
	end
	for _, ta in ipairs(oceanTexA) do
		ta.OffsetStudsU = (t * 4.2) % 118
		ta.OffsetStudsV = (t * 2.1) % 118
	end
	for _, tb in ipairs(oceanTexB) do
		tb.OffsetStudsU = (-t * 2.4) % 210
		tb.OffsetStudsV = (t * 3.1) % 210
	end
end)

-- === 4 EXPANDED SKY-DOCK HUBS (200x152 + 52x12 Belvedere + 24x10 North Bridge Apron!) ===
local CollectionService = game:GetService("CollectionService")

local plotColors = {
	Color3.fromRGB(58, 128, 255),
	Color3.fromRGB(242, 86, 108),
	Color3.fromRGB(68, 212, 138),
	Color3.fromRGB(242, 188, 64),
}
local baseRingR = GameConfig.MAP.BASE_RING_RADIUS
local hubY = GameConfig.MAP.HUB_HEIGHT_Y or 148.0
local t1Y = GameConfig.WORLD_TIERS[1].y -- 24.0
local harborRingR = 238.0

local function closestHarborEdge(fromPos)
	local flat = Vector3.new(fromPos.X, 0, fromPos.Z)
	local u = (flat.Magnitude > 1) and flat.Unit or Vector3.new(0, 0, 1)
	return Vector3.new(u.X * harborRingR, t1Y, u.Z * harborRingR)
end

local ZONE_COLORS = {
	chamber = Color3.fromRGB(246, 192, 68),
	armory  = Color3.fromRGB(68,  206, 242),
	launch  = Color3.fromRGB(248, 132, 62),
	utility = Color3.fromRGB(98,  232, 152),
}

local function fmtPrice(val, cur)
	if val == 0 then return "FREE" end
	local s = (val >= 1000000) and string.format("%.1fM", val / 1e6) or ((val >= 1000) and string.format("%.1fK", val / 1e3):gsub("%.0K", "K") or tostring(val))
	return (cur == "Gems" and "◆ " or "$") .. s
end

local function makeNoShadowPart(parent, name, size, cf, color, material, transparency, shape, collide)
	local pt = makePart(parent, name, size, cf, color, material, transparency, shape)
	pt.CanCollide = (collide == true)
	pt.CastShadow = false
	pt.Reflectance = 0.0
	return pt
end

local function tagAnim(p, tag, speed, amp, axis, pivotCF, phase)
	p:SetAttribute("AnimSpeed", speed)
	p:SetAttribute("AnimAmp", amp)
	p:SetAttribute("AnimAxis", axis or "Y")
	p:SetAttribute("AnimPhase", phase or 0)
	if pivotCF then p:SetAttribute("PivotCFrame", pivotCF) end
	CollectionService:AddTag(p, tag)
end

local function tagPulse(p, speed, amp, mode, altCol, phase)
	p:SetAttribute("AnimSpeed", speed)
	p:SetAttribute("AnimAmp", amp)
	p:SetAttribute("AnimPhase", phase or 0)
	p:SetAttribute("PulseMode", mode or "trans")
	if altCol then p:SetAttribute("PulseAltColor", altCol) end
	CollectionService:AddTag(p, "BaseAnimPulse")
end

-- Unified rounded dark-slate & brushed-brass pill signage (tuned LightInfluence=0.12 for Realistic readability)
local function addRoundedPlaque(part, face, text, accentCol)
	local sg = Instance.new("SurfaceGui", part)
	sg.Face = face; sg.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud; sg.PixelsPerStud = 42
	sg.LightInfluence = 0.12; sg.AlwaysOnTop = false
	local bg = Instance.new("Frame", sg); bg.Size = UDim2.fromScale(1, 1)
	bg.BackgroundColor3 = Color3.fromRGB(20, 26, 38); bg.BackgroundTransparency = 0.10
	Instance.new("UICorner", bg).CornerRadius = UDim.new(0, 14)
	local pad = Instance.new("UIPadding", bg)
	pad.PaddingLeft = UDim.new(0, 10); pad.PaddingRight = UDim.new(0, 10)
	pad.PaddingTop = UDim.new(0, 6); pad.PaddingBottom = UDim.new(0, 6)
	local st = Instance.new("UIStroke", bg); st.Color = accentCol or BRASS; st.Thickness = 1.0; st.Transparency = 0.45
	local tl = Instance.new("TextLabel", bg); tl.Size = UDim2.fromScale(1, 1); tl.Position = UDim2.fromScale(0, 0)
	tl.BackgroundTransparency = 1; tl.Font = Enum.Font.GothamBold; tl.TextScaled = true
	tl.TextStrokeTransparency = 0.92; tl.TextStrokeColor3 = Color3.fromRGB(10, 14, 22)
	tl.TextColor3 = Color3.fromRGB(236, 234, 226); tl.Text = text
end

local function makeCypressUrn(parent, cf)
	makeNoShadowPart(parent, "PlanterBase", Vector3.new(4.6, 1.8, 4.6), cf * CFrame.new(0, 0.9, 0), Color3.fromRGB(178, 118, 86), Enum.Material.Brick, 0)
	makeNoShadowPart(parent, "PlanterRim", Vector3.new(5.2, 0.45, 5.2), cf * CFrame.new(0, 1.9, 0), BRASS, Enum.Material.Metal, 0)
	makeNoShadowPart(parent, "CypressTrunk", Vector3.new(2.8, 0.9, 0.9), cf * CFrame.new(0, 3.0, 0) * CFrame.Angles(0, 0, math.rad(90)), Color3.fromRGB(108, 86, 64), Enum.Material.Wood, 0, "Cylinder")
	for _, ct in ipairs({ { 4.8, 3.8 }, { 6.6, 3.2 }, { 8.2, 2.5 }, { 9.5, 1.6 } }) do
		makeNoShadowPart(parent, "CypressLeaf", Vector3.new(ct[2], ct[2] * 1.15, ct[2]), cf * CFrame.new(0, ct[1], 0), Color3.fromRGB(62, 118, 72), Enum.Material.Grass, 0, "Sphere")
	end
end

local function makeRopeBeam(parent, pA, offA, pB, offB)
	local a0 = Instance.new("Attachment", pA); a0.Position = offA
	local a1 = Instance.new("Attachment", pB); a1.Position = offB
	local bm = Instance.new("Beam", parent)
	bm.Attachment0 = a0; bm.Attachment1 = a1
	bm.Color = ColorSequence.new(Color3.fromRGB(178, 146, 98))
	bm.Width0 = 0.35; bm.Width1 = 0.35
	bm.FaceCamera = true; bm.Segments = 8
	bm.CurveSize0 = -1.2; bm.CurveSize1 = 1.2
end

local REQ_ANY_HINTS = {
	chamber_unlock = "via Dash or Strider Boots",
	vault_tube_1 = "via Dash or Strider Boots",
	vault_scout = "via Dash or Strider Boots",
	launcher_t2 = "via Dash or Dasher",
	launcher_t3 = "via Leap or Leaper",
	launcher_t4 = "via Grapple or Grappler",
	launcher_t5 = "via Apex or Tether",
	gem_crown_aura = "via Apex or Tether",
}

local EAST_CONDUIT_COLOR = {
	["self_speed->self_magnet"]      = Color3.fromRGB(92, 196, 255),  -- sky blue
	["self_dash->self_leap"]         = BRASS,
	["self_leap->self_grapple"]      = BRASS,
	["self_grapple->self_tether"]    = BRASS,
	["self_dash->self_dash_cd"]      = Color3.fromRGB(72, 224, 196),  -- teal
	["self_dash_cd->self_air_boost"] = Color3.fromRGB(72, 224, 196),  -- teal
	["self_leap->self_combo"]        = Color3.fromRGB(255, 148, 56),  -- amber
}

-- Index pad positions by id for crisp local conduit strips
local PAD_POS_BY_ID = {}
for _, d in ipairs(GameConfig.BASE_PADS :: {GameConfig.PadDef}) do
	PAD_POS_BY_ID[d.id] = d.pos
end

for b = 1, GameConfig.MAP.NUM_BASES do
	local ang = math.rad((b - 1) * (360 / GameConfig.MAP.NUM_BASES) + 90)
	local center = Vector3.new(math.cos(ang) * baseRingR, hubY, math.sin(ang) * baseRingR)
	local baseCF = CFrame.lookAt(center, Vector3.new(0, hubY, 0))

	local bf = Instance.new("Folder", basesFolder)
	bf.Name = "Base_" .. b
	bf:SetAttribute("BaseId", b); bf:SetAttribute("OwnerUserId", 0); bf:SetAttribute("Angle", ang)
	bf:SetAttribute("TeamColor", plotColors[b])
	bf:SetAttribute("EvolutionStage", 1)
	bf:SetAttribute("OwnedPadCount", 0)
	local built = Instance.new("Folder", bf); built.Name = "BuiltProps"

	-- === 1. SYMMETRIC 200x152 MAIN DECK (X[-100..100], Z[-74..78]) + BELVEDERE + NORTH APRON ===
	local floor = makePart(bf, "Floor", Vector3.new(200, 3.6, 152), baseCF * CFrame.new(0, -1.8, 2), Color3.fromRGB(204, 194, 174), Enum.Material.Limestone)
	floor.CastShadow = true
	makeNoShadowPart(bf, "SubDeck", Vector3.new(194, 4.4, 146), baseCF * CFrame.new(0, -5.8, 2), Color3.fromRGB(50, 58, 74), Enum.Material.Metal, 0, nil, true)
	makeNoShadowPart(bf, "HullBelt", Vector3.new(201.4, 1.0, 153.4), baseCF * CFrame.new(0, -3.5, 2), BRASS, Enum.Material.Metal, 0)

	-- Rear Belvedere Garden (X[-26..26], Z[78..90]) + underside gusset brackets
	makePart(bf, "BelvedereDeck", Vector3.new(52, 3.6, 12), baseCF * CFrame.new(0, -1.8, 84), Color3.fromRGB(210, 200, 180), Enum.Material.Limestone).CastShadow = true
	makeNoShadowPart(bf, "BelvedereTrim", Vector3.new(53.0, 0.9, 12.8), baseCF * CFrame.new(0, -3.5, 84), BRASS, Enum.Material.Metal, 0)
	for _, bx in ipairs({ -20, -7, 7, 20 }) do
		makeNoShadowPart(bf, "BelvBracketGusset", Vector3.new(1.8, 7.6, 10.6), baseCF * CFrame.new(bx, -7.2, 81.2) * CFrame.Angles(math.rad(180), 0, 0), Color3.fromRGB(64, 68, 76), Enum.Material.Basalt, 0, "Wedge")
		makeNoShadowPart(bf, "BelvBracketStrut", Vector3.new(1.2, 0.9, 11.4), baseCF * CFrame.new(bx, -6.2, 81.6) * CFrame.Angles(math.rad(-32), 0, 0), BRASS, Enum.Material.Metal, 0)
	end

	-- Flat North Bridge Landing Apron (X[-12..12], Z[-84..-74], top Y=0!) + underside gusset brackets
	makePart(bf, "NorthApron", Vector3.new(24, 3.6, 10), baseCF * CFrame.new(0, -1.8, -79), Color3.fromRGB(210, 200, 180), Enum.Material.Limestone).CastShadow = true
	makeNoShadowPart(bf, "NorthApronTrim", Vector3.new(25.0, 0.9, 10.6), baseCF * CFrame.new(0, -3.5, -79), BRASS, Enum.Material.Metal, 0)
	for _, nx in ipairs({ -8.5, 8.5 }) do
		makeNoShadowPart(bf, "ApronBracketGusset", Vector3.new(2.0, 7.2, 8.8), baseCF * CFrame.new(nx, -7.0, -76.2) * CFrame.Angles(math.rad(180), math.rad(180), 0), Color3.fromRGB(64, 68, 76), Enum.Material.Basalt, 0, "Wedge")
		makeNoShadowPart(bf, "ApronBracketStrut", Vector3.new(1.2, 0.9, 9.6), baseCF * CFrame.new(nx, -6.0, -76.8) * CFrame.Angles(math.rad(34), 0, 0), BRASS, Enum.Material.Metal, 0)
	end
	makeNoShadowPart(bf, "ApronCrossTie", Vector3.new(19.0, 1.0, 1.4), baseCF * CFrame.new(0, -5.8, -78.2), BRASS, Enum.Material.Metal, 0)

	-- === 2. SCULPTED FLOATING ISLAND UNDERBELLY (~38 parts, CastShadow=false, CanCollide=false!) ===
	for li, layer in ipairs({
		{ 158, 14, 118, -14, 0,  Color3.fromRGB(108, 104, 98), Enum.Material.Rock },
		{ 128, 18,  98, -28, 22, Color3.fromRGB(82, 82, 88),   Enum.Material.Basalt },
		{  88, 22,  72, -46, 45, Color3.fromRGB(64, 68, 76),   Enum.Material.Basalt },
		{  46, 26,  42, -68, 68, Color3.fromRGB(50, 54, 64),   Enum.Material.Basalt },
	}) do
		makeNoShadowPart(bf, "HubCliff_" .. li, Vector3.new(layer[1], layer[2], layer[3]),
			baseCF * CFrame.new(0, layer[4], 2) * CFrame.Angles(0, math.rad(layer[5]), 0), layer[6], layer[7], 0)
	end
	for si, sh in ipairs({
		{ -76, -12,  36, 36, 26, 42, 0 }, {  76, -12,  36, 36, 26, 42, 180 },
		{ -72, -12, -32, 34, 24, 38, 0 }, {  72, -12, -32, 34, 24, 38, 180 },
		{   0, -14,  58, 52, 22, 34, 90 }, {  0, -14, -54, 48, 22, 32, -90 },
	}) do
		makeNoShadowPart(bf, "CliffShoulder_" .. si, Vector3.new(sh[4], sh[5], sh[6]),
			baseCF * CFrame.new(sh[1], sh[2], sh[3]) * CFrame.Angles(math.rad(180), math.rad(sh[7]), 0), Color3.fromRGB(78, 80, 86), Enum.Material.Basalt, 0, "Wedge")
	end
	for mi, ml in ipairs({
		{ -96, -3.2, -36, 12, 3.2, 34 }, { 96, -3.2, -26, 12, 3.2, 32 },
		{ -62, -3.2,  74, 32, 3.0, 10 }, { 62, -3.2,  74, 32, 3.0, 10 },
	}) do
		makeNoShadowPart(bf, "MossLedge_" .. mi, Vector3.new(ml[4], ml[5], ml[6]), baseCF * CFrame.new(ml[1], ml[2], ml[3]), Color3.fromRGB(58, 118, 68), Enum.Material.Grass, 0)
	end
	-- 2 Underside Spinning Brass Buoyancy Turbines + radial Basalt/Brass gusset brackets
	for _, tx in ipairs({ -68, 68 }) do
		makeNoShadowPart(bf, "TurbineShroud", Vector3.new(6.0, 26.0, 26.0), baseCF * CFrame.new(tx, -22, 0) * CFrame.Angles(0, 0, math.rad(90)), Color3.fromRGB(48, 56, 70), Enum.Material.Metal, 0, "Cylinder")
		makeNoShadowPart(bf, "TurbineRim", Vector3.new(1.4, 27.6, 27.6), baseCF * CFrame.new(tx, -24.5, 0) * CFrame.Angles(0, 0, math.rad(90)), BRASS, Enum.Material.Metal, 0, "Cylinder")
		for gi = 0, 3 do
			local ga = gi * math.pi * 0.5 + math.pi * 0.25
			local bCF = baseCF * CFrame.new(tx + math.cos(ga) * 11.2, -13.4, math.sin(ga) * 11.2) * CFrame.Angles(0, -ga, 0)
			makeNoShadowPart(bf, "TurbineBracket", Vector3.new(4.8, 12.2, 2.2), bCF * CFrame.Angles(0, 0, math.rad(-22)), Color3.fromRGB(64, 68, 76), Enum.Material.Basalt, 0)
			makeNoShadowPart(bf, "TurbineBracketTrim", Vector3.new(1.0, 12.6, 2.6), bCF * CFrame.new(2.0, 0, 0) * CFrame.Angles(0, 0, math.rad(-22)), BRASS, Enum.Material.Metal, 0)
		end
		local hub = makeNoShadowPart(bf, "TurbineBlade", Vector3.new(22.0, 0.9, 3.6), baseCF * CFrame.new(tx, -25.2, 0), BRASS, Enum.Material.Metal, 0)
		tagAnim(hub, "BaseAnimSpin", 3.6, 0, "Y", hub.CFrame)
	end
	-- 2 Dual-Layer Cascading Waterfalls dropping 120 studs into ocean mist, grounded at Z=-70 spillway!
	for _, wx in ipairs({ -84, 84 }) do
		makeNoShadowPart(bf, "WaterfallSpillway", Vector3.new(10.8, 3.2, 6.2), baseCF * CFrame.new(wx, -1.6, -69.4), Color3.fromRGB(54, 62, 74), Enum.Material.Slate, 0)
		makeNoShadowPart(bf, "WaterfallLip", Vector3.new(11.4, 0.75, 1.4), baseCF * CFrame.new(wx, -2.0, -70.6), BRASS, Enum.Material.Metal, 0)
		local wf1 = makeNoShadowPart(bf, "WaterfallMain", Vector3.new(7.5, 120.0, 1.0), baseCF * CFrame.new(wx, -62, -70), Color3.fromRGB(118, 212, 240), Enum.Material.SmoothPlastic, 0.44)
		makeNoShadowPart(bf, "WaterfallFoam", Vector3.new(4.2, 120.0, 1.4), baseCF * CFrame.new(wx, -62, -70.6), Color3.fromRGB(224, 248, 255), Enum.Material.SmoothPlastic, 0.62)
		local mistPt = makeNoShadowPart(bf, "WaterfallMist", Vector3.new(6, 1, 6), baseCF * CFrame.new(wx, -hubY + killY + 2, -70), Color3.fromRGB(224, 248, 255), Enum.Material.SmoothPlastic, 1.0)
		local pe = Instance.new("ParticleEmitter", mistPt)
		pe.Color = ColorSequence.new(Color3.fromRGB(232, 248, 255))
		pe.Rate = 4; pe.Speed = NumberRange.new(5, 12); pe.Lifetime = NumberRange.new(1.0, 2.0)
		pe.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 6.0), NumberSequenceKeypoint.new(1, 14.0) })
		pe.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.55), NumberSequenceKeypoint.new(1, 1.0) })
	end

	-- === 3. UNIFIED FLAT FLOOR INLAYS (staggered Y>=0.08 -> ZERO Z-FIGHTING!) ===
	-- Soft zone floor tint carpets (Y=0.05..0.09)
	makeNoShadowPart(bf, "CarpetWest",  Vector3.new(76, 0.10, 114), baseCF * CFrame.new(-60, 0.05,  -4), Color3.fromRGB(54, 62, 74), Enum.Material.Slate, 0.0)
	makeNoShadowPart(bf, "CarpetEast",  Vector3.new(64, 0.10,  64), baseCF * CFrame.new( 52, 0.05, -12), Color3.fromRGB(48, 60, 74), Enum.Material.Slate, 0.0)
	makeNoShadowPart(bf, "CarpetSE",    Vector3.new(64, 0.10,  42), baseCF * CFrame.new( 52, 0.05,  43), Color3.fromRGB(48, 64, 62), Enum.Material.Slate, 0.0)
	makeNoShadowPart(bf, "CarpetNorth", Vector3.new(148, 0.10, 24), baseCF * CFrame.new(  0, 0.05, -58), Color3.fromRGB(54, 58, 70), Enum.Material.Slate, 0.0)

	-- Central Promenade slate boulevard (Y=0.14 strictly above carpets!)
	makeNoShadowPart(bf, "CentralRunner", Vector3.new(14.0, 0.14, 134.0), baseCF * CFrame.new(0, 0.12, -10), Color3.fromRGB(60, 68, 82), Enum.Material.Slate, 0.0)
	for _, rx in ipairs({ -7.35, 7.35 }) do
		makeNoShadowPart(bf, "RunnerTrim", Vector3.new(0.6, 0.20, 134.0), baseCF * CFrame.new(rx, 0.14, -10), BRASS, Enum.Material.Metal, 0.0)
	end
	-- Compass rays from Spawn(0, 62) toward gem_crown_aura(0, 10)
	-- Y hierarchy (zero Z-fighting, every layer separated by >= 0.03 studs):
	--   Floor top = 0.00 | Carpet* = 0.05 (top 0.10) | CentralRunner = 0.12 (top 0.19)
	--   Conduit_* = 0.16..0.22 (h=0.08) | GuideChevron* = 0.24 (h=0.12)
	--   LaunchChevron* = 0.29 (h=0.08, +0.05 over GuideChevron & +0.10 over CentralRunner top)
	--   VatChevron* = 0.30 (h=0.08, +0.08 over max Conduit center & +0.20 over CarpetWest top)
	for ci = 0, 3 do
		local gz = 34 - ci * 5.0
		makeNoShadowPart(bf, "GuideChevronL_" .. ci, Vector3.new(3.6, 0.12, 0.7), baseCF * CFrame.new(-1.9, 0.24, gz) * CFrame.Angles(0, math.rad(28), 0), BRASS, Enum.Material.Metal, 0)
		makeNoShadowPart(bf, "GuideChevronR_" .. ci, Vector3.new(3.6, 0.12, 0.7), baseCF * CFrame.new( 1.9, 0.24, gz) * CFrame.Angles(0, math.rad(-28), 0), BRASS, Enum.Material.Metal, 0)
	end
	-- Launch chevrons leading from CloneJumpPad (0, -24) toward curved North Cannon Battery (Z=-52..-62)
	for li = 0, 2 do
		local lz = -34 - li * 6.0
		local cL = makeNoShadowPart(bf, "LaunchChevronL_" .. li, Vector3.new(3.0, 0.08, 0.62), baseCF * CFrame.new(-1.6, 0.29, lz) * CFrame.Angles(0, math.rad(28), 0), ZONE_COLORS.launch, Enum.Material.Neon, 0.38)
		local cR = makeNoShadowPart(bf, "LaunchChevronR_" .. li, Vector3.new(3.0, 0.08, 0.62), baseCF * CFrame.new( 1.6, 0.29, lz) * CFrame.Angles(0, math.rad(-28), 0), ZONE_COLORS.launch, Enum.Material.Neon, 0.38)
		tagPulse(cL, 2.2, 0.22, "trans", nil, li * 0.65)
		tagPulse(cR, 2.2, 0.22, "trans", nil, li * 0.65)
	end
	for _, side in ipairs({ -1, 1 }) do
		local forkCF = baseCF * CFrame.new(side * 12.0, 0.29, -51.0) * CFrame.Angles(0, math.rad(side * -62), 0)
		local fL = makeNoShadowPart(bf, "LaunchForkL_" .. (side > 0 and "E" or "W"), Vector3.new(2.4, 0.08, 0.56), forkCF * CFrame.new(-1.1, 0, 0) * CFrame.Angles(0, math.rad(28), 0), ZONE_COLORS.launch, Enum.Material.Neon, 0.42)
		local fR = makeNoShadowPart(bf, "LaunchForkR_" .. (side > 0 and "E" or "W"), Vector3.new(2.4, 0.08, 0.56), forkCF * CFrame.new( 1.1, 0, 0) * CFrame.Angles(0, math.rad(-28), 0), ZONE_COLORS.launch, Enum.Material.Neon, 0.42)
		tagPulse(fL, 2.2, 0.22, "trans", nil, 2.0)
		tagPulse(fR, 2.2, 0.22, "trans", nil, 2.0)
	end
	-- Chamber-to-Vat chevrons leading from chamber_unlock (-26, 20) toward Grand Clone Vat (-56, -24)
	do
		local pFrom = Vector3.new(-26, 0.30, 20)
		local pTo = Vector3.new(-56, 0.30, -24)
		for vi = 0, 3 do
			local frac = 0.22 + vi * 0.18
			local vp = pFrom:Lerp(pTo, frac)
			local vCF = baseCF * CFrame.lookAt(vp, pTo)
			local vL = makeNoShadowPart(bf, "VatChevronL_" .. vi, Vector3.new(2.4, 0.08, 0.52), vCF * CFrame.new(-1.1, 0, 0) * CFrame.Angles(0, math.rad(28), 0), ZONE_COLORS.chamber, Enum.Material.Neon, 0.40)
			local vR = makeNoShadowPart(bf, "VatChevronR_" .. vi, Vector3.new(2.4, 0.08, 0.52), vCF * CFrame.new( 1.1, 0, 0) * CFrame.Angles(0, math.rad(-28), 0), ZONE_COLORS.chamber, Enum.Material.Neon, 0.40)
			tagPulse(vL, 2.0, 0.20, "trans", nil, vi * 0.55)
			tagPulse(vR, 2.0, 0.20, "trans", nil, vi * 0.55)
		end
	end
	-- Astrolabe Spawn Compass at (0, 0, 62)
	makeNoShadowPart(bf, "SpawnMedallionOuter", Vector3.new(0.14, 24.0, 24.0), baseCF * CFrame.new(0, 0.26, 62) * CFrame.Angles(0, 0, math.rad(90)), BRASS, Enum.Material.Metal, 0, "Cylinder")
	makeNoShadowPart(bf, "SpawnMedallionInner", Vector3.new(0.14, 20.6, 20.6), baseCF * CFrame.new(0, 0.38, 62) * CFrame.Angles(0, 0, math.rad(90)), Color3.fromRGB(48, 56, 70), Enum.Material.Marble, 0, "Cylinder")
	for mi = 0, 3 do
		makeNoShadowPart(bf, "SpawnCompassStar_" .. mi, Vector3.new(18.0, 0.08, 1.35), baseCF * CFrame.new(0, 0.50 + mi * 0.10, 62) * CFrame.Angles(0, mi * math.pi * 0.25, 0), BRASS, Enum.Material.Metal, 0)
	end
	makeNoShadowPart(bf, "SpawnCenterCap", Vector3.new(0.24, 3.6, 3.6), baseCF * CFrame.new(0, 0.94, 62) * CFrame.Angles(0, 0, math.rad(90)), BRASS, Enum.Material.Metal, 0, "Cylinder")

	-- Subtle perimeter team trim (exact butt-joint corners!)
	for _, ts in ipairs({
		{ Vector3.new(201.6, 0.42, 0.85), CFrame.new(0, 0.05,  78.2) },
		{ Vector3.new(201.6, 0.42, 0.85), CFrame.new(0, 0.05, -74.2) },
		{ Vector3.new(0.85, 0.42, 151.4), CFrame.new( 100.2, 0.05, 2) },
		{ Vector3.new(0.85, 0.42, 151.4), CFrame.new(-100.2, 0.05, 2) },
	}) do
		makeNoShadowPart(bf, "Trim", ts[1], baseCF * ts[2], plotColors[b], Enum.Material.SmoothPlastic, 0.22)
	end

	-- === 4. RAILINGS, EMBRASURES, CORNER BANNERS & LANTERNS ===
	for _, rspec in ipairs({
		{ Vector3.new(64, 3.2, 1.1), CFrame.new(-68, 1.6, -73.2) },
		{ Vector3.new(64, 3.2, 1.1), CFrame.new( 68, 1.6, -73.2) },
		{ Vector3.new(72, 3.2, 1.1), CFrame.new(-64, 1.6,  77.2) },
		{ Vector3.new(72, 3.2, 1.1), CFrame.new( 64, 1.6,  77.2) },
		{ Vector3.new(1.1, 3.2, 149.4), CFrame.new(-99.2, 1.6, 2) },
		{ Vector3.new(1.1, 3.2, 149.4), CFrame.new( 99.2, 1.6, 2) },
	}) do
		makeNoShadowPart(bf, "Rail", Vector3.new(rspec[1].X, 0.5, rspec[1].Z), baseCF * (rspec[2] * CFrame.new(0, 1.2, 0)), Color3.fromRGB(58, 66, 80), Enum.Material.Metal, 0, nil, true)
		local capW = (rspec[1].X > 2) and rspec[1].X or 1.48
		local capD = (rspec[1].Z > 2) and rspec[1].Z or 1.48
		makeNoShadowPart(bf, "RailCap", Vector3.new(capW, 0.52, capD), baseCF * (rspec[2] * CFrame.new(0, 1.68, 0)), BRASS, Enum.Material.Metal, 0)
		local gSize = Vector3.new(rspec[1].X > 2 and rspec[1].X or 0.3, 2.2, rspec[1].Z > 2 and rspec[1].Z or 0.3)
		makeNoShadowPart(bf, "RailGlass", gSize, baseCF * (rspec[2] * CFrame.new(0, -0.2, 0)), Color3.fromRGB(162, 206, 224), Enum.Material.SmoothPlastic, 0.72)
	end
	-- Low brass firing embrasures framing launcher_t3 (-28) & launcher_t4 (+28)
	for _, ex in ipairs({ -28, 28 }) do
		makeNoShadowPart(bf, "EmbrasureL", Vector3.new(1.6, 2.4, 2.0), baseCF * CFrame.new(ex - 7.5, 1.2, -73.0), BRASS, Enum.Material.Metal, 0)
		makeNoShadowPart(bf, "EmbrasureR", Vector3.new(1.6, 2.4, 2.0), baseCF * CFrame.new(ex + 7.5, 1.2, -73.0), BRASS, Enum.Material.Metal, 0)
		makeNoShadowPart(bf, "EmbrasureSill", Vector3.new(13.4, 0.85, 1.8), baseCF * CFrame.new(ex, 0.42, -73.2), Color3.fromRGB(52, 58, 70), Enum.Material.Metal, 0)
	end
	-- Corner banner poles & emissive brass lanterns (0 extra PointLights!)
	for _, cx in ipairs({ -94, 94 }) do
		for _, cz in ipairs({ -68, 72 }) do
			makeNoShadowPart(bf, "CornerPost", Vector3.new(2.4, 15.0, 2.4), baseCF * CFrame.new(cx, 7.5, cz), Color3.fromRGB(52, 58, 70), Enum.Material.Metal, 0)
			makeNoShadowPart(bf, "CornerCap", Vector3.new(3.4, 0.8, 3.4), baseCF * CFrame.new(cx, 15.4, cz), BRASS, Enum.Material.Metal, 0)
			makeNoShadowPart(bf, "CornerLamp", Vector3.new(1.6, 2.2, 1.6), baseCF * CFrame.new(cx, 16.9, cz), Color3.fromRGB(255, 214, 128), Enum.Material.Neon, 0.08)
			makeNoShadowPart(bf, "CornerBanner", Vector3.new(0.25, 6.2, 2.8), baseCF * CFrame.new(cx, 11.4, cz + ((cz > 0) and 2.4 or -2.4)), plotColors[b], Enum.Material.Fabric, 0)
		end
	end

	-- === 5. REAR BELVEDERE GARDEN (X[-26..26], Z[78..90]) ===
	for _, bx in ipairs({ -25, 25 }) do
		makeNoShadowPart(bf, "BelvRailSide", Vector3.new(1.0, 2.6, 11.4), baseCF * CFrame.new(bx, 1.3, 84), BRASS, Enum.Material.Metal, 0, nil, true)
	end
	makeNoShadowPart(bf, "BelvRailBack", Vector3.new(51.0, 2.6, 1.0), baseCF * CFrame.new(0, 1.3, 89.4), BRASS, Enum.Material.Metal, 0, nil, true)
	for _, ux in ipairs({ -21, 21 }) do
		makeCypressUrn(bf, baseCF * CFrame.new(ux, 0, 84))
	end
	for _, tx in ipairs({ -10, 10 }) do
		makeNoShadowPart(bf, "ScopeTripod", Vector3.new(1.2, 3.6, 1.2), baseCF * CFrame.new(tx, 1.8, 86), Color3.fromRGB(48, 54, 68), Enum.Material.Metal, 0)
		makeNoShadowPart(bf, "ScopeTube", Vector3.new(3.8, 0.85, 0.85), baseCF * CFrame.new(tx, 3.9, 86.8) * CFrame.Angles(0, math.pi * 0.5, math.rad(14)), BRASS, Enum.Material.Metal, 0, "Cylinder")
	end
	for _, bx in ipairs({ -12, 12 }) do
		local bcf = baseCF * CFrame.new(bx, 0, 72)
		makeNoShadowPart(bf, "HubBenchTop", Vector3.new(7.4, 0.45, 2.2), bcf * CFrame.new(0, 1.5, 0), Color3.fromRGB(132, 92, 58), Enum.Material.WoodPlanks, 0)
		for _, lx in ipairs({ -2.8, 2.8 }) do
			makeNoShadowPart(bf, "HubBenchLeg", Vector3.new(0.55, 1.4, 1.8), bcf * CFrame.new(lx, 0.7, 0), Color3.fromRGB(48, 54, 68), Enum.Material.Metal, 0)
		end
	end

	-- === 6. ASPIRATIONAL OVERHEAD SOLAR CROWN ARCH (piers at ±16.5, Z=10 -> clear of self_speed!) ===
	local crownFolder = Instance.new("Folder", bf); crownFolder.Name = "SolarCrownAssembly"
	for _, sx in ipairs({ -1, 1 }) do
		makeNoShadowPart(crownFolder, "ArchPier", Vector3.new(3.0, 26.0, 3.0), baseCF * CFrame.new(sx * 16.5, 13.0, 10), Color3.fromRGB(42, 48, 62), Enum.Material.Metal, 0, nil, true)
		makeNoShadowPart(crownFolder, "ArchPierTrim", Vector3.new(3.5, 1.0, 3.5), baseCF * CFrame.new(sx * 16.5, 2.0, 10), BRASS, Enum.Material.Metal, 0)
		makeNoShadowPart(crownFolder, "ArchUpper", Vector3.new(2.4, 21.0, 2.4), baseCF * CFrame.new(sx * 11.2, 34.0, 10) * CFrame.Angles(0, 0, math.rad(sx * 28)), BRASS, Enum.Material.Metal, 0)
	end
	makeNoShadowPart(crownFolder, "ArchKeystone", Vector3.new(12.0, 2.0, 3.2), baseCF * CFrame.new(0, 44.5, 10), BRASS, Enum.Material.Metal, 0)
	-- Overhead south-keystone teaser plaque at Y=14 (clear of 12-stud walking lane!)
	local teaser = makeNoShadowPart(crownFolder, "CrownTeaserPlaque", Vector3.new(18.0, 2.2, 0.45), baseCF * CFrame.new(0, 15.0, 11.8), Color3.fromRGB(20, 26, 38), Enum.Material.Metal, 0)
	addRoundedPlaque(teaser, Enum.NormalId.Back,  "SOLAR CROWN · 240◆ (via Apex or Tether)", Color3.fromRGB(255, 214, 86))
	addRoundedPlaque(teaser, Enum.NormalId.Front, "SOLAR CROWN · 240◆ (via Apex or Tether)", Color3.fromRGB(255, 214, 86))
	-- Crossbar supporting teaser plaque
	makeNoShadowPart(crownFolder, "TeaserStrutL", Vector3.new(7.0, 0.6, 0.6), baseCF * CFrame.new(-12.5, 15.0, 11.0), BRASS, Enum.Material.Metal, 0)
	makeNoShadowPart(crownFolder, "TeaserStrutR", Vector3.new(7.0, 0.6, 0.6), baseCF * CFrame.new( 12.5, 15.0, 11.0), BRASS, Enum.Material.Metal, 0)
	-- Dormant core + 3 rotating armillary rings (ignited by gem_crown_aura!) -> PointLight #2
	local cPos = baseCF * CFrame.new(0, 35.0, 10)
	local cCore = makeNoShadowPart(crownFolder, "CrownCore", Vector3.new(5.2, 5.2, 5.2), cPos, Color3.fromRGB(168, 148, 102), Enum.Material.SmoothPlastic, 0.55, "Sphere")
	local cPL = Instance.new("PointLight", cCore)
	cPL.Color = Color3.fromRGB(255, 218, 108); cPL.Brightness = 1.6; cPL.Range = 64; cPL.Shadows = false; cPL.Enabled = false
	for hi, hSpec in ipairs({ { 16, 0, 11.2 }, { -22, 34, 13.0 }, { 12, -40, 14.6 } }) do
		local hp = cPos * CFrame.Angles(math.rad(hSpec[1]), 0, math.rad(hSpec[2]))
		local hr = makeNoShadowPart(crownFolder, "CrownRing_" .. hi, Vector3.new(0.45, hSpec[3], hSpec[3]), hp * CFrame.Angles(0, 0, math.rad(90)), BRASS, Enum.Material.Metal, 0, "Cylinder")
		tagAnim(hr, "BaseAnimSpin", 0.5 + hi * 0.25, 0, "Y", hp, hi)
	end

	-- === 7. GRAND CLONE VAT (-56, 0, -24) — 18t x 11w, SmoothPlastic Reflectance=0, PointLight #1! ===
	local vatPos = baseCF * CFrame.new(-56, 0, -24)
	makeNoShadowPart(bf, "CloneChamberBase", Vector3.new(2.2, 13.2, 13.2), vatPos * CFrame.new(0, 1.1, 0) * CFrame.Angles(0, 0, math.rad(90)), Color3.fromRGB(38, 44, 58), Enum.Material.Metal, 0, "Cylinder")
	local vat = makeNoShadowPart(bf, "CloneChamberVat", Vector3.new(14.0, 11.0, 11.0), vatPos * CFrame.new(0, 9.2, 0) * CFrame.Angles(0, 0, math.rad(90)), Color3.fromRGB(118, 212, 238), Enum.Material.SmoothPlastic, 0.74, "Cylinder")
	makeNoShadowPart(bf, "CloneChamberCap", Vector3.new(2.0, 13.2, 13.2), vatPos * CFrame.new(0, 17.0, 0) * CFrame.Angles(0, 0, math.rad(90)), Color3.fromRGB(38, 44, 58), Enum.Material.Metal, 0, "Cylinder")
	for _, ry in ipairs({ 5.2, 12.6 }) do
		makeNoShadowPart(bf, "VatRing", Vector3.new(0.9, 11.8, 11.8), vatPos * CFrame.new(0, ry, 0) * CFrame.Angles(0, 0, math.rad(90)), BRASS, Enum.Material.Metal, 0, "Cylinder")
	end
	for ri = 0, 3 do
		local ra = ri * math.pi * 0.5 + math.pi * 0.25
		makeNoShadowPart(bf, "VatRib", Vector3.new(1.1, 14.0, 1.1), vatPos * CFrame.new(math.cos(ra) * 5.7, 9.2, math.sin(ra) * 5.7), Color3.fromRGB(54, 62, 78), Enum.Material.Metal, 0)
	end
	local holoPiv = vatPos * CFrame.new(0, 8.6, 0)
	local holoBody = makeNoShadowPart(bf, "CloneChamberCore", Vector3.new(2.6, 3.8, 1.5), holoPiv, Color3.fromRGB(90, 96, 112), Enum.Material.Neon, 0)
	local holoHead = makeNoShadowPart(bf, "CloneHoloHead", Vector3.new(1.8, 1.8, 1.8), holoPiv * CFrame.new(0, 2.9, 0), Color3.fromRGB(248, 224, 152), Enum.Material.Neon, 0, "Sphere")
	tagAnim(holoBody, "BaseAnimSpin", 1.4, 0, "Y", holoPiv)
	tagAnim(holoHead, "BaseAnimSpin", 1.4, 0, "Y", holoPiv)
	local vPL = Instance.new("PointLight", holoBody)
	vPL.Color = Color3.fromRGB(255, 214, 122); vPL.Brightness = 1.2; vPL.Range = 46; vPL.Shadows = false
	addParticles(holoBody, Color3.fromRGB(248, 210, 108), 4, 7)

	local vbb = Instance.new("BillboardGui", vat)
	vbb.Name = "VatGui"; vbb.Size = UDim2.new(13.0, 0, 3.0, 0); vbb.StudsOffset = Vector3.new(0, 12.2, 0); vbb.MaxDistance = 140; vbb.AlwaysOnTop = false; vbb.LightInfluence = 0.12
	local vbg = Instance.new("Frame", vbb); vbg.Size = UDim2.fromScale(1, 1)
	vbg.BackgroundColor3 = Color3.fromRGB(20, 26, 38); vbg.BackgroundTransparency = 0.10
	Instance.new("UICorner", vbg).CornerRadius = UDim.new(0, 8)
	local vpad = Instance.new("UIPadding", vbg)
	vpad.PaddingLeft = UDim.new(0, 8); vpad.PaddingRight = UDim.new(0, 8)
	vpad.PaddingTop = UDim.new(0, 5); vpad.PaddingBottom = UDim.new(0, 5)
	local vst = Instance.new("UIStroke", vbg); vst.Color = BRASS; vst.Thickness = 1.0; vst.Transparency = 0.45
	local vtl = Instance.new("TextLabel", vbg); vtl.Name = "Title"
	vtl.Size = UDim2.fromScale(1, 1); vtl.Position = UDim2.fromScale(0, 0); vtl.BackgroundTransparency = 1
	vtl.Font = Enum.Font.GothamBold; vtl.TextScaled = true; vtl.TextColor3 = Color3.fromRGB(236, 220, 168)
	vtl.TextStrokeTransparency = 0.92; vtl.TextStrokeColor3 = Color3.fromRGB(10, 14, 22)
	vtl.Text = "CLONE CHAMBER\nLOCKED"

	-- === 8. CLONE ROLES DAIS (-58, 0, 72) ===
	makeNoShadowPart(bf, "SpecBay", Vector3.new(56.0, 0.35, 14.0), baseCF * CFrame.new(-58.0, 0.18, 72.0), Color3.fromRGB(36, 42, 54), Enum.Material.Slate, 0.0)
	local specHeader = makeNoShadowPart(bf, "SpecHeader", Vector3.new(16.0, 2.2, 0.45), baseCF * CFrame.new(-58.0, 8.8, 74.2), Color3.fromRGB(24, 30, 44), Enum.Material.Metal, 0)
	addRoundedPlaque(specHeader, Enum.NormalId.Front, "CLONE ROLES", BRASS)
	addRoundedPlaque(specHeader, Enum.NormalId.Back,  "CLONE ROLES", BRASS)

	local specOrder = { "balanced", "harvester", "sprinter", "hunter" }
	local specFolder = Instance.new("Folder", bf); specFolder.Name = "SpecConsole"
	local specDesc = { balanced = "1.0x All", harvester = "+25% Pay", sprinter = "+25% Spd", hunter = "+45% Gems" }
	for si, sid in ipairs(specOrder) do
		local spDef = GameConfig.CHAMBER_SPECS[sid]
		local sxOff = -76.0 + (si - 1) * 12.0
		local pad = makeNoShadowPart(specFolder, "Spec_" .. sid, Vector3.new(8.2, 0.65, 5.2), baseCF * CFrame.new(sxOff, 0.5, 69.0), Color3.fromRGB(32, 40, 54), Enum.Material.SmoothPlastic, 0.0)
		pad:SetAttribute("SpecId", sid)
		makeNoShadowPart(pad, "SpecRim", Vector3.new(8.8, 0.5, 5.8), baseCF * CFrame.new(sxOff, 0.42, 69.0), spDef.color, Enum.Material.Metal, sid == "balanced" and 0.05 or 0.65)
		local kiosk = makeNoShadowPart(pad, "SpecKiosk", Vector3.new(8.6, 5.6, 0.85), baseCF * CFrame.new(sxOff, 3.6, 74.0), Color3.fromRGB(18, 24, 36), Enum.Material.Metal, 0)
		makeNoShadowPart(pad, "SpecCap", Vector3.new(9.0, 0.45, 1.2), baseCF * CFrame.new(sxOff, 6.5, 74.0), spDef.color, Enum.Material.Metal, 0)
		local drone = makeNoShadowPart(pad, "SpecDrone", Vector3.new(1.2, 1.2, 1.2), baseCF * CFrame.new(sxOff, 7.9, 74.0) * CFrame.Angles(math.rad(45), math.rad(45), 0), spDef.color, Enum.Material.Neon, 0)
		tagAnim(drone, "BaseAnimBob", 2.4, 0.4, "Y", drone.CFrame, si * 1.1)
		for _, face in ipairs({ Enum.NormalId.Front, Enum.NormalId.Back }) do
			local sg = Instance.new("SurfaceGui", kiosk)
			sg.Face = face; sg.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud; sg.PixelsPerStud = 48
			sg.LightInfluence = 0.12; sg.AlwaysOnTop = false
			local sbg = Instance.new("Frame", sg); sbg.Size = UDim2.fromScale(1, 1); sbg.BackgroundColor3 = Color3.fromRGB(20, 26, 38); sbg.BackgroundTransparency = 0.10
			local spad = Instance.new("UIPadding", sbg)
			spad.PaddingLeft = UDim.new(0, 8); spad.PaddingRight = UDim.new(0, 8)
			spad.PaddingTop = UDim.new(0, 5); spad.PaddingBottom = UDim.new(0, 5)
			local bar = Instance.new("Frame", sbg); bar.Size = UDim2.new(1, 0, 0.10, 0); bar.BackgroundColor3 = spDef.color; bar.BackgroundTransparency = 0.25; bar.BorderSizePixel = 0
			local htl = Instance.new("TextLabel", sbg); htl.Size = UDim2.new(1, 0, 0.42, 0); htl.Position = UDim2.new(0, 0, 0.18, 0); htl.BackgroundTransparency = 1
			htl.Font = Enum.Font.GothamBold; htl.TextScaled = true; htl.TextColor3 = spDef.color:Lerp(Color3.fromRGB(236, 238, 242), 0.55); htl.Text = string.upper(spDef.label)
			htl.TextStrokeTransparency = 0.92; htl.TextStrokeColor3 = Color3.fromRGB(10, 14, 22)
			local stl = Instance.new("TextLabel", sbg); stl.Size = UDim2.new(1, 0, 0.34, 0); stl.Position = UDim2.new(0, 0, 0.62, 0); stl.BackgroundTransparency = 1
			stl.Font = Enum.Font.GothamMedium; stl.TextScaled = true; stl.TextColor3 = Color3.fromRGB(224, 228, 236); stl.Text = specDesc[sid] or ""
			stl.TextStrokeTransparency = 0.95; stl.TextStrokeColor3 = Color3.fromRGB(10, 14, 22)
		end
	end

	-- === 9. ARMORY PAVILION (X=+90, Z[-44..+20]) + PointLight #4 centered at (62, 14, -12)! ===
	makePart(bf, "ArmoryRack", Vector3.new(2.4, 13.0, 64.0), baseCF * CFrame.new(90.0, 6.5, -12), Color3.fromRGB(36, 42, 54), Enum.Material.Metal).CastShadow = true
	makeNoShadowPart(bf, "ArmoryNeon", Vector3.new(2.6, 0.8, 64.6), baseCF * CFrame.new(90.0, 13.2, -12), BRASS, Enum.Material.Metal, 0)
	makeNoShadowPart(bf, "ArmoryAwning", Vector3.new(5.4, 0.9, 65.0), baseCF * CFrame.new(87.8, 12.6, -12), Color3.fromRGB(48, 56, 70), Enum.Material.Metal, 0)
	local armPlaque = makeNoShadowPart(bf, "ArmoryPlaque", Vector3.new(0.45, 2.4, 20.0), baseCF * CFrame.new(85.0, 14.2, -12), Color3.fromRGB(24, 30, 44), Enum.Material.Metal, 0)
	addRoundedPlaque(armPlaque, Enum.NormalId.Left,  "ACROBAT ARMORY", Color3.fromRGB(92, 206, 238))
	addRoundedPlaque(armPlaque, Enum.NormalId.Right, "ACROBAT ARMORY", Color3.fromRGB(92, 206, 238))
	-- PointLight #4 centered overhead illuminating BOTH Armory Pavilion & East Wing pads!
	local eLamp = makeNoShadowPart(bf, "EastLantern", Vector3.new(1.4, 1.4, 1.4), baseCF * CFrame.new(62, 14, -12), Color3.fromRGB(168, 224, 255), Enum.Material.Neon, 1.0)
	local ePL = Instance.new("PointLight", eLamp)
	ePL.Color = Color3.fromRGB(214, 236, 255); ePL.Brightness = 1.2; ePL.Range = 48; ePL.Shadows = false
	for _, sl in ipairs({
		{ key = "Boots",   lbl = "STRIDER", z = -34, col = Color3.fromRGB(118, 198, 224) },
		{ key = "Dash",    lbl = "DASH",    z = -18, col = Color3.fromRGB(102, 224, 198) },
		{ key = "Leap",    lbl = "LEAP",    z =  -2, col = Color3.fromRGB(178, 148, 232) },
		{ key = "Grapple", lbl = "GRAPPLE", z =  14, col = Color3.fromRGB(242, 152, 82) },
	}) do
		makeNoShadowPart(bf, "ArmoryAlcove_" .. sl.key, Vector3.new(1.0, 8.6, 8.4), baseCF * CFrame.new(88.6, 6.2, sl.z), Color3.fromRGB(20, 24, 34), Enum.Material.Slate, 0)
		makeNoShadowPart(bf, "ArmoryShelf", Vector3.new(3.0, 0.75, 8.8), baseCF * CFrame.new(87.6, 2.0, sl.z), BRASS, Enum.Material.Metal, 0)
		local glow = makeNoShadowPart(bf, "ArmoryGlow_" .. sl.key, Vector3.new(0.45, 7.2, 6.8), baseCF * CFrame.new(88.0, 6.2, sl.z), sl.col, Enum.Material.Neon, 0.85)
		local bl = makeNoShadowPart(bf, "ArmoryLbl_" .. sl.key, Vector3.new(0.25, 1.2, 7.2), baseCF * CFrame.new(86.2, 1.2, sl.z), Color3.fromRGB(22, 26, 38), Enum.Material.Metal, 0)
		addRoundedPlaque(bl, Enum.NormalId.Left, sl.lbl, sl.col)
		-- Mannequin silhouette inside each status shrine
		makeNoShadowPart(bf, "ShrineTorso_" .. sl.key, Vector3.new(1.2, 3.0, 2.0), baseCF * CFrame.new(87.4, 5.2, sl.z), sl.col, Enum.Material.Metal, 0)
		makeNoShadowPart(bf, "ShrineHead_" .. sl.key,  Vector3.new(1.3, 1.3, 1.3), baseCF * CFrame.new(87.4, 7.6, sl.z), Color3.fromRGB(224, 232, 242), Enum.Material.SmoothPlastic, 0, "Sphere")
	end

	-- === 10. GRAND VAULT & FOUNDRY FACADE (+50, 0, +74) — PointLight #5! ===
	local vCF = baseCF * CFrame.new(50.0, 0, 73.5)
	makePart(bf, "VaultBody", Vector3.new(26.0, 11.0, 5.2), vCF * CFrame.new(0, 5.5, 0), Color3.fromRGB(46, 54, 68), Enum.Material.Metal).CastShadow = true
	makeNoShadowPart(bf, "VaultTop", Vector3.new(27.6, 1.1, 6.2), vCF * CFrame.new(0, 11.4, 0), BRASS, Enum.Material.Metal, 0)
	makeNoShadowPart(bf, "VaultDoor", Vector3.new(1.2, 7.2, 7.2), vCF * CFrame.new(0, 5.0, -2.6) * CFrame.Angles(0, math.pi * 0.5, 0), BRASS, Enum.Material.Metal, 0, "Cylinder")
	makeNoShadowPart(bf, "VaultWheel", Vector3.new(0.6, 3.8, 3.8), vCF * CFrame.new(0, 5.0, -3.2) * CFrame.Angles(0, math.pi * 0.5, 0), Color3.fromRGB(42, 48, 62), Enum.Material.Metal, 0, "Cylinder")
	for _, spA in ipairs({ 0, 60, 120 }) do
		makeNoShadowPart(bf, "VaultSpoke", Vector3.new(3.8, 0.35, 0.35), vCF * CFrame.new(0, 5.0, -3.3) * CFrame.Angles(0, 0, math.rad(spA)), BRASS, Enum.Material.Metal, 0)
	end
	local vBeacon = makeNoShadowPart(bf, "VaultBeacon", Vector3.new(2.2, 2.2, 2.2), vCF * CFrame.new(0, 13.0, 0), Color3.fromRGB(92, 98, 114), Enum.Material.Neon, 0, "Sphere")
	local vltPL = Instance.new("PointLight", vBeacon)
	vltPL.Color = Color3.fromRGB(118, 242, 168); vltPL.Brightness = 1.0; vltPL.Range = 46; vltPL.Shadows = false
	for vi = 1, 5 do
		makeNoShadowPart(bf, "VaultStage_" .. vi, Vector3.new(2.4, 0.9, 1.3), vCF * CFrame.new(-10.5 + (vi - 1) * 1.8, 0.5 + ((vi - 1) % 2) * 0.9, -4.0), Color3.fromRGB(246, 206, 86), Enum.Material.Metal, 1.0)
	end
	local vPlaque = makeNoShadowPart(bf, "VaultPlaque", Vector3.new(18.0, 2.4, 0.45), vCF * CFrame.new(0, 15.6, -1.0), Color3.fromRGB(24, 30, 44), Enum.Material.Metal, 0)
	addRoundedPlaque(vPlaque, Enum.NormalId.Front, "VAULT & INDUSTRY", ZONE_COLORS.utility)
	addRoundedPlaque(vPlaque, Enum.NormalId.Back,  "VAULT & INDUSTRY", ZONE_COLORS.utility)

	-- === 11. MOORED SKY-SKIFF (+118, +6, +28) — Rigid shared-pivot bob group (~20 parts)! ===
	local skPiv = baseCF * CFrame.new(118, 6, 28) * CFrame.Angles(0, math.rad(16), 0)
	local skFolder = Instance.new("Folder", bf); skFolder.Name = "MooredSkySkiff"
	local skParts = {}
	local function skp(name, size, relCF, col, mat, shape)
		local pt = makeNoShadowPart(skFolder, name, size, skPiv * relCF, col, mat, 0, shape)
		table.insert(skParts, pt)
		return pt
	end
	local skHull = skp("SkiffHull", Vector3.new(7.0, 3.6, 18.0), CFrame.new(0, 0, 0), Color3.fromRGB(118, 82, 50), Enum.Material.WoodPlanks)
	skp("SkiffBow", Vector3.new(6.8, 3.6, 6.0), CFrame.new(0, 0, -12.0), Color3.fromRGB(118, 82, 50), Enum.Material.WoodPlanks, "Wedge")
	skp("SkiffDeck", Vector3.new(6.2, 0.4, 16.8), CFrame.new(0, 1.9, 0), Color3.fromRGB(152, 112, 72), Enum.Material.WoodPlanks)
	skp("SkiffTrim", Vector3.new(7.4, 0.5, 18.4), CFrame.new(0, 1.6, 0), BRASS, Enum.Material.Metal)
	skp("SkiffMast", Vector3.new(0.8, 12.0, 0.8), CFrame.new(0, 7.6, -2.0), Color3.fromRGB(88, 66, 44), Enum.Material.Wood)
	skp("SkiffSail", Vector3.new(0.4, 9.0, 8.0), CFrame.new(0, 8.6, 2.2) * CFrame.Angles(0, math.rad(14), 0), Color3.fromRGB(246, 238, 220), Enum.Material.Fabric)
	for _, ws in ipairs({ -1, 1 }) do
		skp("SkiffFin", Vector3.new(5.5, 0.4, 4.2), CFrame.new(ws * 5.8, 0.6, 2.0) * CFrame.Angles(0, math.rad(ws * -18), math.rad(ws * 12)), Color3.fromRGB(238, 230, 210), Enum.Material.Fabric)
		skp("SkiffStrut", Vector3.new(3.2, 0.4, 0.4), CFrame.new(ws * 3.8, 0.2, 2.0), BRASS, Enum.Material.Metal)
	end
	skp("SkiffCabin", Vector3.new(5.0, 2.6, 5.2), CFrame.new(0, 3.3, 5.2), Color3.fromRGB(48, 56, 70), Enum.Material.Metal)
	skp("SkiffLamp", Vector3.new(1.0, 1.0, 1.0), CFrame.new(0, 5.2, 7.6), Color3.fromRGB(255, 214, 122), Enum.Material.Neon, "Ball")
	skp("SkiffProp", Vector3.new(4.2, 0.8, 0.3), CFrame.new(0, 0, 9.5) * CFrame.Angles(0, 0, math.rad(35)), BRASS, Enum.Material.Metal)
	-- Tag ALL skiff parts with identical PivotCFrame so whole ship bobs rigidly!
	for _, pt in ipairs(skParts) do
		tagAnim(pt, "BaseAnimBob", 1.15, 1.1, "Y", skPiv, 0.4)
	end
	local bollard = makeNoShadowPart(bf, "DockBollard", Vector3.new(1.8, 3.2, 1.8), baseCF * CFrame.new(98, 1.6, 28), BRASS, Enum.Material.Metal, 0)
	makeNoShadowPart(bf, "BollardFerruleTop", Vector3.new(0.42, 2.35, 2.35), baseCF * CFrame.new(98, 2.75, 28) * CFrame.Angles(0, 0, math.rad(90)), Color3.fromRGB(246, 206, 98), Enum.Material.Metal, 0, "Cylinder")
	makeNoShadowPart(bf, "BollardFerruleBot", Vector3.new(0.48, 2.45, 2.45), baseCF * CFrame.new(98, 0.35, 28) * CFrame.Angles(0, 0, math.rad(90)), Color3.fromRGB(48, 56, 70), Enum.Material.Metal, 0, "Cylinder")
	local dockCleat = makeNoShadowPart(bf, "DockCleat", Vector3.new(1.3, 2.2, 1.3), baseCF * CFrame.new(98, 1.1, 21.5), BRASS, Enum.Material.Metal, 0)
	makeNoShadowPart(bf, "DockCleatFerrule", Vector3.new(0.36, 1.75, 1.75), baseCF * CFrame.new(98, 1.95, 21.5) * CFrame.Angles(0, 0, math.rad(90)), Color3.fromRGB(246, 206, 98), Enum.Material.Metal, 0, "Cylinder")
	makeRopeBeam(bf, bollard, Vector3.new(0, 1.0, -0.8), skHull, Vector3.new(-3.2, 1.6, -7.2))
	makeRopeBeam(bf, bollard, Vector3.new(0, 1.0,  0.8), skHull, Vector3.new(-3.2, 1.6,  7.2))
	makeRopeBeam(bf, bollard, Vector3.new(0, 0.9, -0.7), dockCleat, Vector3.new(0, 0.7, 0.5))

	-- === 12. CENTRAL LAUNCH PAD -> T1 (0, 0, -24) ===
	makeNoShadowPart(bf, "CloneJumpCollar", Vector3.new(11.0, 0.7, 11.0), baseCF * CFrame.new(0, 0.35, -24), Color3.fromRGB(48, 56, 70), Enum.Material.Metal, 0)
	local cjPad = makeNoShadowPart(bf, "CloneJumpPad", Vector3.new(8.6, 1.0, 8.6), baseCF * CFrame.new(0, 0.5, -24), Color3.fromRGB(72, 212, 198), Enum.Material.Neon, 0.25)
	addParticles(cjPad, Color3.fromRGB(112, 236, 224), 6, 14)
	local cjBB = Instance.new("BillboardGui", cjPad)
	cjBB.Size = UDim2.new(9.2, 0, 1.9, 0); cjBB.StudsOffset = Vector3.new(0, 3.6, 0); cjBB.MaxDistance = 85; cjBB.AlwaysOnTop = false; cjBB.LightInfluence = 0.12
	local cjBg = Instance.new("Frame", cjBB); cjBg.Size = UDim2.fromScale(1, 1)
	cjBg.BackgroundColor3 = Color3.fromRGB(20, 26, 38); cjBg.BackgroundTransparency = 0.10
	Instance.new("UICorner", cjBg).CornerRadius = UDim.new(0, 8)
	local cjPadUI = Instance.new("UIPadding", cjBg)
	cjPadUI.PaddingLeft = UDim.new(0, 8); cjPadUI.PaddingRight = UDim.new(0, 8)
	cjPadUI.PaddingTop = UDim.new(0, 5); cjPadUI.PaddingBottom = UDim.new(0, 5)
	local cjSt = Instance.new("UIStroke", cjBg); cjSt.Color = Color3.fromRGB(82, 212, 198); cjSt.Thickness = 1.0; cjSt.Transparency = 0.45
	local cjTl = Instance.new("TextLabel", cjBg); cjTl.Size = UDim2.fromScale(1, 1); cjTl.Position = UDim2.fromScale(0, 0); cjTl.BackgroundTransparency = 1
	cjTl.Font = Enum.Font.GothamBold; cjTl.TextScaled = true; cjTl.TextColor3 = Color3.fromRGB(228, 236, 242); cjTl.Text = "LAUNCH PAD -> T1"
	cjTl.TextStrokeTransparency = 0.92; cjTl.TextStrokeColor3 = Color3.fromRGB(10, 14, 22)
	do
		local padCd = {}
		local ClaimRE = remotes:WaitForChild("ClaimPop")
		cjPad.Touched:Connect(function(hit)
			local char = hit.Parent
			local plr = Players:GetPlayerFromCharacter(char)
			if not plr and char and char.Parent then char = char.Parent; plr = Players:GetPlayerFromCharacter(char) end
			if not plr then return end
			local hrp = char and char:FindFirstChild("HumanoidRootPart")
			if not hrp then return end
			local now = os.clock()
			if (now - (padCd[plr.UserId] or 0)) < 0.8 then return end
			padCd[plr.UserId] = now
			local destPos, deckName = Vector3.new(0, 28, 0), "T1 Start"
			if _G.GetTierEntrancePos then destPos, deckName = _G.GetTierEntrancePos(1) end
			local dist = (destPos - hrp.Position).Magnitude
			LaunchPlayerRE:FireClient(plr, destPos, math.clamp(dist / 250.0, 1.0, 2.9))
			ClaimRE:FireClient(plr, "LAUNCHED -> " .. tostring(deckName) .. " (START)!", 0, 0, Color3.fromRGB(82, 212, 198))
			if _G.ServerAddFlow then _G.ServerAddFlow(plr.UserId, 1) end
		end)
	end

	-- === 13. LOCAL PER-WING FLOOR CIRCUIT CONDUITS (0 crossings, color-coded!) ===
	local condFolder = Instance.new("Folder", bf); condFolder.Name = "Conduits"
	local cIdx = 0
	for _, d in ipairs(GameConfig.BASE_PADS :: {GameConfig.PadDef}) do
		if d.req and PAD_POS_BY_ID[d.req] then
			cIdx += 1
			local a = PAD_POS_BY_ID[d.req]
			local bPos = d.pos
			local mid = (a + bPos) * 0.5
			local len = math.max(1, (bPos - a).Magnitude - 7.6)
			local key = d.req .. "->" .. d.id
			local cCol = EAST_CONDUIT_COLOR[key] or ZONE_COLORS[d.zone] or BRASS
			local strip = makeNoShadowPart(condFolder, "Conduit_" .. cIdx, Vector3.new(0.85, 0.08, len),
				baseCF * CFrame.lookAt(Vector3.new(mid.X, 0.16 + (cIdx % 3) * 0.03, mid.Z), Vector3.new(bPos.X, 0.16 + (cIdx % 3) * 0.03, bPos.Z)),
				cCol, Enum.Material.Metal, 0.65)
			strip:SetAttribute("FromPad", d.req)
			strip:SetAttribute("ToPad", d.id)
		end
	end

	-- === 14. SLOPED STONE VIADUCT CAUSEWAY (Z=-84 -> Harbor Ring R=238, Y=24 = 21.3° exact!) ===
	local bStart = (baseCF * CFrame.new(0, -0.05, -84)).Position
	local bEnd = closestHarborEdge(bStart)
	local bMid = (bStart + bEnd) * 0.5
	local bLen = (bEnd - bStart).Magnitude + 8
	local brCF = CFrame.lookAt(bMid, bEnd)
	makePart(bf, "EntryBridge", Vector3.new(22, 2.6, bLen), brCF * CFrame.new(0, -1.3, 0), Color3.fromRGB(214, 204, 186), Enum.Material.Limestone)
	makeNoShadowPart(bf, "BridgeRunner", Vector3.new(7.0, 0.14, bLen - 4), brCF * CFrame.new(0, 0.08, 0), Color3.fromRGB(58, 66, 80), Enum.Material.Slate, 0)
	for _, rxOff in ipairs({ -10.4, 10.4 }) do
		makeNoShadowPart(bf, "BridgeRail", Vector3.new(1.1, 2.2, bLen), brCF * CFrame.new(rxOff, 1.1, 0), Color3.fromRGB(54, 62, 76), Enum.Material.Metal, 0)
		makeNoShadowPart(bf, "BridgeRailCap", Vector3.new(1.62, 0.54, bLen), brCF * CFrame.new(rxOff, 2.36, 0), BRASS, Enum.Material.Metal, 0)
	end
	local numSpans = 4
	for si = 1, numSpans - 1 do
		local frac = si / numSpans
		local pt = bStart:Lerp(bEnd, frac)
		local pH = math.max(12, pt.Y - killY + 2)
		local pierBaseCF = CFrame.lookAt(Vector3.new(pt.X, killY + pH * 0.5 - 2, pt.Z), Vector3.new(bEnd.X, killY + pH * 0.5 - 2, bEnd.Z))
		for _, sxOff in ipairs({ -8.4, 8.4 }) do
			makeNoShadowPart(bf, "ViaductPier", Vector3.new(5.8, pH, 7.2), pierBaseCF * CFrame.new(sxOff, 0, 0), Color3.fromRGB(168, 160, 146), Enum.Material.Limestone, 0, nil, true)
			makeNoShadowPart(bf, "ViaductFoot", Vector3.new(9.2, 8.0, 10.6), pierBaseCF * CFrame.new(sxOff, -pH * 0.5 + 3.0, 0), Color3.fromRGB(84, 84, 86), Enum.Material.Basalt, 0)
		end
		makeNoShadowPart(bf, "ViaductArchBeam", Vector3.new(22.4, 5.2, 5.6), pierBaseCF * CFrame.new(0, pH * 0.5 - 4.2, 0), Color3.fromRGB(186, 178, 162), Enum.Material.Limestone, 0, nil, true)
		if pH >= 36 then
			makeNoShadowPart(bf, "ViaductMidTie", Vector3.new(20.0, 2.8, 3.6), pierBaseCF * CFrame.new(0, 0, 0), BRASS, Enum.Material.Metal, 0)
		end
		makeNoShadowPart(bf, "ViaductFoam", Vector3.new(0.35, 24, 24), CFrame.new(pt.X, killY + 0.08, pt.Z) * CFrame.Angles(0, 0, math.rad(90)), Color3.fromRGB(224, 246, 255), Enum.Material.SmoothPlastic, 0.65, "Cylinder")
	end
	local gateCF = CFrame.lookAt(bEnd, Vector3.new(0, t1Y, 0))
	local gatePilL, gatePilR
	for _, gx in ipairs({ -10.5, 10.5 }) do
		local gp = makeNoShadowPart(bf, "T1GatePillar", Vector3.new(3.2, 16.0, 3.2), gateCF * CFrame.new(gx, 8.0, 0), Color3.fromRGB(186, 178, 162), Enum.Material.Limestone, 0)
		makeNoShadowPart(bf, "T1GateFerrule", Vector3.new(3.7, 0.65, 3.7), gateCF * CFrame.new(gx, 13.8, 0), BRASS, Enum.Material.Metal, 0)
		makeNoShadowPart(bf, "T1GateFinial", Vector3.new(1.5, 1.8, 1.5), gateCF * CFrame.new(gx, 19.3, 0), BRASS, Enum.Material.Metal, 0)
		if gx < 0 then gatePilL = gp else gatePilR = gp end
	end
	makeNoShadowPart(bf, "T1GateLintel", Vector3.new(25.0, 3.2, 4.0), gateCF * CFrame.new(0, 16.5, 0), Color3.fromRGB(214, 204, 186), Enum.Material.Limestone, 0)
	makeNoShadowPart(bf, "T1GateTrim", Vector3.new(25.8, 0.7, 4.4), gateCF * CFrame.new(0, 18.2, 0), BRASS, Enum.Material.Metal, 0)
	if gatePilL and gatePilR then
		makeRopeBeam(bf, gatePilL, Vector3.new(1.4, 5.8, 1.8), gatePilR, Vector3.new(-1.4, 5.8, 1.8))
		makeRopeBeam(bf, gatePilL, Vector3.new(1.4, 5.8, -1.8), gatePilR, Vector3.new(-1.4, 5.8, -1.8))
	end

	-- === 14b. 4-STAGE BASE EVOLUTION FIXTURES (dormant in Stage 1, ZERO extra PointLights!) ===
	local evoFolder = Instance.new("Folder", bf); evoFolder.Name = "BaseEvolutionStages"
	local GOLD_SOV = Color3.fromRGB(255, 214, 86)
	local GEM_VIOLET = Color3.fromRGB(190, 128, 255)
	-- Stage 2 (3-14 owned pads): Wing-entry brass lantern finials & foundry marker pennants
	for _, wl in ipairs({
		{ name = "Stage2_Lantern_West",  pos = Vector3.new(-10.2, 3.2,  20), col = ZONE_COLORS.chamber },
		{ name = "Stage2_Lantern_East",  pos = Vector3.new( 10.2, 3.2,  10), col = ZONE_COLORS.armory },
		{ name = "Stage2_Lantern_North", pos = Vector3.new( -8.8, 3.2, -36), col = ZONE_COLORS.launch },
		{ name = "Stage2_Lantern_SE",    pos = Vector3.new( 10.2, 3.2,  42), col = ZONE_COLORS.utility },
	}) do
		makeNoShadowPart(evoFolder, wl.name .. "_Post", Vector3.new(0.85, 5.2, 0.85), baseCF * CFrame.new(wl.pos.X, 2.6, wl.pos.Z), Color3.fromRGB(52, 58, 70), Enum.Material.Metal, 1.0)
		makeNoShadowPart(evoFolder, wl.name .. "_Cap", Vector3.new(1.5, 0.45, 1.5), baseCF * CFrame.new(wl.pos.X, 5.3, wl.pos.Z), BRASS, Enum.Material.Metal, 1.0)
		makeNoShadowPart(evoFolder, wl.name .. "_Lens", Vector3.new(1.05, 1.25, 1.05), baseCF * CFrame.new(wl.pos.X, 4.4, wl.pos.Z), wl.col, Enum.Material.Neon, 1.0)
	end
	for _, cx in ipairs({ -94, 94 }) do
		makeNoShadowPart(evoFolder, "Stage2_Pennant_" .. (cx < 0 and "W" or "E"), Vector3.new(0.28, 4.8, 2.2), baseCF * CFrame.new(cx, 13.8, -68 + 3.2), ZONE_COLORS.chamber, Enum.Material.Fabric, 1.0)
	end
	-- Stage 3 (15-28 owned pads): Industrial cornice accents, turbine brass energy rings & secondary banner trim
	for _, sx in ipairs({ -1, 1 }) do
		makeNoShadowPart(evoFolder, "Stage3_Cornice_" .. (sx < 0 and "W" or "E"), Vector3.new(1.4, 0.85, 146.0), baseCF * CFrame.new(sx * 100.6, -1.6, 2), Color3.fromRGB(196, 122, 68), Enum.Material.Metal, 1.0)
		makeNoShadowPart(evoFolder, "Stage3_TurbineRing_" .. (sx < 0 and "W" or "E"), Vector3.new(0.85, 29.2, 29.2), baseCF * CFrame.new(sx * 68, -22.6, 0) * CFrame.Angles(0, 0, math.rad(90)), Color3.fromRGB(72, 224, 196), Enum.Material.Neon, 1.0, "Cylinder")
	end
	for _, cx in ipairs({ -94, 94 }) do
		for _, cz in ipairs({ -68, 72 }) do
			makeNoShadowPart(evoFolder, "Stage3_BannerTrim", Vector3.new(0.32, 0.65, 3.2), baseCF * CFrame.new(cx, 8.2, cz + ((cz > 0) and 2.4 or -2.4)), GOLD_SOV, Enum.Material.Neon, 1.0)
		end
	end
	-- Stage 4 (29-34 owned pads): Ascended citadel crown crest spires, royal violet/gold perimeter trim & vat halo ring
	for _, sx in ipairs({ -1, 1 }) do
		local tagSide = (sx < 0) and "W" or "E"
		makeNoShadowPart(evoFolder, "Stage4_CrownSpire_" .. tagSide, Vector3.new(1.4, 10.5, 1.4), baseCF * CFrame.new(sx * 16.5, 31.2, 10), GOLD_SOV, Enum.Material.Neon, 1.0)
		makeNoShadowPart(evoFolder, "Stage4_CrownFinial_" .. tagSide, Vector3.new(2.2, 2.2, 2.2), baseCF * CFrame.new(sx * 16.5, 37.2, 10), GEM_VIOLET, Enum.Material.Neon, 1.0, "Sphere")
		makeNoShadowPart(evoFolder, "Stage4_RoyalTrimSide_" .. tagSide, Vector3.new(0.65, 0.48, 152.6), baseCF * CFrame.new(sx * 100.8, 0.14, 2), GEM_VIOLET, Enum.Material.Neon, 1.0)
	end
	for _, sz in ipairs({ -74.6, 78.6 }) do
		makeNoShadowPart(evoFolder, "Stage4_RoyalTrimEnd", Vector3.new(202.2, 0.48, 0.65), baseCF * CFrame.new(0, 0.14, sz), GOLD_SOV, Enum.Material.Neon, 1.0)
	end
	makeNoShadowPart(evoFolder, "Stage4_VatAuraRing", Vector3.new(0.65, 14.8, 14.8), vatPos * CFrame.new(0, 1.8, 0) * CFrame.Angles(0, 0, math.rad(90)), GEM_VIOLET, Enum.Material.Neon, 1.0, "Cylinder")
	makeNoShadowPart(evoFolder, "Stage4_VatCrownRing", Vector3.new(0.65, 14.2, 14.2), vatPos * CFrame.new(0, 17.8, 0) * CFrame.Angles(0, 0, math.rad(90)), GOLD_SOV, Enum.Material.Neon, 1.0, "Cylinder")

	-- Express Pad on bridge + ReturnPad flush at (0, 0.25, -79) inside flat 24x10 North Apron!
	local exprPad = makeNoShadowPart(bf, "ExpressPad", Vector3.new(7.4, 0.5, 7.4), brCF * CFrame.new(0, 0.25, bLen * 0.43), Color3.fromRGB(82, 224, 212), Enum.Material.Neon, 0.30)
	local exprCd = {}
	exprPad.Touched:Connect(function(hit)
		local plr = playerFromHit(hit); if not plr then return end
		local now = os.clock(); if now - (exprCd[plr.UserId] or 0) < 0.9 then return end
		exprCd[plr.UserId] = now
		local dest = (_G.GetT1EntrancePos and _G.GetT1EntrancePos()) or ((bEnd.Unit * (harborRingR - 10)) + Vector3.new(0, 4.5, 0))
		LaunchPlayerRE:FireClient(plr, dest, 1.15)
	end)
	local retPad = makeNoShadowPart(bf, "ReturnPad", Vector3.new(7.4, 0.5, 7.4), baseCF * CFrame.new(0, 0.25, -79), Color3.fromRGB(246, 198, 92), Enum.Material.Neon, 0.34)
	local retCd = {}
	local retTarget = (baseCF * CFrame.new(0, 4.5, -56)).Position
	retPad.Touched:Connect(function(hit)
		local plr = playerFromHit(hit); if not plr then return end
		local now = os.clock(); if now - (retCd[plr.UserId] or 0) < 0.9 then return end
		retCd[plr.UserId] = now; LaunchPlayerRE:FireClient(plr, retTarget, 1.0)
	end)

	-- Spawn at (0, 0.6, 62) -> 4 of 5 roots cleanly inside first-frame 16:9 FOV!
	local sp = Instance.new("SpawnLocation", bf)
	sp.Name = "Spawn"; sp.Size = Vector3.new(8, 1, 8)
	sp.CFrame = baseCF * CFrame.new(0, 0.6, 62)
	sp.Anchored = true; sp.Transparency = 1; sp.CanCollide = false; sp.Neutral = false

	-- === 15. ALL 34 UPGRADE PADS (Gem violet/gold trim, vertical Frame-1 stagger, LightInfluence=0.12) ===
	local pads = Instance.new("Folder", bf); pads.Name = "Pads"
	for _, d in ipairs(GameConfig.BASE_PADS :: {GameConfig.PadDef}) do
		local isRoot = (d.req == nil and d.reqAny == nil)
		local isGem = (d.currency == "Gems")
		local pColor = ZONE_COLORS[d.zone] or plotColors[b]
		local trimColor = isGem and Color3.fromRGB(190, 128, 255) or BRASS

		local pad = makeNoShadowPart(pads, d.id, Vector3.new(7.8, 1.2, 7.8), baseCF * CFrame.new(d.pos + Vector3.new(0, 0.6, 0)),
			Color3.fromRGB(26, 32, 44), Enum.Material.Metal, isRoot and 0 or 1)
		pad:SetAttribute("PadId", d.id); pad:SetAttribute("Purchased", false); pad:SetAttribute("Visible", isRoot)

		makeNoShadowPart(pad, "BtnTop", Vector3.new(6.2, 0.65, 6.2), baseCF * CFrame.new(d.pos + Vector3.new(0, 1.25, 0)),
			pColor, Enum.Material.SmoothPlastic, isRoot and 0.10 or 1)
		makeNoShadowPart(pad, "PadTrim", Vector3.new(8.4, 0.24, 8.4), baseCF * CFrame.new(d.pos + Vector3.new(0, 0.14, 0)),
			trimColor, Enum.Material.Metal, isRoot and 0.05 or 1)

		local bbY = 3.6
		if d.id == "vault_tube_1" then bbY = 2.8
		elseif d.id == "self_dash" then bbY = 6.8 end

		local bb = Instance.new("BillboardGui", pad)
		bb.Name = "LabelGui"; bb.Size = UDim2.new(7.6, 0, (REQ_ANY_HINTS[d.id] and 2.25 or 1.85), 0); bb.StudsOffset = Vector3.new(0, bbY, 0)
		bb.MaxDistance = isRoot and 78 or 48; bb.Enabled = isRoot; bb.AlwaysOnTop = false; bb.LightInfluence = 0.12

		if d.id == "chamber_unlock" then
			local sbFolder = Instance.new("Folder", pad); sbFolder.Name = "StarterBeacon"
			for _, bs in ipairs({
				{ Vector3.new(9.0, 0.24, 0.44), CFrame.new(0, 0.14,  4.3) },
				{ Vector3.new(9.0, 0.24, 0.44), CFrame.new(0, 0.14, -4.3) },
				{ Vector3.new(0.44, 0.24, 8.16), CFrame.new( 4.3, 0.14, 0) },
				{ Vector3.new(0.44, 0.24, 8.16), CFrame.new(-4.3, 0.14, 0) },
			}) do
				makeNoShadowPart(sbFolder, "GlowEdge", bs[1] :: Vector3, baseCF * CFrame.new(d.pos) * (bs[2] :: CFrame), Color3.fromRGB(255, 222, 92), Enum.Material.Neon, isRoot and 0.18 or 1)
			end
		end

		local bg = Instance.new("Frame", bb); bg.Size = UDim2.fromScale(1, 1)
		bg.BackgroundColor3 = Color3.fromRGB(18, 24, 36); bg.BackgroundTransparency = 0.10
		Instance.new("UICorner", bg).CornerRadius = UDim.new(0, 8)
		local bpad = Instance.new("UIPadding", bg)
		bpad.PaddingLeft = UDim.new(0, 10); bpad.PaddingRight = UDim.new(0, 10)
		bpad.PaddingTop = UDim.new(0, 5); bpad.PaddingBottom = UDim.new(0, 5)
		local stroke = Instance.new("UIStroke", bg); stroke.Color = isGem and Color3.fromRGB(206, 158, 236) or pColor; stroke.Thickness = 1.0; stroke.Transparency = 0.45
		local hint = REQ_ANY_HINTS[d.id]
		local tl = Instance.new("TextLabel", bg); tl.Size = UDim2.new(1, 0, hint and 0.42 or 0.54, 0); tl.Position = UDim2.new(0, 0, 0, 0)
		tl.BackgroundTransparency = 1; tl.Font = Enum.Font.GothamBold; tl.TextScaled = true; tl.TextColor3 = Color3.fromRGB(236, 235, 228); tl.Text = d.label
		tl.TextStrokeTransparency = 0.92; tl.TextStrokeColor3 = Color3.fromRGB(10, 14, 22)
		local cl = Instance.new("TextLabel", bg); cl.Size = UDim2.new(1, 0, hint and 0.34 or 0.44, 0); cl.Position = UDim2.new(0, 0, hint and 0.42 or 0.54, 0)
		cl.BackgroundTransparency = 1; cl.Font = Enum.Font.GothamBold; cl.TextScaled = true
		cl.TextStrokeTransparency = 0.90; cl.TextStrokeColor3 = Color3.fromRGB(10, 14, 22)
		cl.TextColor3 = isGem and Color3.fromRGB(236, 214, 152) or Color3.fromRGB(158, 228, 192)
		cl.Text = fmtPrice(d.cost, d.currency)
		if hint then
			local hl = Instance.new("TextLabel", bg); hl.Size = UDim2.new(1, 0, 0.24, 0); hl.Position = UDim2.new(0, 0, 0.76, 0)
			hl.BackgroundTransparency = 1; hl.Font = Enum.Font.Gotham; hl.TextScaled = true; hl.TextColor3 = Color3.fromRGB(198, 208, 224); hl.Text = hint
		end
	end
end
