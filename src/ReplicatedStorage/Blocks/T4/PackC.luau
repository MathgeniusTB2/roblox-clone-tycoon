-- Tier 4 ("shipyard" / Aether Shipyard) Modular Block Pack C (t4_c01 .. t4_c09)
-- Pure-data Luau ModuleScript: 9 Grappler mini-levels with matching overhead anchor nodes.

local function mk(sz, p, m, r, s, c, tr)
	local t = { sz = sz, p = p, m = m }
	if r and (r[1] ~= 0 or r[2] ~= 0 or r[3] ~= 0) then t.r = r end
	if s and s ~= "Block" then t.s = s end
	if c == false then t.c = false end
	if tr and tr ~= 0 then t.tr = tr end
	return t
end

local function B(sx, sy, sz, x, y, z, m, c, tr)
	return mk({ sx, sy, sz }, { x, y, z }, m, nil, "Block", c, tr)
end

local function BR(sx, sy, sz, x, y, z, rx, ry, rz, m, c, tr)
	return mk({ sx, sy, sz }, { x, y, z }, m, { rx, ry, rz }, "Block", c, tr)
end

-- Roblox Cyl round axis is X: r={0,0,90} stands upright along Y, r={0,90,0} runs along Z.
local function C(len, dia, x, y, z, rx, ry, rz, m, c, tr)
	return mk({ len, dia, dia }, { x, y, z }, m, { rx or 0, ry or 0, rz or 0 }, "Cyl", c, tr)
end

local function S(dia, x, y, z, m, c, tr)
	return mk({ dia, dia, dia }, { x, y, z }, m, nil, "Ball", c, tr)
end

local function W(sx, sy, sz, x, y, z, rx, ry, rz, m, c)
	return mk({ sx, sy, sz }, { x, y, z }, m, { rx or 0, ry or 0, rz or 0 }, "Wedge", c)
end

