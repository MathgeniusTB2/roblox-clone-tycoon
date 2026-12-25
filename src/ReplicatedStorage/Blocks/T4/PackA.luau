-- Tier 4 Aether Shipyard Modular Block Presets (Pack A: t4_a01..t4_a09)
-- Pure-data Luau ModuleScript: 68x68 footprint, Y=0 cardinal ports, Y in [-6, +38].

local function P(sx, sy, sz, x, y, z, m, r, s, c, tr)
	local t = { sz = { sx, sy, sz }, p = { x, y, z }, m = m }
	if r and (r[1] ~= 0 or r[2] ~= 0 or r[3] ~= 0) then
		t.r = r
	end
	if s and s ~= "Block" then
		t.s = s
	end
	if c == false then
		t.c = false
	end
	if tr and tr ~= 0 then
		t.tr = tr
	end
	return t
end

local function B(sx, sy, sz, x, y, z, m, r, c, tr)
	return P(sx, sy, sz, x, y, z, m, r, "Block", c, tr)
end

local function C(h, d, x, y, z, m, r, c, tr)
	return P(h, d, d, x, y, z, m, r, "Cyl", c, tr)
end

local function U(h, d, x, y, z, m, c, tr)
	return P(h, d, d, x, y, z, m, { 0, 0, 90 }, "Cyl", c, tr)
end

local function S(d, x, y, z, m, c, tr)
	return P(d, d, d, x, y, z, m, nil, "Ball", c, tr)
end

local function W(sx, sy, sz, x, y, z, m, r, c)
	return P(sx, sy, sz, x, y, z, m, r, "Wedge", c, nil)
end

-- Exact 3D beam/cable along local X using r = {0, ry, rz} (identical in XYZ and YXZ Euler orders!)
local function round2(v)
	return math.floor(v * 100 + 0.5) / 100
end

local atan2 = math.atan2 or math.atan

local function Beam(x1, y1, z1, x2, y2, z2, th, m, c, shape)
	local dx, dy, dz = x2 - x1, y2 - y1, z2 - z1
	local horiz = math.sqrt(dx * dx + dz * dz)
	local len = math.sqrt(dx * dx + dy * dy + dz * dz)
	local rz = math.deg(atan2(dy, horiz))
	local ry = math.deg(atan2(-dz, dx))
	return P(
		round2(len), th, th,
		round2((x1 + x2) * 0.5),
		round2((y1 + y2) * 0.5),
		round2((z1 + z2) * 0.5),
		m,
		{ 0, round2(ry), round2(rz) },
		shape or "Block",
		c
	)
end

local function Anchor(x, y, z, d)
	local s = d or 3.0
	return B(s, s, s, x, y, z, "anchor")
end

local function addBaseRing(parts, innerHalf, mat)
	-- Solid perimeter frame covering all 4 cardinal ports (top = Y=0, underside down to Y=-4)
	local edge = 34
	local band = edge - innerHalf
	local mid = innerHalf + band * 0.5
	local dm = mat or "metal"
	table.insert(parts, B(68, 4, band, 0, -2, -mid, dm))
	table.insert(parts, B(68, 4, band, 0, -2, mid, dm))
	table.insert(parts, B(band, 4, innerHalf * 2, -mid, -2, 0, dm))
	table.insert(parts, B(band, 4, innerHalf * 2, mid, -2, 0, dm))
end

local function addBaseFull(parts, mat)
	table.insert(parts, B(68, 4, 68, 0, -2, 0, mat or "metal"))
	-- Subtle dark structural keel skirt under slab edges
	table.insert(parts, B(68, 1.5, 2, 0, -4.75, -33, "dark"))
	table.insert(parts, B(68, 1.5, 2, 0, -4.75, 33, "dark"))
	table.insert(parts, B(2, 1.5, 64, -33, -4.75, 0, "dark"))
	table.insert(parts, B(2, 1.5, 64, 33, -4.75, 0, "dark"))
end

