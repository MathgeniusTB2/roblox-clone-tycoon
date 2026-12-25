-- Tier 1 ("basin" / Sunlit Harbor Basin) modular block preset pack C (t1_c01..t1_c09).
-- Pure-data Luau ModuleScript: no Instance/workspace calls, standard Lua-compatible syntax.
-- Local footprint: X, Z in [-34, +34]; walkable cardinal ports at Y = 0, clear up to Y = 14.

local function round2(n)
	return math.floor(n * 100 + 0.5) / 100
end

local function emit(parts, sx, sy, sz, x, y, z, m, s, rx, ry, rz, c, tr)
	local p = {
		sz = { round2(sx), round2(sy), round2(sz) },
		p = { round2(x), round2(y), round2(z) },
		m = m,
	}
	if rx and (rx ~= 0 or ry ~= 0 or rz ~= 0) then
		p.r = { round2(rx), round2(ry), round2(rz) }
	end
	if s and s ~= "Block" then
		p.s = s
	end
	if c == false then
		p.c = false
	end
	if tr and tr ~= 0 then
		p.tr = round2(tr)
	end
	parts[#parts + 1] = p
end

local function blk(parts, sx, sy, sz, x, y, z, m, rx, ry, rz, c, tr)
	emit(parts, sx, sy, sz, x, y, z, m, "Block", rx, ry, rz, c, tr)
end

local function cyl(parts, h, d, x, y, z, m, rx, ry, rz, c, tr)
	if rx == nil then
		rx, ry, rz = 0, 0, 90
	end
	emit(parts, h, d, d, x, y, z, m, "Cyl", rx, ry, rz, c, tr)
end

local function ball(parts, sx, sy, sz, x, y, z, m, c, tr)
	emit(parts, sx, sy, sz, x, y, z, m, "Ball", 0, 0, 0, c, tr)
end

local function wdg(parts, sx, sy, sz, x, y, z, m, rx, ry, rz, c, tr)
	emit(parts, sx, sy, sz, x, y, z, m, "Wedge", rx, ry, rz, c, tr)
end

local function addCypress(parts, x, baseY, z, sc)
	sc = sc or 1.0
	local pw = 3.2 * sc
	local ph = 1.4 * sc
	blk(parts, pw, ph, pw, x, baseY + ph * 0.5, z, "stone")
	cyl(parts, 5.8 * sc, 2.6 * sc, x, baseY + ph + 2.9 * sc, z, "leaf", 0, 0, 90, false)
	ball(parts, 2.2 * sc, 3.2 * sc, 2.2 * sc, x, baseY + ph + 6.4 * sc, z, "leaf", false)
end

local function addOlive(parts, x, baseY, z, sc)
	sc = sc or 1.0
	blk(parts, 3.6 * sc, 1.3 * sc, 3.6 * sc, x, baseY + 0.65 * sc, z, "stone")
	cyl(parts, 3.4 * sc, 1.0 * sc, x, baseY + 1.3 * sc + 1.5 * sc, z, "wood")
	ball(parts, 5.6 * sc, 3.2 * sc, 5.2 * sc, x, baseY + 5.2 * sc, z, "leaf", false)
	ball(parts, 3.8 * sc, 2.6 * sc, 3.8 * sc, x + 1.1 * sc, baseY + 6.4 * sc, z - 0.8 * sc, "leaf", false)
end

local function addLanternPost(parts, x, baseY, z, h)
	h = h or 6.0
	blk(parts, 0.72, h, 0.72, x, baseY + h * 0.5, z, "dark")
	blk(parts, 1.45, 1.5, 1.45, x, baseY + h + 0.75, z, "lantern", 0, 0, 0, false)
	blk(parts, 1.95, 0.45, 1.95, x, baseY + h + 1.72, z, "gold")
end

local function addBollard(parts, x, baseY, z)
	cyl(parts, 2.2, 1.5, x, baseY + 1.1, z, "dark")
	cyl(parts, 0.5, 1.9, x, baseY + 2.35, z, "gold")
end

local function addBuoy(parts, x, baseY, z, r)
	local d = r * 2
	ball(parts, d, d, d, x, baseY + r, z, "gold")
	cyl(parts, r * 0.45, d * 1.06, x, baseY + r, z, "dark")
end

local function build_t1_c01()
	-- Lock-Gate Sluice: twin stone sluice pairs + recessed E-W canal + central timber catwalk + elevated W bridge
	local p = {}
	-- Quays (exact Y=0 top, zero Z-fight)
	blk(p, 68, 4, 24, 0, -2, -22, "sand")
	blk(p, 68, 4, 24, 0, -2, 22, "sand")
	blk(p, 14, 4, 20, -27, -2, 0, "sand")
	blk(p, 14, 4, 20, 27, -2, 0, "sand")
	-- Recessed canal bed, masonry weir lips, water sheet
	blk(p, 40, 2, 20, 0, -5, 0, "dark")
	blk(p, 1.2, 4, 20, -19.4, -2, 0, "slate")
	blk(p, 1.2, 4, 20, 19.4, -2, 0, "slate")
	blk(p, 37.6, 2.2, 20, 0, -2.9, 0, "water", 0, 0, 0, false, 0.32)
	-- Canal coping curbs cleanly stopping short of bridge & sluice pier plinths
	blk(p, 5.4, 0.6, 1.3, -7.8, 0.3, -10.65, "stone")
	blk(p, 5.4, 0.6, 1.3, 7.8, 0.3, -10.65, "stone")
	blk(p, 5.4, 0.6, 1.3, -7.8, 0.3, 10.65, "stone")
	blk(p, 5.4, 0.6, 1.3, 7.8, 0.3, 10.65, "stone")
	-- Central N-S timber catwalk over water (flush Y=0)
	blk(p, 10, 1.2, 20, 0, -0.6, 0, "wood")
	blk(p, 0.8, 0.9, 20, -4.6, 0.45, 0, "gold")
	blk(p, 0.8, 0.9, 20, 4.6, 0.45, 0, "gold")
	-- West sluice support piers + elevated bonus catwalk bridge (top Y=8.0)
	blk(p, 4.6, 1.2, 4.6, -13, 0.6, -11.5, "slate")
	blk(p, 3.8, 6.2, 3.8, -13, 4.3, -11.5, "stone")
	blk(p, 4.6, 1.2, 4.6, -13, 0.6, 11.5, "slate")
	blk(p, 3.8, 6.2, 3.8, -13, 4.3, 11.5, "stone")
	blk(p, 7.2, 1.2, 27.6, -13, 7.4, 0, "wood")
	blk(p, 0.7, 0.8, 25, -16.25, 8.4, 0, "gold")
	-- NW stepping climb up to elevated West lock bridge (zero overlap)
	blk(p, 5.5, 2.5, 5.5, -25.2, 1.25, -15.2, "stone")
	blk(p, 5.5, 5.4, 5.5, -19.5, 2.7, -21.2, "sand")
	-- East tall twin sluice towers + overhead winch beam + raised steel gate
	blk(p, 4.8, 1.4, 4.8, 13, 0.7, -11.5, "slate")
	blk(p, 3.8, 11.6, 3.8, 13, 7.2, -11.5, "stone")
	blk(p, 4.4, 0.9, 4.4, 13, 13.45, -11.5, "gold")
	blk(p, 4.8, 1.4, 4.8, 13, 0.7, 11.5, "slate")
	blk(p, 3.8, 11.6, 3.8, 13, 7.2, 11.5, "stone")
	blk(p, 4.4, 0.9, 4.4, 13, 13.45, 11.5, "gold")
	blk(p, 2.0, 2.0, 21.0, 13, 11.8, 0, "wood")
	blk(p, 0.7, 5.6, 15.0, 13, 8.0, 0, "steel")
	cyl(p, 1.0, 3.4, 13, 14.2, -11.5, "gold", 0, 90, 0)
	cyl(p, 1.0, 3.4, 13, 14.2, 11.5, "gold", 0, 90, 0)
	-- Corner cypress planters, crates, lanterns
	addCypress(p, 25, 0, -24, 1.0)
	addCypress(p, 25, 0, 24, 0.9)
	blk(p, 3.4, 2.4, 3.4, -25, 1.2, 22, "wood")
	blk(p, 2.4, 1.9, 2.4, -22, 0.95, 25, "wood")
	addLanternPost(p, -10.5, 0, 26, 4.6)
	addLanternPost(p, 10.5, 0, -26, 4.6)
	return {
		id = "t1_c01",
		tier = 1,
		style = "basin",
		role = "any",
		name = "Lock-Gate Sluice",
		parts = p,
		sockets = {
			{ 0, 0.2, 0 },
			{ -13, 8.2, 0 },
			{ 25, 0.2, -16 },
		},
		landing = { 0, 1.0, 20 },
		pads = {
			{ p = { -22, 0, 15 }, to = { -13, 8.0, 8 }, T = 0.74 },
		},
	}
end

local function build_t1_c02()
	-- Windmill Courtyard: NE corner timber windmill vane tower + SW cargo terrace + stepping blocks
	local p = {}
	-- Main sunlit courtyard slab
	blk(p, 68, 4, 68, 0, -2, 0, "sand")
	-- Flush slate center courtyard cross-inlay (c=false so zero snag)
	blk(p, 16, 0.14, 16, 0, 0.07, 0, "slate", 0, 0, 0, false)
	blk(p, 11, 0.18, 11, 0, 0.09, 0, "stone", 0, 0, 0, false)
	cyl(p, 0.22, 5.2, 0, 0.11, 0, "gold", 0, 0, 90, false)
	-- NE Windmill Tower plinth, tapered drums, slate cupola, gold finial
	blk(p, 14, 2.0, 14, 20, 1.0, -20, "stone")
	blk(p, 11.8, 1.2, 11.8, 20, 2.6, -20, "sand")
	cyl(p, 9.6, 9.4, 20, 8.0, -20, "sand")
	cyl(p, 7.6, 7.8, 20, 16.6, -20, "wood")
	ball(p, 8.4, 5.2, 8.4, 20, 21.0, -20, "slate")
	cyl(p, 3.0, 0.8, 20, 24.4, -20, "gold")
	-- Windmill hub & 4 timber-and-cloth vane sails facing South
	cyl(p, 2.6, 2.4, 20, 17.4, -15.3, "gold", 0, 90, 0)
	blk(p, 20.0, 0.75, 0.75, 20, 17.4, -14.1, "wood", 0, 0, 35)
	blk(p, 20.0, 0.75, 0.75, 20, 17.4, -14.1, "wood", 0, 0, 125)
	blk(p, 6.2, 2.6, 0.25, 25.0, 20.9, -13.6, "sand", 0, 0, 35, false)
	blk(p, 6.2, 2.6, 0.25, 15.0, 13.9, -13.6, "sand", 0, 0, 35, false)
	blk(p, 6.2, 2.6, 0.25, 16.5, 22.4, -13.6, "sand", 0, 0, 125, false)
	blk(p, 6.2, 2.6, 0.25, 23.5, 12.4, -13.6, "sand", 0, 0, 125, false)
	-- SW elevated cargo/hay terrace (top Y=7.6, clean layered cap)
	blk(p, 16, 7.0, 14, -20, 3.5, 22, "wood")
	blk(p, 16.4, 0.6, 14.4, -20, 7.3, 22, "slate")
	-- Golden hay bales beside terrace
	blk(p, 3.6, 2.2, 2.6, -24.5, 8.7, 25.5, "gold")
	blk(p, 3.2, 2.0, 2.6, -24.5, 10.8, 25.5, "gold")
	-- Stepping blocks rising from courtyard to SW cargo terrace (zero overlap)
	blk(p, 5.0, 2.6, 5.0, -8.5, 1.3, 14.0, "wood")
	blk(p, 5.0, 5.2, 5.0, -8.5, 2.6, 21.5, "stone")
	-- NW stepped lookout dais (top Y=5.0) + olive tree
	blk(p, 12, 5.0, 12, -19, 2.5, -19, "stone")
	blk(p, 4.8, 2.4, 4.8, -10.2, 1.2, -16.5, "sand")
	addOlive(p, -28, 0, -28, 1.0)
	-- SE cargo bay crates + barrel + cypress + lantern posts
	blk(p, 4.0, 3.0, 4.0, 22, 1.5, 20, "wood")
	blk(p, 3.0, 2.4, 3.0, 22, 4.2, 20, "wood")
	cyl(p, 3.0, 2.2, 16.5, 1.5, 23, "wood")
	addCypress(p, 26, 0, 25, 0.95)
	addLanternPost(p, 10.5, 0, -14.5, 5.0)
	addLanternPost(p, -17.5, 0, 11.0, 4.4)
	addBollard(p, 28, 0, 12)
	addBollard(p, -28, 0, -12)
	return {
		id = "t1_c02",
		tier = 1,
		style = "basin",
		role = "any",
		name = "Windmill Courtyard",
		parts = p,
		sockets = {
			{ -18, 7.8, 20 },
			{ -19, 5.2, -19 },
			{ 4, 0.2, 4 },
		},
		landing = { -3, 1.0, 18 },
		pads = {
			{ p = { 12, 0, 14 }, to = { -17, 7.6, 20 }, T = 0.80 },
		},
	}
end

local function build_t1_c03()
	-- Harbor Bell Gazebo: central open 4-pillar limestone pavilion topped by miniature gold bell over 4 reflecting pools
	local p = {}
	-- Cross causeway floor at Y=0 (zero Z-fight)
	blk(p, 24, 4, 68, 0, -2, 0, "sand")
	blk(p, 22, 4, 24, -23, -2, 0, "sand")
	blk(p, 22, 4, 24, 23, -2, 0, "sand")
	-- Full basin bed & turquoise water sheet beneath cross causeway + 4 corner islands
	blk(p, 68, 2, 68, 0, -5, 0, "dark")
	blk(p, 68, 2.4, 68, 0, -2.8, 0, "water", 0, 0, 0, false, 0.30)
	local signs = { { -1, -1 }, { 1, -1 }, { -1, 1 }, { 1, 1 } }
	for i = 1, 4 do
		local sx, sz = signs[i][1], signs[i][2]
		blk(p, 9.5, 4, 9.5, sx * 24, -2, sz * 24, "stone")
	end
	-- Central 4-pillar open limestone pavilion (plinths + columns + capitals + walkable Y=10.8 roof deck)
	for i = 1, 4 do
		local sx, sz = signs[i][1], signs[i][2]
		blk(p, 3.8, 1.4, 3.8, sx * 9.5, 0.7, sz * 9.5, "slate")
		cyl(p, 8.0, 2.6, sx * 9.5, 5.4, sz * 9.5, "sand")
		blk(p, 3.4, 0.6, 3.4, sx * 9.5, 9.7, sz * 9.5, "gold")
	end
	blk(p, 22.8, 1.0, 22.8, 0, 10.3, 0, "slate")
	-- Upper open gold bell cupola on roof center
	for i = 1, 4 do
		local sx, sz = signs[i][1], signs[i][2]
		blk(p, 0.9, 5.2, 0.9, sx * 3.0, 13.4, sz * 3.0, "gold")
	end
	ball(p, 8.0, 3.8, 8.0, 0, 17.4, 0, "slate")
	cyl(p, 2.2, 0.7, 0, 20.0, 0, "gold")
	-- Hanging miniature brushed-gold harbor bell inside cupola
	cyl(p, 1.2, 0.5, 0, 15.6, 0, "dark")
	cyl(p, 2.0, 2.4, 0, 14.1, 0, "gold")
	cyl(p, 0.6, 3.2, 0, 13.0, 0, "gold")
	-- Stepping climb from SW corner island to Y=10.8 gazebo balcony deck
	blk(p, 6, 4.0, 6, -23, 2.0, 23, "sand")
	blk(p, 6, 1.2, 6, -15.5, 7.2, 15.5, "wood")
	-- Corner cypress & lantern dressing on dry stone islands
	addCypress(p, -26, 0, -26, 0.95)
	addCypress(p, 26, 0, -26, 0.95)
	addLanternPost(p, 24, 0, 24, 4.2)
	addLanternPost(p, -10.5, 0, -26, 4.2)
	addLanternPost(p, 10.5, 0, 26, 4.2)
	return {
		id = "t1_c03",
		tier = 1,
		style = "basin",
		role = "any",
		name = "Harbor Bell Gazebo",
		parts = p,
		sockets = {
			{ 0, 0.2, 0 },
			{ 7.2, 11.0, -7.2 },
			{ -23, 4.2, 23 },
		},
		landing = { 0, 1.0, 22 },
		pads = {
			{ p = { 23, 0, -23 }, to = { 7.2, 10.8, -7.2 }, T = 0.78 },
		},
	}
end

local function build_t1_c04()
	-- Terraced Olive Grove: layered low-poly planters, carved stone benches, corner stepping stairs
	local p = {}
	blk(p, 68, 4, 68, 0, -2, 0, "sand")
	-- Subtle flush sunlit slate cross inlay in center plaza (c=false)
	blk(p, 12, 0.14, 12, 0, 0.07, 0, "slate", 0, 0, 0, false)
	blk(p, 8, 0.18, 8, 0, 0.09, 0, "stone", 0, 0, 0, false)
	-- NW grand 2-tier olive terrace (top Y=7.2) + stepping stairs (zero overlap)
	blk(p, 20, 3.2, 20, -22, 1.6, -22, "stone")
	blk(p, 12, 4.0, 12, -25, 5.2, -25, "sand")
	blk(p, 5.0, 1.6, 4.2, -14.5, 0.8, -9.5, "stone")
	blk(p, 5.0, 3.2, 4.2, -19.5, 1.6, -9.5, "sand")
	blk(p, 4.6, 2.0, 4.6, -22.5, 4.2, -16.0, "stone")
	-- SE terrace grove (top Y=3.2) + stepping entry
	blk(p, 20, 3.2, 20, 22, 1.6, 22, "stone")
	blk(p, 5.6, 1.6, 4.2, 15.0, 0.8, 9.5, "sand")
	-- NE low raised planter bed + timber pergola arch frame
	blk(p, 14, 1.4, 14, 22, 0.7, -22, "stone")
	blk(p, 12, 0.4, 12, 22, 1.6, -22, "dark")
	blk(p, 1.2, 7.2, 1.2, 15.6, 5.4, -15.6, "wood")
	blk(p, 1.2, 7.2, 1.2, 28.4, 5.4, -15.6, "wood")
	blk(p, 1.2, 7.2, 1.2, 15.6, 5.4, -28.4, "wood")
	blk(p, 1.0, 0.8, 14.0, 15.6, 9.4, -22, "wood")
	blk(p, 12.8, 0.8, 1.0, 22.5, 9.4, -15.6, "wood")
	-- SW low corner planter box + cypress & olive
	blk(p, 14, 1.4, 14, -22, 0.7, 22, "stone")
	blk(p, 12, 0.4, 12, -22, 1.6, 22, "dark")
	-- Olive & cypress trees (grouped lush Mediterranean silhouettes)
	addOlive(p, -29, 7.2, -29, 0.85)
	addOlive(p, 25, 1.8, -25, 1.0)
	addOlive(p, -24, 1.8, 24, 1.05)
	addCypress(p, 28, 3.2, 28, 1.0)
	addCypress(p, 15, 3.2, 28, 0.8)
	-- 4 carved stone benches framing center avenues (zero overlap)
	blk(p, 5.4, 1.3, 2.0, -11.0, 0.65, 11.5, "stone")
	blk(p, 5.4, 1.3, 2.0, 11.0, 0.65, -11.5, "stone")
	blk(p, 2.0, 1.3, 5.4, -9.5, 0.65, 22.5, "stone")
	blk(p, 2.0, 1.3, 5.4, 9.5, 0.65, -22.5, "stone")
	-- Warm bollard lanterns along the grove edges
	addLanternPost(p, -10.5, 0, -26, 4.4)
	addLanternPost(p, 10.5, 0, 26, 4.4)
	return {
		id = "t1_c04",
		tier = 1,
		style = "basin",
		role = "any",
		name = "Terraced Olive Grove",
		parts = p,
		sockets = {
			{ -22, 7.4, -22 },
			{ 21, 3.4, 21 },
			{ 0, 0.2, 0 },
		},
		landing = { 0, 1.0, 22 },
	}
end

local function build_t1_c05()
	-- Buoy Repair Wharf: timber racks, stacked brass buoys, lantern bollards, NE water slip, NW lookout crane
	local p = {}
	-- Wharf deck pieces around NE repair water slip (zero Z-fight, exact Y=0)
	blk(p, 44, 4, 68, -12, -2, 0, "sand")
	blk(p, 24, 4, 44, 22, -2, 12, "sand")
	blk(p, 24, 4, 6, 22, -2, -31, "sand")
	blk(p, 6, 4, 18, 31, -2, -19, "sand")
	-- NE repair slip water bed, water sheet, floating buoys
	blk(p, 18, 2, 18, 19, -5, -19, "dark")
	blk(p, 18, 2.5, 18, 19, -2.75, -19, "water", 0, 0, 0, false, 0.30)
	addBuoy(p, 16, -2.2, -16, 1.6)
	addBuoy(p, 22, -2.2, -22, 1.4)
	-- Mooring bollards around slip
	addBollard(p, 9.2, 0, -9.2)
	addBollard(p, 28.8, 0, -9.2)
	addBollard(p, 9.2, 0, -28.8)
	-- NW elevated timber lookout deck (top Y=8.4) + 4 pilings + crane boom
	blk(p, 1.8, 8.0, 1.8, -26, 4.0, -26, "wood")
	blk(p, 1.8, 8.0, 1.8, -14, 4.0, -26, "wood")
	blk(p, 1.8, 8.0, 1.8, -26, 4.0, -14, "wood")
	blk(p, 1.8, 8.0, 1.8, -14, 4.0, -14, "wood")
	blk(p, 15, 0.8, 15, -20, 8.0, -20, "wood")
	-- Wharf jib crane rising from lookout NE corner toward slip
	blk(p, 1.4, 9.0, 1.4, -14.2, 12.9, -14.2, "wood")
	blk(p, 14.0, 1.0, 1.0, -9.2, 16.5, -14.2, "wood", 0, 0, 18)
	cyl(p, 0.8, 2.2, -3.2, 17.8, -14.2, "gold", 0, 90, 0)
	blk(p, 1.2, 1.3, 1.2, -3.2, 13.0, -14.2, "lantern", 0, 0, 0, false)
	-- Stepping climb on East side of lookout deck
	blk(p, 5.2, 2.8, 5.2, -10.5, 1.4, -15.5, "wood")
	blk(p, 5.2, 5.6, 5.2, -10.5, 2.8, -22.5, "slate")
	-- SW timber buoy drying rack + cradled brass buoy
	blk(p, 1.0, 4.4, 1.0, -26, 2.2, 18, "wood")
	blk(p, 1.0, 4.4, 1.0, -16, 2.2, 18, "wood")
	blk(p, 12.0, 0.8, 1.2, -21, 3.8, 18, "wood")
	blk(p, 12.0, 0.8, 1.2, -21, 1.5, 18, "wood")
	addBuoy(p, -23.5, 1.8, 18, 1.5)
	addBuoy(p, -18.5, 1.8, 18, 1.5)
	-- SE stacked brass buoys in low timber cradle
	blk(p, 8.6, 0.8, 8.6, 23, 0.4, 23, "wood")
	addBuoy(p, 21, 0.8, 21, 1.7)
	addBuoy(p, 25, 0.8, 25, 1.7)
	addBuoy(p, 23, 3.4, 23, 1.5)
	addLanternPost(p, 12, 0, 26, 4.8)
	addLanternPost(p, -10.5, 0, 26, 4.6)
	return {
		id = "t1_c05",
		tier = 1,
		style = "basin",
		role = "any",
		name = "Buoy Repair Wharf",
		parts = p,
		sockets = {
			{ -20, 8.6, -20 },
			{ 14, 0.2, 16 },
			{ -14, 0.2, 24 },
		},
		landing = { 0, 1.0, 22 },
	}
end

local function build_t1_c06()
	-- Split Basin Islands: 4 separated corner islets + plank bridges converging on raised gold-trimmed central plinth
	local p = {}
	-- Basin bed & full turquoise water surface (top Y=-1.6)
	blk(p, 68, 2, 68, 0, -5, 0, "dark")
	blk(p, 68, 2.4, 68, 0, -2.8, 0, "water", 0, 0, 0, false, 0.32)
	-- 4 cardinal port docks (16x10, flush top Y=0)
	blk(p, 16, 4, 10, 0, -2, -29, "sand")
	blk(p, 16, 4, 10, 0, -2, 29, "sand")
	blk(p, 10, 4, 16, 29, -2, 0, "sand")
	blk(p, 10, 4, 16, -29, -2, 0, "sand")
	-- Central slate island (24x24, top Y=0)
	blk(p, 24, 4, 24, 0, -2, 0, "slate")
	-- 4 wide cardinal plank bridges linking ports to central island (top Y=0)
	blk(p, 10, 1.2, 12, 0, -0.6, -18, "wood")
	blk(p, 10, 1.2, 12, 0, -0.6, 18, "wood")
	blk(p, 12, 1.2, 10, 18, -0.6, 0, "wood")
	blk(p, 12, 1.2, 10, -18, -0.6, 0, "wood")
	-- 4 separated corner limestone islands (16x16, top Y=0) + side plank bridges into cardinal network
	local signs = { { -1, -1 }, { 1, -1 }, { -1, 1 }, { 1, 1 } }
	for i = 1, 4 do
		local sx, sz = signs[i][1], signs[i][2]
		blk(p, 16, 4, 16, sx * 24, -2, sz * 24, "sand")
		blk(p, 11, 1.0, 5.2, sx * 10.5, -0.5, sz * 20, "wood")
	end
	-- Raised central gold-trimmed hero plinth (top Y=6.4) + corner stepping blocks
	blk(p, 8, 5.8, 8, 0, 2.9, 0, "sand")
	blk(p, 8.8, 0.6, 8.8, 0, 6.1, 0, "gold")
	blk(p, 4.4, 3.0, 4.4, -7.2, 1.5, -7.2, "stone")
	blk(p, 4.4, 3.0, 4.4, 7.2, 1.5, 7.2, "stone")
	-- NW Island elevated lookout terrace (top Y=6.8) + step (zero overlap)
	blk(p, 10, 6.8, 10, -25, 3.4, -25, "stone")
	blk(p, 4.6, 3.2, 3.8, -19.5, 1.6, -18.0, "sand")
	-- NE Island cypress planter + lantern
	addCypress(p, 26, 0, -26, 0.95)
	addLanternPost(p, 20, 0, -28, 4.2)
	-- SE Island cargo crates + bollard
	blk(p, 3.8, 2.6, 3.8, 26, 1.3, 26, "wood")
	blk(p, 2.6, 2.0, 2.6, 26, 3.6, 26, "wood")
	addBollard(p, 20, 0, 28)
	-- SW Island lantern + cypress
	addCypress(p, -26, 0, 26, 0.9)
	addLanternPost(p, -20, 0, 28, 4.2)
	-- Corner bridge accent lanterns
	addLanternPost(p, -6.2, 0, 13.5, 3.8)
	addLanternPost(p, 6.2, 0, -13.5, 3.8)
	return {
		id = "t1_c06",
		tier = 1,
		style = "basin",
		role = "any",
		name = "Split Basin Islands",
		parts = p,
		sockets = {
			{ 0, 6.6, 0 },
			{ -25, 7.0, -25 },
			{ 21, 0.2, 21 },
		},
		landing = { 0, 1.0, 18 },
	}
end

local function build_t1_c07()
	-- Clockwork Compass Court: giant inlaid brass compass rose + 4 raised diagonal viewing plinths
	local p = {}
	blk(p, 68, 4, 68, 0, -2, 0, "sand")
	-- Giant inlaid compass rose (flush c=false layers, zero snagging)
	cyl(p, 0.10, 28, 0, 0.05, 0, "slate", 0, 0, 90, false)
	cyl(p, 0.14, 23, 0, 0.07, 0, "gold", 0, 0, 90, false)
	cyl(p, 0.18, 21, 0, 0.09, 0, "sand", 0, 0, 90, false)
	blk(p, 2.8, 0.20, 27, 0, 0.10, 0, "gold", 0, 0, 0, false)
	blk(p, 27, 0.20, 2.8, 0, 0.10, 0, "gold", 0, 0, 0, false)
	blk(p, 1.9, 0.16, 22, 0, 0.08, 0, "slate", 0, 45, 0, false)
	blk(p, 1.9, 0.16, 22, 0, 0.08, 0, "slate", 0, -45, 0, false)
	cyl(p, 0.26, 4.6, 0, 0.13, 0, "gold", 0, 0, 90, false)
	-- NW Observatory Plinth (top Y=7.2, layered cap) + brass vertical ring monument + steps
	blk(p, 14, 6.6, 14, -22, 3.3, -22, "stone")
	blk(p, 14.6, 0.6, 14.6, -22, 6.9, -22, "gold")
	blk(p, 4.6, 2.4, 4.6, -12.4, 1.2, -19.5, "sand")
	blk(p, 4.6, 4.8, 4.6, -19.5, 2.4, -12.4, "slate")
	-- Vertical compass ring monument behind NW plinth socket
	blk(p, 1.2, 6.4, 1.2, -26.5, 10.4, -26.5, "dark")
	cyl(p, 0.8, 6.8, -26.5, 13.8, -26.5, "gold", 0, 45, 0, false)
	-- NE Viewing Plinth (top Y=4.8, layered cap) + brass sundial post
	blk(p, 14, 4.3, 14, 22, 2.15, -22, "stone")
	blk(p, 14.4, 0.5, 14.4, 22, 4.55, -22, "slate")
	blk(p, 5.0, 2.4, 5.0, 12.5, 1.2, -22, "sand")
	cyl(p, 3.2, 1.0, 26, 6.4, -26, "gold")
	-- SE Viewing Plinth (top Y=6.0, layered cap) + step + cypress
	blk(p, 14, 5.4, 14, 22, 2.7, 22, "stone")
	blk(p, 14.6, 0.6, 14.6, 22, 5.7, 22, "gold")
	blk(p, 5.0, 3.0, 5.0, 12.5, 1.5, 22, "sand")
	addCypress(p, 27, 6.0, 27, 0.8)
	-- SW Viewing Plinth (top Y=3.6, layered cap) + carved bench
	blk(p, 14, 3.1, 14, -22, 1.55, 22, "stone")
	blk(p, 14.4, 0.5, 14.4, -22, 3.35, 22, "slate")
	blk(p, 5.6, 1.2, 2.0, -25, 4.2, 26, "wood")
	-- Perimeter lantern bollards framing cardinal avenues
	addLanternPost(p, -10.5, 0, -28, 4.6)
	addLanternPost(p, 10.5, 0, -28, 4.6)
	addLanternPost(p, -10.5, 0, 28, 4.6)
	addLanternPost(p, 10.5, 0, 28, 4.6)
	return {
		id = "t1_c07",
		tier = 1,
		style = "basin",
		role = "any",
		name = "Clockwork Compass Court",
		parts = p,
		sockets = {
			{ 0, 0.2, 0 },
			{ -22, 7.4, -22 },
			{ 22, 6.2, 22 },
		},
		landing = { 0, 1.0, 20 },
		pads = {
			{ p = { 21, 4.8, -21 }, to = { -21, 7.2, -21 }, T = 0.85 },
		},
	}
end

local function build_t1_c08()
	-- Archway Aqueduct Drop: decorative aqueduct arcade at Z=-19 pouring waterfall into corner trough + upper walk
	local p = {}
	blk(p, 68, 4, 68, 0, -2, 0, "sand")
	-- Aqueduct 4 arcade piers along Z=-19 (leaving wide 16-stud arch over N port avenue!)
	local xs = { -26, -10, 10, 17.0 }
	for i = 1, 4 do
		local x = xs[i]
		blk(p, 4.6, 1.2, 5.8, x, 0.6, -19, "slate")
		blk(p, 3.8, 6.8, 4.8, x, 4.6, -19, "stone")
	end
	-- Archway wedge spandrels framing central N-S arch
	wdg(p, 3.2, 2.6, 3.6, -6.5, 6.7, -19, "sand", 0, -90, 0)
	wdg(p, 3.2, 2.6, 3.6, 6.5, 6.7, -19, "sand", 0, 90, 0)
	-- Upper aqueduct channel walkway (Z in [-22, -16], top Y=9.0, 2 studs clear of N port!)
	blk(p, 50, 1.0, 6.0, -5, 8.5, -19, "stone")
	blk(p, 46, 0.65, 0.7, -5, 9.32, -21.65, "slate")
	blk(p, 46, 0.65, 0.7, -5, 9.32, -16.35, "slate")
	-- Shallow flowing turquoise ribbon inside upper aqueduct walk (c=false)
	blk(p, 48, 0.16, 2.6, -4, 9.08, -19, "water", 0, 0, 0, false, 0.28)
	-- Brass spout + dramatic vertical waterfall curtain dropping into carved East trough
	blk(p, 2.2, 0.9, 2.6, 21.2, 8.45, -19, "gold")
	blk(p, 2.2, 8.2, 2.2, 22.8, 4.5, -19, "water", 0, 0, 0, false, 0.28)
	-- Corner collecting stone trough basin at (25.2, 0, -19) (zero overlap, clears E port!)
	blk(p, 10.8, 1.6, 1.2, 25.2, 0.8, -13.6, "stone")
	blk(p, 10.8, 1.6, 1.2, 25.2, 0.8, -24.4, "stone")
	blk(p, 1.2, 1.6, 9.6, 20.4, 0.8, -19, "stone")
	blk(p, 1.2, 1.6, 9.6, 30.0, 0.8, -19, "stone")
	blk(p, 8.4, 1.2, 9.6, 25.2, 0.6, -19, "water", 0, 0, 0, false, 0.30)
	-- Clean climbing steps on SW side of aqueduct up to Y=9.0 upper walk
	blk(p, 6.0, 2.8, 5.0, -15, 1.4, -12.5, "stone")
	blk(p, 6.0, 5.8, 5.0, -23, 2.9, -12.5, "sand")
	-- SW olive grove planter & bench
	blk(p, 12, 1.4, 12, -23, 0.7, 23, "stone")
	addOlive(p, -23, 1.4, 23, 1.0)
	blk(p, 5.4, 1.2, 2.0, -11.5, 0.6, 22, "wood")
	-- SE cargo corner + cypress + lantern bollards
	blk(p, 3.8, 2.8, 3.8, 25, 1.4, 25, "wood")
	blk(p, 2.6, 2.0, 2.6, 25, 3.8, 25, "wood")
	addCypress(p, 28, 0, 16, 0.9)
	addLanternPost(p, -10.5, 0, 12, 4.4)
	addLanternPost(p, 10.5, 0, 26, 4.4)
	return {
		id = "t1_c08",
		tier = 1,
		style = "basin",
		role = "any",
		name = "Archway Aqueduct Drop",
		parts = p,
		sockets = {
			{ 0, 9.2, -19 },
			{ 19, 0.2, 20 },
			{ 0, 0.2, 4 },
		},
		landing = { 0, 1.0, 22 },
		pads = {
			{ p = { 10, 0, -9 }, to = { -2, 9.0, -19 }, T = 0.72 },
		},
	}
end

local function build_t1_c09()
	-- Harbour Citadel Gate: 4 corner turret bollards + sunken slate plaza + double-jump center shrine
	local p = {}
	-- Outer perimeter limestone promenade decks (flush Y=0)
	blk(p, 68, 4, 14, 0, -2, -27, "sand")
	blk(p, 68, 4, 14, 0, -2, 27, "sand")
	blk(p, 14, 4, 40, -27, -2, 0, "sand")
	blk(p, 14, 4, 40, 27, -2, 0, "sand")
	-- Sunken blue-charcoal slate courtyard floor (top Y=-1.4)
	blk(p, 40, 2.6, 40, 0, -2.7, 0, "slate")
	-- 4 wide cardinal entrance step treads down into sunken court (top Y=-0.7)
	blk(p, 14, 0.7, 3.0, 0, -1.05, -18.5, "stone")
	blk(p, 14, 0.7, 3.0, 0, -1.05, 18.5, "stone")
	blk(p, 3.0, 0.7, 14, -18.5, -1.05, 0, "stone")
	blk(p, 3.0, 0.7, 14, 18.5, -1.05, 0, "stone")
	-- 4 chunky corner turret bollards with brass collars & glowing beacon lanterns
	local signs = { { -1, -1 }, { 1, -1 }, { -1, 1 }, { 1, 1 } }
	for i = 1, 4 do
		local sx, sz = signs[i][1], signs[i][2]
		blk(p, 10, 4.0, 10, sx * 27, 2.0, sz * 27, "slate")
		cyl(p, 7.0, 7.6, sx * 27, 7.5, sz * 27, "sand")
		blk(p, 8.4, 0.9, 8.4, sx * 27, 11.45, sz * 27, "gold")
		blk(p, 3.2, 2.4, 3.2, sx * 27, 13.1, sz * 27, "lantern", 0, 0, 0, false)
		blk(p, 4.4, 0.85, 4.4, sx * 27, 14.72, sz * 27, "dark")
	end
	-- Outer low parapet battlements flanking ports (well outside [-7,+7]!)
	blk(p, 11, 2.0, 2.0, -16.5, 1.0, -32.2, "stone")
	blk(p, 11, 2.0, 2.0, 16.5, 1.0, -32.2, "stone")
	blk(p, 11, 2.0, 2.0, -16.5, 1.0, 32.2, "stone")
	blk(p, 11, 2.0, 2.0, 16.5, 1.0, 32.2, "stone")
	-- Tiered double-jump center shrine: dais (top Y=1.0) + 4 columns + gold-trimmed altar deck (top Y=7.4)
	blk(p, 18, 2.4, 18, 0, -0.2, 0, "stone")
	blk(p, 4.2, 3.2, 4.2, -7.2, 2.6, 0, "sand")
	blk(p, 4.2, 3.2, 4.2, 7.2, 2.6, 0, "sand")
	for i = 1, 4 do
		local sx, sz = signs[i][1], signs[i][2]
		blk(p, 1.8, 5.2, 1.8, sx * 4.4, 3.6, sz * 4.4, "sand")
	end
	blk(p, 13.8, 0.6, 13.8, 0, 6.3, 0, "gold")
	blk(p, 13.0, 1.0, 13.0, 0, 6.9, 0, "sand")
	-- Offset glowing amber brazier arch on North rim of shrine deck (leaves center socket clean)
	blk(p, 2.0, 1.2, 2.0, 0, 8.0, -5.0, "dark")
	blk(p, 1.4, 1.4, 1.4, 0, 9.3, -5.0, "lantern", 0, 0, 0, false)
	return {
		id = "t1_c09",
		tier = 1,
		style = "basin",
		role = "any",
		name = "Harbour Citadel Gate",
		parts = p,
		sockets = {
			{ 0, 7.6, 0 },
			{ -14, -1.2, -14 },
			{ 14, -1.2, 14 },
		},
		landing = { 0, 1.0, 27 },
		pads = {
			{ p = { 14, -1.4, -14 }, to = { 0, 7.4, 0 }, T = 0.72 },
		},
	}
end

return {
	build_t1_c01(),
	build_t1_c02(),
	build_t1_c03(),
	build_t1_c04(),
	build_t1_c05(),
	build_t1_c06(),
	build_t1_c07(),
	build_t1_c08(),
	build_t1_c09(),
}
