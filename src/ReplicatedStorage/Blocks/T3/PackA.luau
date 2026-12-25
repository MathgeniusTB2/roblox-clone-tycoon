-- Tier 3 ("belfry" / Clockwork Belfry) Modular Parkour Block Presets - Pack A
-- Movement theme: Leaper (+12..+20 vertical loft platforms + optional boost pads)
-- Pure-data Luau ModuleScript (compatible with standard Lua / LuaJIT validators)

local NON_SOLID = { water = true, leaf = true, glass = true, lantern = true, accent = true }

local function add(t, sx, sy, sz, x, y, z, m, opts)
	local pt = { sz = { sx, sy, sz }, p = { x, y, z }, m = m }
	if opts then
		if opts.r and (opts.r[1] ~= 0 or opts.r[2] ~= 0 or opts.r[3] ~= 0) then
			pt.r = opts.r
		end
		if opts.s and opts.s ~= "Block" then
			pt.s = opts.s
		end
		if opts.c == false then
			pt.c = false
		end
		if opts.tr and opts.tr ~= 0 then
			pt.tr = opts.tr
		end
	end
	if NON_SOLID[m] then
		pt.c = false
	end
	t[#t + 1] = pt
	return pt
end

local function box(t, x0, x1, y0, y1, z0, z1, m, opts)
	return add(t, x1 - x0, y1 - y0, z1 - z0, (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5, m, opts)
end

local function cyl(t, h, d, x, y, z, axis, m, opts)
	local o = {}
	if opts then
		for k, v in pairs(opts) do
			o[k] = v
		end
	end
	o.s = "Cyl"
	if axis == "y" then
		o.r = { 0, 0, 90 }
	elseif axis == "z" then
		o.r = { 0, 90, 0 }
	else
		o.r = nil
	end
	return add(t, h, d, d, x, y, z, m, o)
end

local function ball(t, d, x, y, z, m, opts)
	local o = {}
	if opts then
		for k, v in pairs(opts) do
			o[k] = v
		end
	end
	o.s = "Ball"
	return add(t, d, d, d, x, y, z, m, o)
end

local function wedge(t, sx, sy, sz, x, y, z, ry, m, opts)
	local o = {}
	if opts then
		for k, v in pairs(opts) do
			o[k] = v
		end
	end
	o.s = "Wedge"
	o.r = { 0, ry or 0, 0 }
	return add(t, sx, sy, sz, x, y, z, m, o)
end

-- Partitioned cross-aisle + 4 corner quadrant slabs (zero coplanar z-fighting, solid Y=0 everywhere)
local function addFloor(t, aisleM, quadM, quadTop, halfEdge)
	local he = halfEdge or 34
	local qt = quadTop or 0
	box(t, -34, 34, -4, 0, -8, 8, aisleM)
	box(t, -8, 8, -4, 0, -34, -8, aisleM)
	box(t, -8, 8, -4, 0, 8, 34, aisleM)
	box(t, -he, -8, -4, qt, -he, -8, quadM)
	box(t, 8, he, -4, qt, -he, -8, quadM)
	box(t, -he, -8, -4, qt, 8, he, quadM)
	box(t, 8, he, -4, qt, 8, he, quadM)
end

-- Sculpted brass/bronze hanging bell with yoke axle (5 parts)
local function addBell(t, x, yokeY, z, sc, axis)
	local h = sc
	local w = sc * 1.1
	box(t, x - (axis == "x" and w * 0.65 or 0.55), x + (axis == "x" and w * 0.65 or 0.55), yokeY - 0.5, yokeY + 0.6, z - (axis == "z" and w * 0.65 or 0.55), z + (axis == "z" and w * 0.65 or 0.55), "wood")
	cyl(t, h * 0.65, w * 0.72, x, yokeY - 0.5 - h * 0.32, z, "y", "gold")
	cyl(t, h * 0.28, w * 1.0, x, yokeY - 0.5 - h * 0.78, z, "y", "gold")
	ball(t, w * 0.26, x, yokeY - 0.5 - h * 0.94, z, "steel")
	ball(t, w * 0.44, x, yokeY - 0.5 - h * 0.08, z, "gold")
end

-- Compact gothic lantern post (3 parts)
local function addLantern(t, x, baseY, z, postH)
	box(t, x - 0.45, x + 0.45, baseY, baseY + postH, z - 0.45, z + 0.45, "dark")
	add(t, 1.1, 1.5, 1.1, x, baseY + postH + 0.75, z, "lantern")
	box(t, x - 0.75, x + 0.75, baseY + postH + 1.5, baseY + postH + 1.9, z - 0.75, z + 0.75, "gold")
end

-- Subtle floor boost cue tile (1 non-solid accent part)
local function addPadCue(t, x, y, z, d)
	cyl(t, 0.16, d or 4.2, x, y + 0.08, z, "y", "accent", { tr = 0.25 })
end

-- Corner cypress planter (2 parts, non-solid foliage)
local function addPlanter(t, x, baseY, z)
	box(t, x - 2.2, x + 2.2, baseY, baseY + 1.4, z - 2.2, z + 2.2, "stone")
	cyl(t, 6.2, 2.5, x, baseY + 4.3, z, "y", "leaf")
end

-- Crenellated corner merlon pair along one edge (compact accent)
local function addRail(t, x0, x1, y, z0, z1, m)
	box(t, x0, x1, y, y + 1.4, z0, z1, m or "steel")
end

local function make_t3_a01()
	local p = {}
	addFloor(p, "stone", "slate", 0, 34)
	-- Dark outer threshold curbs framing the four open port channels
	box(p, -33, -9, 0, 0.7, -33.5, -31.8, "dark")
	box(p, 9, 33, 0, 0.7, -33.5, -31.8, "dark")
	box(p, -33, -9, 0, 0.7, 31.8, 33.5, "dark")
	box(p, 9, 33, 0, 0.7, 31.8, 33.5, "dark")
	-- Subtle pale-violet accent inlay strips guiding the crossing
	box(p, -8.5, -7.8, 0, 0.12, -24, -10, "accent", { tr = 0.35 })
	box(p, 7.8, 8.5, 0, 0.12, 10, 24, "accent", { tr = 0.35 })
	-- NE Open-Arch Bell Tower (piers clear of N and E ports)
	box(p, 11, 14, 0, 27, -29, -26, "dark")
	box(p, 26, 29, 0, 27, -29, -26, "dark")
	box(p, 11, 14, 0, 27, -14, -11, "dark")
	box(p, 26, 29, 0, 27, -14, -11, "dark")
	-- Walkable NE ringer's leap loft deck at Y=13.5
	box(p, 11.2, 28.8, 12.1, 13.5, -28.8, -11.2, "slate")
	box(p, 10.6, 29.4, 13.5, 14.0, -29.4, -28.4, "stone")
	box(p, 10.6, 11.6, 13.5, 14.0, -28.4, -11.6, "stone")
	-- Belfry upper lintel ring & cornice
	box(p, 10.5, 29.5, 26.8, 28.2, -29.5, -10.5, "slate")
	box(p, 10.2, 29.8, 28.2, 28.8, -29.8, -10.2, "gold")
	-- Sculpted bronze bell & timber yoke centered inside upper tower (clear above ringer deck!)
	box(p, 13, 27, 24.4, 25.4, -20.8, -19.2, "steel")
	addBell(p, 20, 24.2, -20, 4.6, "x")
	-- Tapered slate-and-gold belfry cap spire (top Y=36.0)
	box(p, 12.5, 27.5, 28.8, 30.8, -27.5, -12.5, "dark")
	box(p, 15.0, 25.0, 30.8, 32.8, -25.0, -15.0, "slate")
	cyl(p, 3.0, 6.2, 20, 34.3, -20, "y", "gold")
	ball(p, 1.8, 20, 36.2, -20, "gold")
	-- NW elevated leap loft + supporting corner steel piers
	box(p, -26, -12, 11.1, 12.5, -26, -14, "slate")
	box(p, -26, -24.2, 0, 11.1, -26, -24.2, "steel")
	box(p, -13.8, -12, 0, 11.1, -26, -24.2, "steel")
	box(p, -26, -24.2, 0, 11.1, -15.8, -14, "steel")
	box(p, -13.8, -12, 0, 11.1, -15.8, -14, "steel")
	box(p, -26.4, -11.6, 12.5, 13.0, -26.4, -25.4, "gold")
	-- SW courtyard dais + cypress planter + lanterns
	box(p, -26, -13, 0, 1.4, 13, 26, "stone")
	addPlanter(p, -21, 1.4, 21)
	addLantern(p, -14.5, 1.4, 14.5, 4.2)
	-- SE brass bell-ringer pad cue & warm amber crossing lanterns
	addLantern(p, 12, 0, 12, 4.4)
	addLantern(p, -12, 0, -10.5, 4.2)
	addPadCue(p, 19, 0, 16, 4.4)
	addPadCue(p, -19, 0, -10, 4.0)
	return {
		id = "t3_a01",
		tier = 3,
		style = "belfry",
		role = "any",
		name = "Open Bell Tower",
		parts = p,
		sockets = { { 0, 0.2, -16 }, { 20, 13.7, -20 }, { -19, 12.7, -20 } },
		anchors = {},
		pads = {
			{ p = { 19, 0.2, 16 }, to = { 20, 14.0, -17 }, T = 0.78 },
			{ p = { -19, 0.2, -10 }, to = { -19, 13.0, -20 }, T = 0.65 },
		},
		landing = { 0, 1.0, 4 },
	}
end

local function make_t3_a02()
	local p = {}
	addFloor(p, "slate", "dark", 0, 34)
	-- Central limestone choir nave runner + low brass-ringed leaping dais
	box(p, -6.5, 6.5, 0, 0.22, -24, 24, "stone")
	cyl(p, 1.2, 11.4, 0, 0.6, 0, "y", "stone")
	cyl(p, 0.22, 8.2, 0, 1.31, 0, "y", "gold")
	-- Dual high choir balconies spanning N-S ABOVE W/E ports (bottom=14.6 > 14!)
	box(p, -29, -13, 14.6, 16.0, -26, 26, "slate")
	box(p, 13, 29, 14.6, 16.0, -26, 26, "slate")
	-- Gold edge cornices facing the central nave
	box(p, -13.6, -12.6, 14.5, 16.3, -26.2, 26.2, "gold")
	box(p, 12.6, 13.6, 14.5, 16.3, -26.2, 26.2, "gold")
	-- Balustrades along inner choir edges (break in middle for clean leaps)
	addRail(p, -13.4, -12.8, 16.0, -25.5, -5.5, "steel")
	addRail(p, -13.4, -12.8, 16.0, 5.5, 25.5, "steel")
	addRail(p, 12.8, 13.4, 16.0, -25.5, -5.5, "steel")
	addRail(p, 12.8, 13.4, 16.0, 5.5, 25.5, "steel")
	-- Supporting gothic stone piers flanking the E/W port openings (|Z| >= 10)
	box(p, -15.5, -13, 0, 14.6, -12.5, -10, "dark")
	box(p, -15.5, -13, 0, 14.6, 10, 12.5, "dark")
	box(p, -29, -26.5, 0, 14.6, -26, -23.5, "dark")
	box(p, -29, -26.5, 0, 14.6, 23.5, 26, "dark")
	box(p, 13, 15.5, 0, 14.6, -12.5, -10, "dark")
	box(p, 13, 15.5, 0, 14.6, 10, 12.5, "dark")
	box(p, 26.5, 29, 0, 14.6, -26, -23.5, "dark")
	box(p, 26.5, 29, 0, 14.6, 23.5, 26, "dark")
	-- Decorative choir organ pipe clusters on outer balcony backs (zero occlusion!)
	cyl(p, 12, 1.8, -27.5, 22, -4, "y", "gold")
	cyl(p, 15, 2.0, -27.5, 23.5, 0, "y", "gold")
	cyl(p, 12, 1.8, -27.5, 22, 4, "y", "gold")
	cyl(p, 12, 1.8, 27.5, 22, -4, "y", "gold")
	cyl(p, 15, 2.0, 27.5, 23.5, 0, "y", "gold")
	cyl(p, 12, 1.8, 27.5, 22, 4, "y", "gold")
	-- Accent trim ribbons running along balcony soffit undersides
	box(p, -13.1, -12.7, 14.6, 15.0, -25, 25, "accent", { tr = 0.3 })
	box(p, 12.7, 13.1, 14.6, 15.0, -25, 25, "accent", { tr = 0.3 })
	-- Warm lanterns crowning balcony piers & nave floor
	addLantern(p, -14.2, 16.0, -11.2, 3.0)
	addLantern(p, 14.2, 16.0, 11.2, 3.0)
	addLantern(p, -10.2, 0, 14.5, 4.4)
	addLantern(p, 10.2, 0, -14.5, 4.4)
	-- Boost pads from ground nave edges up onto each choir balcony
	addPadCue(p, -10.2, 0, 10, 4.0)
	addPadCue(p, 10.2, 0, -10, 4.0)
	return {
		id = "t3_a02",
		tier = 3,
		style = "belfry",
		role = "any",
		name = "Choir Balcony Split",
		parts = p,
		sockets = { { 0, 1.62, 0 }, { -20, 16.2, 0 }, { 20, 16.2, 0 } },
		anchors = {},
		pads = {
			{ p = { -10.2, 0.2, 10 }, to = { -20, 16.5, 8 }, T = 0.72 },
			{ p = { 10.2, 0.2, -10 }, to = { 20, 16.5, -8 }, T = 0.72 },
		},
		landing = { 0, 1.22, -14 },
	}
end

local function make_t3_a03()
	local p = {}
	-- Recessed dark central pit underneath inlaid brass clock-gear plaza (zero z-fighting)
	box(p, -34, -12, -4, 0, -34, 34, "slate")
	box(p, 12, 34, -4, 0, -34, 34, "slate")
	box(p, -12, 12, -4, 0, -34, -12, "slate")
	box(p, -12, 12, -4, 0, 12, 34, "slate")
	box(p, -12, 12, -4, -1.0, -12, 12, "dark")
	-- Giant decorative solid brass clock gear wheel inlaid in stepped pit (zero z-fighting)
	cyl(p, 0.66, 21.6, 0, -0.67, 0, "y", "gold")
	cyl(p, 0.74, 16.6, 0, -0.63, 0, "y", "dark")
	-- 4 orthogonal gear spokes + 4 diagonal teeth/spokes (staggered Y layers, clipped inside pit)
	add(p, 22.8, 0.60, 2.8, 0, -0.49, 0, "gold", { r = { 0, 45, 0 } })
	add(p, 22.8, 0.66, 2.8, 0, -0.45, 0, "gold", { r = { 0, -45, 0 } })
	box(p, -11.9, 11.9, -0.80, -0.06, -1.7, 1.7, "gold")
	box(p, -1.7, 1.7, -0.80, 0.0, -11.9, 11.9, "gold")
	cyl(p, 0.90, 7.6, 0, -0.37, 0, "y", "gold")
	-- Outer stone clock bezel quadrants framing gear pit
	box(p, -13.5, -9, 0, 0.35, -13.5, -9, "stone")
	box(p, 9, 13.5, 0, 0.35, -13.5, -9, "stone")
	box(p, -13.5, -9, 0, 0.35, 9, 13.5, "stone")
	box(p, 9, 13.5, 0, 0.35, 9, 13.5, "stone")
	-- Ascending turret steps spiraling in W/SW up to NW clock turret deck (top Y=14.0)
	box(p, -26, -15, 0, 4.5, 13, 21, "stone")
	box(p, -29, -20, 4.5, 9.2, 19, 28, "slate")
	box(p, -29, -20, 9.2, 9.6, 19, 28, "gold")
	-- NW Clock Turret Deck + open base arch piers
	box(p, -28.5, -12.5, 12.6, 14.0, -28.5, -12.5, "slate")
	box(p, -28.5, -26.2, 0, 12.6, -28.5, -26.2, "dark")
	box(p, -14.8, -12.5, 0, 12.6, -28.5, -26.2, "dark")
	box(p, -28.5, -26.2, 0, 12.6, -14.8, -12.5, "dark")
	box(p, -14.8, -12.5, 0, 12.6, -14.8, -12.5, "dark")
	-- Decorative vertical clock face crowning back corner of NW turret
	cyl(p, 1.4, 9.2, -20.5, 21.0, -27.5, "z", "gold")
	cyl(p, 1.5, 7.2, -20.5, 21.0, -27.4, "z", "glass", { tr = 0.35 })
	add(p, 0.6, 3.2, 0.6, -20.5, 22.0, -26.6, "dark")
	add(p, 2.4, 0.6, 0.6, -19.5, 21.0, -26.6, "dark")
	box(p, -29, -12, 14.0, 14.5, -29, -28, "gold")
	-- SE Bastion Clock Deck (top Y=12.5) + flanking vertical gear crest
	box(p, 13, 28, 11.1, 12.5, 13, 28, "slate")
	box(p, 13, 15.2, 0, 11.1, 13, 15.2, "steel")
	box(p, 25.8, 28, 0, 11.1, 13, 15.2, "steel")
	box(p, 13, 15.2, 0, 11.1, 25.8, 28, "steel")
	box(p, 25.8, 28, 0, 11.1, 25.8, 28, "steel")
	box(p, 12.6, 28.4, 12.5, 13.0, 27.4, 28.4, "gold")
	cyl(p, 1.2, 7.0, 27.5, 17.5, 20.5, "x", "gold")
	cyl(p, 1.35, 3.6, 27.5, 17.5, 20.5, "x", "dark")
	-- Lanterns & boost pads
	addLantern(p, 14.5, 0, -14.5, 4.4)
	addLantern(p, -14, 14.0, -14, 3.2)
	addPlanter(p, 21, 0, -21)
	addPadCue(p, 10, 0, 20, 4.2)
	addPadCue(p, -14, 0, -11, 4.0)
	return {
		id = "t3_a03",
		tier = 3,
		style = "belfry",
		role = "any",
		name = "Clock-Gear Plaza",
		parts = p,
		sockets = { { 0, 0.28, 0 }, { -20.5, 14.2, -20.5 }, { 20.5, 12.7, 20.5 } },
		anchors = {},
		pads = {
			{ p = { 10, 0.2, 20 }, to = { 20.5, 13.0, 20.5 }, T = 0.75 },
			{ p = { -14, 0.2, -11 }, to = { -20.5, 14.5, -20.5 }, T = 0.72 },
		},
		landing = { 0, 1.0, 16 },
	}
end

local function make_t3_a04()
	local p = {}
	addFloor(p, "stone", "slate", 0, 34)
	-- Subtle basalt perimeter curb strips
	box(p, -33, -9, 0, 0.8, 31.8, 33.4, "dark")
	box(p, 9, 33, 0, 0.8, 31.8, 33.4, "dark")
	-- NW Open-Arch Steeple Tower (4 piers, slab Y=14.6..16.0)
	box(p, -27.5, -25, 0, 26, -27.5, -25, "dark")
	box(p, -15.5, -13, 0, 26, -27.5, -25, "dark")
	box(p, -27.5, -25, 0, 26, -15.5, -13, "dark")
	box(p, -15.5, -13, 0, 26, -15.5, -13, "dark")
	box(p, -27.8, -12.7, 14.6, 16.0, -27.8, -12.7, "slate")
	box(p, -28.0, -12.5, 25.8, 27.2, -28.0, -12.5, "slate")
	box(p, -26.0, -14.5, 27.2, 29.8, -26.0, -14.5, "dark")
	cyl(p, 5.2, 6.0, -20.25, 32.4, -20.25, "y", "slate")
	ball(p, 1.8, -20.25, 35.6, -20.25, "gold")
	-- NE Open-Arch Steeple Tower (symmetric twin)
	box(p, 13, 15.5, 0, 26, -27.5, -25, "dark")
	box(p, 25, 27.5, 0, 26, -27.5, -25, "dark")
	box(p, 13, 15.5, 0, 26, -15.5, -13, "dark")
	box(p, 25, 27.5, 0, 26, -15.5, -13, "dark")
	box(p, 12.7, 27.8, 14.6, 16.0, -27.8, -12.7, "slate")
	box(p, 12.5, 28.0, 25.8, 27.2, -28.0, -12.5, "slate")
	box(p, 14.5, 26.0, 27.2, 29.8, -26.0, -14.5, "dark")
	cyl(p, 5.2, 6.0, 20.25, 32.4, -20.25, "y", "slate")
	ball(p, 1.8, 20.25, 35.6, -20.25, "gold")
	-- High Sky-Bridge spanning between NW and NE steeples (bottom=14.6 > 14!)
	box(p, -12.8, 12.8, 14.6, 16.0, -24.2, -16.2, "slate")
	addRail(p, -12.8, 12.8, 16.0, -24.2, -23.6, "gold")
	addRail(p, -12.8, 12.8, 16.0, -16.8, -16.2, "gold")
	box(p, -12.8, 12.8, 14.6, 15.0, -16.1, -15.7, "accent", { tr = 0.25 })
	-- Decorative hanging lantern beneath center sky-bridge? Keep clear above 14!
	add(p, 1.6, 1.8, 1.6, 0, 18.8, -20.2, "lantern")
	box(p, -0.4, 0.4, 19.7, 21.8, -20.6, -19.8, "steel")
	-- South courtyard flanking lantern shrines & cypress planters
	box(p, -26, -14, 0, 1.6, 14, 26, "stone")
	box(p, 14, 26, 0, 1.6, 14, 26, "stone")
	addPlanter(p, -21, 1.6, 21)
	addPlanter(p, 21, 1.6, 21)
	addLantern(p, -15.5, 1.6, 15.5, 4.0)
	addLantern(p, 15.5, 1.6, 15.5, 4.0)
	-- Glowing spire-base boost pads
	addPadCue(p, -20.2, 0, -9.8, 4.2)
	addPadCue(p, 20.2, 0, -9.8, 4.2)
	return {
		id = "t3_a04",
		tier = 3,
		style = "belfry",
		role = "any",
		name = "Twin Spire Crossing",
		parts = p,
		sockets = { { 0, 0.2, 12 }, { 0, 16.2, -20.2 }, { 20.25, 16.2, -20.25 } },
		anchors = {},
		pads = {
			{ p = { -20.2, 0.2, -9.8 }, to = { -20.25, 16.5, -20.25 }, T = 0.78 },
			{ p = { 20.2, 0.2, -9.8 }, to = { 20.25, 16.5, -20.25 }, T = 0.78 },
		},
		landing = { 0, 1.0, 2 },
	}
end

local function make_t3_a05()
	local p = {}
	addFloor(p, "slate", "dark", 0, 34)
	-- Center brass medallion directly beneath the giant pendulum bob
	cyl(p, 0.24, 13.0, 0, 0.12, 0, "y", "stone")
	cyl(p, 0.28, 7.6, 0, 0.16, 0, "y", "gold")
	-- Four monumental outer vault piers flanking the crossing (outside port corridors)
	box(p, -14.5, -11, 0, 30, -14.5, -11, "dark")
	box(p, 11, 14.5, 0, 30, -14.5, -11, "dark")
	box(p, -14.5, -11, 0, 30, 11, 14.5, "dark")
	box(p, 11, 14.5, 0, 30, 11, 14.5, "dark")
	-- Gold collar rings crowning the vault piers
	box(p, -15, -10.5, 27.6, 28.4, -15, -10.5, "gold")
	box(p, 10.5, 15, 27.6, 28.4, -15, -10.5, "gold")
	box(p, -15, -10.5, 27.6, 28.4, 10.5, 15, "gold")
	box(p, 10.5, 15, 27.6, 28.4, 10.5, 15, "gold")
	-- Overhead iron cross-beam frame supporting giant pendulum pivot at (0, 29.8, 0)
	box(p, -15.5, 15.5, 28.8, 31.2, -13.8, -11.6, "steel")
	box(p, -15.5, 15.5, 28.8, 31.2, 11.6, 13.8, "steel")
	box(p, -1.8, 1.8, 29.0, 31.4, -14.0, 14.0, "steel")
	cyl(p, 4.8, 2.2, 0, 29.8, 0, "z", "gold")
	-- Giant tilted brass pendulum rod + sculpted spherical bob (bottom >= 15.6, well above Y=14!)
	add(p, 0.9, 12.2, 0.9, 1.85, 24.1, 0, "steel", { r = { 0, 0, 18 } })
	cyl(p, 2.2, 6.8, 3.6, 18.6, 0, "z", "gold")
	ball(p, 4.6, 3.6, 18.6, 0, "gold")
	ball(p, 1.8, 3.6, 15.4, 0, "lantern")
	-- NW elevated vault viewing gallery (top Y=14.6)
	box(p, -28, -11.5, 13.2, 14.6, -28, -11.5, "slate")
	box(p, -28, -25.8, 0, 13.2, -28, -25.8, "steel")
	box(p, -13.7, -11.5, 0, 13.2, -28, -25.8, "steel")
	box(p, -28, -25.8, 0, 13.2, -13.7, -11.5, "steel")
	addRail(p, -28, -11.5, 14.6, -12.1, -11.5, "gold")
	addRail(p, -12.1, -11.5, 14.6, -28, -12.1, "gold")
	-- SE elevated vault viewing gallery (top Y=14.6)
	box(p, 11.5, 28, 13.2, 14.6, 11.5, 28, "slate")
	box(p, 25.8, 28, 0, 13.2, 25.8, 28, "steel")
	box(p, 11.5, 13.7, 0, 13.2, 25.8, 28, "steel")
	box(p, 25.8, 28, 0, 13.2, 11.5, 13.7, "steel")
	addRail(p, 11.5, 28, 14.6, 11.5, 12.1, "gold")
	addRail(p, 11.5, 12.1, 14.6, 12.1, 28, "gold")
	-- Accent floor runner strips along N-S approach
	box(p, -8.3, -7.7, 0, 0.14, -28, -15, "accent", { tr = 0.35 })
	box(p, 7.7, 8.3, 0, 0.14, 15, 28, "accent", { tr = 0.35 })
	-- Corner lanterns & planters + boost pads
	addLantern(p, -19.5, 0, 19.5, 4.6)
	addLantern(p, 19.5, 0, -19.5, 4.6)
	addPlanter(p, -23.5, 0, 23.5)
	addPlanter(p, 23.5, 0, -23.5)
	addPadCue(p, -10, 0, -19, 4.0)
	addPadCue(p, 10, 0, 19, 4.0)
	return {
		id = "t3_a05",
		tier = 3,
		style = "belfry",
		role = "any",
		name = "Pendulum Vault",
		parts = p,
		sockets = { { 0, 0.5, 0 }, { -19.5, 14.8, -19.5 }, { 19.5, 14.8, 19.5 } },
		anchors = {},
		pads = {
			{ p = { -10, 0.2, -19 }, to = { -19.5, 15.0, -19.5 }, T = 0.72 },
			{ p = { 10, 0.2, 19 }, to = { 19.5, 15.0, 19.5 }, T = 0.72 },
		},
		landing = { 0, 1.0, 14 },
	}
end

local function make_t3_a06()
	local p = {}
	addFloor(p, "stone", "slate", 0, 34)
	-- High central lantern deck floating above crossing (bottom=14.8 > 14!)
	box(p, -10, 10, 14.8, 16.5, -10, 10, "slate")
	box(p, -10.4, 10.4, 16.0, 16.7, -10.4, -9.6, "gold")
	box(p, -10.4, 10.4, 16.0, 16.7, 9.6, 10.4, "gold")
	box(p, -10.4, -9.6, 16.0, 16.7, -9.6, 9.6, "gold")
	box(p, 9.6, 10.4, 16.0, 16.7, -9.6, 9.6, "gold")
	-- Glowing cupola lantern canopy suspended high over the central deck
	box(p, -9.2, -7.8, 16.5, 25.5, -9.2, -7.8, "dark")
	box(p, 7.8, 9.2, 16.5, 25.5, -9.2, -7.8, "dark")
	box(p, -9.2, -7.8, 16.5, 25.5, 7.8, 9.2, "dark")
	box(p, 7.8, 9.2, 16.5, 25.5, 7.8, 9.2, "dark")
	box(p, -9.6, 9.6, 25.5, 26.8, -9.6, 9.6, "slate")
	cyl(p, 2.8, 9.0, 0, 28.2, 0, "y", "dark")
	cyl(p, 2.2, 4.2, 0, 25.8, 0, "y", "lantern")
	ball(p, 1.8, 0, 30.8, 0, "gold")
	-- Four outer flying-buttress piers (outside E/W port corridors |Z|>=7.8)
	box(p, -26.5, -22.5, 0, 16.5, -11.6, -7.8, "dark")
	box(p, 22.5, 26.5, 0, 16.5, -11.6, -7.8, "dark")
	box(p, -26.5, -22.5, 0, 16.5, 7.8, 11.6, "dark")
	box(p, 22.5, 26.5, 0, 16.5, 7.8, 11.6, "dark")
	-- Buttress pinnacles crowning outer piers
	ball(p, 1.8, -24.5, 18.2, -9.7, "gold")
	ball(p, 1.8, 24.5, 18.2, -9.7, "gold")
	ball(p, 1.8, -24.5, 18.2, 9.7, "gold")
	ball(p, 1.8, 24.5, 18.2, 9.7, "gold")
	-- Sweeping diagonal flying-buttress stone ribs seated flush into outer piers and cupola posts
	add(p, 16.4, 2.2, 2.2, -16.2, 14.3, -8.8, "stone", { r = { 0, 0, 22 } })
	add(p, 16.4, 2.2, 2.2, 16.2, 14.3, -8.8, "stone", { r = { 0, 0, -22 } })
	add(p, 16.4, 2.2, 2.2, -16.2, 14.3, 8.8, "stone", { r = { 0, 0, 22 } })
	add(p, 16.4, 2.2, 2.2, 16.2, 14.3, 8.8, "stone", { r = { 0, 0, -22 } })
	-- Corner raised stone terrace shrines & cypress trees for warm balance
	box(p, -27, -15, 0, 1.5, -27, -15, "stone")
	box(p, 15, 27, 0, 1.5, 15, 27, "stone")
	addPlanter(p, -22, 1.5, -22)
	addPlanter(p, 22, 1.5, 22)
	addLantern(p, 16, 0, -16, 4.4)
	addLantern(p, -16, 0, 16, 4.4)
	-- Accent floor runner strips & boost pads shooting up to high deck
	box(p, -0.35, 0.35, 0, 0.12, 10, 24, "accent", { tr = 0.3 })
	addPadCue(p, 0, 0, 19, 4.4)
	addPadCue(p, 19, 0, 0, 4.2)
	return {
		id = "t3_a06",
		tier = 3,
		style = "belfry",
		role = "any",
		name = "Flying Buttress Court",
		parts = p,
		sockets = { { 0, 16.7, 0 }, { -18, 1.7, -18 }, { 18, 1.7, 18 } },
		anchors = {},
		pads = {
			{ p = { 0, 0.2, 19 }, to = { 0, 17.0, 6 }, T = 0.78 },
			{ p = { 19, 0.2, 0 }, to = { 6, 17.0, 0 }, T = 0.78 },
		},
		landing = { 0, 1.0, -17 },
	}
end

local function make_t3_a07()
	local p = {}
	addFloor(p, "slate", "dark", 0, 34)
	-- Grand stone walkway runner beneath the carillon chime bells
	box(p, -7, 7, 0, 0.16, -24, 24, "stone")
	-- Carillon Iron Gantry Towers flanking N-S axis at X=+-14, Z=-18 (outside N port!)
	box(p, -16.5, -13.5, 0, 27, -20, -16, "steel")
	box(p, 13.5, 16.5, 0, 27, -20, -16, "steel")
	box(p, -17.5, 17.5, 25.0, 27.2, -19.6, -16.4, "steel")
	box(p, -17.8, 17.8, 27.2, 28.0, -19.8, -16.2, "gold")
	-- Row of 3 graduated brass hanging carillon bells (bottoms all >= 16.8, clearing N port!)
	cyl(p, 3.0, 3.8, -8.2, 22.8, -18, "y", "gold")
	cyl(p, 1.1, 4.9, -8.2, 20.8, -18, "y", "gold")
	ball(p, 1.2, -8.2, 20.1, -18, "steel")
	cyl(p, 4.0, 4.6, 0, 22.2, -18, "y", "gold")
	cyl(p, 1.4, 6.0, 0, 19.6, -18, "y", "gold")
	ball(p, 1.5, 0, 18.7, -18, "steel")
	cyl(p, 4.8, 5.4, 8.2, 21.6, -18, "y", "gold")
	cyl(p, 1.6, 7.0, 8.2, 18.4, -18, "y", "gold")
	ball(p, 1.7, 8.2, 17.4, -18, "steel")
	-- West ascending leap ledges (step Y=7.0 -> ringer deck Y=15.0)
	box(p, -27, -15, 5.8, 7.0, 12, 23, "stone")
	box(p, -27, -25.2, 0, 5.8, 12, 13.8, "steel")
	box(p, -16.8, -15, 0, 5.8, 21.2, 23, "steel")
	box(p, -28, -14, 13.6, 15.0, -24, -12, "slate")
	box(p, -28, -26, 0, 13.6, -24, -22, "dark")
	box(p, -28, -26, 0, 13.6, -14, -12, "dark")
	box(p, -28.4, -13.6, 15.0, 15.5, -12.6, -11.6, "gold")
	-- East ascending leap ledges (step Y=9.5 -> ringer deck Y=15.0)
	box(p, 15, 27, 8.3, 9.5, 12, 23, "stone")
	box(p, 25.2, 27, 0, 8.3, 12, 13.8, "steel")
	box(p, 15, 16.8, 0, 8.3, 21.2, 23, "steel")
	box(p, 14, 28, 13.6, 15.0, -24, -12, "slate")
	box(p, 26, 28, 0, 13.6, -24, -22, "dark")
	box(p, 26, 28, 0, 13.6, -14, -12, "dark")
	box(p, 13.6, 28.4, 15.0, 15.5, -12.6, -11.6, "gold")
	-- Accent guide lights & courtyard lanterns
	addLantern(p, -10.5, 0, 13.5, 4.4)
	addLantern(p, 10.5, 0, 13.5, 4.4)
	addLantern(p, -26, 15.0, -22, 3.0)
	addLantern(p, 26, 15.0, -22, 3.0)
	-- Boost pads jumping from side terraces up to the high ringer decks
	addPadCue(p, -21, 7.0, 17.5, 4.0)
	addPadCue(p, 21, 9.5, 17.5, 4.0)
	return {
		id = "t3_a07",
		tier = 3,
		style = "belfry",
		role = "any",
		name = "Carillon Chime Deck",
		parts = p,
		sockets = { { 0, 0.36, 12 }, { -21, 15.2, -18 }, { 21, 15.2, -18 } },
		anchors = {},
		pads = {
			{ p = { -21, 7.2, 17.5 }, to = { -21, 15.5, -18 }, T = 0.72 },
			{ p = { 21, 9.7, 17.5 }, to = { 21, 15.5, -18 }, T = 0.68 },
		},
		landing = { 0, 1.16, 2 },
	}
end

local function make_t3_a08()
	local p = {}
	addFloor(p, "stone", "slate", 0, 34)
	-- Restrained pale-violet aisle runners framing the cathedral nave
	box(p, -8.4, -7.8, 0, 0.14, -26, -10, "accent", { tr = 0.35 })
	box(p, 7.8, 8.4, 0, 0.14, 10, 26, "accent", { tr = 0.35 })
	-- 4 recessed tall gothic lancet window bays (NW, NE, SW, SE)
	local bays = {
		{ -24, -18, 1 },
		{ 24, -18, -1 },
		{ -24, 18, 1 },
		{ 24, 18, -1 },
	}
	for _, b in ipairs(bays) do
		local bx, bz, dir = b[1], b[2], b[3]
		-- Flanking dark basalt piers framing tall lancet window recess (stop cleanly under balcony!)
		box(p, bx - 1.6, bx + 1.6, 0, 14.8, bz - 6.8, bz - 4.6, "dark")
		box(p, bx - 1.6, bx + 1.6, 0, 14.8, bz + 4.6, bz + 6.8, "dark")
		-- Tall recessed sky-tinted stained glass lancet pane + central limestone mullion
		add(p, 0.6, 12.2, 9.0, bx - dir * 0.4, 7.2, bz, "glass", { tr = 0.45 })
		box(p, bx - 0.8, bx + 0.8, 0.8, 13.4, bz - 0.45, bz + 0.45, "stone")
		-- Gold tracery arch lintel nestled cleanly between piers (zero z-fighting)
		box(p, bx - 1.7, bx + 1.7, 13.4, 14.65, bz - 4.6, bz + 4.6, "gold")
	end
	-- Upper Clerestory Loft Walkways crowning both window lines ABOVE E/W ports (bottom=14.8 > 14!)
	box(p, -27, -15, 14.8, 16.2, -25, 25, "slate")
	box(p, 15, 27, 14.8, 16.2, -25, 25, "slate")
	addRail(p, -15.6, -15.0, 16.2, -24.5, -5.5, "gold")
	addRail(p, -15.6, -15.0, 16.2, 5.5, 24.5, "gold")
	addRail(p, 15.0, 15.6, 16.2, -24.5, -5.5, "gold")
	addRail(p, 15.0, 15.6, 16.2, 5.5, 24.5, "gold")
	-- Glowing clerestory lanterns & boost pads
	addLantern(p, -15.6, 16.2, -4.8, 3.2)
	addLantern(p, 15.6, 16.2, 4.8, 3.2)
	addLantern(p, -11.5, 0, -11.5, 4.4)
	addLantern(p, 11.5, 0, 11.5, 4.4)
	addPadCue(p, -11, 0, 16, 4.0)
	addPadCue(p, 11, 0, -16, 4.0)
	return {
		id = "t3_a08",
		tier = 3,
		style = "belfry",
		role = "any",
		name = "Lancet Nave Passage",
		parts = p,
		sockets = { { 0, 0.2, 0 }, { -21, 16.4, 0 }, { 21, 16.4, 0 } },
		anchors = {},
		pads = {
			{ p = { -11, 0.2, 16 }, to = { -21, 16.6, 10 }, T = 0.72 },
			{ p = { 11, 0.2, -16 }, to = { 21, 16.6, -10 }, T = 0.72 },
		},
		landing = { 0, 1.0, 14 },
	}
end

local function make_t3_a09()
	local p = {}
	addFloor(p, "slate", "dark", 0, 34)
	-- Center brass floor ring marking the hollow shaft atrium
	cyl(p, 0.22, 12.6, 0, 0.11, 0, "y", "stone")
	cyl(p, 0.34, 7.2, 0, 0.17, 0, "y", "gold")
	-- Central Hollow Belfry Shaft (4 piers outside +-7.8 -> 15.6-wide clear passage all 4 ways!)
	box(p, -11.2, -7.8, 0, 22, -11.2, -7.8, "dark")
	box(p, 7.8, 11.2, 0, 22, -11.2, -7.8, "dark")
	box(p, -11.2, -7.8, 0, 22, 7.8, 11.2, "dark")
	box(p, 7.8, 11.2, 0, 22, 7.8, 11.2, "dark")
	-- Top Crown Belfry Deck at +20 studs (bottom=18.4, completely clear above Y=14!)
	box(p, -11.5, 11.5, 18.4, 20.0, -11.5, 11.5, "slate")
	box(p, -11.8, 11.8, 19.6, 20.5, -11.8, -10.8, "gold")
	box(p, -11.8, 11.8, 19.6, 20.5, 10.8, 11.8, "gold")
	box(p, -11.8, -10.8, 19.6, 20.5, -10.8, 10.8, "gold")
	box(p, 10.8, 11.8, 19.6, 20.5, -10.8, 10.8, "gold")
	-- Hanging glowing lantern core high inside the hollow shaft (Y=15.8..18.4, non-solid!)
	box(p, -0.4, 0.4, 16.8, 18.4, -0.4, 0.4, "steel")
	add(p, 2.2, 2.2, 2.2, 0, 15.8, 0, "lantern")
	-- Corner pinnacle turret spires crowning the belfry corners
	box(p, -11.4, -8.2, 20.5, 25.0, -11.4, -8.2, "slate")
	ball(p, 2.0, -9.8, 26.2, -9.8, "gold")
	box(p, 8.2, 11.4, 20.5, 25.0, -11.4, -8.2, "slate")
	ball(p, 2.0, 9.8, 26.2, -9.8, "gold")
	box(p, 8.2, 11.4, 20.5, 25.0, 8.2, 11.4, "slate")
	ball(p, 2.0, 9.8, 26.2, 9.8, "gold")
	box(p, -11.4, -8.2, 20.5, 25.0, 8.2, 11.4, "slate")
	ball(p, 2.0, -9.8, 26.2, 9.8, "gold")
	-- Spiral cantilevered climbing ledges wrapping the shaft up to +15 (leading to +20 crown!)
	-- Step 1 (SE corner, top=5.0)
	box(p, 11.2, 22, 3.8, 5.0, 11.5, 20.5, "stone")
	box(p, 11.2, 22.3, 4.7, 5.2, 20.0, 20.8, "gold")
	-- Step 2 (NE corner, top=10.0)
	box(p, 11.2, 22, 8.8, 10.0, -20.5, -11.5, "stone")
	box(p, 11.2, 22.3, 9.7, 10.2, -20.8, -20.0, "gold")
	-- Step 3 (NW corner, top=15.0)
	box(p, -22, -11.2, 13.8, 15.0, -20.5, -11.5, "stone")
	box(p, -22.3, -11.2, 14.7, 15.2, -20.8, -20.0, "gold")
	-- Support brackets anchoring ledges visually to shaft
	box(p, 11.2, 14.5, 0, 3.8, 12.0, 14.5, "steel")
	box(p, 11.2, 14.5, 0, 8.8, -14.5, -12.0, "steel")
	box(p, -14.5, -11.2, 0, 13.8, -14.5, -12.0, "steel")
	-- SW corner planter + lanterns + boost pads
	addPlanter(p, -23, 0, 23)
	addLantern(p, -16, 0, 16, 4.2)
	addLantern(p, 19, 5.0, 18, 2.8)
	addLantern(p, 19, 10.0, -18, 2.8)
	addPadCue(p, -19, 0, 18, 4.2)
	addPadCue(p, 16.5, 5.0, 15.5, 3.8)
	addPadCue(p, 16.5, 10.0, -16, 3.8)
	return {
		id = "t3_a09",
		tier = 3,
		style = "belfry",
		role = "any",
		name = "Stepped Belfry Shaft",
		parts = p,
		sockets = { { 0, 0.54, 0 }, { 0, 20.2, 0 }, { -16.6, 15.2, -16 } },
		anchors = {},
		pads = {
			{ p = { -19, 0.2, 18 }, to = { -6, 20.5, 6 }, T = 0.85 },
			{ p = { 16.5, 5.2, 15.5 }, to = { 16.5, 10.5, -16 }, T = 0.72 },
			{ p = { 16.5, 10.2, -16 }, to = { -16.6, 15.5, -16 }, T = 0.72 },
		},
		landing = { 0, 1.0, 18 },
	}
end

local function make_t3_a10()
	local p = {}
	addFloor(p, "stone", "slate", 0, 34)
	-- SE Mini Brass Bell-Casting Hearth & Chimney Flue
	box(p, 13, 27, 0, 1.4, 13, 27, "dark")
	box(p, 16, 27, 1.4, 7.6, 20, 27, "dark")
	box(p, 18, 25, 7.6, 21.0, 21, 26.5, "slate")
	box(p, 17.6, 25.4, 14.0, 14.8, 20.6, 26.9, "steel")
	box(p, 17.6, 25.4, 20.4, 21.6, 20.6, 26.9, "gold")
	-- Glowing molten brass crucible inside hearth mouth (non-solid amber core)
	box(p, 18.2, 24.8, 1.4, 4.6, 18.8, 20.4, "lantern")
	box(p, 17.6, 25.4, 4.6, 5.4, 18.2, 20.6, "steel")
	-- Freshly cast upright mini bronze bell cooling on wooden foundry bench
	box(p, 13.8, 19.2, 1.4, 3.0, 13.8, 17.2, "wood")
	cyl(p, 2.2, 2.6, 16.5, 4.1, 15.5, "y", "gold")
	cyl(p, 0.8, 3.4, 16.5, 3.4, 15.5, "y", "gold")
	-- NW Elevated Crane Balcony (open steel legs, top Y=13.5)
	box(p, -27, -12, 12.1, 13.5, -27, -12, "wood")
	box(p, -27.2, -11.8, 13.5, 14.0, -27.2, -26.2, "steel")
	box(p, -27, -25, 0, 12.1, -27, -25, "steel")
	box(p, -14, -12, 0, 12.1, -27, -25, "steel")
	box(p, -27, -25, 0, 12.1, -14, -12, "steel")
	box(p, -14, -12, 0, 12.1, -14, -12, "steel")
	-- Foundry Jib Crane mounted on crane balcony extending inward over central court
	box(p, -22.2, -19.8, 13.5, 29.0, -22.2, -19.8, "steel")
	add(p, 19.6, 1.6, 1.6, -12.75, 26.1, -16.65, "steel", { r = { 0, -27.8, 4.5 } })
	box(p, -4.8, -4.2, 20.6, 27.6, -12.6, -12.0, "steel")
	-- Suspended newly cast bronze bell clear above Y=14!
	cyl(p, 2.8, 3.4, -4.5, 19.0, -12.3, "y", "gold")
	cyl(p, 1.0, 4.4, -4.5, 17.2, -12.3, "y", "gold")
	-- NE Elevated Brass Inspection Perch (top Y=15.0)
	box(p, 13, 27, 13.6, 15.0, -27, -13, "slate")
	box(p, 13, 15, 0, 13.6, -27, -25, "dark")
	box(p, 25, 27, 0, 13.6, -27, -25, "dark")
	box(p, 25, 27, 0, 13.6, -15, -13, "dark")
	addRail(p, 13, 27, 15.0, -13.6, -13, "gold")
	-- SW Ingot/crate loading apron counterweight
	box(p, -26, -14, 0, 1.2, 14, 26, "slate")
	box(p, -24.5, -20.5, 1.2, 3.6, 20.5, 24.5, "wood")
	box(p, -19.2, -15.4, 1.2, 2.4, 21.0, 24.0, "gold")
	addPlanter(p, -23.5, 1.2, 16.5)
	-- Lanterns & boost pads
	addLantern(p, -14.5, 1.2, 14.5, 4.0)
	addLantern(p, 14.5, 15.0, -25.5, 3.0)
	addLantern(p, -13.5, 13.5, -25.5, 3.0)
	addPadCue(p, -19.5, 0, 11.5, 4.0)
	addPadCue(p, 19.5, 0, -10.5, 4.0)
	return {
		id = "t3_a10",
		tier = 3,
		style = "belfry",
		role = "any",
		name = "Foundry Chime Court",
		parts = p,
		sockets = { { 0, 0.2, 0 }, { -19.5, 13.7, -19.5 }, { 20, 15.2, -20 } },
		anchors = {},
		pads = {
			{ p = { -19.5, 0.2, 11.5 }, to = { -19.5, 14.0, -19.5 }, T = 0.78 },
			{ p = { 19.5, 0.2, -10.5 }, to = { 20, 15.5, -20 }, T = 0.75 },
		},
		landing = { 0, 1.0, -14 },
	}
end

local function make_t3_a11()
	local p = {}
	addFloor(p, "stone", "slate", 0, 34)
	-- Monumental Rose-Window Arch piers framing N crossing (outside N port |X|<=7!)
	box(p, -13.5, -9.8, 0, 31, -22.5, -18.5, "dark")
	box(p, 9.8, 13.5, 0, 31, -22.5, -18.5, "dark")
	box(p, -14, 14, 14.6, 16.0, -22.8, -18.2, "slate")
	box(p, -14, 14, 30.8, 32.4, -22.8, -18.2, "slate")
	box(p, -14.4, 14.4, 32.4, 33.2, -23.2, -17.8, "gold")
	-- Ornate vertical brass-and-glass Rose Wheel centered high at (0, 23.4, -20.5)
	cyl(p, 1.4, 15.0, 0, 23.4, -20.5, "z", "gold")
	cyl(p, 0.8, 13.2, 0, 23.4, -20.5, "z", "glass", { tr = 0.42 })
	cyl(p, 1.6, 4.4, 0, 23.4, -20.5, "z", "gold")
	ball(p, 2.2, 0, 23.4, -20.5, "lantern")
	-- 8 radial spokes (4 crossed brass bars, layered depth & height to prevent z-fighting)
	add(p, 0.8, 13.4, 1.2, 0, 23.4, -20.5, "gold")
	add(p, 13.4, 0.8, 1.1, 0, 23.4, -20.5, "gold")
	add(p, 0.76, 13.2, 0.9, 0, 23.4, -20.5, "gold", { r = { 0, 0, 45 } })
	add(p, 0.76, 12.8, 0.75, 0, 23.4, -20.5, "gold", { r = { 0, 0, -45 } })
	-- Twin Jump Wings flanking W and E sides of the rose arch (top Y=12.6)
	box(p, -28.5, -13.5, 11.2, 12.6, -24.5, -10.5, "slate")
	box(p, -28.5, -26.2, 0, 11.2, -24.5, -22.2, "steel")
	box(p, -28.5, -26.2, 0, 11.2, -12.8, -10.5, "steel")
	box(p, -28.8, -13.2, 12.6, 13.2, -11.2, -10.2, "gold")
	box(p, 13.5, 28.5, 11.2, 12.6, -24.5, -10.5, "slate")
	box(p, 26.2, 28.5, 0, 11.2, -24.5, -22.2, "steel")
	box(p, 26.2, 28.5, 0, 11.2, -12.8, -10.5, "steel")
	box(p, 13.2, 28.8, 12.6, 13.2, -11.2, -10.2, "gold")
	-- South flanking terrace shrines for jump launch framing
	box(p, -26.5, -13.5, 0, 1.6, 13.5, 26.5, "stone")
	box(p, 13.5, 26.5, 0, 1.6, 13.5, 26.5, "stone")
	addPlanter(p, -23.5, 1.6, 23.5)
	addPlanter(p, 23.5, 1.6, 23.5)
	-- Accent floor strips + spire finial balls + lanterns
	box(p, -8.3, -7.7, 0, 0.12, -18, -10, "accent", { tr = 0.3 })
	box(p, 7.7, 8.3, 0, 0.12, -18, -10, "accent", { tr = 0.3 })
	ball(p, 2.0, -11.6, 34.4, -20.5, "gold")
	ball(p, 2.0, 11.6, 34.4, -20.5, "gold")
	addLantern(p, -12, 0, 12, 4.4)
	addLantern(p, 12, 0, 12, 4.4)
	addLantern(p, -26, 12.6, -22, 3.0)
	addLantern(p, 26, 12.6, -22, 3.0)
	-- Twin launch boost pads
	addPadCue(p, -19.5, 1.6, 19.5, 4.2)
	addPadCue(p, 19.5, 1.6, 19.5, 4.2)
	return {
		id = "t3_a11",
		tier = 3,
		style = "belfry",
		role = "any",
		name = "Rose-Window Terrace",
		parts = p,
		sockets = { { 0, 0.2, 12 }, { -21, 12.8, -17.5 }, { 21, 12.8, -17.5 } },
		anchors = {},
		pads = {
			{ p = { -19.5, 1.8, 19.5 }, to = { -21, 13.0, -17.5 }, T = 0.78 },
			{ p = { 19.5, 1.8, 19.5 }, to = { 21, 13.0, -17.5 }, T = 0.78 },
		},
		landing = { 0, 1.0, 2 },
	}
end

local function make_t3_a12()
	local p = {}
	addFloor(p, "slate", "dark", 0, 34)
	-- Wide stone main plaza cross runner
	box(p, -7, 7, 0, 0.16, -24, 24, "stone")
	-- NW Fortified Watchtower Bastion (solid plinth [-28..-12, -28..-12], top Y=16.0)
	box(p, -28, -12, 0, 16.0, -28, -12, "dark")
	box(p, -28.4, -11.6, 15.6, 16.4, -28.4, -11.6, "slate")
	-- Recessed glowing amber slit windows on tower faces
	add(p, 1.0, 5.2, 0.6, -16, 8.5, -11.9, "lantern")
	add(p, 0.6, 5.2, 1.0, -11.9, 8.5, -16, "lantern")
	-- Crenellated merlons around bastion parapet rim
	box(p, -28.4, -25.4, 16.4, 18.6, -12.8, -11.4, "stone")
	box(p, -22.2, -19.2, 16.4, 18.6, -12.8, -11.4, "stone")
	box(p, -14.8, -11.6, 16.4, 18.6, -12.8, -11.4, "stone")
	box(p, -12.8, -11.4, 16.4, 18.6, -28.4, -25.4, "stone")
	box(p, -12.8, -11.4, 16.4, 18.6, -15.8, -12.8, "stone")
	-- Corner Beacon Lantern Cage crowning NW watchtower (top Y=33.4)
	box(p, -27, -19, 16.4, 20.6, -27, -19, "slate")
	box(p, -26.8, -25.6, 20.6, 27.6, -26.8, -25.6, "steel")
	box(p, -20.4, -19.2, 20.6, 27.6, -26.8, -25.6, "steel")
	box(p, -26.8, -25.6, 20.6, 27.6, -20.4, -19.2, "steel")
	box(p, -20.4, -19.2, 20.6, 27.6, -20.4, -19.2, "steel")
	ball(p, 4.4, -23, 24.0, -23, "lantern")
	box(p, -27.4, -18.6, 27.6, 29.2, -27.4, -18.6, "dark")
	cyl(p, 3.2, 6.2, -23, 30.8, -23, "y", "gold")
	ball(p, 1.6, -23, 33.0, -23, "gold")
	-- High Rampart Walk bridging NW Bastion across N port to NE Bartizan (bottom=14.6 > 14!)
	box(p, -12, 14, 14.6, 16.0, -24.5, -15.5, "slate")
	addRail(p, -12, 14, 16.0, -24.5, -23.7, "stone")
	addRail(p, -12, 14, 16.0, -16.3, -15.5, "stone")
	box(p, -12, 14, 14.6, 15.0, -15.4, -15.0, "accent", { tr = 0.25 })
	-- NE Corner Turret Bartizan Deck (top Y=16.0)
	box(p, 14, 28, 14.6, 16.0, -28, -14, "slate")
	box(p, 14, 16.5, 0, 14.6, -28, -25.5, "dark")
	box(p, 25.5, 28, 0, 14.6, -28, -25.5, "dark")
	box(p, 25.5, 28, 0, 14.6, -16.5, -14, "dark")
	box(p, 14, 28.4, 16.0, 16.6, -28.4, -27.2, "gold")
	-- SE Courtyard guard terrace + SW cypress shrine counterweight
	box(p, 14, 27, 0, 1.8, 14, 27, "stone")
	box(p, -26, -14, 0, 1.4, 14, 26, "stone")
	addPlanter(p, -21, 1.4, 21)
	addLantern(p, 15.5, 1.8, 15.5, 4.2)
	addLantern(p, 26, 16.0, -15.5, 3.0)
	-- Watchtower & rampart leap boost pads
	addPadCue(p, -18, 0, 11.5, 4.0)
	addPadCue(p, 21, 1.8, 20.5, 4.2)
	return {
		id = "t3_a12",
		tier = 3,
		style = "belfry",
		role = "any",
		name = "Watchtower Parapet",
		parts = p,
		sockets = { { 0, 0.36, 10 }, { -16.2, 16.6, -16.2 }, { 21, 16.2, -21 } },
		anchors = {},
		pads = {
			{ p = { -18, 0.2, 11.5 }, to = { -16.2, 16.9, -16.2 }, T = 0.78 },
			{ p = { 21, 2.0, 20.5 }, to = { 21, 16.5, -21 }, T = 0.85 },
		},
		landing = { 0, 1.16, 0 },
	}
end

return {
	make_t3_a01(),
	make_t3_a02(),
	make_t3_a03(),
	make_t3_a04(),
	make_t3_a05(),
	make_t3_a06(),
	make_t3_a07(),
	make_t3_a08(),
	make_t3_a09(),
	make_t3_a10(),
	make_t3_a11(),
	make_t3_a12(),
}