-- ============================================================================
-- 1. t4_a01: Twin A-Frame Derrick
-- Opposing lattice crane frames suspending dual grapple nodes over a 24x24 chasm
-- ============================================================================
local function build_a01()
	local p = {}
	addBaseRing(p, 12, "metal")
	-- Pit safety steel curbing + glowing amber hazard strips
	table.insert(p, B(26, 0.5, 1.2, 0, 0.25, -12.6, "dark"))
	table.insert(p, B(26, 0.5, 1.2, 0, 0.25, 12.6, "dark"))
	table.insert(p, B(1.2, 0.5, 24, -12.6, 0.25, 0, "dark"))
	table.insert(p, B(1.2, 0.5, 24, 12.6, 0.25, 0, "dark"))
	table.insert(p, B(24, 0.2, 0.6, 0, 0.1, -11.9, "accent", nil, false))
	table.insert(p, B(24, 0.2, 0.6, 0, 0.1, 11.9, "accent", nil, false))
	table.insert(p, B(0.6, 0.2, 24, -11.9, 0.1, 0, "accent", nil, false))
	table.insert(p, B(0.6, 0.2, 24, 11.9, 0.1, 0, "accent", nil, false))

	-- Suspended central cargo sling platform (bonus risk-reward island inside chasm!)
	table.insert(p, B(11, 2, 11, 0, 4.5, 0, "wood"))
	table.insert(p, B(11.6, 0.6, 11.6, 0, 3.6, 0, "dark"))
	table.insert(p, B(11.4, 0.3, 0.5, 0, 5.4, -5.4, "gold"))
	table.insert(p, B(11.4, 0.3, 0.5, 0, 5.4, 5.4, "gold"))
	-- Sling chains rising to overhead derrick trolley
	table.insert(p, Beam(-5, 5.5, -5, 0, 26, 0, 0.35, "dark", false))
	table.insert(p, Beam(5, 5.5, -5, 0, 26, 0, 0.35, "dark", false))
	table.insert(p, Beam(-5, 5.5, 5, 0, 26, 0, 0.35, "dark", false))
	table.insert(p, Beam(5, 5.5, 5, 0, 26, 0, 0.35, "dark", false))

	-- West A-Frame derrick tower (outside W port: legs at Z=+-15, rising to apex (-14, 27, 0))
	table.insert(p, Beam(-18, 0, -15, -14, 27, -1, 1.8, "steel"))
	table.insert(p, Beam(-18, 0, 15, -14, 27, 1, 1.8, "steel"))
	table.insert(p, Beam(-16, 14, -7.5, -16, 14, 7.5, 1.2, "dark", false))
	table.insert(p, B(4.2, 2.2, 4.2, -18, 1.1, -15, "dark"))
	table.insert(p, B(4.2, 2.2, 4.2, -18, 1.1, 15, "dark"))
	table.insert(p, B(4, 3, 5, -14, 27.5, 0, "gold"))

	-- East A-Frame derrick tower (mirror)
	table.insert(p, Beam(18, 0, -15, 14, 27, -1, 1.8, "steel"))
	table.insert(p, Beam(18, 0, 15, 14, 27, 1, 1.8, "steel"))
	table.insert(p, Beam(16, 14, -7.5, 16, 14, 7.5, 1.2, "dark", false))
	table.insert(p, B(4.2, 2.2, 4.2, 18, 1.1, -15, "dark"))
	table.insert(p, B(4.2, 2.2, 4.2, 18, 1.1, 15, "dark"))
	table.insert(p, B(4, 3, 5, 14, 27.5, 0, "gold"))

	-- Overhead twin-rail lattice crane bridge
	table.insert(p, B(32, 2.2, 1.6, 0, 27.5, -1.8, "steel"))
	table.insert(p, B(32, 2.2, 1.6, 0, 27.5, 1.8, "steel"))
	table.insert(p, B(7, 1.8, 5.4, 0, 28.4, 0, "dark"))
	table.insert(p, B(30, 0.35, 0.4, 0, 26.2, -2.5, "accent", nil, false))
	table.insert(p, B(30, 0.35, 0.4, 0, 26.2, 2.5, "accent", nil, false))

	-- Dual grapple trolley hooks hanging from overhead derrick bridge
	table.insert(p, Beam(-6, 27, 0, -6, 18.8, 0, 0.45, "dark", false))
	table.insert(p, Anchor(-6, 17.5, 0, 3.0))
	table.insert(p, Beam(6, 27, 0, 6, 18.8, 0, 0.45, "dark", false))
	table.insert(p, Anchor(6, 17.5, 0, 3.0))

	-- Stacked cargo crates (NW high stack + SE low stack + NE timber pallet)
	table.insert(p, B(9, 4, 9, -22, 2, -22, "wood"))
	table.insert(p, B(7, 4, 7, -21, 6, -21, "slate"))
	table.insert(p, B(7.4, 0.4, 7.4, -21, 7.9, -21, "gold"))
	table.insert(p, B(8, 4, 8, 22, 2, 22, "wood"))
	table.insert(p, B(8.4, 0.4, 8.4, 22, 3.9, 22, "dark"))
	table.insert(p, B(7, 3, 7, 22, 1.5, -22, "slate"))
	table.insert(p, B(6, 3, 6, -22, 1.5, 22, "wood"))

	-- Warm amber cage work-lamps at derrick crown & corners
	table.insert(p, S(1.8, -14, 30.2, 0, "lantern", false))
	table.insert(p, S(1.8, 14, 30.2, 0, "lantern", false))
	table.insert(p, B(1.2, 3, 1.2, -16, 1.5, -18.5, "dark"))
	table.insert(p, S(1.2, -16, 3.4, -18.5, "lantern", false))
	table.insert(p, B(1.2, 3, 1.2, 16, 1.5, 18.5, "dark"))
	table.insert(p, S(1.2, 16, 3.4, 18.5, "lantern", false))

	return {
		id = "t4_a01",
		tier = 4,
		style = "shipyard",
		role = "any",
		name = "Twin A-Frame Derrick",
		parts = p,
		sockets = {
			{ 0, 5.7, 0 },
			{ -21, 8.2, -21 },
			{ 22, 4.2, 22 },
		},
		anchors = {
			{ -6, 17.5, 0 },
			{ 6, 17.5, 0 },
		},
		landing = { 0, 1.0, 28 },
	}
end

-- ============================================================================
-- 2. t4_a02: Sky-Skiff Drydock
-- Timber cradle holding wooden/brass sky-skiff w/ billowing angled canvas sails
-- ============================================================================
local function build_a02()
	local p = {}
	-- Drydock deck around recessed central keel trench (X in [-13,13], Z in [-10,10])
	table.insert(p, B(68, 4, 24, 0, -2, -22, "metal"))
	table.insert(p, B(68, 4, 24, 0, -2, 22, "metal"))
	table.insert(p, B(21, 4, 20, -23.5, -2, 0, "metal"))
	table.insert(p, B(21, 4, 20, 23.5, -2, 0, "metal"))
	-- Recessed drydock floor
	table.insert(p, B(28, 2, 22, 0, -4, 0, "dark"))
	-- Safety curb framing trench
	table.insert(p, B(27, 0.4, 0.8, 0, 0.2, -10.4, "accent", nil, false))
	table.insert(p, B(27, 0.4, 0.8, 0, 0.2, 10.4, "accent", nil, false))

	-- Timber drydock cradle ribs & keel chocks
	table.insert(p, B(20, 1.6, 2.2, 0, -2.2, 0, "wood"))
	for _, cx in ipairs({ -7, -2, 3, 8 }) do
		table.insert(p, Beam(cx, -3, -6.5, cx, 2.8, -3.5, 1.0, "wood"))
		table.insert(p, Beam(cx, -3, 6.5, cx, 2.8, 3.5, 1.0, "wood"))
	end

	-- Sky-Skiff hull oriented E-W (bow +X, stern -X)
	table.insert(p, B(17, 2.6, 8.6, -1, 1.9, 0, "dark"))
	table.insert(p, B(14, 1.8, 9.6, -1, 3.6, 0, "wood"))       -- mid hull deck (top = 4.5)
	table.insert(p, W(9.4, 4.4, 6.0, 9.0, 2.3, 0, "wood", { 0, -90, 0 })) -- pointed bow (+X)
	table.insert(p, B(8.5, 2.2, 10.0, -7.2, 5.4, 0, "wood"))   -- raised stern quarterdeck (top = 6.5)
	table.insert(p, B(8.9, 0.4, 10.4, -7.2, 6.3, 0, "gold"))   -- stern brass rail trim
	table.insert(p, B(14.4, 0.5, 0.6, -1, 4.4, -4.6, "gold"))
	table.insert(p, B(14.4, 0.5, 0.6, -1, 4.4, 4.6, "gold"))
	-- Bow flat platform for socket
	table.insert(p, B(6.5, 1.2, 6.8, 5.5, 3.9, 0, "wood"))     -- top = 4.5
	-- Twin rear brass sky-thruster engines
	table.insert(p, C(3.4, 2.8, -11.4, 3.1, -3.0, "gold"))
	table.insert(p, C(3.4, 2.8, -11.4, 3.1, 3.0, "gold"))
	table.insert(p, S(1.9, -13.0, 3.1, -3.0, "lantern", false))
	table.insert(p, S(1.9, -13.0, 3.1, 3.0, "lantern", false))

	-- Bowsprit & stern rigging boom
	table.insert(p, Beam(8.5, 4.2, 0, 13.5, 12.0, 0, 0.9, "wood"))
	table.insert(p, Beam(-9.5, 6.4, 0, -12.5, 14.5, 0, 0.8, "wood"))

	-- Central timber mast, brass collar, yardarms & billowing angled canvas sails
	table.insert(p, U(22, 1.6, -1, 15.0, 0, "wood"))
	table.insert(p, U(1.4, 2.4, -1, 9.2, 0, "gold"))
	table.insert(p, B(1.0, 1.0, 16, -1, 14.8, 0, "wood"))
	table.insert(p, B(0.9, 0.9, 12.5, -1, 22.8, 0, "wood"))
	-- Billowing sails (warm sand-cream canvas, angled slightly, c=false)
	table.insert(p, B(0.7, 8.2, 15.0, 0.5, 18.0, 0, "sand", { 0, 0, -14 }, false))
	table.insert(p, B(0.6, 5.4, 11.4, 0.1, 25.0, 0, "sand", { 0, 0, -10 }, false))
	table.insert(p, S(1.6, -1, 26.8, 0, "lantern", false))

	-- Dual grapple anchors hung off bowsprit & stern rigging boom (above Y=14)
	table.insert(p, Beam(13.5, 12.0, 0, 11.5, 15.5, 0, 0.4, "dark", false))
	table.insert(p, Anchor(11.5, 16.5, 0, 3.0))
	table.insert(p, Beam(-12.5, 14.5, 0, -11.5, 16.8, 0, 0.4, "dark", false))
	table.insert(p, Anchor(-11.5, 17.2, 0, 3.0))

	-- Drydock corner timber stacks, bollards & floodlamps
	table.insert(p, B(8, 4, 8, 21, 2, -21, "wood"))
	table.insert(p, B(8.4, 0.4, 8.4, 21, 3.9, -21, "gold"))
	table.insert(p, B(9, 3, 7, -21, 1.5, 21, "slate"))
	table.insert(p, U(2.2, 1.8, -16, 1.1, -13, "gold"))
	table.insert(p, U(2.2, 1.8, 16, 1.1, 13, "gold"))
	table.insert(p, B(1.2, 7.5, 1.2, -16, 3.75, -16, "dark"))
	table.insert(p, S(1.4, -16, 8.0, -16, "lantern", false))
	table.insert(p, B(1.2, 7.5, 1.2, 16, 3.75, 16, "dark"))
	table.insert(p, S(1.4, 16, 8.0, 16, "lantern", false))

	return {
		id = "t4_a02",
		tier = 4,
		style = "shipyard",
		role = "any",
		name = "Sky-Skiff Drydock",
		parts = p,
		sockets = {
			{ -7.2, 6.7, 0 },
			{ 5.5, 4.7, 0 },
			{ 21, 4.2, -21 },
		},
		anchors = {
			{ 11.5, 16.5, 0 },
			{ -11.5, 17.2, 0 },
		},
		landing = { 0, 1.0, 28 },
	}
