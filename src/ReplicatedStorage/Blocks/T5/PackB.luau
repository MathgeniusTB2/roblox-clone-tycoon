-- PackB.luau — Tier 5 ("astrolabe" / Fractured Sun-Astrolabe) modular block presets (t5_b01..t5_b10).
-- Pure-data Luau module (Lua 5.1 compatible) returning an array of 10 block preset tables.
-- Local space: X,Z in [-34, 34], Y in [-6, 38], cardinal ports N/S/E/W flat at Y=0 & clear to Y=14.

local function blk(x, y, z, sx, sy, sz, m, r, c, tr)
	local p = { sz = { sx, sy, sz }, p = { x, y, z }, m = m }
	if r and (r[1] ~= 0 or r[2] ~= 0 or r[3] ~= 0) then p.r = r end
	if c == false then p.c = false end
	if tr and tr ~= 0 then p.tr = tr end
	return p
end

local function cyl(x, y, z, len, dia, m, r, c, tr)
	local p = { sz = { len, dia, dia }, p = { x, y, z }, m = m, s = "Cyl" }
	if r and (r[1] ~= 0 or r[2] ~= 0 or r[3] ~= 0) then p.r = r end
	if c == false then p.c = false end
	if tr and tr ~= 0 then p.tr = tr end
	return p
end

local function cylY(x, y, z, h, dia, m, c, tr)
	return cyl(x, y, z, h, dia, m, { 0, 0, 90 }, c, tr)
end

local function cylZ(x, y, z, len, dia, m, c, tr)
	return cyl(x, y, z, len, dia, m, { 0, 90, 0 }, c, tr)
end

local function ball(x, y, z, d, m, c, tr)
	local p = { sz = { d, d, d }, p = { x, y, z }, m = m, s = "Ball" }
	if c == false then p.c = false end
	if tr and tr ~= 0 then p.tr = tr end
	return p
end

local function wdg(x, y, z, sx, sy, sz, m, r, c, tr)
	local p = { sz = { sx, sy, sz }, p = { x, y, z }, m = m, s = "Wedge" }
	if r and (r[1] ~= 0 or r[2] ~= 0 or r[3] ~= 0) then p.r = r end
	if c == false then p.c = false end
	if tr and tr ~= 0 then p.tr = tr end
	return p
end

