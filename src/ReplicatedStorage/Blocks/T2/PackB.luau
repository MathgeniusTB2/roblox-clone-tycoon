-- Tier 2 ("aqueduct" / Azure Aqueducts) modular parkour block presets — Pack B (t2_b01..t2_b09)
-- Movement theme: Dasher (horizontal Dash + double-jump; 14-20 stud spans with safe bot paths)
-- Local frame: X,Z in [-34,+34], Y=0 exact walkable port surface, Y in [-6,+38]

local function B(sx, sy, sz, x, y, z, m, rx, ry, rz, c, tr)
	local t = { sz = { sx, sy, sz }, p = { x, y, z }, m = m }
	if rx and (rx ~= 0 or (ry and ry ~= 0) or (rz and rz ~= 0)) then
		t.r = { rx, ry or 0, rz or 0 }
	end
	if c == false then
		t.c = false
	end
	if tr and tr ~= 0 then
		t.tr = tr
	end
	return t
end

local function S(shape, sx, sy, sz, x, y, z, m, rx, ry, rz, c, tr)
	local t = B(sx, sy, sz, x, y, z, m, rx, ry, rz, c, tr)
	if shape and shape ~= "Block" then
		t.s = shape
	end
	return t
end

local function CylV(h, d, x, y, z, m, c, tr)
	return S("Cyl", h, d, d, x, y, z, m, 0, 0, 90, c, tr)
end

local function CylZ(len, d, x, y, z, m, c, tr)
	return S("Cyl", len, d, d, x, y, z, m, 0, 90, 0, c, tr)
end