end

-- ============================================================================
-- 3. t4_a03: Pulley Cargo Bay
-- Overhead gantry beam, cylindrical brass winch drum, dangling crate over open bay
-- ============================================================================
local function build_a03()
	local p = {}
	addBaseRing(p, 9.5, "metal")
	-- Hazard hatch collar around central 19x19 drop pit
	table.insert(p, B(21, 0.5, 1.2, 0, 0.25, -10.1, "dark"))
	table.insert(p, B(21, 0.5, 1.2, 0, 0.25, 10.1, "dark"))
	table.insert(p, B(1.2, 0.5, 19, -10.1, 0.25, 0, "dark"))
	table.insert(p, B(1.2, 0.5, 19, 10.1, 0.25, 0, "dark"))
	table.insert(p, B(19, 0.2, 0.5, 0, 0.1, -9.4, "accent", nil, false))
	table.insert(p, B(19, 0.2, 0.5, 0, 0.1, 9.4, "accent", nil, false))

	-- Four stout gantry corner columns strictly outside port corridors (|x|=18, |z|=13)
	for _, gx in ipairs({ -18, 18 }) do
		for _, gz in ipairs({ -13, 13 }) do
			table.insert(p, B(2.6, 24, 2.6, gx, 12, gz, "steel"))
			table.insert(p, B(4.0, 1.6, 4.0, gx, 0.8, gz, "dark"))
		end
	end
	-- Diagonal end struts
	table.insert(p, Beam(-18, 10, -13, -18, 22, 0, 1.1, "dark", false))
	table.insert(p, Beam(-18, 10, 13, -18, 22, 0, 1.1, "dark", false))
	table.insert(p, Beam(18, 10, -13, 18, 22, 0, 1.1, "dark", false))
	table.insert(p, Beam(18, 10, 13, 18, 22, 0, 1.1, "dark", false))

	-- Twin E-W overhead box-girder rails
	table.insert(p, B(40, 2.2, 2.2, 0, 24.5, -13, "steel"))
	table.insert(p, B(40, 2.2, 2.2, 0, 24.5, 13, "steel"))
	table.insert(p, B(38, 0.4, 0.5, 0, 23.2, -14.2, "accent", nil, false))
	table.insert(p, B(38, 0.4, 0.5, 0, 23.2, 14.2, "accent", nil, false))

	-- Central N-S trolley bridge + massive cylindrical brass winch drum
	table.insert(p, B(6.2, 2.0, 29, 0, 25.8, 0, "dark"))
	table.insert(p, C(9.5, 5.4, 0, 28.5, 0, "gold", { 0, 90, 0 }))
	table.insert(p, C(1.2, 6.8, 0, 28.5, -4.6, "dark", { 0, 90, 0 }))
	table.insert(p, C(1.2, 6.8, 0, 28.5, 4.6, "dark", { 0, 90, 0 }))
	-- Lower E-W grapple spreader bar hung under trolley
	table.insert(p, Beam(-11, 20.8, 0, 11, 20.8, 0, 1.0, "steel"))
	table.insert(p, Beam(-11, 20.8, 0, -11, 24.8, 0, 0.45, "dark", false))
	table.insert(p, Beam(11, 20.8, 0, 11, 24.8, 0, 0.45, "dark", false))

	-- Dangling wooden cargo crate over the open hatch (top = Y=10.0)
	table.insert(p, B(10, 6, 10, 0, 7.0, 0, "wood"))
	table.insert(p, B(10.6, 0.8, 10.6, 0, 4.2, 0, "dark"))
	table.insert(p, B(10.6, 0.8, 10.6, 0, 9.6, 0, "steel"))
	table.insert(p, Beam(-4.2, 10.0, -4.2, 0, 26.0, 0, 0.4, "dark", false))
	table.insert(p, Beam(4.2, 10.0, -4.2, 0, 26.0, 0, 0.4, "dark", false))
	table.insert(p, Beam(-4.2, 10.0, 4.2, 0, 26.0, 0, 0.4, "dark", false))
	table.insert(p, Beam(4.2, 10.0, 4.2, 0, 26.0, 0, 0.4, "dark", false))

	-- Dual grapple anchors under spreader bar ends
	table.insert(p, Beam(-11, 20.8, 0, -11, 19.3, 0, 0.45, "gold", false))
	table.insert(p, Anchor(-11, 18.0, 0, 3.0))
	table.insert(p, Beam(11, 20.8, 0, 11, 19.3, 0, 0.45, "gold", false))
	table.insert(p, Anchor(11, 18.0, 0, 3.0))

	-- Corner shipping pallets, barrels & warm amber lamps
	table.insert(p, B(9, 4, 9, -22, 2, -22, "wood"))
	table.insert(p, B(7, 2, 7, -22, 5, -22, "slate"))
	table.insert(p, B(9, 2, 9, 22, 1, 22, "wood"))
	table.insert(p, U(3.6, 2.6, 24, 1.8, -21, "wood"))
	table.insert(p, U(3.6, 2.6, 21, 1.8, -24, "gold"))
	table.insert(p, U(3.6, 2.6, -24, 1.8, 22, "wood"))
	table.insert(p, S(1.6, -18, 26.2, -13, "lantern", false))
	table.insert(p, S(1.6, 18, 26.2, -13, "lantern", false))
	table.insert(p, S(1.6, -18, 26.2, 13, "lantern", false))
	table.insert(p, S(1.6, 18, 26.2, 13, "lantern", false))

	return {
		id = "t4_a03",
		tier = 4,
		style = "shipyard",
		role = "any",
		name = "Pulley Cargo Bay",
		parts = p,
		sockets = {
			{ 0, 10.2, 0 },
			{ -22, 6.2, -22 },
			{ 22, 2.2, 22 },
		},
		anchors = {
			{ -11, 18.0, 0 },
			{ 11, 18.0, 0 },
		},
		landing = { 0, 1.0, 28 },
	}
