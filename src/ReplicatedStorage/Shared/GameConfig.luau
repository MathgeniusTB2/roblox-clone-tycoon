--!strict
-- Apex Clone Tycoon v2: Modular Procedural World + Branching 4-Tree Progression
--   - 5 exponentially expanding tiers (28 to 38 active rooms across 5 tiers!)
--   - Entire world randomly reshuffles & procedurally reconnects every 600s (10 minutes)
--   - 4 independent non-linear progression branches: Swarm, Industry, Acrobat, Cartographer
--   - Risk-Reward Unbanked Streak (Bank at Hub Vault; lose 50% bonus heat on Abyss death!)
--   - 3-Slot Relics & Artifacts (random drops from Guardians, Surges, Mythics, 10-min Shift Bounties)
--   - Astrolabe Ascension (Prestige / Rebirth w/ Astral Shards & permanent Constellation Perks)

local GameConfig = {}

GameConfig.M_TO_STUDS = 3.57
GameConfig.STUDS_TO_M = 1.0 / 3.57

GameConfig.PHYSICS = {
	FIXED_DT = 0.02,
	ACTION_REPEAT = 4,
	OBS_STACKS = 4,
	FRAME_OBS = 26,
	OBS_DIM = 104,
	ACT_DIM = 8,
	CAPSULE_RADIUS = 0.5,
	BASE_OFFSET_Y = -0.9,
	MOVE_ACCEL = 32.0,
	MOVE_DRAG = 4.0,
	MOVE_FRICTION = 1.0,
	MOVE_TURNAROUND = 2.0,
	DEFAULT_GRAVITY = -19.62,
	FALL_MULT = 3.0,
	VEL_LIMIT = 100.0,
	ROTATE_SPEED = 400.0,
	JUMP_VEL = 20.0,
	COYOTE_TIME = 0.40,
	MAX_JUMPS = 2,
	DASH_SPEED = 41.67,
	DASH_DUR = 0.24,
	DASH_CD = 1.00,
	LEAP_VEL = 40.0,
	GRAPPLE_DIST = 22.0,
	GRAPPLE_ACCEL = 11.0,
	NORM_DIST = 60.0,
}

GameConfig.WORLD_GEN = {
	CELL_STUDS = 48,          -- 48 studs/cell (13.45m) -> 4x4 room = 192x192 studs!
	ROTATION_SECONDS = 600,   -- Entire world randomly swaps every 10 minutes!
	MODIFIERS = {
		{ id = "golden_tide",   label = "Golden Tide (+25% Cash)",      cashMult = 1.25, gemMult = 1.00, speedMult = 1.00, grav = 196.2, col = Color3.fromRGB(246, 206, 86) },
		{ id = "aether_gust",   label = "Aether Gust (+20% Speed)",     cashMult = 1.05, gemMult = 1.05, speedMult = 1.20, grav = 196.2, col = Color3.fromRGB(92, 224, 248) },
		{ id = "starlight",     label = "Starlight Shift (+35% ◆)",     cashMult = 1.00, gemMult = 1.35, speedMult = 1.00, grav = 196.2, col = Color3.fromRGB(186, 142, 255) },
		{ id = "low_grav_gale", label = "Low-Gravity Squall",           cashMult = 1.10, gemMult = 1.10, speedMult = 1.10, grav = 132.0, col = Color3.fromRGB(132, 242, 184) },
	},
	NAME_A = { "Amber", "Zephyr", "Azure", "Solar", "Gilded", "Sunken", "Clockwork", "Radiant" },
	NAME_B = { "Tide", "Belfry", "Crown", "Viaduct", "Orrery", "Spire", "Compass", "Archipelago" },
}

