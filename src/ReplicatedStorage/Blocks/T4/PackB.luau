-- Tier 4: Aether Shipyard - Pack B (t4_b01 .. t4_b09)
-- Pure-data modular block presets. Footprint [-34,34]x[-34,34], Y=0 cardinal ports.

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
	if shape ~= "Block" then
		t.s = shape
	end
	return t
end

-- Upright cylinder (Y axis): height h, diameter d
local function CylY(h, d, x, y, z, m, c, tr)
	return S("Cyl", h, d, d, x, y, z, m, 0, 0, 90, c, tr)
end

-- Horizontal cylinder along X axis: length l, diameter d
local function CylX(l, d, x, y, z, m, rx, ry, rz, c, tr)
	return S("Cyl", l, d, d, x, y, z, m, rx or 0, ry or 0, rz or 0, c, tr)
end

-- Horizontal cylinder along Z axis: length l, diameter d
local function CylZ(l, d, x, y, z, m, c, tr)
	return S("Cyl", l, d, d, x, y, z, m, 0, 90, 0, c, tr)
end

local function Ball(d, x, y, z, m, c, tr)
	return S("Ball", d, d, d, x, y, z, m, 0, 0, 0, c, tr)
end

local function addLamp(parts, x, yBase, z, h, postMat, capMat)
	parts[#parts + 1] = B(1.2, h, 1.2, x, yBase + h * 0.5, z, postMat or "dark")
	parts[#parts + 1] = B(1.6, 1.8, 1.6, x, yBase + h + 0.9, z, "lantern", 0, 0, 0, false)
	parts[#parts + 1] = B(2.4, 0.5, 2.4, x, yBase + h + 2.05, z, capMat or "gold")
end

-- 1. Cross-Gantry Dock
local function buildCrossGantryDock()
	local p = {
		-- Flat perimeter dock deck around sunken cargo pit (flush at Y=0, no overlap)
		B(68, 4, 14, 0, -2, -27, "metal"),
		B(68, 4, 14, 0, -2, 27, "metal"),
		B(14, 4, 40, -27, -2, 0, "metal"),
		B(14, 4, 40, 27, -2, 0, "metal"),
		-- Sunken cargo pit floor & inner liners (top Y=-4)
		B(40, 2, 40, 0, -5, 0, "dark"),
		B(40, 3.8, 1, 0, -2.1, -19.5, "steel"),
		B(40, 3.8, 1, 0, -2.1, 19.5, "steel"),
		B(1, 3.8, 38, -19.5, -2.1, 0, "steel"),
		B(1, 3.8, 38, 19.5, -2.1, 0, "steel"),
		-- Pit plinth & climb-out cargo crates
		B(8, 2, 8, 0, -3, 0, "dark"),
		B(6, 0.5, 6, 0, -1.75, 0, "gold"),
		B(5, 2, 5, -16, -3, -16, "wood"),
		B(5, 2, 5, 16, -3, 16, "wood"),
		-- Elevated central X-gantry hub (top Y=14)
		B(12, 1, 12, 0, 13.5, 0, "metal"),
		B(10, 0.8, 10, 0, 12.6, 0, "dark"),
		-- 4 diagonal steel catwalk arms linking hub to corner towers
		B(22, 1, 5, 12.5, 13.5, -12.5, "steel", 0, 45, 0),
		B(22, 1, 5, -12.5, 13.5, 12.5, "steel", 0, 45, 0),
		B(22, 1, 5, 12.5, 13.5, 12.5, "steel", 0, -45, 0),
		B(22, 1, 5, -12.5, 13.5, -12.5, "steel", 0, -45, 0),
	}
	-- 4 corner steel gantry towers with gilded lantern caps
	for _, sx in ipairs({ -22, 22 }) do
		for _, sz in ipairs({ -22, 22 }) do
			p[#p + 1] = B(5, 1.4, 5, sx, 0.7, sz, "dark")
			p[#p + 1] = B(3.4, 14, 3.4, sx, 7.0, sz, "steel")
			p[#p + 1] = B(4.6, 0.8, 4.6, sx, 14.4, sz, "gold")
			p[#p + 1] = B(1.6, 2.0, 1.6, sx, 15.8, sz, "lantern", 0, 0, 0, false)
			p[#p + 1] = B(2.8, 0.6, 2.8, sx, 17.1, sz, "dark")
		end
	end
	-- Overhead spine crane holding central + N/S approach grapple anchors
	p[#p + 1] = B(1.6, 13, 1.6, 0, 20.5, -5.2, "steel")
	p[#p + 1] = B(1.6, 13, 1.6, 0, 20.5, 5.2, "steel")
	p[#p + 1] = B(1.8, 1.8, 30, 0, 26.5, 0, "steel")
	p[#p + 1] = B(2.2, 0.6, 12, 0, 27.7, 0, "gold")
	p[#p + 1] = B(2.2, 0.6, 4, 0, 27.7, -13.5, "gold")
	p[#p + 1] = B(2.2, 0.6, 4, 0, 27.7, 13.5, "gold")
	-- Drop rods & grapple anchors
	p[#p + 1] = CylY(3.4, 0.55, 0, 24.1, 0, "dark")
	p[#p + 1] = Ball(2.8, 0, 22.0, 0, "anchor")
	p[#p + 1] = CylY(4.8, 0.5, 0, 23.2, -13.5, "dark")
	p[#p + 1] = Ball(2.4, 0, 20.0, -13.5, "anchor")
	p[#p + 1] = CylY(4.8, 0.5, 0, 23.2, 13.5, "dark")
	p[#p + 1] = Ball(2.4, 0, 20.0, 13.5, "anchor")
	-- Corner dock cargo accents
	p[#p + 1] = B(4.8, 2.5, 4.8, -28.5, 1.25, -28.5, "wood")
	p[#p + 1] = B(4.8, 2.5, 4.8, 28.5, 1.25, 28.5, "wood")

	return {
		id = "t4_b01",
		tier = 4,
		style = "shipyard",
		role = "any",
		name = "Cross-Gantry Dock",
		parts = p,
		sockets = {
			{ 0, 14.2, 0 },
			{ 0, -1.3, 0 },
			{ -11, 0.2, -27 },
		},
		anchors = {
			{ 0, 22.0, 0 },
			{ 0, 20.0, -13.5 },
			{ 0, 20.0, 13.5 },
		},
		landing = { 0, 1.0, 25 },
	}
end

-- 2. Mast & Sail Workshop
local function buildMastSailWorkshop()
	local p = {
		-- Split workshop floor (flush Y=0, wood wings + metal center avenue)
		B(24, 4, 68, -22, -2, 0, "wood"),
		B(20, 4, 68, 0, -2, 0, "metal"),
		B(24, 4, 68, 22, -2, 0, "wood"),
		-- Raised supervisor balcony (North band, top Y=12, clear of N port)
		B(36, 1, 10, 0, 11.5, -15, "wood"),
		B(36, 0.8, 1.2, 0, 10.6, -10.6, "steel"),
		B(36, 0.8, 1.2, 0, 10.6, -19.4, "steel"),
		B(1.8, 11, 1.8, -16, 5.5, -11.5, "steel"),
		B(1.8, 11, 1.8, 16, 5.5, -11.5, "steel"),
		B(1.8, 11, 1.8, -16, 5.5, -18.5, "steel"),
		B(1.8, 11, 1.8, 16, 5.5, -18.5, "steel"),
		B(11, 1.6, 0.7, -12, 12.8, -10.4, "steel"),
		B(11, 1.6, 0.7, 12, 12.8, -10.4, "steel"),
		-- Balcony corner lanterns
		B(1.4, 2.0, 1.4, -16, 13.0, -10.5, "lantern", 0, 0, 0, false),
		B(2.2, 0.5, 2.2, -16, 14.25, -10.5, "dark"),
		B(1.4, 2.0, 1.4, 16, 13.0, -10.5, "lantern", 0, 0, 0, false),
		B(2.2, 0.5, 2.2, 16, 14.25, -10.5, "dark"),
		-- Stepped climb crates E of balcony (top 3, 6, 9 -> jump to 12)
		B(4.0, 3, 4.2, 26.5, 1.5, -15, "wood"),
		B(4.0, 6, 4.2, 22.8, 3.0, -15, "wood"),
		B(4.0, 9, 4.2, 19.3, 4.5, -15, "wood"),
		-- SW timber yardarm racks & stacked spars
		B(1.4, 5.2, 6.2, -21, 2.6, 17, "dark"),
		B(1.4, 5.2, 6.2, -11, 2.6, 17, "dark"),
		CylX(18, 2.0, -16, 3.4, 15.6, "wood"),
		CylX(19, 2.2, -16, 5.2, 18.6, "wood"),
		CylX(0.8, 2.5, -24.5, 3.4, 15.6, "gold"),
		CylX(0.8, 2.6, -7.5, 5.2, 18.6, "gold"),
		-- Tall upright workshop mast + horizontal yardarm boom
		CylY(25, 3.0, -15, 12.5, 13, "wood"),
		CylY(0.9, 3.6, -15, 10, 13, "gold"),
		CylY(0.9, 3.6, -15, 20, 13, "gold"),
		CylX(26, 1.6, -9, 20, 13, "wood"),
		B(9.0, 1.0, 1.0, -11.5, 16.5, 13, "steel", 0, 0, 42),
		-- Anchor #1 beneath yardarm boom
		CylY(2.8, 0.45, 2, 18.6, 13, "dark"),
		Ball(2.6, 2, 17.0, 13, "anchor"),
		-- Balcony overhead davit & Anchor #2
		B(1.4, 9.2, 1.4, 0, 16.6, -18.8, "steel"),
		B(1.4, 1.4, 12.0, 0, 20.5, -13.5, "steel"),
		CylY(2.2, 0.45, 0, 19.0, -8, "dark"),
		Ball(2.6, 0, 17.6, -8, "anchor"),
		-- SE folded canvas sail bundles on pallet
		B(13, 0.8, 10, 18, 0.4, 17, "wood"),
		B(10, 2.0, 3.2, 18, 1.8, 14.2, "sand"),
		B(10, 2.0, 3.2, 18, 1.8, 18.6, "sand"),
		CylZ(8.8, 2.4, 18, 4.0, 16.4, "sand"),
		B(6.5, 1.6, 3.0, 21, 3.6, 14.2, "sand"),
		B(0.6, 2.2, 3.5, 15, 1.8, 14.2, "dark"),
		B(0.6, 2.2, 3.5, 21, 1.8, 14.2, "dark"),
		-- NW workshop workbench + lamp
		B(8, 2.8, 4.5, -25, 1.4, -14, "metal"),
		B(1.2, 1.6, 1.2, -28, 3.6, -14, "lantern", 0, 0, 0, false),
		B(1.8, 0.4, 1.8, -28, 4.6, -14, "gold"),
	}
	addLamp(p, -26, 0, -26, 5.2, "dark", "gold")
	addLamp(p, 26, 0, 26, 5.2, "dark", "gold")

	return {
		id = "t4_b02",
		tier = 4,
		style = "shipyard",
		role = "any",
		name = "Mast & Sail Workshop",
		parts = p,
		sockets = {
			{ 0, 12.2, -15 },
			{ 21, 4.6, 14.2 },
			{ -24, 3.0, -14 },
		},
		anchors = {
			{ 2, 17.0, 13 },
			{ 0, 17.6, -8 },
		},
		landing = { 0, 1.0, 22 },
	}
end

-- 3. Double-Winch Abyss Gap
local function buildDoubleWinchAbyssGap()
	local p = {
		-- Wide deck ring leaving central abyss slot X[-21,21] Z[-13,13]
		B(68, 4, 21, 0, -2, -23.5, "metal"),
		B(68, 4, 21, 0, -2, 23.5, "metal"),
		B(13, 4, 26, -27.5, -2, 0, "wood"),
		B(13, 4, 26, 27.5, -2, 0, "wood"),
		-- Deep abyss floor & glowing conduit strip
		B(42, 1, 26, 0, -5.5, 0, "dark"),
		B(38, 0.2, 1.6, 0, -4.9, 0, "accent", 0, 0, 0, false),
		-- Abyss side inner steel girders & escape ledges
		B(42, 2.6, 1.0, 0, -1.4, -12.5, "steel"),
		B(42, 2.6, 1.0, 0, -1.4, 12.5, "steel"),
		B(3.5, 2.5, 6.0, -19.25, -3.75, 0, "dark"),
		B(3.5, 2.5, 6.0, 19.25, -3.75, 0, "dark"),
		-- Twin overhead gantry bases & vertical legs (outside N/S ports)
		B(3.8, 1.0, 3.8, -10, 0.5, -16, "dark"),
		B(3.8, 1.0, 3.8, 10, 0.5, -16, "dark"),
		B(3.8, 1.0, 3.8, -10, 0.5, 16, "dark"),
		B(3.8, 1.0, 3.8, 10, 0.5, 16, "dark"),
		B(2.2, 21, 2.2, -10, 10.5, -16, "steel"),
		B(2.2, 21, 2.2, 10, 10.5, -16, "steel"),
		B(2.2, 21, 2.2, -10, 10.5, 16, "steel"),
		B(2.2, 21, 2.2, 10, 10.5, 16, "steel"),
		-- Twin N-S overhead winch gantry beams + brass caps
		B(2.4, 2.0, 36, -10, 21.5, 0, "steel"),
		B(2.4, 2.0, 36, 10, 21.5, 0, "steel"),
		B(2.8, 0.6, 36, -10, 22.8, 0, "gold"),
		B(2.8, 0.6, 36, 10, 22.8, 0, "gold"),
		-- Overhead twin winch drums
		CylX(3.8, 3.6, -10, 24.4, 0, "dark"),
		CylX(3.8, 3.6, 10, 24.4, 0, "dark"),
		CylX(1.2, 4.2, -10, 24.4, 0, "gold"),
		CylX(1.2, 4.2, 10, 24.4, 0, "gold"),
		-- Cross-braces & suspended mid-abyss bonus inspection deck (top Y=10)
		B(22, 1.2, 1.4, 0, 21.5, -3.2, "steel"),
		B(22, 1.2, 1.4, 0, 21.5, 3.2, "steel"),
		B(8, 1.0, 8, 0, 9.5, 0, "metal"),
		B(8.4, 0.4, 8.4, 0, 8.9, 0, "gold"),
		CylY(11.5, 0.4, -3.5, 15.75, -3.5, "dark"),
		CylY(11.5, 0.4, 3.5, 15.75, -3.5, "dark"),
		CylY(11.5, 0.4, -3.5, 15.75, 3.5, "dark"),
		CylY(11.5, 0.4, 3.5, 15.75, 3.5, "dark"),
		-- Twin drop rods & overhead grapple hooks over the abyss
		CylY(4.4, 0.5, -10, 18.6, 0, "dark"),
		Ball(2.6, -10, 16.0, 0, "anchor"),
		CylY(4.4, 0.5, 10, 18.6, 0, "dark"),
		Ball(2.6, 10, 16.0, 0, "anchor"),
		-- Side corner deck crates
		B(5.0, 2.8, 5.0, -24, 1.4, -24, "wood"),
		B(5.0, 2.8, 5.0, 24, 1.4, 24, "wood"),
	}
	-- 4 abyss corner warning lamp posts
	for _, sx in ipairs({ -22.5, 22.5 }) do
		for _, sz in ipairs({ -14.5, 14.5 }) do
			p[#p + 1] = B(1.2, 2.6, 1.2, sx, 1.3, sz, "dark")
			p[#p + 1] = B(1.4, 1.6, 1.4, sx, 3.4, sz, "lantern", 0, 0, 0, false)
		end
	end

	return {
		id = "t4_b03",
		tier = 4,
		style = "shipyard",
		role = "any",
		name = "Double-Winch Abyss Gap",
		parts = p,
		sockets = {
			{ 0, 10.2, 0 },
			{ 15, 0.2, -19 },
			{ -15, 0.2, 19 },
		},
		anchors = {
			{ -10, 16.0, 0 },
			{ 10, 16.0, 0 },
		},
		landing = { 0, 1.0, 21 },
	}
end

-- 4. Aether Compressor Yard
local function buildAetherCompressorYard()
	local p = {
		-- Flush industrial yard floor (dark center pad + metal port wings)
		B(32, 4, 32, 0, -2, 0, "dark"),
		B(68, 4, 18, 0, -2, -25, "metal"),
		B(68, 4, 18, 0, -2, 25, "metal"),
		B(18, 4, 32, -25, -2, 0, "metal"),
		B(18, 4, 32, 25, -2, 0, "metal"),
		-- Twin monumental brass piston housings (NW & NE)
		B(7.5, 3, 7.5, -14, 1.5, -14, "dark"),
		B(7.5, 3, 7.5, 14, 1.5, -14, "dark"),
		CylY(10, 5.6, -14, 8.0, -14, "gold"),
		CylY(10, 5.6, 14, 8.0, -14, "gold"),
		CylY(1.2, 6.2, -14, 13.4, -14, "gold"),
		CylY(1.2, 6.2, 14, 13.4, -14, "gold"),
		CylY(13, 2.8, -14, 19.5, -14, "steel"),
		CylY(13, 2.8, 14, 19.5, -14, "steel"),
		-- Glowing sight-glass strips on front of pistons
		B(0.8, 6.0, 0.8, -14, 8.0, -11.0, "glass", 0, 0, 0, false, 0.35),
		B(0.8, 6.0, 0.8, 14, 8.0, -11.0, "glass", 0, 0, 0, false, 0.35),
		-- Elevated North service catwalk deck (top Y=12)
		B(40, 1.0, 7.5, 0, 11.5, -14, "metal"),
		B(40, 0.9, 1.2, 0, 10.6, -10.8, "steel"),
		B(40, 0.8, 0.8, 0, 12.4, -17.4, "dark"),
		-- Central glowing glass coolant tube & brass header pipe
		B(6.5, 1.0, 6.5, 0, 12.5, -14, "dark"),
		CylY(11.0, 5.0, 0, 18.5, -14, "glass", false, 0.45),
		CylY(10.6, 1.7, 0, 18.5, -14, "accent", false, 0.1),
		CylY(1.4, 6.0, 0, 24.7, -14, "gold"),
		CylX(30, 1.8, 0, 25.8, -14, "steel"),
		-- South valve towers & overhead pressure pipe canyon
		B(5.0, 1.2, 5.0, -14, 0.6, 14, "dark"),
		B(5.0, 1.2, 5.0, 14, 0.6, 14, "dark"),
		B(3.0, 22, 3.0, -14, 11.0, 14, "steel"),
		B(3.0, 22, 3.0, 14, 11.0, 14, "steel"),
		CylX(30, 1.6, 0, 21.8, 14, "steel"),
		CylX(1.2, 2.8, -7, 21.8, 14, "gold"),
		CylX(1.2, 2.8, 7, 21.8, 14, "gold"),
		CylZ(28, 1.4, -14, 21.8, 0, "steel"),
		CylZ(28, 1.4, 14, 21.8, 0, "steel"),
		-- Forward center anchor jib & twin grapple anchors
		B(1.6, 1.4, 17, 0, 21.8, -6, "gold"),
		CylY(3.4, 0.45, 0, 19.6, 1.5, "dark"),
		Ball(2.5, 0, 17.4, 1.5, "anchor"),
		CylY(3.0, 0.45, 0, 19.8, 14, "dark"),
		Ball(2.5, 0, 18.0, 14, "anchor"),
		-- West climb steps up to catwalk (top 3, 6, 9 -> jump to 12)
		B(4.0, 3, 5.0, -27.5, 1.5, -14, "wood"),
		B(4.0, 6, 5.0, -23.5, 3.0, -14, "wood"),
		B(3.5, 9, 5.0, -20.0, 4.5, -14, "wood"),
		-- SE auxiliary brass valve drum & SW low equipment deck
		CylY(5.5, 3.0, 19, 2.75, 14, "gold"),
		CylY(1.0, 3.6, 19, 5.8, 14, "dark"),
		B(7.0, 2.0, 7.0, -20, 1.0, 14, "metal"),
	}
	addLamp(p, -24, 0, 22, 3.8, "dark", "gold")
	addLamp(p, 24, 0, 22, 3.8, "dark", "gold")

	return {
		id = "t4_b04",
		tier = 4,
		style = "shipyard",
		role = "any",
		name = "Aether Compressor Yard",
		parts = p,
		sockets = {
			{ -7, 12.2, -14 },
			{ 7, 12.2, -14 },
			{ -20, 2.2, 14 },
		},
		anchors = {
			{ 0, 17.4, 1.5 },
			{ 0, 18.0, 14 },
		},
		landing = { 0, 1.0, 21 },
	}
end

-- 5. Dockmaster Office Deck
local function buildDockmasterOfficeDeck()
	local p = {
		-- Split boardwalk & iron quay floor (flush Y=0)
		B(22, 4, 68, -23, -2, 0, "metal"),
		B(24, 4, 68, 0, -2, 0, "wood"),
		B(22, 4, 68, 23, -2, 0, "metal"),
		-- Dockmaster Office Shack (NW quadrant, clear of N & W ports)
		B(16.8, 1.4, 14.8, -16, 0.7, -15, "dark"),
		B(15.6, 8.2, 13.6, -16, 5.5, -15, "wood"),
		B(1.6, 9.6, 1.6, -23.6, 4.8, -21.6, "steel"),
		B(1.6, 9.6, 1.6, -8.4, 4.8, -21.6, "steel"),
		B(1.6, 9.6, 1.6, -23.6, 4.8, -8.4, "steel"),
		B(1.6, 9.6, 1.6, -8.4, 4.8, -8.4, "steel"),
		-- Glowing amber office windows, sills, door & porch light
		B(3.4, 2.8, 0.4, -19.5, 5.6, -8.1, "lantern", 0, 0, 0, false),
		B(3.4, 2.8, 0.4, -12.5, 5.6, -8.1, "lantern", 0, 0, 0, false),
		B(4.0, 0.5, 0.9, -19.5, 4.0, -8.0, "dark"),
		B(4.0, 0.5, 0.9, -12.5, 4.0, -8.0, "dark"),
		B(0.4, 3.0, 5.4, -8.1, 5.6, -15, "lantern", 0, 0, 0, false),
		B(0.6, 3.2, 0.5, -8.0, 5.6, -15, "dark"),
		B(0.9, 0.5, 6.2, -8.0, 4.0, -15, "dark"),
		B(2.8, 4.2, 0.4, -16, 3.4, -8.05, "dark"),
		B(1.0, 1.0, 0.8, -16, 6.2, -7.8, "lantern", 0, 0, 0, false),
		-- Flat slate rooftop lookout terrace (top Y=10.6)
		B(18.0, 1.0, 16.0, -16, 10.1, -15, "slate"),
		B(17.2, 1.6, 0.6, -16, 11.4, -22.6, "steel"),
		B(0.6, 1.6, 14.6, -24.6, 11.4, -15, "steel"),
		B(0.6, 1.6, 6.6, -7.4, 11.4, -19, "steel"),
		-- Rooftop radio box & harbor beacon mast
		B(4.2, 2.2, 3.4, -19.5, 11.7, -13.5, "metal"),
		B(1.0, 1.0, 1.0, -19.5, 13.3, -13.5, "lantern", 0, 0, 0, false),
		CylY(13.0, 1.2, -22, 17.1, -20.5, "steel"),
		B(2.4, 2.6, 2.4, -22, 24.4, -20.5, "lantern", 0, 0, 0, false),
		Ball(3.0, -22, 26.0, -20.5, "gold"),
		-- West stepped access crates up to rooftop (top 2.6, 5.2, 7.8)
		B(4.0, 2.6, 4.2, -27.5, 1.3, -19.5, "wood"),
		B(4.0, 5.2, 4.2, -27.5, 2.6, -15.0, "wood"),
		B(4.0, 7.8, 4.2, -27.5, 3.9, -10.5, "wood"),
		-- Rooftop NE jib holding Anchor #1
		B(1.4, 10.0, 1.4, -9.2, 15.6, -15, "steel"),
		B(11.0, 1.2, 1.2, -4.5, 20.0, -15, "steel"),
		CylY(2.6, 0.45, 0, 18.5, -15, "dark"),
		Ball(2.5, 0, 16.8, -15, "anchor"),
		-- SE loading plinth & cargo crane holding Anchor #2
		B(12.0, 3.2, 10.0, 18, 1.6, 15, "metal"),
		B(4.2, 1.4, 4.2, 21, 3.9, 17.5, "dark"),
		B(2.2, 18.0, 2.2, 21, 13.6, 17.5, "steel"),
		B(22.6, 1.6, 1.6, 13, 21.8, 9.5, "steel", 0, -45, 0),
		B(3.4, 2.4, 3.4, 22.8, 21.8, 19.3, "dark", 0, -45, 0),
		CylY(3.8, 0.45, 5, 19.6, 1.5, "dark"),
		Ball(2.6, 5, 17.0, 1.5, "anchor"),
		-- NE harbor bollard, cargo crate & lamp post
		CylY(0.6, 2.8, 22, 0.3, -20, "dark"),
		CylY(2.2, 1.6, 22, 1.4, -20, "gold"),
		B(4.4, 2.8, 4.4, 18, 1.4, -14, "wood"),
		B(4.7, 0.5, 4.7, 18, 2.3, -14, "gold"),
	}
	addLamp(p, 16, 0, -21, 5.4, "dark", "gold")

	return {
		id = "t4_b05",
		tier = 4,
		style = "shipyard",
		role = "any",
		name = "Dockmaster Office Deck",
		parts = p,
		sockets = {
			{ -13, 10.8, -15 },
			{ 15, 3.4, 13.5 },
			{ 18, 3.0, -14 },
		},
		anchors = {
			{ 0, 16.8, -15 },
			{ 5, 17.0, 1.5 },
		},
		landing = { 0, 1.0, 18 },
	}
end

-- 6. Supply Crate Stackyard
local function buildSupplyCrateStackyard()
	local p = {
		-- Clean crossroad floor (slate wings + metal center avenue)
		B(24, 4, 68, -22, -2, 0, "slate"),
		B(20, 4, 68, 0, -2, 0, "metal"),
		B(24, 4, 68, 22, -2, 0, "slate"),
		-- SW stack (0 -> 3 -> 6)
		B(8.0, 3.0, 8.0, -15, 1.5, 16, "wood"),
		B(8.3, 0.5, 1.2, -15, 2.6, 16, "gold"),
		B(6.5, 3.0, 6.5, -16, 4.5, 16, "dark"),
		B(5.0, 3.0, 5.0, -23, 1.5, 22, "wood"),
		-- SE stack (0 -> 4 -> 8)
		B(10.0, 4.0, 9.0, 16, 2.0, 16, "wood"),
		B(10.3, 0.5, 9.3, 16, 3.6, 16, "gold"),
		B(7.5, 4.0, 7.0, 16.5, 6.0, 16, "steel"),
		B(5.0, 4.0, 5.0, 16, 2.0, 24, "wood"),
		-- NE tall stack (0 -> 5 -> 9 -> 12)
		B(12.0, 5.0, 10.0, 17, 2.5, -17, "dark"),
		B(12.3, 0.5, 10.3, 17, 4.6, -17, "gold"),
		B(9.0, 4.0, 8.0, 18, 7.0, -17, "wood"),
		B(7.5, 3.0, 6.5, 18.5, 10.5, -17, "metal"),
		B(4.5, 4.0, 5.0, 25, 2.0, -11, "wood"),
		-- NW gilded treasure stack (0 -> 5 -> 10)
		B(11.0, 5.0, 10.0, -17, 2.5, -17, "wood"),
		B(11.3, 0.5, 10.3, -17, 4.6, -17, "gold"),
		B(8.5, 5.0, 7.5, -17, 7.5, -17, "gold"),
		B(4.5, 3.0, 5.0, -25, 1.5, -11, "wood"),
		-- Twin East-West overhead loading gantry rails
		B(2.2, 23, 2.2, -25.5, 11.5, -17, "steel"),
		B(2.2, 23, 2.2, 25.5, 11.5, -17, "steel"),
		B(2.2, 23, 2.2, -25.5, 11.5, 16, "steel"),
		B(2.2, 23, 2.2, 25.5, 11.5, 16, "steel"),
		B(54, 2.0, 2.2, 0, 23, -17, "steel"),
		B(54, 2.0, 2.2, 0, 23, 16, "steel"),
		B(54, 0.5, 2.6, 0, 24.25, -17, "gold"),
		B(54, 0.5, 2.6, 0, 24.25, 16, "gold"),
		-- Trolleys, drop rods & twin grapple anchors
		B(4.2, 2.2, 3.0, 0, 20.9, -17, "dark"),
		B(4.2, 2.2, 3.0, 0, 20.9, 16, "dark"),
		CylY(3.4, 0.45, 0, 18.6, -17, "dark"),
		CylY(3.4, 0.45, 0, 18.6, 16, "dark"),
		Ball(2.6, 0, 16.5, -17, "anchor"),
		Ball(2.6, 0, 16.5, 16, "anchor"),
	}
	-- 4 central court corner lamp posts
	for _, sx in ipairs({ -10.2, 10.2 }) do
		for _, sz in ipairs({ -10.2, 10.2 }) do
			addLamp(p, sx, 0, sz, 3.2, "dark", "gold")
		end
	end

	return {
		id = "t4_b06",
		tier = 4,
		style = "shipyard",
		role = "any",
		name = "Supply Crate Stackyard",
		parts = p,
		sockets = {
			{ 18.5, 12.2, -17 },
			{ -17, 10.2, -17 },
			{ 16.5, 8.2, 16 },
		},
		anchors = {
			{ 0, 16.5, -17 },
			{ 0, 16.5, 16 },
		},
		landing = { 0, 1.0, 20 },
	}
end

-- 7. Suspension Anchor Pylon
local function buildSuspensionAnchorPylon()
	local p = {
		-- Flat deck apron (flush Y=0)
		B(24, 4, 24, 0, -2, 0, "slate"),
		B(68, 4, 22, 0, -2, -23, "metal"),
		B(68, 4, 22, 0, -2, 23, "metal"),
		B(22, 4, 24, -23, -2, 0, "metal"),
		B(22, 4, 24, 23, -2, 0, "metal"),
		-- Central braced steel pylon plinth & 4 corner legs
		B(11, 1.8, 11, 0, 0.9, 0, "dark"),
		B(12, 0.5, 12, 0, 0.25, 0, "gold"),
		B(1.6, 20.0, 1.6, -3.2, 11.8, -3.2, "steel"),
		B(1.6, 20.0, 1.6, 3.2, 11.8, -3.2, "steel"),
		B(1.6, 20.0, 1.6, -3.2, 11.8, 3.2, "steel"),
		B(1.6, 20.0, 1.6, 3.2, 11.8, 3.2, "steel"),
		B(8.4, 1.0, 8.4, 0, 7.2, 0, "dark"),
		-- Elevated wood lookout platform (top Y=14)
		B(13.5, 1.0, 13.5, 0, 13.5, 0, "wood"),
		B(14.0, 0.7, 14.0, 0, 12.65, 0, "steel"),
		B(0.8, 1.8, 0.8, -6.1, 14.9, -6.1, "gold"),
		B(0.8, 1.8, 0.8, 6.1, 14.9, -6.1, "gold"),
		B(0.8, 1.8, 0.8, -6.1, 14.9, 6.1, "gold"),
		B(0.8, 1.8, 0.8, 6.1, 14.9, 6.1, "gold"),
		-- Upper mast head, central shaft & glowing beacon finial (top Y=35.6)
		B(8.8, 1.4, 8.8, 0, 21.5, 0, "steel"),
		CylY(31.0, 2.6, 0, 17.3, 0, "dark"),
		CylY(1.2, 4.6, 0, 23.0, 0, "gold"),
		CylY(10.0, 1.8, 0, 28.0, 0, "steel"),
		CylY(0.6, 4.0, 0, 32.2, 0, "gold"),
		Ball(3.2, 0, 34.0, 0, "lantern", false),
		-- Twin angled outrigger grapple bars (East & West)
		B(19.0, 1.5, 1.8, 11, 24.4, 0, "steel", 0, 0, 15),
		B(19.0, 1.5, 1.8, -11, 24.4, 0, "steel", 0, 0, -15),
		B(13.8, 0.7, 0.9, 7.5, 20.6, 0, "gold", 0, 0, 37),
		B(13.8, 0.7, 0.9, -7.5, 20.6, 0, "gold", 0, 0, -37),
		B(1.4, 2.0, 2.4, 19.4, 26.7, 0, "gold"),
		B(1.4, 2.0, 2.4, -19.4, 26.7, 0, "gold"),
		CylY(7.8, 0.45, 19.0, 22.2, 0, "dark"),
		CylY(7.8, 0.45, -19.0, 22.2, 0, "dark"),
		Ball(2.8, 19.0, 17.5, 0, "anchor"),
		Ball(2.8, -19.0, 17.5, 0, "anchor"),
		-- Corner timber equipment pads
		B(7.0, 2.5, 7.0, -15, 1.25, 15, "wood"),
		B(7.3, 0.5, 7.3, -15, 2.0, 15, "gold"),
		B(7.0, 2.5, 7.0, 15, 1.25, -15, "wood"),
		B(7.3, 0.5, 7.3, 15, 2.0, -15, "gold"),
	}
	-- 4 outer mooring lantern bollards
	for _, sx in ipairs({ -22, 22 }) do
		for _, sz in ipairs({ -22, 22 }) do
			p[#p + 1] = CylY(3.2, 1.8, sx, 1.6, sz, "dark")
			p[#p + 1] = Ball(1.4, sx, 3.6, sz, "lantern", false)
		end
	end

	return {
		id = "t4_b07",
		tier = 4,
		style = "shipyard",
		role = "any",
		name = "Suspension Anchor Pylon",
		parts = p,
		sockets = {
			{ 4.8, 14.2, 0 },
			{ 15, 2.7, -15 },
			{ -15, 2.7, 15 },
		},
		anchors = {
			{ 19.0, 17.5, 0 },
			{ -19.0, 17.5, 0 },
		},
		landing = { 0, 1.0, 21 },
	}
end

-- 8. Boiler Chimney Terrace
local function buildBoilerChimneyTerrace()
	local p = {
		-- Split floor apron (flush Y=0)
		B(25, 4, 68, -21.5, -2, 0, "metal"),
		B(18, 4, 68, 0, -2, 0, "slate"),
		B(25, 4, 68, 21.5, -2, 0, "metal"),
		-- Twin boiler masonry saddles & horizontal iron drums
		B(13, 3.0, 10, -16, 1.5, -15, "dark"),
		B(13, 3.0, 10, 16, 1.5, -15, "dark"),
		CylX(13, 8.2, -16, 6.2, -15, "dark"),
		CylX(13, 8.2, 16, 6.2, -15, "dark"),
		CylX(1.0, 8.7, -12.5, 6.2, -15, "gold"),
		CylX(1.0, 8.7, -19.5, 6.2, -15, "gold"),
		CylX(1.0, 8.7, 12.5, 6.2, -15, "gold"),
		CylX(1.0, 8.7, 19.5, 6.2, -15, "gold"),
		-- Glowing amber hearth fireboxes
		B(3.6, 1.8, 0.4, -16, 1.6, -9.85, "lantern", 0, 0, 0, false),
		B(3.6, 1.8, 0.4, 16, 1.6, -9.85, "lantern", 0, 0, 0, false),
		-- Twin towering iron chimneys with brass rims & steam rings
		CylY(18.0, 3.4, -20, 18.0, -15, "dark"),
		CylY(18.0, 3.4, 20, 18.0, -15, "dark"),
		CylY(1.2, 4.4, -20, 27.0, -15, "gold"),
		CylY(1.2, 4.4, 20, 27.0, -15, "gold"),
		CylY(0.9, 4.0, -20, 29.0, -15, "glass", false, 0.55),
		CylY(0.9, 4.0, 20, 29.0, -15, "glass", false, 0.55),
		-- Flat boiler terrace decks (top Y=11)
		B(12.0, 1.0, 9.0, -16, 10.5, -15, "steel"),
		B(12.0, 1.0, 9.0, 16, 10.5, -15, "steel"),
		-- Arched steel catwalk bridge (crown top Y=13.5)
		B(8.5, 1.0, 6.2, 0, 13.0, -15, "metal"),
		B(6.8, 1.0, 6.2, -7.1, 11.75, -15, "steel", 0, 0, 23.5),
		B(6.8, 1.0, 6.2, 7.1, 11.75, -15, "steel", 0, 0, -23.5),
		B(6.8, 0.6, 1.2, -7.1, 11.0, -15, "gold", 0, 0, 23.5),
		B(6.8, 0.6, 1.2, 7.1, 11.0, -15, "gold", 0, 0, -23.5),
		B(8.5, 1.8, 0.5, 0, 14.4, -17.9, "steel"),
		-- Chimney tie pipe & Anchor #1 above bridge crown
		CylX(40, 1.4, 0, 23.5, -15, "steel"),
		CylY(3.4, 0.45, 0, 21.1, -15, "dark"),
		Ball(2.6, 0, 18.8, -15, "anchor"),
		-- Side boiler access steps (top 4, 7.5 -> hop to 11)
		B(4.0, 4.0, 6.0, -27.5, 2.0, -15, "wood"),
		B(4.0, 7.5, 6.0, -23.5, 3.75, -15, "wood"),
		B(4.0, 4.0, 6.0, 27.5, 2.0, -15, "wood"),
		B(4.0, 7.5, 6.0, 23.5, 3.75, -15, "wood"),
		-- SE crane post holding Anchor #2 over center court
		B(1.8, 20.0, 1.8, 14, 10.0, 13, "steel"),
		B(13.5, 1.2, 1.2, 9.5, 19.5, 8.5, "steel", 0, -45, 0),
		CylY(2.8, 0.45, 5, 17.6, 4, "dark"),
		Ball(2.6, 5, 16.0, 4, "anchor"),
		-- SW timber storage bin
		B(7.0, 2.4, 6.0, -22, 1.2, 18, "wood"),
		B(7.3, 0.5, 6.3, -22, 2.0, 18, "gold"),
	}
	-- 3 lantern work-posts framing south terrace
	addLamp(p, -14, 0, 13, 6.4, "dark", "gold")
	addLamp(p, -14, 0, 23, 6.4, "dark", "gold")
	addLamp(p, 14, 0, 23, 6.4, "dark", "gold")

	return {
		id = "t4_b08",
		tier = 4,
		style = "shipyard",
		role = "any",
		name = "Boiler Chimney Terrace",
		parts = p,
		sockets = {
			{ 0, 13.7, -15 },
			{ -14, 11.2, -15 },
			{ -22, 2.6, 18 },
		},
		anchors = {
			{ 0, 18.8, -15 },
			{ 5, 16.0, 4 },
		},
		landing = { 0, 1.0, 22 },
	}
end

-- 9. Skiff Bow Drydock
local function buildSkiffBowDrydock()
	local p = {
		-- Flat shipyard drydock apron (flush Y=0)
		B(24, 4, 68, -22, -2, 0, "slate"),
		B(20, 4, 68, 0, -2, 0, "metal"),
		B(24, 4, 68, 22, -2, 0, "slate"),
		-- Iron drydock cradles aligned diagonally NW -> SE (-45 deg around Y)
		B(3.0, 2.2, 15.0, -20.2, 1.1, -20.2, "dark", 0, -45, 0),
		B(2.8, 2.2, 13.0, -14.6, 1.1, -14.6, "dark", 0, -45, 0),
		B(3.0, 6.2, 2.2, -24.5, 4.0, -16.0, "steel", 0, -45, 0),
		B(3.0, 6.2, 2.2, -16.0, 4.0, -24.5, "steel", 0, -45, 0),
		B(2.8, 6.2, 2.0, -18.2, 4.0, -11.0, "steel", 0, -45, 0),
		B(2.8, 6.2, 2.0, -11.0, 4.0, -18.2, "steel", 0, -45, 0),
		-- Timber skyship prow hull layers + brass prow plate
		B(18.0, 2.0, 5.2, -16.7, 3.0, -16.7, "dark", 0, -45, 0),
		B(16.5, 3.4, 9.2, -17.1, 5.6, -17.1, "wood", 0, -45, 0),
		B(17.5, 3.0, 11.4, -17.4, 8.2, -17.4, "wood", 0, -45, 0),
		B(8.0, 5.6, 6.2, -12.1, 6.8, -12.1, "wood", 0, -45, 0),
		B(8.0, 2.6, 2.4, -11.2, 3.6, -11.2, "dark", 0, -45, 0),
		B(6.5, 5.2, 2.2, -10.0, 7.6, -10.0, "gold", 0, -45, 0),
		-- Forecastle walkable deck (top Y=10.3) & gold gunwales
		B(16.8, 1.0, 10.6, -17.4, 9.8, -17.4, "wood", 0, -45, 0),
		B(16.2, 1.6, 0.7, -21.0, 11.0, -13.8, "gold", 0, -45, 0),
		B(16.2, 1.6, 0.7, -13.8, 11.0, -21.0, "gold", 0, -45, 0),
		-- 4 glowing amber hull portholes (port & starboard)
		B(1.8, 1.4, 0.4, -22.5, 5.8, -15.8, "lantern", 0, -45, 0, false),
		B(1.8, 1.4, 0.4, -18.5, 5.8, -11.8, "lantern", 0, -45, 0, false),
		B(1.8, 1.4, 0.4, -15.8, 5.8, -22.5, "lantern", 0, -45, 0, false),
		B(1.8, 1.4, 0.4, -11.8, 5.8, -18.5, "lantern", 0, -45, 0, false),
		-- Stern deck lanterns on gunwale ends
		B(1.4, 1.8, 1.4, -26.2, 12.7, -19.0, "lantern", 0, 0, 0, false),
		B(1.4, 1.8, 1.4, -19.0, 12.7, -26.2, "lantern", 0, 0, 0, false),
		-- Sweeping bowsprit & Anchor #1 over center crossroads
		CylX(23.0, 2.0, -3.6, 14.7, -3.6, "wood", 0, -45, 23),
		Ball(2.4, 3.8, 19.2, 3.8, "gold"),
		CylY(2.6, 0.45, 3.8, 17.6, 3.8, "dark"),
		Ball(2.8, 3.8, 16.0, 3.8, "anchor"),
		-- Stub foremast, crow's nest, yardarm & masthead beacon
		CylY(18.0, 2.4, -17.4, 19.3, -17.4, "wood"),
		CylY(1.2, 5.2, -17.4, 22.5, -17.4, "gold"),
		B(16.0, 1.3, 1.3, -17.4, 25.0, -17.4, "wood", 0, 45, 0),
		Ball(2.2, -17.4, 29.2, -17.4, "lantern", false),
		-- SE drydock scaffolding tower (top Y=12) + climb steps (top 4, 8)
		B(2.2, 10.8, 9.0, 14.8, 5.4, 17.5, "steel"),
		B(2.2, 10.8, 9.0, 22.2, 5.4, 17.5, "steel"),
		B(9.5, 1.2, 9.5, 18.5, 11.4, 17.5, "wood"),
		B(5.0, 4.0, 5.0, 26.5, 2.0, 17.5, "wood"),
		B(5.0, 8.0, 5.0, 26.5, 4.0, 22.5, "steel"),
		-- SW harbor davit crane holding Anchor #2
		B(4.0, 1.2, 4.0, -20, 0.6, 18, "dark"),
		B(2.0, 22.0, 2.0, -20, 11.5, 18, "steel"),
		B(14.0, 1.4, 1.4, -15, 22.0, 15, "steel", 0, 31, 0),
		CylY(3.8, 0.45, -10, 19.6, 12, "dark"),
		Ball(2.6, -10, 17.0, 12, "anchor"),
		-- NE drydock bollards & supply crate
		B(1.4, 3.2, 1.4, 16, 1.6, -19, "dark"),
		B(1.4, 1.6, 1.4, 16, 4.0, -19, "lantern", 0, 0, 0, false),
		B(1.4, 3.2, 1.4, 16, 1.6, -11, "dark"),
		B(1.4, 1.6, 1.4, 16, 4.0, -11, "lantern", 0, 0, 0, false),
		B(5.0, 3.0, 5.0, 18, 1.5, -15, "wood"),
		B(5.3, 0.5, 5.3, 18, 2.5, -15, "gold"),
	}

	return {
		id = "t4_b09",
		tier = 4,
		style = "shipyard",
		role = "any",
		name = "Skiff Bow Drydock",
		parts = p,
		sockets = {
			{ -14.6, 10.5, -14.6 },
			{ 18.5, 12.2, 17.5 },
			{ 18, 3.2, -15 },
		},
		anchors = {
			{ 3.8, 16.0, 3.8 },
			{ -10, 17.0, 12 },
		},
		landing = { 0, 1.0, 22 },
	}
end

return {
	buildCrossGantryDock(),
	buildMastSailWorkshop(),
	buildDoubleWinchAbyssGap(),
	buildAetherCompressorYard(),
	buildDockmasterOfficeDeck(),
	buildSupplyCrateStackyard(),
	buildSuspensionAnchorPylon(),
	buildBoilerChimneyTerrace(),
	buildSkiffBowDrydock(),
}