end

-- ============================================================================
-- 4. t4_a04: Freight Catwalk Maze
-- Raised steel grating walkways + hanging anchor swing to +14 stud crane loft
-- ============================================================================
local function build_a04()
	local p = {}
	-- Ground cross-walkway connecting all 4 cardinal ports (width 20) + outer dark border
	table.insert(p, B(20, 4, 68, 0, -2, 0, "metal"))
	table.insert(p, B(68, 4, 20, 0, -2, 0, "metal"))
	-- Subtle sunken framing pits in the 4 quadrants at Y=-2.5
	for _, qx in ipairs({ -22, 22 }) do
		for _, qz in ipairs({ -22, 22 }) do
			table.insert(p, B(24, 2, 24, qx, -3.5, qz, "dark"))
		end
	end
	-- Safety accent lines guiding ground cross-paths
	table.insert(p, B(0.6, 0.2, 66, -9.5, 0.1, 0, "accent", nil, false))
	table.insert(p, B(0.6, 0.2, 66, 9.5, 0.1, 0, "accent", nil, false))

	-- Stepped steel rampart stairs climbing from SW deck (Y=0) to West Mid Catwalk (Y=7.0), clear of W port!
	table.insert(p, B(10, 2.0, 6, -17, 1.0, 25, "steel"))
	table.insert(p, B(10, 4.0, 6, -17, 2.0, 20, "steel"))
	table.insert(p, B(10, 5.5, 5, -17, 2.75, 15.5, "slate"))

	-- West Mid Catwalk (Y=7.0) & rails (x in [-22,-12], keeping W port x<=-24 wide open!)
	table.insert(p, B(10, 1.4, 26, -17, 6.3, 0, "metal"))
	table.insert(p, B(1.2, 6.8, 1.2, -21.4, 3.4, 11, "dark"))
	table.insert(p, B(1.2, 6.8, 1.2, -21.4, 3.4, -11, "dark"))
	table.insert(p, B(0.6, 1.8, 25, -21.7, 7.9, 0, "gold"))
	table.insert(p, B(10, 0.35, 0.5, -17, 6.9, 12.6, "accent", nil, false))

	-- NW Upper Transfer Deck (top Y=10.5)
	table.insert(p, B(16, 1.6, 14, -20, 9.7, -20, "steel"))
	table.insert(p, B(1.6, 10.2, 1.6, -26, 5.1, -26, "dark"))
	table.insert(p, B(1.6, 10.2, 1.6, -14, 5.1, -26, "dark"))
	table.insert(p, B(1.6, 10.2, 1.6, -26, 5.1, -14, "dark"))
	table.insert(p, B(0.6, 1.6, 14, -27.6, 11.3, -20, "gold"))
	table.insert(p, B(16, 0.35, 0.5, -20, 10.4, -13.2, "accent", nil, false))
	-- Connector step from W mid catwalk (7.0) to NW transfer deck (10.5)
	table.insert(p, B(8, 1.2, 5, -17, 8.1, -12.5, "steel"))

	-- Overhead North swing truss (bottom > 14.5 above N port walkway!)
	table.insert(p, Beam(-14, 12, -20, -14, 24, -20, 1.5, "steel"))
	table.insert(p, Beam(14, 14, -20, 14, 24, -20, 1.5, "steel"))
	table.insert(p, B(30, 1.6, 1.8, 0, 24, -20, "steel"))
	table.insert(p, Beam(0, 23.5, -20, 0, 20.5, -20, 0.45, "dark", false))
	table.insert(p, Anchor(0, 19.2, -20, 3.0))

	-- NE +14 stud Crane Loft (exact top = Y=14.0!)
	table.insert(p, B(16, 2.0, 16, 20, 13.0, -20, "metal"))
	table.insert(p, B(1.8, 14.0, 1.8, 13.5, 7.0, -13.5, "dark"))
	table.insert(p, B(1.8, 14.0, 1.8, 26.5, 7.0, -13.5, "dark"))
	table.insert(p, B(1.8, 14.0, 1.8, 26.5, 7.0, -26.5, "dark"))
	table.insert(p, B(1.8, 14.0, 1.8, 13.5, 7.0, -26.5, "dark"))
	-- Crane loft open cabin roof + amber beacon + brass console
	table.insert(p, B(16.4, 0.4, 0.6, 20, 13.9, -12.2, "accent", nil, false))
	table.insert(p, B(0.8, 7.0, 0.8, 26, 17.5, -26, "steel"))
	table.insert(p, B(0.8, 7.0, 0.8, 14, 17.5, -26, "steel"))
	table.insert(p, B(14, 1.0, 7, 20, 21.2, -24, "dark"))
	table.insert(p, B(4.5, 2.4, 2.0, 22, 15.2, -24.5, "gold"))
	table.insert(p, S(1.6, 20, 22.8, -24, "lantern", false))

	-- East side grapple arm linking NE loft (+14) to SE Freight Deck (+8.5)
	table.insert(p, B(2.0, 1.6, 28, 20, 23.0, 0, "steel"))
	table.insert(p, Beam(20, 22.4, 0, 20, 19.6, 0, 0.45, "dark", false))
	table.insert(p, Anchor(20, 18.2, 0, 3.0))

	-- SE Freight Observation Deck (top = Y=8.5)
	table.insert(p, B(14, 1.6, 14, 20, 7.7, 20, "metal"))
	table.insert(p, B(1.6, 8.2, 1.6, 14, 4.1, 14, "dark"))
	table.insert(p, B(1.6, 8.2, 1.6, 26, 4.1, 26, "dark"))
	table.insert(p, B(1.6, 8.2, 1.6, 26, 4.1, 14, "dark"))
	table.insert(p, B(0.6, 1.6, 14, 26.8, 9.3, 20, "gold"))
	table.insert(p, S(1.3, 14, 9.6, 14, "lantern", false))
	table.insert(p, S(1.3, -14, 11.8, -14, "lantern", false))

	return {
		id = "t4_a04",
		tier = 4,
		style = "shipyard",
		role = "any",
		name = "Freight Catwalk Maze",
		parts = p,
		sockets = {
			{ 20, 14.2, -20 },
			{ -20, 10.7, -20 },
			{ 20, 8.7, 20 },
		},
		anchors = {
			{ 0, 19.2, -20 },
			{ 20, 18.2, 0 },
		},
		landing = { 0, 1.0, 28 },
	}