GameConfig.ECONOMY = {
	START_CASH = 0,
	COMBO_STEP = 0.125,
	COMBO_CAP = 0.75,
	COMBO_WINDOW = 22.0,
	ROOM_CLEAR_CASH = { 80, 800, 8000, 80000, 800000 }, -- Heavy 10x/tier inflation for clear T1..T5 separation!
	ROOM_CLEAR_GEMS = { 0, 1, 3, 7, 16 },
	FIRST_CLEAR_MULT = 2.2,
	CLONE_CLEAR_MULT = 0.25,
	CLONE_GEM_MULT = 0.20,
	ROOM_CLEAR_CD_PLAYER = 20.0,
	ROOM_CLEAR_CD_CLONE = 28.0,
	STREAK_PER_GRAB = 0.25,     -- Unbanked tower heat (+0.25 T1 .. +1.25 T5 per cleared room!)
	STREAK_TIER_BONUS = 0.25,   -- Extra heat bonus per tier above T1
	STREAK_BOSS_DROP_HEAT_PER_TIER = 0.01, -- Tier-scaled drop shard heat (T1 +0.01 .. T5 +0.05)
	STREAK_CAP = 4.0,           -- Up to +400% (5.0x total!) if you survive & bank!
	TIER_MASTERY_CASH_MULT = 3.0, -- Paid once per world seed on 100% player clear of a tier
	TIER_MASTERY_GEM_MULT = 2.0,  -- min 2 Gems
	ASCEND_MIN_LIFETIME = 18000000,
	SHARD_MULT = 0.50,          -- +50% permanent global multiplier per Astral Shard!
}

-- Visual tint/size metadata for boss drops (SurgeShard/VaultDrop); payouts come from ROOM_CLEAR_CASH/GEMS.
GameConfig.RARITIES = {
	{ id = "Common",    color = Color3.fromRGB(255, 206, 92),  cash = 25,     gems = 0,  beacon = false, size = 4.2 },
	{ id = "Rare",      color = Color3.fromRGB(64, 214, 255),  cash = 220,    gems = 0,  beacon = false, size = 5.2 },
	{ id = "Epic",      color = Color3.fromRGB(190, 112, 255), cash = 2000,   gems = 1,  beacon = true,  size = 6.4 },
	{ id = "Legendary", color = Color3.fromRGB(255, 118, 48),  cash = 18000,  gems = 3,  beacon = true,  size = 7.6 },
	{ id = "Mythic",    color = Color3.fromRGB(255, 240, 92),  cash = 160000, gems = 10, beacon = true,  size = 9.2 },
}

-- Random-Size Room Maze with Empty Gaps (W x H grid initialized to -1 void, rooms rw,rh in 1..4)
-- Vertical spacing clears strict upgrade-gate climbs: T3 +60s, T4 +92s (pylons +127s), T5 +174s (cap spire +225s)!
GameConfig.WORLD_TIERS = {
	{ id = 1, name = "Sunlit Basin",      y = 24,  W = 6, H = 6, minRooms = 5, maxRooms = 7, gapMin = 0.16, gapMax = 0.48, minDistinct = 3, radius = 144, color = Color3.fromRGB(224, 194, 146) },
	{ id = 2, name = "Azure Aqueducts",   y = 84,  W = 7, H = 7, minRooms = 6, maxRooms = 8, gapMin = 0.20, gapMax = 0.50, minDistinct = 4, radius = 168, color = Color3.fromRGB(82,  198, 224) },
	{ id = 3, name = "Clockwork Belfry",  y = 152, W = 8, H = 8, minRooms = 6, maxRooms = 8, gapMin = 0.20, gapMax = 0.56, minDistinct = 4, radius = 192, color = Color3.fromRGB(172, 168, 214) },
	{ id = 4, name = "Aether Shipyard",   y = 256, W = 9, H = 9, minRooms = 6, maxRooms = 8, gapMin = 0.20, gapMax = 0.56, minDistinct = 4, radius = 216, color = Color3.fromRGB(242, 142, 72)  },
	{ id = 5, name = "Sun-Astrolabe",     y = 404, W = 9, H = 9, minRooms = 5, maxRooms = 7, gapMin = 0.20, gapMax = 0.62, minDistinct = 3, radius = 216, color = Color3.fromRGB(255, 216, 78)  },
}

