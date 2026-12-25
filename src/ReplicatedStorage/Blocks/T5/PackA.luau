-- Pure-data modular block presets: Tier 5 (Fractured Sun-Astrolabe) Pack A
-- Contains 10 unique presets (t5_a01..t5_a10) tuned for Apex movement (long grapple, reset-leap, dash-cancel).
-- Coordinate frame: X,Z in [-34, 34] (cardinal ports N/S/E/W flat at Y=0, unobstructed to Y=14), Y in [-6, 38].
-- Compatible with both Luau and Lua 5.1/LuaJIT for static validation.

local function r2(v)
	local x = math.floor(v * 100 + 0.5) / 100
	if x == 0 then
		return 0
	end
	return x
end

local NON_SOLID = {
	water = true,
	leaf = true,
	glass = true,
	lantern = true,
	accent = true,
}

local function pt(sx, sy, sz, px, py, pz, m, opts)
	local o = opts or {}
	local t = {
		sz = { r2(sx), r2(sy), r2(sz) },
		p = { r2(px), r2(py), r2(pz) },
		m = m,
	}
	if o.r and (o.r[1] ~= 0 or o.r[2] ~= 0 or o.r[3] ~= 0) then
		t.r = { r2(o.r[1]), r2(o.r[2]), r2(o.r[3]) }
	end
	if o.s and o.s ~= "Block" then
		t.s = o.s
	end
	local c = o.c
	if c == nil then
		if NON_SOLID[m] then
			c = false
		else
			c = true
		end
	end
	if c == false then
		t.c = false
	end
	if o.tr and o.tr ~= 0 then
		t.tr = r2(o.tr)
	end
	return t
end

local function anchorNode(parts, anchors, x, y, z)
	table.insert(parts, pt(3.0, 3.0, 3.0, x, y, z, "anchor", { s = "Ball", c = true }))
	table.insert(anchors, { r2(x), r2(y), r2(z) })
end

local function crossBase(parts, avenueMat, cornerMat, keelMat)
	-- Zero-overlap cross avenues (width 20, top=0) + notched corner bays (extent +-32, ports project to +-34)
	table.insert(parts, pt(20, 4, 68, 0, -2, 0, avenueMat))
	table.insert(parts, pt(24, 4, 20, -22, -2, 0, avenueMat))
	table.insert(parts, pt(24, 4, 20, 22, -2, 0, avenueMat))
	local cs = { { -21, -21 }, { 21, -21 }, { -21, 21 }, { 21, 21 } }
	for _, sc in ipairs(cs) do
		table.insert(parts, pt(22, 4, 22, sc[1], -2, sc[2], cornerMat))
	end
	-- Recessed structural underside keel (Y in [-6, -4])
	table.insert(parts, pt(44, 2, 44, 0, -5, 0, keelMat))
end

local function lanternPost(parts, x, z, shaftH)
	local h = shaftH or 6.4
	table.insert(parts, pt(3.0, 1.4, 3.0, x, 0.7, z, "dark"))
	table.insert(parts, pt(1.1, h, 1.1, x, 1.4 + h * 0.5, z, "gold"))
	table.insert(parts, pt(2.2, 2.2, 2.2, x, 1.4 + h + 1.1, z, "lantern", { s = "Ball" }))
end

local function atan2(y, x)
	if x > 0 then
		return math.atan(y / x)
	elseif x < 0 and y >= 0 then
		return math.atan(y / x) + math.pi
	elseif x < 0 and y < 0 then
		return math.atan(y / x) - math.pi
	elseif x == 0 and y > 0 then
		return math.pi * 0.5
	elseif x == 0 and y < 0 then
		return -math.pi * 0.5
	end
	return 0
end

local function strut(parts, p1, p2, tx, tz, m, opts)
	local dx = p2[1] - p1[1]
	local dy = p2[2] - p1[2]
	local dz = p2[3] - p1[3]
	local len = math.sqrt(dx * dx + dy * dy + dz * dz)
	if len < 0.05 then
		return
	end
	local ndx, ndy, ndz = dx / len, dy / len, dz / len
	if ndy > 1 then ndy = 1 elseif ndy < -1 then ndy = -1 end
	local tilt = math.deg(math.acos(ndy))
	local yaw = 0
	if math.abs(ndy) < 0.9995 then
		yaw = math.deg(atan2(ndz, -ndx))
	end
	local o = {}
	if opts then
		for k, v in pairs(opts) do o[k] = v end
	end
	o.r = { 0, yaw, tilt }
	table.insert(parts, pt(tx, len, tz, (p1[1] + p2[1]) * 0.5, (p1[2] + p2[2]) * 0.5, (p1[3] + p2[3]) * 0.5, m, o))
end

local function diagArch(parts, cx, cy, cz, radius, yawDeg, t1Deg, t2Deg, n, thick, depth, m, opts)
	local yaw = math.rad(yawDeg)
	local cyw, syw = math.cos(yaw), math.sin(yaw)
	local step = (t2Deg - t1Deg) / n
	local chord = 2 * radius * math.sin(math.rad(math.abs(step)) * 0.5) * 1.10
	for i = 0, n - 1 do
		local td = t1Deg + step * (i + 0.5)
		local tr = math.rad(td)
		local u = radius * math.cos(tr)
		local v = radius * math.sin(tr)
		local o = {}
		if opts then
			for k, val in pairs(opts) do o[k] = val end
		end
		o.r = { 0, yawDeg, td }
		table.insert(parts, pt(thick, chord, depth, cx + u * cyw, cy + v, cz - u * syw, m, o))
	end
end