end

-- ============================================================================
-- 5. t4_a05: Foundry Smelter Deck
-- Twin iron smokestacks w/ warm amber furnace glow + steel ramparts + overhead catwalk
-- ============================================================================
local function build_a05()
	local p = {}
	addBaseFull(p, "slate")
	-- Central steel foundry casting floor cross
	table.insert(p, B(20, 0.2, 68, 0, -0.05, 0, "metal"))
	table.insert(p, B(68, 0.2, 20, 0, -0.05, 0, "metal"))
	-- Glowing molten slag channels inset along the flanks (c=false)
	table.insert(p, B(2.6, 0.3, 14, -10.5, 0.05, 0, "lantern", nil, false))
	table.insert(p, B(2.6, 0.3, 14, 10.5, 0.05, 0, "lantern", nil, false))
	table.insert(p, B(0.8, 0.6, 15, -12.1, 0.3, 0, "dark"))
	table.insert(p, B(0.8, 0.6, 15, 12.1, 0.3, 0, "dark"))

	-- West Smokestack (NW corner, towering to Y=32!)
	table.insert(p, B(12, 5.0, 12, -19, 2.5, -17, "dark"))
	table.insert(p, B(12.6, 0.7, 12.6, -19, 5.0, -17, "steel"))
	table.insert(p, U(25, 7.6, -19, 17.5, -17, "dark"))
	table.insert(p, U(1.4, 8.8, -19, 12.0, -17, "gold"))
	table.insert(p, U(1.4, 8.8, -19, 21.0, -17, "gold"))
	table.insert(p, U(2.2, 9.4, -19, 30.2, -17, "steel"))
	table.insert(p, U(1.2, 6.2, -19, 31.2, -17, "lantern", false))
	-- Furnace firebox slit glowing warmly on East face
	table.insert(p, B(0.8, 3.2, 5.2, -12.8, 2.4, -17, "lantern", nil, false))
	table.insert(p, B(1.2, 0.8, 6.0, -12.6, 4.2, -17, "steel"))
	table.insert(p, B(1.2, 3.4, 0.7, -12.6, 2.4, -17, "dark"))

	-- East Smokestack (NE corner, towering to Y=32!)
	table.insert(p, B(12, 5.0, 12, 19, 2.5, -17, "dark"))
	table.insert(p, B(12.6, 0.7, 12.6, 19, 5.0, -17, "steel"))
	table.insert(p, U(25, 7.6, 19, 17.5, -17, "dark"))
	table.insert(p, U(1.4, 8.8, 19, 12.0, -17, "gold"))
	table.insert(p, U(1.4, 8.8, 19, 21.0, -17, "gold"))
	table.insert(p, U(2.2, 9.4, 19, 30.2, -17, "steel"))
	table.insert(p, U(1.2, 6.2, 19, 31.2, -17, "lantern", false))
	-- Furnace firebox slit glowing warmly on West face
	table.insert(p, B(0.8, 3.2, 5.2, 12.8, 2.4, -17, "lantern", nil, false))
	table.insert(p, B(1.2, 0.8, 6.0, 12.6, 4.2, -17, "steel"))
	table.insert(p, B(1.2, 3.4, 0.7, 12.6, 2.4, -17, "dark"))

	-- Overhead smelter catwalk spanning between twin smokestacks (bottom Y=14.3 > 14!)
	table.insert(p, B(26, 1.8, 8.0, 0, 15.2, -17, "metal"))
	table.insert(p, B(26, 0.4, 0.6, 0, 15.9, -20.8, "accent", nil, false))
	table.insert(p, B(26, 0.4, 0.6, 0, 15.9, -13.2, "accent", nil, false))
	-- High overhead crucible beam + Anchor 1
	table.insert(p, B(30, 1.6, 1.8, 0, 24.5, -17, "steel"))
	table.insert(p, Beam(0, 24.0, -17, 0, 21.0, -17, 0.45, "dark", false))
	table.insert(p, Anchor(0, 19.6, -17, 3.0))

	-- SW Steel Rampart Deck (top Y=6.5) w/ stepped flank access
	table.insert(p, B(12, 6.5, 12, -19, 3.25, 18, "steel"))
	table.insert(p, B(12.6, 0.6, 12.6, -19, 6.2, 18, "dark"))
	table.insert(p, B(12.2, 1.4, 1.0, -19, 7.2, 23.6, "gold"))
	table.insert(p, B(1.0, 1.4, 12.2, -24.6, 7.2, 18, "gold"))
	table.insert(p, B(6, 3.2, 6, -26, 1.6, 13, "slate"))

	-- SE Casting Rampart Deck (top Y=4.0)
	table.insert(p, B(12, 4.0, 12, 19, 2.0, 18, "steel"))
	table.insert(p, B(12.6, 0.5, 12.6, 19, 3.8, 18, "dark"))
	table.insert(p, B(12.2, 1.2, 1.0, 19, 4.6, 23.6, "gold"))

	-- Southern crucible grapple jib between SW & SE ramparts (clear above Y=14!)
	table.insert(p, B(1.8, 18, 1.8, -15, 9, 16, "dark"))
	table.insert(p, B(1.8, 18, 1.8, 15, 9, 16, "dark"))
	table.insert(p, B(32, 1.6, 1.8, 0, 18.8, 16, "steel"))
	table.insert(p, Beam(0, 18.0, 16, 0, 16.8, 16, 0.45, "dark", false))
	table.insert(p, Anchor(0, 15.6, 16, 3.0))

	-- Industrial corner beacons
	table.insert(p, S(1.4, -15, 19.8, 16, "lantern", false))
	table.insert(p, S(1.4, 15, 19.8, 16, "lantern", false))

	return {
		id = "t4_a05",
		tier = 4,
		style = "shipyard",
		role = "any",
		name = "Foundry Smelter Deck",
		parts = p,
		sockets = {
			{ -7, 16.3, -17 },
			{ -19, 6.7, 18 },
			{ 19, 4.2, 18 },
		},
		anchors = {
			{ 0, 19.6, -17 },
			{ 0, 15.6, 16 },
		},
		landing = { 0, 1.0, 28 },
	}
end

