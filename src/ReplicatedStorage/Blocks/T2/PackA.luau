-- Tier 2 ("aqueduct" / Azure Aqueducts) Modular Parkour Block Presets: Pack A
-- Movement theme: Dasher (horizontal Dash + double-jump)
-- Local bounds: X,Z in [-34, 34], Y in [-6, 38], cardinal ports flat at Y=0 up to Y=14.

local function round2(v)
	return math.floor(v * 100 + 0.5) / 100
end

local function part(sz, p, m, s, r, c, tr)
	local t = {
		sz = { round2(sz[1]), round2(sz[2]), round2(sz[3]) },
		p = { round2(p[1]), round2(p[2]), round2(p[3]) },
		m = m,
	}
	if r and (r[1] ~= 0 or r[2] ~= 0 or r[3] ~= 0) then
		t.r = { round2(r[1]), round2(r[2]), round2(r[3]) }
	end
	if s and s ~= "Block" then
		t.s = s
	end
	if c == false then
		t.c = false
	end
	if tr and tr ~= 0 then
		t.tr = round2(tr)
	end
	return t
end

-- Flat axis-aligned Block whose TOP face rests at exactly topY.
local function boxTop(list, sx, sy, sz, x, topY, z, m, c, tr)
	list[#list + 1] = part({ sx, sy, sz }, { x, topY - sy * 0.5, z }, m, nil, nil, c, tr)
end

-- Flat axis-aligned Block spanning bottomY..topY.
local function boxSpan(list, sx, sz, x, bottomY, topY, z, m, c, tr)
	local h = topY - bottomY
	list[#list + 1] = part({ sx, h, sz }, { x, (bottomY + topY) * 0.5, z }, m, nil, nil, c, tr)
end

-- Rotated Block (for arches, braces, slumping slabs).
local function rotBox(list, sx, sy, sz, x, y, z, rx, ry, rz, m, c, tr)
	list[#list + 1] = part({ sx, sy, sz }, { x, y, z }, m, nil, { rx, ry, rz }, c, tr)
end

-- Upright cylinder (round axis rotated from X to Y via r={0,0,90}).
local function cylY(list, h, d, x, bottomY, z, m, c, tr)
	list[#list + 1] = part({ h, d, d }, { x, bottomY + h * 0.5, z }, m, "Cyl", { 0, 0, 90 }, c, tr)
end

-- Horizontal cylinder running along Z (valves, pipes).
local function cylZ(list, len, d, x, y, z, m, c, tr)
	list[#list + 1] = part({ len, d, d }, { x, y, z }, m, "Cyl", { 0, 90, 0 }, c, tr)
end

-- Compact aqueduct post lantern (3 parts: post, amber glow core, slate cap).
local function lanternPost(list, x, baseY, z, h)
	local ph = h or 4.2
	boxSpan(list, 0.9, 0.9, x, baseY, baseY + ph, z, "slate")
	boxSpan(list, 1.4, 1.4, x, baseY + ph, baseY + ph + 1.5, z, "lantern", false)
	boxSpan(list, 2.0, 2.0, x, baseY + ph + 1.5, baseY + ph + 2.1, z, "dark")
end

-- Subtle glowing boost-pad marker sitting flush over topY (c=false so no trip).
local function padVisual(list, x, topY, z)
	boxSpan(list, 4.6, 4.6, x, topY - 0.1, topY + 0.15, z, "gold")
	boxSpan(list, 3.2, 3.2, x, topY + 0.05, topY + 0.25, z, "accent", false, 0.15)
end

-- Cypress planter accent (3 parts: dark base, slate lip, green foliage).
local function cypress(list, x, baseY, z, h)
	local lh = h or 6.5
	boxSpan(list, 3.4, 3.4, x, baseY, baseY + 1.6, z, "dark")
	boxSpan(list, 3.9, 3.9, x, baseY + 1.6, baseY + 2.0, z, "slate")
	cylY(list, lh, 2.2, x, baseY + 1.8, z, "leaf", false)
end

-- =====================================================================
-- t2_a01: Twin Aqueduct Troughs
-- Parallel elevated turquoise water channels flanking a center Dash runway.
-- =====================================================================
local function build_a01()
	local p = {}
	-- Ground cross decks & 4 cardinal ports (flat Y=0)
	boxSpan(p, 18, 68, 0, -4, 0, 0, "sand")
	boxSpan(p, 68, 16, 0, -4, 0, 0, "stone")
	-- Glowing cyan water rills along center runway (non-collidable flush trim)
	boxSpan(p, 0.8, 44, -4.6, -0.05, 0.08, 0, "water", false, 0.25)
	boxSpan(p, 0.8, 44, 4.6, -0.05, 0.08, 0, "water", false, 0.25)
	-- Pad approach apron on NW side (clear of N & W ports)
	boxSpan(p, 10, 10, -26, -4, 0, -16, "stone")
	padVisual(p, -26, 0, -16)

	-- Twin elevated aqueduct troughs (X = -15 and +15, underside Y=10.5, bed top Y=12.5)
	for _, side in ipairs({ -1, 1 }) do
		local tx = side * 15
		-- Main trough stone bed
		boxSpan(p, 10, 56, tx, 10.5, 12.5, 0, "stone")
		-- Outer curb & inner curb (curb leaves low brass balcony notch at Z=0!)
		boxSpan(p, 1.4, 56, tx + side * 4.3, 12.5, 14.3, 0, "sand")
		boxSpan(p, 1.4, 22, tx - side * 4.3, 12.5, 14.3, -17, "sand")
		boxSpan(p, 1.4, 22, tx - side * 4.3, 12.5, 14.3, 17, "sand")
		-- Slate cornice trim band on outer face
		boxSpan(p, 1.0, 56.8, tx + side * 5.0, 10.8, 12.1, 0, "slate")
		-- Flowing turquoise channel water inside trough
		boxSpan(p, 7.2, 54.5, tx, 12.5, 13.5, 0, "water", false, 0.30)
		-- 4 structural piers clearing E-W corridor Z[-7,7]
		for _, pz in ipairs({ -22, -10.5, 10.5, 22 }) do
			boxSpan(p, 3.6, 3.6, tx, -5.5, 10.5, pz, "stone")
		end
		-- Brass sluice gate crossbars framing the high inner balcony
		boxSpan(p, 0.9, 1.0, tx - side * 4.2, 12.5, 17.5, -5.8, "gold")
		boxSpan(p, 0.9, 1.0, tx - side * 4.2, 12.5, 17.5, 5.8, "gold")
		boxSpan(p, 1.2, 13.0, tx - side * 4.2, 17.2, 18.2, 0, "gold")
		-- Inward projecting brass Dash balcony at Z=0 (creates crisp 15-stud sky Dash gap!)
		boxSpan(p, 3.0, 10, tx - side * 6.0, 11.4, 12.5, 0, "gold")
		boxSpan(p, 0.6, 8.6, tx - side * 7.2, 12.45, 12.65, 0, "accent", false, 0.15)
		-- Trough end-head capstones + subtle lantern beacons
		boxSpan(p, 10.8, 1.2, tx, 12.5, 14.6, -28.0, "slate")
		boxSpan(p, 10.8, 1.2, tx, 12.5, 14.6, 28.0, "slate")
		lanternPost(p, tx + side * 4.2, 14.3, -24, 2.8)
	end
	-- Lower ground-level brass framing posts beside south runway
	lanternPost(p, 7.6, 0, 22, 3.6)

	return {
		id = "t2_a01",
		tier = 2,
		style = "aqueduct",
		role = "any",
		name = "Twin Aqueduct Troughs",
		parts = p,
		sockets = {
			{ 0, 0.2, 0 },
			{ -15, 12.7, -14 },
			{ 15, 12.7, 0 },
		},
		anchors = {},
		pads = {
			{ p = { -26, 0, -16 }, to = { -15, 12.5, -24 }, T = 0.78 },
		},
		landing = { 0, 1.0, 29 },
	}
end

-- =====================================================================
-- t2_a02: Broken Sluice Span
-- Fractured central Dash gap + high E-W balance weir + safe side lanes.
-- =====================================================================
local function build_a02()
	local p = {}
	-- Submerged dark floor & turquoise water basin
	boxSpan(p, 56, 56, 0, -5.8, -4.0, 0, "dark")
	boxSpan(p, 48, 46, 0, -2.8, -1.4, 0, "water", false, 0.34)
	-- Wide North & South port aprons linking both safe side causeways
	boxSpan(p, 46, 12, 0, -4, 0, -28, "sand")
	boxSpan(p, 46, 12, 0, -4, 0, 28, "sand")
	-- Safe West & East N-S causeways (connect all 4 ports flat at Y=0!)
	boxSpan(p, 10, 44, -17, -4, 0, 0, "sand")
	boxSpan(p, 10, 44, 17, -4, 0, 0, "sand")
	-- W & E port stubs
	boxSpan(p, 12, 18, -28, -4, 0, 0, "sand")
	boxSpan(p, 12, 18, 28, -4, 0, 0, "sand")
	-- Slate inner curb rails facing the chasm
	boxSpan(p, 1.0, 44, -12.5, 0, 0.8, 0, "slate")
	boxSpan(p, 1.0, 44, 12.5, 0, 0.8, 0, "slate")
	-- Outer low coping curbs flanking W/E edges clear of ports
	boxSpan(p, 1.4, 12, -21.5, 0, 1.2, -16, "stone")
	boxSpan(p, 1.4, 12, -21.5, 0, 1.2, 16, "stone")
	boxSpan(p, 1.4, 12, 21.5, 0, 1.2, -16, "stone")
	boxSpan(p, 1.4, 12, 21.5, 0, 1.2, 16, "stone")
	-- Dark foundation piers under side causeways
	boxSpan(p, 4.0, 4.0, -17, -4.5, -0.5, -14, "dark")
	boxSpan(p, 4.0, 4.0, -17, -4.5, -0.5, 14, "dark")
	boxSpan(p, 4.0, 4.0, 17, -4.5, -0.5, -14, "dark")
	boxSpan(p, 4.0, 4.0, 17, -4.5, -0.5, 14, "dark")

	-- Central fractured N-S Dash span (18-stud open water gap between Z=-9 and Z=+9)
	boxSpan(p, 10, 13, 0, -4, 0, -15.5, "stone")
	boxSpan(p, 10, 13, 0, -4, 0, 15.5, "stone")
	boxSpan(p, 10, 0.8, 0, -0.1, 0.25, -9.2, "gold")
	boxSpan(p, 10, 0.8, 0, -0.1, 0.25, 9.2, "gold")
	-- Broken tilted masonry chunks half-submerged in the sluice water
	rotBox(p, 8.2, 2.2, 6.2, -2.5, -1.6, -4.0, 18, 8, 12, "stone")
	rotBox(p, 7.6, 2.0, 5.8, 3.0, -1.9, 3.8, -16, -12, -9, "sand")
	rotBox(p, 5.0, 1.2, 4.2, 1.0, -1.4, -0.8, 9, 25, -14, "slate")

	-- Elevated E-W narrow brass-and-stone balance weir (Y=7.5)
	boxSpan(p, 38, 4.4, 0, 6.3, 7.5, 0, "stone")
	boxSpan(p, 38, 1.6, 0, 7.45, 7.62, 0, "gold")
	-- Weir piers on outer edges (keeping W/E ports completely open!)
	boxSpan(p, 3.2, 5.2, -13.5, -4, 7.5, 0, "stone")
	boxSpan(p, 3.2, 5.2, 13.5, -4, 7.5, 0, "stone")
	-- Stepped stone stairs climbing from south side of W/E causeways up to weir
	boxSpan(p, 5.5, 4.0, -17, 0, 2.5, -10.0, "stone")
	boxSpan(p, 5.5, 4.0, -17, 2.5, 5.0, -5.5, "stone")
	boxSpan(p, 5.5, 4.0, 17, 0, 2.5, 10.0, "stone")
	boxSpan(p, 5.5, 4.0, 17, 2.5, 5.0, 5.5, "stone")
	-- Brass sluice valve wheel flanking the central weir
	cylZ(p, 0.8, 4.2, -11.5, 5.0, 0, "gold")
	cylZ(p, 0.8, 4.2, 11.5, 5.0, 0, "gold")
	-- Accent marker strip and pad on W causeway
	padVisual(p, -17, 0, 12)
	-- Amber beacons marking the broken span & high balance weir
	lanternPost(p, -7.2, 0, -20, 3.8)
	lanternPost(p, 7.2, 0, 20, 3.8)
	lanternPost(p, 0, 7.5, -2.0, 2.4)

	return {
		id = "t2_a02",
		tier = 2,
		style = "aqueduct",
		role = "any",
		name = "Broken Sluice Span",
		parts = p,
		sockets = {
			{ 0, 0.2, -16 },
			{ -17, 0.2, 18 },
			{ 0, 7.7, 0 },
		},
		anchors = {},
		pads = {
			{ p = { -17, 0, 12 }, to = { -13.5, 7.5, 0 }, T = 0.68 },
		},
		landing = { 0, 1.0, 29 },
	}
end

-- =====================================================================
-- t2_a03: Reservoir Spillway
-- Deep corner water basins framed by arched piers, brass valves & spillways.
-- =====================================================================
local function build_a03()
	local p = {}
	-- Submerged dark floor spanning whole footprint
	boxSpan(p, 64, 64, 0, -5.8, -4.4, 0, "dark")
	-- Cross walkways at Y=0 (all 4 cardinal ports flat, 16 wide!)
	boxSpan(p, 16, 68, 0, -4.4, 0, 0, "sand")
	boxSpan(p, 68, 16, 0, -4.4, 0, 0, "sand")
	-- Subtle central slate ring trim & flush drain brass plate
	boxSpan(p, 10, 10, 0, -0.06, 0.06, 0, "slate")
	cylY(p, 0.14, 5.2, 0, -0.04, 0, "gold")
	-- 4 deep corner turquoise water basins
	for _, sx in ipairs({ -1, 1 }) do
		for _, sz in ipairs({ -1, 1 }) do
			boxSpan(p, 22, 22, sx * 19.5, -3.2, -1.8, sz * 19.5, "water", false, 0.30)
			-- Outer low retaining walls with port openings kept clear
			boxSpan(p, 23, 2.4, sx * 20.5, -4.4, 2.8, sz * 31.8, "slate")
			boxSpan(p, 2.4, 21, sx * 31.8, -4.4, 2.8, sz * 20.5, "slate")
			-- Inner corner valve pilaster framing central crossroads
			boxSpan(p, 3.6, 3.6, sx * 9.8, -4.4, 4.8, sz * 9.8, "stone")
			-- Brass spillway valve wheel mounted facing the basin
			cylZ(p, 0.7, 3.6, sx * 9.8, 2.4, sz * 11.9, "gold")
		end
	end
	-- NE and SW elevated spillway overlook terraces (Y=6.0)
	for _, s in ipairs({ { 1, -1 }, { -1, 1 } }) do
		local sx, sz = s[1], s[2]
		boxSpan(p, 12, 12, sx * 20, 4.4, 6.0, sz * 20, "sand")
		boxSpan(p, 12.6, 12.6, sx * 20, 3.6, 4.4, sz * 20, "slate")
		-- Supporting stone corner pier descending to basin floor
		boxSpan(p, 4.2, 4.2, sx * 20, -4.4, 3.6, sz * 20, "stone")
		-- Brass spillway spout & pouring turquoise water curtain
		boxSpan(p, 4.8, 1.4, sx * 13.8, 4.8, 5.7, sz * 20, "gold")
		boxSpan(p, 0.8, 4.0, sx * 13.4, -2.0, 5.2, sz * 20, "water", false, 0.34)
		-- Amber lantern perched beside the elevated spillway deck
		lanternPost(p, sx * 24.5, 6.0, sz * 24.5, 3.0)
	end
	-- NW and SE decorative cypress corner planters
	cypress(p, -26.5, -1.8, -26.5, 8.2)
	cypress(p, 26.5, -1.8, 26.5, 8.2)
	-- Launch pads on N/S main walkway edges pointing to elevated terraces
	padVisual(p, 4.5, 0, -20)
	padVisual(p, -4.5, 0, 20)

	return {
		id = "t2_a03",
		tier = 2,
		style = "aqueduct",
		role = "any",
		name = "Reservoir Spillway",
		parts = p,
		sockets = {
			{ 0, 0.2, 0 },
			{ 20, 6.2, -20 },
			{ -20, 6.2, 20 },
		},
		anchors = {},
		pads = {
			{ p = { 4.5, 0, -20 }, to = { 20, 6.0, -20 }, T = 0.72 },
			{ p = { -4.5, 0, 20 }, to = { -20, 6.0, 20 }, T = 0.72 },
		},
		landing = { 0, 1.0, 29 },
	}
end

-- =====================================================================
-- t2_a04: Dash Pillar Gauntlet
-- Wide central turquoise void crossed by 3 spaced stone dash-island pillars.
-- =====================================================================
local function build_a04()
	local p = {}
	-- Submerged dark bed & huge central turquoise reservoir void
	boxSpan(p, 52, 52, 0, -5.8, -4.2, 0, "dark")
	boxSpan(p, 46, 46, 0, -3.0, -1.6, 0, "water", false, 0.30)
	-- Continuous Y=0 perimeter walkway ring (all 4 cardinal ports flat & clear!)
	boxSpan(p, 68, 12, 0, -4.2, 0, -28, "sand")
	boxSpan(p, 68, 12, 0, -4.2, 0, 28, "sand")
	boxSpan(p, 12, 44, -28, -4.2, 0, 0, "sand")
	boxSpan(p, 12, 44, 28, -4.2, 0, 0, "sand")
	-- Inner slate pool coping curbing
	boxSpan(p, 45, 1.4, 0, -0.4, 0.5, -22.2, "slate")
	boxSpan(p, 45, 1.4, 0, -0.4, 0.5, 22.2, "slate")
	boxSpan(p, 1.4, 43, -22.2, -0.4, 0.5, 0, "slate")
	boxSpan(p, 1.4, 43, 22.2, -0.4, 0.5, 0, "slate")
	-- Outer corner stone piers & Mediterranean accents (clear of ports)
	for _, sx in ipairs({ -1, 1 }) do
		for _, sz in ipairs({ -1, 1 }) do
			boxSpan(p, 4.2, 4.2, sx * 30.5, 0, 2.8, sz * 30.5, "stone")
			boxSpan(p, 4.8, 4.8, sx * 30.5, 2.8, 3.4, sz * 30.5, "slate")
		end
	end
	lanternPost(p, -26, 0, -26, 3.8)
	lanternPost(p, 26, 0, 26, 3.8)
	cypress(p, 27.5, 0, -27.5, 6.2)
	cypress(p, -27.5, 0, 27.5, 6.2)

	-- 3 hero stone dash-island pillars crossing diagonally NW -> Center -> SE
	local pillars = {
		{ -11.5, 2.2, -11.5, 7.0, 5.4 },
		{ 0, 5.4, 0, 8.4, 6.6 },
		{ 11.5, 2.2, 11.5, 7.0, 5.4 },
	}
	for i, pl in ipairs(pillars) do
		local x, topY, z, capW, shaftD = pl[1], pl[2], pl[3], pl[4], pl[5]
		-- Submerged fluted cylinder footing
		cylY(p, topY + 2.8, shaftD, x, -4.2, z, "dark")
		-- Stone drum neck
		cylY(p, 1.4, capW * 0.86, x, topY - 2.6, z, "stone")
		-- Flat limestone landing cap (reliable solid Block for bots & sockets!)
		boxSpan(p, capW, capW, x, topY - 1.2, topY, z, "sand")
		-- Brass collar ring underneath cap
		boxSpan(p, capW + 0.6, capW + 0.6, x, topY - 1.6, topY - 1.2, z, "gold")
		-- Subtle glowing cyan edge trim on the center tall hero pillar
		if i == 2 then
			boxSpan(p, capW + 0.3, 0.5, x, topY - 0.5, topY + 0.08, z - capW * 0.48, "accent", false, 0.15)
			boxSpan(p, capW + 0.3, 0.5, x, topY - 0.5, topY + 0.08, z + capW * 0.48, "accent", false, 0.15)
		end
	end
	-- Optional launch pad on NE outer rim vaulting players straight to the tall center pillar
	padVisual(p, 27, 0, -14)
	-- Side decorative water spout arches on outer rim (clear of ports!)
	boxSpan(p, 3.0, 2.0, -23.0, 0, 1.8, -12, "gold")
	boxSpan(p, 0.8, 1.4, -21.2, -1.8, 1.2, -12, "water", false, 0.35)
	boxSpan(p, 3.0, 2.0, 23.0, 0, 1.8, 12, "gold")
	boxSpan(p, 0.8, 1.4, 21.2, -1.8, 1.2, 12, "water", false, 0.35)

	return {
		id = "t2_a04",
		tier = 2,
		style = "aqueduct",
		role = "any",
		name = "Dash Pillar Gauntlet",
		parts = p,
		sockets = {
			{ 0, 5.6, 0 },
			{ -11.5, 2.4, -11.5 },
			{ -27, 0.2, -18 },
		},
		anchors = {},
		pads = {
			{ p = { 27, 0, -14 }, to = { 0, 5.4, 0 }, T = 0.82 },
		},
		landing = { 0, 1.0, 29 },
	}
end

-- =====================================================================
-- t2_a05: Arched Arcade Court
-- Vaulted axis-aligned stone rib arches framing a sunlit inner cistern.
-- =====================================================================
local function build_a05()
	local p = {}
	-- Submerged dark cistern floor & shallow turquoise rills
	boxSpan(p, 48, 48, 0, -5.6, -3.8, 0, "dark")
	boxSpan(p, 42, 42, 0, -2.6, -1.3, 0, "water", false, 0.32)
	-- Wide Y=0 arcade perimeter ring (all 4 cardinal ports flat & clear!)
	boxSpan(p, 68, 14, 0, -4.0, 0, -27, "sand")
	boxSpan(p, 68, 14, 0, -4.0, 0, 27, "sand")
	boxSpan(p, 14, 40, -27, -4.0, 0, 0, "sand")
	boxSpan(p, 14, 40, 27, -4.0, 0, 0, "sand")
	-- Central sunlit cross walkways & center octagon-feel stone plaza
	boxSpan(p, 8, 42, 0, -3.8, 0, 0, "sand")
	boxSpan(p, 42, 8, 0, -3.8, 0, 0, "sand")
	boxSpan(p, 14, 14, 0, -3.8, 0, 0, "stone")
	boxSpan(p, 8, 8, 0, -0.05, 0.05, 0, "sand")
	boxSpan(p, 2.2, 2.2, 0, -0.02, 0.1, 0, "gold")

	-- Twin grand vaulted stone rib arches at Z = -12 and Z = +12 (clear of all ports!)
	for _, sideZ in ipairs({ -1, 1 }) do
		local rz = sideZ * 12
		-- Supporting piers at X = -19 and X = +19
		boxSpan(p, 3.6, 3.6, -19, -3.8, 11.5, rz, "stone")
		boxSpan(p, 3.6, 3.6, 19, -3.8, 11.5, rz, "stone")
		-- Playable flat upper skywalk tie-beam (top Y=12.0, clear 10.5 headroom!)
		boxSpan(p, 42, 4.4, 0, 10.5, 12.0, rz, "sand")
		boxSpan(p, 42.4, 0.7, 0, 11.9, 12.3, rz + sideZ * 2.1, "slate")
		-- Vaulted arch voussoir ribs rising symmetrically from X=±19 to X=0
		rotBox(p, 11.0, 2.2, 2.8, -14.2, 16.0, rz, 0, 0, 42, "stone")
		rotBox(p, 11.0, 2.2, 2.8, 14.2, 16.0, rz, 0, 0, -42, "stone")
		rotBox(p, 10.5, 2.2, 2.8, -6.8, 20.6, rz, 0, 0, 18, "sand")
		rotBox(p, 10.5, 2.2, 2.8, 6.8, 20.6, rz, 0, 0, -18, "sand")
		-- Gold keystone + suspended lantern core below arch crown
		boxSpan(p, 4.4, 3.2, 0, 20.8, 23.6, rz, "gold")
		boxSpan(p, 0.4, 0.4, 0, 17.6, 20.8, rz, "slate")
		boxSpan(p, 1.8, 1.8, 0, 15.8, 17.6, rz, "lantern", false)
	end
	-- Courtyard corner cypress planters (frame sightlines without blocking ports)
	cypress(p, -27.5, 0, -27.5, 7.0)
	cypress(p, 27.5, 0, -27.5, 7.0)
	cypress(p, -27.5, 0, 27.5, 7.0)
	cypress(p, 27.5, 0, 27.5, 7.0)
	-- Launch pads flanking the arcade to reach both elevated rib skywalks (open air arcs!)
	padVisual(p, -14, 0, -26)
	padVisual(p, 14, 0, 26)

	return {
		id = "t2_a05",
		tier = 2,
		style = "aqueduct",
		role = "any",
		name = "Arched Arcade Court",
		parts = p,
		sockets = {
			{ 0, 0.2, 0 },
			{ 0, 12.2, -12 },
			{ 0, 12.2, 12 },
		},
		anchors = {},
		pads = {
			{ p = { -14, 0, -26 }, to = { -14, 12.0, -12 }, T = 0.76 },
			{ p = { 14, 0, 26 }, to = { 14, 12.0, 12 }, T = 0.76 },
		},
		landing = { 0, 1.0, 29 },
	}
end

-- =====================================================================
-- t2_a06: Spiral Canal Basin
-- Stepped L-shaped aqueduct ramp climbing +10 studs to a brass overlook.
-- =====================================================================
local function build_a06()
	local p = {}
	-- Submerged dark floor & wide turquoise central basin
	boxSpan(p, 48, 48, 0, -5.8, -4.4, 0, "dark")
	boxSpan(p, 45, 45, 0, -3.2, -1.8, 0, "water", false, 0.30)
	-- Outer Y=0 flat perimeter ring (all 4 ports flat, clear, & connected!)
	boxSpan(p, 12, 68, -28, -4.4, 0, 0, "sand")
	boxSpan(p, 12, 68, 28, -4.4, 0, 0, "sand")
	boxSpan(p, 44, 12, 0, -4.4, 0, -28, "sand")
	boxSpan(p, 44, 12, 0, -4.4, 0, 28, "sand")
	-- Basin rim slate coping (split lightly so stairs feel recessed)
	boxSpan(p, 44, 1.0, 0, -0.2, 0.45, -22.2, "slate")
	boxSpan(p, 1.0, 44, -22.2, -0.2, 0.45, 0, "slate")
	-- Stepped L-shaped aqueduct canal ramp (SW -> SE -> NE brass overlook!)
	-- Entry landing seamlessly joined to W & S outer decks
	boxSpan(p, 10, 12, -17, -4.4, 0, 16, "sand")
	-- Flight 1 climbing East along Z=15
	boxSpan(p, 8, 8, -8, -4.4, 2.0, 15, "stone")
	boxSpan(p, 8, 8, 0, -4.4, 4.0, 15, "sand")
	boxSpan(p, 8, 8, 8, -4.4, 6.0, 15, "stone")
	boxSpan(p, 8, 10, 15.5, -4.4, 6.0, 14, "sand")
	-- Shallow cascading canal water ribbon running along Flight 1 outer curb
	boxSpan(p, 1.6, 2.0, -8, 1.9, 2.35, 18.2, "water", false, 0.28)
	boxSpan(p, 1.6, 2.0, 0, 3.9, 4.35, 18.2, "water", false, 0.28)
	boxSpan(p, 1.6, 2.0, 8, 5.9, 6.35, 18.2, "water", false, 0.28)
	boxSpan(p, 1.4, 1.0, -12, 0.0, 2.2, 18.2, "water", false, 0.35)
	boxSpan(p, 1.4, 1.0, -4, 2.0, 4.2, 18.2, "water", false, 0.35)
	boxSpan(p, 1.4, 1.0, 4, 4.0, 6.2, 18.2, "water", false, 0.35)
	-- Flight 2 climbing North along X=15.5
	boxSpan(p, 8, 8, 15.5, -4.4, 7.5, 5, "stone")
	boxSpan(p, 8, 9.0, 15.5, -4.4, 9.0, -4.0, "sand")
	-- Supporting slate trim ribs under elevated flights
	boxSpan(p, 8.6, 0.9, 8, 5.1, 6.0, 19.2, "slate")
	boxSpan(p, 0.9, 8.4, 19.6, 6.6, 7.5, 5, "slate")
	boxSpan(p, 0.9, 9.0, 19.6, 8.1, 9.0, -4.0, "slate")
	-- Hero cantilevered brass overlook terrace at NE (+10 studs!)
	boxSpan(p, 14, 10, 11, 8.2, 10.0, -13, "sand")
	boxSpan(p, 14.8, 10.8, 11, 7.4, 8.2, -13, "gold")
	boxSpan(p, 3.6, 3.6, 15, -4.4, 7.4, -15, "dark")
	-- Brass rail + sluice valve on the overlook overlooking the deep basin
	boxSpan(p, 14, 0.9, 11, 10.0, 11.4, -17.6, "gold")
	cylZ(p, 0.7, 3.2, 11, 11.4, -17.6, "gold")
	-- Tumbling cascade curtain spilling from the overlook down into the basin
	boxSpan(p, 5.0, 0.9, 4.6, -2.0, 9.2, -9.2, "water", false, 0.34)
	-- NW Dash return island (12-stud open Dash gap West of the overlook!)
	boxSpan(p, 8, 8, -12, 6.4, 8.0, -12, "sand")
	boxSpan(p, 3.0, 3.0, -12, -4.4, 6.4, -12, "stone")
	boxSpan(p, 8.6, 8.6, -12, 5.8, 6.4, -12, "slate")
	-- Pad on West outer deck launching up to NW island
	padVisual(p, -26, 0, -12)
	-- Warm amber lanterns marking the climb & overlook
	lanternPost(p, -20.5, 0, 19.5, 3.6)
	lanternPost(p, 17.0, 10.0, -17.0, 3.0)
	lanternPost(p, -14.8, 8.0, -14.8, 2.8)
	cypress(p, 28, 0, 27.5, 6.0)

	return {
		id = "t2_a06",
		tier = 2,
		style = "aqueduct",
		role = "any",
		name = "Spiral Canal Basin",
		parts = p,
		sockets = {
			{ 11, 10.2, -13 },
			{ -12, 8.2, -12 },
			{ -27, 0.2, 16 },
		},
		anchors = {},
		pads = {
			{ p = { -26, 0, -12 }, to = { -12, 8.0, -12 }, T = 0.72 },
		},
		landing = { 0, 1.0, 29 },
	}
end

-- =====================================================================
-- t2_a07: Twin Weir Gatehouse
-- Monumental portal frames over flowing troughs with raised observation decks.
-- =====================================================================
local function build_a07()
	local p = {}
	-- Dark submerged trough bed & cross bridge decks at Y=0
	boxSpan(p, 52, 62, 0, -5.6, -4.0, 0, "dark")
	boxSpan(p, 18, 68, 0, -4.0, 0, 0, "sand")
	boxSpan(p, 68, 16, 0, -4.0, 0, 0, "sand")
	-- Flanking recessed turquoise sluice troughs running N-S
	for _, sideX in ipairs({ -1, 1 }) do
		boxSpan(p, 12, 60, sideX * 16.5, -2.6, -1.0, 0, "water", false, 0.30)
		-- Stone retaining curbs along inner edge of main road
		boxSpan(p, 1.2, 22, sideX * 9.5, 0, 0.8, -20, "slate")
		boxSpan(p, 1.2, 22, sideX * 9.5, 0, 0.8, 20, "slate")
		-- Corner pad launch aprons (clear of N/S/E/W ports!)
		boxSpan(p, 10, 10, sideX * 27, -4.0, 0, -24, "stone")
		boxSpan(p, 10, 10, sideX * 27, -4.0, 0, 24, "stone")
		padVisual(p, sideX * 27, 0, -24)
	end
	-- Twin monumental weir gatehouses at Z = -15 and Z = +15
	for _, sideZ in ipairs({ -1, 1 }) do
		local gz = sideZ * 15
		-- 4 tall stone piers clearing the central road X[-7,7] and flowing troughs
		boxSpan(p, 3.6, 4.8, -9.8, -4.0, 11.2, gz, "stone")
		boxSpan(p, 3.6, 4.8, 9.8, -4.0, 11.2, gz, "stone")
		boxSpan(p, 4.2, 4.8, -23.6, -4.0, 11.2, gz, "stone")
		boxSpan(p, 4.2, 4.8, 23.6, -4.0, 11.2, gz, "stone")
		-- Raised transverse observation walkway spanning X[-26, 26], top Y=12.5
		boxSpan(p, 52, 6.2, 0, 11.0, 12.5, gz, "sand")
		-- Slate cornice & outer gilded parapet rail
		boxSpan(p, 52.8, 0.8, 0, 12.4, 13.7, gz + sideZ * 2.9, "slate")
		boxSpan(p, 14, 0.7, 0, 13.7, 14.2, gz + sideZ * 2.9, "gold")
		-- High decorative brass sluice portcullis bars over outer water bays (clear above Y=7.5!)
		boxSpan(p, 11.0, 0.8, -16.7, 10.2, 11.0, gz, "gold")
		boxSpan(p, 11.0, 0.8, 16.7, 10.2, 11.0, gz, "gold")
		boxSpan(p, 0.8, 0.8, -14.2, 7.6, 10.6, gz, "gold")
		boxSpan(p, 0.8, 0.8, -19.2, 7.6, 10.6, gz, "gold")
		boxSpan(p, 0.8, 0.8, 14.2, 7.6, 10.6, gz, "gold")
		boxSpan(p, 0.8, 0.8, 19.2, 7.6, 10.6, gz, "gold")
		-- Gable/lantern finial turrets topping inner gate piers
		boxSpan(p, 4.0, 4.0, -9.8, 12.5, 16.0, gz, "slate")
		boxSpan(p, 1.8, 1.8, -9.8, 16.0, 17.6, gz, "lantern", false)
		boxSpan(p, 4.0, 4.0, 9.8, 12.5, 16.0, gz, "slate")
		boxSpan(p, 1.8, 1.8, 9.8, 16.0, 17.6, gz, "lantern", false)
	end
	-- Continuous high West gallery connecting both observation walkways
	boxSpan(p, 5.2, 24, -22.2, 11.2, 12.5, 0, "stone")
	-- East high Dash balconies extending toward each other (16-stud sky Dash gap!)
	boxSpan(p, 5.2, 4.4, 16.5, 11.2, 12.5, -10.0, "gold")
	boxSpan(p, 5.2, 4.4, 16.5, 11.2, 12.5, 10.0, "gold")

	return {
		id = "t2_a07",
		tier = 2,
		style = "aqueduct",
		role = "any",
		name = "Twin Weir Gatehouse",
		parts = p,
		sockets = {
			{ 0, 0.2, 0 },
			{ 0, 12.7, -15 },
			{ 16.5, 12.7, 15 },
		},
		anchors = {},
		pads = {
			{ p = { -27, 0, -24 }, to = { -22, 12.5, -15 }, T = 0.78 },
			{ p = { 27, 0, -24 }, to = { 22, 12.5, -15 }, T = 0.78 },
		},
		landing = { 0, 1.0, 29 },
	}
end

-- =====================================================================
-- t2_a08: Split Chasm Run
-- Safe West stone arcade lane vs East narrow gold Dash-beam shortcut.
-- =====================================================================
local function build_a08()
	local p = {}
	-- Submerged dark bed & wide turquoise N-S chasm river
	boxSpan(p, 60, 56, 4, -6.0, -4.6, 0, "dark")
	boxSpan(p, 46, 52, 6, -3.5, -2.2, 0, "water", false, 0.30)
	-- Wide North & South port aprons linking all lanes
	boxSpan(p, 46, 12, 0, -4.6, 0, -28, "sand")
	boxSpan(p, 46, 12, 0, -4.6, 0, 28, "sand")
	-- Safe West stone lane (flat Y=0 connecting W, N, and S!)
	boxSpan(p, 13, 44, -14.5, -4.6, 0, 0, "sand")
	boxSpan(p, 13, 18, -27.5, -4.6, 0, 0, "sand")
	-- East outer perimeter connector (keeps E port flat & bot-connected at Y=0!)
	boxSpan(p, 14, 18, 27, -4.6, 0, 0, "sand")
	boxSpan(p, 8, 24, 27, -4.6, 0, -18, "stone")
	boxSpan(p, 8, 24, 27, -4.6, 0, 18, "stone")
	-- Retaining piers under safe West lane
	boxSpan(p, 4.2, 4.2, -14.5, -5.0, -0.5, -12, "dark")
	boxSpan(p, 4.2, 4.2, -14.5, -5.0, -0.5, 12, "dark")
	-- Curb & decorative side spillway waterfalls cascading off the West safe lane
	boxSpan(p, 1.0, 44, -8.3, 0, 0.9, 0, "slate")
	boxSpan(p, 1.4, 7.0, -7.8, 0.0, 0.7, -8, "gold")
	boxSpan(p, 0.7, 6.2, -7.2, -2.6, 0.4, -8, "water", false, 0.35)
	boxSpan(p, 1.4, 7.0, -7.8, 0.0, 0.7, 8, "gold")
	boxSpan(p, 0.7, 6.2, -7.2, -2.6, 0.4, 8, "water", false, 0.35)

	-- Narrow hero Gold Dash-Beam shortcut floating over the chasm (X=10, top Y=2.5)
	-- North & South take-off buttresses (clear 10-11 stud Dash gaps to beam!)
	boxSpan(p, 6.0, 4.5, 10, -4.6, 0, -20.0, "stone")
	boxSpan(p, 6.0, 4.5, 10, -4.6, 0, 20.0, "stone")
	boxSpan(p, 6.4, 0.8, 10, -0.1, 0.25, -18.0, "gold")
	boxSpan(p, 6.4, 0.8, 10, -0.1, 0.25, 18.0, "gold")
	-- Hero beam itself: sleek brushed gold deck + dark spine + cyan underglow
	boxSpan(p, 4.0, 18, 10, 1.4, 2.5, 0, "gold")
	boxSpan(p, 2.2, 16.5, 10, 0.2, 1.4, 0, "dark")
	boxSpan(p, 2.8, 16, 10, -0.1, 0.25, 0, "accent", false, 0.2)
	-- Central support shaft rising from chasm water
	cylY(p, 2.8, 2.6, 10, -4.6, 0, "stone")
	-- Subtle E port step spur inviting players to Dash laterally onto the gold beam
	boxSpan(p, 2.5, 6.0, 19.2, -4.6, 0, 0, "gold")
	-- Overhead framing aqueduct rib arches crossing the chasm at Z = -13 and +13
	for _, gz in ipairs({ -13, 13 }) do
		boxSpan(p, 3.0, 3.0, -9.2, -4.6, 12.2, gz, "stone")
		boxSpan(p, 3.0, 3.0, 25.0, -4.6, 12.2, gz, "stone")
		rotBox(p, 18.2, 1.8, 2.2, -0.5, 15.8, gz, 0, 0, 24, "slate")
		rotBox(p, 18.2, 1.8, 2.2, 16.5, 15.8, gz, 0, 0, -24, "slate")
		boxSpan(p, 3.4, 2.4, 8.0, 18.4, 20.2, gz, "gold")
	end
	-- Warm lanterns framing the safe lane and north takeoff
	lanternPost(p, -19.5, 0, -14, 3.8)
	lanternPost(p, -19.5, 0, 14, 3.8)
	lanternPost(p, 14.5, 0, -23.5, 3.6)
	padVisual(p, 10, 0, -24)

	return {
		id = "t2_a08",
		tier = 2,
		style = "aqueduct",
		role = "any",
		name = "Split Chasm Run",
		parts = p,
		sockets = {
			{ 10, 2.7, 0 },
			{ -14.5, 0.2, 0 },
			{ 27, 0.2, -24 },
		},
		anchors = {},
		pads = {
			{ p = { 10, 0, -24 }, to = { 10, 2.5, -4 }, T = 0.68 },
		},
		landing = { 0, 1.0, 29 },
	}
end

-- =====================================================================
-- t2_a09: Waterfall Cistern
-- Grand elevated back trough pouring twin cyan water curtains into lower pools.
-- =====================================================================
local function build_a09()
	local p = {}
	-- Submerged dark floor spanning north cisterns
	boxSpan(p, 62, 34, 0, -5.8, -4.4, -15, "dark")
	-- Cross walkways at Y=0 (all 4 cardinal ports flat, clear, & wide!)
	boxSpan(p, 16, 68, 0, -4.4, 0, 0, "sand")
	boxSpan(p, 68, 16, 0, -4.4, 0, 0, "sand")
	-- Sunny South corner terraces (keeps South readable & frames the foreground!)
	boxSpan(p, 22, 22, -20, -4.4, 0, 20, "stone")
	boxSpan(p, 22, 22, 20, -4.4, 0, 20, "stone")
	-- Elevated sunny limestone overlook dais on SE terrace (Y=2.0)
	boxSpan(p, 10, 10, 20, 0, 2.0, 20, "sand")
	boxSpan(p, 10.6, 10.6, 20, 0, 0.6, 20, "slate")
	-- Recessed deep lower turquoise cistern pools flanking the N causeway
	boxSpan(p, 21, 20, -19.5, -3.2, -1.6, -18, "water", false, 0.30)
	boxSpan(p, 21, 20, 19.5, -3.2, -1.6, -18, "water", false, 0.30)
	-- Back launch aprons along North outer rim (completely clear of N port X[-8,8]!)
	boxSpan(p, 14, 10, -21, -4.4, 0, -29, "sand")
	boxSpan(p, 14, 10, 21, -4.4, 0, -29, "sand")
	padVisual(p, -21, 0, -28)
	padVisual(p, 21, 0, -28)

	-- Grand high aqueduct headwall trough at Z=-17 (underside Y=14.6 > 14 port height!)
	boxSpan(p, 58, 7.2, 0, 14.6, 16.2, -17, "stone")
	boxSpan(p, 58.8, 1.0, 0, 14.6, 15.6, -13.1, "slate")
	boxSpan(p, 58.8, 1.0, 0, 14.6, 15.6, -20.9, "slate")
	-- Flowing shallow turquoise water crowning the upper aqueduct channel
	boxSpan(p, 54, 4.6, 0, 16.2, 16.9, -17, "water", false, 0.30)
	-- Subtle low brass weir lip on south drop edge (cuts open over waterfall bays)
	boxSpan(p, 16, 0.8, 0, 16.2, 17.2, -13.6, "gold")
	-- Support stone piers standing clear of N/E/W ports & central corridor
	for _, px in ipairs({ -26.5, -10.5, 10.5, 26.5 }) do
		boxSpan(p, 3.8, 4.4, px, -4.4, 14.6, -17, "stone")
		boxSpan(p, 4.6, 5.2, px, -4.8, -0.8, -17, "dark")
	end
	-- Twin dramatic vertical cyan waterfall curtains + translucent splash foam!
	for _, sx in ipairs({ -1, 1 }) do
		boxSpan(p, 11.4, 1.0, sx * 18.5, -1.8, 16.7, -13.0, "water", false, 0.32)
		boxSpan(p, 12.2, 3.4, sx * 18.5, -1.65, -1.15, -11.6, "glass", false, 0.42)
		-- Brass side sluice valve framing the upper crest drop
		cylZ(p, 0.7, 3.4, sx * 10.5, 17.4, -13.4, "gold")
		-- Forecourt lantern flanking the lower splash pool
		lanternPost(p, sx * 9.8, 0, -9.2, 3.6)
	end
	-- Mediterranean foreground cypress trees + warm lanterns flanking the South plaza
	cypress(p, -21, 0, 21, 7.8)
	cypress(p, -14.5, 0, 27, 5.4)
	lanternPost(p, 10.2, 0, 23.5, 3.8)
	-- Central brass drainage inlay marking the Y=0 cross-plaza
	boxSpan(p, 7.6, 7.6, 0, -0.05, 0.06, 0, "slate")
	cylY(p, 0.14, 4.0, 0, -0.04, 0, "gold")

	return {
		id = "t2_a09",
		tier = 2,
		style = "aqueduct",
		role = "any",
		name = "Waterfall Cistern",
		parts = p,
		sockets = {
			{ 0, 0.2, 0 },
			{ 0, 16.4, -17 },
			{ 20, 2.2, 20 },
		},
		anchors = {},
		pads = {
			{ p = { -21, 0, -28 }, to = { -18.5, 16.2, -17 }, T = 0.82 },
			{ p = { 21, 0, -28 }, to = { 18.5, 16.2, -17 }, T = 0.82 },
		},
		landing = { 0, 1.0, 29 },
	}
end

return {
	build_a01(),
	build_a02(),
	build_a03(),
	build_a04(),
	build_a05(),
	build_a06(),
	build_a07(),
	build_a08(),
	build_a09(),
}
