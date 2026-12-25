-- Tier 1 Modular Block Presets: Pack B ("basin" / Sunlit Harbor Basin)
-- 9 pure-data mini-level presets (t1_b01..t1_b09), 68x68 footprint, Y=0 cardinal ports.
-- Compatible with Roblox Luau and standard Lua 5.1+ validators.

local function round2(n)
	return math.floor(n * 100 + 0.5) / 100
end

local function part(sx, sy, sz, x, y, z, m, s, rx, ry, rz, c, tr)
	local t = {
		sz = { round2(sx), round2(sy), round2(sz) },
		p = { round2(x), round2(y), round2(z) },
		m = m,
	}
	if s and s ~= "Block" then t.s = s end
	if rx and (rx ~= 0 or (ry and ry ~= 0) or (rz and rz ~= 0)) then
		t.r = { rx, ry or 0, rz or 0 }
	end
	if c == false then t.c = false end
	if tr and tr ~= 0 then t.tr = tr end
	return t
end

-- Unrotated solid block helper (top surface = yTop)
local function blk(sx, sy, sz, x, yTop, z, m, c, tr)
	return part(sx, sy, sz, x, yTop - sy * 0.5, z, m, "Block", nil, nil, nil, c, tr)
end

-- Rotated block helper (center at x, y, z)
local function rblk(sx, sy, sz, x, y, z, rx, ry, rz, m, c, tr)
	return part(sx, sy, sz, x, y, z, m, "Block", rx, ry, rz, c, tr)
end

-- Upright cylinder helper (axis rotated X -> Y; height=h, diameter=d, bottom at yBot)
local function ucyl(h, d, x, yBot, z, m, c, tr)
	return part(h, d, d, x, yBot + h * 0.5, z, m, "Cyl", 0, 0, 90, c, tr)
end

-- Horizontal cylinder wheel (axis along X)
local function xcyl(w, d, x, y, z, m, c)
	return part(w, d, d, x, y, z, m, "Cyl", nil, nil, nil, c)
end

-- Ball helper (center at x, y, z)
local function ball(d, x, y, z, m, c, tr)
	return part(d, d, d, x, y, z, m, "Ball", nil, nil, nil, c, tr)
end

-- Wedge helper (center at x, y, z)
local function wdg(sx, sy, sz, x, y, z, ry, m)
	return part(sx, sy, sz, x, y, z, m, "Wedge", 0, ry or 0, 0)
end