-- ============================================================================
-- 6. t4_a06: Rigging Winch Tower
-- Central steel hoist mast w/ 4 taut guy-cables, coiled rope drums, high lookout
-- ============================================================================
local function build_a06()
	local p = {}
	addBaseFull(p, "metal")
	-- Subtle octagonal deck accent bands
	table.insert(p, B(66, 0.2, 0.6, 0, 0.1, -10.5, "accent", nil, false))
	table.insert(p, B(66, 0.2, 0.6, 0, 0.1, 10.5, "accent", nil, false))
	table.insert(p, B(0.6, 0.2, 66, -10.5, 0.1, 0, "accent", nil, false))
	table.insert(p, B(0.6, 0.2, 66, 10.5, 0.1, 0, "accent", nil, false))

	-- Central mast plinth (compact 8x8 leaving 12+ stud bypass corridors all around!)
	table.insert(p, B(8, 3.0, 8, 0, 1.5, 0, "dark"))
	table.insert(p, B(9, 0.8, 9, 0, 0.4, 0, "steel"))
	table.insert(p, U(1.4, 5.4, 0, 3.6, 0, "gold"))

	-- Tall steel hoist mast rising to Y=33 + brass rings + lantern masthead beacon
	table.insert(p, U(30, 3.2, 0, 17.5, 0, "steel"))
	table.insert(p, U(1.4, 4.4, 0, 9.5, 0, "gold"))
	table.insert(p, U(1.4, 4.4, 0, 15.0, 0, "gold"))
	table.insert(p, U(1.4, 4.4, 0, 24.5, 0, "gold"))
	table.insert(p, S(2.4, 0, 33.8, 0, "lantern", false))

	-- High crow's-nest lookout platform (top = Y=16.5, bottom = 14.9 > 14!)
	table.insert(p, B(16, 1.6, 16, 0, 15.7, 0, "wood"))
	table.insert(p, B(16.6, 0.5, 16.6, 0, 14.9, 0, "dark"))
	-- Corner stanchions & safety rail frame on lookout
	for _, cx in ipairs({ -7.4, 7.4 }) do
		for _, cz in ipairs({ -7.4, 7.4 }) do
			table.insert(p, B(0.9, 3.2, 0.9, cx, 18.1, cz, "steel"))
		end
	end
	table.insert(p, B(15.6, 0.4, 0.5, 0, 19.3, -7.4, "accent", nil, false))
	table.insert(p, B(15.6, 0.4, 0.5, 0, 19.3, 7.4, "accent", nil, false))

	-- Crossing upper rigging yardarms at Y=25.5
	table.insert(p, B(34, 1.5, 1.5, 0, 25.5, 0, "steel"))
	table.insert(p, B(1.5, 1.5, 30, 0, 26.8, 0, "steel"))

	-- Dual grapple anchors hung off E-W yardarm ends (above Y=14!)
	table.insert(p, Beam(-14, 25.0, 0, -14, 20.6, 0, 0.4, "dark", false))
	table.insert(p, Anchor(-14, 19.2, 0, 3.0))
	table.insert(p, Beam(14, 25.0, 0, 14, 20.6, 0, 0.4, "dark", false))
	table.insert(p, Anchor(14, 19.2, 0, 3.0))

	-- 4 exact taut diagonal guy-cables from mast collar to corner bollards (rx=0 exact!)
	table.insert(p, Beam(-2, 24.5, -2, -21, 2.0, -21, 0.45, "dark", false))
	table.insert(p, Beam(2, 24.5, -2, 21, 2.0, -21, 0.45, "dark", false))
	table.insert(p, Beam(-2, 24.5, 2, -21, 2.0, 21, 0.45, "dark", false))
	table.insert(p, Beam(2, 24.5, 2, 21, 2.0, 21, 0.45, "dark", false))
	-- Corner cable anchor bollards
	for _, bx in ipairs({ -21, 21 }) do
		for _, bz in ipairs({ -21, 21 }) do
			table.insert(p, U(2.6, 3.2, bx, 1.3, bz, "gold"))
			table.insert(p, B(4.4, 0.8, 4.4, bx, 0.4, bz, "dark"))
		end
	end

	-- Coiled rope/cable drums & crate pads in quadrants (clear of ports & cables!)
	table.insert(p, C(5.0, 4.4, -22, 2.2, -12, "wood"))
	table.insert(p, C(0.8, 5.6, -24.5, 2.2, -12, "gold"))
	table.insert(p, C(0.8, 5.6, -19.5, 2.2, -12, "gold"))
	table.insert(p, B(8, 3.0, 7, 17, 1.5, 13, "slate"))
	table.insert(p, C(5.0, 4.4, 22, 2.2, -13, "wood", { 0, 90, 0 }))
	table.insert(p, B(7, 4.0, 7, -17, 2.0, 14, "wood"))
	table.insert(p, S(1.4, -21, 3.8, -21, "lantern", false))
	table.insert(p, S(1.4, 21, 3.8, 21, "lantern", false))

	return {
		id = "t4_a06",
		tier = 4,
		style = "shipyard",
		role = "any",
		name = "Rigging Winch Tower",
		parts = p,
		sockets = {
			{ 5, 16.7, 5 },
			{ -17, 4.2, 14 },
			{ 17, 3.2, 13 },
		},
		anchors = {
			{ -14, 19.2, 0 },
			{ 14, 19.2, 0 },
		},
		landing = { 0, 1.0, 28 },
	}
end