local function tiltedRing(parts, cx, cy, cz, radius, tiltXDeg, n, thick, height, m, opts)
	local tx = math.rad(tiltXDeg)
	local ctx, stx = math.cos(tx), math.sin(tx)
	local step = 360 / n
	local segLen = 2 * radius * math.sin(math.rad(step * 0.5)) * 1.09
	for i = 0, n - 1 do
		local td = step * i
		local tr = math.rad(td)
		local rx0 = radius * math.cos(tr)
		local rz0 = radius * math.sin(tr)
		local o = {}
		if opts then
			for k, val in pairs(opts) do o[k] = val end
		end
		o.r = { tiltXDeg, -td, 0 }
		table.insert(parts, pt(thick, height, segLen, cx + rx0, cy - rz0 * stx, cz + rz0 * ctx, m, o))
	end
end

local function padDisc(parts, x, y, z)
	table.insert(parts, pt(0.24, 5.4, 5.4, x, y, z, "accent", { s = "Cyl", r = { 0, 0, 90 } }))
end

local blocks = {}

-- 1. Sundial Terrace
do
	local parts, anchors = {}, {}
	crossBase(parts, "sand", "dark", "slate")
	-- Central inlaid dark-marble & gold 12-hour sundial face (non-collidable relief over Y=0 floor)
	table.insert(parts, pt(0.14, 29, 29, 0, 0.07, 0, "gold", { s = "Cyl", r = { 0, 0, 90 } }))
	table.insert(parts, pt(0.18, 25.4, 25.4, 0, 0.09, 0, "dark", { s = "Cyl", r = { 0, 0, 90 } }))
	for i = 0, 11 do
		local deg = i * 30
		local rad = math.rad(deg)
		local major = (i % 3 == 0)
		local len = major and 4.2 or 2.6
		local rMid = major and 10.6 or 11.4
		local w = major and 0.9 or 0.55
		table.insert(parts, pt(len, 0.22, w, rMid * math.cos(rad), 0.11, rMid * math.sin(rad), major and "accent" or "gold", { r = { 0, -deg, 0 } }))
	end
	-- Central angled gnomon plinth & blade
	table.insert(parts, pt(4.4, 1.2, 4.4, 0, 0.6, 0, "dark"))
	table.insert(parts, pt(0.9, 13.5, 3.8, 0, 6.8, 2.2, "gold", { r = { -28, 0, 0 } }))
	table.insert(parts, pt(0.3, 12.2, 0.8, 0, 7.0, 1.0, "accent", { r = { -28, 0, 0 } }))
	-- Three corner obelisks (NW, SW, SE)
	local obs = { { -24.5, -24.5 }, { -24.5, 24.5 }, { 24.5, 24.5 } }
	for _, oc in ipairs(obs) do
		local ox, oz = oc[1], oc[2]
		table.insert(parts, pt(4.6, 2.0, 4.6, ox, 1.0, oz, "dark"))
		table.insert(parts, pt(2.8, 10.5, 2.8, ox, 7.25, oz, "slate"))
		table.insert(parts, pt(3.3, 0.7, 3.3, ox, 12.6, oz, "gold"))
		table.insert(parts, pt(1.9, 2.4, 1.9, ox, 14.15, oz, "lantern"))
	end
	-- Raised NE Solar Altar (top = 13.0)
	table.insert(parts, pt(13, 2.0, 13, 18, 12.0, -18, "dark"))
	table.insert(parts, pt(13.8, 0.55, 13.8, 18, 11.1, -18, "gold"))
	table.insert(parts, pt(1.8, 11.0, 1.8, 13.5, 5.5, -22.5, "gold"))
	table.insert(parts, pt(1.8, 11.0, 1.8, 22.5, 5.5, -13.5, "gold"))
	table.insert(parts, pt(0.8, 6.2, 6.2, 22.4, 16.5, -22.4, "gold", { s = "Cyl", r = { 0, -45, 0 } }))
	table.insert(parts, pt(1.1, 3.2, 3.2, 22.4, 16.5, -22.4, "lantern", { s = "Ball" }))
	-- Raised SW Equinox Step Balcony (top = 7.4)
	table.insert(parts, pt(9.0, 1.4, 9.0, -16, 6.7, 16, "slate"))
	table.insert(parts, pt(9.6, 0.45, 9.6, -16, 6.0, 16, "gold"))
	table.insert(parts, pt(1.4, 6.0, 1.4, -16, 3.0, 16, "dark"))
	-- Boost pad SE -> NE Solar Altar + central overhead grapple anchor
	padDisc(parts, 17, 0.12, 17)
	anchorNode(parts, anchors, 0, 22.5, -5)

	table.insert(blocks, {
		id = "t5_a01",
		tier = 5,
		style = "astrolabe",
		role = "any",
		name = "Sundial Terrace",
		parts = parts,
		sockets = {
			{ 0, 0.2, 13.5 },
			{ 18, 13.2, -18 },
			{ -16, 7.6, 16 },
		},
		anchors = anchors,
		pads = {
			{ p = { 17, 0.2, 17 }, to = { 18, 13.2, -18 }, T = 0.80 },
		},
		landing = { 0, 1.0, 21.5 },
	})
end

