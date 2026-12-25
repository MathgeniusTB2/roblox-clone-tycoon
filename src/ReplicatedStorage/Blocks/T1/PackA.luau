-- Tier 1 ("basin" / Sunlit Harbor Basin) modular block presets: Pack A (t1_a01..t1_a09)
-- Pure-data Luau ModuleScript. Local footprint X/Z in [-34, +34], port walkable top Y = 0.

local function emit(parts, sx, sy, sz, px, py, pz, m, s, r, c, tr)
	local pt = {
		sz = { sx, sy, sz },
		p = { px, py, pz },
		m = m,
	}
	if s and s ~= "Block" then
		pt.s = s
	end
	if r and (r[1] ~= 0 or r[2] ~= 0 or r[3] ~= 0) then
		pt.r = r
	end
	if c == false or m == "water" or m == "leaf" or m == "glass" or m == "lantern" or m == "accent" then
		pt.c = false
	end
	if tr and tr ~= 0 then
		pt.tr = tr
	end
	parts[#parts + 1] = pt
end

-- Block whose top face sits at exactly topY
local function slab(parts, px, topY, pz, sx, h, sz, m, r, c, tr)
	emit(parts, sx, h, sz, px, topY - h * 0.5, pz, m, "Block", r, c, tr)
end

-- Block whose bottom face rests at exactly baseY
local function box(parts, px, baseY, pz, sx, h, sz, m, r, c, tr)
	emit(parts, sx, h, sz, px, baseY + h * 0.5, pz, m, "Block", r, c, tr)
end

-- Upright cylinder (round axis is X in Roblox, so rotate Z=90)
local function cyl(parts, px, baseY, pz, h, diam, m, c, tr)
	emit(parts, h, diam, diam, px, baseY + h * 0.5, pz, m, "Cyl", { 0, 0, 90 }, c, tr)
end

-- Layered Mediterranean cypress planter (3 crisp parts)
local function cypressUrn(parts, px, baseY, pz, sc)
	local s = sc or 1.0
	box(parts, px, baseY, pz, 4.4 * s, 2.2 * s, 4.4 * s, "stone")
	cyl(parts, px, baseY + 2.2 * s, pz, 4.8 * s, 3.4 * s, "leaf", false)
	cyl(parts, px, baseY + 6.4 * s, pz, 3.8 * s, 2.1 * s, "leaf", false)
end

-- Warm harbor cage lantern on brass post (2 crisp parts)
local function lanternPost(parts, px, baseY, pz, h)
	local stem = h or 4.6
	cyl(parts, px, baseY, pz, stem, 0.75, "gold")
	emit(parts, 1.5, 1.9, 1.5, px, baseY + stem + 0.95, pz, "lantern", "Block", nil, false)
end

local function buildA01()
	local p = {}
	-- Outer limestone court framing a sunken 26x26 central basin
	slab(p, 0, 0, -23.5, 68, 4, 21, "sand")
	slab(p, 0, 0, 23.5, 68, 4, 21, "sand")
	slab(p, -23.5, 0, 0, 21, 4, 26, "sand")
	slab(p, 23.5, 0, 0, 21, 4, 26, "sand")
	-- Basin floor and translucent turquoise water
	slab(p, 0, -2.5, 0, 28, 2.0, 28, "slate")
	slab(p, 0, -0.7, 0, 26, 1.6, 26, "water", nil, false, 0.34)
	-- Flush slate rim inlay borders around basin edges
	slab(p, 0, 0.08, -13.6, 28.4, 0.16, 1.2, "slate")
	slab(p, 0, 0.08, 13.6, 28.4, 0.16, 1.2, "slate")
	slab(p, -13.6, 0.08, 0, 1.2, 0.16, 26.0, "slate")
	slab(p, 13.6, 0.08, 0, 1.2, 0.16, 26.0, "slate")
	-- Four flush causeway bridges creating a quatrefoil water court
	slab(p, 0, 0, -10.0, 6.4, 3.0, 6.0, "sand")
	slab(p, 0, 0, 10.0, 6.4, 3.0, 6.0, "sand")
	slab(p, -10.0, 0, 0, 6.0, 3.0, 6.4, "sand")
	slab(p, 10.0, 0, 0, 6.0, 3.0, 6.4, "sand")
	-- Central stepped fountain island & brass-capped spire
	slab(p, 0, 1.4, 0, 14.0, 4.2, 14.0, "sand")
	slab(p, 0, 1.48, 0, 14.6, 0.32, 14.6, "gold")
	slab(p, 0, 3.2, 0, 6.8, 1.8, 6.8, "stone")
	cyl(p, 0, 3.2, 0, 4.4, 2.8, "sand")
	cyl(p, 0, 7.6, 0, 0.55, 5.2, "gold")
	slab(p, 0, 3.65, 0, 5.4, 0.45, 5.4, "water", nil, false, 0.36)
	emit(p, 2.2, 2.2, 2.2, 0, 9.1, 0, "gold", "Ball")
	-- Risk-reward elevated NE overlook terrace (+3.0 -> +6.2)
	box(p, 21.2, 0, -24.0, 7.5, 3.0, 7.5, "sand")
	box(p, 21.2, 0, -15.5, 8.6, 6.2, 8.0, "sand")
	slab(p, 21.2, 6.32, -15.5, 9.0, 0.35, 8.4, "gold")
	-- Four corner cypress urns (3 parts each = 12)
	cypressUrn(p, -26.5, 0, -26.5, 1.05)
	cypressUrn(p, 26.5, 0, -26.5, 1.05)
	cypressUrn(p, -26.5, 0, 26.5, 1.05)
	cypressUrn(p, 26.5, 0, 26.5, 1.05)
	-- Four warm basin-corner lanterns (2 parts each = 8)
	lanternPost(p, -14.8, 0, -14.8, 4.6)
	lanternPost(p, 14.8, 0, -14.8, 4.6)
	lanternPost(p, -14.8, 0, 14.8, 4.6)
	lanternPost(p, 14.8, 0, 14.8, 4.6)

	return {
		id = "t1_a01",
		tier = 1,
		style = "basin",
		role = "any",
		name = "Sunken Fountain Court",
		parts = p,
		sockets = {
			{ 0.0, 1.68, 5.2 },
			{ 21.2, 6.52, -15.5 },
			{ -19.5, 0.2, 19.5 },
		},
		anchors = {},
		landing = { 0.0, 1.0, 21.5 },
	}
end

local function buildA02()
	local p = {}
	-- Recessed harbor seabed & turquoise water sheet
	slab(p, 0, -3.5, 0, 68, 2.0, 68, "slate")
	slab(p, 0, -1.1, 0, 68, 2.2, 68, "water", nil, false, 0.32)
	-- Central timber pier platform + 4 wide cardinal dock arms (Y=0)
	slab(p, 0, 0, 0, 26, 1.6, 26, "wood")
	slab(p, 0, 0, -23.5, 16, 1.6, 21, "wood")
	slab(p, 0, 0, 23.5, 16, 1.6, 21, "wood")
	slab(p, -23.5, 0, 0, 21, 1.6, 16, "wood")
	slab(p, 23.5, 0, 0, 21, 1.6, 16, "wood")
	-- Subtle flush limestone threshold strips flanking port outer borders
	slab(p, -8.5, 0.35, -23.5, 1.2, 2.0, 20.0, "stone")
	slab(p, 8.5, 0.35, -23.5, 1.2, 2.0, 20.0, "stone")
	slab(p, -8.5, 0.35, 23.5, 1.2, 2.0, 20.0, "stone")
	slab(p, 8.5, 0.35, 23.5, 1.2, 2.0, 20.0, "stone")
	slab(p, -23.5, 0.35, -8.5, 20.0, 2.0, 1.2, "stone")
	slab(p, -23.5, 0.35, 8.5, 20.0, 2.0, 1.2, "stone")
	slab(p, 23.5, 0.35, -8.5, 20.0, 2.0, 1.2, "stone")
	slab(p, 23.5, 0.35, 8.5, 20.0, 2.0, 1.2, "stone")
	-- Under-pier mooring pilings at central corners
	cyl(p, -14.2, -3.5, -14.2, 6.2, 2.6, "wood")
	cyl(p, 14.2, -3.5, -14.2, 6.2, 2.6, "wood")
	cyl(p, -14.2, -3.5, 14.2, 6.2, 2.6, "wood")
	cyl(p, 14.2, -3.5, 14.2, 6.2, 2.6, "wood")
	-- Brass piling collar caps
	cyl(p, -14.2, 2.5, -14.2, 0.45, 2.9, "gold")
	cyl(p, 14.2, 2.5, -14.2, 0.45, 2.9, "gold")
	cyl(p, -14.2, 2.5, 14.2, 0.45, 2.9, "gold")
	cyl(p, 14.2, 2.5, 14.2, 0.45, 2.9, "gold")
	-- NE stacked cargo crates (climbable +3.0 -> +6.0)
	box(p, 10.0, 0, -10.0, 5.2, 3.0, 5.2, "wood")
	box(p, 9.6, 3.0, -9.6, 4.4, 3.0, 4.4, "wood")
	box(p, 9.6, 5.65, -9.6, 4.6, 0.3, 4.6, "gold")
	-- NW floating cargo barge (hop across narrow harbor channel!)
	slab(p, -22.5, 0, -22.5, 13.0, 1.8, 11.0, "wood")
	slab(p, -22.5, 0.08, -22.5, 13.4, 0.35, 11.4, "gold")
	box(p, -25.8, 0, -25.2, 3.6, 2.6, 3.6, "wood")
	-- SE raised harbor cargo gantry (+3.4 -> +7.0)
	box(p, 10.5, 0, 10.5, 5.0, 3.4, 5.0, "wood")
	slab(p, 21.5, 7.0, 21.5, 12.0, 1.4, 12.0, "wood")
	cyl(p, 16.5, -3.5, 16.5, 9.1, 1.8, "wood")
	cyl(p, 26.5, -3.5, 16.5, 9.1, 1.8, "wood")
	cyl(p, 16.5, -3.5, 26.5, 9.1, 1.8, "wood")
	cyl(p, 26.5, -3.5, 26.5, 9.1, 1.8, "wood")
	-- SW timber bollard & crates accent
	box(p, -10.0, 0, 10.0, 4.8, 2.6, 4.8, "wood")
	cyl(p, -10.0, 2.6, 10.0, 2.2, 2.4, "stone")
	-- Outer pier mooring bollards (outside port corridors)
	cyl(p, -10.6, 0, -28.0, 2.2, 1.8, "stone")
	cyl(p, 10.6, 0, 28.0, 2.2, 1.8, "stone")
	-- Two warm harbor lantern posts on stone pier curbs (clear of crates & ports)
	lanternPost(p, -8.5, 0.35, -14.5, 5.0)
	lanternPost(p, 8.5, 0.35, 14.5, 5.0)
	-- Deck compass trim strip
	slab(p, 0, 0.06, 0, 12.0, 0.12, 12.0, "slate")

	return {
		id = "t1_a02",
		tier = 1,
		style = "basin",
		role = "any",
		name = "Harbor Timber Pier",
		parts = p,
		sockets = {
			{ 9.6, 6.2, -9.6 },
			{ -22.5, 0.28, -22.5 },
			{ 21.5, 7.2, 21.5 },
		},
		anchors = {},
		landing = { 0.0, 1.0, 0.0 },
	}
end

local function buildA03()
	local p = {}
	-- Full limestone courtyard floor
	slab(p, 0, 0, 0, 68, 4, 68, "sand")
	-- Subtle flush slate axial runners framing central court
	slab(p, -10.5, 0.08, 0, 2.0, 0.16, 44.0, "slate")
	slab(p, 10.5, 0.08, 0, 2.0, 0.16, 44.0, "slate")
	slab(p, 0, 0.08, -10.5, 19.0, 0.16, 2.0, "slate")
	slab(p, 0, 0.08, 10.5, 19.0, 0.16, 2.0, "slate")
	-- West colonnade piers (wide opening Z in [-8.5, +8.5] for W port)
	box(p, -16, 0, -21.5, 3.6, 15.0, 3.6, "sand")
	box(p, -16, 0, -10.8, 3.6, 15.0, 3.6, "sand")
	box(p, -16, 0, 10.8, 3.6, 15.0, 3.6, "sand")
	box(p, -16, 0, 21.5, 3.6, 15.0, 3.6, "sand")
	-- East colonnade piers (wide opening Z in [-8.5, +8.5] for E port)
	box(p, 16, 0, -21.5, 3.6, 15.0, 3.6, "sand")
	box(p, 16, 0, -10.8, 3.6, 15.0, 3.6, "sand")
	box(p, 16, 0, 10.8, 3.6, 15.0, 3.6, "sand")
	box(p, 16, 0, 21.5, 3.6, 15.0, 3.6, "sand")
	-- Sculptural arch lintels & gold crown cornice beams (above Y=14.5)
	box(p, -16, 15.0, 0, 4.4, 2.0, 48.0, "sand")
	box(p, -16, 17.0, 0, 4.9, 0.55, 48.8, "gold")
	box(p, 16, 15.0, 0, 4.4, 2.0, 48.0, "sand")
	box(p, 16, 17.0, 0, 4.9, 0.55, 48.8, "gold")
	-- Pier base plinth collars on outer arcade sides
	box(p, -16, 0, -10.8, 4.6, 1.2, 4.6, "stone")
	box(p, -16, 0, 10.8, 4.6, 1.2, 4.6, "stone")
	box(p, 16, 0, -10.8, 4.6, 1.2, 4.6, "stone")
	box(p, 16, 0, 10.8, 4.6, 1.2, 4.6, "stone")
	-- Raised brass central overlook bridge (bottom Y=7.8, top Y=9.2, 7.8 headroom)
	slab(p, 0, 9.2, 0, 32.0, 1.4, 11.2, "sand")
	slab(p, 0, 9.32, 0, 32.4, 0.32, 11.6, "gold")
	slab(p, 0, 9.38, -5.0, 28.0, 1.1, 0.8, "gold")
	slab(p, 0, 9.38, 5.0, 28.0, 1.1, 0.8, "gold")
	-- NW & SE climbing terrace steps through arcade bays up to central overlook
	box(p, -22.0, 0, -23.5, 6.0, 3.0, 6.0, "sand")
	box(p, -22.0, 0, -16.0, 6.0, 6.1, 6.0, "sand")
	slab(p, -10.8, 9.2, -11.8, 6.4, 1.4, 13.0, "sand")
	box(p, 22.0, 0, 23.5, 6.0, 3.0, 6.0, "sand")
	box(p, 22.0, 0, 16.0, 6.0, 6.1, 6.0, "sand")
	slab(p, 10.8, 9.2, 11.8, 6.4, 1.4, 13.0, "sand")
	-- Opposite corner reflection pools + cypress accents
	slab(p, -26.0, 0.25, 22.0, 9.0, 0.5, 11.0, "stone")
	slab(p, -26.0, 0.38, 22.0, 7.2, 0.3, 9.2, "water", nil, false, 0.35)
	slab(p, 26.0, 0.25, -22.0, 9.0, 0.5, 11.0, "stone")
	slab(p, 26.0, 0.38, -22.0, 7.2, 0.3, 9.2, "water", nil, false, 0.35)
	cypressUrn(p, -26.5, 0, -27.5, 0.9)
	cypressUrn(p, 26.5, 0, 27.5, 0.9)
	-- Two glowing suspended archway lanterns (c=false)
	emit(p, 1.8, 2.2, 1.8, -16, 13.7, 0, "lantern", "Block", nil, false)
	emit(p, 1.8, 2.2, 1.8, 16, 13.7, 0, "lantern", "Block", nil, false)

	return {
		id = "t1_a03",
		tier = 1,
		style = "basin",
		role = "any",
		name = "Twin Arch Courtyard",
		parts = p,
		sockets = {
			{ 0.0, 9.52, 0.0 },
			{ -9.0, 0.2, -16.0 },
			{ 22.0, 6.3, 16.0 },
		},
		anchors = {},
		landing = { 0.0, 1.0, 20.5 },
	}
end

local function marketStall(parts, px, pz, faceX, canopyTop)
	-- 6-part striped limestone/gold/timber bazaar stall
	box(parts, px, 0, pz, 8.2, 2.8, 4.4, "wood")
	box(parts, px - 3.6, 2.8, pz - faceX * 1.6, 0.8, canopyTop - 2.8, 0.8, "wood")
	box(parts, px + 3.6, 2.8, pz - faceX * 1.6, 0.8, canopyTop - 2.8, 0.8, "wood")
	box(parts, px - 2.6, canopyTop, pz, 3.0, 0.55, 6.2, "sand", { faceX * 12, 0, 0 })
	box(parts, px, canopyTop, pz, 2.4, 0.62, 6.3, "gold", { faceX * 12, 0, 0 })
	box(parts, px + 2.6, canopyTop, pz, 3.0, 0.55, 6.2, "slate", { faceX * 12, 0, 0 })
end

local function buildA04()
	local p = {}
	-- Full limestone market plaza base
	slab(p, 0, 0, 0, 68, 4, 68, "sand")
	-- Central slate mosaic square with brass frame bars
	slab(p, 0, 0.1, 0, 14.0, 0.2, 14.0, "slate")
	slab(p, 0, 0.16, -7.2, 15.2, 0.24, 0.8, "gold")
	slab(p, 0, 0.16, 7.2, 15.2, 0.24, 0.8, "gold")
	slab(p, -7.2, 0.16, 0, 0.8, 0.24, 14.0, "gold")
	slab(p, 7.2, 0.16, 0, 0.8, 0.24, 14.0, "gold")
	-- Three striped vendor stalls framing the corners (clear of all 4 ports)
	marketStall(p, -21.0, -21.5, 1, 7.4)
	marketStall(p, 21.0, -21.5, 1, 8.2)
	marketStall(p, -21.0, 21.5, -1, 7.4)
	-- Climbable display crates beside NE & NW stalls
	box(p, 12.2, 0, -21.5, 4.4, 2.8, 4.4, "wood")
	box(p, -12.2, 0, -21.5, 4.2, 2.4, 4.2, "wood")
	cyl(p, -21.0, 0, 15.2, 3.0, 2.4, "wood")
	-- Elevated SE merchant balcony (+7.5) with stone pillars & brass fascia
	slab(p, 21.5, 7.5, 21.5, 18.0, 1.4, 16.0, "sand")
	slab(p, 21.5, 7.62, 21.5, 18.4, 0.35, 16.4, "gold")
	box(p, 14.0, 0, 15.0, 2.4, 6.1, 2.4, "stone")
	box(p, 29.0, 0, 15.0, 2.4, 6.1, 2.4, "stone")
	box(p, 14.0, 0, 28.0, 2.4, 6.1, 2.4, "stone")
	box(p, 29.0, 0, 28.0, 2.4, 6.1, 2.4, "stone")
	-- Corner climbing ledges alongside SE balcony
	box(p, 10.5, 0, 13.5, 5.2, 2.6, 5.2, "sand")
	box(p, 10.5, 0, 19.5, 5.2, 5.2, 5.2, "sand")
	-- Balcony cypress urn & plaza lanterns
	cypressUrn(p, 27.6, 7.62, 26.8, 0.85)
	lanternPost(p, -11.8, 0, -11.8, 4.8)
	lanternPost(p, 11.8, 0, -11.8, 4.8)
	lanternPost(p, -11.8, 0, 11.8, 4.8)
	-- Market fountain trough accent on south-west rim
	slab(p, -26.5, 0.45, 28.0, 6.0, 0.9, 3.0, "stone")
	slab(p, -26.5, 0.65, 28.0, 4.6, 0.5, 1.8, "water", nil, false, 0.35)

	return {
		id = "t1_a04",
		tier = 1,
		style = "basin",
		role = "any",
		name = "Market Awning Plaza",
		parts = p,
		sockets = {
			{ 0.0, 0.3, 0.0 },
			{ 23.5, 7.82, 20.5 },
			{ 12.2, 3.0, -21.5 },
		},
		anchors = {},
		pads = {
			{ p = { 7.5, 0.2, 22.0 }, to = { 16.5, 8.6, 22.0 }, T = 0.72 },
		},
		landing = { 0.0, 1.0, 22.0 },
	}
end

local function buildA05()
	local p = {}
	-- Canal slate bed + sparkling turquoise water
	slab(p, 0, -3.6, 0, 68, 2.0, 68, "slate")
	slab(p, 0, -1.0, 0, 68, 2.0, 68, "water", nil, false, 0.30)
	-- Four generous cardinal pier abutments (Y=0)
	slab(p, 0, 0, -28.0, 18.0, 4.0, 12.0, "sand")
	slab(p, 0, 0, 28.0, 18.0, 4.0, 12.0, "sand")
	slab(p, -28.0, 0, 0, 12.0, 4.0, 18.0, "sand")
	slab(p, 28.0, 0, 0, 12.0, 4.0, 18.0, "sand")
	-- Straight cardinal footbridges into central hub (zero gaps for main path)
	slab(p, 0, 0, -14.5, 7.4, 2.6, 15.0, "sand")
	slab(p, 0, 0, 14.5, 7.4, 2.6, 15.0, "sand")
	slab(p, -14.5, 0, 0, 15.0, 2.6, 7.4, "sand")
	slab(p, 14.5, 0, 0, 15.0, 2.6, 7.4, "sand")
	-- Central limestone hub island (slightly elevated +0.4 over diagonal crossings)
	slab(p, 0, 0.4, 0, 15.0, 4.2, 15.0, "sand")
	slab(p, 0, 0.48, 0, 15.6, 0.34, 15.6, "gold")
	-- X-shaped diagonal limestone causeways linking all 4 corner islets
	slab(p, 0, 0.1, 0, 62.0, 2.0, 5.4, "stone", { 0, 45, 0 })
	slab(p, 0, 0.04, 0, 62.0, 2.0, 5.4, "stone", { 0, -45, 0 })
	-- Four corner canal islets
	slab(p, -24.0, 0, -24.0, 11.5, 4.0, 11.5, "sand")
	slab(p, 24.0, 0, -24.0, 11.5, 4.0, 11.5, "sand")
	slab(p, -24.0, 0, 24.0, 11.5, 4.0, 11.5, "sand")
	slab(p, 24.0, 0, 24.0, 11.5, 4.0, 11.5, "sand")
	-- Side stepping stones over turquoise canal for joyful diagonal shortcuts
	slab(p, -13.0, 0, -24.0, 4.6, 2.4, 4.6, "stone")
	slab(p, 13.0, 0, -24.0, 4.6, 2.4, 4.6, "stone")
	slab(p, -24.0, 0, 13.0, 4.6, 2.4, 4.6, "stone")
	slab(p, 24.0, 0, 13.0, 4.6, 2.4, 4.6, "stone")
	slab(p, -13.0, 0, 24.0, 4.6, 2.4, 4.6, "stone")
	slab(p, 13.0, 0, 24.0, 4.6, 2.4, 4.6, "stone")
	-- Elevated NE canal watch deck (+3.1 -> +6.2)
	box(p, 20.0, 0, -18.5, 5.2, 3.1, 5.2, "stone")
	box(p, 24.5, 0, -24.5, 8.6, 6.2, 8.6, "sand")
	slab(p, 24.5, 6.32, -24.5, 9.0, 0.35, 9.0, "gold")
	-- SW stepped garden plinth (+2.4)
	box(p, -24.0, 0, 24.0, 7.6, 2.4, 7.6, "sand")
	-- Cypress urns on NW & SE corner islets
	cypressUrn(p, -25.0, 0, -25.0, 1.0)
	cypressUrn(p, 25.0, 0, 25.0, 1.0)
	-- Four warm corner lanterns framing the central hub
	lanternPost(p, -6.2, 0.48, -6.2, 4.2)
	lanternPost(p, 6.2, 0.48, -6.2, 4.2)
	lanternPost(p, -6.2, 0.48, 6.2, 4.2)
	lanternPost(p, 6.2, 0.48, 6.2, 4.2)
	-- Central brass compass ring collar
	slab(p, 0, 0.54, 0, 5.4, 0.14, 5.4, "slate")

	return {
		id = "t1_a05",
		tier = 1,
		style = "basin",
		role = "any",
		name = "Canal Cross-Bridge",
		parts = p,
		sockets = {
			{ 0.0, 0.74, 0.0 },
			{ 24.5, 6.52, -24.5 },
			{ -24.0, 2.6, 24.0 },
		},
		anchors = {},
		landing = { 0.0, 1.0, 27.0 },
	}
end

local function buildA06()
	local p = {}
	-- Full limestone courtyard floor
	slab(p, 0, 0, 0, 68, 4, 68, "sand")
	-- Compass-star sundial inlay (flush layered discs + 8 rays)
	cyl(p, 0, 0, 0, 0.08, 38.0, "slate")
	cyl(p, 0, 0.08, 0, 0.06, 30.8, "sand")
	slab(p, 0, 0.16, 0, 4.2, 0.12, 40.0, "slate")
	slab(p, 0, 0.16, 0, 40.0, 0.12, 4.2, "slate")
	slab(p, 0, 0.14, 0, 1.6, 0.14, 34.0, "gold", { 0, 45, 0 })
	slab(p, 0, 0.14, 0, 1.6, 0.14, 34.0, "gold", { 0, -45, 0 })
	-- Central stepped plinth & gold-capped obelisk (peak ~26.2)
	box(p, 0, 0, 0, 14.0, 1.6, 14.0, "sand")
	slab(p, 0, 1.68, 0, 14.5, 0.3, 14.5, "gold")
	box(p, 0, 1.6, 0, 6.4, 2.2, 6.4, "stone")
	box(p, 0, 3.8, 0, 4.4, 9.6, 4.4, "sand")
	box(p, 0, 13.4, 0, 3.3, 8.2, 3.3, "sand")
	box(p, 0, 21.6, 0, 3.8, 0.75, 3.8, "gold")
	-- Stepped brushed-gold pyramidion cap
	box(p, 0, 22.35, 0, 2.8, 1.2, 2.8, "gold")
	box(p, 0, 23.55, 0, 1.8, 1.2, 1.8, "gold")
	box(p, 0, 24.75, 0, 0.9, 1.4, 0.9, "gold")
	-- NW hedged step terrace (+2.8 -> +5.6 -> +8.4)
	box(p, -16.5, 0, -25.0, 5.4, 2.8, 5.4, "sand")
	box(p, -24.5, 0, -15.5, 5.4, 5.6, 5.4, "sand")
	box(p, -23.5, 0, -23.5, 8.2, 8.4, 8.2, "sand")
	slab(p, -23.5, 8.52, -23.5, 8.6, 0.32, 8.6, "gold")
	box(p, -29.0, 0, -23.5, 2.2, 3.6, 12.0, "leaf", nil, false)
	-- SE hedged step terrace (+2.8 -> +5.6 -> +8.4)
	box(p, 16.5, 0, 25.0, 5.4, 2.8, 5.4, "sand")
	box(p, 24.5, 0, 15.5, 5.4, 5.6, 5.4, "sand")
	box(p, 23.5, 0, 23.5, 8.2, 8.4, 8.2, "sand")
	slab(p, 23.5, 8.52, 23.5, 8.6, 0.32, 8.6, "gold")
	box(p, 29.0, 0, 23.5, 2.2, 3.6, 12.0, "leaf", nil, false)
	-- NE & SW reflection planter gardens with cypress trees
	slab(p, 23.5, 0.6, -23.5, 11.5, 1.2, 11.5, "stone")
	slab(p, 23.5, 0.72, -23.5, 9.2, 0.8, 9.2, "water", nil, false, 0.34)
	cypressUrn(p, 27.0, 0, -27.0, 0.9)
	slab(p, -23.5, 0.6, 23.5, 11.5, 1.2, 11.5, "stone")
	slab(p, -23.5, 0.72, 23.5, 9.2, 0.8, 9.2, "water", nil, false, 0.34)
	cypressUrn(p, -27.0, 0, 27.0, 0.9)
	-- Four sundial ring lanterns
	lanternPost(p, -12.8, 0, -12.8, 4.4)
	lanternPost(p, 12.8, 0, -12.8, 4.4)
	lanternPost(p, -12.8, 0, 12.8, 4.4)
	lanternPost(p, 12.8, 0, 12.8, 4.4)

	return {
		id = "t1_a06",
		tier = 1,
		style = "basin",
		role = "any",
		name = "Obelisk Sundial Garden",
		parts = p,
		sockets = {
			{ 5.2, 1.88, 0.0 },
			{ -23.5, 8.72, -23.5 },
			{ 23.5, 8.72, 23.5 },
		},
		anchors = {},
		landing = { 0.0, 1.0, 21.5 },
	}
end

local function buildA07()
	local p = {}
	-- Base limestone court (all 4 cardinal ports flat at Y=0)
	slab(p, 0, 0, 0, 68, 4, 68, "sand")
	-- Central sunken receiving basin (shallow decorative pool beside main paths)
	slab(p, -4.0, 0.14, -4.0, 12.0, 0.28, 12.0, "stone")
	slab(p, -4.0, 0.24, -4.0, 9.8, 0.22, 9.8, "water", nil, false, 0.34)
	-- NE rising asymmetrical sandstone cascade terraces (+3.0 -> +6.2 -> +9.6)
	box(p, 14.5, 0, -13.0, 11.0, 3.0, 9.0, "sand")
	box(p, 16.5, 0, -23.0, 12.0, 6.2, 14.0, "sand")
	box(p, 24.5, 0, -22.0, 14.0, 9.6, 15.0, "sand")
	slab(p, 24.5, 9.72, -22.0, 14.4, 0.35, 15.4, "gold")
	-- Stepped cascading turquoise sluice water channel flowing down NE -> center basin
	slab(p, 24.5, 9.8, -22.0, 7.6, 0.24, 5.2, "water", nil, false, 0.32)
	box(p, 18.0, 6.2, -20.5, 2.2, 3.6, 4.4, "water", nil, false, 0.36)
	slab(p, 14.8, 6.3, -20.5, 6.6, 0.24, 4.8, "water", nil, false, 0.32)
	box(p, 11.5, 3.0, -16.5, 2.4, 3.3, 4.2, "water", nil, false, 0.36)
	slab(p, 10.5, 3.1, -12.5, 5.4, 0.24, 6.2, "water", nil, false, 0.32)
	box(p, 5.0, 0.1, -8.5, 6.4, 3.0, 3.8, "water", nil, false, 0.36)
	-- Sculptural brass & stone sluice gates framing the falls
	box(p, 18.0, 9.6, -24.2, 1.4, 4.2, 1.4, "stone")
	box(p, 18.0, 9.6, -16.8, 1.4, 4.2, 1.4, "stone")
	box(p, 18.0, 13.8, -20.5, 1.6, 0.85, 8.8, "gold")
	-- SW stepped counter-terrace overlook (+2.6 -> +5.4)
	box(p, -13.5, 0, 17.0, 8.5, 2.6, 8.0, "sand")
	box(p, -22.5, 0, 22.0, 13.0, 5.4, 13.0, "sand")
	slab(p, -22.5, 5.52, 22.0, 13.4, 0.32, 13.4, "gold")
	-- SE stepped plaza seating blocks + accent planter
	box(p, 21.0, 0, 21.0, 11.0, 1.4, 11.0, "stone")
	cypressUrn(p, 28.6, 9.72, -27.2, 0.9)
	cypressUrn(p, -26.8, 5.52, 26.8, 0.9)
	cypressUrn(p, 24.5, 1.4, 24.5, 0.85)
	-- Sluice-side slate floor runner leading visually to NE pad
	slab(p, 10.5, 0.08, 2.0, 2.6, 0.16, 18.0, "slate")
	-- Warm lanterns framing terraces
	lanternPost(p, 18.5, 9.72, -27.2, 4.0)
	lanternPost(p, -17.5, 5.52, 17.5, 4.0)
	lanternPost(p, -11.0, 0, -11.0, 4.6)

	return {
		id = "t1_a07",
		tier = 1,
		style = "basin",
		role = "any",
		name = "Sluice Step Terrace",
		parts = p,
		sockets = {
			{ 26.2, 9.92, -16.8 },
			{ -22.5, 5.72, 22.0 },
			{ 14.5, 3.2, -13.0 },
		},
		anchors = {},
		pads = {
			{ p = { 10.5, 0.2, 10.5 }, to = { 22.8, 10.8, -16.5 }, T = 0.78 },
		},
		landing = { -11.0, 1.0, 0.0 },
	}
end

local function buildA08()
	local p = {}
	-- Full sunlit courtyard limestone base
	slab(p, 0, 0, 0, 68, 4, 68, "sand")
	-- Diagonal slate path inlay pointing toward the NW beacon tower
	slab(p, -1.0, 0.08, -1.0, 34.0, 0.16, 3.4, "slate", { 0, -45, 0 })
	-- Corner tide-pool beneath lighthouse rocky plinth (outside N & W ports)
	slab(p, -21.0, 0.16, -21.0, 21.0, 0.32, 21.0, "stone")
	slab(p, -21.0, 0.26, -21.0, 18.8, 0.22, 18.8, "water", nil, false, 0.33)
	-- Tapered lighthouse beacon tower centered at (-21, -21)
	slab(p, -21.0, 1.8, -21.0, 14.0, 1.8, 14.0, "stone")
	cyl(p, -21.0, 1.8, -21.0, 8.0, 10.8, "sand")
	cyl(p, -21.0, 9.8, -21.0, 0.85, 12.2, "gold")
	cyl(p, -21.0, 10.65, -21.0, 3.2, 8.8, "sand")
	cyl(p, -21.0, 13.85, -21.0, 1.8, 9.1, "slate")
	cyl(p, -21.0, 15.65, -21.0, 3.0, 8.4, "sand")
	-- Watchman's gallery deck (generous 13.6x13.6 walkable ring at Y=19.8)
	slab(p, -21.0, 19.8, -21.0, 13.6, 1.2, 13.6, "slate")
	slab(p, -21.0, 19.9, -21.0, 14.2, 0.32, 14.2, "gold")
	-- Beacon lantern chamber: amber core + sky glass + brass mullions + dome roof
	cyl(p, -21.0, 19.9, -21.0, 4.4, 5.2, "lantern", false)
	cyl(p, -21.0, 19.9, -21.0, 4.6, 6.2, "glass", false, 0.56)
	box(p, -17.8, 19.9, -21.0, 0.45, 4.7, 0.45, "gold")
	box(p, -24.2, 19.9, -21.0, 0.45, 4.7, 0.45, "gold")
	box(p, -21.0, 19.9, -17.8, 0.45, 4.7, 0.45, "gold")
	box(p, -21.0, 19.9, -24.2, 0.45, 4.7, 0.45, "gold")
	cyl(p, -21.0, 24.5, -21.0, 0.7, 7.6, "gold")
	emit(p, 7.2, 5.0, 7.2, -21.0, 26.2, -21.0, "slate", "Ball")
	cyl(p, -21.0, 28.4, -21.0, 3.4, 0.55, "gold")
	-- Wrapping climbable stair ledges spiraling NE -> E -> SE -> S balcony
	box(p, -12.5, 0, -26.5, 5.6, 2.8, 5.6, "sand")
	box(p, -10.8, 0, -19.5, 5.6, 5.6, 5.6, "sand")
	box(p, -13.5, 0, -13.0, 5.6, 8.4, 5.6, "sand")
	slab(p, -21.5, 11.2, -11.2, 9.6, 1.4, 6.8, "sand")
	slab(p, -21.5, 11.32, -11.2, 10.0, 0.28, 7.2, "gold")
	-- SE harbor watch wall, crates, cypress urn & lanterns (balanced court!)
	box(p, 24.0, 0, 24.0, 10.0, 1.2, 10.0, "stone")
	box(p, 21.5, 1.2, 26.5, 3.6, 2.6, 3.6, "wood")
	box(p, 25.5, 1.2, 25.5, 3.2, 2.2, 3.2, "wood")
	cypressUrn(p, 26.5, 0, -26.5, 1.0)
	cypressUrn(p, -26.5, 0, 26.5, 1.0)
	lanternPost(p, 15.0, 0, 15.0, 4.8)
	lanternPost(p, -11.5, 0, 11.5, 4.8)
	lanternPost(p, 11.5, 0, -11.5, 4.8)

	return {
		id = "t1_a08",
		tier = 1,
		style = "basin",
		role = "any",
		name = "Lighthouse Watch Court",
		parts = p,
		sockets = {
			{ -15.8, 20.1, -21.0 },
			{ -24.2, 11.52, -11.2 },
			{ 20.5, 1.4, 21.0 },
		},
		anchors = {},
		pads = {
			{ p = { -18.5, 11.52, -11.2 }, to = { -21.0, 21.0, -15.8 }, T = 0.65 },
		},
		landing = { 10.0, 1.0, 10.0 },
	}
end

local function buildA09()
	local p = {}
	-- Full sunlit cloister limestone floor
	slab(p, 0, 0, 0, 68, 4, 68, "sand")
	-- Central raised crystal dais (two stepped tiers + gold collar)
	box(p, 0, 0, 0, 18.0, 1.5, 18.0, "sand")
	box(p, 0, 1.5, 0, 11.0, 1.5, 11.0, "sand")
	slab(p, 0, 3.08, 0, 11.6, 0.32, 11.6, "gold")
	-- Four corner turquoise lotus reflection pools around the dais
	slab(p, -11.5, 0.35, -11.5, 5.2, 0.7, 5.2, "stone")
	slab(p, -11.5, 0.5, -11.5, 3.8, 0.35, 3.8, "water", nil, false, 0.35)
	slab(p, 11.5, 0.35, -11.5, 5.2, 0.7, 5.2, "stone")
	slab(p, 11.5, 0.5, -11.5, 3.8, 0.35, 3.8, "water", nil, false, 0.35)
	slab(p, -11.5, 0.35, 11.5, 5.2, 0.7, 5.2, "stone")
	slab(p, -11.5, 0.5, 11.5, 3.8, 0.35, 3.8, "water", nil, false, 0.35)
	slab(p, 11.5, 0.35, 11.5, 5.2, 0.7, 5.2, "stone")
	slab(p, 11.5, 0.5, 11.5, 3.8, 0.35, 3.8, "water", nil, false, 0.35)
	-- Perimeter cloister columns (all 4 cardinal openings [-9, +9] wide open!)
	box(p, -22, 0, -22, 2.4, 15.0, 2.4, "sand")
	box(p, 22, 0, -22, 2.4, 15.0, 2.4, "sand")
	box(p, -22, 0, 22, 2.4, 15.0, 2.4, "sand")
	box(p, 22, 0, 22, 2.4, 15.0, 2.4, "sand")
	box(p, -22, 0, -10.8, 2.2, 15.0, 2.2, "sand")
	box(p, -22, 0, 10.8, 2.2, 15.0, 2.2, "sand")
	box(p, 22, 0, -10.8, 2.2, 15.0, 2.2, "sand")
	box(p, 22, 0, 10.8, 2.2, 15.0, 2.2, "sand")
	box(p, -10.8, 0, -22, 2.2, 15.0, 2.2, "sand")
	box(p, 10.8, 0, -22, 2.2, 15.0, 2.2, "sand")
	box(p, -10.8, 0, 22, 2.2, 15.0, 2.2, "sand")
	box(p, 10.8, 0, 22, 2.2, 15.0, 2.2, "sand")
	-- Overhead timber pergola ring beams (Y=15.0..16.5, strictly above Y=14.5)
	box(p, 0, 15.0, -22, 48.0, 1.5, 2.6, "wood")
	box(p, 0, 15.0, 22, 48.0, 1.5, 2.6, "wood")
	box(p, -22, 15.0, 0, 2.6, 1.5, 48.0, "wood")
	box(p, 22, 15.0, 0, 2.6, 1.5, 48.0, "wood")
	-- Cross pergola rafters over corner cloister bays for sunlit shadow bars
	box(p, -16.4, 16.5, -22, 1.1, 0.9, 9.2, "wood")
	box(p, 16.4, 16.5, -22, 1.1, 0.9, 9.2, "wood")
	box(p, -16.4, 16.5, 22, 1.1, 0.9, 9.2, "wood")
	box(p, 16.4, 16.5, 22, 1.1, 0.9, 9.2, "wood")
	-- Four lush corner cypress urns (outside pergola perimeter)
	cypressUrn(p, -27.5, 0, -27.5, 1.05)
	cypressUrn(p, 27.5, 0, -27.5, 1.05)
	cypressUrn(p, -27.5, 0, 27.5, 1.05)
	cypressUrn(p, 27.5, 0, 27.5, 1.05)
	-- NW elevated cloister reading ledges (+3.5 -> +7.0, clear of lotus pool)
	box(p, -16.8, 0, -16.8, 5.2, 3.5, 5.2, "sand")
	box(p, -16.8, 3.5, -16.8, 4.2, 3.5, 4.2, "stone")
	-- SE bonus garden bench terrace (+4.0)
	box(p, 16.8, 0, 16.8, 5.2, 4.0, 5.2, "sand")
	-- Hanging corner amber pergola lanterns
	emit(p, 1.6, 2.0, 1.6, -20.5, 13.8, -20.5, "lantern", "Block", nil, false)
	emit(p, 1.6, 2.0, 1.6, 20.5, 13.8, 20.5, "lantern", "Block", nil, false)

	return {
		id = "t1_a09",
		tier = 1,
		style = "basin",
		role = "any",
		name = "Cloister Pergola",
		parts = p,
		sockets = {
			{ 0.0, 3.28, 0.0 },
			{ -16.8, 7.2, -16.8 },
			{ 16.8, 4.2, 16.8 },
		},
		anchors = {},
		landing = { 0.0, 1.0, 21.0 },
	}
end

return {
	buildA01(),
	buildA02(),
	buildA03(),
	buildA04(),
	buildA05(),
	buildA06(),
	buildA07(),
	buildA08(),
	buildA09(),
}