-- Emits a collidable glowing grapple anchor node and registers its exact position.
local function addAnchor(parts, anchors, x, y, z, dia)
	anchors[#anchors + 1] = { x, y, z }
	parts[#parts + 1] = S(dia or 2.6, x, y, z, "anchor", true)
end

-- Shared non-overlapping flat Y=0 shipyard cross-deck with dark undercroft keel (8 parts).
local function addCrossDeck(parts, centerMat, cornerMat, keelMat)
	parts[#parts + 1] = B(64, 2, 64, 0, -5, 0, keelMat or "dark")
	parts[#parts + 1] = B(20, 4, 68, 0, -2, 0, centerMat or "metal")
	parts[#parts + 1] = B(24, 4, 20, 22, -2, 0, "steel")
	parts[#parts + 1] = B(24, 4, 20, -22, -2, 0, "steel")
	-- 4 flush corner inserts (exact zero overlap with center spine and E/W aprons)
	parts[#parts + 1] = B(24, 4, 24, -22, -2, -22, cornerMat or "wood")
	parts[#parts + 1] = B(24, 4, 24, 22, -2, -22, cornerMat or "wood")
	parts[#parts + 1] = B(24, 4, 24, -22, -2, 22, cornerMat or "wood")
	parts[#parts + 1] = B(24, 4, 24, 22, -2, 22, cornerMat or "wood")
end

-- Ground bollard + warm amber dock lantern post (safe off-port accent).
local function addLanternPost(parts, x, z, h)
	local ht = h or 5.2
	parts[#parts + 1] = B(1.2, ht, 1.2, x, ht * 0.5, z, "dark")
	parts[#parts + 1] = B(2.0, 0.5, 2.0, x, ht + 0.25, z, "gold")
	parts[#parts + 1] = S(1.4, x, ht + 1.1, z, "lantern", false)
end

-- Compact shipyard crate pair (decorative corner cover).
local function addCrate(parts, x, z, sx, sy, sz, mat)
	parts[#parts + 1] = B(sx, sy, sz, x, sy * 0.5, z, mat or "wood")
end

-- ============================================================================
-- 1. t4_c01: Turbine Test Stand
-- Giant framed vertical brass rotor fan ring centered at Y=20.5 with flanking
-- elevated maintenance galleries at Y=15.0 and open crossroads underneath.
-- ============================================================================
local function build_c01()
	local p, a = {}, {}
	addCrossDeck(p, "metal", "wood", "dark")

	-- Subtle flush floor guide accents along center test pit
	p[#p + 1] = B(28, 0.14, 0.9, 0, 0.07, -14.5, "accent", false)
	p[#p + 1] = B(28, 0.14, 0.9, 0, 0.07, 14.5, "accent", false)

	-- 4 heavy outer steel frame legs supporting turbine cradle (clear of N/S/E/W lanes)
	p[#p + 1] = B(2.4, 21, 2.4, -14, 10.5, -10.5, "steel")
	p[#p + 1] = B(2.4, 21, 2.4, 14, 10.5, -10.5, "steel")
	p[#p + 1] = B(2.4, 21, 2.4, -14, 10.5, 10.5, "steel")
	p[#p + 1] = B(2.4, 21, 2.4, 14, 10.5, 10.5, "steel")

	-- Overhead cross girders framing the giant rotor
	p[#p + 1] = B(32, 1.8, 2.4, 0, 21.2, -10.5, "dark")
	p[#p + 1] = B(32, 1.8, 2.4, 0, 21.2, 10.5, "dark")
	p[#p + 1] = B(2.4, 1.8, 23, -14, 21.2, 0, "steel")
	p[#p + 1] = B(2.4, 1.8, 23, 14, 21.2, 0, "steel")

	-- Rotor axial shaft + central brass hub (axis along Z, centered at (0, 20.5, 0))
	p[#p + 1] = C(22, 2.0, 0, 20.5, 0, 0, 90, 0, "dark")
	p[#p + 1] = C(4.2, 6.2, 0, 20.5, 0, 0, 90, 0, "gold")
	p[#p + 1] = S(3.0, 0, 20.5, 2.4, "lantern", false)
	p[#p + 1] = S(3.0, 0, 20.5, -2.4, "lantern", false)

	-- 8-segment vertical brass rotor ring shroud (XY plane, radius 10.5, bottom Y=10)
	local ringN = 8
	for i = 0, ringN - 1 do
		local ang = math.rad(i * 45)
		local rx = math.cos(ang) * 10.6
		local ry = 20.5 + math.sin(ang) * 10.6
		p[#p + 1] = BR(2.0, 9.2, 3.6, rx, ry, 0, 0, 0, i * 45, "gold")
	end

	-- 6 angled brass fan blades inside the shroud
	for i = 0, 5 do
		local ang = math.rad(i * 60)
		local bx = math.cos(ang) * 5.8
		local by = 20.5 + math.sin(ang) * 5.8
		p[#p + 1] = BR(7.4, 2.1, 0.7, bx, by, 0, 22, 0, i * 60, "steel")
	end

	-- West & East elevated maintenance platforms (top Y=15.0, clear of E/W ports |X|>=24)
	p[#p + 1] = B(9, 1.4, 28, -19.5, 14.3, 0, "wood")
	p[#p + 1] = B(9, 1.4, 28, 19.5, 14.3, 0, "wood")
	p[#p + 1] = B(1.0, 1.2, 28, -23.5, 15.6, 0, "gold")
	p[#p + 1] = B(1.0, 1.2, 28, 23.5, 15.6, 0, "gold")
	-- Extra outer steel posts keeping E/W centerline |Z|<=7 wide open
	p[#p + 1] = B(1.8, 14, 1.8, -21, 7, -12, "dark")
	p[#p + 1] = B(1.8, 14, 1.8, -21, 7, 12, "dark")
	p[#p + 1] = B(1.8, 14, 1.8, 21, 7, -12, "dark")
	p[#p + 1] = B(1.8, 14, 1.8, 21, 7, 12, "dark")

	-- Accent corner details & warm deck lights
	addCrate(p, -26, -24, 4.5, 3.0, 4.5, "wood")
	addCrate(p, 26, 24, 4.5, 3.0, 4.5, "wood")
	p[#p + 1] = S(1.6, -19.5, 16.2, -13, "lantern", false)
	p[#p + 1] = S(1.6, 19.5, 16.2, 13, "lantern", false)

	-- Grapple anchors (reachable from ground ports and mid-plaza)
	addAnchor(p, a, -19.5, 20.5, -14)
	addAnchor(p, a, 19.5, 20.5, 14)
	addAnchor(p, a, 0, 17.5, 15.5)

	return {
		id = "t4_c01",
		tier = 4,
		style = "shipyard",
		role = "any",
		name = "Turbine Test Stand",
		parts = p,
		sockets = { { 0, 0.2, 18.5 }, { -19.5, 15.2, 0 }, { 19.5, 15.2, 0 } },
		anchors = a,
		landing = { 0, 1.0, -18.5 },
	}
end

-- ============================================================================
-- 2. t4_c02: Shipyard Signal Tower
-- Braced open-base lattice steel tower straddling center crossroads, capped
-- by a glowing amber beacon lantern, high observation deck, and SW crane ledge.
-- ============================================================================
local function build_c02()
	local p, a = {}, {}
	addCrossDeck(p, "steel", "metal", "dark")

	-- 4 main lower steel tower columns (Y=0..15, clear of |X|<=9 and |Z|<=9)
	p[#p + 1] = B(2.2, 15.0, 2.2, -10.5, 7.5, -10.5, "steel")
	p[#p + 1] = B(2.2, 15.0, 2.2, 10.5, 7.5, -10.5, "steel")
	p[#p + 1] = B(2.2, 15.0, 2.2, -10.5, 7.5, 10.5, "steel")
	p[#p + 1] = B(2.2, 15.0, 2.2, 10.5, 7.5, 10.5, "steel")

	-- Horizontal truss collar beams at Y=12.8
	p[#p + 1] = B(23, 1.4, 1.6, 0, 12.8, -10.5, "dark")
	p[#p + 1] = B(23, 1.4, 1.6, 0, 12.8, 10.5, "dark")
	p[#p + 1] = B(1.6, 1.4, 23, -10.5, 12.8, 0, "dark")
	p[#p + 1] = B(1.6, 1.4, 23, 10.5, 12.8, 0, "dark")

	-- Glowing amber warning accent strips on collar frame
	p[#p + 1] = B(18, 0.5, 0.4, 0, 13.7, -11.4, "accent", false)
	p[#p + 1] = B(18, 0.5, 0.4, 0, 13.7, 11.4, "accent", false)

	-- Elevated tower observation deck (top Y=15.0)
	p[#p + 1] = B(24, 1.4, 24, 0, 14.3, 0, "wood")
	p[#p + 1] = B(24.6, 0.6, 1.2, 0, 15.2, -11.6, "gold")
	p[#p + 1] = B(24.6, 0.6, 1.2, 0, 15.2, 11.6, "gold")
	p[#p + 1] = B(1.2, 0.6, 22, -11.6, 15.2, 0, "gold")
	p[#p + 1] = B(1.2, 0.6, 22, 11.6, 15.2, 0, "gold")

	-- Upper narrower lattice tower shaft (4 legs at +-6.0, Y=15..27.5)
	p[#p + 1] = B(1.4, 12.5, 1.4, -6.0, 21.25, -6.0, "steel")
	p[#p + 1] = B(1.4, 12.5, 1.4, 6.0, 21.25, -6.0, "steel")
	p[#p + 1] = B(1.4, 12.5, 1.4, -6.0, 21.25, 6.0, "steel")
	p[#p + 1] = B(1.4, 12.5, 1.4, 6.0, 21.25, 6.0, "steel")

	-- Diagonal X-brace bars on North and South faces of upper tower
	p[#p + 1] = BR(15.2, 0.8, 0.8, 0, 21.2, -6.0, 0, 0, 42, "metal")
	p[#p + 1] = BR(15.2, 0.8, 0.8, 0, 21.2, -6.0, 0, 0, -42, "metal")
	p[#p + 1] = BR(15.2, 0.8, 0.8, 0, 21.2, 6.0, 0, 0, 42, "metal")
	p[#p + 1] = BR(15.2, 0.8, 0.8, 0, 21.2, 6.0, 0, 0, -42, "metal")

	-- Beacon lantern deck & glowing amber rotating signal core
	p[#p + 1] = B(15, 1.4, 15, 0, 28.0, 0, "dark")
	p[#p + 1] = C(4.6, 6.8, 0, 31.0, 0, 0, 0, 90, "lantern", false)
	p[#p + 1] = C(4.8, 7.6, 0, 31.0, 0, 0, 0, 90, "glass", false, 0.55)
	p[#p + 1] = B(1.0, 4.8, 1.0, -4.4, 31.0, -4.4, "gold")
	p[#p + 1] = B(1.0, 4.8, 1.0, 4.4, 31.0, -4.4, "gold")
	p[#p + 1] = B(1.0, 4.8, 1.0, -4.4, 31.0, 4.4, "gold")
	p[#p + 1] = B(1.0, 4.8, 1.0, 4.4, 31.0, 4.4, "gold")
	p[#p + 1] = C(1.2, 12.0, 0, 33.9, 0, 0, 0, 90, "gold")
	p[#p + 1] = C(3.4, 1.0, 0, 36.1, 0, 0, 0, 90, "steel")

	-- SW intermediate high crane ledge (top Y=12.0, clear of W/S ports)
	p[#p + 1] = B(12, 1.4, 12, -19, 11.3, 19, "metal")
	p[#p + 1] = B(1.6, 10.6, 1.6, -23.5, 5.3, 23.5, "steel")
	p[#p + 1] = B(1.6, 10.6, 1.6, -14.5, 5.3, 23.5, "steel")
	p[#p + 1] = B(1.6, 10.6, 1.6, -23.5, 5.3, 14.5, "steel")
	p[#p + 1] = S(1.4, -14.0, 12.8, 14.0, "lantern", false)

	-- Ground beacon post in SE corner
	addLanternPost(p, 25, 22, 4.5)

	-- Grapple anchors
	addAnchor(p, a, -14, 18.0, 14)
	addAnchor(p, a, 14, 18.5, -14)
	addAnchor(p, a, 0, 19.0, -16)

	return {
		id = "t4_c02",
		tier = 4,
		style = "shipyard",
		role = "any",
		name = "Shipyard Signal Tower",
		parts = p,
		sockets = { { 18, 0.2, 18 }, { -19, 12.2, 19 }, { 0, 15.2, 0 } },
		anchors = a,
		landing = { 0, 1.0, 17 },
	}
end

-- ============================================================================
-- 3. t4_c03: Timber & Chain Yard
-- Parallel overhead iron chain beams, iron-banded lumber stacks, and a high
-- traveling hoist catwalk at Y=15.0 with suspended grapple hooks.
-- ============================================================================
local function build_c03()
	local p, a = {}, {}
	addCrossDeck(p, "wood", "metal", "dark")

	-- Flush steel haul rails flanking the main N-S track
	p[#p + 1] = B(1.1, 0.14, 62, -9.5, 0.07, 0, "steel", false)
	p[#p + 1] = B(1.1, 0.14, 62, 9.5, 0.07, 0, "steel", false)

	-- NE banded lumber stack (top Y=6.0, flat socket platform!)
	p[#p + 1] = B(13, 2.0, 11, 18, 1.0, -18, "wood")
	p[#p + 1] = B(12, 2.0, 10, 18, 3.0, -18, "wood")
	p[#p + 1] = B(11, 2.0, 9, 18, 5.0, -18, "wood")
	p[#p + 1] = B(0.8, 6.2, 10.6, 15, 3.1, -18, "dark")
	p[#p + 1] = B(0.8, 6.2, 10.6, 21, 3.1, -18, "dark")

	-- NW stacked round timber logs (horizontal Cyl along X)
	p[#p + 1] = B(11, 0.8, 10, -18, 0.4, -18, "dark")
	p[#p + 1] = C(12, 2.6, -18, 2.1, -20.8, 0, 0, 0, "wood")
	p[#p + 1] = C(12, 2.6, -18, 2.1, -18.0, 0, 0, 0, "wood")
	p[#p + 1] = C(12, 2.6, -18, 2.1, -15.2, 0, 0, 0, "wood")
	p[#p + 1] = C(12, 2.6, -18, 4.4, -19.4, 0, 0, 0, "wood")
	p[#p + 1] = C(12, 2.6, -18, 4.4, -16.6, 0, 0, 0, "wood")
	p[#p + 1] = C(12, 2.6, -18, 6.7, -18.0, 0, 0, 0, "wood")

	-- SE low crate & plank staging stack
	p[#p + 1] = B(11, 2.4, 9, 18, 1.2, 18, "wood")
	p[#p + 1] = B(7.5, 2.2, 6, 19, 3.5, 19, "wood")
	p[#p + 1] = B(11.4, 0.4, 9.4, 18, 2.4, 18, "gold")

	-- 4 heavy overhead hoist gantry stanchions at (+-20, +-13) (clear of all ports)
	p[#p + 1] = B(2.6, 22.0, 2.6, -20, 11.0, -13, "dark")
	p[#p + 1] = B(2.6, 22.0, 2.6, 20, 11.0, -13, "dark")
	p[#p + 1] = B(2.6, 22.0, 2.6, -20, 11.0, 13, "dark")
	p[#p + 1] = B(2.6, 22.0, 2.6, 20, 11.0, 13, "dark")

	-- Twin East-West heavy overhead hoist portal beams (Y=22.0, clear above catwalk)
	p[#p + 1] = B(46, 2.0, 2.4, 0, 22.0, -13, "steel")
	p[#p + 1] = B(46, 2.0, 2.4, 0, 22.0, 13, "steel")
	p[#p + 1] = B(42, 0.5, 0.6, 0, 20.8, -13, "accent", false)
	p[#p + 1] = B(42, 0.5, 0.6, 0, 20.8, 13, "accent", false)

	-- 3 parallel North-South iron chain beams overhead (X = -10, 0, +10, bottom Y=19.4)
	p[#p + 1] = B(1.8, 1.8, 30, -10, 20.3, 0, "dark")
	p[#p + 1] = B(1.8, 1.8, 30, 0, 20.3, 0, "dark")
	p[#p + 1] = B(1.8, 1.8, 30, 10, 20.3, 0, "dark")

	-- High traveling hoist catwalk deck along North beam (top Y=15.0, clear of N port)
	p[#p + 1] = B(36, 1.4, 6.4, 0, 14.3, -13, "metal")
	p[#p + 1] = B(36, 0.8, 0.8, 0, 15.4, -15.8, "gold")

	-- Hanging chain bars descending to the grapple anchor nodes + lanterns
	p[#p + 1] = C(6.2, 0.7, -10, 16.9, 0, 0, 0, 90, "steel", false)
	p[#p + 1] = C(6.2, 0.7, 10, 16.9, 0, 0, 0, 90, "steel", false)
	p[#p + 1] = C(2.8, 0.7, 0, 20.6, -13, 0, 0, 90, "steel", false)
	p[#p + 1] = S(1.5, -20, 23.6, -13, "lantern", false)
	p[#p + 1] = S(1.5, 20, 23.6, -13, "lantern", false)
	p[#p + 1] = S(1.5, -20, 23.6, 13, "lantern", false)
	p[#p + 1] = S(1.5, 20, 23.6, 13, "lantern", false)

	-- SW yard lantern post near staging pad
	addLanternPost(p, -22, 22, 4.6)

	-- Grapple anchors
	addAnchor(p, a, -10, 13.8, 0)
	addAnchor(p, a, 10, 13.8, 0)
	addAnchor(p, a, 0, 19.2, -13)

	return {
		id = "t4_c03",
		tier = 4,
		style = "shipyard",
		role = "any",
		name = "Timber & Chain Yard",
		parts = p,
		sockets = { { -18, 0.2, 18 }, { -5, 15.2, -13 }, { 18, 6.2, -18 } },
		anchors = a,
		landing = { 0, 1.0, 17 },
	}
end

-- ============================================================================
-- 4. t4_c04: Cargo Scale Plaza
-- Giant inlaid iron & brass weighbridge deck flanked by twin diagonal crane
-- arms and massive iron counterweight blocks holding bonus sockets.
-- ============================================================================
local function build_c04()
	local p, a = {}, {}
	addCrossDeck(p, "dark", "wood", "dark")

	-- Inlaid giant brass-framed iron balance scale plate centered at Y=0
	p[#p + 1] = B(22, 0.14, 1.0, 0, 0.07, -11, "gold", false)
	p[#p + 1] = B(22, 0.14, 1.0, 0, 0.07, 11, "gold", false)
	p[#p + 1] = B(1.0, 0.14, 22, -11, 0.07, 0, "gold", false)
	p[#p + 1] = B(1.0, 0.14, 22, 11, 0.07, 0, "gold", false)
	p[#p + 1] = C(0.16, 12.0, 0, 0.08, 0, 0, 0, 90, "steel", false)
	p[#p + 1] = C(0.18, 8.6, 0, 0.09, 0, 0, 0, 90, "gold", false)
	p[#p + 1] = S(1.4, -11, 0.5, -11, "lantern", false)
	p[#p + 1] = S(1.4, 11, 0.5, 11, "lantern", false)

	-- NE massive iron counterweight block (top Y=10.0)
	p[#p + 1] = B(12, 10.0, 12, 19, 5.0, -19, "dark")
	p[#p + 1] = B(12.6, 0.9, 12.6, 19, 8.5, -19, "gold")
	p[#p + 1] = B(12.6, 0.9, 12.6, 19, 2.2, -19, "steel")
	p[#p + 1] = B(10.8, 0.3, 10.8, 19, 9.85, -19, "metal")

	-- SW taller iron counterweight block (top Y=13.0)
	p[#p + 1] = B(12, 13.0, 12, -19, 6.5, 19, "dark")
	p[#p + 1] = B(12.6, 0.9, 12.6, -19, 11.4, 19, "gold")
	p[#p + 1] = B(12.6, 0.9, 12.6, -19, 5.2, 19, "steel")
	p[#p + 1] = B(12.6, 0.9, 12.6, -19, 2.0, 19, "steel")
	p[#p + 1] = B(10.8, 0.3, 10.8, -19, 12.85, 19, "metal")

	-- NW crane pedestal & diagonal crane boom reaching inward toward scale center
	p[#p + 1] = B(7.2, 4.0, 7.2, -19, 2.0, -19, "dark")
	p[#p + 1] = C(21.5, 2.6, -19, 14.5, -19, 0, 0, 90, "steel")
	p[#p + 1] = C(1.6, 5.2, -19, 25.4, -19, 0, 0, 90, "gold")
	p[#p + 1] = BR(23.0, 2.0, 2.0, -12.0, 21.8, -12.0, 0, -45, 16, "steel")
	p[#p + 1] = BR(16.0, 0.7, 0.7, -14.0, 23.8, -14.0, 0, -45, -12, "dark", false)
	p[#p + 1] = C(1.2, 3.0, -5.5, 24.4, -5.5, 0, -45, 0, "gold")
	p[#p + 1] = C(5.8, 0.6, -7.2, 21.2, -7.2, 0, 0, 90, "steel", false)

	-- SE mirrored crane pedestal & diagonal crane boom reaching inward
	p[#p + 1] = B(7.2, 4.0, 7.2, 19, 2.0, 19, "dark")
	p[#p + 1] = C(21.5, 2.6, 19, 14.5, 19, 0, 0, 90, "steel")
	p[#p + 1] = C(1.6, 5.2, 19, 25.4, 19, 0, 0, 90, "gold")
	p[#p + 1] = BR(23.0, 2.0, 2.0, 12.0, 21.8, 12.0, 0, 135, 16, "steel")
	p[#p + 1] = BR(16.0, 0.7, 0.7, 14.0, 23.8, 14.0, 0, 135, -12, "dark", false)
	p[#p + 1] = C(1.2, 3.0, 5.5, 24.4, 5.5, 0, -45, 0, "gold")
	p[#p + 1] = C(5.8, 0.6, 7.2, 21.2, 7.2, 0, 0, 90, "steel", false)

	-- Overhead decorative balance scale cross-arm linking the two boom tips
	p[#p + 1] = BR(22.0, 1.3, 1.5, 0, 25.0, 0, 0, -45, 0, "gold")
	p[#p + 1] = S(2.0, 0, 26.8, 0, "lantern", false)

	-- Counterweight corner trim lamps & crates
	p[#p + 1] = S(1.4, 24, 11.2, -24, "lantern", false)
	p[#p + 1] = S(1.4, -24, 14.2, 24, "lantern", false)
	addCrate(p, -26, -15, 3.8, 2.6, 3.8, "wood")
	addCrate(p, 26, 15, 3.8, 2.6, 3.8, "wood")

	-- Grapple anchors
	addAnchor(p, a, -7.2, 18.0, -7.2)
	addAnchor(p, a, 7.2, 18.0, 7.2)
	addAnchor(p, a, 0, 17.5, 0)

	return {
		id = "t4_c04",
		tier = 4,
		style = "shipyard",
		role = "any",
		name = "Cargo Scale Plaza",
		parts = p,
		sockets = { { 0, 0.2, 0 }, { 19, 10.2, -19 }, { -19, 13.2, 19 } },
		anchors = a,
		landing = { 19, 1.0, 0 },
	}
end

-- ============================================================================
-- 5. t4_c05: Air-Bridge Transfer
-- High diagonal steel truss bridge soaring at Y=16 between twin corner lift
-- towers (NW & SE), with boost pad + overhead grapple anchors.
-- ============================================================================
local function build_c05()
	local p, a = {}, {}
	addCrossDeck(p, "metal", "steel", "dark")

	-- Diagonal inlaid walkway marking beneath bridge (Ry = -45 runs NW->SE)
	p[#p + 1] = BR(48, 0.14, 1.0, 0, 0.07, 0, 0, -45, 0, "accent", false)

	-- NW Lift Tower at (-19, -19) (X,Z in [-24, -14], clear of N & W ports)
	p[#p + 1] = B(1.8, 16.0, 1.8, -23.1, 8.0, -23.1, "steel")
	p[#p + 1] = B(1.8, 16.0, 1.8, -14.9, 8.0, -23.1, "steel")
	p[#p + 1] = B(1.8, 16.0, 1.8, -23.1, 8.0, -14.9, "steel")
	p[#p + 1] = B(1.8, 16.0, 1.8, -14.9, 8.0, -14.9, "steel")
	p[#p + 1] = B(11.0, 1.4, 11.0, -19, 15.3, -19, "wood")
	p[#p + 1] = B(11.4, 0.8, 11.4, -19, 14.5, -19, "gold")
	p[#p + 1] = B(10.0, 0.6, 1.0, -19, 16.3, -24.0, "dark")
	p[#p + 1] = B(1.0, 0.6, 10.0, -24.0, 16.3, -19, "dark")
	p[#p + 1] = S(1.8, -23.5, 17.5, -23.5, "lantern", false)

	-- SE Lift Tower at (+19, +19) (X,Z in [14, 24], clear of S & E ports)
	p[#p + 1] = B(1.8, 16.0, 1.8, 14.9, 8.0, 14.9, "steel")
	p[#p + 1] = B(1.8, 16.0, 1.8, 23.1, 8.0, 14.9, "steel")
	p[#p + 1] = B(1.8, 16.0, 1.8, 14.9, 8.0, 23.1, "steel")
	p[#p + 1] = B(1.8, 16.0, 1.8, 23.1, 8.0, 23.1, "steel")
	p[#p + 1] = B(11.0, 1.4, 11.0, 19, 15.3, 19, "wood")
	p[#p + 1] = B(11.4, 0.8, 11.4, 19, 14.5, 19, "gold")
	p[#p + 1] = B(10.0, 0.6, 1.0, 19, 16.3, 24.0, "dark")
	p[#p + 1] = B(1.0, 0.6, 10.0, 24.0, 16.3, 19, "dark")
	p[#p + 1] = S(1.8, 23.5, 17.5, 23.5, "lantern", false)

	-- Diagonal high steel truss air-bridge spanning NW(-19,-19) -> SE(19,19) at Y=16.0
	-- Local X rotates with Ry=-45 to (+0.707, 0, +0.707); local Z maps to (+0.707, 0, -0.707).
	p[#p + 1] = BR(44.0, 1.2, 6.8, 0, 15.4, 0, 0, -45, 0, "metal")
	p[#p + 1] = BR(44.0, 0.7, 0.8, 2.3, 17.2, -2.3, 0, -45, 0, "steel")
	p[#p + 1] = BR(44.0, 0.7, 0.8, -2.3, 17.2, 2.3, 0, -45, 0, "steel")
	p[#p + 1] = BR(44.0, 0.9, 0.9, 2.3, 22.8, -2.3, 0, -45, 0, "gold")
	p[#p + 1] = BR(44.0, 0.9, 0.9, -2.3, 22.8, 2.3, 0, -45, 0, "gold")

	-- 3 overhead truss portal hoops framing the soaring span
	for _, off in ipairs({ -12, 0, 12 }) do
		local ox = off * 0.7071
		local oz = off * 0.7071
		p[#p + 1] = BR(0.9, 7.2, 0.9, ox + 2.3, 19.6, oz - 2.3, 0, -45, 0, "dark")
		p[#p + 1] = BR(0.9, 7.2, 0.9, ox - 2.3, 19.6, oz + 2.3, 0, -45, 0, "dark")
		p[#p + 1] = BR(0.9, 0.9, 7.8, ox, 23.2, oz, 0, -45, 0, "dark")
	end

	-- Ground props & lift pad rim
	p[#p + 1] = C(0.3, 4.2, -19, 0.15, -9.5, 0, 0, 90, "gold", false)
	addCrate(p, -21, 21, 4.6, 2.8, 4.6, "wood")
	addLanternPost(p, 25, -16, 4.8)
	addLanternPost(p, -25, 16, 4.8)

	-- Grapple anchors above approaches and mid-bridge hoop
	addAnchor(p, a, -19, 20.5, -9.5)
	addAnchor(p, a, 0, 20.2, 0)
	addAnchor(p, a, 19, 20.5, 9.5)

	return {
		id = "t4_c05",
		tier = 4,
		style = "shipyard",
		role = "any",
		name = "Air-Bridge Transfer",
		parts = p,
		sockets = { { 17, 0.2, -17 }, { -19, 16.2, -19 }, { 19, 16.2, 19 } },
		anchors = a,
		pads = {
			{ p = { -19, 0.2, -9.5 }, to = { -19, 16.2, -19 }, T = 0.78 },
		},
		landing = { 0, 1.0, 17 },
	}
end

-- ============================================================================
-- 6. t4_c06: Rivet Foundry Arch
-- Twin colossal dark-iron riveted industrial arches straddling the E/W route
-- with glowing amber forge throats, flue stacks, and high N/S catwalk bridges.
-- ============================================================================
local function build_c06()
	local p, a = {}, {}
	addCrossDeck(p, "dark", "metal", "dark")

	-- Recessed amber forge heat grates inset along the center hearth
	p[#p + 1] = B(24, 0.14, 1.2, 0, 0.07, -6.5, "accent", false)
	p[#p + 1] = B(24, 0.14, 1.2, 0, 0.07, 6.5, "accent", false)

	-- 4 massive riveted foundry piers at (+-17, +-15) (clear of E/W |Z|<=7 and N/S |X|<=7)
	for _, px in ipairs({ -17, 17 }) do
		for _, pz in ipairs({ -15, 15 }) do
			p[#p + 1] = B(6.2, 16.0, 6.2, px, 8.0, pz, "dark")
			p[#p + 1] = B(6.8, 1.2, 6.8, px, 15.6, pz, "gold")
			-- Warm amber forge furnace slit facing center
			local sx = px > 0 and (px - 3.2) or (px + 3.2)
			p[#p + 1] = B(0.4, 8.0, 2.2, sx, 6.5, pz, "lantern", false)
		end
	end

	-- Arch haunches & heavy riveted crowns spanning Z=-15..+15 at X=-17 and X=+17
	for _, px in ipairs({ -17, 17 }) do
		p[#p + 1] = BR(5.2, 3.0, 10.5, px, 18.8, -10.5, -30, 0, 0, "dark")
		p[#p + 1] = BR(5.2, 3.0, 10.5, px, 18.8, 10.5, 30, 0, 0, "dark")
		p[#p + 1] = B(5.6, 3.2, 14.0, px, 21.8, 0, "dark")
		p[#p + 1] = B(6.0, 0.8, 13.0, px, 23.6, 0, "gold")
		p[#p + 1] = B(3.0, 0.5, 11.0, px, 20.0, 0, "lantern", false)
	end

	-- Twin elevated N/S inspection catwalks linking the arch shoulders (top Y=17.0)
	p[#p + 1] = B(38.0, 1.2, 6.2, 0, 16.4, -15, "steel")
	p[#p + 1] = B(38.0, 1.2, 6.2, 0, 16.4, 15, "steel")
	p[#p + 1] = B(38.0, 0.8, 0.7, 0, 17.4, -17.8, "gold")
	p[#p + 1] = B(38.0, 0.8, 0.7, 0, 17.4, 17.8, "gold")

	-- 4 industrial flue smokestacks crowning the piers (top Y=34.5)
	for _, pt in ipairs({ { -17, -15 }, { 17, -15 }, { -17, 15 }, { 17, 15 } }) do
		p[#p + 1] = C(12.5, 3.8, pt[1], 22.8, pt[2], 0, 0, 90, "steel")
		p[#p + 1] = C(1.2, 4.6, pt[1], 29.2, pt[2], 0, 0, 90, "gold")
		p[#p + 1] = S(2.0, pt[1], 30.2, pt[2], "lantern", false)
	end

	-- Corner shipyard crates & anvil block accents
	addCrate(p, -25, -24, 4.8, 3.0, 4.2, "wood")
	addCrate(p, 25, 24, 4.8, 3.0, 4.2, "wood")

	-- Grapple anchors (E/W crown hero swing + N/S catwalk approaches)
	addAnchor(p, a, 17, 17.5, 0)
	addAnchor(p, a, 0, 18.5, -15)
	addAnchor(p, a, 0, 18.5, 15)

	return {
		id = "t4_c06",
		tier = 4,
		style = "shipyard",
		role = "any",
		name = "Rivet Foundry Arch",
		parts = p,
		sockets = { { 0, 0.2, 0 }, { 0, 17.2, -15 }, { 0, 17.2, 15 } },
		anchors = a,
		landing = { 0, 1.0, -9 },
	}
end

-- ============================================================================
-- 7. t4_c07: Mooring Mast Outpost
-- Conical brass airship mooring tower elevated on 4 splayed iron legs with
-- 4 diagonal radial docking arms and suspended tip grapple anchors.
-- ============================================================================
local function build_c07()
	local p, a = {}, {}
	addCrossDeck(p, "metal", "wood", "dark")

	-- Circular compass inlay beneath the mooring mast center
	p[#p + 1] = C(0.14, 15.0, 0, 0.07, 0, 0, 0, 90, "gold", false)
	p[#p + 1] = C(0.16, 11.4, 0, 0.08, 0, 0, 0, 90, "dark", false)

	-- 4 splayed steel arch legs at (+-9.5, +-9.5) leaving center crossroads wide open
	p[#p + 1] = B(2.6, 0.9, 2.6, -10.5, 0.45, -10.5, "dark")
	p[#p + 1] = B(2.6, 0.9, 2.6, 10.5, 0.45, -10.5, "dark")
	p[#p + 1] = B(2.6, 0.9, 2.6, -10.5, 0.45, 10.5, "dark")
	p[#p + 1] = B(2.6, 0.9, 2.6, 10.5, 0.45, 10.5, "dark")
	p[#p + 1] = BR(2.0, 14.5, 2.0, -8.2, 7.0, -8.2, 16, 0, -16, "steel")
	p[#p + 1] = BR(2.0, 14.5, 2.0, 8.2, 7.0, -8.2, 16, 0, 16, "steel")
	p[#p + 1] = BR(2.0, 14.5, 2.0, -8.2, 7.0, 8.2, -16, 0, -16, "steel")
	p[#p + 1] = BR(2.0, 14.5, 2.0, 8.2, 7.0, 8.2, -16, 0, 16, "steel")

	-- Central iron mooring collar deck (Y=13.0, bottom 12.2)
	p[#p + 1] = C(1.6, 15.6, 0, 13.0, 0, 0, 0, 90, "dark")
	p[#p + 1] = C(0.6, 16.4, 0, 13.8, 0, 0, 0, 90, "gold")

	-- Stacked conical brass airship mooring mast (up to Y=36.0)
	p[#p + 1] = C(6.2, 10.4, 0, 17.0, 0, 0, 0, 90, "gold")
	p[#p + 1] = C(1.1, 11.4, 0, 20.5, 0, 0, 0, 90, "dark")
	p[#p + 1] = C(0.6, 11.0, 0, 21.3, 0, 0, 0, 90, "accent", false)
	p[#p + 1] = C(5.8, 7.6, 0, 24.4, 0, 0, 0, 90, "gold")
	p[#p + 1] = C(2.8, 5.2, 0, 28.6, 0, 0, 0, 90, "lantern", false)
	p[#p + 1] = C(0.9, 6.4, 0, 30.3, 0, 0, 0, 90, "dark")
	p[#p + 1] = C(4.4, 2.8, 0, 32.8, 0, 0, 0, 90, "gold")
	p[#p + 1] = S(2.0, 0, 35.4, 0, "gold")

	-- 4 diagonal radial steel docking arms pointing NE, NW, SE, SW
	p[#p + 1] = BR(18.0, 1.4, 3.0, 11.5, 13.8, -11.5, 0, 45, 0, "steel")
	p[#p + 1] = BR(18.0, 1.4, 3.0, -11.5, 13.8, -11.5, 0, -45, 0, "steel")
	p[#p + 1] = BR(18.0, 1.4, 3.0, 11.5, 13.8, 11.5, 0, -45, 0, "steel")
	p[#p + 1] = BR(18.0, 1.4, 3.0, -11.5, 13.8, 11.5, 0, 45, 0, "steel")

	-- 4 flat timber-and-brass docking pads at arm tips (top Y=14.6, clear of all ports)
	for _, pt in ipairs({ { 17, -17 }, { -17, -17 }, { 17, 17 }, { -17, 17 } }) do
		p[#p + 1] = B(7.2, 1.2, 7.2, pt[1], 14.0, pt[2], "wood")
		p[#p + 1] = B(7.8, 0.5, 7.8, pt[1], 13.4, pt[2], "gold")
		p[#p + 1] = S(1.4, pt[1] * 1.15, 15.2, pt[2] * 1.15, "lantern", false)
	end

	-- Ground mooring bollards
	addLanternPost(p, 24, 15, 4.6)
	addLanternPost(p, -24, -15, 4.6)

	-- Grapple anchors above NE, SW pads and South mooring approach
	addAnchor(p, a, 19, 19.5, -19)
	addAnchor(p, a, -19, 19.5, 19)
	addAnchor(p, a, 0, 18.0, 16)

	return {
		id = "t4_c07",
		tier = 4,
		style = "shipyard",
		role = "any",
		name = "Mooring Mast Outpost",
		parts = p,
		sockets = { { 18, 0.2, 18 }, { 17, 14.8, -17 }, { -17, 14.8, 17 } },
		anchors = a,
		landing = { 0, 1.0, -17 },
	}
end

-- ============================================================================
-- 8. t4_c08: Crane Counterweight Deck
-- Massive swinging derrick balance box hovering at Y=16 over a lowered Y=-3.0
-- cargo bay ringed by flat Y=0 perimeter walkways and a suspended pallet.
-- ============================================================================
local function build_c08()
	local p, a = {}, {}

	-- Continuous lowered cargo bay floor at Y=-3.0
	p[#p + 1] = B(68, 2.6, 68, 0, -4.3, 0, "dark")

	-- Raised Y=0 perimeter deck framing the 24x24 sunken bay (X,Z in [-12, 12])
	p[#p + 1] = B(68, 3.0, 22, 0, -1.5, -23, "steel")
	p[#p + 1] = B(68, 3.0, 22, 0, -1.5, 23, "steel")
	p[#p + 1] = B(22, 3.0, 24, -23, -1.5, 0, "steel")
	p[#p + 1] = B(22, 3.0, 24, 23, -1.5, 0, "steel")

	-- Walkable ramp wedges on East & West bay edges (Y=-3.0 -> Y=0.0)
	p[#p + 1] = W(6.0, 3.0, 8.0, 9.0, -1.5, 0, 0, 0, 0, "metal")
	p[#p + 1] = W(6.0, 3.0, 8.0, -9.0, -1.5, 0, 0, 180, 0, "metal")

	-- Brass curb edging & amber bay warning strips around the sunken pit
	p[#p + 1] = B(25.2, 0.4, 0.8, 0, 0.2, -12.4, "gold", false)
	p[#p + 1] = B(25.2, 0.4, 0.8, 0, 0.2, 12.4, "gold", false)
	p[#p + 1] = B(0.8, 0.4, 25.2, -12.4, 0.2, 0, "gold", false)
	p[#p + 1] = B(0.8, 0.4, 25.2, 12.4, 0.2, 0, "gold", false)
	p[#p + 1] = B(16.0, 0.16, 0.8, 0, -2.92, -8.5, "accent", false)
	p[#p + 1] = B(16.0, 0.16, 0.8, 0, -2.92, 8.5, "accent", false)

	-- Sunken cargo bay timber crates
	p[#p + 1] = B(4.4, 2.8, 4.4, -7.5, -1.6, 8.0, "wood")
	p[#p + 1] = B(4.4, 2.8, 4.4, 7.5, -1.6, -8.0, "wood")

	-- Heavy NW slewing derrick pedestal & steel mast (X,Z in [-22, -14], clear of ports)
	p[#p + 1] = B(7.2, 12.0, 7.2, -18, 6.0, -18, "dark")
	p[#p + 1] = C(1.8, 8.2, -18, 12.6, -18, 0, 0, 90, "gold")
	p[#p + 1] = C(13.0, 3.2, -18, 19.6, -18, 0, 0, 90, "steel")

	-- Massive iron counterweight balance box cantilevered over NW corner (flat top Y=16.0)
	p[#p + 1] = B(14.0, 4.4, 14.0, -18, 13.8, -18, "dark")
	p[#p + 1] = B(14.8, 0.9, 14.8, -18, 12.4, -18, "gold")
	p[#p + 1] = B(12.8, 0.4, 12.8, -18, 15.85, -18, "metal")
	p[#p + 1] = B(13.8, 0.6, 0.8, -18, 16.3, -24.5, "steel")
	p[#p + 1] = B(0.8, 0.6, 13.8, -24.5, 16.3, -18, "steel")
	p[#p + 1] = S(1.6, -24.5, 17.5, -24.5, "lantern", false)

	-- Twin diagonal steel derrick boom girders extending over the sunken cargo bay
	p[#p + 1] = BR(34.0, 2.2, 1.4, -5.0, 21.0, -5.0, 0, -45, 10, "steel")
	p[#p + 1] = BR(34.0, 2.2, 1.4, -3.5, 21.0, -6.5, 0, -45, 10, "steel")
	p[#p + 1] = BR(22.0, 0.7, 0.7, -11.0, 23.0, -11.0, 0, -45, -14, "gold", false)
	p[#p + 1] = C(1.4, 3.6, 7.0, 23.4, 7.0, 0, -45, 0, "gold")

	-- Suspended timber cargo pallet hovering over sunken bay (flat top Y=12.2)
	p[#p + 1] = B(9.2, 1.0, 9.2, 6, 11.7, 6, "wood")
	p[#p + 1] = B(9.6, 0.4, 9.6, 6, 11.1, 6, "dark")
	p[#p + 1] = C(11.6, 0.5, 2.2, 17.5, 2.2, 0, 0, 90, "steel", false)
	p[#p + 1] = C(11.6, 0.5, 9.8, 17.5, 2.2, 0, 0, 90, "steel", false)
	p[#p + 1] = C(11.6, 0.5, 2.2, 17.5, 9.8, 0, 0, 90, "steel", false)
	p[#p + 1] = C(11.6, 0.5, 9.8, 17.5, 9.8, 0, 0, 90, "steel", false)

	-- Perimeter corner beacons & deck crates
	addLanternPost(p, 22, 22, 4.8)
	addLanternPost(p, -22, 22, 4.8)
	addLanternPost(p, 22, -22, 4.8)
	addCrate(p, 25, -16, 4.0, 2.8, 4.0, "wood")

	-- Grapple anchors
	addAnchor(p, a, -6, 19.5, -6)
	addAnchor(p, a, 6, 19.0, 6)
	addAnchor(p, a, -20, 19.5, -9)

	return {
		id = "t4_c08",
		tier = 4,
		style = "shipyard",
		role = "any",
		name = "Crane Counterweight Deck",
		parts = p,
		sockets = { { 0, -2.8, 0 }, { -22.2, 16.2, -14.5 }, { 6, 12.4, 6 } },
		anchors = a,
		landing = { 21, 1.0, 0 },
	}
end

-- ============================================================================
-- 9. t4_c09: Brass Rope-Reel Court
-- 3 giant horizontal brass-flanged cable drums framing a central court plus
-- an elevated SE grapple observation platform at Y=14.5.
-- ============================================================================
local function build_c09()
	local p, a = {}, {}
	addCrossDeck(p, "metal", "wood", "dark")

	-- Central court compass disc inlay
	p[#p + 1] = C(0.14, 14.0, 0, 0.07, 0, 0, 0, 90, "steel", false)
	p[#p + 1] = C(0.16, 9.8, 0, 0.08, 0, 0, 0, 90, "gold", false)

	-- Helper inline: giant horizontal cable reel (axis X if rz=0/ry=0, axis Z if ry=90)
	local function addReel(cx, cz, axisZ, coreMat)
		local ry = axisZ and 90 or 0
		p[#p + 1] = C(7.4, 8.2, cx, 5.2, cz, 0, ry, 0, coreMat)
		if axisZ then
			p[#p + 1] = C(0.9, 10.6, cx, 5.2, cz - 3.9, 0, 90, 0, "gold")
			p[#p + 1] = C(0.9, 10.6, cx, 5.2, cz + 3.9, 0, 90, 0, "gold")
			p[#p + 1] = C(10.6, 1.6, cx, 5.2, cz, 0, 90, 0, "dark")
			p[#p + 1] = B(6.4, 5.2, 1.6, cx, 2.6, cz - 4.8, "dark")
			p[#p + 1] = B(6.4, 5.2, 1.6, cx, 2.6, cz + 4.8, "dark")
		else
			p[#p + 1] = C(0.9, 10.6, cx - 3.9, 5.2, cz, 0, 0, 0, "gold")
			p[#p + 1] = C(0.9, 10.6, cx + 3.9, 5.2, cz, 0, 0, 0, "gold")
			p[#p + 1] = C(10.6, 1.6, cx, 5.2, cz, 0, 0, 0, "dark")
			p[#p + 1] = B(1.6, 5.2, 6.4, cx - 4.8, 2.6, cz, "dark")
			p[#p + 1] = B(1.6, 5.2, 6.4, cx + 4.8, 2.6, cz, "dark")
		end
	end

	-- 3 giant horizontal brass rope reels (NW, NE, SW quadrants)
	addReel(-18, -18, false, "wood")
	addReel(18, -18, true, "dark")
	addReel(-18, 18, true, "wood")

	-- Flat brake-pad maintenance deck straddling top of NW reel (top Y=10.8)
	p[#p + 1] = B(9.6, 0.8, 5.2, -18, 10.4, -18, "metal")
	p[#p + 1] = B(9.6, 0.3, 0.6, -18, 10.95, -20.3, "gold")

	-- Overhead tensioned rigging cables linking reels along outer edges (clear of ports)
	p[#p + 1] = C(28.0, 0.6, 0, 12.2, -18, 0, 0, 0, "steel", false)
	p[#p + 1] = C(28.0, 0.6, -18, 12.2, 0, 0, 90, 0, "steel", false)
	p[#p + 1] = B(24.0, 0.5, 0.5, 0, 12.8, -18, "accent", false)

	-- SE elevated grapple observation platform (top Y=14.5, clear of E & S ports)
	p[#p + 1] = B(13.6, 1.4, 13.6, 18, 13.8, 18, "wood")
	p[#p + 1] = B(14.2, 0.6, 14.2, 18, 13.0, 18, "gold")
	p[#p + 1] = B(1.8, 13.1, 1.8, 12.6, 6.55, 12.6, "steel")
	p[#p + 1] = B(1.8, 13.1, 1.8, 23.4, 6.55, 12.6, "steel")
	p[#p + 1] = B(1.8, 13.1, 1.8, 12.6, 6.55, 23.4, "steel")
	p[#p + 1] = B(1.8, 13.1, 1.8, 23.4, 6.55, 23.4, "steel")

	-- Brass observation railings + projecting grapple davit arm
	p[#p + 1] = B(13.6, 0.8, 0.8, 18, 14.9, 24.4, "gold")
	p[#p + 1] = B(0.8, 0.8, 13.6, 24.4, 14.9, 18, "gold")
	p[#p + 1] = BR(9.0, 1.0, 1.0, 12.6, 17.5, 12.6, 0, -45, -38, "steel")
	p[#p + 1] = S(1.6, 23.4, 15.8, 12.6, "lantern", false)
	p[#p + 1] = S(1.6, 12.6, 15.8, 23.4, "lantern", false)

	-- Overhead anchor stanchion posts on N and W flanks
	p[#p + 1] = C(17.5, 1.0, 0, 17.5, -18, 0, 0, 0, "dark", false)
	p[#p + 1] = C(17.5, 1.0, -18, 17.5, 0, 0, 90, 0, "dark", false)
	p[#p + 1] = S(1.4, -18, 18.6, 0, "lantern", false)
	p[#p + 1] = S(1.4, 0, 18.6, -18, "lantern", false)

	-- Grapple anchors
	addAnchor(p, a, 10.5, 18.2, 10.5)
	addAnchor(p, a, 0, 17.2, -18)
	addAnchor(p, a, -18, 17.2, 0)

	return {
		id = "t4_c09",
		tier = 4,
		style = "shipyard",
		role = "any",
		name = "Brass Rope-Reel Court",
		parts = p,
		sockets = { { 0, 0.2, 0 }, { 18, 14.7, 18 }, { -18, 11.0, -18 } },
		anchors = a,
		landing = { 0, 1.0, 17 },
	}
end

return {
	build_c01(),
	build_c02(),
	build_c03(),
	build_c04(),
	build_c05(),
	build_c06(),
	build_c07(),
	build_c08(),
	build_c09(),
}