-- 2. Meridian Arch Court
do
	local parts, anchors = {}, {}
	crossBase(parts, "sand", "slate", "dark")
	-- Central inlaid star medallion
	table.insert(parts, pt(0.16, 20, 20, 0, 0.08, 0, "gold", { s = "Cyl", r = { 0, 0, 90 } }))
	table.insert(parts, pt(0.20, 16, 16, 0, 0.10, 0, "dark", { s = "Cyl", r = { 0, 0, 90 } }))
	-- Four diagonal footing pedestals where the intersecting arches land
	local foots = { { -18.5, -18.5 }, { 18.5, -18.5 }, { -18.5, 18.5 }, { 18.5, 18.5 } }
	for _, fc in ipairs(foots) do
		table.insert(parts, pt(5.4, 2.0, 5.4, fc[1], 1.0, fc[2], "dark"))
		table.insert(parts, pt(6.0, 0.6, 6.0, fc[1], 2.2, fc[2], "gold"))
		table.insert(parts, pt(1.8, 1.8, 1.8, fc[1] * 1.13, 3.3, fc[2] * 1.13, "lantern", { s = "Ball" }))
	end
	-- Twin sweeping intersecting diagonal golden half-arches
	diagArch(parts, 0, 1.2, 0, 26.2, 45, 8, 172, 9, 1.9, 2.6, "gold")
	diagArch(parts, 0, 1.2, 0, 26.2, -45, 8, 172, 9, 1.9, 2.6, "gold")
	-- Crown boss at intersection apex (Y ~ 27.4)
	table.insert(parts, pt(1.6, 6.8, 6.8, 0, 27.4, 0, "gold", { s = "Cyl", r = { 0, 0, 90 } }))
	table.insert(parts, pt(3.2, 3.2, 3.2, 0, 29.8, 0, "lantern", { s = "Ball" }))
	-- North & South elevated floating crown balconies (bottom = 14.2 > Y=14 clearance, top = 16.0)
	for _, zPos in ipairs({ -15, 15 }) do
		table.insert(parts, pt(11.0, 1.8, 9.6, 0, 15.1, zPos, "dark"))
		table.insert(parts, pt(11.8, 0.5, 10.4, 0, 14.1, zPos, "gold"))
		table.insert(parts, pt(9.2, 0.2, 0.5, 0, 16.05, zPos, "accent"))
	end
	anchorNode(parts, anchors, 0, 20.5, 0)

	table.insert(blocks, {
		id = "t5_a02",
		tier = 5,
		style = "astrolabe",
		role = "any",
		name = "Meridian Arch Court",
		parts = parts,
		sockets = {
			{ 0, 0.2, 0 },
			{ 0, 16.2, -15 },
			{ 0, 16.2, 15 },
		},
		anchors = anchors,
		landing = { 0, 1.0, 22 },
	})
end

-- 3. Celestial Bridge Gate
do
	local parts, anchors = {}, {}
	crossBase(parts, "sand", "dark", "slate")
	-- Twin monumental gilded portal pylons framing the N-S avenue at Z = -16 and Z = +16
	for _, gz in ipairs({ -16, 16 }) do
		for _, gx in ipairs({ -12, 12 }) do
			table.insert(parts, pt(5.0, 2.4, 5.0, gx, 1.2, gz, "dark"))
			table.insert(parts, pt(3.6, 21.0, 3.6, gx, 12.9, gz, "slate"))
			table.insert(parts, pt(4.3, 0.9, 4.3, gx, 23.4, gz, "gold"))
			table.insert(parts, pt(0.5, 16.0, 0.8, gx + (gx > 0 and -1.85 or 1.85), 13.0, gz, "accent"))
		end
		-- Lintel architrave beam & amber solar crest well above Y=14
		table.insert(parts, pt(29.0, 2.2, 4.0, 0, 24.9, gz, "gold"))
		table.insert(parts, pt(16.0, 1.8, 3.2, 0, 26.9, gz, "dark"))
		table.insert(parts, pt(3.4, 3.4, 3.4, 0, 29.5, gz, "lantern", { s = "Ball" }))
	end
	-- Elevated starlight walkway connecting the twin gates (bottom = 14.3, top = 15.3)
	table.insert(parts, pt(8.8, 1.0, 39.0, 0, 14.8, 0, "dark"))
	table.insert(parts, pt(0.6, 1.2, 39.2, -4.5, 14.8, 0, "gold"))
	table.insert(parts, pt(0.6, 1.2, 39.2, 4.5, 14.8, 0, "gold"))
	table.insert(parts, pt(0.4, 0.2, 38.0, -3.5, 15.4, 0, "accent"))
	table.insert(parts, pt(0.4, 0.2, 38.0, 3.5, 15.4, 0, "accent"))
	table.insert(parts, pt(0.35, 2.4, 34.0, -4.4, 16.5, 0, "glass", { tr = 0.45 }))
	table.insert(parts, pt(0.35, 2.4, 34.0, 4.4, 16.5, 0, "glass", { tr = 0.45 }))
	-- Four flanking amber braziers outside cardinal port corridors
	local bzs = { { -13.5, -23.5 }, { 13.5, -23.5 }, { -13.5, 23.5 }, { 13.5, 23.5 } }
	for _, bc in ipairs(bzs) do
		lanternPost(parts, bc[1], bc[2], 5.6)
	end
	-- Launch pads onto elevated walkway + twin portal grapple nodes
	padDisc(parts, -19.5, 0.12, 16)
	padDisc(parts, 19.5, 0.12, -16)
	anchorNode(parts, anchors, 0, 20.4, -16)
	anchorNode(parts, anchors, 0, 20.4, 16)

	table.insert(blocks, {
		id = "t5_a03",
		tier = 5,
		style = "astrolabe",
		role = "any",
		name = "Celestial Bridge Gate",
		parts = parts,
		sockets = {
			{ 0, 15.5, 0 },
			{ 0, 15.5, -13.5 },
			{ 19.5, 0.2, 19.5 },
		},
		anchors = anchors,
		pads = {
			{ p = { -19.5, 0.2, 16 }, to = { 0, 15.5, 13.5 }, T = 0.75 },
			{ p = { 19.5, 0.2, -16 }, to = { 0, 15.5, -13.5 }, T = 0.75 },
		},
		landing = { 0, 1.0, 23 },
	})
end