-- ============================================================================
-- 7. t4_a07: Barge Loading Slip
-- Side timber dock pier, brass mooring bollards, moored barge, grapple bar over slip
-- ============================================================================
local function build_a07()
	local p = {}
	-- N and S decks (full width, closing slip ends)
	table.insert(p, B(68, 4, 16, 0, -2, -26, "metal"))
	table.insert(p, B(68, 4, 16, 0, -2, 26, "metal"))
	-- West side timber dock pier (Y=0)
	table.insert(p, B(24, 4, 36, -22, -2, 0, "wood"))
	-- East side steel unloading wharf (Y=0)
	table.insert(p, B(24, 4, 36, 22, -2, 0, "metal"))
	-- Recessed barge slip water basin (X in [-10,10], Z in [-18,18])
	table.insert(p, B(20, 1.5, 36, 0, -4.5, 0, "dark"))
	table.insert(p, B(20, 0.8, 36, 0, -2.8, 0, "water", nil, false, 0.25))

	-- Safety slip curbs & dark timber pier fender posts
	table.insert(p, B(0.8, 0.4, 35, -10.4, 0.2, 0, "accent", nil, false))
	table.insert(p, B(0.8, 0.4, 35, 10.4, 0.2, 0, "accent", nil, false))
	for _, fz in ipairs({ -14, -5, 5, 14 }) do
		table.insert(p, U(4.2, 1.5, -10.5, -0.4, fz, "dark"))
	end

	-- Chunky brushed brass mooring bollards on West timber pier & East wharf
	for _, bz in ipairs({ -14, 14 }) do
		table.insert(p, U(2.2, 2.0, -14, 1.1, bz, "gold"))
		table.insert(p, U(0.6, 2.8, -14, 2.3, bz, "gold"))
		table.insert(p, U(2.2, 2.0, 14, 1.1, bz, "gold"))
		table.insert(p, U(0.6, 2.8, 14, 2.3, bz, "gold"))
	end

	-- Moored flat-deck cargo barge floating in the recessed slip (top = Y=0.6)
	table.insert(p, B(13, 2.4, 22, 0, -0.6, 0, "dark"))
	table.insert(p, B(11.8, 0.5, 20.8, 0, 0.65, 0, "wood"))
	table.insert(p, B(12.2, 0.4, 0.8, 0, 0.7, -10.2, "gold"))
	table.insert(p, B(12.2, 0.4, 0.8, 0, 0.7, 10.2, "gold"))
	-- Stacked cargo crate centered on barge (top = Y=4.6)
	table.insert(p, B(8, 3.8, 8, 0, 2.7, 0, "wood"))
	table.insert(p, B(8.5, 0.5, 8.5, 0, 4.35, 0, "steel"))
	table.insert(p, U(2.6, 2.2, 0, 2.1, -7.2, "slate"))
	table.insert(p, U(2.6, 2.2, 0, 2.1, 7.2, "gold"))

	-- Slipway overhead portal towers (at X=+-13, Z=+-16, clear of all 4 ports!)
	for _, px in ipairs({ -13, 13 }) do
		for _, pz in ipairs({ -16, 16 }) do
			table.insert(p, B(2.0, 18, 2.0, px, 9, pz, "steel"))
		end
	end
	-- Overhead grapple bar rails along X=+-0 and Z=+-10 above the loading slot
	table.insert(p, B(2.0, 1.6, 34, -13, 18.2, 0, "steel"))
	table.insert(p, B(2.0, 1.6, 34, 13, 18.2, 0, "steel"))
	table.insert(p, B(28, 1.4, 1.6, 0, 18.2, -8, "gold"))
	table.insert(p, B(28, 1.4, 1.6, 0, 18.2, 8, "gold"))

	-- Dual glowing grapple anchors dangling over recessed slip
	table.insert(p, Anchor(0, 16.0, -8, 3.0))
	table.insert(p, Anchor(0, 16.0, 8, 3.0))

	-- Elevated NE wharf loading platform (top Y=9.5) + SW timber pier cargo pallet
	table.insert(p, B(12, 2.0, 12, 22, 8.5, -18, "metal"))
	table.insert(p, B(1.6, 7.6, 1.6, 26, 3.8, -22, "dark"))
	table.insert(p, B(1.6, 7.6, 1.6, 18, 3.8, -22, "dark"))
	table.insert(p, B(1.6, 7.6, 1.6, 26, 3.8, -14, "dark"))
	table.insert(p, B(8, 3.0, 8, -22, 1.5, 19, "wood"))
	table.insert(p, B(8.4, 0.4, 8.4, -22, 2.9, 19, "dark"))

	-- Pier warning lanterns
	table.insert(p, S(1.5, -13, 19.6, -16, "lantern", false))
	table.insert(p, S(1.5, 13, 19.6, -16, "lantern", false))
	table.insert(p, S(1.5, -13, 19.6, 16, "lantern", false))
	table.insert(p, S(1.5, 13, 19.6, 16, "lantern", false))

	return {
		id = "t4_a07",
		tier = 4,
		style = "shipyard",
		role = "any",
		name = "Barge Loading Slip",
		parts = p,
		sockets = {
			{ 0, 4.8, 0 },
			{ 22, 9.7, -18 },
			{ -22, 3.2, 19 },
		},
		anchors = {
			{ 0, 16.0, -8 },
			{ 0, 16.0, 8 },
		},
		landing = { 0, 1.0, 28 },
	}
end

-- ============================================================================
-- 8. t4_a08: Fuel Tank Platform
-- Riveted horizontal brass & steel cistern drums + overhead catwalk + side grapple
-- ============================================================================
local function build_a08()
	local p = {}
	addBaseFull(p, "metal")
	-- Glowing safety lane guides framing wide central thoroughfare
	table.insert(p, B(0.6, 0.2, 64, -9.8, 0.1, 0, "accent", nil, false))
	table.insert(p, B(0.6, 0.2, 64, 9.8, 0.1, 0, "accent", nil, false))

	-- Four horizontal riveted brass/steel fuel cisterns in the 4 quadrants
	local function addCistern(cx, cz, drumMat, ringMat)
		table.insert(p, C(13.0, 6.8, cx, 4.8, cz, drumMat))
		table.insert(p, S(6.6, cx - 6.5, 4.8, cz, drumMat))
		table.insert(p, S(6.6, cx + 6.5, 4.8, cz, drumMat))
		table.insert(p, C(0.9, 7.6, cx - 3.6, 4.8, cz, ringMat))
		table.insert(p, C(0.9, 7.6, cx + 3.6, 4.8, cz, ringMat))
		-- Heavy bolted iron saddle cradle plinth
		table.insert(p, B(10.6, 2.8, 6.2, cx, 1.4, cz, "dark"))
	end
	addCistern(-19, -19, "gold", "steel")
	addCistern(19, -19, "steel", "gold")
	addCistern(-19, 19, "steel", "gold")
	addCistern(19, 19, "gold", "steel")

	-- Flat steel grating maintenance pads perched atop NW & SE cisterns (top = Y=8.8)
	table.insert(p, B(13, 1.0, 8, -19, 8.3, -19, "slate"))
	table.insert(p, B(13, 1.0, 8, 19, 8.3, 19, "slate"))
	-- Sight-glass fuel lamps on SW & NE tanks
	table.insert(p, S(1.6, -12, 5.2, 19, "lantern", false))
	table.insert(p, S(1.6, 12, 5.2, -19, "lantern", false))

	-- Overhead steel catwalk linking NW & NE cisterns above the N canyon (bottom 14.3 > 14!)
	table.insert(p, B(1.6, 15.2, 1.6, -12, 7.6, -19, "dark"))
	table.insert(p, B(1.6, 15.2, 1.6, 12, 7.6, -19, "dark"))
	table.insert(p, B(26, 1.6, 8.0, 0, 15.1, -19, "metal"))
	table.insert(p, B(26, 0.4, 0.5, 0, 15.8, -22.8, "accent", nil, false))
	table.insert(p, B(26, 0.4, 0.5, 0, 15.8, -15.2, "accent", nil, false))

	-- Overhead fuel pipe manifold arch & Anchor 1 above North canyon
	table.insert(p, B(1.6, 7.2, 1.6, -12, 19.0, -19, "steel"))
	table.insert(p, B(1.6, 7.2, 1.6, 12, 19.0, -19, "steel"))
	table.insert(p, C(25, 2.2, 0, 22.8, -19, "gold"))
	table.insert(p, Beam(0, 21.8, -19, 0, 19.8, -19, 0.45, "dark", false))
	table.insert(p, Anchor(0, 18.6, -19, 3.0))

	-- Side East steel jib linking NE & SE cisterns + Anchor 2
	table.insert(p, B(1.6, 19.2, 1.6, 20, 9.6, -11, "dark"))
	table.insert(p, B(1.6, 19.2, 1.6, 20, 9.6, 11, "dark"))
	table.insert(p, B(2.0, 1.8, 25, 20, 19.6, 0, "steel"))
	table.insert(p, Beam(20, 18.8, 0, 20, 17.6, 0, 0.45, "dark", false))
	table.insert(p, Anchor(20, 16.4, 0, 3.0))

	-- Corner warning beacons
	table.insert(p, S(1.4, -12, 23.8, -19, "lantern", false))
	table.insert(p, S(1.4, 12, 23.8, -19, "lantern", false))
	table.insert(p, S(1.4, 20, 21.2, 11, "lantern", false))

	return {
		id = "t4_a08",
		tier = 4,
		style = "shipyard",
		role = "any",
		name = "Fuel Tank Platform",
		parts = p,
		sockets = {
			{ -7, 16.1, -19 },
			{ -19, 9.0, -19 },
			{ 19, 9.0, 19 },
		},
		anchors = {
			{ 0, 18.6, -19 },
			{ 20, 16.4, 0 },
		},
		landing = { 0, 1.0, 28 },
	}