GameConfig.CHAMBER_SPECS = {
	balanced  = { id = "balanced",  label = "Balanced",   life = 1.00, speed = 1.00, magnet = 1.00, payout = 1.00, gemMult = 1.00, rate = 1.00, tether = 1.00, color = Color3.fromRGB(220, 228, 242) },
	harvester = { id = "harvester", label = "Harvester",  life = 1.00, speed = 0.90, magnet = 1.35, payout = 1.25, gemMult = 1.00, rate = 1.00, tether = 1.00, color = Color3.fromRGB(92, 236, 152) },
	sprinter  = { id = "sprinter",  label = "Sprinter",   life = 0.85, speed = 1.25, magnet = 1.00, payout = 1.00, gemMult = 1.00, rate = 0.80, tether = 1.00, color = Color3.fromRGB(72, 220, 246) },
	hunter    = { id = "hunter",    label = "Sky Hunter", life = 1.05, speed = 1.10, magnet = 0.90, payout = 1.05, gemMult = 1.45, rate = 1.00, tether = 1.25, color = Color3.fromRGB(255, 146, 68) },
}

-- Rare Equippable Relics (3 slots; dropped by Surges, Guardians, Mastery & 10-min World Shifts!)
GameConfig.RELICS = {
	{ id = "wind_feather",   name = "Wind-Walker Feather", desc = "+15% Move Speed",             speedMult = 1.15, color = Color3.fromRGB(92, 224, 248) },
	{ id = "sun_lens",       name = "Sun-Glass Lens",      desc = "+25% Gem Yield",              gemMult = 0.25,   color = Color3.fromRGB(255, 220, 96) },
	{ id = "clock_gear",     name = "Clockwork Gear",      desc = "-18% Clone Spawn CD",         rateMult = 0.82,  color = Color3.fromRGB(224, 178, 86) },
	{ id = "magnet_core",    name = "Magnetite Core",      desc = "+40% Drop Pickup & +18% ClearPad", magnetMult = 1.40, color = Color3.fromRGB(168, 132, 255) },
	{ id = "gilded_compass", name = "Gilded Compass",      desc = "+35% First-Clear, Shift & Streak Pay", exploreMult = 1.35, color = Color3.fromRGB(246, 152, 72) },
	{ id = "phoenix_coil",   name = "Phoenix Coil",        desc = "Saves 1 Abyss fall / 75s",    phoenix = true,   color = Color3.fromRGB(255, 108, 72) },
}

-- Permanent Ascension Constellation Perks (bought with Astral Shards!)
GameConfig.CONSTELLATION_PERKS = {
	{ id = "perk_dash",      name = "Born to Dash",     desc = "Keep Dash Boots after Ascension",      cost = 1, color = Color3.fromRGB(92, 224, 248) },
	{ id = "perk_relic_slot",name = "Extra Relic Slot", desc = "Equip 4 Relics instead of 3",          cost = 2, color = Color3.fromRGB(246, 198, 86) },
	{ id = "perk_shift",     name = "Shift Cartograph", desc = "+50% 10-Min World Shift Bounty",       cost = 2, color = Color3.fromRGB(118, 242, 178) },
	{ id = "perk_golden",    name = "Gilded Skies",     desc = "+50% All Gems & +1 Gem on First Clear",cost = 3, color = Color3.fromRGB(255, 232, 102) },
}

GameConfig.EVENTS = {
	CORE_SURGE_INTERVAL = 150,
	CORE_SURGE_BASE_HP = 120,
	CORE_SURGE_SHARDS = 14,
	BEACON_CAPTURE_SEC = 8.0,
	BEACON_PAY_INTERVAL = 10.0,
	STORM_INTERVAL = 135,
	STORM_DURATION = 70,
	FLOW_MAX = 10,
	FLOW_BONUS_PER_STACK = 0.10,
}