-- 3-part brass-capped slate lantern bollard grounded at topY
local function addBollard(parts, x, topY, z, h)
	h = h or 3.6
	parts[#parts + 1] = B(1.2, h, 1.2, x, topY + h * 0.5, z, "slate")
	parts[#parts + 1] = B(1.1, 1.2, 1.1, x, topY + h + 0.6, z, "lantern", 0, 0, 0, false)
	parts[#parts + 1] = B(1.8, 0.45, 1.8, x, topY + h + 1.425, z, "gold")
end

-- 2-part compact elevated lantern cap grounded at topY
local function addCapLantern(parts, x, topY, z)
	parts[#parts + 1] = B(1.0, 1.2, 1.0, x, topY + 0.6, z, "lantern", 0, 0, 0, false)
	parts[#parts + 1] = B(1.6, 0.4, 1.6, x, topY + 1.4, z, "gold")
end

-- 3-part Mediterranean cypress planter grounded at topY
local function addCypress(parts, x, topY, z, h)
	h = h or 6.2
	parts[#parts + 1] = B(2.8, 1.1, 2.8, x, topY + 0.55, z, "stone")
	parts[#parts + 1] = CylV(h, 2.0, x, topY + 1.1 + h * 0.5, z, "leaf", false)
	parts[#parts + 1] = S("Ball", 2.4, 2.4, 2.4, x, topY + 1.2 + h, z, "leaf", 0, 0, 0, false)
end

-- Four flat cardinal port aprons bridging outer edge +/-34 inward to +/-innerEdge (top Y=0)
local function addPortAprons(parts, depth, mat)
	mat = mat or "sand"
	local c = 34 - depth * 0.5
	parts[#parts + 1] = B(16, 4, depth, 0, -2, -c, mat)
	parts[#parts + 1] = B(16, 4, depth, 0, -2, c, mat)
	parts[#parts + 1] = B(depth, 4, 16, c, -2, 0, mat)
	parts[#parts + 1] = B(depth, 4, 16, -c, -2, 0, mat)
end

-- Four flat outer loop promenade beams spanning inner +/-20 to outer +/-28 (top Y=0)
local function addOuterLoop(parts, mat)
	mat = mat or "stone"
	parts[#parts + 1] = B(56, 4, 8, 0, -2, -24, mat)
	parts[#parts + 1] = B(56, 4, 8, 0, -2, 24, mat)
	parts[#parts + 1] = B(8, 4, 40, 24, -2, 0, mat)
	parts[#parts + 1] = B(8, 4, 40, -24, -2, 0, mat)
end

local function addBasin(parts, size, waterTop)
	waterTop = waterTop or -2.0
	parts[#parts + 1] = B(size, 1.5, size, 0, -5.25, 0, "dark")
	local wt = 2.0
	parts[#parts + 1] = B(size - 2, wt, size - 2, 0, waterTop - wt * 0.5, 0, "water", 0, 0, 0, false, 0.28)
end

local packs = {}

-- 1. Floodgate Junction: 4-way canal loop with raised central brass turbine hub
do
	local p = {}
	addBasin(p, 56, -1.9)
	addPortAprons(p, 12, "sand")
	-- Inner stone loop (outer +/-22, inner +/-14, top Y=0)
	p[#p + 1] = B(44, 4, 8, 0, -2, -18, "stone")
	p[#p + 1] = B(44, 4, 8, 0, -2, 18, "stone")
	p[#p + 1] = B(8, 4, 28, 18, -2, 0, "stone")
	p[#p + 1] = B(8, 4, 28, -18, -2, 0, "stone")
	-- Corner slate bastions + lanterns (outside ring corners)
	for _, sx in ipairs({ -1, 1 }) do
		for _, sz in ipairs({ -1, 1 }) do
			p[#p + 1] = B(8, 4, 8, sx * 26, -2, sz * 26, "slate")
			addBollard(p, sx * 26, 0, sz * 26, 3.6)
		end
	end
	-- Raised central brass turbine hub (top Y=5.5)
	p[#p + 1] = CylV(1.6, 15.0, 0, -1.6, 0, "gold")
	for i, ang in ipairs({ 0, 45, 90, 135 }) do
		p[#p + 1] = B(18.0, 1.2, 1.8, 0, -0.58 + i * 0.05, 0, "slate", 0, ang, 0)
	end
	p[#p + 1] = CylV(8.0, 6.4, 0, 0.3, 0, "dark")
	p[#p + 1] = CylV(0.7, 10.6, 0, 4.45, 0, "gold")
	p[#p + 1] = B(12, 1.0, 12, 0, 5.0, 0, "sand")
	p[#p + 1] = B(12.4, 0.3, 12.4, 0, 4.65, 0, "accent", 0, 0, 0, false)
	-- Four inner corner sluice posts + brass caps + inflow chutes
	for _, sx in ipairs({ -1, 1 }) do
		for _, sz in ipairs({ -1, 1 }) do
			p[#p + 1] = B(1.6, 5.5, 1.6, sx * 14.8, 2.75, sz * 14.8, "slate")
			p[#p + 1] = B(2.2, 0.5, 2.2, sx * 14.8, 5.75, sz * 14.8, "gold")
			local ang = (sx * sz < 0) and -45 or 45
			p[#p + 1] = B(2.8, 0.4, 6.0, sx * 15.5, -1.1, sz * 15.5, "water", 0, ang, 0, false, 0.32)
		end
	end
	-- Visual boost pad discs on N and S inner rims
	p[#p + 1] = B(3.2, 0.16, 3.2, 0, 0.08, -16, "accent", 0, 0, 0, false)
	p[#p + 1] = B(3.2, 0.16, 3.2, 0, 0.08, 16, "accent", 0, 0, 0, false)
	packs[#packs + 1] = {
		id = "t2_b01",
		tier = 2,
		style = "aqueduct",
		role = "any",
		name = "Floodgate Junction",
		parts = p,
		sockets = { { 0, 5.7, 0 }, { 18.5, 0.2, -18.5 }, { -18.5, 0.2, 18.5 } },
		landing = { 0, 1.0, -26 },
		pads = {
			{ p = { 0, 0.2, -16 }, to = { 0, 5.7, -3.2 }, T = 0.65 },
			{ p = { 0, 0.2, 16 }, to = { 0, 5.7, 3.2 }, T = 0.65 },
		},
	}
end

-- 2. Cascade Terraces: 3 descending water basins paired with climbing dash-ledges
do
	local p = {}
	addBasin(p, 58, -1.9)
	addPortAprons(p, 6, "sand")
	addOuterLoop(p, "stone")
	-- Terrace 1 (High, NW, top Y=9.0)
	p[#p + 1] = B(15, 13.5, 15, -10.5, 2.25, -10.5, "sand")
	p[#p + 1] = B(9, 0.25, 9, -7.8, 9.12, -7.8, "water", 0, 0, 0, false, 0.28)
	p[#p + 1] = B(10, 0.5, 0.8, -6.5, 9.25, -6.5, "gold", 0, 45, 0)
	-- Terrace 2 (Mid, Center, top Y=5.0)
	p[#p + 1] = B(16, 9.5, 16, 0, 0.25, 0, "stone")
	p[#p + 1] = B(10, 0.25, 10, 1.8, 5.12, 1.8, "water", 0, 0, 0, false, 0.28)
	p[#p + 1] = B(10, 0.5, 0.8, 5.0, 5.25, 5.0, "gold", 0, 45, 0)
	-- Terrace 3 (Low, SE, top Y=1.2)
	p[#p + 1] = B(15, 5.7, 15, 10.5, -1.65, 10.5, "sand")
	p[#p + 1] = B(9, 0.25, 9, 8.0, 1.32, 8.0, "water", 0, 0, 0, false, 0.28)
	p[#p + 1] = B(15.6, 0.45, 15.6, 10.5, 0.6, 10.5, "gold", 0, 0, 0, false)
	-- Diagonal cascading waterfall curtains
	p[#p + 1] = B(8.4, 4.2, 0.6, -3.5, 7.0, -3.5, "water", 0, 45, 0, false, 0.35)
	p[#p + 1] = B(8.4, 4.0, 0.6, 6.2, 3.1, 6.2, "water", 0, 45, 0, false, 0.35)
	-- Four climbing dash-ledges wrapping SW and NE sides
	p[#p + 1] = B(6.5, 1.2, 6.5, -15, 2.4, 12, "slate")
	p[#p + 1] = CylV(6.3, 2.4, -15, -1.35, 12, "dark")
	p[#p + 1] = B(6.5, 1.2, 6.5, -15, 5.6, 2, "slate")
	p[#p + 1] = CylV(9.5, 2.4, -15, 0.25, 2, "dark")
	p[#p + 1] = B(6.5, 1.2, 6.5, 14, 4.9, -13, "slate")
	p[#p + 1] = CylV(8.8, 2.4, 14, -0.1, -13, "dark")
	p[#p + 1] = B(6.5, 1.2, 6.5, 3, 8.4, -15, "slate")
	p[#p + 1] = CylV(12.3, 2.4, 3, 1.65, -15, "dark")
	-- Corner bollards & cypress rim accents
	for _, sx in ipairs({ -1, 1 }) do
		for _, sz in ipairs({ -1, 1 }) do
			addBollard(p, sx * 24, 0, sz * 24, 3.4)
		end
	end
	addCypress(p, -25.5, 0, -14, 6.0)
	addCypress(p, 25.5, 0, 14, 6.0)
	p[#p + 1] = B(3.0, 0.16, 3.0, -24, 0.08, 16, "accent", 0, 0, 0, false)
	p[#p + 1] = B(3.0, 0.16, 3.0, 24, 0.08, -16, "accent", 0, 0, 0, false)
	packs[#packs + 1] = {
		id = "t2_b02",
		tier = 2,
		style = "aqueduct",
		role = "any",
		name = "Cascade Terraces",
		parts = p,
		sockets = { { -15.2, 9.2, -15.2 }, { 14, 5.7, -13 }, { 15.5, 1.4, 15.5 } },
		landing = { 0, 1.0, 24 },
		pads = {
			{ p = { -24, 0.2, 16 }, to = { -15, 3.2, 12 }, T = 0.55 },
			{ p = { 24, 0.2, -16 }, to = { 14, 5.7, -13 }, T = 0.65 },
		},
	}
end

-- 3. Archway Overpass: high stone aqueduct bridge soaring +12 studs above ground crossings
do
	local p = {}
	addBasin(p, 60, -2.0)
	-- Ground crossing plaza (top Y=0, flat N/S/E/W)
	p[#p + 1] = B(16, 4, 68, 0, -2, 0, "sand")
	p[#p + 1] = B(26, 4, 16, 21, -2, 0, "sand")
	p[#p + 1] = B(26, 4, 16, -21, -2, 0, "sand")
	for _, sx in ipairs({ -1, 1 }) do
		for _, sz in ipairs({ -1, 1 }) do
			p[#p + 1] = B(12, 4, 12, sx * 14, -2, sz * 14, "stone")
		end
	end
	-- High East-West aqueduct overpass deck (top Y=12.0, X in [-22,22], clear of E/W ports)
	p[#p + 1] = B(17, 1.6, 9, -13.5, 11.2, 0, "sand")
	p[#p + 1] = B(17, 1.6, 9, 13.5, 11.2, 0, "sand")
	p[#p + 1] = B(10, 1.8, 12, 0, 11.1, 0, "stone")
	-- Split shallow aqueduct water troughs flowing along bridge top
	p[#p + 1] = B(15, 0.25, 2.2, -13.5, 12.12, 0, "water", 0, 0, 0, false, 0.25)
	p[#p + 1] = B(15, 0.25, 2.2, 13.5, 12.12, 0, "water", 0, 0, 0, false, 0.25)
	-- Low slate parapet curbs flanking bridge sides
	for _, sx in ipairs({ -1, 1 }) do
		for _, sz in ipairs({ -1, 1 }) do
			p[#p + 1] = B(16, 0.7, 0.8, sx * 13.5, 12.35, sz * 4.1, "slate")
		end
	end
	-- Grand piers outside E/W walking lane + high cross-lintel arch beams
	for _, sx in ipairs({ -1, 1 }) do
		for _, sz in ipairs({ -1, 1 }) do
			p[#p + 1] = B(3.0, 10.6, 3.0, sx * 11.5, 5.3, sz * 9.2, "slate")
			p[#p + 1] = S("Wedge", 2.8, 2.2, 3.0, sx * 11.5, 7.7, sz * 6.4, "stone", 180, (sz > 0) and 180 or 0, 0)
		end
		p[#p + 1] = B(3.2, 1.6, 21.4, sx * 11.5, 9.6, 0, "stone")
	end
	-- Longitudinal gold trim bands along bridge underside
	p[#p + 1] = B(44, 0.5, 0.6, 0, 10.5, -4.6, "gold", 0, 0, 0, false)
	p[#p + 1] = B(44, 0.5, 0.6, 0, 10.5, 4.6, "gold", 0, 0, 0, false)
	-- Twin NW & SE stepped dash ascents up to the +12 bridge
	p[#p + 1] = B(6.5, 1.4, 6.5, -18, 3.3, -15, "slate")
	p[#p + 1] = CylV(7.0, 2.4, -18, -0.9, -15, "dark")
	p[#p + 1] = B(6.5, 1.4, 6.5, -20, 7.3, -10.5, "slate")
	p[#p + 1] = CylV(11.0, 2.4, -20, 1.1, -10.5, "dark")
	p[#p + 1] = B(6.5, 1.4, 6.5, 18, 3.3, 15, "slate")
	p[#p + 1] = CylV(7.0, 2.4, 18, -0.9, 15, "dark")
	p[#p + 1] = B(6.5, 1.4, 6.5, 20, 7.3, 10.5, "slate")
	p[#p + 1] = CylV(11.0, 2.4, 20, 1.1, 10.5, "dark")
	-- Bridge keystone lanterns + ground terrace bollards + boost discs
	addCapLantern(p, 0, 12.0, -5.1)
	addCapLantern(p, 0, 12.0, 5.1)
	addBollard(p, 18.2, 0, -18.2, 3.8)
	addBollard(p, -18.2, 0, 18.2, 3.8)
	p[#p + 1] = B(3.0, 0.16, 3.0, -12, 0.08, -14, "accent", 0, 0, 0, false)
	p[#p + 1] = B(3.0, 0.16, 3.0, 14, 0.08, 18.5, "accent", 0, 0, 0, false)
	packs[#packs + 1] = {
		id = "t2_b03",
		tier = 2,
		style = "aqueduct",
		role = "any",
		name = "Archway Overpass",
		parts = p,
		sockets = { { 0, 12.2, 0 }, { -15.2, 0.2, 15.2 }, { 15.2, 0.2, -15.2 } },
		landing = { 0, 1.0, 26 },
		pads = {
			{ p = { -14, 0.2, -18.5 }, to = { -18, 4.2, -15 }, T = 0.48 },
			{ p = { 14, 0.2, 18.5 }, to = { 18, 4.2, 15 }, T = 0.48 },
			{ p = { -12, 0.2, -14 }, to = { -15, 12.2, 0 }, T = 0.72 },
		},
	}
end

-- 4. Cantilevered Weir: opposing overhanging sluice balconies with a bold 16-stud dash gap
do
	local p = {}
	addBasin(p, 58, -1.9)
	addPortAprons(p, 6, "sand")
	addOuterLoop(p, "stone")
	-- Central recovery weir stone pier (top Y=1.5)
	p[#p + 1] = B(7.5, 6.0, 7.5, 0, -1.5, 0, "stone")
	p[#p + 1] = B(9.2, 0.4, 9.2, 0, -1.8, 0, "water", 0, 0, 0, false, 0.42)
	-- West Cantilever Balcony (top Y=8.0, X[-21..-8], Z[-6..6])
	p[#p + 1] = B(13, 1.6, 12, -14.5, 7.2, 0, "sand")
	p[#p + 1] = B(0.7, 1.4, 12.4, -7.85, 7.1, 0, "gold")
	p[#p + 1] = B(2.6, 7.2, 2.6, -21.2, 3.2, -5.2, "slate")
	p[#p + 1] = B(2.6, 7.2, 2.6, -21.2, 3.2, 5.2, "slate")
	p[#p + 1] = B(10.5, 1.3, 1.6, -15.2, 4.3, -4.0, "slate", 0, 0, 26)
	p[#p + 1] = B(10.5, 1.3, 1.6, -15.2, 4.3, 4.0, "slate", 0, 0, 26)
	p[#p + 1] = B(0.6, 8.2, 6.4, -8.8, 2.3, 0, "water", 0, 0, 0, false, 0.34)
	-- East Cantilever Balcony (mirror, 16-stud dash gap between X=-8 and X=+8)
	p[#p + 1] = B(13, 1.6, 12, 14.5, 7.2, 0, "sand")
	p[#p + 1] = B(0.7, 1.4, 12.4, 7.85, 7.1, 0, "gold")
	p[#p + 1] = B(2.6, 7.2, 2.6, 21.2, 3.2, -5.2, "slate")
	p[#p + 1] = B(2.6, 7.2, 2.6, 21.2, 3.2, 5.2, "slate")
	p[#p + 1] = B(10.5, 1.3, 1.6, 15.2, 4.3, -4.0, "slate", 0, 0, -26)
	p[#p + 1] = B(10.5, 1.3, 1.6, 15.2, 4.3, 4.0, "slate", 0, 0, -26)
	p[#p + 1] = B(0.6, 8.2, 6.4, 8.8, 2.3, 0, "water", 0, 0, 0, false, 0.34)
	-- Side stepping piers (top Y=4.0)
	p[#p + 1] = B(6, 1.2, 6, -15, 3.4, -12, "slate")
	p[#p + 1] = CylV(8.0, 2.2, -15, -0.6, -12, "dark")
	p[#p + 1] = B(6, 1.2, 6, 15, 3.4, 12, "slate")
	p[#p + 1] = CylV(8.0, 2.2, 15, -0.6, 12, "dark")
	-- Outer corner bollards + balcony tip lanterns + boost pad discs
	for _, sx in ipairs({ -1, 1 }) do
		for _, sz in ipairs({ -1, 1 }) do
			addBollard(p, sx * 24, 0, sz * 24, 3.5)
		end
	end
	addCapLantern(p, -9.5, 8.0, -4.6)
	addCapLantern(p, 9.5, 8.0, 4.6)
	p[#p + 1] = B(3.0, 0.16, 3.0, -18, 0.08, -23, "accent", 0, 0, 0, false)
	p[#p + 1] = B(3.0, 0.16, 3.0, 18, 0.08, 23, "accent", 0, 0, 0, false)
	p[#p + 1] = B(2.6, 0.16, 2.6, 0, 1.58, -2.2, "accent", 0, 0, 0, false)
	packs[#packs + 1] = {
		id = "t2_b04",
		tier = 2,
		style = "aqueduct",
		role = "any",
		name = "Cantilevered Weir",
		parts = p,
		sockets = { { -14.5, 8.2, 0 }, { 14.5, 8.2, 0 }, { 0, 1.7, 0.6 } },
		landing = { 0, 1.0, -24 },
		pads = {
			{ p = { -18, 0.2, -23 }, to = { -14.5, 8.2, -3 }, T = 0.65 },
			{ p = { 18, 0.2, 23 }, to = { 14.5, 8.2, 3 }, T = 0.65 },
			{ p = { 0, 1.7, -2.2 }, to = { -14, 8.2, 0 }, T = 0.62 },
		},
	}
end

-- 5. Sunken Aqueduct Court: recessed turquoise moat encircling a floating brass-trimmed dais
do
	local p = {}
	addBasin(p, 58, -1.9)
	addPortAprons(p, 6, "sand")
	addOuterLoop(p, "stone")
	-- Floating brass-trimmed central dais (top Y=2.5)
	p[#p + 1] = B(14, 1.4, 14, 0, 1.8, 0, "sand")
	p[#p + 1] = B(15.2, 0.6, 15.2, 0, 1.4, 0, "gold")
	p[#p + 1] = B(14.4, 0.28, 14.4, 0, 1.0, 0, "accent", 0, 0, 0, false)
	p[#p + 1] = B(10, 1.0, 10, 0, 0.4, 0, "dark")
	p[#p + 1] = CylV(4.6, 3.8, 0, -2.3, 0, "dark")
	p[#p + 1] = CylV(0.16, 8.4, 0, 2.5, 0, "gold", false)
	-- Four corner dash islands in the moat (top Y=1.4)
	for _, sx in ipairs({ -1, 1 }) do
		for _, sz in ipairs({ -1, 1 }) do
			p[#p + 1] = B(5.2, 1.2, 5.2, sx * 13.5, 0.8, sz * 13.5, "stone")
			p[#p + 1] = CylV(5.0, 2.4, sx * 13.5, -2.2, sz * 13.5, "dark")
		end
	end
	-- Four outer corner obelisk piers topped with lanterns
	for _, sx in ipairs({ -1, 1 }) do
		for _, sz in ipairs({ -1, 1 }) do
			p[#p + 1] = B(3.2, 1.0, 3.2, sx * 24, 0.5, sz * 24, "slate")
			p[#p + 1] = B(2.2, 6.2, 2.2, sx * 24, 4.1, sz * 24, "sand")
			p[#p + 1] = B(2.6, 0.5, 2.6, sx * 24, 7.45, sz * 24, "gold")
			p[#p + 1] = B(1.5, 1.5, 1.5, sx * 24, 8.45, sz * 24, "lantern", 0, 0, 0, false)
		end
	end
	-- Four dais corner brass lantern finials
	for _, sx in ipairs({ -1, 1 }) do
		for _, sz in ipairs({ -1, 1 }) do
			p[#p + 1] = B(1.0, 1.4, 1.0, sx * 5.8, 3.2, sz * 5.8, "gold")
			p[#p + 1] = B(0.9, 0.9, 0.9, sx * 5.8, 4.35, sz * 5.8, "lantern", 0, 0, 0, false)
		end
	end
	p[#p + 1] = B(3.0, 0.16, 3.0, 0, 0.08, -21.2, "accent", 0, 0, 0, false)
	p[#p + 1] = B(3.0, 0.16, 3.0, 0, 0.08, 21.2, "accent", 0, 0, 0, false)
	packs[#packs + 1] = {
		id = "t2_b05",
		tier = 2,
		style = "aqueduct",
		role = "any",
		name = "Sunken Aqueduct Court",
		parts = p,
		sockets = { { 0, 2.7, 0 }, { -24, 0.2, -16 }, { 24, 0.2, 16 } },
		landing = { 0, 1.0, 24 },
		pads = {
			{ p = { 0, 0.2, -21.2 }, to = { 0, 2.7, -5.0 }, T = 0.55 },
			{ p = { 0, 0.2, 21.2 }, to = { 0, 2.7, 5.0 }, T = 0.55 },
		},
	}
end

-- 6. Valve Wheel Plaza: corner brass sluice wheel towers linked by slender sky catwalks
do
	local p = {}
	addBasin(p, 60, -2.0)
	-- Ground cross-causeways (top Y=0, flat N/S/E/W)
	p[#p + 1] = B(14, 4, 68, 0, -2, 0, "sand")
	p[#p + 1] = B(27, 4, 14, -20.5, -2, 0, "sand")
	p[#p + 1] = B(27, 4, 14, 20.5, -2, 0, "sand")
	-- Four corner quays, tower shafts, brass base collars, roofs, mounted valve wheels, lanterns
	for _, sx in ipairs({ -1, 1 }) do
		for _, sz in ipairs({ -1, 1 }) do
			p[#p + 1] = B(12, 4, 12, sx * 21, -2, sz * 21, "stone")
			p[#p + 1] = B(8.2, 9.0, 8.2, sx * 21, 4.5, sz * 21, "slate")
			p[#p + 1] = B(8.8, 0.6, 8.8, sx * 21, 0.3, sz * 21, "gold")
			p[#p + 1] = B(10.6, 1.2, 10.6, sx * 21, 9.6, sz * 21, "sand")
			-- Vertical brass valve wheel facing inward along Z
			p[#p + 1] = CylZ(0.8, 7.6, sx * 21, 4.6, sz * 16.5, "gold")
			p[#p + 1] = CylZ(1.4, 2.0, sx * 21, 4.6, sz * 16.5, "dark")
			p[#p + 1] = CylZ(1.5, 1.2, sx * 21, 4.6, sz * 16.5, "lantern", false)
			addCapLantern(p, sx * 24.5, 10.2, sz * 24.5)
		end
	end
	-- Slender elevated stone catwalks linking corner towers (top Y=10.2, bot 9.0, clear of ports)
	p[#p + 1] = B(31.4, 1.2, 4.6, 0, 9.6, -21, "stone")
	p[#p + 1] = B(31.4, 1.2, 4.6, 0, 9.6, 21, "stone")
	p[#p + 1] = B(4.6, 1.2, 31.4, 21, 9.6, 0, "stone")
	p[#p + 1] = B(4.6, 1.2, 31.4, -21, 9.6, 0, "stone")
	-- Central compass medallion inlay + boost discs
	p[#p + 1] = CylV(0.16, 9.2, 0, 0.08, 0, "gold", false)
	p[#p + 1] = CylV(0.22, 4.4, 0, 0.11, 0, "accent", false)
	p[#p + 1] = B(3.0, 0.16, 3.0, 0, 0.08, -16, "accent", 0, 0, 0, false)
	p[#p + 1] = B(3.0, 0.16, 3.0, 0, 0.08, 16, "accent", 0, 0, 0, false)
	packs[#packs + 1] = {
		id = "t2_b06",
		tier = 2,
		style = "aqueduct",
		role = "any",
		name = "Valve Wheel Plaza",
		parts = p,
		sockets = { { 21, 10.4, -21 }, { -21, 10.4, 21 }, { 0, 0.2, 0 } },
		landing = { 0, 1.0, -26 },
		pads = {
			{ p = { 0, 0.2, -16 }, to = { 21, 10.4, -21 }, T = 0.72 },
			{ p = { 0, 0.2, 16 }, to = { -21, 10.4, 21 }, T = 0.72 },
		},
	}
end

-- 7. Dual-Level Viaduct: lower walkable dock + upper narrow dash speed-lane with bonus deck
do
	local p = {}
	addBasin(p, 60, -2.0)
	-- Lower cross-dock + side timber mooring bays (top Y=0)
	p[#p + 1] = B(20, 4, 68, 0, -2, 0, "sand")
	p[#p + 1] = B(24, 4, 16, -22, -2, 0, "sand")
	p[#p + 1] = B(24, 4, 16, 22, -2, 0, "sand")
	p[#p + 1] = B(10, 4, 10, -15, -2, 13, "wood")
	p[#p + 1] = B(10, 4, 10, 15, -2, -13, "wood")
	-- Upper narrow dash speed-lane decks (top Y=11.0, Z in [-23,23], 8-stud gaps)
	p[#p + 1] = B(7.2, 1.6, 10, 0, 10.2, -18, "stone")
	p[#p + 1] = B(10.0, 1.8, 10, 0, 10.1, 0, "sand")
	p[#p + 1] = B(7.2, 1.6, 10, 0, 10.2, 18, "stone")
	-- Twin flanking support piers + cross-lintels (clear 14-wide ground aisle)
	for _, pz in ipairs({ -18, 0, 18 }) do
		p[#p + 1] = B(2.2, 8.2, 2.2, -8.2, 4.1, pz, "slate")
		p[#p + 1] = B(2.2, 8.2, 2.2, 8.2, 4.1, pz, "slate")
		p[#p + 1] = B(18.6, 1.2, 2.4, 0, 8.8, pz, "stone")
	end
	-- Continuous brass viaduct rail tie-beams spanning beneath upper speed-lane
	p[#p + 1] = B(0.8, 0.5, 36.0, -2.8, 9.1, 0, "gold", 0, 0, 0, false)
	p[#p + 1] = B(0.8, 0.5, 36.0, 2.8, 9.1, 0, "gold", 0, 0, 0, false)
	-- Stepped side ascent ledges (top 4.0 -> 7.5)
	p[#p + 1] = B(5.6, 1.2, 5.6, -15, 3.4, -18, "slate")
	p[#p + 1] = CylV(8.0, 2.0, -15, -0.6, -18, "dark")
	p[#p + 1] = B(5.6, 1.2, 5.6, -15, 6.9, -12, "slate")
	p[#p + 1] = CylV(11.5, 2.0, -15, 1.15, -12, "dark")
	p[#p + 1] = B(5.6, 1.2, 5.6, 15, 3.4, 18, "slate")
	p[#p + 1] = CylV(8.0, 2.0, 15, -0.6, 18, "dark")
	p[#p + 1] = B(5.6, 1.2, 5.6, 15, 6.9, 12, "slate")
	p[#p + 1] = CylV(11.5, 2.0, 15, 1.15, 12, "dark")
	-- Viaduct pier cap lanterns + dock cargo & brass bollards
	for _, sx in ipairs({ -1, 1 }) do
		for _, sz in ipairs({ -1, 1 }) do
			addCapLantern(p, sx * 8.2, 9.4, sz * 18)
		end
	end
	p[#p + 1] = B(2.2, 2.2, 2.2, -12.5, 1.1, 16.0, "wood")
	p[#p + 1] = B(2.2, 2.2, 2.2, 12.5, 1.1, -16.0, "wood")
	p[#p + 1] = B(1.4, 1.6, 1.4, -18.5, 0.8, 10.5, "gold")
	p[#p + 1] = B(1.4, 1.6, 1.4, 18.5, 0.8, -10.5, "gold")
	-- Upper speed-lane trim strips + center gold fascia + ground boost discs
	p[#p + 1] = B(1.4, 0.14, 8.2, 0, 11.07, -18, "accent", 0, 0, 0, false)
	p[#p + 1] = B(1.4, 0.14, 8.2, 0, 11.07, 18, "accent", 0, 0, 0, false)
	p[#p + 1] = B(10.6, 0.5, 10.6, 0, 9.5, 0, "gold")
	p[#p + 1] = B(3.0, 0.16, 3.0, -5.5, 0.08, -21, "accent", 0, 0, 0, false)
	p[#p + 1] = B(3.0, 0.16, 3.0, 5.5, 0.08, 21, "accent", 0, 0, 0, false)
	packs[#packs + 1] = {
		id = "t2_b07",
		tier = 2,
		style = "aqueduct",
		role = "any",
		name = "Dual-Level Viaduct",
		parts = p,
		sockets = { { 0, 11.2, 0 }, { -15.5, 0.2, 12.5 }, { 15.5, 0.2, -12.5 } },
		landing = { 0, 1.0, -28 },
		pads = {
			{ p = { -5.5, 0.2, -21 }, to = { 0, 11.2, -18 }, T = 0.68 },
			{ p = { 5.5, 0.2, 21 }, to = { 0, 11.2, 18 }, T = 0.68 },
		},
	}
end

-- 8. Broken Column Pool: collapsed marble pillar stumps forming playful angled dash steps
do
	local p = {}
	addBasin(p, 58, -1.9)
	addPortAprons(p, 6, "sand")
	addOuterLoop(p, "stone")
	-- Rising clockwise spiral of 6 broken pillar stumps (flat Block caps atop CylV shafts)
	local stumps = {
		{ 6.4, 1.2, 12, 12, 4.4 },
		{ 6.0, 2.8, -2, 12, 4.2 },
		{ 6.0, 4.4, -12, 5, 4.2 },
		{ 6.2, 6.2, -11, -9, 4.4 },
		{ 6.0, 7.8, 2, -12, 4.2 },
		{ 6.0, 9.4, 12, -2, 4.2 },
	}
	for _, st in ipairs(stumps) do
		local w, topY, x, z, diam = st[1], st[2], st[3], st[4], st[5]
		local sh = (topY - 0.9) - (-4.7)
		p[#p + 1] = B(w, 0.9, w, x, topY - 0.45, z, "sand")
		p[#p + 1] = CylV(sh, diam, x, -4.7 + sh * 0.5, z, "stone")
	end
	-- Central Hero Ruined Capital (top Y=10.8)
	p[#p + 1] = B(8.8, 1.2, 8.8, 0, 10.2, 0, "sand")
	p[#p + 1] = B(9.4, 0.45, 9.4, 0, 9.5, 0, "gold")
	p[#p + 1] = CylV(14.0, 6.2, 0, 2.3, 0, "stone")
	-- Submerged ruin base rings flanking hero column
	p[#p + 1] = B(10.0, 1.0, 10.0, 0, -4.2, 0, "dark")
	p[#p + 1] = B(7.2, 0.8, 7.2, 0, -3.3, 0, "slate")
	-- Toppled half-submerged marble column drums
	p[#p + 1] = S("Cyl", 9.0, 3.0, 3.0, 5.5, -1.6, 5.0, "sand", 0, 38, 0)
	p[#p + 1] = S("Cyl", 8.0, 2.8, 2.8, -6.5, -1.7, -1.5, "stone", 0, -52, 0)
	p[#p + 1] = S("Cyl", 7.0, 2.6, 2.6, 13.5, -1.8, -11.5, "sand", 0, 115, 0)
	p[#p + 1] = S("Cyl", 6.8, 2.6, 2.6, -12.0, -1.7, 13.0, "stone", 0, 22, 0)
	-- Outer corner cypress planters (NW, SE) & lantern bollards (NE, SW)
	addCypress(p, -24, 0, -24, 6.4)
	addCypress(p, 24, 0, 24, 6.4)
	addBollard(p, 24, 0, -24, 4.0)
	addBollard(p, -24, 0, 24, 4.0)
	-- Corner inner gold curb markers + boost discs
	for _, sx in ipairs({ -1, 1 }) do
		for _, sz in ipairs({ -1, 1 }) do
			p[#p + 1] = B(2.2, 0.7, 2.2, sx * 19.5, 0.35, sz * 19.5, "gold")
		end
	end
	p[#p + 1] = B(2.8, 0.16, 2.8, 12, 1.28, 12, "accent", 0, 0, 0, false)
	p[#p + 1] = B(3.0, 0.16, 3.0, 24, 0.08, -10, "accent", 0, 0, 0, false)
	packs[#packs + 1] = {
		id = "t2_b08",
		tier = 2,
		style = "aqueduct",
		role = "any",
		name = "Broken Column Pool",
		parts = p,
		sockets = { { 0, 11.0, 0 }, { -11, 6.4, -9 }, { -24, 0.2, 16 } },
		landing = { 0, 1.0, 24 },
		pads = {
			{ p = { 12, 1.4, 12 }, to = { -2, 3.0, 12 }, T = 0.55 },
			{ p = { 24, 0.2, -10 }, to = { 12, 9.6, -2 }, T = 0.68 },
		},
	}
end

-- 9. Octagonal Reservoir: carved 8-sided stone water basin with bollards & central boost pad
do
	local p = {}
	p[#p + 1] = B(58, 1.5, 58, 0, -5.25, 0, "dark")
	p[#p + 1] = CylV(1.0, 34.0, 0, -4.0, 0, "slate", false)
	p[#p + 1] = CylV(2.0, 44.0, 0, -2.8, 0, "water", false, 0.25)
	addPortAprons(p, 6, "sand")
	-- Four straight cardinal rim walls (top Y=0)
	p[#p + 1] = B(28, 4, 10, 0, -2, -23, "sand")
	p[#p + 1] = B(28, 4, 10, 0, -2, 23, "sand")
	p[#p + 1] = B(10, 4, 28, 23, -2, 0, "sand")
	p[#p + 1] = B(10, 4, 28, -23, -2, 0, "sand")
	-- Four 45-deg octagonal corner walls (offset -0.02 to prevent coplanar z-fighting)
	for _, sx in ipairs({ -1, 1 }) do
		for _, sz in ipairs({ -1, 1 }) do
			local ry = (sx * sz < 0) and -45 or 45
			p[#p + 1] = B(18.0, 4, 10, sx * 18.5, -2.02, sz * 18.5, "stone", 0, ry, 0)
		end
	end
	-- Outer diagonal slate parapets with gold caps on NW & SE sides
	for _, s in ipairs({ -1, 1 }) do
		p[#p + 1] = B(14, 1.8, 1.6, s * 22.0, 0.9, s * 22.0, "slate", 0, 45, 0)
		p[#p + 1] = B(14.4, 0.35, 2.0, s * 22.0, 1.95, s * 22.0, "gold", 0, 45, 0)
	end
	-- Central raised 8-sided boost pad dais (top Y=1.2)
	p[#p + 1] = CylV(5.0, 13.0, 0, -2.5, 0, "dark")
	p[#p + 1] = B(11.6, 1.0, 11.6, 0, 0.3, 0, "stone", 0, 45, 0)
	p[#p + 1] = B(10.4, 0.6, 10.4, 0, 0.9, 0, "sand")
	p[#p + 1] = CylV(0.18, 6.2, 0, 1.2, 0, "gold", false)
	p[#p + 1] = CylV(0.24, 3.8, 0, 1.22, 0, "accent", false)
	-- Four cardinal-flanking brass lantern bollards (clear of N/S +/-8 ports)
	addBollard(p, -11.5, 0, -21.5, 3.8)
	addBollard(p, 11.5, 0, -21.5, 3.8)
	addBollard(p, -11.5, 0, 21.5, 3.8)
	addBollard(p, 11.5, 0, 21.5, 3.8)
	-- Two high corner reservoir lookout balconies (NE and SW, top Y=9.0)
	for _, s in ipairs({ 1, -1 }) do
		p[#p + 1] = B(3.0, 8.2, 3.0, s * 20.5, 4.1, -s * 20.5, "slate")
		p[#p + 1] = B(9.2, 1.2, 9.2, s * 17.8, 8.4, -s * 17.8, "sand")
		p[#p + 1] = B(9.6, 0.45, 9.6, s * 17.8, 7.9, -s * 17.8, "gold")
		addCapLantern(p, s * 21.0, 9.0, -s * 21.0)
	end
	p[#p + 1] = B(2.8, 0.16, 2.8, 15.2, 9.08, -15.2, "accent", 0, 0, 0, false)
	p[#p + 1] = B(3.0, 0.16, 3.0, -21.5, 0.08, 0, "accent", 0, 0, 0, false)
	packs[#packs + 1] = {
		id = "t2_b09",
		tier = 2,
		style = "aqueduct",
		role = "any",
		name = "Octagonal Reservoir",
		parts = p,
		sockets = { { 17.8, 9.2, -17.8 }, { -17.8, 9.2, 17.8 }, { -3.4, 1.4, 3.4 } },
		landing = { 0, 1.0, 24 },
		pads = {
			{ p = { 0, 1.4, 0 }, to = { 17.8, 9.2, -17.8 }, T = 0.75 },
			{ p = { 15.2, 9.2, -15.2 }, to = { -15.2, 9.2, 15.2 }, T = 0.85 },
			{ p = { -21.5, 0.2, 0 }, to = { -3.5, 1.4, 0 }, T = 0.55 },
		},
	}
end

return packs