end

-- ============================================================================
-- 9. t4_a09: Hammerhead Overlook
-- Cantilevered shipyard derrick swinging a beacon anchor above stacked iron ingots
-- ============================================================================
local function build_a09()
	local p = {}
	addBaseFull(p, "metal")
	-- Deck accent guides framing wide open N-S & E-W cargo staging lanes
	table.insert(p, B(64, 0.2, 0.6, 0, 0.1, -9.8, "accent", nil, false))
	table.insert(p, B(64, 0.2, 0.6, 0, 0.1, 9.8, "accent", nil, false))
	table.insert(p, B(0.6, 0.2, 64, -9.8, 0.1, 0, "accent", nil, false))
	table.insert(p, B(0.6, 0.2, 64, 9.8, 0.1, 0, "accent", nil, false))

	-- Hammerhead Crane anchored solidly in NW quadrant (-19, 0, -19)
	table.insert(p, B(12, 4.0, 12, -19, 2.0, -19, "slate"))
	table.insert(p, B(12.8, 0.7, 12.8, -19, 4.0, -19, "dark"))
	table.insert(p, B(6.8, 20.0, 6.8, -19, 14.0, -19, "steel"))
	-- Brass turret slew ring + upper tower apex kingpost
	table.insert(p, U(1.8, 8.8, -19, 24.4, -19, "gold"))
	table.insert(p, B(4.4, 7.6, 4.4, -19, 28.8, -19, "steel"))
	table.insert(p, S(1.8, -19, 33.6, -19, "lantern", false))

	-- Massive diagonal Hammerhead Jib Boom spanning NW counterweight -> SE over center (ry=-45, rx=0 exact!)
	table.insert(p, B(48, 2.4, 4.2, -9, 26.2, -9, "steel", { 0, -45, 0 }))
	table.insert(p, B(46, 0.5, 4.6, -9, 25.0, -9, "accent", { 0, -45, 0 }, false))
	-- Counterweight tail plates (NW end around (-25, 25, -25))
	table.insert(p, B(7.2, 4.4, 6.2, -25, 25.6, -25, "dark", { 0, -45, 0 }))
	table.insert(p, B(7.6, 0.8, 6.6, -25, 27.6, -25, "gold", { 0, -45, 0 }))
	-- Taut stay cables sloping from kingpost apex (-19, 32, -19) to jib tip & counterweight tail
	table.insert(p, Beam(-19, 31.8, -19, 6.5, 27.2, 6.5, 0.5, "gold", false))
	table.insert(p, Beam(-19, 31.8, -19, -25, 27.6, -25, 0.5, "gold", false))
	-- Sky-glass operator cab under boom
	table.insert(p, B(5.6, 4.0, 5.2, -13.5, 22.8, -13.5, "glass", { 0, -45, 0 }, false, 0.3))
	table.insert(p, B(6.0, 0.6, 5.6, -13.5, 20.6, -13.5, "dark", { 0, -45, 0 }))

	-- Primary beacon anchor hung off hammerhead jib above stacked center iron ingots
	table.insert(p, Beam(4, 25.2, 4, 4, 19.4, 4, 0.45, "dark", false))
	table.insert(p, Anchor(4, 18.0, 4, 3.2))

	-- Elevated NE Hammerhead Overlook Platform (top = Y=11.5)
	table.insert(p, B(14, 2.0, 14, 19, 10.5, -19, "metal"))
	table.insert(p, B(1.8, 9.6, 1.8, 13.5, 4.8, -24.5, "dark"))
	table.insert(p, B(1.8, 9.6, 1.8, 24.5, 4.8, -24.5, "dark"))
	table.insert(p, B(1.8, 9.6, 1.8, 24.5, 4.8, -13.5, "dark"))
	table.insert(p, B(1.8, 9.6, 1.8, 13.5, 4.8, -13.5, "dark"))
	table.insert(p, B(14.4, 0.5, 0.6, 19, 11.4, -12.3, "gold"))
	-- Side jib arm reaching NE gap with Anchor 2
	table.insert(p, Beam(-15.5, 24.8, -19, 12, 21.0, -16, 1.1, "steel", false))
	table.insert(p, Beam(12, 21.0, -16, 12, 19.2, -16, 0.4, "dark", false))
	table.insert(p, Anchor(12, 17.8, -16, 3.0))

	-- Central low iron ingot pallet (clear 14+ studs bypass around all 4 sides, top = Y=2.4)
	table.insert(p, B(8, 1.2, 8, 0, 0.6, 0, "dark"))
	table.insert(p, B(6.8, 1.2, 2.8, 0, 1.8, -1.8, "steel"))
	table.insert(p, B(6.8, 1.2, 2.8, 0, 1.8, 1.8, "metal"))
	-- SE stacked iron ingot pyramid (top = Y=6.0)
	table.insert(p, B(12, 2.0, 12, 18, 1.0, 18, "dark"))
	table.insert(p, B(10, 2.0, 10, 18, 3.0, 18, "steel"))
	table.insert(p, B(8, 2.0, 8, 18, 5.0, 18, "metal"))

	-- SW cargo ingots + work-lamp posts
	table.insert(p, B(10, 2.4, 4.2, -20, 1.2, 17, "steel"))
	table.insert(p, B(10, 2.4, 4.2, -20, 1.2, 22, "dark"))
	table.insert(p, B(1.2, 4.4, 1.2, -13, 2.2, 13, "dark"))
	table.insert(p, S(1.4, -13, 4.9, 13, "lantern", false))
	table.insert(p, B(1.2, 4.4, 1.2, 11, 2.2, 11, "dark"))
	table.insert(p, S(1.4, 11, 4.9, 11, "lantern", false))
	table.insert(p, S(1.5, 25, 13.0, -25, "lantern", false))

	return {
		id = "t4_a09",
		tier = 4,
		style = "shipyard",
		role = "any",
		name = "Hammerhead Overlook",
		parts = p,
		sockets = {
			{ 19, 11.7, -19 },
			{ 18, 6.2, 18 },
			{ 0, 2.6, 1.8 },
		},
		anchors = {
			{ 4, 18.0, 4 },
			{ 12, 17.8, -16 },
		},
		landing = { 0, 1.0, 28 },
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