GameConfig.QUEST_POOL = {
	{ id = "clear_tier",    label = "Clear %d T%d Rooms",       kind = "clear_tier",   goal = 5, minTier = 1, cashMult = 2.4, gemMult = 1.2, minGems = 1, hybrid = true },
	{ id = "clear_rooms",   label = "Clear %d Maze Rooms",      kind = "clear_rooms",  goal = 8, minTier = 1, cashMult = 2.0, gemMult = 1.0, minGems = 1, hybrid = true },
	{ id = "bank_streak",   label = "Bank a Streak x%.1f+",     kind = "bank_streak",  goal = 2, minTier = 1, cashMult = 2.6, gemMult = 1.2, minGems = 1 },
	{ id = "flow_chain",    label = "Hit Flow Chain x%d",       kind = "flow_chain",   goal = 4, minTier = 1, cashMult = 2.2, gemMult = 1.0, minGems = 1 },
	{ id = "zip_rings",     label = "Fly through %d Zip-Rings", kind = "zip_ring",     goal = 3, minTier = 2, cashMult = 1.8, gemMult = 1.0, minGems = 1 },
	{ id = "buy_upgrade",   label = "Unlock %d Tech Nodes",     kind = "buy_pad",      goal = 2, minTier = 1, cashMult = 2.0, gemMult = 1.0, minGems = 1 },
	{ id = "chip_surge",    label = "Help break a Core Surge",  kind = "surge_hit",    goal = 1, minTier = 1, cashMult = 2.8, gemMult = 1.5, minGems = 2 },
	{ id = "claim_beacon",  label = "Capture a Sky Beacon",     kind = "beacon_cap",   goal = 1, minTier = 3, cashMult = 3.0, gemMult = 1.5, minGems = 2 },
	{ id = "shatter_guard", label = "Defeat a Tier Guardian",   kind = "guard_break",  goal = 1, minTier = 3, cashMult = 3.5, gemMult = 2.0, minGems = 3 },
}

GameConfig.ARCHETYPES = {
	jumper = {
		id = "jumper", displayName = "Runner", policyName = "jumper", mask = 3,
		baseLifetime = 28, estSpeedStuds = 30, tierAccess = 1,
		color = Color3.fromRGB(255, 198, 72), claimRadius = 8.5,
	},
	dasher = {
		id = "dasher", displayName = "Dasher", policyName = "dasher", mask = 7,
		baseLifetime = 32, estSpeedStuds = 46, tierAccess = 2,
		color = Color3.fromRGB(52, 224, 240), claimRadius = 9.2,
	},
	leaper = {
		id = "leaper", displayName = "Leaper", policyName = "leaper", mask = 15,
		baseLifetime = 38, estSpeedStuds = 60, tierAccess = 3,
		color = Color3.fromRGB(178, 118, 255), claimRadius = 10.0,
	},
	grappler = {
		id = "grappler", displayName = "Grappler", policyName = "grappler", mask = 31,
		baseLifetime = 44, estSpeedStuds = 82, tierAccess = 4,
		color = Color3.fromRGB(255, 118, 56), claimRadius = 11.0,
	},
	apex = {
		id = "apex", displayName = "Apex", policyName = "apex", mask = 31,
		baseLifetime = 54, estSpeedStuds = 108, tierAccess = 5,
		dashCancel = true, grappleResetLeap = true, grappleDist = 32.0, grappleAccel = 16.0, dashCd = 0.55,
		color = Color3.fromRGB(255, 236, 92), claimRadius = 12.5,
	},
}

GameConfig.BASE_ZONES = {
	{ id = "chamber", label = "CLONE FOUNDRY",      cx = -56, cz =  12, sx = 82,  sz = 104, color = Color3.fromRGB(246, 192, 68) },
	{ id = "armory",  label = "ACROBAT ARMORY",     cx =  56, cz = -12, sx = 72,  sz =  64, color = Color3.fromRGB(68, 206, 242) },
	{ id = "launch",  label = "SKY LAUNCHERS",      cx =   0, cz = -58, sx = 148, sz =  28, color = Color3.fromRGB(248, 132, 62) },
	{ id = "utility", label = "VAULT & INDUSTRY",   cx =  50, cz =  44, sx = 68,  sz =  44, color = Color3.fromRGB(98, 232, 152) },
}