local function add(P, part)
	P[#P + 1] = part
end

local function addMosaicBase(P, crossMat, cornerMat)
	-- Zero-overlap seamless 68x68 slab at top Y=0.
	add(P, blk(0, -2, 0, 18, 4, 68, crossMat))
	add(P, blk(-21.5, -2, 0, 25, 4, 18, crossMat))
	add(P, blk(21.5, -2, 0, 25, 4, 18, crossMat))
	add(P, blk(-21.5, -2, -21.5, 25, 4, 25, cornerMat))
	add(P, blk(21.5, -2, -21.5, 25, 4, 25, cornerMat))
	add(P, blk(-21.5, -2, 21.5, 25, 4, 25, cornerMat))
	add(P, blk(21.5, -2, 21.5, 25, 4, 25, cornerMat))
end

local function addCypressUrn(P, x, z)
	add(P, blk(x, 0.9, z, 2.8, 1.8, 2.8, "sand"))
	add(P, blk(x, 1.95, z, 3.2, 0.3, 3.2, "gold"))
	add(P, blk(x, 4.0, z, 2.4, 3.8, 2.4, "leaf", { 0, 45, 0 }, false))
	add(P, blk(x, 6.8, z, 1.5, 2.8, 1.5, "leaf", nil, false))
end

local function addBrazier(P, x, z)
	add(P, blk(x, 1.0, z, 3.2, 2.0, 3.2, "dark"))
	add(P, cylY(x, 2.35, z, 0.7, 2.8, "gold"))
	add(P, ball(x, 3.35, z, 1.6, "lantern", false))
end

local function build_t5_b01()
	-- 1. Constellation Crossing: star-dot inlaid floor linking 4 raised corner apex balconies.
	local P = {}
	addMosaicBase(P, "slate", "dark")

	-- Central inlaid compass medallion
	add(P, cylY(0, -0.02, 0, 0.14, 11.6, "gold"))
	add(P, cylY(0, 0.0, 0, 0.14, 8.6, "dark"))
	add(P, cylY(0, 0.02, 0, 0.14, 3.2, "accent", false))

	-- Constellation star-dot inlays flush along cardinal & diagonal floor paths
	local dots = {
		{ 0, -18 }, { 0, 18 }, { -18, 0 }, { 18, 0 },
		{ -5.5, -11.5 }, { 5.5, 11.5 }, { 11.5, -5.5 }, { -11.5, 5.5 },
	}
	for _, d in ipairs(dots) do
		add(P, blk(d[1], -0.04, d[2], 1.8, 0.16, 1.8, "accent", { 0, 45, 0 }, false))
	end

	-- Boost pad bezel plates (leading to NE and SW balconies)
	add(P, cylY(0, -0.02, -14, 0.16, 4.4, "gold"))
	add(P, cylY(0, -0.02, 14, 0.16, 4.4, "gold"))

	-- 4 Corner Apex Balconies (+12 / +14) with brass rims, columns, finials, and grapple anchors
	local corners = {
		{ sx = 1, sz = -1, top = 12 }, -- NE
		{ sx = -1, sz = 1, top = 12 }, -- SW
		{ sx = -1, sz = -1, top = 14 }, -- NW
		{ sx = 1, sz = 1, top = 14 }, -- SE
	}
	local anchors = {}
	for _, cn in ipairs(corners) do
		local cx, cz, top = cn.sx * 22, cn.sz * 22, cn.top
		add(P, blk(cx, top - 1.0, cz, 14, 2.0, 14, "dark"))
		add(P, blk(cx, top - 0.35, cz, 14.8, 0.55, 14.8, "gold"))
		add(P, blk(cn.sx * 24, (top - 2.0) * 0.5, cn.sz * 24, 4.2, top - 2.0, 4.2, "slate"))
		-- Corner lantern finial positioned away from balcony center socket
		add(P, blk(cn.sx * 27.5, top + 0.9, cn.sz * 27.5, 1.4, 1.8, 1.4, "gold"))
		add(P, ball(cn.sx * 27.5, top + 2.4, cn.sz * 27.5, 1.5, "lantern", false))
		-- Inner grapple arm & anchor node hovering diagonally toward center
		local ax, ay, az = cn.sx * 13, top + 6.0, cn.sz * 13
		add(P, cylY(cn.sx * 16.5, top + 3.0, cn.sz * 16.5, 6.0, 0.65, "gold"))
		add(P, blk(cn.sx * 14.8, top + 6.0, cn.sz * 14.8, 5.2, 0.6, 0.6, "gold", { 0, -cn.sx * cn.sz * 45, 0 }))
		add(P, ball(ax, ay, az, 2.4, "anchor"))
		anchors[#anchors + 1] = { ax, ay, az }
	end

	return {
		id = "t5_b01",
		tier = 5,
		style = "astrolabe",
		role = "any",
		name = "Constellation Crossing",
		parts = P,
		sockets = {
			{ 22, 12.2, -22 },
			{ -22, 14.2, -22 },
			{ 22, 14.2, 22 },
		},
		anchors = anchors,
		pads = {
			{ p = { 0, 0.15, -14 }, to = { 22, 12.6, -22 }, T = 0.75 },
			{ p = { 0, 0.15, 14 }, to = { -22, 12.6, 22 }, T = 0.75 },
		},
		landing = { 0, 1.0, 27 },
	}
end

local function build_t5_b02()
	-- 2. Crescent Observatory: curved stepped dark-marble amphitheater facing arched brass telescope.
	local P = {}
	add(P, blk(0, -2, 0, 68, 4, 68, "slate"))

	-- Flush cardinal walkway inlays & central celestial dial
	add(P, blk(0, -0.04, 0, 14, 0.14, 68, "sand"))
	add(P, blk(-20.5, -0.04, 0, 27, 0.14, 14, "sand"))
	add(P, blk(20.5, -0.04, 0, 27, 0.14, 14, "sand"))
	add(P, cylY(0, 0.0, 0, 0.14, 15.0, "gold"))
	add(P, cylY(0, 0.02, 0, 0.14, 12.2, "dark"))

	-- NW curved stepped dark-marble amphitheater (arc around (-9, -9), facing SE)
	local tiers = {
		{ r = 10.5, top = 3.0, w = 5.4, d = 3.4 },
		{ r = 14.0, top = 6.0, w = 6.8, d = 3.6 },
		{ r = 17.5, top = 9.0, w = 8.4, d = 3.8 },
	}
	local angles = { 198, 225, 252 }
	for _, tr in ipairs(tiers) do
		for _, deg in ipairs(angles) do
			local rad = math.rad(deg)
			local cx = -9 + tr.r * math.cos(rad)
			local cz = -9 + tr.r * math.sin(rad)
			local ry = 90 - deg
			add(P, blk(cx, tr.top * 0.5, cz, tr.w, tr.top, tr.d, "dark", { 0, ry, 0 }))
		end
	end
	-- Upper flat NW amphitheater crest deck (unrotated for crisp socket support)
	add(P, blk(-23.5, 6.0, -23.5, 11.0, 12.0, 11.0, "dark"))
	add(P, blk(-23.5, 11.75, -23.5, 11.6, 0.45, 11.6, "gold"))
	-- Amphitheater flanking sentinel piers + lanterns
	add(P, blk(-26.5, 6.0, -11.5, 3.0, 12.0, 3.0, "sand"))
	add(P, ball(-26.5, 13.0, -11.5, 1.8, "lantern", false))
	add(P, blk(-11.5, 6.0, -26.5, 3.0, 12.0, 3.0, "sand"))
	add(P, ball(-11.5, 13.0, -26.5, 1.8, "lantern", false))

	-- SE Observatory deck (flat top=10) + arched brass telescope frame pointing skyward NW
	add(P, blk(20.0, 5.0, 20.0, 18.0, 10.0, 18.0, "dark"))
	add(P, blk(20.0, 9.75, 20.0, 18.8, 0.45, 18.8, "gold"))
	-- Arched brass cradle frame flanking the telescope along SW-NE diagonal
	add(P, blk(13.2, 13.5, 19.8, 1.5, 7.0, 1.5, "gold"))
	add(P, blk(19.8, 13.5, 13.2, 1.5, 7.0, 1.5, "gold"))
	add(P, blk(16.5, 17.6, 16.5, 10.8, 1.2, 1.5, "gold", { 0, 45, 0 }))
	add(P, blk(14.8, 16.2, 18.2, 1.3, 4.2, 1.3, "gold", { 0, 45, -32 }))
	add(P, blk(18.2, 16.2, 14.8, 1.3, 4.2, 1.3, "gold", { 0, 45, 32 }))
	-- Tilted telescope tube (YXZ {0, 135, 35} aims +X toward (-0.579, +0.574, -0.579) NW-skyward)
	add(P, cyl(16.5, 15.6, 16.5, 14.0, 3.0, "gold", { 0, 135, 35 }))
	add(P, cyl(15.2, 16.9, 15.2, 4.2, 3.5, "slate", { 0, 135, 35 }))
	add(P, cyl(12.2, 19.8, 12.2, 0.7, 2.7, "glass", { 0, 135, 35 }, false, 0.42))
	add(P, ball(20.6, 11.4, 20.6, 1.8, "lantern", false))

	-- NE & SW serene garden corner benches & cypress urns
	add(P, blk(20.0, 0.7, -18.0, 6.4, 1.4, 2.4, "sand"))
	add(P, blk(20.0, 1.48, -18.0, 6.8, 0.24, 2.6, "gold"))
	addCypressUrn(P, 24.5, -24.5)
	add(P, blk(-20.0, 0.7, 18.0, 6.4, 1.4, 2.4, "sand"))
	add(P, blk(-20.0, 1.48, 18.0, 6.8, 0.24, 2.6, "gold"))
	addCypressUrn(P, -24.5, 24.5)

	-- Overhead diagonal grapple anchors linking amphitheater and telescope deck
	add(P, blk(-7.0, 20.8, -7.0, 4.0, 0.4, 4.0, "gold", { 0, 45, 0 }, false))
	add(P, ball(-7.0, 19.0, -7.0, 2.4, "anchor"))
	add(P, blk(7.0, 20.8, 7.0, 4.0, 0.4, 4.0, "gold", { 0, 45, 0 }, false))
	add(P, ball(7.0, 19.0, 7.0, 2.4, "anchor"))

	return {
		id = "t5_b02",
		tier = 5,
		style = "astrolabe",
		role = "any",
		name = "Crescent Observatory",
		parts = P,
		sockets = {
			{ 0, 0.29, 0 },
			{ -23.5, 12.2, -23.5 },
			{ 25.5, 10.2, 25.5 },
		},
		anchors = {
			{ -7.0, 19.0, -7.0 },
			{ 7.0, 19.0, 7.0 },
		},
		landing = { 0, 1.0, 27 },
	}
end

local function build_t5_b03()
	-- 3. Sunburst Rampart: golden ray inlays radiating from central raised crystal dais.
	local P = {}
	add(P, blk(0, -2, 0, 68, 4, 68, "dark"))

	-- 8 radiating golden sunburst rays flush on floor (top=0.05)
	for i = 0, 3 do
		local ang = i * 45
		local rad = math.rad(ang)
		local len = (i % 2 == 0) and 22 or 20
		local dist = 19.0
		add(P, blk(math.sin(rad) * dist, -0.03, math.cos(rad) * dist, 2.2, 0.16, len, "gold", { 0, ang, 0 }))
		add(P, blk(-math.sin(rad) * dist, -0.03, -math.cos(rad) * dist, 2.2, 0.16, len, "gold", { 0, ang, 0 }))
	end

	-- Central stepped crystal dais (0 -> 2 -> 4 -> 6) reachable from all 4 directions
	add(P, blk(0, 1.0, 0, 20, 2.0, 20, "slate"))
	add(P, blk(0, 2.0, 0, 16, 2.0, 16, "dark"))
	add(P, blk(0, 4.0, 0, 12, 4.0, 12, "sand"))
	add(P, blk(0, 5.75, 0, 12.8, 0.45, 12.8, "gold"))
	add(P, cylY(0, 5.96, 0, 0.18, 6.8, "gold"))
	add(P, cylY(0, 5.98, 0, 0.18, 4.4, "lantern", false))

	-- 4 cardinal low approach steps for effortless walking/bot flow
	add(P, blk(0, 0.5, -11.5, 8, 1.0, 3, "sand"))
	add(P, blk(0, 0.5, 11.5, 8, 1.0, 3, "sand"))
	add(P, blk(-11.5, 0.5, 0, 3, 1.0, 8, "sand"))
	add(P, blk(11.5, 0.5, 0, 3, 1.0, 8, "sand"))

	-- NE & SW elevated rampart bastion towers (top=12)
	local bastions = { { 1, -1 }, { -1, 1 } }
	for _, b in ipairs(bastions) do
		local bx, bz = b[1] * 23, b[2] * 23
		add(P, blk(bx, 5.0, bz, 5.6, 10.0, 5.6, "slate"))
		add(P, blk(bx, 11.0, bz, 12.0, 2.0, 12.0, "dark"))
		add(P, blk(bx, 11.75, bz, 12.6, 0.45, 12.6, "gold"))
		-- Outer crenellated gold merlons + amber corner lamp
		add(P, blk(b[1] * 28.1, 13.0, bz, 1.6, 2.0, 7.2, "gold"))
		add(P, blk(bx, 13.0, b[2] * 28.1, 7.2, 2.0, 1.6, "gold"))
		add(P, ball(b[1] * 27.5, 14.8, b[2] * 27.5, 1.6, "lantern", false))
	end

	-- NW & SE angled solar fin pylons radiating away from dais
	local fins = { { -1, -1, -135 }, { 1, 1, 45 } }
	for _, f in ipairs(fins) do
		local fx, fz = f[1] * 23, f[2] * 23
		add(P, blk(fx, 1.5, fz, 10, 3.0, 10, "dark"))
		add(P, blk(fx, 9.0, fz, 4.4, 12.0, 4.4, "slate"))
		add(P, wdg(f[1] * 20, 7.0, f[2] * 20, 3.6, 8.0, 4.0, "gold", { 0, f[3], 0 }))
		add(P, ball(fx, 16.5, fz, 2.6, "lantern", false))
	end

	-- Boost pad bezel plates (on diagonal rays)
	add(P, cylY(14, -0.02, -14, 0.16, 4.2, "gold"))
	add(P, cylY(-14, -0.02, 14, 0.16, 4.2, "gold"))

	-- Overhead sun-crown frame & 3 grapple anchors
	add(P, blk(0, 24.5, 0, 11.0, 0.8, 0.8, "gold", { 0, 0, 45 }, false))
	add(P, blk(0, 24.5, 0, 11.0, 0.8, 0.8, "gold", { 0, 0, -45 }, false))
	add(P, ball(0, 22.0, 0, 2.6, "anchor"))
	add(P, ball(12, 18.0, -12, 2.4, "anchor"))
	add(P, ball(-12, 18.0, 12, 2.4, "anchor"))

	return {
		id = "t5_b03",
		tier = 5,
		style = "astrolabe",
		role = "any",
		name = "Sunburst Rampart",
		parts = P,
		sockets = {
			{ 0, 6.2, 0 },
			{ 23, 12.2, -23 },
			{ -23, 12.2, 23 },
		},
		anchors = {
			{ 0, 22.0, 0 },
			{ 12, 18.0, -12 },
			{ -12, 18.0, 12 },
		},
		pads = {
			{ p = { 14, 0.15, -14 }, to = { 23, 12.6, -23 }, T = 0.75 },
			{ p = { -14, 0.15, 14 }, to = { -23, 12.6, 23 }, T = 0.75 },
		},
		landing = { 0, 1.0, 27 },
	}
end

local function build_t5_b04()
	-- 4. Twin Obelisk Gate: two monumental gold-banded obelisks bridged by high grapple hook.
	local P = {}
	addMosaicBase(P, "sand", "dark")

	-- Gold avenue inlays framing N-S and E-W sightlines
	add(P, blk(-7.6, -0.02, 0, 0.8, 0.14, 66, "gold"))
	add(P, blk(7.6, -0.02, 0, 0.8, 0.14, 66, "gold"))
	add(P, cylY(0, -0.01, 0, 0.14, 10.4, "gold"))
	add(P, cylY(0, 0.01, 0, 0.14, 7.6, "dark"))

	-- Two monumental tapering gold-banded obelisks flanking N-S axis at X=+-16, Z=-16
	for _, sx in ipairs({ -1, 1 }) do
		local ox, oz = sx * 16, -16
		add(P, blk(ox, 1.0, oz, 10.0, 2.0, 10.0, "dark"))
		add(P, blk(ox, 2.6, oz, 8.4, 1.2, 8.4, "gold"))
		add(P, blk(ox, 8.2, oz, 6.6, 10.0, 6.6, "dark"))
		add(P, blk(ox, 13.7, oz, 7.2, 1.0, 7.2, "gold"))
		add(P, blk(ox, 8.2, oz + 3.4, 0.9, 8.2, 0.25, "accent", nil, false))
		add(P, blk(ox, 19.7, oz, 5.0, 11.0, 5.0, "slate"))
		add(P, blk(ox, 25.6, oz, 5.6, 0.8, 5.6, "gold"))
		add(P, blk(ox, 27.6, oz, 3.8, 3.2, 3.8, "gold"))
		add(P, blk(ox, 30.1, oz, 2.0, 1.8, 2.0, "gold"))
		add(P, ball(ox, 32.0, oz, 1.8, "lantern", false))
	end

	-- High gate bridge linking the twin obelisks at top=22 (completely clear above Y=14!)
	add(P, blk(0, 21.3, -16, 28.0, 1.4, 6.0, "dark"))
	add(P, blk(0, 21.9, -18.7, 28.0, 0.4, 0.6, "gold"))
	add(P, blk(0, 21.9, -13.3, 28.0, 0.4, 0.6, "gold"))
	add(P, cylY(0, 19.6, -16, 2.2, 0.7, "gold"))
	add(P, ball(0, 18.5, -16, 2.6, "anchor"))

	-- Flanking SW and SE elevated viewing terraces (top=10)
	for _, sx in ipairs({ -1, 1 }) do
		local tx, tz = sx * 20, 19
		add(P, blk(tx, 4.5, tz, 4.8, 9.0, 4.8, "slate"))
		add(P, blk(tx, 9.0, tz, 12.0, 2.0, 12.0, "dark"))
		add(P, blk(tx, 9.75, tz, 12.6, 0.45, 12.6, "gold"))
		add(P, ball(sx * 24.5, 11.4, 23.5, 1.6, "lantern", false))
	end

	-- Framing cypress urns along northern corners + ground pad bezel on SW flank
	addCypressUrn(P, -27, -27)
	addCypressUrn(P, 27, -27)
	add(P, cylY(-18, -0.02, 2, 0.16, 4.2, "gold"))

	return {
		id = "t5_b04",
		tier = 5,
		style = "astrolabe",
		role = "any",
		name = "Twin Obelisk Gate",
		parts = P,
		sockets = {
			{ 0, 0.28, 0 },
			{ 0, 22.2, -16 },
			{ 20, 10.2, 19 },
		},
		anchors = {
			{ 0, 18.5, -16 },
		},
		pads = {
			{ p = { -18, 0.15, 2 }, to = { -20, 10.6, 19 }, T = 0.75 },
		},
		landing = { 0, 1.0, 27 },
	}
end

local function build_t5_b05()
	-- 5. Gilded Lantern Pavilion: open vaulted 4-arch golden cupola sheltering a radiant solar lantern.
	local P = {}
	addMosaicBase(P, "sand", "slate")

	-- 4 corner turquoise reflecting pools framed neatly off cardinal avenues
	for _, sx in ipairs({ -1, 1 }) do
		for _, sz in ipairs({ -1, 1 }) do
			add(P, blk(sx * 21, -0.05, sz * 21, 10.6, 0.12, 10.6, "gold", nil, false))
			add(P, blk(sx * 21, -0.02, sz * 21, 9.6, 0.14, 9.6, "water", nil, false, 0.25))
		end
	end
	add(P, cylY(0, -0.01, 0, 0.14, 10.2, "gold"))
	add(P, cylY(0, 0.01, 0, 0.14, 7.6, "dark"))

	-- 4 monumental corner piers at (+-13, +-13), leaving 21-stud-wide cardinal corridors
	for _, sx in ipairs({ -1, 1 }) do
		for _, sz in ipairs({ -1, 1 }) do
			local px, pz = sx * 13, sz * 13
			add(P, blk(px, 1.0, pz, 5.0, 2.0, 5.0, "dark"))
			add(P, blk(px, 10.0, pz, 3.6, 16.0, 3.6, "sand"))
			add(P, blk(px, 18.6, pz, 5.0, 1.2, 5.0, "gold"))
		end
	end

	-- 4 upper cornice drum beams (N & S widened to 6 deep as walkable sky balconies, top=21)
	add(P, blk(0, 20.1, -13, 28.0, 1.8, 6.0, "dark"))
	add(P, blk(0, 20.1, 13, 28.0, 1.8, 6.0, "dark"))
	add(P, blk(-13, 20.1, 0, 2.8, 1.8, 20.0, "gold"))
	add(P, blk(13, 20.1, 0, 2.8, 1.8, 20.0, "gold"))
	add(P, blk(0, 20.8, -16.0, 28.4, 0.5, 0.6, "gold"))
	add(P, blk(0, 20.8, 16.0, 28.4, 0.5, 0.6, "gold"))

	-- 4 vaulted golden cupola ribs meeting the zenith oculus ring & spire (max Y=35.5)
	add(P, blk(-7.5, 25.5, 0, 13.0, 1.5, 2.0, "gold", { 0, 0, 42 }))
	add(P, blk(7.5, 25.5, 0, 13.0, 1.5, 2.0, "gold", { 0, 0, -42 }))
	add(P, blk(0, 25.5, -7.5, 2.0, 1.5, 13.0, "gold", { -42, 0, 0 }))
	add(P, blk(0, 25.5, 7.5, 2.0, 1.5, 13.0, "gold", { 42, 0, 0 }))
	add(P, cylY(0, 30.2, 0, 1.4, 7.6, "gold"))
	add(P, cylY(0, 33.0, 0, 4.4, 1.2, "gold"))
	add(P, ball(0, 35.6, 0, 1.8, "lantern", false))

	-- Sheltered radiant floating solar lantern (above Y=14 eye-level!) + glass aura + hanger rod
	add(P, cylY(0, 24.0, 0, 11.6, 0.6, "gold"))
	add(P, ball(0, 16.5, 0, 5.4, "lantern", false))
	add(P, ball(0, 16.5, 0, 7.0, "glass", false, 0.58))

	-- 2 grapple anchors suspended under N/S cornice balconies
	add(P, cylY(0, 18.4, -9.5, 2.0, 0.5, "gold"))
	add(P, ball(0, 17.5, -9.5, 2.4, "anchor"))
	add(P, cylY(0, 18.4, 9.5, 2.0, 0.5, "gold"))
	add(P, ball(0, 17.5, 9.5, 2.4, "anchor"))

	-- Outer corner golden beacons
	add(P, blk(-27.5, 1.4, -27.5, 1.6, 2.8, 1.6, "gold"))
	add(P, ball(-27.5, 3.6, -27.5, 1.7, "lantern", false))
	add(P, blk(27.5, 1.4, 27.5, 1.6, 2.8, 1.6, "gold"))
	add(P, ball(27.5, 3.6, 27.5, 1.7, "lantern", false))

	return {
		id = "t5_b05",
		tier = 5,
		style = "astrolabe",
		role = "any",
		name = "Gilded Lantern Pavilion",
		parts = P,
		sockets = {
			{ 0, 0.28, 0 },
			{ -7.0, 21.2, -13.0 },
			{ 7.0, 21.2, 13.0 },
		},
		anchors = {
			{ 0, 17.5, -9.5 },
			{ 0, 17.5, 9.5 },
		},
		landing = { 0, 1.0, 27 },
	}
end

local function build_t5_b06()
	-- 6. Horizon Ring Deck: elevated floating horizontal brass halo ring walkable around center void.
	local P = {}

	-- Perimeter floor slabs forming a continuous 25-stud ring walkway around open 18x18 center void
	add(P, blk(0, -2, -21.5, 68, 4, 25, "slate"))
	add(P, blk(0, -2, 21.5, 68, 4, 25, "slate"))
	add(P, blk(-21.5, -2, 0, 25, 4, 18, "slate"))
	add(P, blk(21.5, -2, 0, 25, 4, 18, "slate"))

	-- Deep abyss floor & tranquil turquoise mirror pool inside void (no skybox hole under map)
	add(P, blk(0, -5.5, 0, 19, 1.0, 19, "dark"))
	add(P, blk(0, -3.5, 0, 18.2, 0.4, 18.2, "water", nil, false, 0.22))

	-- Gold safety curbs edging the 18x18 center void
	add(P, blk(0, 0.12, -9.2, 19.2, 0.4, 0.8, "gold"))
	add(P, blk(0, 0.12, 9.2, 19.2, 0.4, 0.8, "gold"))
	add(P, blk(-9.2, 0.12, 0, 0.8, 0.4, 17.6, "gold"))
	add(P, blk(9.2, 0.12, 0, 0.8, 0.4, 17.6, "gold"))

	-- Floating horizontal brass halo ring (top=15.2, bottom=13.8, completely clear of outer ports!)
	add(P, blk(0, 14.5, -14, 13.5, 1.4, 6.0, "gold"))
	add(P, blk(0, 14.5, 14, 13.5, 1.4, 6.0, "gold"))
	add(P, blk(-14, 14.5, 0, 6.0, 1.4, 13.5, "gold"))
	add(P, blk(14, 14.5, 0, 6.0, 1.4, 13.5, "gold"))
	-- 4 diagonal octagonal bridge segments
	add(P, blk(9.9, 14.5, -9.9, 11.4, 1.4, 5.4, "slate", { 0, -45, 0 }))
	add(P, blk(-9.9, 14.5, -9.9, 11.4, 1.4, 5.4, "slate", { 0, 45, 0 }))
	add(P, blk(9.9, 14.5, 9.9, 11.4, 1.4, 5.4, "slate", { 0, 45, 0 }))
	add(P, blk(-9.9, 14.5, 9.9, 11.4, 1.4, 5.4, "slate", { 0, -45, 0 }))

	-- 4 sleek diagonal tether struts & glowing under-lanterns grounding the halo astrolabe
	for _, sx in ipairs({ -1, 1 }) do
		for _, sz in ipairs({ -1, 1 }) do
			add(P, blk(sx * 11.5, 6.8, sz * 11.5, 1.2, 13.6, 1.2, "dark"))
			add(P, ball(sx * 11.5, 13.0, sz * 11.5, 1.6, "lantern", false))
		end
	end

	-- Center suspended solar core hovering over abyss + hero grapple anchor
	add(P, ball(0, 9.5, 0, 3.8, "lantern", false))
	add(P, ball(0, 9.5, 0, 5.2, "glass", false, 0.55))
	add(P, cylY(0, 15.0, 0, 7.6, 0.45, "gold", false))
	add(P, ball(0, 19.5, 0, 2.8, "anchor"))

	-- Corner framing cypress urns + boost pad bezels
	addCypressUrn(P, -26, -26)
	addCypressUrn(P, 26, -26)
	add(P, cylY(0, -0.02, -21, 0.16, 4.2, "gold"))
	add(P, cylY(0, -0.02, 21, 0.16, 4.2, "gold"))

	return {
		id = "t5_b06",
		tier = 5,
		style = "astrolabe",
		role = "any",
		name = "Horizon Ring Deck",
		parts = P,
		sockets = {
			{ 0, 15.4, -14 },
			{ 14, 15.4, 0 },
			{ 22, 0.2, 22 },
		},
		anchors = {
			{ 0, 19.5, 0 },
		},
		pads = {
			{ p = { 0, 0.15, -21 }, to = { 0, 15.8, -14 }, T = 0.75 },
			{ p = { 0, 0.15, 21 }, to = { 0, 15.8, 14 }, T = 0.75 },
		},
		landing = { 0, 1.0, 28 },
	}
end

local function build_t5_b07()
	-- 7. Solar Pendulum Court: overhead golden yoke holding a huge glowing amber sphere over slate court.
	local P = {}
	addMosaicBase(P, "sand", "slate")

	-- Central concentric dial & diagonal golden pendulum track inlay (top=0.05)
	add(P, cylY(0, -0.02, 0, 0.14, 16.0, "gold"))
	add(P, cylY(0, 0.0, 0, 0.14, 12.6, "dark"))
	add(P, cylY(0, 0.02, 0, 0.14, 5.2, "gold"))
	add(P, blk(0, -0.03, 0, 1.6, 0.14, 42.0, "accent", { 0, 45, 0 }, false))

	-- Monumental NW and SE yoke piers framing diagonal beam (cardinal corridors stay 100% open!)
	for _, s in ipairs({ -1, 1 }) do
		local px, pz = s * 21, s * 21
		add(P, blk(px, 1.5, pz, 10.0, 3.0, 10.0, "dark"))
		add(P, blk(px, 11.0, pz, 5.8, 16.0, 5.8, "slate"))
		add(P, blk(px, 19.8, pz, 7.6, 1.6, 7.6, "gold"))
		add(P, wdg(s * 17.2, 7.0, s * 17.2, 4.0, 8.0, 3.8, "gold", { 0, s == -1 and -135 or 45, 0 }))
		add(P, ball(px, 22.0, pz, 2.0, "lantern", false))
	end

	-- Overhead diagonal golden yoke beam (YXZ {0, 45, 0} aligns local Z along NW->SE diagonal!)
	add(P, blk(0, 21.6, 0, 3.4, 2.6, 61.0, "gold", { 0, 45, 0 }))
	add(P, blk(0, 24.0, 0, 2.0, 2.2, 30.0, "dark", { 0, 45, 0 }))
	add(P, ball(0, 21.6, 0, 5.4, "gold"))

	-- Huge glowing amber solar pendulum sphere + glass aura + equatorial band + suspension rod
	add(P, cylY(0, 17.8, 0, 7.4, 0.85, "gold"))
	add(P, ball(0, 14.0, 0, 8.4, "lantern", false))
	add(P, ball(0, 14.0, 0, 10.2, "glass", false, 0.6))
	add(P, cylY(0, 14.0, 0, 0.8, 9.6, "gold", false))

	-- Flanking jib arms along perpendicular SW-NE diagonal carrying twin grapple anchors
	add(P, blk(0, 19.6, 0, 32.0, 1.0, 1.0, "gold", { 0, 45, 0 }))
	add(P, ball(11.3, 18.5, -11.3, 2.4, "anchor"))
	add(P, ball(-11.3, 18.5, 11.3, 2.4, "anchor"))

	-- NE & SW elevated viewing balconies facing the solar pendulum (top=11)
	for _, s in ipairs({ 1, -1 }) do
		local bx, bz = s * 21, -s * 21
		add(P, blk(bx, 5.0, bz, 4.6, 10.0, 4.6, "slate"))
		add(P, blk(bx, 10.0, bz, 12.0, 2.0, 12.0, "dark"))
		add(P, blk(bx, 10.75, bz, 12.6, 0.45, 12.6, "gold"))
		add(P, ball(s * 25.5, 12.4, -s * 25.5, 1.6, "lantern", false))
	end

	return {
		id = "t5_b07",
		tier = 5,
		style = "astrolabe",
		role = "any",
		name = "Solar Pendulum Court",
		parts = P,
		sockets = {
			{ 0, 0.29, 0 },
			{ 21, 11.2, -21 },
			{ -21, 11.2, 21 },
		},
		anchors = {
			{ 11.3, 18.5, -11.3 },
			{ -11.3, 18.5, 11.3 },
		},
		landing = { 0, 1.0, 27 },
	}
end

local function build_t5_b08()
	-- 8. Solstice Step Temple: ziggurat-style dark-slate & gold stepped sanctum climbing +18 studs.
	local P = {}
	add(P, blk(0, -2, 0, 68, 4, 68, "slate"))

	-- Wide cardinal approach promenade inlays (top=0.04)
	add(P, blk(0, -0.04, -25.5, 14, 0.16, 17, "sand"))
	add(P, blk(0, -0.04, 25.5, 14, 0.16, 17, "sand"))
	add(P, blk(-25.5, -0.04, 0, 17, 0.16, 14, "sand"))
	add(P, blk(25.5, -0.04, 0, 17, 0.16, 14, "sand"))

	-- 6 stacked ziggurat tiers climbing +3 studs each to summit altar at Y=18
	local zLayers = {
		{ w = 32, h = 3, y = 1.5, m = "dark" },
		{ w = 26, h = 3, y = 4.5, m = "slate" },
		{ w = 20, h = 3, y = 7.5, m = "dark" },
		{ w = 14, h = 3, y = 10.5, m = "slate" },
		{ w = 10, h = 3, y = 13.5, m = "dark" },
		{ w = 9, h = 3, y = 16.5, m = "sand" },
	}
	for _, zl in ipairs(zLayers) do
		add(P, blk(0, zl.y, 0, zl.w, zl.h, zl.w, zl.m))
		add(P, blk(0, zl.y + zl.h * 0.5 - 0.3, 0, zl.w + 0.8, 0.45, zl.w + 0.8, "gold"))
	end

	-- 4 cardinal low approach steps for easy climbing
	add(P, blk(0, 0.75, -17.5, 8.0, 1.5, 3.0, "sand"))
	add(P, blk(0, 0.75, 17.5, 8.0, 1.5, 3.0, "sand"))
	add(P, blk(-17.5, 0.75, 0, 3.0, 1.5, 8.0, "sand"))
	add(P, blk(17.5, 0.75, 0, 3.0, 1.5, 8.0, "sand"))

	-- Open golden summit shrine canopy framing the +18 crystal socket
	for _, sx in ipairs({ -1, 1 }) do
		for _, sz in ipairs({ -1, 1 }) do
			add(P, blk(sx * 3.6, 21.8, sz * 3.6, 0.9, 7.6, 0.9, "gold"))
		end
	end
	add(P, blk(0, 25.8, -3.6, 8.2, 0.8, 0.9, "gold"))
	add(P, blk(0, 25.8, 3.6, 8.2, 0.8, 0.9, "gold"))
	add(P, blk(-3.6, 25.8, 0, 0.9, 0.8, 6.3, "gold"))
	add(P, blk(3.6, 25.8, 0, 0.9, 0.8, 6.3, "gold"))
	add(P, ball(0, 23.4, 0, 2.8, "lantern", false))

	-- 4 ground corner sentinel solar braziers + 2 diagonal grapple masts
	addBrazier(P, -22, -22)
	addBrazier(P, 22, -22)
	addBrazier(P, -22, 22)
	addBrazier(P, 22, 22)

	add(P, blk(6.8, 15.0, -6.8, 0.8, 6.0, 0.8, "gold"))
	add(P, blk(9.4, 18.0, -9.4, 7.4, 0.7, 0.7, "gold", { 0, 45, 0 }))
	add(P, ball(12.0, 18.0, -12.0, 2.4, "anchor"))
	add(P, blk(-6.8, 15.0, 6.8, 0.8, 6.0, 0.8, "gold"))
	add(P, blk(-9.4, 18.0, 9.4, 7.4, 0.7, 0.7, "gold", { 0, 45, 0 }))
	add(P, ball(-12.0, 18.0, 12.0, 2.4, "anchor"))

	-- Boost pad bezels (north & east approach -> Tier 3)
	add(P, cylY(0, -0.02, -22, 0.16, 4.2, "gold"))
	add(P, cylY(22, -0.02, 0, 0.16, 4.2, "gold"))

	return {
		id = "t5_b08",
		tier = 5,
		style = "astrolabe",
		role = "any",
		name = "Solstice Step Temple",
		parts = P,
		sockets = {
			{ 0, 18.2, 0 },
			{ -11.8, 6.2, -11.8 },
			{ 16, 0.2, 24 },
		},
		anchors = {
			{ 12.0, 18.0, -12.0 },
			{ -12.0, 18.0, 12.0 },
		},
		pads = {
			{ p = { 0, 0.15, -22 }, to = { 0, 9.6, -8.5 }, T = 0.75 },
			{ p = { 22, 0.15, 0 }, to = { 8.5, 9.6, 0 }, T = 0.75 },
		},
		landing = { 0, 1.0, 28 },
	}
end

local function build_t5_b09()
	-- 9. Astral Anchor Garden: calm marble terrace w/ cypress urns, low benches, soaring double-anchor arch.
	local P = {}
	addMosaicBase(P, "sand", "slate")

	-- Center lotus compass inlay (top=0.05)
	add(P, cylY(0, -0.01, 0, 0.14, 10.6, "gold"))
	add(P, cylY(0, 0.01, 0, 0.14, 7.8, "dark"))

	-- Calm SW & SE reflecting pools with gold rim curbs & floating lantern lotus orbs
	for _, sx in ipairs({ -1, 1 }) do
		add(P, blk(sx * 19, -0.05, 19, 10.8, 0.12, 10.8, "gold", nil, false))
		add(P, blk(sx * 19, -0.02, 19, 10.0, 0.14, 10.0, "water", nil, false, 0.25))
		add(P, ball(sx * 19, 0.9, 19, 1.4, "lantern", false))
	end

	-- 4 Mediterranean cypress urns framing the tranquil inner garden square
	addCypressUrn(P, -11.5, -11.5)
	addCypressUrn(P, 11.5, -11.5)
	addCypressUrn(P, -11.5, 11.5)
	addCypressUrn(P, 11.5, 11.5)

	-- Low carved marble benches beside southern garden edge
	add(P, blk(-20, 0.7, 11.5, 6.2, 1.4, 2.2, "sand"))
	add(P, blk(-20, 1.48, 11.5, 6.6, 0.22, 2.4, "gold"))
	add(P, blk(20, 0.7, 11.5, 6.2, 1.4, 2.2, "sand"))
	add(P, blk(20, 1.48, 11.5, 6.6, 0.22, 2.4, "gold"))

	-- Elevated NW & NE garden balconies (top=12) flanking the soaring golden arch
	for _, sx in ipairs({ -1, 1 }) do
		add(P, blk(sx * 22, 5.5, -22, 5.0, 11.0, 5.0, "sand"))
		add(P, blk(sx * 22, 11.0, -22, 11.0, 2.0, 11.0, "dark"))
		add(P, blk(sx * 22, 11.75, -22, 11.6, 0.45, 11.6, "gold"))
	end

	-- Soaring double-anchor golden arch spanning X=-20..+20 at Z=-14 (pure X-Y plane, clear of all ports!)
	add(P, blk(-20, 9.0, -14, 3.2, 18.0, 3.2, "sand"))
	add(P, blk(20, 9.0, -14, 3.2, 18.0, 3.2, "sand"))
	add(P, blk(-12.5, 22.8, -14, 17.5, 2.0, 2.6, "gold", { 0, 0, 32 }))
	add(P, blk(12.5, 22.8, -14, 17.5, 2.0, 2.6, "gold", { 0, 0, -32 }))
	add(P, blk(0, 27.6, -14, 14.0, 2.2, 2.8, "gold"))
	add(P, ball(0, 30.2, -14, 2.4, "lantern", false))

	-- Two suspended grapple anchors hanging beneath the soaring arch ribs
	add(P, cylY(-7.0, 22.4, -14, 6.2, 0.55, "gold"))
	add(P, ball(-7.0, 18.8, -14, 2.4, "anchor"))
	add(P, cylY(7.0, 22.4, -14, 6.2, 0.55, "gold"))
	add(P, ball(7.0, 18.8, -14, 2.4, "anchor"))

	return {
		id = "t5_b09",
		tier = 5,
		style = "astrolabe",
		role = "any",
		name = "Astral Anchor Garden",
		parts = P,
		sockets = {
			{ 0, 0.28, 0 },
			{ -22, 12.2, -22 },
			{ 22, 12.2, -22 },
		},
		anchors = {
			{ -7.0, 18.8, -14 },
			{ 7.0, 18.8, -14 },
		},
		landing = { 0, 1.0, 27 },
	}
end

local function build_t5_b10()
	-- 10. Chronos Gear Bridge: split twin golden cog towers linked by narrow high beam + bonus socket.
	local P = {}
	addMosaicBase(P, "slate", "dark")

	-- South ground inlaid clockwork gear medallion at (0, 0, 12) (flush top=0.05)
	add(P, cylY(0, -0.02, 12, 0.14, 12.0, "gold"))
	add(P, blk(0, -0.03, 12, 15.0, 0.14, 2.2, "gold"))
	add(P, blk(0, -0.03, 12, 15.0, 0.14, 2.2, "gold", { 0, 90, 0 }))
	add(P, cylY(0, 0.0, 12, 0.14, 7.6, "dark"))

	-- Split twin monumental golden cog towers flanking N avenue at (+-20, 0..17, -18)
	for _, sx in ipairs({ -1, 1 }) do
		local tx, tz = sx * 20, -18
		add(P, blk(tx, 2.0, tz, 12.0, 4.0, 12.0, "dark"))
		add(P, blk(tx, 10.0, tz, 7.2, 12.0, 7.2, "slate"))
		add(P, blk(tx, 16.3, tz, 11.4, 1.4, 11.4, "gold"))
		add(P, blk(sx * 24.2, 21.6, tz, 1.6, 9.2, 1.6, "gold"))

		-- Colossal vertical clockwork cogwheel mounted on south facade (Z=-11.6)
		add(P, cylZ(tx, 11.5, -11.6, 1.2, 11.2, "gold"))
		add(P, blk(tx, 11.5, -11.6, 14.2, 2.0, 1.0, "gold"))
		add(P, blk(tx, 11.5, -11.6, 14.2, 2.0, 1.0, "gold", { 0, 0, 90 }))
		add(P, blk(tx, 11.5, -11.6, 14.2, 2.0, 1.0, "gold", { 0, 0, 45 }))
		add(P, blk(tx, 11.5, -11.6, 14.2, 2.0, 1.0, "gold", { 0, 0, -45 }))
		add(P, cylZ(tx, 11.5, -11.3, 1.8, 3.8, "dark"))
		add(P, cylZ(tx, 11.5, -11.0, 2.0, 1.7, "lantern", false))
	end

	-- Narrow high golden clockwork bridge linking twin towers (top=17, flush between X=+-14.3!)
	add(P, blk(0, 16.3, -18, 28.6, 1.4, 4.4, "gold"))
	add(P, blk(0, 16.92, -20.0, 28.6, 0.3, 0.45, "dark"))
	add(P, blk(0, 16.92, -16.0, 28.6, 0.3, 0.45, "dark"))

	-- High gantry arch spanning between the outer tower finials & hanging grapple anchor
	add(P, blk(0, 26.2, -18, 50.0, 1.1, 1.1, "gold"))
	add(P, cylY(0, 24.8, -18, 2.4, 0.6, "gold"))
	add(P, ball(0, 23.4, -18, 2.6, "anchor"))

	-- South flanking counterweight plinths with glowing beacons + boost pad bezels
	for _, sx in ipairs({ -1, 1 }) do
		add(P, blk(sx * 20, 4.0, 19, 8.0, 8.0, 8.0, "dark"))
		add(P, blk(sx * 20, 7.8, 19, 8.6, 0.45, 8.6, "gold"))
		add(P, ball(sx * 20, 9.6, 19, 1.8, "lantern", false))
		add(P, cylY(sx * 18, -0.02, 2, 0.16, 4.2, "gold"))
	end

	return {
		id = "t5_b10",
		tier = 5,
		style = "astrolabe",
		role = "any",
		name = "Chronos Gear Bridge",
		parts = P,
		sockets = {
			{ 0, 17.2, -18 },
			{ -20, 17.2, -18 },
			{ 0, 0.25, 12 },
		},
		anchors = {
			{ 0, 23.4, -18 },
		},
		pads = {
			{ p = { -18, 0.15, 2 }, to = { -20, 17.6, -18 }, T = 0.75 },
			{ p = { 18, 0.15, 2 }, to = { 20, 17.6, -18 }, T = 0.75 },
		},
		landing = { 0, 1.0, 28 },
	}
end

return {
	build_t5_b01(),
	build_t5_b02(),
	build_t5_b03(),
	build_t5_b04(),
	build_t5_b05(),
	build_t5_b06(),
	build_t5_b07(),
	build_t5_b08(),
	build_t5_b09(),
	build_t5_b10(),
}