-- 4. Orrery Pedestal
do
	local parts, anchors = {}, {}
	crossBase(parts, "sand", "slate", "dark")
	-- Stepped marble dais (axis-aligned for exact collision parity)
	table.insert(parts, pt(18.0, 1.2, 18.0, 0, 0.6, 0, "dark"))
	table.insert(parts, pt(13.0, 1.2, 13.0, 0, 1.8, 0, "sand"))
	table.insert(parts, pt(0.18, 17.2, 17.2, 0, 1.26, 0, "gold", { s = "Cyl", r = { 0, 0, 90 } }))
	-- Central brass sun pedestal & glowing amber sun-gem
	table.insert(parts, pt(3.0, 9.2, 3.0, 0, 7.0, 0, "dark"))
	table.insert(parts, pt(5.6, 5.6, 5.6, 0, 14.5, 0, "lantern", { s = "Ball" }))
	-- Tilted ecliptic brass planetary ring (R=10.5, 10 segments)
	tiltedRing(parts, 0, 14.5, 0, 10.5, 28, 10, 0.6, 0.6, "gold")
	-- Vertical meridian brass ring in X-Y plane (R=11.6, 10 segments)
	diagArch(parts, 0, 14.5, 0, 11.6, 0, 0, 360, 10, 0.55, 0.55, "gold")
	-- Orbiting planetary spheres (decorative non-solid)
	table.insert(parts, pt(2.2, 2.2, 2.2, 10.5, 14.5, 0, "gold", { s = "Ball", c = false }))
	table.insert(parts, pt(1.9, 1.9, 1.9, -7.4, 18.0, -6.5, "glass", { s = "Ball", c = false, tr = 0.3 }))
	table.insert(parts, pt(1.7, 1.7, 1.7, 0, 26.1, 0, "accent", { s = "Ball", c = false }))
	-- Two heroic elevated solar balcony shards (NE top=14.5, SW top=17.5)
	local decks = { { 19, 13.8, -19, 13.0 }, { -19, 16.8, 19, 16.0 } }
	for _, d in ipairs(decks) do
		table.insert(parts, pt(11.0, 1.4, 11.0, d[1], d[2], d[3], "dark"))
		table.insert(parts, pt(11.8, 0.5, 11.8, d[1], d[2] - 0.9, d[3], "gold"))
		table.insert(parts, pt(1.5, d[4], 1.5, d[1] * 1.15, d[4] * 0.5, d[3] * 1.15, "slate"))
		table.insert(parts, pt(1.8, 1.8, 1.8, d[1] * 1.15, d[2] + 1.9, d[3] * 1.15, "lantern", { s = "Ball" }))
	end
	-- NW & SE corner lantern markers
	lanternPost(parts, -22, -22, 5.2)
	lanternPost(parts, 22, 22, 5.2)
	-- Twin grapple nodes bridging the central sun to the corner decks
	anchorNode(parts, anchors, 13.5, 22.0, -13.5)
	anchorNode(parts, anchors, -13.5, 23.5, 13.5)

	table.insert(blocks, {
		id = "t5_a04",
		tier = 5,
		style = "astrolabe",
		role = "any",
		name = "Orrery Pedestal",
		parts = parts,
		sockets = {
			{ 0, 2.6, 5.2 },
			{ 19, 14.7, -19 },
			{ -19, 17.7, 19 },
		},
		anchors = anchors,
		landing = { 0, 1.0, 22.5 },
	})
end

-- 5. Equinox Spire Steps
do
	local parts, anchors = {}, {}
	crossBase(parts, "sand", "dark", "slate")
	-- Tall slender central gilded obelisk spire (apex Y=35)
	table.insert(parts, pt(5.4, 4.0, 5.4, 0, 2.0, 0, "dark"))
	table.insert(parts, pt(3.2, 25.0, 3.2, 0, 16.5, 0, "slate"))
	table.insert(parts, pt(4.2, 0.7, 4.2, 0, 10.5, 0, "gold"))
	table.insert(parts, pt(4.2, 0.7, 4.2, 0, 19.5, 0, "gold"))
	table.insert(parts, pt(4.0, 0.7, 4.0, 0, 28.5, 0, "gold"))
	table.insert(parts, pt(3.4, 3.4, 3.4, 0, 30.8, 0, "lantern", { s = "Ball" }))
	table.insert(parts, pt(1.1, 3.8, 1.1, 0, 33.8, 0, "gold"))
	-- 10 spiral ascending gilded stair slabs (R=13.8, Y top 2.0 -> 18.2)
	local midSocket = nil
	for k = 1, 10 do
		local deg = k * 30
		local rad = math.rad(deg)
		local sx = 13.8 * math.cos(rad)
		local sz = 13.8 * math.sin(rad)
		local topY = 0.2 + k * 1.8
		table.insert(parts, pt(6.8, 1.2, 6.8, sx, topY - 0.6, sz, (k % 2 == 0) and "slate" or "gold"))
		if k % 2 == 0 then
			table.insert(parts, pt(5.2, 0.35, 5.2, sx, topY - 1.35, sz, "accent"))
		end
		if k == 5 then
			midSocket = { r2(sx), r2(topY + 0.2), r2(sz) }
		end
	end
	-- Summit Crown Deck (NE, top = 20.2)
	table.insert(parts, pt(12.0, 1.4, 12.0, 13.5, 19.5, -13.5, "dark"))
	table.insert(parts, pt(12.8, 0.5, 12.8, 13.5, 18.6, -13.5, "gold"))
	table.insert(parts, pt(1.6, 18.6, 1.6, 17.5, 9.3, -17.5, "gold"))
	table.insert(parts, pt(2.0, 2.0, 2.0, 17.5, 22.0, -17.5, "lantern", { s = "Ball" }))
	-- Corner perimeter lamps (keep ring R=18..32 clear)
	local lcs = { { -24.5, -24.5 }, { 24.5, -24.5 }, { -24.5, 24.5 }, { 24.5, 24.5 } }
	for _, lc in ipairs(lcs) do
		table.insert(parts, pt(2.8, 1.2, 2.8, lc[1], 0.6, lc[2], "dark"))
		table.insert(parts, pt(1.8, 1.8, 1.8, lc[1], 2.1, lc[2], "lantern", { s = "Ball" }))
	end
	-- Ground boost pad NW -> Summit + twin grapple skip anchors
	padDisc(parts, -19.5, 0.12, -19.5)
	anchorNode(parts, anchors, 0, 25.0, 12.5)
	anchorNode(parts, anchors, -12.5, 24.0, -12.5)

	table.insert(blocks, {
		id = "t5_a05",
		tier = 5,
		style = "astrolabe",
		role = "any",
		name = "Equinox Spire Steps",
		parts = parts,
		sockets = {
			{ 13.5, 20.4, -13.5 },
			midSocket,
			{ 19.5, 0.2, 19.5 },
		},
		anchors = anchors,
		pads = {
			{ p = { -19.5, 0.2, -19.5 }, to = { 13.5, 20.4, -13.5 }, T = 0.85 },
		},
		landing = { 0, 1.0, 22.5 },
	})