-- Append a list of helper-emitted parts into target array
local function push(dst, ...)
	local items = { ... }
	for i = 1, #items do
		dst[#dst + 1] = items[i]
	end
end

-- Reusable Mediterranean cypress planter (3 parts: stone box + 2 leaf tiers)
local function addCypress(dst, x, yBase, z, scale)
	local sc = scale or 1
	local bw = 4.6 * sc
	local bh = 1.6 * sc
	push(dst,
		blk(bw, bh, bw, x, yBase + bh, z, "stone"),
		ucyl(3.8 * sc, 3.2 * sc, x, yBase + bh, z, "leaf", false),
		ucyl(3.4 * sc, 2.0 * sc, x, yBase + bh + 3.4 * sc, z, "leaf", false)
	)
end

-- Reusable standing harbor lantern post (2 parts: pedestal + glowing core)
local function addPostLantern(dst, x, yBase, z, h)
	local ph = h or 3.2
	push(dst,
		blk(0.9, ph, 0.9, x, yBase + ph, z, "dark"),
		part(1.0, 1.0, 1.0, x, yBase + ph + 0.5, z, "lantern", "Ball", nil, nil, nil, false)
	)
end

-- Reusable barrel with metal hoop (2 parts)
local function addBarrel(dst, x, yBase, z)
	push(dst,
		ucyl(2.8, 2.1, x, yBase, z, "wood"),
		ucyl(0.32, 2.24, x, yBase + 1.24, z, "metal")
	)
end

local blocks = {}

--------------------------------------------------------------------------------
-- t1_b01: Cypress Amphitheater
-- Semicircular stepped limestone seating encircling a sunken brass dais.
--------------------------------------------------------------------------------
do
	local p = {}
	-- Floor framing a 20x20 sunken central pit (top=0 outside, top=-1.2 inside)
	push(p,
		blk(68, 4, 24, 0, 0, -22, "sand"),
		blk(68, 4, 24, 0, 0, 22, "sand"),
		blk(24, 4, 20, -22, 0, 0, "sand"),
		blk(24, 4, 20, 22, 0, 0, "sand"),
		blk(20, 2.8, 20, 0, -1.2, 0, "stone"),
		-- Sunken brass circular dais inside pit (top = -0.8)
		ucyl(0.4, 13.0, 0, -1.2, 0, "gold"),
		-- Dark slate pit coping curbs
		blk(20.4, 0.25, 1.2, 0, 0.25, -10.6, "slate"),
		blk(20.4, 0.25, 1.2, 0, 0.25, 10.6, "slate"),
		blk(1.2, 0.25, 20.0, -10.6, 0.25, 0, "slate"),
		blk(1.2, 0.25, 20.0, 10.6, 0.25, 0, "slate")
	)
	-- NW stepped semicircular seating arc (tiers rising to Y=6.0)
	push(p,
		blk(14, 2.0, 5, -17, 2.0, -12.5, "sand"),
		blk(14, 4.0, 5, -17, 4.0, -17.5, "stone"),
		blk(16, 6.0, 6, -18, 6.0, -22.5, "sand"),
		rblk(10, 2.0, 4.5, -11.5, 1.0, -12.5, 0, 42, 0, "sand"),
		blk(16, 1.5, 1.2, -18, 7.5, -24.9, "slate")
	)
	-- NE stepped semicircular seating arc (mirrored)
	push(p,
		blk(14, 2.0, 5, 17, 2.0, -12.5, "sand"),
		blk(14, 4.0, 5, 17, 4.0, -17.5, "stone"),
		blk(16, 6.0, 6, 18, 6.0, -22.5, "sand"),
		rblk(10, 2.0, 4.5, 11.5, 1.0, -12.5, 0, -42, 0, "sand"),
		blk(16, 1.5, 1.2, 18, 7.5, -24.9, "slate")
	)
	-- SW and SE low curved benches flanking the S promenade
	push(p,
		rblk(11, 1.6, 3.2, -16.5, 0.8, 15.5, 0, -35, 0, "sand"),
		rblk(11, 1.6, 3.2, 16.5, 0.8, 15.5, 0, 35, 0, "sand"),
		blk(3.2, 2.4, 3.2, -23.5, 2.4, 10.5, "stone"),
		blk(3.2, 2.4, 3.2, 23.5, 2.4, 10.5, "stone")
	)
	-- Sculptural corner cypress trees + lanterns framing pit corners
	addCypress(p, -26.5, 0, 23.5, 1.0)
	addCypress(p, 26.5, 0, 23.5, 1.0)
	addCypress(p, -27.5, 0, -13.5, 0.9)
	addCypress(p, 27.5, 0, -13.5, 0.9)
	addPostLantern(p, -10.8, 0, -10.8, 3.4)
	addPostLantern(p, 10.8, 0, -10.8, 3.4)
	addPostLantern(p, -10.8, 0, 10.8, 2.6)
	addPostLantern(p, 10.8, 0, 10.8, 2.6)

	blocks[#blocks + 1] = {
		id = "t1_b01",
		tier = 1,
		style = "basin",
		role = "any",
		name = "Cypress Amphitheater",
		parts = p,
		sockets = {
			{ 0, -0.6, 0 },
			{ -18, 6.2, -22 },
			{ 18, 6.2, -22 },
		},
		anchors = {},
		landing = { 0, 1.0, 18 },
	}
end

--------------------------------------------------------------------------------
-- t1_b02: Drydock Skiff Slip
-- Timber cradle with a miniature moored harbor boat and raised NW quay deck.
--------------------------------------------------------------------------------
do
	local p = {}
	-- Floor framing a 26x28 sunken drydock slip (X[-13,13], Z[-14,14])
	push(p,
		blk(68, 4, 20, 0, 0, -24, "sand"),
		blk(68, 4, 20, 0, 0, 24, "sand"),
		blk(21, 4, 28, -23.5, 0, 0, "sand"),
		blk(21, 4, 28, 23.5, 0, 0, "sand"),
		blk(26, 1.6, 28, 0, -2.4, 0, "stone"),
		blk(26, 1.4, 28, 0, -1.0, 0, "water", false, 0.32),
		-- Slip timber keel cradle cross-beams
		blk(22, 0.5, 1.8, 0, -0.3, -8.5, "wood"),
		blk(22, 0.5, 1.8, 0, -0.3, -1.0, "wood"),
		blk(22, 0.5, 1.8, 0, -0.3, 6.5, "wood")
	)
	-- Miniature wooden harbor skiff oriented N-S in the slip
	push(p,
		blk(9.0, 2.2, 14.0, 0, 1.2, -1.0, "wood"),
		wdg(9.0, 2.2, 4.6, 0, 0.1, -10.3, 0, "wood"),
		wdg(9.0, 2.2, 4.6, 0, 0.1, 8.3, 180, "wood"),
		blk(0.7, 0.9, 14.0, -4.15, 2.1, -1.0, "dark"),
		blk(0.7, 0.9, 14.0, 4.15, 2.1, -1.0, "dark"),
		blk(7.6, 0.35, 1.8, 0, 1.55, 2.8, "wood"),
		blk(7.6, 0.35, 1.8, 0, 1.55, -5.0, "wood"),
		ucyl(12.2, 0.9, 0, 1.2, -1.5, "wood"),
		blk(7.8, 0.5, 0.5, 0, 11.4, -1.5, "wood"),
		blk(6.8, 1.1, 0.95, 0, 10.6, -1.5, "sand"),
		ball(1.0, 0, 13.8, -1.5, "gold"),
		blk(0.36, 1.4, 0.36, 0, 2.2, -8.3, "dark"),
		ball(0.95, 0, 2.6, -8.3, "lantern", false)
	)
	-- Dock pilings along the slip rim
	push(p,
		ucyl(3.8, 1.4, -13.4, -1.0, -10.5, "wood"),
		ucyl(3.8, 1.4, 13.4, -1.0, -10.5, "wood"),
		ucyl(3.8, 1.4, -13.4, -1.0, 10.5, "wood"),
		ucyl(3.8, 1.4, 13.4, -1.0, 10.5, "wood")
	)
	-- Raised NW timber quay balcony (top=6.0, clear of N and W ports)
	push(p,
		blk(1.6, 5.4, 1.6, -24.5, 5.4, -22.5, "wood"),
		blk(1.6, 5.4, 1.6, -15.5, 5.4, -22.5, "wood"),
		blk(1.6, 5.4, 1.6, -24.5, 5.4, -12.5, "wood"),
		blk(1.6, 5.4, 1.6, -15.5, 5.4, -12.5, "wood"),
		blk(12.0, 0.7, 13.0, -20.0, 6.0, -17.5, "wood"),
		blk(12.0, 1.0, 0.8, -20.0, 7.0, -23.6, "slate"),
		-- Step blocks climbing from E/S onto quay
		blk(3.8, 2.0, 3.8, -12.0, 2.0, -19.5, "sand"),
		blk(3.8, 4.0, 3.8, -12.0, 4.0, -15.5, "sand")
	)
	-- NE cargo deck (top=4.0) + mooring barrels & harbor lanterns
	push(p,
		blk(11.0, 4.0, 11.0, 20.5, 4.0, -18.5, "sand"),
		blk(11.4, 0.35, 11.4, 20.5, 3.8, -18.5, "slate"),
		blk(3.4, 2.0, 3.4, 13.3, 2.0, -18.5, "wood")
	)
	addBarrel(p, 18.0, 0, 20.0)
	addBarrel(p, 20.6, 0, 20.0)
	addPostLantern(p, -15.2, 6.0, -12.2, 2.8)
	addPostLantern(p, 15.0, 0, 15.0, 3.2)

	blocks[#blocks + 1] = {
		id = "t1_b02",
		tier = 1,
		style = "basin",
		role = "any",
		name = "Drydock Skiff Slip",
		parts = p,
		sockets = {
			{ 0, 1.4, 0.2 },
			{ -20.0, 6.2, -17.5 },
			{ 20.5, 4.2, -18.5 },
		},
		anchors = {},
		landing = { 0, 1.0, 22 },
	}
end

--------------------------------------------------------------------------------
-- t1_b03: Four-Pillar Cistern
-- Shallow corner pools surrounding a pillared stone island with boost pad to roof.
--------------------------------------------------------------------------------
do
	local p = {}
	-- Zero-overlap floor frame with 4 corner pools (20x20 each)
	push(p,
		blk(68, 2.0, 68, 0, -2.2, 0, "stone"),
		blk(68, 2.2, 7, 0, 0, -30.5, "sand"),
		blk(68, 2.2, 7, 0, 0, 30.5, "sand"),
		blk(7, 2.2, 54, -30.5, 0, 0, "sand"),
		blk(7, 2.2, 54, 30.5, 0, 0, "sand"),
		blk(14, 2.2, 54, 0, 0, 0, "sand"),
		blk(20, 2.2, 14, -17, 0, 0, "sand"),
		blk(20, 2.2, 14, 17, 0, 0, "sand"),
		blk(20, 1.5, 20, -17, -0.7, -17, "water", false, 0.34),
		blk(20, 1.5, 20, 17, -0.7, -17, "water", false, 0.34),
		blk(20, 1.5, 20, -17, -0.7, 17, "water", false, 0.34),
		blk(20, 1.5, 20, 17, -0.7, 17, "water", false, 0.34),
		-- Corner stepping stones inside the 4 pools
		blk(4.4, 2.4, 4.4, -17, 0.2, -17, "sand"),
		blk(4.4, 2.4, 4.4, 17, 0.2, -17, "sand"),
		blk(4.4, 2.4, 4.4, -17, 0.2, 17, "sand"),
		blk(4.4, 2.4, 4.4, 17, 0.2, 17, "sand")
	)
	-- Central raised island (top=2.0) + 4 entry steps
	push(p,
		blk(14, 2.0, 14, 0, 2.0, 0, "sand"),
		blk(6.0, 1.0, 2.0, 0, 1.0, -8.0, "stone"),
		blk(6.0, 1.0, 2.0, 0, 1.0, 8.0, "stone"),
		blk(2.0, 1.0, 6.0, -8.0, 1.0, 0, "stone"),
		blk(2.0, 1.0, 6.0, 8.0, 1.0, 0, "stone")
	)
	-- Four monumental corner pillars + gold capitals
	local corners = { { -6.0, -6.0 }, { 6.0, -6.0 }, { -6.0, 6.0 }, { 6.0, 6.0 } }
	for _, c in ipairs(corners) do
		push(p,
			blk(2.0, 7.0, 2.0, c[1], 9.0, c[2], "sand"),
			blk(2.8, 0.5, 2.8, c[1], 9.5, c[2], "gold")
		)
	end
	-- Overhead arch ring + cistern roof terrace (top=11.0)
	push(p,
		blk(1.8, 0.8, 10.0, -6.0, 10.3, 0, "stone"),
		blk(1.8, 0.8, 10.0, 6.0, 10.3, 0, "stone"),
		blk(10.0, 0.8, 1.8, 0, 10.3, -6.0, "stone"),
		blk(10.0, 0.8, 1.8, 0, 10.3, 6.0, "stone"),
		blk(15.6, 0.7, 15.6, 0, 11.0, 0, "sand"),
		-- Roof corner balusters + lanterns
		blk(1.0, 1.0, 1.0, -6.8, 12.0, -6.8, "gold"),
		blk(1.0, 1.0, 1.0, 6.8, 12.0, -6.8, "gold"),
		blk(1.0, 1.0, 1.0, -6.8, 12.0, 6.8, "gold"),
		blk(1.0, 1.0, 1.0, 6.8, 12.0, 6.8, "gold"),
		ball(0.95, -6.8, 12.42, -6.8, "lantern", false),
		ball(0.95, 6.8, 12.42, -6.8, "lantern", false),
		ball(0.95, -6.8, 12.42, 6.8, "lantern", false),
		ball(0.95, 6.8, 12.42, 6.8, "lantern", false),
		-- Small center island brass pedestal rim
		blk(4.6, 0.6, 4.6, 0, 2.6, 0, "gold")
	)

	blocks[#blocks + 1] = {
		id = "t1_b03",
		tier = 1,
		style = "basin",
		role = "any",
		name = "Four-Pillar Cistern",
		parts = p,
		sockets = {
			{ 0, 2.8, 0 },
			{ 0, 11.2, 0 },
			{ 17, 0.4, -17 },
		},
		pads = {
			{ p = { 0, 0.2, -17 }, to = { 0, 11.2, 0 }, T = 0.72 },
		},
		anchors = {},
		landing = { 0, 1.0, 20 },
	}
end

--------------------------------------------------------------------------------
-- t1_b04: Stepped Ziggurat Plaza
-- 4-tier sunlit limestone pyramid climbable from all ports with corner cypresses.
--------------------------------------------------------------------------------
do
	local p = {}
	-- Base plaza + 4 concentric ziggurat tiers (2.5 stud step each, summit top=10.0)
	push(p,
		blk(68, 4, 68, 0, 0, 0, "sand"),
		blk(40, 2.5, 40, 0, 2.5, 0, "sand"),
		blk(40.4, 0.35, 40.4, 0, 2.32, 0, "slate"),
		blk(28, 2.5, 28, 0, 5.0, 0, "sand"),
		blk(28.4, 0.35, 28.4, 0, 4.82, 0, "gold"),
		blk(18, 2.5, 18, 0, 7.5, 0, "sand"),
		blk(18.4, 0.35, 18.4, 0, 7.32, 0, "slate"),
		blk(10, 2.5, 10, 0, 10.0, 0, "sand"),
		-- Cardinal entry step treads
		blk(8.0, 1.25, 2.6, 0, 1.25, -21.3, "stone"),
		blk(8.0, 1.25, 2.6, 0, 1.25, 21.3, "stone"),
		blk(2.6, 1.25, 8.0, -21.3, 1.25, 0, "stone"),
		blk(2.6, 1.25, 8.0, 21.3, 1.25, 0, "stone"),
		-- Summit brass altar dais
		blk(4.6, 0.5, 4.6, 0, 10.5, 0, "gold")
	)
	-- Tier 1 corner lantern plinths
	local t1c = { { -18.2, -18.2 }, { 18.2, -18.2 }, { -18.2, 18.2 }, { 18.2, 18.2 } }
	for _, c in ipairs(t1c) do
		push(p,
			blk(2.4, 1.4, 2.4, c[1], 3.9, c[2], "stone"),
			ball(1.0, c[1], 4.35, c[2], "lantern", false)
		)
	end
	-- Tier 2 corner brass bollards
	local t2c = { { -13.2, -13.2 }, { 13.2, -13.2 }, { -13.2, 13.2 }, { 13.2, 13.2 } }
	for _, c in ipairs(t2c) do
		push(p, blk(1.4, 1.6, 1.4, c[1], 6.6, c[2], "gold"))
	end
	-- Summit corner finials + glowing amber lantern tips
	local sc = { { -4.2, -4.2 }, { 4.2, -4.2 }, { -4.2, 4.2 }, { 4.2, 4.2 } }
	for _, c in ipairs(sc) do
		push(p,
			blk(1.1, 1.8, 1.1, c[1], 11.8, c[2], "stone"),
			ball(0.85, c[1], 12.15, c[2], "lantern", false)
		)
	end
	-- Outer plaza corner cypress trees
	addCypress(p, -26.5, 0, -26.5, 1.0)
	addCypress(p, 26.5, 0, -26.5, 1.0)
	addCypress(p, -26.5, 0, 26.5, 1.0)
	addCypress(p, 26.5, 0, 26.5, 1.0)

	blocks[#blocks + 1] = {
		id = "t1_b04",
		tier = 1,
		style = "basin",
		role = "any",
		name = "Stepped Ziggurat Plaza",
		parts = p,
		sockets = {
			{ 0, 10.7, 0 },
			{ -11.5, 5.2, 4.5 },
			{ 11.5, 5.2, -4.5 },
		},
		anchors = {},
		landing = { 0, 1.0, 26 },
	}
end

--------------------------------------------------------------------------------
-- t1_b05: Brass Astrolabe Lawn
-- Lush corner garden beds, cypresses, inlaid brass compass ring, NE balcony.
--------------------------------------------------------------------------------
do
	local p = {}
	-- Base limestone plaza + inlaid brass/slate compass star
	push(p,
		blk(68, 4, 68, 0, 0, 0, "sand"),
		rblk(17.0, 0.12, 17.0, 0, 0.06, 0, 0, 45, 0, "slate"),
		blk(15.2, 0.13, 15.2, 0, 0.065, 0, "gold"),
		rblk(11.4, 0.15, 11.4, 0, 0.075, 0, 0, 45, 0, "sand"),
		blk(24.0, 0.16, 1.1, 0, 0.08, 0, "gold"),
		blk(1.1, 0.16, 24.0, 0, 0.08, 0, "gold"),
		blk(3.8, 0.5, 3.8, 0, 0.5, 0, "gold"),
		blk(2.0, 0.16, 2.0, 0, 0.62, 0, "lantern", false)
	)
	-- Three solid-curbed corner lawn beds (NW, SW, SE)
	push(p,
		blk(14, 0.6, 14, -19.5, 0.6, -19.5, "stone"),
		blk(12.4, 0.3, 12.4, -19.5, 0.72, -19.5, "leaf", false),
		blk(14, 0.6, 14, -19.5, 0.6, 19.5, "stone"),
		blk(12.4, 0.3, 12.4, -19.5, 0.72, 19.5, "leaf", false),
		blk(14, 0.6, 14, 19.5, 0.6, 19.5, "stone"),
		blk(12.4, 0.3, 12.4, 19.5, 0.72, 19.5, "leaf", false)
	)
	-- Tall cypress trees & sculpted shrubs inside the lawn beds
	push(p,
		ucyl(2.2, 1.0, -21.0, 0.6, -21.0, "wood"),
		ucyl(4.4, 3.4, -21.0, 2.4, -21.0, "leaf", false),
		ucyl(4.0, 2.1, -21.0, 6.2, -21.0, "leaf", false),
		ucyl(2.2, 1.0, 21.0, 0.6, 21.0, "wood"),
		ucyl(4.2, 3.2, 21.0, 2.4, 21.0, "leaf", false),
		ucyl(3.8, 2.0, 21.0, 6.0, 21.0, "leaf", false),
		ball(3.6, -22.5, 2.0, 22.5, "leaf", false),
		ball(2.8, -16.2, 1.6, 22.8, "leaf", false)
	)
	-- Two low stone garden benches framing the lawn
	push(p,
		blk(7.0, 1.5, 2.0, -14.5, 1.5, 10.5, "sand"),
		blk(7.0, 1.5, 2.0, 14.5, 1.5, 10.5, "sand")
	)
	-- Elevated NE colonnade side balcony (top=7.5, clear of N and E ports)
	push(p,
		blk(1.8, 6.8, 1.8, 12.2, 6.8, -24.8, "sand"),
		blk(1.8, 6.8, 1.8, 24.8, 6.8, -24.8, "sand"),
		blk(1.8, 6.8, 1.8, 12.2, 6.8, -12.2, "sand"),
		blk(1.8, 6.8, 1.8, 24.8, 6.8, -12.2, "sand"),
		blk(15.0, 0.8, 15.0, 18.5, 7.5, -18.5, "sand"),
		blk(1.0, 1.2, 9.0, 25.5, 8.7, -18.5, "stone"),
		blk(9.0, 1.2, 1.0, 18.5, 8.7, -25.5, "stone"),
		blk(1.4, 1.6, 1.4, 11.7, 9.1, -11.7, "gold"),
		blk(1.4, 1.6, 1.4, 25.3, 9.1, -11.7, "gold"),
		-- Step plinths leading up from the W edge
		blk(3.4, 2.5, 3.4, 9.2, 2.5, -21.0, "stone"),
		blk(3.4, 5.0, 3.4, 9.2, 5.0, -16.0, "stone"),
		-- Decorative mini brass sun-orb pedestal on balcony corner
		blk(1.6, 1.8, 1.6, 22.8, 9.3, -22.8, "gold"),
		ball(1.5, 22.8, 10.0, -22.8, "gold")
	)
	addPostLantern(p, -13.6, 0.6, 13.6, 2.8)
	addPostLantern(p, 11.7, 7.5, -25.3, 3.6)

	blocks[#blocks + 1] = {
		id = "t1_b05",
		tier = 1,
		style = "basin",
		role = "any",
		name = "Brass Astrolabe Lawn",
		parts = p,
		sockets = {
			{ 0, 0.7, 0 },
			{ 18.5, 7.7, -18.5 },
			{ -17.5, 0.8, 16.5 },
		},
		anchors = {},
		landing = { 0, 1.0, 22 },
	}
end

--------------------------------------------------------------------------------
-- t1_b06: Harbour Crane Landing
-- Wooden cargo winch hoisting a crate over a SE water basin beside barrels & deck.
--------------------------------------------------------------------------------
do
	local p = {}
	-- Floor framing SE 12x12 mooring basin (X[11,23], Z[11,23])
	push(p,
		blk(45, 4, 68, -11.5, 0, 0, "sand"),
		blk(23, 4, 45, 22.5, 0, -11.5, "sand"),
		blk(23, 4, 11, 22.5, 0, 28.5, "sand"),
		blk(11, 4, 12, 28.5, 0, 17, "sand"),
		blk(12, 2.0, 12, 17, -2.0, 17, "stone"),
		blk(12, 1.2, 12, 17, -0.8, 17, "water", false, 0.32),
		blk(12.4, 0.8, 0.8, 17, 0.8, 10.7, "wood"),
		blk(0.8, 0.8, 12.4, 23.3, 0.8, 17, "wood")
	)
	-- Working timber harbour crane perched at (17, 0, 9.2) facing South over basin
	push(p,
		blk(4.6, 1.6, 4.6, 17, 1.6, 9.2, "stone"),
		blk(1.7, 14.0, 1.7, 17, 15.6, 9.2, "wood"),
		blk(2.6, 2.2, 2.0, 17, 3.8, 8.2, "dark"),
		rblk(1.1, 1.1, 8.8, 17, 13.8, 13.1, -22, 0, 0, "wood"),
		rblk(0.75, 0.75, 8.5, 17, 10.0, 11.15, -63, 0, 0, "wood"),
		xcyl(0.6, 2.0, 17, 15.4, 17.0, "metal"),
		blk(0.24, 9.5, 0.24, 17, 15.4, 17.0, "metal"),
		blk(4.2, 3.4, 4.2, 17, 5.9, 17.0, "wood"),
		blk(4.4, 0.4, 4.4, 17, 4.4, 17.0, "metal")
	)
	-- Elevated NW foreman's tally deck (top=6.5, clear of N and W ports)
	push(p,
		blk(1.6, 5.9, 1.6, -24.0, 5.9, -24.0, "wood"),
		blk(1.6, 5.9, 1.6, -12.0, 5.9, -24.0, "wood"),
		blk(1.6, 5.9, 1.6, -24.0, 5.9, -12.0, "wood"),
		blk(1.6, 5.9, 1.6, -12.0, 5.9, -12.0, "wood"),
		blk(14.0, 0.7, 14.0, -18.0, 6.5, -18.0, "wood"),
		blk(14.0, 1.0, 0.9, -18.0, 7.5, -24.55, "slate"),
		blk(0.9, 1.0, 14.0, -24.55, 7.5, -18.0, "slate"),
		blk(3.6, 2.2, 3.6, -9.2, 2.2, -18.5, "wood"),
		blk(3.6, 4.4, 3.6, -9.2, 4.4, -14.2, "wood")
	)
	addPostLantern(p, -11.8, 6.5, -11.8, 2.8)
	-- SW timber pallet, stacked crates & hooped oak barrels
	push(p,
		blk(7.6, 0.4, 7.6, -18.5, 0.4, 17.5, "wood"),
		blk(3.4, 3.4, 3.4, -20.2, 3.8, 19.0, "wood"),
		blk(3.0, 2.8, 3.0, -15.8, 3.2, 19.2, "wood")
	)
	addBarrel(p, -19.8, 0.4, 15.2)
	addBarrel(p, -17.0, 0.4, 15.2)
	addBarrel(p, -14.4, 0.4, 15.6)
	-- NE mooring bollards, spare crate & corner lantern
	push(p,
		ucyl(2.2, 1.3, 21.0, 0, -22.0, "dark"),
		ucyl(2.2, 1.3, 24.5, 0, -18.5, "dark"),
		blk(3.2, 2.8, 3.2, 18.0, 2.8, -17.5, "wood")
	)
	addPostLantern(p, 26.0, 0, -12.0, 3.4)

	blocks[#blocks + 1] = {
		id = "t1_b06",
		tier = 1,
		style = "basin",
		role = "any",
		name = "Harbour Crane Landing",
		parts = p,
		sockets = {
			{ 17, 6.1, 17 },
			{ -18.0, 6.7, -18.0 },
			{ -20.2, 4.0, 19.0 },
		},
		anchors = {},
		landing = { 0, 1.0, 20 },
	}
end

--------------------------------------------------------------------------------
-- t1_b07: Double Bridge Lagoon
-- Parallel narrow timber bridges flanking a central slate-roofed island gazebo.
--------------------------------------------------------------------------------
do
	local p = {}
	-- Outer promenade decks framing central 44x42 turquoise lagoon
	push(p,
		blk(68, 2.0, 13, 0, 0, -27.5, "sand"),
		blk(68, 2.0, 13, 0, 0, 27.5, "sand"),
		blk(12, 2.0, 42, -28, 0, 0, "sand"),
		blk(12, 2.0, 42, 28, 0, 0, "sand"),
		blk(44, 2.0, 42, 0, -2.0, 0, "stone"),
		blk(44, 1.2, 42, 0, -0.8, 0, "water", false, 0.32),
		-- Parallel N-S timber footbridges (X=-12.5 and X=+12.5, top=0.4)
		blk(5.0, 0.8, 42.0, -12.5, 0.4, 0, "wood"),
		blk(5.0, 0.8, 42.0, 12.5, 0.4, 0, "wood"),
		-- E-W connector segments linking ports -> bridges -> center island (zero overlap)
		blk(7.0, 0.8, 10.0, -18.5, 0.4, 0, "wood"),
		blk(3.0, 0.8, 10.0, -8.5, 0.4, 0, "wood"),
		blk(3.0, 0.8, 10.0, 8.5, 0.4, 0, "wood"),
		blk(7.0, 0.8, 10.0, 18.5, 0.4, 0, "wood"),
		-- N and S lagoon stepping stones
		blk(4.0, 2.4, 4.0, 0, 0.2, -14.0, "sand"),
		blk(4.0, 2.4, 4.0, 0, 0.2, 14.0, "sand")
	)
	-- Central stone island gazebo (island top=0.8, roof tiers top=10.0/11.2/11.9)
	push(p,
		blk(14.0, 2.8, 14.0, 0, 0.8, 0, "sand"),
		blk(1.3, 7.6, 1.3, -5.2, 8.4, -5.2, "sand"),
		blk(1.3, 7.6, 1.3, 5.2, 8.4, -5.2, "sand"),
		blk(1.3, 7.6, 1.3, -5.2, 8.4, 5.2, "sand"),
		blk(1.3, 7.6, 1.3, 5.2, 8.4, 5.2, "sand"),
		blk(12.6, 0.7, 1.1, 0, 9.1, -5.2, "wood"),
		blk(12.6, 0.7, 1.1, 0, 9.1, 5.2, "wood"),
		blk(1.1, 0.7, 9.3, -5.2, 9.1, 0, "wood"),
		blk(1.1, 0.7, 9.3, 5.2, 9.1, 0, "wood"),
		blk(13.6, 0.9, 13.6, 0, 10.0, 0, "slate"),
		blk(8.8, 1.2, 8.8, 0, 11.2, 0, "slate"),
		blk(2.8, 0.7, 2.8, 0, 11.9, 0, "gold"),
		blk(0.24, 1.2, 0.24, 0, 9.2, 0, "dark"),
		ball(0.95, 0, 7.9, 0, "lantern", false)
	)
	-- Bridgehead lanterns flanking the approaches
	addPostLantern(p, -16.2, 0, -21.8, 3.0)
	addPostLantern(p, 16.2, 0, -21.8, 3.0)
	addPostLantern(p, -16.2, 0, 21.8, 3.0)
	addPostLantern(p, 16.2, 0, 21.8, 3.0)
	-- Corner cypress planters & lagoon lily pads
	addCypress(p, -28.0, 0, -28.0, 0.95)
	addCypress(p, 28.0, 0, 28.0, 0.95)
	push(p,
		blk(3.2, 2.2, 3.2, 27.5, 2.2, -26.5, "wood"),
		blk(3.2, 2.2, 3.2, -27.5, 2.2, 26.5, "wood"),
		ucyl(0.18, 3.2, -5.4, -0.82, -14.2, "leaf", false),
		ucyl(0.18, 2.8, 5.4, -0.82, -12.6, "leaf", false),
		ucyl(0.18, 3.2, -5.4, -0.82, 13.4, "leaf", false),
		ucyl(0.18, 2.8, 5.4, -0.82, 14.6, "leaf", false)
	)

	blocks[#blocks + 1] = {
		id = "t1_b07",
		tier = 1,
		style = "basin",
		role = "any",
		name = "Double Bridge Lagoon",
		parts = p,
		sockets = {
			{ 0, 1.0, 0 },
			{ 0, 12.1, 0 },
			{ 0, 0.4, 14.0 },
		},
		anchors = {},
		landing = { 0, 1.0, 26.5 },
	}
end

--------------------------------------------------------------------------------
-- t1_b08: Mosaic Labyrinth Lite
-- Low waist-high hedged planters for jump-over shortcuts plus NE lookout plinth.
--------------------------------------------------------------------------------
do
	local p = {}
	-- Base limestone plaza + inlaid mosaic diamond center
	push(p,
		blk(68, 4, 68, 0, 0, 0, "sand"),
		rblk(14.0, 0.12, 14.0, 0, 0.06, 0, 0, 45, 0, "slate"),
		blk(7.0, 0.14, 7.0, 0, 0.07, 0, "gold"),
		blk(34.0, 0.1, 1.2, 0, 0.05, 0, "stone"),
		blk(1.2, 0.1, 34.0, 0, 0.05, 0, "stone"),
		-- Four pinwheel waist-high limestone planters (top=2.8, easy hop over!)
		blk(18.0, 2.8, 2.8, -2.0, 2.8, -15.0, "sand"),
		blk(16.6, 0.7, 1.9, -2.0, 3.3, -15.0, "leaf", false),
		blk(18.0, 2.8, 2.8, 2.0, 2.8, 15.0, "sand"),
		blk(16.6, 0.7, 1.9, 2.0, 3.3, 15.0, "leaf", false),
		blk(2.8, 2.8, 18.0, -15.0, 2.8, 2.0, "sand"),
		blk(1.9, 0.7, 16.6, -15.0, 3.3, 2.0, "leaf", false),
		blk(2.8, 2.8, 18.0, 15.0, 2.8, -2.0, "sand"),
		blk(1.9, 0.7, 16.6, 15.0, 3.3, -2.0, "leaf", false),
		-- Inner diagonal flanking planters
		blk(5.6, 2.8, 2.6, -7.5, 2.8, -7.5, "sand"),
		blk(4.6, 0.7, 1.7, -7.5, 3.3, -7.5, "leaf", false),
		blk(5.6, 2.8, 2.6, 7.5, 2.8, 7.5, "sand"),
		blk(4.6, 0.7, 1.7, 7.5, 3.3, 7.5, "leaf", false),
		-- Outer corner framing planters (clear of all 4 ports)
		blk(9.0, 2.8, 2.8, -20.0, 2.8, -21.0, "sand"),
		blk(7.8, 0.7, 1.9, -20.0, 3.3, -21.0, "leaf", false),
		blk(9.0, 2.8, 2.8, -20.0, 2.8, 21.0, "sand"),
		blk(3.0, 0.7, 1.9, -22.8, 3.3, 21.0, "leaf", false),
		blk(9.0, 2.8, 2.8, 20.0, 2.8, 21.0, "sand"),
		blk(7.8, 0.7, 1.9, 20.0, 3.3, 21.0, "leaf", false)
	)
	-- NE elevated lookout plinth (top=7.5, clear of N and E ports) + step block
	push(p,
		blk(10.0, 7.5, 10.0, 19.0, 7.5, -19.0, "stone"),
		blk(10.6, 0.4, 10.6, 19.0, 7.3, -19.0, "gold"),
		blk(4.0, 4.5, 4.0, 11.8, 4.5, -19.0, "sand"),
		blk(1.3, 1.6, 1.3, 22.8, 9.1, -22.8, "gold"),
		ball(0.95, 22.8, 9.5, -22.8, "lantern", false)
	)
	-- Corner cypresses & pinwheel tip lanterns
	addCypress(p, -27.0, 0, -27.0, 0.95)
	addCypress(p, 27.0, 0, 27.0, 0.95)
	addPostLantern(p, -10.4, 2.8, -15.0, 1.6)
	addPostLantern(p, 10.4, 2.8, 15.0, 1.6)
	addPostLantern(p, -15.0, 2.8, 10.4, 1.6)
	addPostLantern(p, 15.0, 2.8, -10.4, 1.6)

	blocks[#blocks + 1] = {
		id = "t1_b08",
		tier = 1,
		style = "basin",
		role = "any",
		name = "Mosaic Labyrinth Lite",
		parts = p,
		sockets = {
			{ 0, 0.34, 0 },
			{ 19.0, 7.7, -19.0 },
			{ -19.5, 3.0, 21.0 },
		},
		anchors = {},
		landing = { 0, 1.0, 25 },
	}
end

--------------------------------------------------------------------------------
-- t1_b09: Bell-Arch Promenade
-- Open limestone portal arches lining the N-S path + high E-W stepping ledges.
--------------------------------------------------------------------------------
do
	local p = {}
	-- Base plaza + slate promenade runner
	push(p,
		blk(68, 4, 68, 0, 0, 0, "sand"),
		blk(6.4, 0.1, 56.0, 0, 0.05, 0, "slate")
	)
	-- North and South bell portal arches (clear of N/S ports at +-24..34)
	for _, zPos in ipairs({ -15.5, 15.5 }) do
		push(p,
			blk(2.6, 12.0, 2.6, -9.2, 12.0, zPos, "sand"),
			blk(2.6, 12.0, 2.6, 9.2, 12.0, zPos, "sand"),
			blk(22.6, 1.6, 3.2, 0, 13.6, zPos, "sand"),
			blk(14.0, 1.0, 2.8, 0, 14.6, zPos, "stone"),
			blk(0.32, 1.4, 0.32, 0, 12.0, zPos, "dark"),
			ucyl(1.8, 2.4, 0, 9.2, zPos, "gold")
		)
	end
	-- Central crossing 4-pier colonnade + overhead sky-bridge (top=13.4)
	push(p,
		blk(2.4, 12.0, 2.4, -9.2, 12.0, -6.8, "sand"),
		blk(2.4, 12.0, 2.4, 9.2, 12.0, -6.8, "sand"),
		blk(2.4, 12.0, 2.4, -9.2, 12.0, 6.8, "sand"),
		blk(2.4, 12.0, 2.4, 9.2, 12.0, 6.8, "sand"),
		blk(2.8, 1.4, 16.4, -9.2, 13.4, 0, "sand"),
		blk(2.8, 1.4, 16.4, 9.2, 13.4, 0, "sand"),
		blk(15.6, 1.4, 2.8, 0, 13.4, -6.8, "sand"),
		blk(15.6, 1.4, 2.8, 0, 13.4, 6.8, "sand"),
		blk(15.8, 0.9, 5.2, 0, 13.4, 0, "stone"),
		blk(0.34, 1.5, 0.34, 0, 12.5, 0, "dark"),
		ucyl(1.9, 2.6, 0, 9.5, 0, "gold")
	)
	-- High E-W stepping ledges flanking the crossing (open ground path underneath!)
	push(p,
		blk(4.6, 6.0, 4.6, -18.5, 6.0, -9.8, "stone"),
		blk(1.8, 9.6, 1.8, -18.5, 9.6, -5.0, "sand"),
		blk(1.8, 9.6, 1.8, -18.5, 9.6, 5.0, "sand"),
		blk(5.2, 1.0, 12.0, -18.5, 10.6, 0, "sand"),
		blk(4.6, 6.0, 4.6, 18.5, 6.0, 9.8, "stone"),
		blk(1.8, 9.6, 1.8, 18.5, 9.6, -5.0, "sand"),
		blk(1.8, 9.6, 1.8, 18.5, 9.6, 5.0, "sand"),
		blk(5.2, 1.0, 12.0, 18.5, 10.6, 0, "sand")
	)
	-- Corner cypresses & crowning colonnade lanterns
	addCypress(p, -24.5, 0, -24.5, 1.0)
	addCypress(p, 24.5, 0, 24.5, 1.0)
	push(p,
		ball(1.0, -9.2, 13.85, -6.8, "lantern", false),
		ball(1.0, 9.2, 13.85, -6.8, "lantern", false),
		ball(1.0, -9.2, 13.85, 6.8, "lantern", false),
		ball(1.0, 9.2, 13.85, 6.8, "lantern", false),
		blk(1.6, 0.8, 1.6, -6.0, 15.4, -15.5, "gold"),
		blk(1.6, 0.8, 1.6, 6.0, 15.4, 15.5, "gold")
	)

	blocks[#blocks + 1] = {
		id = "t1_b09",
		tier = 1,
		style = "basin",
		role = "any",
		name = "Bell-Arch Promenade",
		parts = p,
		sockets = {
			{ 0, 13.6, 0 },
			{ 0, 14.8, -15.5 },
			{ -18.5, 10.8, 0 },
		},
		anchors = {},
		landing = { 0, 1.0, 24 },
	}
end

return blocks
