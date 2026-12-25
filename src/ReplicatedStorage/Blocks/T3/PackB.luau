-- Tier 3 ("belfry" / Clockwork Belfry) Modular Parkour Block Presets — Pack B (t3_b01..t3_b12)
-- Movement theme: Leaper (+12..+20 vertical jumps, bonus upper sockets, optional brass boost pads)
-- Pure-data Luau ModuleScript: returns array of 12 block preset tables.

local function round2(n)
	return math.floor(n * 100 + 0.5) / 100
end

local function P(sz, p, m, r, s, c, tr)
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

local function box(w, h, d, x, y, z, m, r, c, tr)
	return P({ w, h, d }, { x, y, z }, m, r, "Block", c, tr)
end

-- Horizontal slab with exact top surface at topY (bottom at topY - h).
local function slab(w, h, d, x, topY, z, m, r, c, tr)
	return P({ w, h, d }, { x, topY - h * 0.5, z }, m, r, "Block", c, tr)
end

-- Upright cylinder spanning y0..y1 (round axis X rotated Z=90).
local function col(x, y0, y1, z, diam, m, c)
	return P({ y1 - y0, diam, diam }, { x, (y0 + y1) * 0.5, z }, m, { 0, 0, 90 }, "Cyl", c)
end

-- Flat horizontal cylinder disc with exact top surface at topY.
local function disc(x, topY, z, h, diam, m, c, tr)
	return P({ h, diam, diam }, { x, topY - h * 0.5, z }, m, { 0, 0, 90 }, "Cyl", c, tr)
end

-- Upright wheel facing Z (round axis X rotated Y=90).
local function wheelZ(x, y, z, thick, diam, m, c)
	return P({ thick, diam, diam }, { x, y, z }, m, { 0, 90, 0 }, "Cyl", c)
end

-- Upright wheel facing X (default Cyl round axis X).
local function wheelX(x, y, z, thick, diam, m, c)
	return P({ thick, diam, diam }, { x, y, z }, m, nil, "Cyl", c)
end

local function wedge(w, h, d, x, y, z, m, r, c)
	return P({ w, h, d }, { x, y, z }, m, r, "Wedge", c)
end

local function ball(diam, x, y, z, m, c, tr)
	return P({ diam, diam, diam }, { x, y, z }, m, nil, "Ball", c, tr)
end