end

-- 6. Eclipse Mirror Pool
do
	local parts, anchors = {}, {}
	-- Outer perimeter promenade around the recessed 32x32 mirror basin
	table.insert(parts, pt(68, 4, 18, 0, -2, -25, "sand"))
	table.insert(parts, pt(68, 4, 18, 0, -2, 25, "sand"))
	table.insert(parts, pt(18, 4, 32, -25, -2, 0, "sand"))
	table.insert(parts, pt(18, 4, 32, 25, -2, 0, "sand"))
	-- Solid cross-walk bridges & central dark-marble eclipse plinth (zero overlap, top=0)
	table.insert(parts, pt(14, 4, 14, 0, -2, 0, "dark"))
	table.insert(parts, pt(8, 4, 9, 0, -2, -11.5, "slate"))
	table.insert(parts, pt(8, 4, 9, 0, -2, 11.5, "slate"))
	table.insert(parts, pt(9, 4, 8, -11.5, -2, 0, "slate"))
	table.insert(parts, pt(9, 4, 8, 11.5, -2, 0, "slate"))
	-- Central brass eclipse trim inlays
	table.insert(parts, pt(0.16, 11.2, 11.2, 0, 0.08, 0, "gold", { s = "Cyl", r = { 0, 0, 90 } }))
	table.insert(parts, pt(0.20, 8.6, 8.6, 0, 0.10, 0, "dark", { s = "Cyl", r = { 0, 0, 90 } }))
	-- Four recessed mirror pool quadrants (dark obsidian floor + sky-tinted glass surface)
	local qcs = { { -10.5, -10.5 }, { 10.5, -10.5 }, { -10.5, 10.5 }, { 10.5, 10.5 } }
	for _, qc in ipairs(qcs) do
		table.insert(parts, pt(11.6, 1.0, 11.6, qc[1], -1.8, qc[2], "dark"))
		table.insert(parts, pt(11.4, 0.25, 11.4, qc[1], -0.35, qc[2], "glass", { tr = 0.34 }))
	end
	-- Four tall corner brass lantern beacons framing the mirror pool
	local bcs = { { -18.5, -18.5 }, { 18.5, -18.5 }, { -18.5, 18.5 }, { 18.5, 18.5 } }
	for _, bc in ipairs(bcs) do
		lanternPost(parts, bc[1], bc[2], 7.4)
	end
	-- Suspended Solar Eclipse Corona centerpiece above the pool (Y=23)
	table.insert(parts, pt(1.0, 11.4, 11.4, 0, 23.0, 0, "dark", { s = "Cyl", r = { 0, 90, 0 } }))
	table.insert(parts, pt(0.45, 14.4, 14.4, 0, 23.0, 0, "lantern", { s = "Cyl", r = { 0, 90, 0 } }))
	table.insert(parts, pt(0.25, 15.8, 15.8, 0, 23.0, 0, "accent", { s = "Cyl", r = { 0, 90, 0 }, tr = 0.22 }))
	table.insert(parts, pt(23.0, 0.55, 0.55, 0, 23.0, 0, "gold"))
	table.insert(parts, pt(0.55, 20.0, 0.55, 0, 23.0, 0, "gold"))
	-- Two cantilevered corner overlook decks (NW & SE, top = 14.2)
	local ovs = { { -23, -23 }, { 23, 23 } }
	for _, oc in ipairs(ovs) do
		table.insert(parts, pt(11.0, 1.4, 11.0, oc[1], 13.5, oc[2], "dark"))
		table.insert(parts, pt(11.6, 0.45, 11.6, oc[1], 12.6, oc[2], "gold"))
		table.insert(parts, pt(1.6, 12.6, 1.6, oc[1] * 1.13, 6.3, oc[2] * 1.13, "gold"))
	end
	-- Under-keel slab + twin boost pads + central grapple node beneath corona
	table.insert(parts, pt(44, 2, 44, 0, -4.6, 0, "slate"))
	padDisc(parts, -22.5, 0.12, 22.5)
	padDisc(parts, 22.5, 0.12, -22.5)
	anchorNode(parts, anchors, 0, 14.4, 0)

	table.insert(blocks, {
		id = "t5_a06",
		tier = 5,
		style = "astrolabe",
		role = "any",
		name = "Eclipse Mirror Pool",
		parts = parts,
		sockets = {
			{ 0, 0.2, 0 },
			{ -23, 14.4, -23 },
			{ 23, 14.4, 23 },
		},
		anchors = anchors,
		pads = {
			{ p = { -22.5, 0.2, 22.5 }, to = { -23, 14.4, -23 }, T = 0.80 },
			{ p = { 22.5, 0.2, -22.5 }, to = { 23, 14.4, 23 }, T = 0.80 },
		},
		landing = { 0, 1.0, 22.5 },
	})
