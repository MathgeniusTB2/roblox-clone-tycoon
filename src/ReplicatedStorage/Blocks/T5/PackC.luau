-- Tier 5 ("astrolabe" / Fractured Sun-Astrolabe) Modular Block Pack C
-- 3 monumental role="center" Solar Sanctum landmarks (t5_c01..t5_c03)
-- 7 role="any" Apex sky-observatory mini-levels (t5_c04..t5_c10)

local atan2 = math.atan2 or math.atan

local function r2(v)
	return math.floor(v * 100 + 0.5) / 100
end

local function mkPart(sx, sy, sz, x, y, z, m, s, r, c, tr)
	local p = {
		sz = { r2(sx), r2(sy), r2(sz) },
		p = { r2(x), r2(y), r2(z) },
		m = m,
	}
	if s and s ~= "Block" then
		p.s = s
	end
	if r and (r[1] ~= 0 or r[2] ~= 0 or r[3] ~= 0) then
		p.r = { r2(r[1]), r2(r[2]), r2(r[3]) }
	end
	if c == false then
		p.c = false
	end
	if tr and tr ~= 0 then
		p.tr = r2(tr)
	end
	return p
end

local function blk(sx, sy, sz, x, y, z, m, r, c, tr)
	return mkPart(sx, sy, sz, x, y, z, m, "Block", r, c, tr)
end

-- Place a Block whose exact top surface sits at topY
local function top(sx, sy, sz, x, topY, z, m, r, c, tr)
	return mkPart(sx, sy, sz, x, topY - sy * 0.5, z, m, "Block", r, c, tr)
end

-- Roblox Cyl round axis is X; default r={0,0,90} stands it upright with sz={height, diam, diam}
local function cyl(h, d, x, y, z, m, r, c, tr)
	return mkPart(h, d, d, x, y, z, m, "Cyl", r or { 0, 0, 90 }, c, tr)
end

local function ball(d, x, y, z, m, c, tr)
	return mkPart(d, d, d, x, y, z, m, "Ball", nil, c, tr)
end