-- Push a compact glowing lantern (amber core + dark cap).
local function addLantern(parts, x, y, z, sz)
	local s = sz or 1.6
	parts[#parts + 1] = box(s, s * 1.2, s, x, y, z, "lantern", nil, false)
	parts[#parts + 1] = box(s * 1.35, 0.45, s * 1.35, x, y + s * 0.78, z, "dark")
end

-- Push a compact glowing boost pad visual ring sitting flush on topY.
local function addPadDisc(parts, x, topY, z)
	parts[#parts + 1] = disc(x, topY + 0.14, z, 0.14, 5.4, "gold", false)
	parts[#parts + 1] = disc(x, topY + 0.24, z, 0.1, 3.8, "accent", false, 0.1)
end

-- Push a crisp 3-part gothic brass bell hanging downward from topY.
local function addBell(parts, x, topY, z, sc)
	local s = sc or 1.0
	parts[#parts + 1] = box(4.2 * s, 0.8 * s, 1.2 * s, x, topY - 0.4 * s, z, "wood")
	parts[#parts + 1] = col(x, topY - 4.6 * s, topY - 0.8 * s, z, 3.6 * s, "gold")
	parts[#parts + 1] = col(x, topY - 5.8 * s, topY - 4.5 * s, z, 5.2 * s, "gold")
	parts[#parts + 1] = ball(1.3 * s, x, topY - 6.0 * s, z, "steel", false)
end

-- Standard base slab covering [-34,34]^2 with exact top at Y = 0.
local function baseFloor()
	return slab(68, 4, 68, 0, 0, 0, "slate")
end

local function addCornerTrim(parts, sx, sz, h)
	local y = h or 0.5
	for _, sgnX in ipairs({ -1, 1 }) do
		for _, sgnZ in ipairs({ -1, 1 }) do
			parts[#parts + 1] = slab(4, y, 4, sgnX * sx, y, sgnZ * sz, "dark")
		end
	end
end

local packs = {}

-- =========================================================================
-- t3_b01: Counterweight Lift Shaft
-- Twin corner vertical brass counterweight columns (NE lower, SW higher)
-- + elevated NW lookout deck (+16) + SE mid balcony (+8) + overhead beam.
-- =========================================================================
do
	local parts = {
		baseFloor(),
		-- Low inlaid center rosette & cardinal runners (outside port boxes)
		disc(0, 0.25, 0, 0.25, 11, "dark"),
		disc(0, 0.4, 0, 0.18, 7.6, "gold"),
		slab(22, 0.16, 2.2, 0, 0.16, 0, "stone"),
		slab(2.2, 0.10, 22, 0, 0.10, 0, "stone"),
	}
	-- Twin Counterweight Shafts: NE (weight low), SW (weight high)
	local shafts = {
		{ x = 19, z = -19, wy = 11.5 },
		{ x = -19, z = 19, wy = 21.5 },
	}
	for _, sh in ipairs(shafts) do
		parts[#parts + 1] = slab(10.4, 1.8, 10.4, sh.x, 1.8, sh.z, "dark")
		parts[#parts + 1] = slab(8.8, 0.5, 8.8, sh.x, 2.3, sh.z, "stone")
		-- 4 steel guide rails
		for _, ox in ipairs({ -3.6, 3.6 }) do
			for _, oz in ipairs({ -3.6, 3.6 }) do
				parts[#parts + 1] = box(0.9, 26, 0.9, sh.x + ox, 15, sh.z + oz, "steel")
			end
		end
		-- Sliding stacked brass counterweight + steel cable rod
		parts[#parts + 1] = box(5.4, 5.8, 5.4, sh.x, sh.wy, sh.z, "gold")
		parts[#parts + 1] = box(5.8, 0.8, 5.8, sh.x, sh.wy + 1.4, sh.z, "dark")
		parts[#parts + 1] = col(sh.x, sh.wy + 2.9, 28.5, sh.z, 0.55, "steel", false)
		-- Top frame cap + pulley wheel + lantern crown
		parts[#parts + 1] = slab(9.6, 1.4, 9.6, sh.x, 29.4, sh.z, "dark")
		parts[#parts + 1] = wheelZ(sh.x, 30.8, sh.z, 1.1, 4.4, "gold")
		parts[#parts + 1] = box(2.2, 2.2, 2.2, sh.x, 33.8, sh.z, "lantern", nil, false)
	end
	-- Elevated NW Lookout Deck (top = 16.0, bottom = 14.4, clear of N & W ports)
	parts[#parts + 1] = slab(14, 1.6, 14, -17, 16, -17, "slate")
	parts[#parts + 1] = slab(14.8, 0.5, 14.8, -17, 14.6, -17, "stone")
	parts[#parts + 1] = box(2.6, 14.2, 2.6, -21, 7.1, -21, "dark")
	parts[#parts + 1] = box(1.8, 14.2, 1.8, -12.5, 7.1, -21, "steel")
	parts[#parts + 1] = box(1.8, 14.2, 1.8, -21, 7.1, -12.5, "steel")
	-- Brass lookout balustrades along NW outer corner
	parts[#parts + 1] = box(13, 1.1, 0.7, -17, 17.6, -23.4, "gold")
	parts[#parts + 1] = box(0.7, 1.1, 12.2, -23.4, 17.6, -16.9, "gold")
	addLantern(parts, -23, 18.8, -23, 1.5)
	-- Overhead catwalk beam bridging NW lookout to NE shaft at Y=16 (above Y=14!)
	parts[#parts + 1] = slab(25, 1.2, 4.2, 2.5, 16, -17, "steel")
	-- SE Mid Balcony (top = 8.0)
	parts[#parts + 1] = slab(12, 1.4, 12, 18, 8, 18, "slate")
	parts[#parts + 1] = box(3.2, 6.6, 3.2, 18, 3.3, 18, "stone")
	parts[#parts + 1] = slab(12.6, 0.4, 12.6, 18, 6.7, 18, "gold")
	addLantern(parts, 23, 9.5, 23, 1.4)
	-- Brass boost pad visual near W-center leading up to NW Lookout
	addPadDisc(parts, -16, 0, -2)

	packs[#packs + 1] = {
		id = "t3_b01",
		tier = 3,
		style = "belfry",
		role = "any",
		name = "Counterweight Lift Shaft",
		parts = parts,
		sockets = {
			{ -17, 16.2, -17 },
			{ 18, 8.2, 18 },
			{ 0, 0.6, 0 },
		},
		anchors = {},
		pads = {
			{ p = { -16, 0.2, -2 }, to = { -17, 16.5, -17 }, T = 0.75 },
		},
		landing = { 0, 1.0, 14 },
	}
end

-- =========================================================================
-- t3_b02: Cathedral Organ Court
-- Grand vaulted slate organ loft spanning the N approach (bottom Y=14.0,
-- top Y=15.6) crowned by tiered brass organ pipes rising to Y=35.6.
-- =========================================================================
do
	local parts = {
		baseFloor(),
		-- Central nave inlaid runner & low court dais
		slab(12, 0.2, 24, 0, 0.2, 3, "dark"),
		disc(0, 0.35, 3, 0.2, 9.5, "gold"),
		-- Vaulted organ stage piers (clear of N port X[-8..8], W/E ports Z[-8..8])
		box(14, 14, 8, -17, 7, -17, "slate"),
		box(14, 14, 8, 17, 7, -17, "slate"),
		slab(15.2, 1.2, 9.2, -17, 1.2, -17, "dark"),
		slab(15.2, 1.2, 9.2, 17, 1.2, -17, "dark"),
		-- Pointed arch haunches framing central vault opening (vertical backs flush on piers)
		wedge(7.6, 3.6, 3.2, -8.4, 12.14, -17, "stone", { 0, -90, 180 }),
		wedge(7.6, 3.6, 3.2, 8.4, 12.14, -17, "stone", { 0, 90, 180 }),
		-- Vaulted Organ Loft Deck (bottom=14.0, top=15.6, clear of N port Z[-34..-24])
		slab(48, 1.6, 8.8, 0, 15.6, -17, "slate"),
		slab(49, 0.45, 9.4, 0, 14.35, -17, "gold"),
		-- Organ windchest housing along back edge
		slab(26, 2.8, 2.6, 0, 18.4, -20.2, "dark"),
		slab(27.2, 0.6, 3.0, 0, 19.0, -20.2, "stone"),
		-- Flanking gothic lancet glass panels & stone pilasters
		box(2.2, 14, 2.2, -13.6, 22.6, -20.2, "stone"),
		box(2.2, 14, 2.2, 13.6, 22.6, -20.2, "stone"),
		box(2.8, 9.5, 0.4, -18.5, 20.6, -20.2, "glass", nil, false, 0.4),
		box(2.8, 9.5, 0.4, 18.5, 20.6, -20.2, "glass", nil, false, 0.4),
		box(3.4, 10.5, 1.1, -18.5, 20.6, -20.8, "dark"),
		box(3.4, 10.5, 1.1, 18.5, 20.6, -20.8, "dark"),
	}
	-- 9 Tiered Brass Organ Pipes (symmetrical crown rising up to Y=35.6)
	local pipeHeights = { 9.5, 12.2, 14.8, 16.0, 17.2, 16.0, 14.8, 12.2, 9.5 }
	for i = 1, 9 do
		local px = (i - 5) * 2.7
		local topY = 18.4 + pipeHeights[i]
		local diam = (i == 5) and 2.1 or 1.65
		parts[#parts + 1] = col(px, 18.4, topY, -20.1, diam, "gold")
	end
	-- Organ console bench & low brass railing on stage deck
	parts[#parts + 1] = slab(7.5, 1.2, 1.8, 0, 16.8, -18.0, "wood")
	parts[#parts + 1] = box(10, 0.6, 0.6, -18, 16.2, -13.1, "gold")
	parts[#parts + 1] = box(10, 0.6, 0.6, 18, 16.2, -13.1, "gold")
	-- Twin SW / SE Choir Plinths (top = 7.6)
	for _, sgn in ipairs({ -1, 1 }) do
		parts[#parts + 1] = slab(12, 1.4, 12, sgn * 19, 7.6, 17, "slate")
		parts[#parts + 1] = box(9.4, 6.2, 9.4, sgn * 19, 3.1, 17, "stone")
		parts[#parts + 1] = slab(12.6, 0.4, 12.6, sgn * 19, 6.4, 17, "gold")
		addLantern(parts, sgn * 23, 9.2, 21.5, 1.5)
	end
	-- Wall lanterns flanking the main central arch
	addLantern(parts, -10.8, 8.2, -12.4, 1.5)
	addLantern(parts, 10.8, 8.2, -12.4, 1.5)
	-- Boost pad launching straight up to organ loft stage
	addPadDisc(parts, -15, 0, -6)

	packs[#packs + 1] = {
		id = "t3_b02",
		tier = 3,
		style = "belfry",
		role = "any",
		name = "Cathedral Organ Court",
		parts = parts,
		sockets = {
			{ 0, 15.8, -15.5 },
			{ -19, 7.8, 17 },
			{ 19, 7.8, 17 },
		},
		anchors = {},
		pads = {
			{ p = { -15, 0.2, -6 }, to = { -14, 16.1, -16 }, T = 0.75 },
		},
		landing = { 0, 1.0, 20 },
	}
end

-- =========================================================================
-- t3_b03: Gargoyle Corner Deck
-- Four flared corner stone pedestals with corbels and amber beacons
-- framing a dramatic +12.6 stud central leap dais.
-- =========================================================================
do
	local parts = {
		baseFloor(),
		-- Low inlaid cross paths & center base collar
		slab(12, 0.16, 40, 0, 0.16, 0, "stone"),
		slab(40, 0.22, 12, 0, 0.22, 0, "stone"),
		-- Center Leap Dais (slim dark column + wide stone cap at top=12.6)
		slab(7.5, 1.2, 7.5, 0, 1.2, 0, "dark"),
		box(4.4, 10.0, 4.4, 0, 6.2, 0, "slate"),
		box(5.4, 0.9, 5.4, 0, 6.2, 0, "gold"),
		slab(14, 1.4, 14, 0, 12.6, 0, "stone"),
		slab(14.8, 0.45, 14.8, 0, 11.4, 0, "dark"),
		slab(9.6, 0.2, 9.6, 0, 12.8, 0, "gold"),
		-- 4 slim under-braces supporting dais (vertical backs flush against 4.4x4.4 pier)
		wedge(3.4, 3.2, 2.2, 0, 9.6, -3.3, "dark", { 0, 0, 180 }),
		wedge(3.4, 3.2, 2.2, 0, 9.6, 3.3, "dark", { 0, 180, 180 }),
		wedge(3.4, 3.2, 2.2, -3.3, 9.6, 0, "dark", { 0, 90, 180 }),
		wedge(3.4, 3.2, 2.2, 3.3, 9.6, 0, "dark", { 0, -90, 180 }),
	}
	-- 4 Flared Corner Gargoyle Pedestals
	for _, sgnX in ipairs({ -1, 1 }) do
		for _, sgnZ in ipairs({ -1, 1 }) do
			local cx, cz = sgnX * 21, sgnZ * 21
			parts[#parts + 1] = slab(8.2, 2.0, 8.2, cx, 2.0, cz, "dark")
			parts[#parts + 1] = box(5.4, 8.0, 5.4, cx, 6.0, cz, "slate")
			parts[#parts + 1] = slab(10.2, 1.6, 10.2, cx, 11.6, cz, "stone")
			parts[#parts + 1] = box(3.2, 4.0, 3.2, cx + sgnX * 2.8, 13.6, cz + sgnZ * 2.8, "dark")
			-- Gargoyle beacon lantern perched at outer corner
			addLantern(parts, cx + sgnX * 2.8, 16.6, cz + sgnZ * 2.8, 1.7)
			-- Small stone plinth collar facing inward
			parts[#parts + 1] = box(4.6, 0.5, 4.6, cx - sgnX * 1.4, 11.85, cz - sgnZ * 1.4, "gold")
		end
	end
	addPadDisc(parts, 0, 0.22, 14)

	packs[#packs + 1] = {
		id = "t3_b03",
		tier = 3,
		style = "belfry",
		role = "any",
		name = "Gargoyle Corner Deck",
		parts = parts,
		sockets = {
			{ 0, 13.0, 0 },
			{ -19.6, 12.3, -19.6 },
			{ 19.6, 12.3, 19.6 },
		},
		anchors = {},
		pads = {
			{ p = { 0, 0.42, 14 }, to = { 0, 13.3, 0 }, T = 0.75 },
		},
		landing = { 0, 1.0, 21 },
	}
end

-- =========================================================================
-- t3_b04: Clockface Plaza
-- Huge horizontal inlaid brass clockface with raised walkable hands
-- and cardinal numerals, framed by a +14.2 stud high rim walk.
-- =========================================================================
do
	local parts = {
		baseFloor(),
		-- Monumental layered clockface (stepped heights avoid z-fighting!)
		disc(0, 0.25, 0, 0.25, 36, "gold"),
		disc(0, 0.36, 0, 0.22, 32, "dark"),
		disc(0, 0.46, 0, 0.2, 21, "gold"),
		disc(0, 0.56, 0, 0.2, 18.6, "slate"),
		-- Center gear boss hub (raised cleanly above hands)
		disc(0, 1.15, 0, 0.65, 4.6, "gold"),
		disc(0, 1.50, 0, 0.36, 2.8, "dark"),
		-- 4 bold cardinal Roman bar markers (N/S/E/W)
		slab(2.6, 0.24, 4.2, 0, 0.66, -13.4, "gold"),
		slab(2.6, 0.24, 4.2, 0, 0.66, 13.4, "gold"),
		slab(4.2, 0.24, 2.6, 13.4, 0.66, 0, "gold"),
		slab(4.2, 0.24, 2.6, -13.4, 0.66, 0, "gold"),
		-- 4 diagonal brass hour ticks
		slab(1.3, 0.2, 3.0, 9.6, 0.62, -9.6, "stone", { 0, -45, 0 }),
		slab(1.3, 0.2, 3.0, -9.6, 0.62, -9.6, "stone", { 0, 45, 0 }),
		slab(1.3, 0.2, 3.0, 9.6, 0.62, 9.6, "stone", { 0, 45, 0 }),
		slab(1.3, 0.2, 3.0, -9.6, 0.62, 9.6, "stone", { 0, -45, 0 }),
		-- Raised walkable brass clock hands (10:10 iconic pose)
		box(2.2, 0.5, 9.5, -3.2, 0.85, -3.5, "gold", { 0, 42, 0 }),
		box(1.3, 0.45, 14.2, 5.1, 1.12, -3.6, "gold", { 0, -54, 0 }),
	}
	-- 4 Elevated Corner Rim Decks (top = 14.2) with dark piers & beacons
	for _, sgnX in ipairs({ -1, 1 }) do
		for _, sgnZ in ipairs({ -1, 1 }) do
			local cx, cz = sgnX * 21, sgnZ * 21
			parts[#parts + 1] = box(3.4, 12.8, 3.4, cx, 6.4, cz, "dark")
			parts[#parts + 1] = slab(12, 1.4, 12, cx, 14.2, cz, "slate")
			parts[#parts + 1] = slab(12.6, 0.4, 12.6, cx, 13.0, cz, "gold")
			addLantern(parts, cx + sgnX * 4.4, 15.6, cz + sgnZ * 4.4, 1.5)
		end
	end
	-- Overhead E & W rim-walk skybridges at Y=14.6..15.8 (above Y=14, inside X=±24!)
	parts[#parts + 1] = slab(4.6, 1.2, 30, -21, 15.6, 0, "steel")
	parts[#parts + 1] = slab(4.6, 1.2, 30, 21, 15.6, 0, "steel")
	parts[#parts + 1] = box(0.6, 1.2, 28, -23, 16.2, 0, "gold")
	parts[#parts + 1] = box(0.6, 1.2, 28, 23, 16.2, 0, "gold")
	-- Brass boost pad launching to SW Rim Deck
	addPadDisc(parts, -12, 0, 19)

	packs[#packs + 1] = {
		id = "t3_b04",
		tier = 3,
		style = "belfry",
		role = "any",
		name = "Clockface Plaza",
		parts = parts,
		sockets = {
			{ 0, 1.70, 0 },
			{ 21, 14.4, -21 },
			{ -21, 14.4, 21 },
		},
		anchors = {},
		pads = {
			{ p = { -12, 0.2, 19 }, to = { -21, 14.7, 21 }, T = 0.75 },
		},
		landing = { 0, 1.0, 21 },
	}
end

-- =========================================================================
-- t3_b05: Belfry Archway Maze
-- Intersecting vaulted stone arches supporting a +16.8 stud roof terrace
-- crowned by a hanging bell cupola and outer flying buttresses.
-- =========================================================================
do
	local parts = {
		baseFloor(),
		-- Center inlaid sanctuary medallion
		disc(0, 0.25, 0, 0.25, 11, "dark"),
		disc(0, 0.35, 0, 0.16, 7.2, "stone"),
		-- Central vaulted roof terrace (bottom=15.2 > 14, top=16.8)
		slab(32, 1.6, 32, 0, 16.8, 0, "slate"),
		slab(33, 0.5, 33, 0, 15.5, 0, "stone"),
		-- Central bell cupola arch on roof terrace
		box(2.2, 11.5, 2.2, -5.5, 22.55, 0, "stone"),
		box(2.2, 11.5, 2.2, 5.5, 22.55, 0, "stone"),
		slab(15, 1.8, 4.2, 0, 29.5, 0, "dark"),
		slab(10, 1.4, 3.2, 0, 30.9, 0, "gold"),
	}
	addBell(parts, 0, 27.7, 0, 0.95)
	-- 4 massive cruciform arch piers at (±13, ±13), wide 20-stud inner corridors
	for _, sgnX in ipairs({ -1, 1 }) do
		for _, sgnZ in ipairs({ -1, 1 }) do
			local px, pz = sgnX * 13, sgnZ * 13
			parts[#parts + 1] = slab(7.4, 1.4, 7.4, px, 1.4, pz, "dark")
			parts[#parts + 1] = box(5.6, 13.8, 5.6, px, 8.3, pz, "stone")
			-- Gothic arch haunches pointing inward along X and Z (flush against 5.6x5.6 pier)
			parts[#parts + 1] = wedge(4.6, 3.4, 3.2, sgnX * 8.6, 13.45, pz, "slate", { 0, sgnX * 90, 180 })
			parts[#parts + 1] = wedge(4.6, 3.4, 3.2, px, 13.45, sgnZ * 8.6, "slate", { 0, (sgnZ == -1 and 180 or 0), 180 })
			-- Outer corner buttress pier (outside port boxes)
			parts[#parts + 1] = box(4.4, 10.5, 4.4, sgnX * 22.5, 5.25, sgnZ * 22.5, "dark")
			-- Roof terrace corner crenellations & brass finial orb
			parts[#parts + 1] = box(3.4, 2.2, 3.4, sgnX * 14.3, 17.9, sgnZ * 14.3, "stone")
			parts[#parts + 1] = ball(1.4, sgnX * 14.3, 19.7, sgnZ * 14.3, "gold", false)
			-- Interior amber sconce
			parts[#parts + 1] = box(1.2, 1.6, 1.2, sgnX * 9.8, 7.8, sgnZ * 13, "lantern", nil, false)
		end
	end
	addPadDisc(parts, 0, 0, 20)

	packs[#packs + 1] = {
		id = "t3_b05",
		tier = 3,
		style = "belfry",
		role = "any",
		name = "Belfry Archway Maze",
		parts = parts,
		sockets = {
			{ 0, 17.0, 0 },
			{ 11.5, 17.0, -11.5 },
			{ 0, 0.55, 0 },
		},
		anchors = {},
		pads = {
			{ p = { 0, 0.2, 20 }, to = { 0, 17.3, 11 }, T = 0.75 },
		},
		landing = { 0, 1.0, -21 },
	}
end

-- =========================================================================
-- t3_b06: Escapement Bridge
-- Stepped diagonal leap walkway (SW -> Center -> NE) lined with brass
-- escapement gear teeth and framed by a giant vertical clock gear wheel.
-- =========================================================================
do
	local parts = {
		baseFloor(),
		-- Recessed floor shadow runner tracing diagonal axis
		slab(5.2, 0.16, 48, 0, 0.16, 0, "dark", { 0, 45, 0 }),
		-- Step 1: SW Elevated Deck (top = 8.5)
		box(3.4, 7.0, 3.4, -18, 3.5, 18, "dark"),
		slab(12, 1.5, 12, -18, 8.5, 18, "slate"),
		slab(12.6, 0.4, 12.6, -18, 7.2, 18, "gold"),
		-- Step 2: Center Bridge Island (top = 15.6, bottom = 14.0 -> clear!)
		box(3.8, 14.0, 3.8, 0, 7.0, 0, "dark"),
		box(4.8, 1.0, 4.8, 0, 6.2, 0, "gold"),
		slab(12, 1.6, 12, 0, 15.6, 0, "slate"),
		slab(12.8, 0.45, 12.8, 0, 14.3, 0, "stone"),
		-- Step 3: NE Elevated Deck (top = 15.6, bottom = 14.0)
		box(3.8, 14.0, 3.8, 18, 7.0, -18, "dark"),
		slab(12, 1.6, 12, 18, 15.6, -18, "slate"),
		slab(12.8, 0.45, 12.8, 18, 14.3, -18, "gold"),
		-- Diagonal visual truss beams uniting the islands
		box(2.2, 0.9, 17, -9, 11.4, 9, "steel", { 22, -45, 0 }, false),
		box(2.2, 0.9, 16, 9, 14.5, -9, "steel", { 0, -45, 0 }, false),
		-- Giant vertical brass escapement gear wheel tower (NW quadrant)
		box(4.5, 14, 4.5, -20, 7, -20, "dark"),
		wheelX(-20, 15, -20, 1.4, 16, "gold"),
		wheelX(-20, 15, -20, 2.0, 5.2, "steel"),
		-- Escapement anchor pallets in SE quadrant
		slab(10, 1.8, 10, 20, 1.8, 20, "dark"),
		box(4.0, 9.5, 4.0, 20, 6.55, 20, "slate"),
		box(1.8, 1.4, 9.0, 17.5, 11.9, 17.5, "gold", { 0, -45, 0 }),
		box(1.8, 1.4, 9.0, 21.5, 12.15, 21.5, "gold", { 0, 45, 0 }),
	}
	-- 8 Brass ratchet teeth radiating around the giant NW wheel (in YZ plane)
	for i = 0, 7 do
		local a = i * (math.pi / 4)
		local ty = 15 + math.sin(a) * 8.6
		local tz = -20 + math.cos(a) * 8.6
		parts[#parts + 1] = box(1.3, 2.1, 1.9, -20, ty, tz, "gold", { math.deg(a), 0, 0 })
	end
	-- Jagged brass gear-tooth guardrails lining the diagonal decks
	for _, sgn in ipairs({ -1, 1 }) do
		for i = -1, 1 do
			local off = i * 3.8
			parts[#parts + 1] = wedge(1.6, 2.4, 1.2, sgn * 5.6, 16.8, off, "gold", { 0, sgn * 90, 0 })
			parts[#parts + 1] = wedge(1.6, 2.4, 1.2, 18 + sgn * 5.6, 16.8, -18 + off, "gold", { 0, sgn * 90, 0 })
		end
	end
	addLantern(parts, -23, 10.2, 23, 1.5)
	addLantern(parts, 23, 17.2, -23, 1.5)
	addLantern(parts, 20, 13.8, 20, 1.6)
	addPadDisc(parts, -18, 0, 10)
	addPadDisc(parts, 10, 0, -18)

	packs[#packs + 1] = {
		id = "t3_b06",
		tier = 3,
		style = "belfry",
		role = "any",
		name = "Escapement Bridge",
		parts = parts,
		sockets = {
			{ 0, 15.8, 0 },
			{ 18, 15.8, -18 },
			{ -18, 8.7, 18 },
		},
		anchors = {},
		pads = {
			{ p = { -18, 0.2, 10 }, to = { -18, 9.0, 18 }, T = 0.75 },
			{ p = { 10, 0.2, -18 }, to = { 18, 16.1, -18 }, T = 0.75 },
		},
		landing = { 0, 1.0, 20 },
	}
end

-- =========================================================================
-- t3_b07: Hanging Lantern Atrium
-- Sunken dark slate well at Y=-3 surrounded by flat cardinal decks,
-- overhead steel skylight truss, 3 chained amber chandeliers & 2 galleries.
-- =========================================================================
do
	local parts = {
		-- 4 perimeter ground slabs framing a crisp 16x16 sunken central well
		slab(68, 4, 26, 0, 0, -21, "slate"),
		slab(68, 4, 26, 0, 0, 21, "slate"),
		slab(26, 4, 16, -21, 0, 0, "slate"),
		slab(26, 4, 16, 21, 0, 0, "slate"),
		-- Sunken well floor (top = -3.0, bottom = -5.0) + central plinth + exit step
		slab(18, 2, 18, 0, -3.0, 0, "dark"),
		slab(5.2, 1.0, 5.2, 0, -2.0, 0, "stone"),
		slab(4.8, 1.5, 2.8, 0, -1.5, 6.6, "stone"),
		-- Overhead atrium steel cross trusses & skylight glass canopy (Y=24..27)
		box(38, 1.4, 2.0, 0, 24.4, 0, "steel"),
		box(2.0, 1.2, 38, 0, 24.4, 0, "steel"),
		disc(0, 25.6, 0, 0.8, 14, "gold", false),
		disc(0, 26.2, 0, 0.35, 11, "glass", false, 0.45),
		-- Center grand hanging chandelier (on chain rod from truss)
		col(0, 13.0, 24.0, 0, 0.45, "steel", false),
		disc(0, 12.2, 0, 0.7, 7.6, "gold", false),
		ball(3.0, 0, 12.8, 0, "lantern", false),
		-- Two flanking smaller hanging chandeliers (NE and SW)
		col(8, 15.8, 24.0, -8, 0.35, "steel", false),
		disc(8, 15.2, -8, 0.55, 4.2, "dark", false),
		ball(2.0, 8, 15.8, -8, "lantern", false),
		col(-8, 15.8, 24.0, 8, 0.35, "steel", false),
		disc(-8, 15.2, 8, 0.55, 4.2, "dark", false),
		ball(2.0, -8, 15.8, 8, "lantern", false),
	}
	-- 4 Corner Atrium Columns carrying the truss
	for _, sgnX in ipairs({ -1, 1 }) do
		for _, sgnZ in ipairs({ -1, 1 }) do
			local cx, cz = sgnX * 18, sgnZ * 18
			parts[#parts + 1] = box(3.4, 24, 3.4, cx, 12, cz, "dark")
			parts[#parts + 1] = slab(4.6, 1.0, 4.6, cx, 24.2, cz, "gold")
		end
	end
	-- NW & SE Elevated Reading Galleries (top = 14.5)
	for _, g in ipairs({ { -19, -19 }, { 19, 19 } }) do
		local gx, gz = g[1], g[2]
		parts[#parts + 1] = slab(12, 1.4, 12, gx, 14.5, gz, "slate")
		parts[#parts + 1] = slab(12.6, 0.4, 12.6, gx, 13.3, gz, "stone")
		addLantern(parts, gx, 16.0, gz + (gz > 0 and 4.5 or -4.5), 1.4)
	end
	-- 4 smaller perimeter amber bulbs around grand chandelier
	for _, off in ipairs({ { 3.3, 0 }, { -3.3, 0 }, { 0, 3.3 }, { 0, -3.3 } }) do
		parts[#parts + 1] = ball(1.15, off[1], 13.0, off[2], "lantern", false)
	end
	-- Subtle brass lip trim framing well corners
	for _, sgnX in ipairs({ -1, 1 }) do
		for _, sgnZ in ipairs({ -1, 1 }) do
			parts[#parts + 1] = slab(3.0, 0.5, 3.0, sgnX * 9.0, 0.5, sgnZ * 9.0, "gold")
		end
	end
	addPadDisc(parts, -11, 0, -19)

	packs[#packs + 1] = {
		id = "t3_b07",
		tier = 3,
		style = "belfry",
		role = "any",
		name = "Hanging Lantern Atrium",
		parts = parts,
		sockets = {
			{ 0, -1.8, 0 },
			{ -15.0, 14.7, -15.0 },
			{ 15.0, 14.7, 15.0 },
		},
		anchors = {},
		pads = {
			{ p = { -11, 0.2, -19 }, to = { -15.0, 15.0, -15.0 }, T = 0.75 },
		},
		landing = { 0, 1.0, 20 },
	}
end

-- =========================================================================
-- t3_b08: Twin Bell Balconies
-- Two opposing overhanging stone balconies (bottom Y=14.6, top Y=16.0)
-- crowned with arched stone bellframes and hanging brass bells.
-- =========================================================================
do
	local parts = {
		baseFloor(),
		-- Center inlaid plaza mosaic ring
		disc(0, 0.22, 0, 0.22, 13.5, "dark"),
		disc(0, 0.32, 0, 0.14, 9.2, "gold"),
	}
	-- West (-17) and East (+17) Overhanging Bell Balconies with 20-stud leap gap
	for _, sgn in ipairs({ -1, 1 }) do
		local bx = sgn * 17
		-- Twin slate support piers strictly outside W/E corridors (Z = ±12)
		for _, sgnZ in ipairs({ -1, 1 }) do
			parts[#parts + 1] = box(4.2, 14.6, 4.2, sgn * 19, 7.3, sgnZ * 12, "slate")
			parts[#parts + 1] = slab(5.4, 1.0, 5.4, sgn * 19, 1.0, sgnZ * 12, "dark")
			parts[#parts + 1] = wedge(3.8, 3.0, 3.2, sgn * 19, 13.04, sgnZ * 8.3, "stone", { 0, (sgnZ == -1 and 180 or 0), 180 })
		end
		-- Overhanging stone balcony deck (bottom=14.6 > 14, top=16.0, X[-23..-11]/[11..23])
		parts[#parts + 1] = slab(12, 1.4, 28, bx, 16.0, 0, "stone")
		parts[#parts + 1] = slab(12.6, 0.4, 28.6, bx, 14.9, 0, "dark")
		-- Outer brass rail (leaving inner leap edge wide open!)
		parts[#parts + 1] = box(0.7, 1.2, 26, sgn * 22.4, 17.2, 0, "gold")
		-- Belfry arch rising from balcony to hold hanging bell
		parts[#parts + 1] = box(2.4, 13.5, 2.4, bx, 22.75, -5.6, "stone")
		parts[#parts + 1] = box(2.4, 13.5, 2.4, bx, 22.75, 5.6, "stone")
		parts[#parts + 1] = slab(4.0, 1.8, 15.2, bx, 31.2, 0, "dark")
		parts[#parts + 1] = slab(3.0, 1.0, 10.0, bx, 32.2, 0, "gold")
		addBell(parts, bx, 29.4, 0, sgn < 0 and 1.05 or 0.9)
		addLantern(parts, bx, 17.6, -12.4, 1.4)
		addLantern(parts, bx, 17.6, 12.4, 1.4)
	end
	addPadDisc(parts, -10, 0, -18)
	addPadDisc(parts, 10, 0, 18)

	packs[#packs + 1] = {
		id = "t3_b08",
		tier = 3,
		style = "belfry",
		role = "any",
		name = "Twin Bell Balconies",
		parts = parts,
		sockets = {
			{ -17, 16.2, 0 },
			{ 17, 16.2, 0 },
			{ 0, 0.52, 0 },
		},
		anchors = {},
		pads = {
			{ p = { -10, 0.2, -18 }, to = { -17, 16.5, -8 }, T = 0.75 },
			{ p = { 10, 0.2, 18 }, to = { 17, 16.5, 8 }, T = 0.75 },
		},
		landing = { 0, 1.0, 22 },
	}
end

-- =========================================================================
-- t3_b09: Steeple Repair Scaffold
-- Dark gothic pinnacle wrapped by spiraling seasoned timber & steel
-- repair decks (+6, +12, +18) with an overhead hoist crane jib.
-- =========================================================================
do
	local parts = {
		baseFloor(),
		-- Central Gothic Steeple Pinnacle (leaves 13+ wide loop around perimeter)
		slab(9.6, 1.4, 9.6, 0, 1.4, 0, "dark"),
		box(7.8, 9.0, 7.8, 0, 5.9, 0, "dark"),
		slab(8.8, 0.6, 8.8, 0, 10.7, 0, "gold"),
		box(6.0, 11.4, 6.0, 0, 16.4, 0, "slate"),
		slab(6.8, 0.6, 6.8, 0, 22.4, 0, "gold"),
		box(4.4, 6.4, 4.4, 0, 25.6, 0, "dark"),
		box(2.6, 4.6, 2.6, 0, 31.1, 0, "slate"),
		col(0, 33.4, 37.2, 0, 0.5, "gold", false),
		-- Lancet tinted glass windows embedded on spire N & S faces
		box(1.8, 6.4, 0.4, 0, 16.6, -3.15, "glass", nil, false, 0.4),
		box(1.8, 6.4, 0.4, 0, 16.6, 3.15, "glass", nil, false, 0.4),
		-- Spiraling timber plank scaffold decks (Tier 1 S, Tier 2 E, Tier 3 N)
		slab(17, 0.75, 5.6, 0, 6.0, 8.2, "wood"),
		slab(5.6, 0.75, 17, 8.2, 12.0, 0, "wood"),
		slab(17, 0.75, 5.6, 0, 18.0, -8.2, "wood"),
		-- Guard toe-rails on outer scaffold edges
		box(16, 0.5, 0.5, 0, 6.6, 10.7, "steel"),
		box(0.5, 0.5, 16, 10.7, 12.6, 0, "steel"),
		box(16, 0.5, 0.5, 0, 18.6, -10.7, "steel"),
		-- Diagonal steel cross-bracing struts
		box(0.55, 0.55, 16, 10.7, 6.0, 0, "steel", { 38, 0, 0 }, false),
		box(16, 0.55, 0.55, 0, 12.0, -10.7, "steel", { 0, 0, 34 }, false),
		-- West hoist crane jib + hanging rope & timber crate
		box(1.0, 6.0, 1.0, -8.2, 21.0, -8.2, "wood"),
		box(10.5, 0.9, 0.9, -12.8, 23.6, -8.2, "wood"),
		box(0.6, 0.6, 6.5, -10.8, 21.4, -8.2, "steel", { 0, 90, 42 }, false),
		col(-16.8, 12.6, 23.2, -8.2, 0.35, "steel", false),
		slab(3.6, 2.8, 3.6, -16.8, 12.6, -8.2, "wood"),
		-- SE Masonry Material Yard Stack (top = 4.0, walkable socket spot)
		slab(6.8, 2.0, 6.8, 19, 2.0, 19, "stone"),
		slab(5.2, 2.0, 5.2, 19, 4.0, 19, "slate"),
		-- NW Spare Timber & Ashlar Stack
		slab(6.4, 1.4, 3.2, -19, 1.4, -19, "wood"),
		slab(5.2, 2.4, 3.2, -19, 3.8, -19, "dark"),
	}
	-- 4 vertical steel scaffold corner poles
	for _, sgnX in ipairs({ -1, 1 }) do
		for _, sgnZ in ipairs({ -1, 1 }) do
			parts[#parts + 1] = box(0.85, 22, 0.85, sgnX * 10.7, 11, sgnZ * 10.7, "steel")
		end
	end
	addLantern(parts, -10.7, 22.8, -10.7, 1.4)
	addLantern(parts, 10.7, 13.6, 10.7, 1.4)
	addPadDisc(parts, -16, 0, -8.2)
	addLantern(parts, 19, 5.4, 14.5, 1.3)

	packs[#packs + 1] = {
		id = "t3_b09",
		tier = 3,
		style = "belfry",
		role = "any",
		name = "Steeple Repair Scaffold",
		parts = parts,
		sockets = {
			{ 3, 18.2, -8.2 },
			{ 8.2, 12.2, 2 },
			{ 19, 4.2, 19 },
		},
		anchors = {},
		pads = {
			{ p = { -16, 0.2, -8.2 }, to = { -5, 18.5, -8.2 }, T = 0.75 },
		},
		landing = { 0, 1.0, 21 },
	}
end

-- =========================================================================
-- t3_b10: Sanctuary Cloister
-- Open stone arcade corner cloisters (+13), warm sconces, central gilded
-- altar (+2.4) & high N vaulted gold altar bridge (+16.0).
-- =========================================================================
do
	local parts = {
		baseFloor(),
		-- Central Ground Gilded Altar Dais (stepped slate + gold tabletop + glass reliquary)
		slab(11.6, 1.0, 11.6, 0, 1.0, 0, "slate"),
		slab(7.8, 1.4, 7.8, 0, 2.4, 0, "gold"),
		box(1.8, 2.6, 1.8, 0, 3.7, -2.5, "glass", nil, false, 0.35),
		-- High North Vaulted Altar Bridge (bottom=14.4 > 14, top=16.0)
		slab(24, 1.6, 8.8, 0, 16.0, -18, "stone"),
		slab(24.8, 0.4, 9.4, 0, 14.7, -18, "gold"),
		-- Framed stained-glass lancet backdrop on High Altar
		box(1.6, 8.4, 1.6, -5.2, 20.2, -21.2, "stone"),
		box(1.6, 8.4, 1.6, 5.2, 20.2, -21.2, "stone"),
		slab(12.8, 1.4, 2.4, 0, 25.4, -21.2, "dark"),
		box(8.4, 7.2, 0.4, 0, 19.8, -21.2, "glass", nil, false, 0.35),
		slab(5.2, 1.2, 2.2, 0, 17.2, -19.8, "gold"),
	}
	-- 4 Corner Open Stone Cloister Arcades (roof top = 13.0, clear of ports!)
	for _, sgnX in ipairs({ -1, 1 }) do
		for _, sgnZ in ipairs({ -1, 1 }) do
			local cx, cz = sgnX * 18, sgnZ * 18
			parts[#parts + 1] = slab(12, 1.4, 12, cx, 13.0, cz, "slate")
			parts[#parts + 1] = slab(12.6, 0.4, 12.6, cx, 11.8, cz, "gold")
			-- 3 slender carved stone arcade columns leaving open inner arch
			parts[#parts + 1] = box(2.4, 11.6, 2.4, sgnX * 13.4, 5.8, sgnZ * 13.4, "stone")
			parts[#parts + 1] = box(2.4, 11.6, 2.4, sgnX * 22.6, 5.8, sgnZ * 13.4, "stone")
			parts[#parts + 1] = box(2.4, 11.6, 2.4, sgnX * 13.4, 5.8, sgnZ * 22.6, "stone")
			-- Corner amber sconce on inner arcade column + roof beacon
			parts[#parts + 1] = box(1.2, 1.5, 1.2, sgnX * 12.0, 6.8, sgnZ * 13.4, "lantern", nil, false)
			addLantern(parts, sgnX * 22.2, 14.5, sgnZ * 22.2, 1.4)
		end
	end
	addPadDisc(parts, 18, 0, -9)

	packs[#packs + 1] = {
		id = "t3_b10",
		tier = 3,
		style = "belfry",
		role = "any",
		name = "Sanctuary Cloister",
		parts = parts,
		sockets = {
			{ 0, 16.2, -16.8 },
			{ 0, 2.6, 0.8 },
			{ -18, 13.2, 18 },
		},
		anchors = {},
		pads = {
			{ p = { 18, 0.2, -9 }, to = { 18, 13.5, -18 }, T = 0.75 },
		},
		landing = { 0, 1.0, 21 },
	}
end

-- =========================================================================
-- t3_b11: Chime Amphitheater
-- Stepped semi-circular slate tiers wrapping symmetrically upward to a
-- +15.4 stud North gong terrace crowned by a monumental bronze gong.
-- =========================================================================
do
	local parts = {
		baseFloor(),
		-- Orchestra pit acoustic brass rings flush-stepped around center
		disc(0, 0.22, 4, 0.22, 18, "dark"),
		disc(0, 0.32, 4, 0.14, 13, "slate"),
		disc(0, 0.42, 4, 0.14, 6.4, "gold"),
		-- High North Gong Terrace (bottom=14.0 > 14, top=15.4, clear of N port)
		slab(22, 1.4, 9.2, 0, 15.4, -17.5, "slate"),
		slab(23, 0.45, 9.8, 0, 14.2, -17.5, "gold"),
		-- Supporting carved piers outside N port X[-8..8]
		box(4.2, 14.0, 5.2, -10.4, 7.0, -17.5, "stone"),
		box(4.2, 14.0, 5.2, 10.4, 7.0, -17.5, "stone"),
		-- Monumental Bronze Gong Shrine rising from Gong Terrace
		box(2.2, 13.5, 2.2, -7.2, 22.15, -20.2, "dark"),
		box(2.2, 13.5, 2.2, 7.2, 22.15, -20.2, "dark"),
		slab(17.8, 1.8, 3.4, 0, 30.2, -20.2, "dark"),
		slab(12.0, 1.0, 2.4, 0, 31.2, -20.2, "gold"),
		col(-5.8, 22.5, 28.4, -20.2, 0.35, "steel", false),
		col(5.8, 22.5, 28.4, -20.2, 0.35, "steel", false),
		-- Flat bronze gong disc facing South across the whole amphitheater
		wheelZ(0, 22.6, -20.2, 1.0, 10.6, "gold"),
		wheelZ(0, 22.6, -19.65, 0.45, 3.6, "dark"),
	}
	-- Symmetrical stepped semi-circular slate amphitheater tiers (SW/SE & NW/NE)
	for _, sgn in ipairs({ -1, 1 }) do
		-- Lower tier arc (top = 3.6)
		parts[#parts + 1] = slab(7.5, 3.6, 7.5, sgn * 13.2, 3.6, 12.2, "slate", { 0, sgn * 25, 0 })
		-- Mid tier arc (top = 7.2)
		parts[#parts + 1] = slab(8.0, 7.2, 7.8, sgn * 17.6, 7.2, 15.8, "stone", { 0, sgn * 35, 0 })
		-- Upper corner wing tier (top = 10.8)
		parts[#parts + 1] = slab(8.4, 10.8, 8.4, sgn * 20.5, 10.8, 19.5, "slate")
		parts[#parts + 1] = slab(9.0, 0.4, 9.0, sgn * 20.5, 9.6, 19.5, "gold")
		-- North flank mid-tiers stepping inward toward Gong Terrace (top = 7.6)
		parts[#parts + 1] = slab(9.6, 7.6, 9.6, sgn * 18.2, 7.6, -17.5, "slate")
		parts[#parts + 1] = slab(10.2, 0.4, 10.2, sgn * 18.2, 6.4, -17.5, "gold")
		addLantern(parts, sgn * 23.0, 12.2, 22.0, 1.4)
		addLantern(parts, sgn * 21.5, 9.0, -21.0, 1.4)
		-- Chime brazier post flanking gong
		parts[#parts + 1] = col(sgn * 9.0, 15.4, 18.0, -14.8, 1.4, "dark")
		addLantern(parts, sgn * 9.0, 18.9, -14.8, 1.4)
	end
	addPadDisc(parts, 0, 0, -7)

	packs[#packs + 1] = {
		id = "t3_b11",
		tier = 3,
		style = "belfry",
		role = "any",
		name = "Chime Amphitheater",
		parts = parts,
		sockets = {
			{ 0, 15.6, -15.5 },
			{ -20.5, 11.0, 19.5 },
			{ 0, 0.62, 4 },
		},
		anchors = {},
		pads = {
			{ p = { 0, 0.2, -7 }, to = { 0, 15.9, -15 }, T = 0.75 },
		},
		landing = { 0, 1.0, 21 },
	}
end

-- =========================================================================
-- t3_b12: Iron Gatehouse Spire
-- Heavy arched portcullis bridge (raised above Y=14.3!), twin bastion
-- turrets (+18), corner turret stairs climbing cleanly outside port zones.
-- =========================================================================
do
	local parts = {
		baseFloor(),
		-- Main stone gateway paving running between courtyard and north arch
		slab(12, 0.16, 26, 0, 0.16, -2, "stone"),
		-- Twin Bastion Turrets framing N approach (X=±16, Z=-16, top=18.0)
		box(12, 16.5, 12, -16, 8.25, -16, "slate"),
		box(12, 16.5, 12, 16, 8.25, -16, "slate"),
		slab(13.2, 1.5, 13.2, -16, 18.0, -16, "stone"),
		slab(13.2, 1.5, 13.2, 16, 18.0, -16, "stone"),
		-- Soaring corner pinnacle spire tucked at NE outer corner (max Y=37.0)
		box(4.6, 8.5, 4.6, 19.8, 22.25, -19.8, "dark"),
		box(3.2, 6.0, 3.2, 19.8, 29.5, -19.8, "slate"),
		col(19.8, 32.5, 37.0, -19.8, 0.6, "gold", false),
		-- Shorter twin pinnacle on NW bastion outer corner
		box(4.2, 6.0, 4.2, -19.8, 21.0, -19.8, "dark"),
		col(-19.8, 24.0, 28.0, -19.8, 0.55, "gold", false),
		-- High Arched Portcullis Bridge spanning NW to NE (bottom=16.4 > 14, top=18.0)
		slab(18.8, 1.6, 9.6, 0, 18.0, -16, "slate"),
		slab(20.6, 0.4, 10.2, 0, 16.8, -16, "dark"),
		-- Raised iron portcullis grate hanging only down to Y=14.3 (unobstructed <=14!)
		box(17.6, 0.7, 0.8, 0, 15.8, -16, "steel"),
		-- Stone bridge low parapet battlements on N/S rims (leaving center open)
		box(4.2, 1.6, 1.2, -7, 18.8, -20.2, "stone"),
		box(4.2, 1.6, 1.2, 7, 18.8, -20.2, "stone"),
		box(4.2, 1.6, 1.2, -7, 18.8, -11.8, "stone"),
		box(4.2, 1.6, 1.2, 7, 18.8, -11.8, "stone"),
		-- Corner Turret Exterior Stairs wrapping strictly north of E port (Z <= -13)
		slab(6, 4.5, 6, 28, 4.5, -16, "slate"),
		slab(6, 9.0, 5, 28, 9.0, -22.5, "slate"),
		slab(6, 1.6, 5, 22, 13.5, -24.5, "stone"),
		box(2.0, 11.9, 2.0, 22, 5.95, -24.5, "steel"),
		-- SW & SE Low Courtyard Bastion Plinths framing S avenue
		slab(11, 0.6, 11, -16, 0.6, 16, "dark"),
		slab(11, 0.6, 11, 16, 0.6, 16, "dark"),
		box(2.6, 3.6, 2.6, -11.6, 2.4, 18.5, "stone"),
		box(2.6, 3.6, 2.6, 11.6, 2.4, 18.5, "stone"),
	}
	-- 5 Raised Iron Portcullis Vertical Spike Bars (bottom at 14.3!)
	for i = -2, 2 do
		parts[#parts + 1] = box(0.9, 2.2, 0.9, i * 3.6, 15.4, -16, "steel")
	end
	-- Gold trim collars & bastion corner beacons
	for _, sgn in ipairs({ -1, 1 }) do
		parts[#parts + 1] = box(12.6, 0.5, 12.6, sgn * 16, 10.5, -16, "gold")
		addLantern(parts, sgn * 11.6, 5.2, 18.5, 1.5)
		addLantern(parts, sgn * 12.0, 19.6, -12.0, 1.4)
	end
	-- Decorative arched lancet slits on turret S faces
	parts[#parts + 1] = box(1.8, 5.5, 0.4, -16, 13.2, -9.9, "glass", nil, false, 0.4)
	parts[#parts + 1] = box(1.8, 5.5, 0.4, 16, 13.2, -9.9, "glass", nil, false, 0.4)
	addPadDisc(parts, -16, 0, -2)

	packs[#packs + 1] = {
		id = "t3_b12",
		tier = 3,
		style = "belfry",
		role = "any",
		name = "Iron Gatehouse Spire",
		parts = parts,
		sockets = {
			{ 0, 18.2, -16 },
			{ 16, 18.2, -16 },
			{ -16, 0.8, 16 },
		},
		anchors = {},
		pads = {
			{ p = { -16, 0.2, -2 }, to = { -16, 18.5, -16 }, T = 0.75 },
		},
		landing = { 0, 1.0, 20 },
	}
end

return packs