end

-- 7. Zenith Balance Blade
do
	local parts, anchors = {}, {}
	crossBase(parts, "sand", "dark", "slate")
	-- Subtle ground runway inlay tracing the shadow of the soaring speed-blade
	table.insert(parts, pt(44, 0.12, 5.2, 0, 0.06, 0, "slate", { c = false }))
	table.insert(parts, pt(44, 0.18, 0.55, 0, 0.09, -2.5, "gold", { c = false }))
	table.insert(parts, pt(44, 0.18, 0.55, 0, 0.09, 2.5, "gold", { c = false }))
	-- Two A-frame blade cradle pylons straddling the E-W corridor cleanly (Z = +-12)
	for _, bx in ipairs({ -14, 14 }) do
		for _, sz in ipairs({ -12, 12 }) do
			table.insert(parts, pt(3.6, 1.4, 3.6, bx, 0.7, sz, "dark"))
			strut(parts, { bx, 1.0, sz }, { bx, 16.0, 0 }, 1.8, 2.0, "slate")
		end
		table.insert(parts, pt(2.6, 1.2, 5.6, bx, 15.8, 0, "gold"))
	end
	-- Soaring narrow golden Zenith Balance Blade (top = 17.8, bottom = 16.2 > Y=14!)
	table.insert(parts, pt(31.0, 1.6, 3.4, 0, 17.0, 0, "gold"))
	table.insert(parts, pt(30.6, 0.22, 0.75, 0, 17.88, 0, "accent"))
	table.insert(parts, pt(30.6, 1.1, 1.4, 0, 15.65, 0, "dark"))
	-- West & East blade-tip landing decks + dramatic Wedge blade prows
	table.insert(parts, pt(9.0, 1.6, 9.0, -20, 17.0, 0, "dark"))
	table.insert(parts, pt(9.6, 0.45, 9.6, -20, 16.1, 0, "gold"))
	table.insert(parts, pt(9.0, 1.6, 9.0, 20, 17.0, 0, "dark"))
	table.insert(parts, pt(9.6, 0.45, 9.6, 20, 16.1, 0, "gold"))
	table.insert(parts, pt(3.8, 1.5, 5.6, -27.2, 17.0, 0, "gold", { s = "Wedge", r = { 0, 90, 0 } }))
	table.insert(parts, pt(3.8, 1.5, 5.6, 27.2, 17.0, 0, "gold", { s = "Wedge", r = { 0, -90, 0 } }))
	-- Four corner amber lanterns
	local lcs = { { -24.5, -24.5 }, { 24.5, -24.5 }, { -24.5, 24.5 }, { 24.5, 24.5 } }
	for _, lc in ipairs(lcs) do
		lanternPost(parts, lc[1], lc[2], 5.6)
	end
	-- Launch pads onto blade tips + 3 grapple nodes soaring along the blade
	padDisc(parts, -20, 0.12, -19.5)
	padDisc(parts, 20, 0.12, 19.5)
	anchorNode(parts, anchors, -14, 24.5, -6)
	anchorNode(parts, anchors, 0, 26.0, 0)
	anchorNode(parts, anchors, 14, 24.5, 6)

	table.insert(blocks, {
		id = "t5_a07",
		tier = 5,
		style = "astrolabe",
		role = "any",
		name = "Zenith Balance Blade",
		parts = parts,
		sockets = {
			{ 0, 18.0, 0 },
			{ 20, 18.0, 0 },
			{ 0, 0.2, -19.5 },
		},
		anchors = anchors,
		pads = {
			{ p = { -20, 0.2, -19.5 }, to = { -20, 18.0, 0 }, T = 0.78 },
			{ p = { 20, 0.2, 19.5 }, to = { 20, 18.0, 0 }, T = 0.78 },
		},
		landing = { 0, 1.0, 20 },
	})
end