local function anc(parts, anchors, x, y, z)
	parts[#parts + 1] = mkPart(2.2, 2.2, 2.2, x, y, z, "anchor", "Ball", nil, true, nil)
	anchors[#anchors + 1] = { r2(x), r2(y), r2(z) }
end

local function addBase48(parts, centerMat, portMat)
	parts[#parts + 1] = top(48, 4, 48, 0, 0, 0, centerMat)
	parts[#parts + 1] = top(16, 4, 10, 0, 0, -29, portMat)
	parts[#parts + 1] = top(16, 4, 10, 0, 0, 29, portMat)
	parts[#parts + 1] = top(10, 4, 16, 29, 0, 0, portMat)
	parts[#parts + 1] = top(10, 4, 16, -29, 0, 0, portMat)
	parts[#parts + 1] = top(42, 2, 42, 0, -4, 0, "dark")
end

-- Diagonal arch in plane yawed by ryDeg (e.g. -45 for NW<->SE, +45 for SW<->NE)
local function addDiagArch(parts, cx, cy, cz, rxHoriz, ryVert, ryDeg, aStart, aEnd, segs, thick, width, m)
	local yaw = math.rad(ryDeg)
	local cosY, sinY = math.cos(yaw), math.sin(yaw)
	local t0, t1 = math.rad(aStart), math.rad(aEnd)
	local step = (t1 - t0) / segs
	for i = 0, segs - 1 do
		local tm = t0 + (i + 0.5) * step
		local hx = rxHoriz * math.cos(tm)
		local vy = ryVert * math.sin(tm)
		local dx = -rxHoriz * math.sin(tm)
		local dy = ryVert * math.cos(tm)
		local segLen = math.sqrt(dx * dx + dy * dy) * step * 1.08
		local pitchDeg = math.deg(atan2(dy, dx))
		local px = cx + hx * cosY
		local pz = cz - hx * sinY
		parts[#parts + 1] = blk(segLen, thick, width, px, cy + vy, pz, m, { 0, ryDeg, pitchDeg })
	end
end

-- Horizontal ring optionally tilted around X by tiltDeg
local function addTiltedRing(parts, cx, cy, cz, radius, tiltDeg, segs, thick, height, m)
	local tilt = math.rad(tiltDeg)
	local cosA, sinA = math.cos(tilt), math.sin(tilt)
	local segLen = (2 * math.pi * radius / segs) * 1.07
	for i = 0, segs - 1 do
		local thetaDeg = i * (360 / segs)
		local th = math.rad(thetaDeg)
		local px = cx + radius * math.cos(th)
		local z0 = radius * math.sin(th)
		local py = cy - z0 * sinA
		local pz = cz + z0 * cosA
		parts[#parts + 1] = blk(thick, height, segLen, px, py, pz, m, { tiltDeg, -thetaDeg, 0 })
	end
end

local blocks = {}

-- =========================================================================
-- t5_c01 (role="center"): Helios Orrery Sanctum
-- Grand open r=18 plaza ringed by 4 brass corner pylons, glowing braziers,
-- crossing high diagonal meridian arches, tilted glass fins, & zenith orb.
-- =========================================================================
do
	local p, a = {}, {}
	addBase48(p, "sand", "dark")

	-- Concentric sundial / orrery floor mosaic (non-colliding thin reliefs)
	p[#p + 1] = cyl(0.08, 32, 0, 0.04, 0, "slate", nil, false)
	p[#p + 1] = cyl(0.08, 25, 0, 0.06, 0, "gold", nil, false)
	p[#p + 1] = cyl(0.08, 22, 0, 0.08, 0, "dark", nil, false)
	p[#p + 1] = blk(0.9, 0.08, 26, 0, 0.11, 0, "gold", nil, false)
	p[#p + 1] = blk(26, 0.08, 0.9, 0, 0.11, 0, "gold", nil, false)

	-- 4 monumental corner pylons at (+-24, +-24) keeping plaza & cardinal ports wide open
	local corners = { { -24, -24 }, { 24, -24 }, { -24, 24 }, { 24, 24 } }
	for _, c in ipairs(corners) do
		local sx, sz = c[1], c[2]
		p[#p + 1] = top(10, 4, 10, sx, 4, sz, "dark")
		p[#p + 1] = top(6, 16, 6, sx, 20, sz, "slate")
		p[#p + 1] = blk(7.4, 1.4, 7.4, sx, 11.5, sz, "gold")
		p[#p + 1] = top(7.8, 1.6, 7.8, sx, 21.6, sz, "gold")
		p[#p + 1] = ball(3.8, sx, 23.6, sz, "lantern", false)
		local fx = sx + (sx > 0 and 3.6 or -3.6)
		local fz = sz + (sz > 0 and 3.6 or -3.6)
		local finYaw = (sx * sz > 0) and -45 or 45
		p[#p + 1] = blk(0.7, 13, 5.2, fx, 13.5, fz, "glass", { 0, finYaw, 0 }, false, 0.38)
	end

	-- Twin crossing diagonal solar arches soaring Y=21..35 above open center
	addDiagArch(p, 0, 21, 0, 33.9, 14, -45, 0, 180, 5, 2.0, 2.8, "gold")
	addDiagArch(p, 0, 21, 0, 33.9, 14, 45, 0, 180, 5, 2.0, 2.8, "gold")

	-- Zenith suspended sun heart and brass collar
	p[#p + 1] = ball(4.4, 0, 31.8, 0, "lantern", false)
	p[#p + 1] = cyl(0.9, 9.2, 0, 31.8, 0, "gold", { 0, 0, 90 }, false)

	-- Twin elevated corner observation perches (NW and SE) outside r=18 plaza
	p[#p + 1] = top(9, 1.6, 9, -18.5, 10, -18.5, "slate")
	p[#p + 1] = top(9, 1.6, 9, 18.5, 10, 18.5, "slate")

	-- 4 aerial grapple anchors framing the central sanctum arena
	anc(p, a, -15, 16, -15)
	anc(p, a, 15, 16, 15)
	anc(p, a, -15, 16, 15)
	anc(p, a, 15, 16, -15)

	blocks[#blocks + 1] = {
		id = "t5_c01",
		tier = 5,
		style = "astrolabe",
		role = "center",
		name = "Helios Orrery Sanctum",
		parts = p,
		sockets = {
			{ -17.5, 10.2, -17.5 },
			{ 17.5, 10.2, 17.5 },
			{ 0, 0.2, 17 },
		},
		anchors = a,
		pads = {
			{ p = { -12, 0, -21 }, to = { -17.5, 10, -17.5 }, T = 0.72 },
			{ p = { 12, 0, 21 }, to = { 17.5, 10, 17.5 }, T = 0.72 },
		},
		landing = { 0, 1.0, 27 },
	}
end

-- =========================================================================
-- t5_c02 (role="center"): Gilded Eclipse Forum
-- Monumental tilted golden eclipse halo hovering above four basalt obelisk
-- buttresses, solar-eclipse floor inlay, glass fins, and corner perches.
-- =========================================================================
do
	local p, a = {}, {}
	addBase48(p, "slate", "sand")

	-- Offset solar eclipse mosaic in central plaza
	p[#p + 1] = cyl(0.08, 34, 0, 0.04, 0, "sand", nil, false)
	p[#p + 1] = cyl(0.08, 25, -1.1, 0.06, 1.1, "gold", nil, false)
	p[#p + 1] = cyl(0.08, 23, 1.8, 0.08, -1.8, "dark", nil, false)
	p[#p + 1] = blk(0.8, 0.06, 40, 0, 0.03, 0, "gold", nil, false)
	p[#p + 1] = blk(40, 0.06, 0.8, 0, 0.03, 0, "gold", nil, false)

	-- 4 massive basalt corner obelisks
	local corners = { { -25, -25 }, { 25, -25 }, { -25, 25 }, { 25, 25 } }
	for _, c in ipairs(corners) do
		local sx, sz = c[1], c[2]
		p[#p + 1] = top(9, 3, 9, sx, 3, sz, "sand")
		p[#p + 1] = top(5.4, 19, 5.4, sx, 22, sz, "dark")
		p[#p + 1] = blk(6.8, 1.2, 6.8, sx, 14, sz, "gold")
		p[#p + 1] = ball(3.6, sx, 24.0, sz, "lantern", false)
	end

	-- Tilted floating golden eclipse ring encircling entire plaza (minY ~16.5, maxY ~34.5)
	addTiltedRing(p, 0, 25.5, 0, 22, 20, 12, 1.8, 2.2, "gold")

	-- Crest and nadir corona lantern orbs along tilted ring axis
	p[#p + 1] = ball(3.4, 0, 33.0, -20.6, "lantern", false)
	p[#p + 1] = ball(3.4, 0, 18.0, 20.6, "lantern", false)

	-- 4 outer sky-glass solar reflector blades beside obelisks
	local blades = {
		{ -28.5, -20, 0 },
		{ 28.5, -20, 0 },
		{ -28.5, 20, 0 },
		{ 28.5, 20, 0 },
	}
	for _, b in ipairs(blades) do
		p[#p + 1] = blk(0.6, 11, 4.6, b[1], 11.5, b[2], "glass", nil, false, 0.40)
	end

	-- Twin elevated corner perches (NE and SW)
	p[#p + 1] = top(9, 1.6, 9, 19, 10, -19, "sand")
	p[#p + 1] = top(9, 1.6, 9, -19, 10, 19, "sand")

	-- 4 grapple anchors framing the eclipse arena
	anc(p, a, 15, 16, -15)
	anc(p, a, -15, 16, 15)
	anc(p, a, -15, 16, -15)
	anc(p, a, 15, 16, 15)

	blocks[#blocks + 1] = {
		id = "t5_c02",
		tier = 5,
		style = "astrolabe",
		role = "center",
		name = "Gilded Eclipse Forum",
		parts = p,
		sockets = {
			{ 19, 10.2, -19 },
			{ -19, 10.2, 19 },
			{ 15, 0.2, 15 },
		},
		anchors = a,
		pads = {
			{ p = { 12, 0, -21 }, to = { 19, 10, -19 }, T = 0.72 },
			{ p = { -12, 0, 21 }, to = { -19, 10, 19 }, T = 0.72 },
		},
		landing = { 0, 1.0, 27 },
	}
end

-- =========================================================================
-- t5_c03 (role="center"): Astral Meridian Rotunda
-- Open 8-column celestial rotunda framing wide cardinal bays, soaring dome
-- ribs meeting a sky-glass oculus, armillary lantern core, and compass rose.
-- =========================================================================
do
	local p, a = {}, {}
	addBase48(p, "sand", "slate")

	-- 8-point brass compass rose mosaic in center
	p[#p + 1] = cyl(0.08, 30, 0, 0.04, 0, "dark", nil, false)
	p[#p + 1] = blk(1.8, 0.08, 34, 0, 0.06, 0, "gold", nil, false)
	p[#p + 1] = blk(34, 0.08, 1.8, 0, 0.06, 0, "gold", nil, false)
	p[#p + 1] = blk(1.4, 0.08, 28, 0, 0.09, 0, "gold", { 0, 45, 0 }, false)
	p[#p + 1] = blk(1.4, 0.08, 28, 0, 0.09, 0, "gold", { 0, -45, 0 }, false)

	-- 8 octagonal columns placed outside cardinal 18-wide openings
	local angles = { 26, 64, 116, 154, 206, 244, 296, 334 }
	for _, deg in ipairs(angles) do
		local th = math.rad(deg)
		local cx = 25.5 * math.cos(th)
		local cz = 25.5 * math.sin(th)
		p[#p + 1] = cyl(20, 3.6, cx, 10, cz, "sand")
		p[#p + 1] = cyl(1.4, 5.0, cx, 20.7, cz, "gold")
		local ex = 9.0 * math.cos(th)
		local ez = 9.0 * math.sin(th)
		local mx = (cx + ex) * 0.5
		local mz = (cz + ez) * 0.5
		local dx = ex - cx
		local dz = ez - cz
		local dy = 31.0 - 21.4
		local horiz = math.sqrt(dx * dx + dz * dz)
		local segLen = math.sqrt(horiz * horiz + dy * dy)
		local yawDeg = -deg + 180
		local pitchDeg = math.deg(atan2(dy, horiz))
		p[#p + 1] = blk(segLen, 1.2, 1.5, mx, 26.2, mz, "gold", { 0, yawDeg, pitchDeg })
	end

	-- Sky-glass oculus lens and hanging armillary sun orb
	p[#p + 1] = cyl(0.5, 19, 0, 31.2, 0, "glass", nil, false, 0.44)
	p[#p + 1] = ball(4.4, 0, 27.5, 0, "lantern", false)
	p[#p + 1] = cyl(0.7, 7.8, 0, 27.5, 0, "gold", { 28, 0, 90 }, false)

	-- 4 diagonal outer alcove balustrades and warm corner lantern globes
	local alcoves = {
		{ -18, -18, -45 },
		{ 18, -18, 45 },
		{ -18, 18, 45 },
		{ 18, 18, -45 },
	}
	for _, al in ipairs(alcoves) do
		p[#p + 1] = top(2.0, 2.6, 12.5, al[1], 2.6, al[2], "slate", { 0, al[3], 0 })
		p[#p + 1] = ball(2.6, al[1] * 1.06, 3.9, al[2] * 1.06, "lantern", false)
	end

	-- Twin elevated observatory corner decks (NW and SE) with brass soffit trims
	p[#p + 1] = top(8.5, 1.6, 8.5, -18.5, 10, -18.5, "slate")
	p[#p + 1] = blk(8.9, 0.5, 8.9, -18.5, 8.2, -18.5, "gold", nil, false)
	p[#p + 1] = top(8.5, 1.6, 8.5, 18.5, 10, 18.5, "slate")
	p[#p + 1] = blk(8.9, 0.5, 8.9, 18.5, 8.2, 18.5, "gold", nil, false)

	-- 4 grapple anchors around the open upper rotunda
	anc(p, a, -15, 16, -15)
	anc(p, a, 15, 16, 15)
	anc(p, a, -15, 16, 15)
	anc(p, a, 15, 16, -15)

	blocks[#blocks + 1] = {
		id = "t5_c03",
		tier = 5,
		style = "astrolabe",
		role = "center",
		name = "Astral Meridian Rotunda",
		parts = p,
		sockets = {
			{ -18.5, 10.2, -18.5 },
			{ 18.5, 10.2, 18.5 },
			{ 10, 0.2, -15 },
		},
		anchors = a,
		pads = {
			{ p = { -12, 0, -14 }, to = { -18.5, 10, -18.5 }, T = 0.72 },
			{ p = { 12, 0, 14 }, to = { 18.5, 10, 18.5 }, T = 0.72 },
		},
		landing = { 0, 1.0, 27 },
	}
end

-- =========================================================================
-- t5_c04 (role="any"): Helios Gate Terrace
-- Twin monumental E/W solar gatehouses joined by a soaring north crown
-- bridge deck (soffit Y=17), glass sails, brazier plinths, & inner grapples.
-- =========================================================================
do
	local p, a = {}, {}
	addBase48(p, "sand", "slate")

	-- Court axis runners and center sun medallion
	p[#p + 1] = blk(16, 0.08, 16, 0, 0.04, 0, "dark", nil, false)
	p[#p + 1] = blk(1.4, 0.08, 56, 0, 0.06, 0, "gold", nil, false)
	p[#p + 1] = blk(56, 0.08, 1.4, 0, 0.06, 0, "gold", nil, false)
	p[#p + 1] = cyl(0.08, 4.4, 0, 0.08, 0, "lantern", nil, false)

	-- 4 monumental Helios Gate piers framing wide E/W lanes
	local piers = { { -18, -14 }, { -18, 14 }, { 18, -14 }, { 18, 14 } }
	for _, pr in ipairs(piers) do
		local sx, sz = pr[1], pr[2]
		p[#p + 1] = top(6.0, 3.0, 6.0, sx, 3, sz, "dark")
		p[#p + 1] = top(4.6, 13.5, 4.6, sx, 16.5, sz, "sand")
		p[#p + 1] = top(6.2, 1.5, 6.2, sx, 18.0, sz, "gold")
	end

	-- E and W gatehouse roof lintel decks (soffit Y=17.0, unobstructed!)
	for _, sx in ipairs({ -18, 18 }) do
		p[#p + 1] = top(5.6, 2.0, 34, sx, 19.0, 0, "slate")
		p[#p + 1] = blk(6.2, 0.7, 32, sx, 16.8, 0, "gold", nil, false)
		p[#p + 1] = blk(1.2, 0.4, 22, sx, 19.1, 0, "lantern", nil, false)
		p[#p + 1] = blk(0.7, 8.0, 18, sx + (sx > 0 and 3.4 or -3.4), 22.8, 0, "glass", nil, false, 0.40)
		p[#p + 1] = ball(2.8, sx, 20.6, -14, "lantern", false)
		p[#p + 1] = ball(2.8, sx, 20.6, 14, "lantern", false)
	end

	-- North connecting high crown terrace bridge between gatehouses
	p[#p + 1] = top(36, 1.8, 6.0, 0, 19.0, -14, "gold")

	-- 4 outer corner lantern plinths
	local corners = { { -26, -26 }, { 26, -26 }, { -26, 26 }, { 26, 26 } }
	for _, c in ipairs(corners) do
		p[#p + 1] = top(5.2, 2.6, 5.2, c[1], 2.6, c[2], "slate")
		p[#p + 1] = ball(2.8, c[1], 4.0, c[2], "lantern", false)
	end

	-- 3 aerial grapple anchors
	anc(p, a, 0, 14.5, -6)
	anc(p, a, -11, 13.5, 6)
	anc(p, a, 11, 13.5, 6)

	blocks[#blocks + 1] = {
		id = "t5_c04",
		tier = 5,
		style = "astrolabe",
		role = "any",
		name = "Helios Gate Terrace",
		parts = p,
		sockets = {
			{ 0, 19.2, -14 },
			{ 18, 19.2, 4 },
			{ 0, 0.2, 13 },
		},
		anchors = a,
		pads = {
			{ p = { -11, 0, -21 }, to = { -18, 19, -12 }, T = 0.80 },
			{ p = { 11, 0, 21 }, to = { 18, 19, 12 }, T = 0.80 },
		},
		landing = { 0, 1.0, 27 },
	}
end

-- =========================================================================
-- t5_c05 (role="any"): Polar Sextant Court
-- Giant calibrated brass sextant arc arching diagonally SW<->NE between
-- twin raised sighting piers over sunken glowing sky-glass star mirrors.
-- =========================================================================
do
	local p, a = {}, {}

	-- Solid cross-walkways and keel sub-floor
	p[#p + 1] = top(18, 4, 68, 0, 0, 0, "slate")
	p[#p + 1] = top(68, 4, 18, 0, 0, 0, "slate")
	p[#p + 1] = top(56, 2, 56, 0, -4, 0, "dark")

	-- Solid NE and SW masonry quadrant terraces
	p[#p + 1] = top(24, 4, 24, 20, 0, -20, "sand")
	p[#p + 1] = top(24, 4, 24, -20, 0, 20, "sand")

	-- Sunken sky-glass star mirror pools in NW and SE quadrants
	local pools = { { -20, -20 }, { 20, 20 } }
	for _, pl in ipairs(pools) do
		p[#p + 1] = blk(18, 0.5, 18, pl[1], -3.2, pl[2], "lantern", nil, false)
		p[#p + 1] = top(22, 0.4, 22, pl[1], -0.4, pl[2], "glass", nil, false, 0.38)
	end
	-- Outer pool gold rim curbs
	p[#p + 1] = top(22, 0.6, 1.4, -20, 0.6, -31.5, "gold")
	p[#p + 1] = top(1.4, 0.6, 22, -31.5, 0.6, -20, "gold")
	p[#p + 1] = top(22, 0.6, 1.4, 20, 0.6, 31.5, "gold")
	p[#p + 1] = top(1.4, 0.6, 22, 31.5, 0.6, 20, "gold")

	-- Gold center guide strips along cross-walks
	p[#p + 1] = blk(1.0, 0.08, 58, 0, 0.04, 0, "gold", nil, false)
	p[#p + 1] = blk(58, 0.08, 1.0, 0, 0.04, 0, "gold", nil, false)

	-- Twin sighting piers supporting the grand sextant arc
	p[#p + 1] = top(12, 10, 12, 21, 10, -21, "dark")
	p[#p + 1] = blk(12.6, 1.0, 12.6, 21, 9.2, -21, "gold", nil, false)
	p[#p + 1] = top(12, 10, 12, -21, 10, 21, "dark")
	p[#p + 1] = blk(12.6, 1.0, 12.6, -21, 9.2, 21, "gold", nil, false)

	-- Calibrated golden sextant arc arching SW(-20.4, 10, 20.4) -> NE(20.4, 10, -20.4)
	addDiagArch(p, 0, 2, 0, 30.0, 30.0, 45, 16, 164, 9, 1.8, 2.2, "gold")

	-- 5 radial brass degree tick notches around the upper sextant arc
	for _, deg in ipairs({ 45, 68, 90, 112, 135 }) do
		local tm = math.rad(deg)
		local rTick = 32.0
		local px = rTick * math.cos(tm) * math.cos(math.rad(45))
		local pz = -rTick * math.cos(tm) * math.sin(math.rad(45))
		local py = 2 + rTick * math.sin(tm)
		p[#p + 1] = blk(2.8, 0.9, 1.0, px, py, pz, "gold", { 0, 45, deg }, false)
	end

	-- Diagonal brass sighting vane & zenith sky-glass prism flanks
	p[#p + 1] = blk(1.0, 14, 1.0, -14, 17, 14, "gold", { 0, 45, -32 }, false)
	p[#p + 1] = ball(2.8, -10.5, 22.8, 10.5, "lantern", false)
	p[#p + 1] = blk(0.6, 5.5, 5.5, 0, 35.0, 0, "glass", { 0, 45, 0 }, false, 0.36)
	p[#p + 1] = ball(2.6, 0, 35.0, 0, "lantern", false)

	-- Corner obelisk beacons framing the NW and SE mirror pools
	for _, ob in ipairs({ { -29, -29 }, { 29, 29 } }) do
		p[#p + 1] = top(4.2, 11, 4.2, ob[1], 11, ob[2], "slate")
		p[#p + 1] = ball(2.8, ob[1], 12.6, ob[2], "lantern", false)
	end

	-- 3 grapple anchors
	anc(p, a, 0, 21, 0)
	anc(p, a, 12, 15, -12)
	anc(p, a, -12, 15, 12)

	blocks[#blocks + 1] = {
		id = "t5_c05",
		tier = 5,
		style = "astrolabe",
		role = "any",
		name = "Polar Sextant Court",
		parts = p,
		sockets = {
			{ 18.0, 10.2, -18.0 },
			{ -18.0, 10.2, 18.0 },
			{ 0, 0.2, -14 },
		},
		anchors = a,
		pads = {
			{ p = { -18, 0, 11 }, to = { -18, 10, 18 }, T = 0.72 },
			{ p = { 18, 0, -11 }, to = { 18, 10, -18 }, T = 0.72 },
		},
		landing = { 0, 1.0, 27 },
	}
end

-- =========================================================================
-- t5_c06 (role="any"): Golden Wing Overlook
-- Dramatic asymmetric NW bastion sprouting twin swept gilded-and-glass
-- solar wings above a cantilevered overlook deck and stepped SE gallery.
-- =========================================================================
do
	local p, a = {}, {}
	addBase48(p, "sand", "slate")

	-- Rotated diamond sun medallion centerpiece
	p[#p + 1] = blk(18, 0.08, 18, 0, 0.04, 0, "dark", { 0, 45, 0 }, false)
	p[#p + 1] = blk(12, 0.08, 12, 0, 0.06, 0, "gold", { 0, 45, 0 }, false)
	p[#p + 1] = cyl(0.08, 3.6, 0, 0.08, 0, "lantern", nil, false)
	p[#p + 1] = blk(48, 0.06, 1.0, 0, 0.03, 0, "gold", nil, false)

	-- NW bastion plinth, support legs, elevated overlook deck, and prow beak
	p[#p + 1] = top(16, 4, 16, -20, 4, -20, "dark")
	p[#p + 1] = top(4.2, 7.2, 4.2, -24, 11.2, -16, "slate")
	p[#p + 1] = top(4.2, 7.2, 4.2, -16, 11.2, -24, "slate")
	p[#p + 1] = top(14, 1.8, 14, -20, 12, -20, "gold")
	p[#p + 1] = top(6.0, 1.4, 11.5, -12, 12, -12, "slate", { 0, 45, 0 })
	p[#p + 1] = top(4.0, 2.2, 4.0, -25, 14.2, -25, "dark")
	p[#p + 1] = ball(3.0, -25, 15.8, -25, "lantern", false)

	-- Swept North golden wing (4 stepped pinion ribs + 3 glass feather vanes)
	local nRibs = {
		{ -14, 18.5, -24, 18, 22 },
		{ -11, 22.0, -23.5, 21, 28 },
		{ -8, 25.5, -23, 22, 34 },
		{ -5, 28.5, -22.5, 19, 41 },
	}
	for _, rb in ipairs(nRibs) do
		p[#p + 1] = blk(rb[4], 1.4, 1.6, rb[1], rb[2], rb[3], "gold", { 0, 0, rb[5] })
	end
	p[#p + 1] = blk(14, 2.8, 0.5, -12.5, 20.2, -23.8, "glass", { 0, 0, 25 }, false, 0.36)
	p[#p + 1] = blk(15, 2.8, 0.5, -9.5, 23.8, -23.3, "glass", { 0, 0, 31 }, false, 0.36)
	p[#p + 1] = blk(14, 2.6, 0.5, -6.5, 27.0, -22.8, "glass", { 0, 0, 38 }, false, 0.36)

	-- Swept West golden wing (mirrored across NW axis)
	local wRibs = {
		{ -24, 18.5, -14, 18, -22 },
		{ -23.5, 22.0, -11, 21, -28 },
		{ -23, 25.5, -8, 22, -34 },
		{ -22.5, 28.5, -5, 19, -41 },
	}
	for _, rb in ipairs(wRibs) do
		p[#p + 1] = blk(1.6, 1.4, rb[4], rb[1], rb[2], rb[3], "gold", { rb[5], 0, 0 })
	end
	p[#p + 1] = blk(0.5, 2.8, 14, -23.8, 20.2, -12.5, "glass", { -25, 0, 0 }, false, 0.36)
	p[#p + 1] = blk(0.5, 2.8, 15, -23.3, 23.8, -9.5, "glass", { -31, 0, 0 }, false, 0.36)
	p[#p + 1] = blk(0.5, 2.6, 14, -22.8, 27.0, -6.5, "glass", { -38, 0, 0 }, false, 0.36)

	-- Wing root amber solar heart cores
	p[#p + 1] = ball(2.8, -19.5, 17.5, -23.2, "lantern", false)
	p[#p + 1] = ball(2.8, -23.2, 17.5, -19.5, "lantern", false)

	-- SE counter-balance stepped gallery terrace
	p[#p + 1] = top(16, 3, 16, 19, 3, 19, "slate")
	p[#p + 1] = top(10, 3, 10, 19, 6, 19, "sand")
	p[#p + 1] = top(4.2, 8, 4.2, 25, 11, 25, "dark")
	p[#p + 1] = ball(2.8, 25, 12.6, 25, "lantern", false)

	-- NE & SW accent lantern piers
	for _, pr in ipairs({ { 24, -24 }, { -24, 24 } }) do
		p[#p + 1] = top(4.6, 5.5, 4.6, pr[1], 5.5, pr[2], "dark")
		p[#p + 1] = top(5.4, 0.9, 5.4, pr[1], 6.4, pr[2], "gold")
		p[#p + 1] = ball(2.6, pr[1], 7.8, pr[2], "lantern", false)
	end

	-- 3 aerial grapple anchors
	anc(p, a, -8, 17, -8)
	anc(p, a, 8, 14, 8)
	anc(p, a, -18, 16, 4)

	blocks[#blocks + 1] = {
		id = "t5_c06",
		tier = 5,
		style = "astrolabe",
		role = "any",
		name = "Golden Wing Overlook",
		parts = p,
		sockets = {
			{ -19, 12.2, -19 },
			{ 19, 6.2, 19 },
			{ 0, 0.2, 15 },
		},
		anchors = a,
		pads = {
			{ p = { -11, 0, -21 }, to = { -20, 12, -20 }, T = 0.76 },
			{ p = { 8, 0, 19 }, to = { 19, 6, 19 }, T = 0.65 },
		},
		landing = { 0, 1.0, 27 },
	}
end

-- =========================================================================
-- t5_c07 (role="any"): Zenith Dial Pavilion
-- Open-bay octagonal sundial pavilion with 12 inlaid brass hour ticks,
-- floating oculus halo ring, piercing golden gnomon needle, & SE dial deck.
-- =========================================================================
do
	local p, a = {}, {}
	addBase48(p, "sand", "slate")

	-- Giant inlaid 12-hour sundial clockface (non-colliding)
	p[#p + 1] = cyl(0.08, 32, 0, 0.04, 0, "dark", nil, false)
	for i = 0, 11 do
		local deg = i * 30
		local th = math.rad(deg)
		p[#p + 1] = blk(3.0, 0.08, 0.7, 14.0 * math.cos(th), 0.08, 14.0 * math.sin(th), "gold", { 0, -deg, 0 }, false)
	end

	-- 4 soaring diagonal pavilion columns with gilded collars & crown lanterns
	local cols = { { -21, -21 }, { 21, -21 }, { -21, 21 }, { 21, 21 } }
	for _, c in ipairs(cols) do
		local sx, sz = c[1], c[2]
		p[#p + 1] = cyl(21, 3.8, sx, 10.5, sz, "slate")
		p[#p + 1] = cyl(1.4, 5.2, sx, 0.7, sz, "gold")
		p[#p + 1] = ball(2.8, sx, 22.8, sz, "lantern", false)
		local yaw = (sx * sz > 0) and -45 or 45
		p[#p + 1] = blk(14.5, 1.2, 1.4, sx * 0.74, 21.9, sz * 0.74, "gold", { 0, yaw, (sx > 0) and -10 or 10 })
	end

	-- Floating horizontal zenith oculus halo ring
	addTiltedRing(p, 0, 23, 0, 15.5, 0, 8, 1.6, 2.0, "gold")

	-- Monumental diagonal golden gnomon needle piercing up through the oculus
	p[#p + 1] = top(7.0, 4.0, 7.0, -18, 4, -18, "dark")
	p[#p + 1] = blk(36, 1.4, 1.4, -7, 18, -7, "gold", { 0, -45, 44.7 })
	p[#p + 1] = ball(3.6, 5.2, 33.8, 5.2, "lantern", false)

	-- Elevated SE crescent dial balcony framed inside SE column
	p[#p + 1] = top(9.0, 1.6, 9.0, 15.5, 11, 15.5, "slate")
	p[#p + 1] = blk(9.4, 0.5, 9.4, 15.5, 9.2, 15.5, "gold", nil, false)

	-- 3 aerial grapple anchors
	anc(p, a, 10, 14.5, 10)
	anc(p, a, -12, 15, 12)
	anc(p, a, 12, 15, -12)

	blocks[#blocks + 1] = {
		id = "t5_c07",
		tier = 5,
		style = "astrolabe",
		role = "any",
		name = "Zenith Dial Pavilion",
		parts = p,
		sockets = {
			{ 15.5, 11.2, 15.5 },
			{ 16, 0.2, -16 },
			{ -16, 0.2, 16 },
		},
		anchors = a,
		pads = {
			{ p = { 8, 0, 19 }, to = { 15.5, 11, 15.5 }, T = 0.72 },
		},
		landing = { 0, 1.0, 27 },
	}
end

-- =========================================================================
-- t5_c08 (role="any"): Crown Beacon Deck
-- Four corner beacon towers joined high by dual N/S crown sky-bridges
-- (soffit Y=15.6) framing a sunken glowing star-core crossed at Y=0.
-- =========================================================================
do
	local p, a = {}, {}

	-- Segmented solid base leaving central 12x12 star-core skylight cutout
	p[#p + 1] = top(48, 4, 18, 0, 0, -15, "slate")
	p[#p + 1] = top(48, 4, 18, 0, 0, 15, "slate")
	p[#p + 1] = top(18, 4, 12, -15, 0, 0, "slate")
	p[#p + 1] = top(18, 4, 12, 15, 0, 0, "slate")
	p[#p + 1] = top(16, 4, 10, 0, 0, -29, "sand")
	p[#p + 1] = top(16, 4, 10, 0, 0, 29, "sand")
	p[#p + 1] = top(10, 4, 16, 29, 0, 0, "sand")
	p[#p + 1] = top(10, 4, 16, -29, 0, 0, "sand")

	-- Shallow glowing star-core skylight crossed by flush gold-slate spans
	p[#p + 1] = top(20, 2, 20, 0, -1.8, 0, "dark")
	p[#p + 1] = blk(10, 0.4, 10, 0, -1.5, 0, "lantern", nil, false)
	p[#p + 1] = top(12, 0.4, 12, 0, -0.2, 0, "glass", nil, false, 0.38)
	p[#p + 1] = top(3.8, 2.0, 12, 0, 0, 0, "gold")
	p[#p + 1] = top(12, 2.0, 3.8, 0, 0, 0, "gold")

	-- Subtle deck trim runners
	p[#p + 1] = blk(1.0, 0.08, 20, 0, 0.04, -17, "gold", nil, false)
	p[#p + 1] = blk(1.0, 0.08, 20, 0, 0.04, 17, "gold", nil, false)

	-- 4 monumental corner beacon towers
	local towers = { { -21, -21 }, { 21, -21 }, { -21, 21 }, { 21, 21 } }
	for _, tw in ipairs(towers) do
		local sx, sz = tw[1], tw[2]
		p[#p + 1] = top(8.0, 10.6, 8.0, sx, 10.6, sz, "dark")
		p[#p + 1] = blk(9.2, 1.2, 9.2, sx, 6.0, sz, "gold")
		p[#p + 1] = top(10.5, 1.4, 10.5, sx, 12.0, sz, "sand")
		local spX = sx + (sx > 0 and 3.5 or -3.5)
		local spZ = sz + (sz > 0 and 3.5 or -3.5)
		p[#p + 1] = top(1.6, 7.0, 1.6, spX, 19.0, spZ, "gold")
		p[#p + 1] = ball(3.2, spX, 20.6, spZ, "lantern", false)
	end

	-- Dual high N/S crown sky-bridges (soffit Y=15.6 > 14, top=17.0)
	for _, sz in ipairs({ -21, 21 }) do
		p[#p + 1] = top(44, 1.4, 5.2, 0, 17.0, sz, "gold")
		p[#p + 1] = top(1.8, 3.6, 1.8, -18, 15.6, sz, "slate")
		p[#p + 1] = top(1.8, 3.6, 1.8, 18, 15.6, sz, "slate")
		p[#p + 1] = blk(5.5, 4.2, 0.5, -5.5, 19.2, sz, "glass", { 0, 0, 16 }, false, 0.40)
		p[#p + 1] = blk(5.5, 4.2, 0.5, 5.5, 19.2, sz, "glass", { 0, 0, -16 }, false, 0.40)
	end

	-- 3 aerial grapple anchors
	anc(p, a, 0, 14.5, 0)
	anc(p, a, -14, 15, -14)
	anc(p, a, 14, 15, 14)

	blocks[#blocks + 1] = {
		id = "t5_c08",
		tier = 5,
		style = "astrolabe",
		role = "any",
		name = "Crown Beacon Deck",
		parts = p,
		sockets = {
			{ 0, 17.2, -21 },
			{ 23.0, 12.2, 18.0 },
			{ -12, 0.2, 12 },
		},
		anchors = a,
		pads = {
			{ p = { -12, 0, -14 }, to = { -21, 12, -18 }, T = 0.72 },
			{ p = { 12, 0, 14 }, to = { 21, 12, 18 }, T = 0.72 },
		},
		landing = { 0, 1.0, 27 },
	}
end

-- =========================================================================
-- t5_c09 (role="any"): Refracted Glass Vault
-- Four angled gold buttress ribs vault sky-glass prism sails above glowing
-- diagonal light trenches, a suspended prism heart, & twin floating decks.
-- =========================================================================
do
	local p, a = {}, {}
	addBase48(p, "dark", "slate")

	-- Crossing glowing amber trenches beneath narrow sky-glass covers
	p[#p + 1] = blk(1.2, 0.08, 36, 0, 0.04, 0, "lantern", { 0, 45, 0 }, false)
	p[#p + 1] = blk(1.2, 0.08, 36, 0, 0.04, 0, "lantern", { 0, -45, 0 }, false)
	p[#p + 1] = blk(2.2, 0.08, 38, 0, 0.08, 0, "glass", { 0, 45, 0 }, false, 0.44)
	p[#p + 1] = blk(2.2, 0.08, 38, 0, 0.08, 0, "glass", { 0, -45, 0 }, false, 0.44)
	p[#p + 1] = cyl(0.10, 11, 0, 0.05, 0, "gold", nil, false)
	p[#p + 1] = cyl(0.14, 6.2, 0, 0.07, 0, "lantern", nil, false)

	-- 4 angled vault buttress ribs + sky-glass vault sails + inner amber cores
	local corners = {
		{ -1, -1, -45 },
		{ 1, -1, 45 },
		{ -1, 1, 45 },
		{ 1, 1, -45 },
	}
	for _, c in ipairs(corners) do
		local sx, sz, yaw = c[1], c[2], c[3]
		local pitch = (sx < 0) and 56 or -56
		p[#p + 1] = top(7.0, 3.5, 7.0, sx * 25, 3.5, sz * 25, "slate")
		p[#p + 1] = blk(30.5, 2.4, 2.8, sx * 17.5, 14.9, sz * 17.5, "gold", { 0, yaw, pitch })
		p[#p + 1] = blk(20, 0.7, 9.6, sx * 16.5, 16.0, sz * 16.5, "glass", { 0, yaw, pitch }, false, 0.36)
		p[#p + 1] = ball(2.8, sx * 13, 23.0, sz * 13, "lantern", false)
	end

	-- Central suspended refracted crystal prism cluster
	p[#p + 1] = blk(4.5, 11, 4.5, 0, 29, 0, "glass", { 22, 45, 18 }, false, 0.32)
	p[#p + 1] = blk(4.5, 11, 4.5, 0, 29, 0, "glass", { -22, -45, -18 }, false, 0.32)
	p[#p + 1] = ball(4.0, 0, 29, 0, "lantern", false)
	p[#p + 1] = cyl(0.8, 9.6, 0, 29, 0, "gold", { 18, 0, 90 }, false)

	-- Twin elevated vault decks (NE and SW)
	for _, d in ipairs({ { 16, -16 }, { -16, 16 } }) do
		p[#p + 1] = top(10, 1.6, 10, d[1], 11, d[2], "slate")
		p[#p + 1] = blk(10.6, 0.5, 10.6, d[1], 9.15, d[2], "gold", nil, false)
		p[#p + 1] = cyl(0.8, 4.0, d[1], 8.6, d[2], "lantern", nil, false)
	end

	-- Outer decorative glass prism fins flanking W and E edges
	p[#p + 1] = blk(0.7, 10, 4.6, -27, 6.5, 19, "glass", { 0, 18, 12 }, false, 0.40)
	p[#p + 1] = blk(0.7, 10, 4.6, 27, 6.5, -19, "glass", { 0, 18, -12 }, false, 0.40)
	p[#p + 1] = blk(0.7, 10, 4.6, -27, 6.5, -19, "glass", { 0, -18, 12 }, false, 0.40)
	p[#p + 1] = blk(0.7, 10, 4.6, 27, 6.5, 19, "glass", { 0, -18, -12 }, false, 0.40)

	-- 4 aerial grapple anchors
	anc(p, a, 0, 17.5, 0)
	anc(p, a, 10, 14.5, -10)
	anc(p, a, -10, 14.5, 10)
	anc(p, a, 16, 16.5, 16)

	blocks[#blocks + 1] = {
		id = "t5_c09",
		tier = 5,
		style = "astrolabe",
		role = "any",
		name = "Refracted Glass Vault",
		parts = p,
		sockets = {
			{ 16, 11.2, -16 },
			{ -16, 11.2, 16 },
			{ 18, 0.2, 10 },
		},
		anchors = a,
		pads = {
			{ p = { 8, 0, -21 }, to = { 16, 11, -16 }, T = 0.72 },
			{ p = { -8, 0, 21 }, to = { -16, 11, 16 }, T = 0.72 },
		},
		landing = { 0, 1.0, 27 },
	}
end

-- =========================================================================
-- t5_c10 (role="any"): Solar Wind Bridge
-- Cross-viaduct over sunken glowing wind-chasms, twin towering sky-glass
-- solar sails on NW/SE bastions, and an upper W-E sky-bridge at Y=13.
-- =========================================================================
do
	local p, a = {}, {}

	-- Solid main cross-viaducts and deep abyss floor
	p[#p + 1] = top(18, 4, 68, 0, 0, 0, "slate")
	p[#p + 1] = top(68, 4, 18, 0, 0, 0, "slate")
	p[#p + 1] = top(58, 2, 58, 0, -4, 0, "dark")

	-- Solid NW & SE bastion terraces supporting the wind sails
	p[#p + 1] = top(22, 4, 22, -20, 0, -20, "sand")
	p[#p + 1] = top(22, 4, 22, 20, 0, 20, "sand")

	-- NE & SW sunken glowing amber-and-glass solar wind chasms
	for _, ch in ipairs({ { 20, -20 }, { -20, 20 } }) do
		p[#p + 1] = blk(16, 0.5, 16, ch[1], -3.5, ch[2], "lantern", nil, false)
		p[#p + 1] = top(22, 0.4, 22, ch[1], -0.8, ch[2], "glass", nil, false, 0.42)
	end

	-- Gilded edge curbs flanking the sunken wind chasms
	p[#p + 1] = top(0.9, 0.5, 18, 9.0, 0.5, -19, "gold")
	p[#p + 1] = top(18, 0.5, 0.9, 19, 0.5, -9.0, "gold")
	p[#p + 1] = top(0.9, 0.5, 18, -9.0, 0.5, 19, "gold")
	p[#p + 1] = top(18, 0.5, 0.9, -19, 0.5, 9.0, "gold")

	-- Inlaid golden deck runners
	p[#p + 1] = blk(1.4, 0.08, 56, 0, 0.04, 0, "gold", nil, false)
	p[#p + 1] = blk(56, 0.08, 1.4, 0, 0.04, 0, "gold", nil, false)

	-- Twin colossal solar galleon wind-sails (NW and SE bastions)
	for _, sl in ipairs({ { -24, -24, 1 }, { 24, 24, -1 } }) do
		local sx, sz, sgn = sl[1], sl[2], sl[3]
		p[#p + 1] = top(8.0, 3.0, 8.0, sx, 3, sz, "dark")
		p[#p + 1] = blk(1.8, 30, 1.8, sx, 17.5, sz, "gold", { sgn * 8, 0, -sgn * 8 })
		p[#p + 1] = blk(16, 1.1, 1.1, sx + sgn * 0.5, 21, sz + sgn * 0.5, "gold", { 0, 45, 0 })
		p[#p + 1] = blk(13, 1.0, 1.0, sx - sgn * 0.9, 11, sz - sgn * 0.9, "gold", { 0, 45, 0 })
		p[#p + 1] = blk(0.5, 15, 14, sx + sgn * 0.8, 16.5, sz + sgn * 0.8, "glass", { 0, -45, -11 * sgn }, false, 0.35)
		p[#p + 1] = ball(3.0, sx + sgn * 2.1, 32.8, sz + sgn * 2.1, "lantern", false)
	end

	-- Upper W-E Solar Wind Sky-Bridge (z=-13, deck top=13.0, clear of N port)
	p[#p + 1] = top(10, 1.6, 9, -18, 13, -13, "sand")
	p[#p + 1] = top(3.0, 11.4, 3.0, -18, 11.4, -13, "slate")
	p[#p + 1] = top(10, 1.6, 9, 18, 13, -13, "sand")
	p[#p + 1] = top(3.0, 15.4, 3.0, 18, 11.4, -13, "slate")
	p[#p + 1] = top(26, 1.2, 4.6, 0, 13, -13, "gold")
	p[#p + 1] = blk(24, 1.8, 0.3, 0, 13.9, -15.2, "glass", nil, false, 0.44)
	p[#p + 1] = blk(24, 1.8, 0.3, 0, 13.9, -10.8, "glass", nil, false, 0.44)
	p[#p + 1] = blk(6.8, 1.0, 1.2, -11.5, 10.2, -13, "gold", { 0, 0, 32 })
	p[#p + 1] = blk(6.8, 1.0, 1.2, 11.5, 10.2, -13, "gold", { 0, 0, -32 })
	p[#p + 1] = ball(2.0, -6, 14.6, -15.1, "lantern", false)
	p[#p + 1] = ball(2.0, 6, 14.6, -15.1, "lantern", false)

	-- Outer chasm brass bollards & south bridge approach bollards
	p[#p + 1] = top(2.2, 2.2, 2.2, -29, 2.2, 29, "gold")
	p[#p + 1] = top(2.2, 2.2, 2.2, 29, 2.2, -29, "gold")
	p[#p + 1] = top(1.8, 2.4, 1.8, -8.5, 2.4, 22, "dark")
	p[#p + 1] = top(1.8, 2.4, 1.8, 8.5, 2.4, 22, "dark")

	-- 3 aerial grapple anchors
	anc(p, a, 0, 18.5, -5)
	anc(p, a, -13, 16.5, 13)
	anc(p, a, 13, 16.5, -13)

	blocks[#blocks + 1] = {
		id = "t5_c10",
		tier = 5,
		style = "astrolabe",
		role = "any",
		name = "Solar Wind Bridge",
		parts = p,
		sockets = {
			{ 0, 13.2, -13 },
			{ 18, 13.2, -13 },
			{ 15, 0.2, 15 },
		},
		anchors = a,
		pads = {
			{ p = { -12, 0, -20 }, to = { -18, 13, -13 }, T = 0.72 },
			{ p = { 22, 0, -4 }, to = { 18, 13, -13 }, T = 0.72 },
		},
		landing = { 0, 1.0, 27 },
	}
end

return blocks