-- Non-linear 4-Branch Tech Tree (movement gear unlocks early automation).
-- Verified v7 layout: >=20.0 studs pairwise distance, 0 req edge crossings, unobstructed Vat launch plaza!
export type PadDef = {
	id: string, label: string, cost: number, currency: string,
	zone: string, kind: string, pos: Vector3,
	req: string?, reqAny: {string}?,
	archetype: string?, maxClones: number?, interval: number?,
	magnetMult: number?, lifeMult: number?, speedMult: number?,
	gear: string?, targetTier: number?, rate: number?, effect: string?, mult: number?,
}
GameConfig.BASE_PADS = {
	-- === BRANCH 1: CLONES (West Wing — Unbraided U-Spine + Inner Support Pocket) ===
	{ id = "chamber_unlock",     label = "Unlock Clone Chamber",    cost = 850,     currency = "Cash", zone = "chamber", kind = "chamber", archetype = "jumper",   maxClones = 2, interval = 5.5, reqAny = { "self_dash", "self_speed" }, pos = Vector3.new(-26, 0,  20) },
	{ id = "chamber_cap_1",      label = "Clone Bay +1 (Max 3)",    cost = 1100,   currency = "Cash", zone = "chamber", kind = "chamber", maxClones = 3, req = "chamber_unlock",    pos = Vector3.new(-26, 0,  42) },
	{ id = "chamber_rate_1",     label = "Fast Vat (4.2s)",         cost = 2600,   currency = "Cash", zone = "chamber", kind = "chamber", interval = 4.2,    req = "chamber_unlock",    pos = Vector3.new(-46, 0,  20) },
	{ id = "chamber_tier_dash",  label = "Evolve: DASHER (T2)",     cost = 7500,   currency = "Cash", zone = "chamber", kind = "chamber", archetype = "dasher",   req = "chamber_cap_1",     pos = Vector3.new(-46, 0,  42) },
	{ id = "chamber_echo_link",  label = "Echo-Link (Clones+Heat)", cost = 14000,  currency = "Cash", zone = "chamber", kind = "utility", effect = "echoLink",  req = "chamber_rate_1",    pos = Vector3.new(-46, 0,   0) },
	{ id = "chamber_magnet_1",   label = "Hive Magnet (+40%)",      cost = 24000,  currency = "Cash", zone = "chamber", kind = "chamber", magnetMult = 1.40, req = "chamber_tier_dash", pos = Vector3.new(-66, 0,  42) },
	{ id = "chamber_life_1",     label = "Battery (+45% Life)",     cost = 11000,  currency = "Cash", zone = "chamber", kind = "chamber", lifeMult = 1.45,   req = "chamber_rate_1",    pos = Vector3.new(-66, 0,  20) },
	{ id = "chamber_tier_leap",  label = "Evolve: LEAPER (T3)",     cost = 82000,  currency = "Cash", zone = "chamber", kind = "chamber", archetype = "leaper",   req = "chamber_magnet_1",  pos = Vector3.new(-86, 0,  42) },
	{ id = "chamber_cap_2",      label = "Clone Bay +2 (Max 5)",    cost = 130000, currency = "Cash", zone = "chamber", kind = "chamber", maxClones = 5, req = "chamber_tier_leap", pos = Vector3.new(-86, 0,  22) },
	{ id = "chamber_speed_1",    label = "Speed Rig (+25% Spd)",    cost = 190000, currency = "Cash", zone = "chamber", kind = "chamber", speedMult = 1.25,  req = "chamber_life_1",    pos = Vector3.new(-66, 0,   0) },
	{ id = "chamber_tier_grap",  label = "Evolve: GRAPPLER (T4)",   cost = 820000, currency = "Cash", zone = "chamber", kind = "chamber", archetype = "grappler", req = "chamber_cap_2",     pos = Vector3.new(-86, 0,   2) },
	{ id = "chamber_tier_apex",  label = "Evolve: APEX (T5)",       cost = 240,    currency = "Gems", zone = "chamber", kind = "chamber", archetype = "apex",     req = "chamber_tier_grap", pos = Vector3.new(-86, 0, -18) },
	{ id = "chamber_cap_3",      label = "Mega Bay +3 (Max 8)",     cost = 280,   currency = "Gems", zone = "chamber", kind = "chamber", maxClones = 8, req = "chamber_tier_apex", pos = Vector3.new(-86, 0, -38) },
	{ id = "chamber_overclock",  label = "Hive Overclock (3.2s)",   cost = 340,   currency = "Gems", zone = "chamber", kind = "chamber", interval = 3.2, lifeMult = 1.75, speedMult = 1.25, req = "chamber_cap_3", pos = Vector3.new(-86, 0, -58) },

	-- === BRANCH 2: ACROBAT (East Wing — 3 Unbraided Columns, Roots Closest to Spawn!) ===
	{ id = "self_dash",      label = "Dash Boots (Q)",          cost = 480,   currency = "Cash", zone = "armory", kind = "selfGear", gear = "dash",     pos = Vector3.new(50, 0,  10) },
	{ id = "self_speed",     label = "Strider Boots (+30% Spd)",cost = 720,   currency = "Cash", zone = "armory", kind = "selfGear", gear = "speed",    pos = Vector3.new(28, 0,  10) },
	{ id = "self_dash_cd",   label = "Twin Coil (-35% CD)",     cost = 3200,  currency = "Cash", zone = "armory", kind = "selfGear", gear = "cooldown", req = "self_dash",    pos = Vector3.new(72, 0,  10) },
	{ id = "self_magnet",    label = "Aura Magnet (+55% Drop / +24% Pad)", cost = 12000, currency = "Cash", zone = "armory", kind = "selfGear", gear = "magnet", req = "self_speed", pos = Vector3.new(28, 0, -12) },
	{ id = "self_leap",      label = "Leap Thrusters (E)",      cost = 20000,  currency = "Cash", zone = "armory", kind = "selfGear", gear = "leap",     req = "self_dash",    pos = Vector3.new(50, 0, -12) },
	{ id = "self_combo",     label = "Thermal Flow (+30% Mult)",cost = 85000,  currency = "Cash", zone = "armory", kind = "selfGear", gear = "combo",    req = "self_leap",    pos = Vector3.new(72, 0, -34) },
	{ id = "self_air_boost", label = "Impulse Coil (+20% Pwr)", cost = 140000, currency = "Cash", zone = "armory", kind = "selfGear", gear = "impulse",  req = "self_dash_cd", pos = Vector3.new(72, 0, -12) },
	{ id = "self_grapple",   label = "Grapple Hook (R/F)",      cost = 300000, currency = "Cash", zone = "armory", kind = "selfGear", gear = "grapple",  req = "self_leap",    pos = Vector3.new(50, 0, -34) },
	{ id = "self_tether",    label = "Long Tether (+45%)",      cost = 1800000, currency = "Cash", zone = "armory", kind = "selfGear", gear = "tether",   req = "self_grapple", pos = Vector3.new(28, 0, -34) },

	-- === BRANCH 3: CARTOGRAPHER & CANNONS (North Battery Curved Arc!) ===
	{ id = "launcher_t2",    label = "Cannon -> T2",            cost = 8000,  currency = "Cash", zone = "launch", kind = "launcher", targetTier = 2, reqAny = { "chamber_tier_dash", "self_dash" },    pos = Vector3.new(-62, 0, -52) },
	{ id = "launcher_t3",    label = "Cannon -> T3",            cost = 85000, currency = "Cash", zone = "launch", kind = "launcher", targetTier = 3, reqAny = { "chamber_tier_leap", "self_leap" },    pos = Vector3.new(-28, 0, -62) },
	{ id = "launcher_t4",    label = "Cannon -> T4",            cost = 960000, currency = "Cash", zone = "launch", kind = "launcher", targetTier = 4, reqAny = { "chamber_tier_grap", "self_grapple" }, pos = Vector3.new( 28, 0, -62) },
	{ id = "launcher_t5",    label = "Cannon -> T5",            cost = 360,   currency = "Gems", zone = "launch", kind = "launcher", targetTier = 5, reqAny = { "chamber_tier_apex", "self_tether" },  pos = Vector3.new( 62, 0, -52) },

	-- === BRANCH 4: INDUSTRY & VAULT (South-East Wing + Centered Solar Crown!) ===
	{ id = "vault_tube_1",   label = "Cash Drip I (+$6/s)",     cost = 520,    currency = "Cash", zone = "utility", kind = "income",  rate = 6,    reqAny = { "self_dash", "self_speed" }, pos = Vector3.new(28, 0, 32) },
	{ id = "vault_scout",    label = "Survey Lens (+50% 1st/Shift)", cost = 1600, currency = "Cash", zone = "utility", kind = "utility", effect = "surveyLens", reqAny = { "self_dash", "self_speed" }, pos = Vector3.new(28, 0, 54) },
	{ id = "vault_tube_2",   label = "Kinetic Reactor (+$65/s)",cost = 24000,  currency = "Cash", zone = "utility", kind = "income",  rate = 65,   req = "vault_tube_1",     pos = Vector3.new(50, 0, 32) },
	{ id = "vault_interest", label = "Compound Vault (+5%/m)",  cost = 195000, currency = "Cash", zone = "utility", kind = "utility", effect = "compound",   req = "vault_scout",      pos = Vector3.new(50, 0, 54) },
	{ id = "vault_tube_3",   label = "Turbine Drip (+$750/s)",  cost = 780000, currency = "Cash", zone = "utility", kind = "income",  rate = 750,  req = "vault_tube_2",     pos = Vector3.new(72, 0, 32) },
	{ id = "gem_refiner",    label = "Gem Refiner (+30% ◆)",    cost = 960000, currency = "Cash", zone = "utility", kind = "utility", effect = "gemRefiner", mult = 0.30, req = "vault_interest", pos = Vector3.new(72, 0, 54) },
	{ id = "gem_crown_aura", label = "Solar Crown (+45% All)",  cost = 420,   currency = "Gems", zone = "utility", kind = "utility", effect = "solarAura",  mult = 1.45, reqAny = { "chamber_tier_apex", "self_tether" }, pos = Vector3.new(0, 0, 10) },
}

GameConfig.MAP = {
	NUM_BASES = 4,
	BASE_RING_RADIUS = 640,     -- Wide amphitheater Sky-Dock framing all 5 strictly-gated tiers + Y=740 Astrolabe Crown!
	HUB_HEIGHT_Y = 148.0,       -- Graceful 21.3-deg viaduct slope to Harbor Ring (Y=24) + dramatic sightline UP to T3-T5 & Crown!
	KILL_FLOOR_Y = 2.0,
	CRYSTAL_SPAWN_BASE_INTERVAL = 1.9,
	PLAYER_CLAIM_RADIUS = 11.0,
	-- Exact T-shaped onHub polygon bounds in baseCF local space:
	BASE_X_MIN = -100, BASE_X_MAX = 100, BASE_Z_MIN = -74, BASE_Z_MAX = 78,
	BELV_X_MIN = -26,  BELV_X_MAX = 26,  BELV_Z_MAX = 90,
	APRON_X_MIN = -12, APRON_X_MAX = 12, APRON_Z_MIN = -84,
	BASE_Y_MIN = -10,  BASE_Y_MAX = 90,
}

return GameConfig