-- 8. Star-Chart Rotunda
do
	local parts, anchors = {}, {}
	crossBase(parts, "sand", "slate", "dark")
	-- Star-chart inlaid marble floor relief
	table.insert(parts, pt(0.14, 34, 34, 0, 0.07, 0, "gold", { s = "Cyl", r = { 0, 0, 90 } }))
	table.insert(parts, pt(0.18, 30.8, 30.8, 0, 0.09, 0, "dark", { s = "Cyl", r = { 0, 0, 90 } }))
	table.insert(parts, pt(28, 0.22, 0.45, 0, 0.11, 0, "gold", { r = { 0, 45, 0 }, c = false }))
	table.insert(parts, pt(28, 0.22, 0.45, 0, 0.11, 0, "gold", { r = { 0, -45, 0 }, c = false }))
	local stars = { { -8, -8 }, { 8, -8 }, { -8, 8 }, { 8, 8 } }
	for _, st in ipairs(stars) do
		table.insert(parts, pt(1.3, 0.35, 1.3, st[1], 0.2, st[2], "accent", { s = "Ball" }))
	end
	-- Open circular colonnade of 8 slender gold pillars (ports sit centered between pairs!)
	local colR = 20.0
	for k = 0, 7 do
		local deg = 22.5 + k * 45
		local rad = math.rad(deg)
		local cx, cz = colR * math.cos(rad), colR * math.sin(rad)
		table.insert(parts, pt(18.0, 2.0, 2.0, cx, 9.0, cz, "gold", { s = "Cyl", r = { 0, 0, 90 } }))
	end
	-- Octagonal gold entablature ring crowning the colonnade at Y = 18.6
	local midR = colR * math.cos(math.rad(22.5))
	local chord = 2 * colR * math.sin(math.rad(22.5)) * 1.08
	for k = 0, 7 do
		local deg = k * 45
		local rad = math.rad(deg)
		table.insert(parts, pt(2.0, 1.4, chord, midR * math.cos(rad), 18.6, midR * math.sin(rad), "gold", { r = { 0, -deg, 0 } }))
	end
	-- 4 soaring celestial dome meridian ribs converging on the oculus apex (Y = 31.6)
	local ribAngles = { 45, 135, 225, 315 }
	local prof = { { 18.4, 19.2 }, { 14.5, 25.0 }, { 8.4, 29.8 }, { 2.8, 31.8 } }
	for _, deg in ipairs(ribAngles) do
		local rad = math.rad(deg)
		local ca, sa = math.cos(rad), math.sin(rad)
		for i = 1, 3 do
			local p1 = { prof[i][1] * ca, prof[i][2], prof[i][1] * sa }
			local p2 = { prof[i + 1][1] * ca, prof[i + 1][2], prof[i + 1][1] * sa }
			strut(parts, p1, p2, 1.1, 1.3, "gold")
		end
	end
	-- Oculus apex ring & glowing zenith star
	table.insert(parts, pt(1.2, 6.2, 6.2, 0, 32.0, 0, "gold", { s = "Cyl", r = { 0, 0, 90 } }))
	table.insert(parts, pt(3.2, 3.2, 3.2, 0, 34.4, 0, "lantern", { s = "Ball" }))
	-- Elevated floating sanctuary platform centered inside the dome (bottom=13.5..top=15.2)
	table.insert(parts, pt(10.5, 1.4, 10.5, 0, 14.5, 0, "dark"))
	table.insert(parts, pt(11.3, 0.5, 11.3, 0, 13.7, 0, "gold"))
	-- Rim boost pad + central dome grapple anchor
	padDisc(parts, -19.5, 0.12, -19.5)
	anchorNode(parts, anchors, 0, 23.0, 0)

	table.insert(blocks, {
		id = "t5_a08",
		tier = 5,
		style = "astrolabe",
		role = "any",
		name = "Star-Chart Rotunda",
		parts = parts,
		sockets = {
			{ 0, 0.2, 0 },
			{ 0, 15.4, 0 },
			{ 19.5, 0.2, -19.5 },
		},
		anchors = anchors,
		pads = {
			{ p = { -19.5, 0.2, -19.5 }, to = { 0, 15.4, 0 }, T = 0.80 },
		},
		landing = { 0, 1.0, 23.5 },
	})
end

-- 9. Solar Brazier Plaza
do
	local parts, anchors = {}, {}
	crossBase(parts, "sand", "dark", "slate")
	-- Central inlaid plaza hearth & compass crossbars
	table.insert(parts, pt(0.14, 15.0, 15.0, 0, 0.07, 0, "gold", { s = "Cyl", r = { 0, 0, 90 } }))
	table.insert(parts, pt(0.18, 12.2, 12.2, 0, 0.09, 0, "dark", { s = "Cyl", r = { 0, 0, 90 } }))
	table.insert(parts, pt(0.22, 5.4, 5.4, 0, 0.11, 0, "accent", { s = "Cyl", r = { 0, 0, 90 } }))
	table.insert(parts, pt(24, 0.16, 1.1, 0, 0.08, 0, "gold", { c = false }))
	-- Four tall corner tripod braziers at (+-20, +-20) framing the central anchor
	local bzs = { { -20, -20 }, { 20, -20 }, { -20, 20 }, { 20, 20 } }
	for _, bc in ipairs(bzs) do
		local cx, cz = bc[1], bc[2]
		table.insert(parts, pt(0.55, 11.2, 11.2, cx, 0.28, cz, "dark", { s = "Cyl", r = { 0, 0, 90 }, c = false }))
		for j = 0, 2 do
			local a = math.rad(j * 120 + 45)
			local ca, sa = math.cos(a), math.sin(a)
			strut(parts, { cx + 5.0 * ca, 0.1, cz + 5.0 * sa }, { cx + 2.0 * ca, 13.6, cz + 2.0 * sa }, 1.15, 1.15, "slate")
		end
		table.insert(parts, pt(2.2, 7.2, 7.2, cx, 14.3, cz, "gold", { s = "Cyl", r = { 0, 0, 90 } }))
		table.insert(parts, pt(4.4, 4.4, 4.4, cx, 17.0, cz, "lantern", { s = "Ball" }))
		table.insert(parts, pt(2.4, 3.8, 2.4, cx, 19.6, cz, "lantern"))
	end
	-- North & South elevated Solar Perches tethered between the brazier pairs (bottom=14.35 > 14, Z outside +-24!)
	for _, pz in ipairs({ -18.5, 18.5 }) do
		table.insert(parts, pt(13.0, 1.4, 9.5, 0, 15.5, pz, "dark"))
		table.insert(parts, pt(13.8, 0.5, 10.2, 0, 14.6, pz, "gold"))
		strut(parts, { -17.0, 14.4, pz }, { -6.5, 15.2, pz }, 0.9, 0.9, "gold")
		strut(parts, { 17.0, 14.4, pz }, { 6.5, 15.2, pz }, 0.9, 0.9, "gold")
	end
	-- Central grapple anchor haloed by sleek crossed diamond framing bars
	anchorNode(parts, anchors, 0, 20.5, 0)
	table.insert(parts, pt(10.5, 0.55, 0.55, 0, 20.5, 0, "gold", { r = { 0, 45, 35 }, c = false }))
	table.insert(parts, pt(10.5, 0.55, 0.55, 0, 20.5, 0, "gold", { r = { 0, -45, -35 }, c = false }))
	-- Boost pads tucked cleanly outside cardinal port corridors
	padDisc(parts, -11, 0.12, -18.5)
	padDisc(parts, 11, 0.12, 18.5)

	table.insert(blocks, {
		id = "t5_a09",
		tier = 5,
		style = "astrolabe",
		role = "any",
		name = "Solar Brazier Plaza",
		parts = parts,
		sockets = {
			{ 0, 0.2, 0 },
			{ 0, 16.4, -18.5 },
			{ 0, 16.4, 18.5 },
		},
		anchors = anchors,
		pads = {
			{ p = { -11, 0.2, -18.5 }, to = { 0, 16.4, -18.5 }, T = 0.72 },
			{ p = { 11, 0.2, 18.5 }, to = { 0, 16.4, 18.5 }, T = 0.72 },
		},
		landing = { 0, 1.0, 10.5 },
	})
end

-- 10. Astrolabe Gear Court
do
	local parts, anchors = {}, {}
	-- Outer promenade frame surrounding the 36x36 recessed clockwork pit
	table.insert(parts, pt(68, 4, 16, 0, -2, -26, "sand"))
	table.insert(parts, pt(68, 4, 16, 0, -2, 26, "sand"))
	table.insert(parts, pt(16, 4, 36, -26, -2, 0, "sand"))
	table.insert(parts, pt(16, 4, 36, 26, -2, 0, "sand"))
	-- Deep obsidian clockwork pit floor (top = -4.5)
	table.insert(parts, pt(36, 1.0, 36, 0, -5.0, 0, "dark"))
	-- Walkable stone & dark-marble cross-walk elevated cleanly above the gears (Y in [-1.6, 0])
	table.insert(parts, pt(12, 1.6, 12, 0, -0.8, 0, "dark"))
	table.insert(parts, pt(8.5, 1.6, 12, 0, -0.8, -12, "slate"))
	table.insert(parts, pt(8.5, 1.6, 12, 0, -0.8, 12, "slate"))
	table.insert(parts, pt(12, 1.6, 8.5, -12, -0.8, 0, "slate"))
	table.insert(parts, pt(12, 1.6, 8.5, 12, -0.8, 0, "slate"))
	-- Central brass hub ring inlay (relief over Y=0)
	table.insert(parts, pt(0.16, 9.6, 9.6, 0, 0.08, 0, "gold", { s = "Cyl", r = { 0, 0, 90 } }))
	-- Four sky-tinted glass viewing decks spanning the open clockwork quadrants
	local gcs = { { -11.1, -11.1 }, { 11.1, -11.1 }, { -11.1, 11.1 }, { 11.1, 11.1 } }
	for _, gc in ipairs(gcs) do
		table.insert(parts, pt(13.6, 0.22, 13.6, gc[1], -0.45, gc[2], "glass", { tr = 0.48 }))
	end
	-- Giant interlocking sunken gold cog Gear A (NW) & Gear B (SE) at Y = -2.6 (top = -1.95 < -1.6!)
	table.insert(parts, pt(1.2, 16.5, 16.5, -6.5, -2.6, -6.5, "gold", { s = "Cyl", r = { 0, 0, 90 } }))
	table.insert(parts, pt(1.3, 10.2, 10.2, -6.5, -2.6, -6.5, "dark", { s = "Cyl", r = { 0, 0, 90 } }))
	for i = 0, 7 do
		local deg = i * 45
		local rad = math.rad(deg)
		table.insert(parts, pt(2.8, 1.1, 2.3, -6.5 + 9.0 * math.cos(rad), -2.6, -6.5 + 9.0 * math.sin(rad), "gold", { r = { 0, -deg, 0 } }))
	end
	table.insert(parts, pt(1.2, 14.5, 14.5, 7.5, -2.6, 7.5, "gold", { s = "Cyl", r = { 0, 0, 90 } }))
	table.insert(parts, pt(1.3, 8.6, 8.6, 7.5, -2.6, 7.5, "dark", { s = "Cyl", r = { 0, 0, 90 } }))
	for i = 0, 7 do
		local deg = 22.5 + i * 45
		local rad = math.rad(deg)
		table.insert(parts, pt(2.6, 1.1, 2.1, 7.5 + 8.0 * math.cos(rad), -2.6, 7.5 + 8.0 * math.sin(rad), "gold", { r = { 0, -deg, 0 } }))
	end
	-- Twin elevated brass corner balconies (NE & SW, top = 15.5)
	local bds = { { 21, -21 }, { -21, 21 } }
	for _, bd in ipairs(bds) do
		table.insert(parts, pt(10.0, 1.4, 10.0, bd[1], 14.8, bd[2], "dark"))
		table.insert(parts, pt(10.8, 0.45, 10.8, bd[1], 13.9, bd[2], "gold"))
		table.insert(parts, pt(1.6, 13.9, 1.6, bd[1] * 1.19, 6.95, bd[2] * 1.19, "gold"))
	end
	-- Twin NW & SE corner lantern markers
	local lp = { { -23, -23 }, { 23, 23 } }
	for _, l in ipairs(lp) do
		table.insert(parts, pt(3.0, 1.4, 3.0, l[1], 0.7, l[2], "dark"))
		table.insert(parts, pt(2.2, 2.2, 2.2, l[1], 2.5, l[2], "lantern", { s = "Ball" }))
	end
	-- Three grapple anchors for high-speed Apex sweeps across the gear court
	anchorNode(parts, anchors, 0, 20.5, 0)
	anchorNode(parts, anchors, 14, 21.5, -14)
	anchorNode(parts, anchors, -14, 21.5, 14)

	table.insert(blocks, {
		id = "t5_a10",
		tier = 5,
		style = "astrolabe",
		role = "any",
		name = "Astrolabe Gear Court",
		parts = parts,
		sockets = {
			{ 0, 0.2, 0 },
			{ 21, 15.7, -21 },
			{ -21, 15.7, 21 },
		},
		anchors = anchors,
		landing = { 0, 1.0, 24 },
	})
end

return blocks
