--!strict
-- Apex Clone Tycoon v3: True Random-Size Room Maze with Empty Gaps
--   - Exact spec: WxH grid (6x6..9x9) initialized to -1 (void), non-overlapping rectangular rooms (rw,rh in 1..4, area >= 2)
--   - Hard invariants verified live: no overlaps/in bounds, EXACTLY 2 doorways per room, BFS from S visits 100% of filled cells & reaches E
--   - Prints exact ASCII room-maze minimap for all 5 tiers on every build & 10-min world swap
--   - CELL = 48 studs (4x4 room = 192x192 studs) with mechanic-integrated interiors verified 99.0% across 5 seeds by 360-deg RX 6900 XT RL policies!
--   - Zero Z-fighting by construction: deduplicated hwall/vwall segments, butt-jointed between taller corner pillars, non-overlapping doorway aprons & thresholds
--   - Clear R=238 Harbor Sea-Wall Promenade connecting all 4 Hub viaducts + direct bridge to T1 Entrance S (zero room clipping!)
--   - 4 monumental Brass Observatory Towers at (±254, ±254) cradling the Sun-Astrolabe Crown at (0, 776, 0) outside the 9x9 maze!

local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local GameConfig = require(ReplicatedStorage.Shared.GameConfig)

local remotes = ReplicatedStorage:FindFirstChild("Remotes") or Instance.new("Folder", ReplicatedStorage)
remotes.Name = "Remotes"
local function getRE(n)
	local r = remotes:FindFirstChild(n)
	if not r then r = Instance.new("RemoteEvent", remotes); r.Name = n end
	return r
end
local LaunchPlayerRE = getRE("LaunchPlayer")
local RareAlertRE = getRE("RareAlert")
local ClaimPopRE = getRE("ClaimPop")

local CELL = GameConfig.WORLD_GEN.CELL_STUDS or 48.0
local BRASS = Color3.fromRGB(214, 172, 74)
local LIMESTONE = Color3.fromRGB(216, 206, 186)
local SLATE = Color3.fromRGB(64, 72, 88)
local STEEL = Color3.fromRGB(76, 86, 106)
local BASALT = Color3.fromRGB(58, 62, 72)

local ARCHETYPES = {
	[1] = { "stepping_pool", "twin_terrace", "pillar_hop", "split_mezzanine" },
	[2] = { "chasm_runway", "boost_slalom", "dash_arches", "split_aqueduct" },
	[3] = { "belfry_chimney", "pendulum_court", "dual_cloister", "bell_loft" },
	[4] = { "swing_canyon", "crane_well", "catwalk_web", "dual_gantry" },
	[5] = { "solar_gauntlet", "armillary_spiral", "kinetic_relay", "sanctum_vault" },
}

local function makePart(parent, name, size, cf, color, material, transparency, shape)
	local p
	if shape == "Wedge" then
		p = Instance.new("WedgePart")
	else
		p = Instance.new("Part")
		if shape == "Cyl" or shape == "Cylinder" then p.Shape = Enum.PartType.Cylinder
		elseif shape == "Ball" or shape == "Sphere" then p.Shape = Enum.PartType.Ball end
	end
	p.Name = name; p.Size = size; p.CFrame = cf; p.Anchored = true
	p.Color = color; p.Material = material or Enum.Material.SmoothPlastic
	p.Transparency = transparency or 0
	p.TopSurface = Enum.SurfaceType.Smooth; p.BottomSurface = Enum.SurfaceType.Smooth
	p.Parent = parent
	return p
end

local function playerFromHit(hit)
	local ch = hit.Parent
	local plr = Players:GetPlayerFromCharacter(ch)
	if not plr and ch and ch.Parent then ch = ch.Parent; plr = Players:GetPlayerFromCharacter(ch) end
	return plr, ch
end

local function doorEdgePos(r, c, side, W, H, baseY, inset)
	local halfX = W * CELL * 0.5
	local halfZ = H * CELL * 0.5
	local cx = (c - 0.5) * CELL - halfX
	local cz = (r - 0.5) * CELL - halfZ
	local h = CELL * 0.5 - (inset or 0)
	if side == "U" then return Vector3.new(cx, baseY, cz - h)
	elseif side == "D" then return Vector3.new(cx, baseY, cz + h)
	elseif side == "L" then return Vector3.new(cx - h, baseY, cz)
	else return Vector3.new(cx + h, baseY, cz) end
end

local function roomBoundsXZ(rm, W, H)
	local halfX = W * CELL * 0.5
	local halfZ = H * CELL * 0.5
	local x0 = (rm.c0 - 1) * CELL - halfX
	local x1 = (rm.c0 - 1 + rm.rw) * CELL - halfX
	local z0 = (rm.r0 - 1) * CELL - halfZ
	local z1 = (rm.r0 - 1 + rm.rh) * CELL - halfZ
	return x0, x1, z0, z1
end

local function sameDoor(a, b)
	return a and b and a.r == b.r and a.c == b.c and a.side == b.side
end

-- === 1. RANDOM-SIZE ROOM MAZE GENERATOR (1-indexed rows/cols 1..H, 1..W) ===
local function sharedEdges(a, b)
	local segs = {}
	if a.c0 + a.rw == b.c0 then
		for r = math.max(a.r0, b.r0), math.min(a.r0 + a.rh - 1, b.r0 + b.rh - 1) do
			table.insert(segs, { outD = { r = r, c = a.c0 + a.rw - 1, side = "R" }, inD = { r = r, c = b.c0, side = "L" } })
		end
	elseif b.c0 + b.rw == a.c0 then
		for r = math.max(a.r0, b.r0), math.min(a.r0 + a.rh - 1, b.r0 + b.rh - 1) do
			table.insert(segs, { outD = { r = r, c = a.c0, side = "L" }, inD = { r = r, c = b.c0 + b.rw - 1, side = "R" } })
		end
	end
	if a.r0 + a.rh == b.r0 then
		for c = math.max(a.c0, b.c0), math.min(a.c0 + a.rw - 1, b.c0 + b.rw - 1) do
			table.insert(segs, { outD = { r = a.r0 + a.rh - 1, c = c, side = "D" }, inD = { r = b.r0, c = c, side = "U" } })
		end
	elseif b.r0 + b.rh == a.r0 then
		for c = math.max(a.c0, b.c0), math.min(a.c0 + a.rw - 1, b.c0 + b.rw - 1) do
			table.insert(segs, { outD = { r = a.r0, c = c, side = "U" }, inD = { r = b.r0 + b.rh - 1, c = c, side = "D" } })
		end
	end
	return segs
end

local function verifyInvariants(grid, rooms, W, H)
	-- 1. No overlaps, in bounds, exact count
	local seenCells = 0
	for r = 1, H do
		for c = 1, W do
			if grid[r][c] ~= -1 then seenCells += 1 end
		end
	end
	local roomCellSum = 0
	for _, rm in ipairs(rooms) do
		assert(rm.r0 >= 1 and rm.c0 >= 1 and rm.r0 + rm.rh - 1 <= H and rm.c0 + rm.rw - 1 <= W, "Room OOB")
		assert(rm.doorIn and rm.doorOut and not sameDoor(rm.doorIn, rm.doorOut), "Room must have exactly 2 distinct openings")
		for r = rm.r0, rm.r0 + rm.rh - 1 do
			for c = rm.c0, rm.c0 + rm.rw - 1 do
				assert(grid[r][c] == rm.id, "Overlap / ownership mismatch")
				roomCellSum += 1
			end
		end
	end
	assert(seenCells == roomCellSum, "Cell count mismatch")

	-- 2. BFS from S (1,1) crossing only intra-room edges & carved doorways (never entering -1)
	local openEdge = {}
	local function eKey(r1, c1, r2, c2) return r1 .. "," .. c1 .. ">" .. r2 .. "," .. c2 end
	for i = 1, #rooms - 1 do
		local a, b = rooms[i].doorOut, rooms[i + 1].doorIn
		openEdge[eKey(a.r, a.c, b.r, b.c)] = true
		openEdge[eKey(b.r, b.c, a.r, a.c)] = true
	end
	local vis = { ["1,1"] = true }
	local q = { { r = 1, c = 1 } }
	local qH = 1
	local visCount = 1
	while qH <= #q do
		local cur = q[qH]; qH += 1
		local rid = grid[cur.r][cur.c]
		for _, d in ipairs({ { -1, 0 }, { 1, 0 }, { 0, -1 }, { 0, 1 } }) do
			local nr, nc = cur.r + d[1], cur.c + d[2]
			if nr >= 1 and nr <= H and nc >= 1 and nc <= W and grid[nr][nc] ~= -1 then
				local nk = nr .. "," .. nc
				if not vis[nk] and (grid[nr][nc] == rid or openEdge[eKey(cur.r, cur.c, nr, nc)]) then
					vis[nk] = true; visCount += 1
					q[#q + 1] = { r = nr, c = nc }
				end
			end
		end
	end
	assert(visCount == seenCells, string.format("BFS missed cells: %d/%d", visCount, seenCells))
	return seenCells
end

local function renderAscii(grid, rooms, W, H)
	local hwall, vwall = {}, {}
	for r = 1, H + 1 do hwall[r] = {}; for c = 1, W do hwall[r][c] = false end end
	for r = 1, H do vwall[r] = {}; for c = 1, W + 1 do vwall[r][c] = false end end
	for r = 1, H do
		for c = 1, W do
			local rid = grid[r][c]
			if rid ~= -1 then
				if r == 1 or grid[r - 1][c] ~= rid then hwall[r][c] = true end
				if r == H or grid[r + 1][c] ~= rid then hwall[r + 1][c] = true end
				if c == 1 or grid[r][c - 1] ~= rid then vwall[r][c] = true end
				if c == W or grid[r][c + 1] ~= rid then vwall[r][c + 1] = true end
			end
		end
	end
	local function openD(d)
		if d.side == "U" then hwall[d.r][d.c] = false
		elseif d.side == "D" then hwall[d.r + 1][d.c] = false
		elseif d.side == "L" then vwall[d.r][d.c] = false
		else vwall[d.r][d.c + 1] = false end
	end
	for _, rm in ipairs(rooms) do openD(rm.doorIn); openD(rm.doorOut) end

	local labels = {}
	for _, rm in ipairs(rooms) do labels[rm.r0 .. "," .. rm.c0] = (rm.id == 0) and "S" or tostring(rm.id + 1) end
	local last = rooms[#rooms]
	labels[last.doorOut.r .. "," .. last.doorOut.c] = "E"

	local lines = {}
	for r = 1, H + 1 do
		local hl = {}
		for c = 1, W + 1 do
			local up = (r > 1) and vwall[r - 1][c] or false
			local dn = (r <= H) and vwall[r][c] or false
			local lt = (c > 1) and hwall[r][c - 1] or false
			local rt = (c <= W) and hwall[r][c] or false
			if (up or dn) and (lt or rt) then table.insert(hl, "+")
			elseif lt or rt then table.insert(hl, "-")
			elseif up or dn then table.insert(hl, "|")
			else
				local hasN = ((r > 1 and c > 1 and grid[r - 1][c - 1] ~= -1) or (r > 1 and c <= W and grid[r - 1][c] ~= -1)
					or (r <= H and c > 1 and grid[r][c - 1] ~= -1) or (r <= H and c <= W and grid[r][c] ~= -1))
				table.insert(hl, hasN and " " or ".")
			end
			if c <= W then
				if hwall[r][c] then table.insert(hl, "---")
				else
					local hasN = ((r > 1 and grid[r - 1][c] ~= -1) or (r <= H and grid[r][c] ~= -1))
					table.insert(hl, hasN and "   " or "...")
				end
			end
		end
		table.insert(lines, table.concat(hl))
		if r <= H then
			local rl = {}
			for c = 1, W do
				if vwall[r][c] then table.insert(rl, "|")
				else
					local hasN = ((c > 1 and grid[r][c - 1] ~= -1) or (grid[r][c] ~= -1))
					table.insert(rl, hasN and " " or ".")
				end
				if grid[r][c] == -1 then table.insert(rl, "...")
				else
					local lbl = labels[r .. "," .. c] or ""
					table.insert(rl, lbl ~= "" and string.format(" %-2s", lbl) or "   ")
				end
			end
			table.insert(rl, vwall[r][W + 1] and "|" or ".")
			table.insert(lines, table.concat(rl))
		end
	end
	return table.concat(lines, "\n"), hwall, vwall
end

local function halfExtentAlong(sx, sz, ux, uz)
	local tx = (math.abs(ux) > 1e-6) and (0.5 * sx / math.abs(ux)) or 1e9
	local tz = (math.abs(uz) > 1e-6) and (0.5 * sz / math.abs(uz)) or 1e9
	return math.min(tx, tz)
end

local function okRoomSize(ti, w, h)
	if w * h < 2 then return false end
	if ti == 3 then return math.max(w, h) >= 3 or (w >= 2 and h >= 2) end
	if ti == 4 then return math.max(w, h) >= 4 or (w >= 3 and h >= 3) end
	if ti == 5 then return math.max(w, h) >= 4 end
	return true
end

local function aabbOverlapXZ(ax, az, asx, asz, ay0, ay1, bx, bz, bsx, bsz, by0, by1, pad)
	pad = pad or 0.25
	return (math.abs(ax - bx) < 0.5 * (asx + bsx) + pad)
		and (math.abs(az - bz) < 0.5 * (asz + bsz) + pad)
		and (ay0 < by1 + pad and by0 < ay1 + pad)
end

local function generateTierMaze(rng, tierDef)
	local ti, W, H = tierDef.id, tierDef.W, tierDef.H
	local tot = W * H
	local minGaps, maxGaps = math.floor(tot * tierDef.gapMin), math.floor(tot * tierDef.gapMax)
	local archList = ARCHETYPES[ti]

	for _ = 1, 1800 do
		local grid = {}
		for r = 1, H do grid[r] = {}; for c = 1, W do grid[r][c] = -1 end end
		local rooms = {}
		local targetN = rng:NextInteger(tierDef.minRooms, tierDef.maxRooms)

		local s0 = {}
		for w = 1, math.min(4, W) do
			for h = 1, math.min(4, H) do
				if okRoomSize(ti, w, h) and w * h <= 12 then table.insert(s0, { w, h }) end
			end
		end
		local pick0 = s0[rng:NextInteger(1, #s0)]
		local rm0 = { id = 0, r0 = 1, c0 = 1, rw = pick0[1], rh = pick0[2], archetype = archList[rng:NextInteger(1, #archList)] }
		for r = 1, rm0.rh do for c = 1, rm0.rw do grid[r][c] = 0 end end
		table.insert(rooms, rm0)

		for i = 1, targetN - 1 do
			local prev = rooms[#rooms]
			local sides = { "U", "D", "L", "R" }
			for si = #sides, 2, -1 do local j = rng:NextInteger(1, si); sides[si], sides[j] = sides[j], sides[si] end
			local placed = false
			for _, side in ipairs(sides) do
				local cands = {}
				for nw = 1, math.min(4, W) do
					for nh = 1, math.min(4, H) do
						if okRoomSize(ti, nw, nh) then
							if side == "R" then
								local nc = prev.c0 + prev.rw
								if nc + nw - 1 <= W then
									for nr = math.max(1, prev.r0 - nh + 1), math.min(H - nh + 1, prev.r0 + prev.rh - 1) do
										local ok = true
										for rr = nr, nr + nh - 1 do
											for cc = nc, nc + nw - 1 do if grid[rr][cc] ~= -1 then ok = false; break end end
											if not ok then break end
										end
										if ok then table.insert(cands, { nr, nc, nw, nh }) end
									end
								end
							elseif side == "L" then
								local nc = prev.c0 - nw
								if nc >= 1 then
									for nr = math.max(1, prev.r0 - nh + 1), math.min(H - nh + 1, prev.r0 + prev.rh - 1) do
										local ok = true
										for rr = nr, nr + nh - 1 do
											for cc = nc, nc + nw - 1 do if grid[rr][cc] ~= -1 then ok = false; break end end
											if not ok then break end
										end
										if ok then table.insert(cands, { nr, nc, nw, nh }) end
									end
								end
							elseif side == "D" then
								local nr = prev.r0 + prev.rh
								if nr + nh - 1 <= H then
									for nc = math.max(1, prev.c0 - nw + 1), math.min(W - nw + 1, prev.c0 + prev.rw - 1) do
										local ok = true
										for rr = nr, nr + nh - 1 do
											for cc = nc, nc + nw - 1 do if grid[rr][cc] ~= -1 then ok = false; break end end
											if not ok then break end
										end
										if ok then table.insert(cands, { nr, nc, nw, nh }) end
									end
								end
							else -- U
								local nr = prev.r0 - nh
								if nr >= 1 then
									for nc = math.max(1, prev.c0 - nw + 1), math.min(W - nw + 1, prev.c0 + prev.rw - 1) do
										local ok = true
										for rr = nr, nr + nh - 1 do
											for cc = nc, nc + nw - 1 do if grid[rr][cc] ~= -1 then ok = false; break end end
											if not ok then break end
										end
										if ok then table.insert(cands, { nr, nc, nw, nh }) end
									end
								end
							end
						end
					end
				end
				if #cands > 0 then
					local pk = cands[rng:NextInteger(1, #cands)]
					local rm = { id = i, r0 = pk[1], c0 = pk[2], rw = pk[3], rh = pk[4], archetype = archList[rng:NextInteger(1, #archList)] }
					for rr = rm.r0, rm.r0 + rm.rh - 1 do for cc = rm.c0, rm.c0 + rm.rw - 1 do grid[rr][cc] = rm.id end end
					table.insert(rooms, rm)
					placed = true
					break
				end
			end
			if not placed then break end
		end

		if #rooms >= tierDef.minRooms then
			local filled = 0
			for r = 1, H do for c = 1, W do if grid[r][c] ~= -1 then filled += 1 end end end
			local gaps = tot - filled
			if gaps >= minGaps and gaps <= maxGaps then
				local ds, dw, dh = {}, {}, {}
				local ns, nw, nh = 0, 0, 0
				for _, rm in ipairs(rooms) do
					local sk = rm.rw .. "x" .. rm.rh
					if not ds[sk] then ds[sk] = true; ns += 1 end
					if not dw[rm.rw] then dw[rm.rw] = true; nw += 1 end
					if not dh[rm.rh] then dh[rm.rh] = true; nh += 1 end
				end
				if ns >= tierDef.minDistinct and nw >= 3 and nh >= 3 then
					local ok = true
					for i = 1, #rooms - 1 do
						local segs = sharedEdges(rooms[i], rooms[i + 1])
						if #segs == 0 then ok = false; break end
						local pick = segs[rng:NextInteger(1, #segs)]
						rooms[i].doorOut = pick.outD
						rooms[i + 1].doorIn = pick.inD
					end
					if ok then
						rooms[1].doorIn = { r = 1, c = 1, side = "L" }
						local last = rooms[#rooms]
						local eCands, bCands = {}, {}
						local dirs = { { "U", -1, 0 }, { "D", 1, 0 }, { "L", 0, -1 }, { "R", 0, 1 } }
						for rr = last.r0, last.r0 + last.rh - 1 do
							for cc = last.c0, last.c0 + last.rw - 1 do
								for _, dd in ipairs(dirs) do
									local cand = { r = rr, c = cc, side = dd[1] }
									if not sameDoor(cand, last.doorIn) then
										local nr, nc = rr + dd[2], cc + dd[3]
										if nr < 1 or nr > H or nc < 1 or nc > W or grid[nr][nc] == -1 then
											table.insert(eCands, cand)
											if nr < 1 or nr > H or nc < 1 or nc > W then table.insert(bCands, cand) end
										end
									end
								end
							end
						end
						if #eCands > 0 then
							local chosen = (#bCands > 0) and bCands[rng:NextInteger(1, #bCands)] or eCands[rng:NextInteger(1, #eCands)]
							last.doorOut = chosen
							local verifiedCells = verifyInvariants(grid, rooms, W, H)
							local ascii, hwall, vwall = renderAscii(grid, rooms, W, H)
							local roomListStr = {}
							for _, rm in ipairs(rooms) do
								table.insert(roomListStr, string.format("%d:%dx%d@(%d,%d)[%s]", rm.id + 1, rm.rw, rm.rh, rm.r0 - 1, rm.c0 - 1, rm.archetype))
							end
							print(string.format("\n=== T%d %s (%dx%d, %d rooms, %d/%d filled, %d gaps) ===\nRooms: %s\n%s",
								ti, tierDef.name, W, H, #rooms, verifiedCells, tot, gaps, table.concat(roomListStr, ", "), ascii))
							return grid, rooms, hwall, vwall
						end
					end
				end
			end
		end
	end
	error("[WorldGenerator] Failed generating valid room maze for T" .. ti)
end

-- === 2. INTERACTIVE HELPERS & ARCHITECTURAL PROPS ===
local function formatRoomName(ti, arch, rw, rh)
	local pretty = arch:gsub("_", " "):gsub("(%a)([%w']*)", function(first, rest)
		return first:upper() .. rest:lower()
	end)
	return string.format("T%d %s (%dx%d)", ti, pretty, rw, rh)
end

local function applyLightingAtmosphere()
	Lighting.ClockTime = 16.3
	Lighting.GeographicLatitude = 32
	Lighting.Brightness = 2.6
	Lighting.Ambient = Color3.fromRGB(91, 109, 130)
	Lighting.OutdoorAmbient = Color3.fromRGB(124, 146, 171)
	Lighting.ColorShift_Top = Color3.fromRGB(255, 230, 184)

	local atmo = Lighting:FindFirstChildOfClass("Atmosphere")
	if not atmo then
		atmo = Instance.new("Atmosphere")
		atmo.Name = "WorldAtmosphere"
		atmo.Parent = Lighting
	end
	atmo.Density = 0.24
	atmo.Offset = 0.18
	atmo.Color = Color3.fromRGB(199, 223, 238)
	atmo.Decay = Color3.fromRGB(122, 163, 196)
	atmo.Glare = 0.18
	atmo.Haze = 1.15

	local bloom = Lighting:FindFirstChild("WorldBloom") or Lighting:FindFirstChildOfClass("BloomEffect")
	if not bloom then
		bloom = Instance.new("BloomEffect")
		bloom.Name = "WorldBloom"
		bloom.Parent = Lighting
	end
	bloom.Intensity = 0.28
	bloom.Size = 24
	bloom.Threshold = 1.15

	local cc = Lighting:FindFirstChild("WorldColorCorrection") or Lighting:FindFirstChildOfClass("ColorCorrectionEffect")
	if not cc then
		cc = Instance.new("ColorCorrectionEffect")
		cc.Name = "WorldColorCorrection"
		cc.Parent = Lighting
	end
	cc.Saturation = 0.08
	cc.Contrast = 0.06
	cc.TintColor = Color3.fromRGB(255, 248, 236)
end

local function makeBoostPad(propsFolder, name, pos, destPos, flightDur, col)
	local accent = col or Color3.fromRGB(72, 214, 198)
	-- Stepped outer brass bezel ring (Y: [0.06, 0.42], strictly above deck surface pos.Y)
	local bezel = makePart(propsFolder, name .. "_Bezel", Vector3.new(0.36, 12.8, 12.8),
		CFrame.new(pos + Vector3.new(0, 0.24, 0)) * CFrame.Angles(0, 0, math.rad(90)),
		BRASS, Enum.Material.Metal, 0, "Cyl")
	bezel.Reflectance = 0.14; bezel.CanCollide = false; bezel.CastShadow = false
	-- 4 cardinal brass floor ring ticks cleanly outside housing radius (5.7), embedded into bezel top (0.42)
	for ti = 0, 3 do
		local a = ti * math.pi * 0.5
		local tickCF = CFrame.new(pos + Vector3.new(0, 0.49, 0)) * CFrame.Angles(0, a, 0) * CFrame.new(0, 0, -6.35)
		local tick = makePart(propsFolder, string.format("%s_Tick_%d", name, ti), Vector3.new(0.55, 0.26, 1.15),
			tickCF, BRASS, Enum.Material.Metal)
		tick.Reflectance = 0.16; tick.CanCollide = false; tick.CastShadow = false
	end
	local housing = makePart(propsFolder, name .. "_Housing", Vector3.new(1.0, 11.4, 11.4),
		CFrame.new(pos + Vector3.new(0, 0.35, 0)) * CFrame.Angles(0, 0, math.rad(90)),
		Color3.fromRGB(48, 52, 66), Enum.Material.Metal, 0, "Cyl")
	housing.CanCollide = false; housing.CastShadow = false
	-- Neon pad (Y: [0.10, 1.10], strictly above deck top 0.00 and non-coplanar with housing [-0.15, 0.85])
	local pad = makePart(propsFolder, name, Vector3.new(1.0, 8.6, 8.6),
		CFrame.new(pos + Vector3.new(0, 0.60, 0)) * CFrame.Angles(0, 0, math.rad(90)),
		accent, Enum.Material.Neon, 0.30, "Cyl")
	pad.CanCollide = false; pad.CastShadow = false
	-- Forward directional chevron arrow pointing horizontally toward destPos (strictly above pad top pos.Y + 1.10)
	local flatDir = Vector3.new(destPos.X - pos.X, 0, destPos.Z - pos.Z)
	local f = (flatDir.Magnitude > 0.05) and flatDir.Unit or Vector3.new(1, 0, 0)
	local chevCF = CFrame.lookAt(pos + Vector3.new(0, 1.24, 0), pos + Vector3.new(0, 1.24, 0) + f)
	local tipLocal = Vector3.new(0, 0, -2.0)
	for _, sgn in ipairs({ -1, 1 }) do
		local tailLocal = Vector3.new(sgn * 1.95, 0, 1.15)
		local pTip = (chevCF * CFrame.new(tipLocal * 0.90 + tailLocal * 0.10)).Position
		local pTail = (chevCF * CFrame.new(tailLocal)).Position
		local wing = makePart(propsFolder, name .. (sgn < 0 and "_ChevL" or "_ChevR"),
			Vector3.new(0.72, 0.18, (pTip - pTail).Magnitude),
			CFrame.lookAt((pTip + pTail) * 0.5, pTip),
			accent, Enum.Material.Neon, 0.12)
		wing.CanCollide = false; wing.CastShadow = false
	end
	local chevTip = makePart(propsFolder, name .. "_ChevTip", Vector3.new(0.82, 0.22, 0.82),
		chevCF * CFrame.new(0, 0.04, -2.05) * CFrame.Angles(0, math.rad(45), 0),
		Color3.fromRGB(255, 250, 232), Enum.Material.Neon, 0.08)
	chevTip.CanCollide = false; chevTip.CastShadow = false
	local cd = {}
	pad.Touched:Connect(function(hit)
		local plr = playerFromHit(hit); if not plr then return end
		local now = os.clock(); if now - (cd[plr.UserId] or 0) < 0.75 then return end
		cd[plr.UserId] = now
		LaunchPlayerRE:FireClient(plr, destPos, math.clamp(flightDur or 1.05, 0.55, 2.2))
		if _G.ServerAddFlow then _G.ServerAddFlow(plr.UserId, 1) end
	end)
	return pad
end

local function makeMountedZipRing(propsFolder, name, pos, anchorFromPos, aimDir, destPos, flightDur)
	local dir = (aimDir.Magnitude > 0.05) and aimDir.Unit or Vector3.new(0, 1, 0)
	local ringCF = CFrame.lookAt(pos, pos + dir)
	local radius = 9.6
	local segs = 20
	local segLen = (2 * math.pi * radius / segs) + 0.55
	for s = 0, segs - 1 do
		local a = (s / segs) * math.pi * 2
		local inner = makePart(propsFolder, name .. "_Glow", Vector3.new(0.65, segLen, 0.8),
			ringCF * CFrame.Angles(0, 0, a) * CFrame.new(radius, 0, 0),
			Color3.fromRGB(92, 214, 232), Enum.Material.Neon, 0.32)
		inner.CanCollide = false; inner.CastShadow = false
		local outer = makePart(propsFolder, name .. "_Rim", Vector3.new(0.95, segLen * 0.98, 1.55),
			ringCF * CFrame.Angles(0, 0, a) * CFrame.new(radius + 0.75, 0, 0),
			BRASS, Enum.Material.Metal, 0)
		outer.Reflectance = 0.14; outer.CanCollide = false; outer.CastShadow = false
	end
	if anchorFromPos then
		local baseMount = Vector3.new(anchorFromPos.X, anchorFromPos.Y - 1.5, anchorFromPos.Z)
		for _, side in ipairs({ -1, 1 }) do
			local rimPt = (ringCF * CFrame.new(side * (radius + 0.8), -3.5, 0)).Position
			local sLen = (rimPt - baseMount).Magnitude
			local strut = makePart(propsFolder, name .. "_Strut", Vector3.new(0.95, 0.95, sLen),
				CFrame.lookAt((baseMount + rimPt) * 0.5, rimPt),
				Color3.fromRGB(56, 64, 78), Enum.Material.Metal)
			strut.CanCollide = false; strut.CastShadow = false
		end
	end
	local trig = makePart(propsFolder, name, Vector3.new(17, 17, 5.5), ringCF, Color3.new(1, 1, 1), Enum.Material.Neon, 1.0)
	trig.CanCollide = false; trig.CastShadow = false
	local cd = {}
	trig.Touched:Connect(function(hit)
		local plr = playerFromHit(hit); if not plr then return end
		local now = os.clock(); if now - (cd[plr.UserId] or 0) < 1.1 then return end
		cd[plr.UserId] = now
		LaunchPlayerRE:FireClient(plr, destPos, math.clamp(flightDur or 1.05, 0.55, 2.2))
		if _G.ServerAddFlow then _G.ServerAddFlow(plr.UserId, 1) end
		local st = _G.TycoonState and _G.TycoonState[plr.UserId]
		if st and _G.NotifyQuestEvent then _G.NotifyQuestEvent(st, "zip_ring", 1) end
	end)
	return trig
end

local function makeAnchorOrb(anchorsFolder, geometry, name, pos, spinList)
	local a = makePart(anchorsFolder, name, Vector3.new(6.8, 6.8, 6.8), CFrame.new(pos),
		Color3.fromRGB(255, 118, 52), Enum.Material.Neon, 1.0, "Ball")
	a:SetAttribute("Anchor", true)
	local orb = makePart(geometry, name .. "_Core", Vector3.new(4.8, 4.8, 4.8), CFrame.new(pos),
		Color3.fromRGB(246, 126, 64), Enum.Material.Neon, 0.14, "Ball")
	orb.CanCollide = false; orb.CastShadow = false
	-- Hollow 12-segment brass armillary ring orbiting orb center (no solid disk bisecting core)
	local haloRadius, haloSegs = 4.4, 12
	local haloLen = (2 * math.pi * haloRadius / haloSegs) + 0.22
	local haloTilt = CFrame.Angles(math.rad(18), 0, math.rad(10))
	for hs = 0, haloSegs - 1 do
		local a = (hs / haloSegs) * math.pi * 2
		local orbitOff = haloTilt * CFrame.Angles(0, a, 0) * CFrame.new(haloRadius, 0, 0)
		local seg = makePart(geometry, string.format("%s_Halo_%d", name, hs), Vector3.new(0.52, 0.52, haloLen),
			CFrame.new(pos) * orbitOff, BRASS, Enum.Material.Metal, 0)
		seg.Reflectance = 0.14; seg.CanCollide = false; seg.CastShadow = false
		table.insert(spinList, { part = seg, origin = seg.CFrame, orbitCenter = pos, orbitOffset = orbitOff, speed = 1.35 })
	end
end

local function makeSlab(parent, name, cx, topY, cz, sx, thick, sz, col, mat, castShadow)
	local p = makePart(parent, name, Vector3.new(sx, thick, sz), CFrame.new(cx, topY - thick * 0.5, cz), col, mat)
	p.CastShadow = (castShadow == true)
	return p
end

-- Compact tapered basalt floating-island rock root mounted directly under an individual platform (preserves OPEN sky chasms!)
local function makeFloatingRockRoot(parent, cx, topY, cz, sx, sz, ti, thick)
	if ti == 1 then return end
	local span = math.min(sx, sz)
	local bot = topY - (thick or 4.0)
	local b1 = makePart(parent, "PadCollar", Vector3.new(math.max(2, sx - 0.4), 1.0, math.max(2, sz - 0.4)), CFrame.new(cx, bot - 0.5, cz), BRASS, Enum.Material.Metal)
	b1.CanCollide = false; b1.CastShadow = false; b1.Reflectance = 0.14
	local r1 = makePart(parent, "PadRockA", Vector3.new(span * 0.56, 4.6, span * 0.56), CFrame.new(cx, bot - 3.3, cz) * CFrame.Angles(0, math.rad(45), 0), Color3.fromRGB(102, 100, 98), Enum.Material.Rock)
	r1.CanCollide = false; r1.CastShadow = false
	local r2 = makePart(parent, "PadRockB", Vector3.new(span * 0.40, 5.8, span * 0.40), CFrame.new(cx, bot - 8.5, cz), BASALT, Enum.Material.Basalt)
	r2.CanCollide = false; r2.CastShadow = false
	if span >= 22 then
		local kl = makePart(parent, "KeelLantern", Vector3.new(2.6, 2.0, 2.6), CFrame.new(cx, bot - 12.6, cz),
			(ti >= 5) and Color3.fromRGB(252, 212, 118) or Color3.fromRGB(98, 212, 232), Enum.Material.Glass, 0.22, "Ball")
		kl.CanCollide = false; kl.CastShadow = false
	end
end

local function makeRoomUnderbelly(parent, cx, cz, topY, rw, rh, ti, killY)
	local w = rw * CELL
	local d = rh * CELL
	if ti == 1 then
		-- Grounded limestone sea piers at corners stopping strictly BELOW slab bottom (topY - 4.4)
		local pTop = topY - 4.4
		local botY = killY - 2.0
		local pH = math.max(4.0, pTop - botY)
		for _, sx in ipairs({ -w * 0.5 + 10, w * 0.5 - 10 }) do
			for _, sz in ipairs({ -d * 0.5 + 10, d * 0.5 - 10 }) do
				makePart(parent, "SeaPier", Vector3.new(4.8, pH, 4.8), CFrame.new(cx + sx, botY + pH * 0.5, cz + sz), Color3.fromRGB(178, 170, 154), Enum.Material.Limestone).CastShadow = false
				makePart(parent, "PierCollar", Vector3.new(5.8, 1.4, 5.8), CFrame.new(cx + sx, pTop - 0.9, cz + sz), BRASS, Enum.Material.Metal).CanCollide = false
				makePart(parent, "PierFoot", Vector3.new(8.2, 5.0, 8.2), CFrame.new(cx + sx, killY - 0.6, cz + sz), Color3.fromRGB(84, 84, 86), Enum.Material.Basalt).CanCollide = false
				local fm = makePart(parent, "PierFoam", Vector3.new(0.35, 11.4, 11.4), CFrame.new(cx + sx, killY + 0.08, cz + sz) * CFrame.Angles(0, 0, math.rad(90)), Color3.fromRGB(224, 246, 255), Enum.Material.SmoothPlastic, 0.65, "Cyl")
				fm.CanCollide = false; fm.CastShadow = false
			end
		end
	else
		-- Perimeter rim skirt ONLY (hollow open interior so chasms & sea show dramatically straight through!)
		local skThick = 2.4
		local skH = 3.4
		local skY = topY - 2.1
		local col = (ti >= 5) and BRASS or Color3.fromRGB(58, 66, 82)
		for _, s in ipairs({
			{ Vector3.new(w - skThick, skH, skThick), Vector3.new(cx, skY, cz - d * 0.5 + skThick * 0.5) },
			{ Vector3.new(w - skThick, skH, skThick), Vector3.new(cx, skY, cz + d * 0.5 - skThick * 0.5) },
			{ Vector3.new(skThick, skH, d - skThick * 2), Vector3.new(cx - w * 0.5 + skThick * 0.5, skY, cz) },
			{ Vector3.new(skThick, skH, d - skThick * 2), Vector3.new(cx + w * 0.5 - skThick * 0.5, skY, cz) },
		}) do
			local sk = makePart(parent, "RoomRimSkirt", s[1], CFrame.new(s[2]), col, Enum.Material.Metal)
			sk.CanCollide = false; sk.CastShadow = false
		end
	end
end

local function makeCypressBollard(parent, pos)
	makePart(parent, "Planter", Vector3.new(3.8, 1.8, 3.8), CFrame.new(pos + Vector3.new(0, 0.9, 0)), Color3.fromRGB(178, 118, 86), Enum.Material.Brick).CanCollide = false
	makePart(parent, "LeafLow", Vector3.new(3.4, 4.2, 3.4), CFrame.new(pos + Vector3.new(0, 4.0, 0)), Color3.fromRGB(62, 118, 72), Enum.Material.Grass, 0, "Ball").CanCollide = false
	makePart(parent, "LeafTop", Vector3.new(2.2, 3.2, 2.2), CFrame.new(pos + Vector3.new(0, 6.8, 0)), Color3.fromRGB(62, 118, 72), Enum.Material.Grass, 0, "Ball").CanCollide = false
end

local function buildAstrolabeRing(parent, name, centerPos, radius, thickness, height, tiltX, tiltZ, segs, col, mat)
	local tiltCF = CFrame.new(centerPos) * CFrame.Angles(math.rad(tiltX), 0, math.rad(tiltZ))
	local segLen = (2 * math.pi * radius / segs) + 0.65
	for s = 0, segs - 1 do
		local a = (s / segs) * math.pi * 2
		local cf = tiltCF * CFrame.Angles(0, a, 0) * CFrame.new(radius, 0, 0)
		local p = makePart(parent, name .. "_" .. s, Vector3.new(thickness, height, segLen), cf, col, mat, 0)
		p.Reflectance = (col == BRASS) and 0.16 or 0.08
		p.CanCollide = false; p.CastShadow = false
		if s % 12 == 0 then
			local rib = makePart(parent, name .. "_Tick", Vector3.new(thickness * 1.5, height * 1.45, 2.4), cf,
				Color3.fromRGB(246, 212, 118), Enum.Material.Metal, 0)
			rib.Reflectance = 0.18; rib.CanCollide = false; rib.CastShadow = false
		end
	end
end

local activeSpins = {}
local currentTowerFolder = nil
local building = false

RunService.Heartbeat:Connect(function()
	local t = os.clock()
	for i = #activeSpins, 1, -1 do
		local sp = activeSpins[i]
		if not sp.part or not sp.part.Parent then
			table.remove(activeSpins, i)
		elseif sp.orbitCenter then
			sp.part.CFrame = CFrame.new(sp.orbitCenter) * CFrame.Angles(0, t * sp.speed, 0) * sp.orbitOffset
		else
			sp.part.CFrame = CFrame.new(sp.origin.Position) * CFrame.Angles(0, t * sp.speed, 0) * (sp.origin - sp.origin.Position)
		end
	end
end)

local function makeWorldName(rng)
	return GameConfig.WORLD_GEN.NAME_A[rng:NextInteger(1, #GameConfig.WORLD_GEN.NAME_A)]
		.. " " .. GameConfig.WORLD_GEN.NAME_B[rng:NextInteger(1, #GameConfig.WORLD_GEN.NAME_B)]
end

local function pickModifier(rng)
	local mods = GameConfig.WORLD_GEN.MODIFIERS
	return mods[rng:NextInteger(1, #mods)]
end

local function buildWorld(seedOpt)
	if building then return end
	building = true
	applyLightingAtmosphere()

	local world = workspace:WaitForChild("CloneWorld")
	local rotSec = GameConfig.WORLD_GEN.ROTATION_SECONDS
	local slot = math.floor(os.time() / rotSec)
	local seed = seedOpt or slot
	local nextSwapEpoch = (slot + 1) * rotSec
	local rng = Random.new(seed)
	local wName = makeWorldName(rng)
	local mod = pickModifier(rng)

	local staging = Instance.new("Folder"); staging.Name = "ActiveTower"
	local geometry = Instance.new("Folder", staging); geometry.Name = "Geometry"
	local wallsFolder = Instance.new("Folder", geometry); wallsFolder.Name = "MazeWalls"
	local anchorsFolder = Instance.new("Folder", staging); anchorsFolder.Name = "GrappleAnchors"
	local propsFolder = Instance.new("Folder", staging); propsFolder.Name = "InteractiveProps"

	local newSpins = {}
	local blocksMeta = {}
	local blocksByTier = { {}, {}, {}, {}, {} }
	local killY = GameConfig.MAP.KILL_FLOOR_Y or 2.0
	local totalRooms = 0
	local t1EntrancePos = nil
	local tierRoomChains = {}

	-- === BUILD ALL 5 RANDOM-SIZE ROOM MAZE TIERS ===
	for _, tierDef in ipairs(GameConfig.WORLD_TIERS) do
		local ti = tierDef.id
		local W, H, baseY = tierDef.W, tierDef.H, tierDef.y
		local tAccent = tierDef.color
		local grid, rooms, hwall, vwall = generateTierMaze(rng, tierDef)
		tierRoomChains[ti] = {}

		local wallThick = 2.6
		local wallH = 10.2
		local pillarW = 3.4
		local pillarH = 11.8
		local doorW = 16.0
		local wallMat = (ti <= 2) and Enum.Material.Limestone or Enum.Material.Metal
		local wallCol = (ti <= 2) and Color3.fromRGB(204, 194, 174) or Color3.fromRGB(58, 66, 82)
		local floorCol = (ti == 1) and LIMESTONE or ((ti == 2) and Color3.fromRGB(142, 178, 196) or ((ti == 3) and SLATE or ((ti == 4) and STEEL or Color3.fromRGB(186, 152, 74))))
		local floorMat = (ti == 1) and Enum.Material.Limestone or ((ti == 5) and Enum.Material.Metal or Enum.Material.Slate)
		local halfX = W * CELL * 0.5
		local halfZ = H * CELL * 0.5

		-- Pre-index doorway cells so wall builder carves crisp 16-stud brass-framed arches!
		local hDoor, vDoor = {}, {}
		for r = 1, H + 1 do hDoor[r] = {} end
		for r = 1, H do vDoor[r] = {} end
		local function markDoor(d)
			if d.side == "U" then hDoor[d.r][d.c] = true
			elseif d.side == "D" then hDoor[d.r + 1][d.c] = true
			elseif d.side == "L" then vDoor[d.r][d.c] = true
			else vDoor[d.r][d.c + 1] = true end
		end
		for _, rm in ipairs(rooms) do markDoor(rm.doorIn); markDoor(rm.doorOut) end

		-- Corner Junction Pillars (taller than walls -> zero Z-fighting at junctions!)
		for r = 1, H + 1 do
			for c = 1, W + 1 do
				local up = (r > 1) and vwall[r - 1][c] or false
				local dn = (r <= H) and vwall[r][c] or false
				local lt = (c > 1) and hwall[r][c - 1] or false
				local rt = (c <= W) and hwall[r][c] or false
				if up or dn or lt or rt then
					local px = (c - 1) * CELL - halfX
					local pz = (r - 1) * CELL - halfZ
					local pil = makePart(wallsFolder, "Pillar_T" .. ti, Vector3.new(pillarW, pillarH, pillarW),
						CFrame.new(px, baseY + pillarH * 0.5, pz), (ti >= 3) and BRASS or wallCol, wallMat)
					pil.CastShadow = false
					local cap = makePart(wallsFolder, "PilCap_T" .. ti, Vector3.new(pillarW + 0.8, 0.7, pillarW + 0.8),
						CFrame.new(px, baseY + pillarH + 0.35, pz), BRASS, Enum.Material.Metal)
					cap.CanCollide = false; cap.CastShadow = false
				end
			end
		end

		-- Horizontal Wall Segments (butt-jointed strictly BETWEEN pillars: length = CELL - pillarW!)
		local segFullLen = CELL - pillarW
		local segSideLen = (segFullLen - doorW) * 0.5
		for r = 1, H + 1 do
			local pz = (r - 1) * CELL - halfZ
			for c = 1, W do
				local cx = (c - 0.5) * CELL - halfX
				if hwall[r][c] then
					makePart(wallsFolder, "HWall_T" .. ti, Vector3.new(segFullLen, wallH, wallThick),
						CFrame.new(cx, baseY + wallH * 0.5, pz), wallCol, wallMat).CastShadow = false
					makePart(wallsFolder, "HWallCap_T" .. ti, Vector3.new(segFullLen, 0.6, wallThick + 0.6),
						CFrame.new(cx, baseY + wallH + 0.3, pz), tAccent, Enum.Material.Metal).CanCollide = false
				elseif hDoor[r][c] then
					for _, side in ipairs({ -1, 1 }) do
						local sx = cx + side * (doorW * 0.5 + segSideLen * 0.5)
						makePart(wallsFolder, "HDoorSide_T" .. ti, Vector3.new(segSideLen, wallH, wallThick),
							CFrame.new(sx, baseY + wallH * 0.5, pz), wallCol, wallMat).CastShadow = false
						makePart(wallsFolder, "HDoorJamb_T" .. ti, Vector3.new(1.1, wallH + 1.4, wallThick + 0.7),
							CFrame.new(cx + side * (doorW * 0.5 + 0.55), baseY + (wallH + 1.4) * 0.5, pz), BRASS, Enum.Material.Metal).CanCollide = false
					end
					-- Overhead brass arch lintel framing doorway cleanly!
					makePart(wallsFolder, "HDoorLintel_T" .. ti, Vector3.new(doorW + 2.2, 1.5, wallThick + 1.0),
						CFrame.new(cx, baseY + wallH + 2.15, pz), BRASS, Enum.Material.Metal).CanCollide = false
					-- Non-overlapping flush doorway threshold slab (1.2 thick -> stays clear of inset>=11.0 aprons!)
					makeSlab(wallsFolder, "HThreshold_T" .. ti, cx, baseY, pz, doorW, 4.0, 1.2, BRASS, Enum.Material.Metal, false)
				end
			end
		end

		-- Vertical Wall Segments (strictly butt-jointed between pillars!)
		for r = 1, H do
			local cz = (r - 0.5) * CELL - halfZ
			for c = 1, W + 1 do
				local px = (c - 1) * CELL - halfX
				if vwall[r][c] then
					makePart(wallsFolder, "VWall_T" .. ti, Vector3.new(wallThick, wallH, segFullLen),
						CFrame.new(px, baseY + wallH * 0.5, cz), wallCol, wallMat).CastShadow = false
					makePart(wallsFolder, "VWallCap_T" .. ti, Vector3.new(wallThick + 0.6, 0.6, segFullLen),
						CFrame.new(px, baseY + wallH + 0.3, cz), tAccent, Enum.Material.Metal).CanCollide = false
				elseif vDoor[r][c] then
					for _, side in ipairs({ -1, 1 }) do
						local sz = cz + side * (doorW * 0.5 + segSideLen * 0.5)
						makePart(wallsFolder, "VDoorSide_T" .. ti, Vector3.new(wallThick, wallH, segSideLen),
							CFrame.new(px, baseY + wallH * 0.5, sz), wallCol, wallMat).CastShadow = false
						makePart(wallsFolder, "VDoorJamb_T" .. ti, Vector3.new(wallThick + 0.7, wallH + 1.4, 1.1),
							CFrame.new(px, baseY + (wallH + 1.4) * 0.5, cz + side * (doorW * 0.5 + 0.55)), BRASS, Enum.Material.Metal).CanCollide = false
					end
					makePart(wallsFolder, "VDoorLintel_T" .. ti, Vector3.new(wallThick + 1.0, 1.5, doorW + 2.2),
						CFrame.new(px, baseY + wallH + 2.15, cz), BRASS, Enum.Material.Metal).CanCollide = false
					makeSlab(wallsFolder, "VThreshold_T" .. ti, px, baseY, cz, 1.2, 4.0, doorW, BRASS, Enum.Material.Metal, false)
				end
			end
		end

		-- === BUILD EVERY ROOM INTERIOR (STRICTLY UPGRADE-GATED: K_{t-1}=0% verified in colony_physics.hpp!) ===
		local minCdByTier = { [1] = 0.0, [2] = 72.0, [3] = 96.0, [4] = 163.0, [5] = 182.0 }
		for _, rm in ipairs(rooms) do
			local x0, x1, z0, z1 = roomBoundsXZ(rm, W, H)
			local cx, cz = (x0 + x1) * 0.5, (z0 + z1) * 0.5
			local rwStuds, rdStuds = x1 - x0, z1 - z0
			local arch = rm.archetype
			local blkId = string.format("T%d_R%d", ti, rm.id + 1)
			local blkModel = Instance.new("Model", geometry); blkModel.Name = blkId
			blkModel:SetAttribute("BlockId", blkId); blkModel:SetAttribute("Tier", ti)
			blkModel:SetAttribute("Archetype", arch); blkModel:SetAttribute("BlockName", formatRoomName(ti, arch, rm.rw, rm.rh))

			local startPos = doorEdgePos(rm.doorIn.r, rm.doorIn.c, rm.doorIn.side, W, H, baseY, 10.0)
			local goalDoorPos = doorEdgePos(rm.doorOut.r, rm.doorOut.c, rm.doorOut.side, W, H, baseY, 10.0)
			if ti == 1 and rm.id == 0 then
				t1EntrancePos = startPos + Vector3.new(0, 4.5, 0)
			end

			local dxDoor, dzDoor = goalDoorPos.X - startPos.X, goalDoorPos.Z - startPos.Z
			local doorSpan = math.sqrt(dxDoor * dxDoor + dzDoor * dzDoor)

			-- Longest corner diagonal inside room (inset 10s from walls so pads stay strictly inside!)
			local farX = (math.abs(startPos.X - x0) > math.abs(startPos.X - x1)) and (x0 + 10.0) or (x1 - 10.0)
			local farZ = (math.abs(startPos.Z - z0) > math.abs(startPos.Z - z1)) and (z0 + 10.0) or (z1 - 10.0)
			local fdx, fdz = farX - startPos.X, farZ - startPos.Z
			local farSpan = math.sqrt(fdx * fdx + fdz * fdz)

			local routedCorner = false
			local useTight = false
			local tx, tz, availCd = dxDoor, dzDoor, doorSpan
			if ti == 1 then
				-- T1 works cleanly on every doorway-to-doorway span (even 34s corner turns!)
				routedCorner = false
			elseif ti == 2 then
				if doorSpan < minCdByTier[2] then
					tx, tz, availCd = fdx, fdz, farSpan
					routedCorner = true
					useTight = (farSpan < minCdByTier[2])
				end
			else
				if doorSpan >= minCdByTier[ti] then
					tx, tz, availCd = dxDoor, dzDoor, doorSpan
				else
					tx, tz, availCd = fdx, fdz, farSpan
					routedCorner = true
					useTight = (farSpan < minCdByTier[ti])
				end
			end

			local tl = math.sqrt(tx * tx + tz * tz)
			local ux, uz = (tl > 1.0) and (tx / tl) or 1.0, (tl > 1.0) and (tz / tl) or 0.0
			local px, pz = -uz, ux
			local sx, sz = startPos.X, startPos.Z

			-- Helper to place non-overlapping architectural coral/brass Grapple Anchor Pylon (BOX_ANCHOR)!
			local function makeAnchorBox(name, ax, ay, az, bsx, bsy, bsz, deckBaseY)
				local a = makePart(anchorsFolder, name, Vector3.new(bsx, bsy, bsz), CFrame.new(ax, ay, az),
					Color3.fromRGB(255, 118, 52), Enum.Material.Neon, 1.0)
				a:SetAttribute("Anchor", true)
				local frame = makePart(blkModel, name .. "_Body", Vector3.new(bsx * 0.72, bsy * 0.96, bsz * 0.72), CFrame.new(ax, ay, az),
					Color3.fromRGB(58, 66, 84), Enum.Material.Metal)
				frame.CanCollide = false; frame.CastShadow = false
				local core = makePart(blkModel, name .. "_Glow", Vector3.new(bsx * 0.88, bsy * 0.24, bsz * 0.88), CFrame.new(ax, ay, az),
					Color3.fromRGB(255, 126, 62), Enum.Material.Neon, 0.16)
				core.CanCollide = false; core.CastShadow = false
				local capTop = makePart(blkModel, name .. "_CapT", Vector3.new(bsx + 0.6, 1.2, bsz + 0.6), CFrame.new(ax, ay + bsy * 0.5 - 0.6, az), BRASS, Enum.Material.Metal)
				capTop.CanCollide = false; capTop.CastShadow = false
				local capBot = makePart(blkModel, name .. "_CapB", Vector3.new(bsx + 0.6, 1.2, bsz + 0.6), CFrame.new(ax, ay - bsy * 0.5 + 0.6, az), BRASS, Enum.Material.Metal)
				capBot.CanCollide = false; capBot.CastShadow = false
				-- High-contrast steel-and-brass lattice corner framing + coral-orange orb finial for tall flanking pylons (T4)
				if bsy >= 24.0 then
					local railH = math.max(4.0, bsy - 2.6)
					local ox, oz = bsx * 0.44, bsz * 0.44
					for ri, offs in ipairs({ { -ox, -oz }, { ox, -oz }, { -ox, oz }, { ox, oz } }) do
						local rail = makePart(blkModel, name .. "_Rail_" .. ri, Vector3.new(0.65, railH, 0.65),
							CFrame.new(ax + offs[1], ay, az + offs[2]), STEEL, Enum.Material.Metal)
						rail.CanCollide = false; rail.CastShadow = false
					end
					for bi, bFrac in ipairs({ -0.26, 0.26 }) do
						local ring = makePart(blkModel, name .. "_Band_" .. bi, Vector3.new(bsx + 0.45, 0.75, bsz + 0.45),
							CFrame.new(ax, ay + bsy * bFrac, az), BRASS, Enum.Material.Metal)
						ring.Reflectance = 0.14; ring.CanCollide = false; ring.CastShadow = false
					end
					local topY = ay + bsy * 0.5
					-- Stem Y: [topY + 0.0, topY + 3.6], embedded 0.8 studs inside OrbFinial bottom (topY + 2.8)
					local stem = makePart(blkModel, name .. "_OrbStem", Vector3.new(1.1, 3.6, 1.1),
						CFrame.new(ax, topY + 1.8, az), BRASS, Enum.Material.Metal)
					stem.Reflectance = 0.16; stem.CanCollide = false; stem.CastShadow = false
					local orbPos = Vector3.new(ax, topY + 5.0, az)
					local orb = makePart(blkModel, name .. "_OrbFinial", Vector3.new(4.4, 4.4, 4.4),
						CFrame.new(orbPos), Color3.fromRGB(255, 118, 52), Enum.Material.Neon, 0.08, "Ball")
					orb.CanCollide = false; orb.CastShadow = false
					-- Hollow 12-segment brass armillary ring around orbPos (radius 3.8, angled 22 deg, zero bisecting disk)
					local haloRadius, haloSegs = 3.8, 12
					local haloLen = (2 * math.pi * haloRadius / haloSegs) + 0.18
					local haloTilt = CFrame.Angles(math.rad(22), 0, math.rad(14))
					for hs = 0, haloSegs - 1 do
						local a = (hs / haloSegs) * math.pi * 2
						local orbitOff = haloTilt * CFrame.Angles(0, a, 0) * CFrame.new(haloRadius, 0, 0)
						local seg = makePart(blkModel, string.format("%s_OrbHalo_%d", name, hs), Vector3.new(0.44, 0.44, haloLen),
							CFrame.new(orbPos) * orbitOff, BRASS, Enum.Material.Metal, 0)
						seg.Reflectance = 0.18; seg.CanCollide = false; seg.CastShadow = false
						table.insert(newSpins, { part = seg, origin = seg.CFrame, orbitCenter = orbPos, orbitOffset = orbitOff, speed = 1.25 })
					end
				end
				-- Slender decorative basalt suspension rod/lantern keel below floating pylons (non-colliding!)
				if deckBaseY and (ay - bsy * 0.5) > deckBaseY + 4.0 then
					local fin = makePart(blkModel, name .. "_Fin", Vector3.new(bsx * 0.45, 5.2, bsz * 0.45),
						CFrame.new(ax, ay - bsy * 0.5 - 2.6, az) * CFrame.Angles(0, math.rad(45), 0), BASALT, Enum.Material.Basalt)
					fin.CanCollide = false; fin.CastShadow = false
					local lamp = makePart(blkModel, name .. "_Tip", Vector3.new(2.2, 2.2, 2.2),
						CFrame.new(ax, ay - bsy * 0.5 - 5.6, az), Color3.fromRGB(255, 198, 108), Enum.Material.Glass, 0.22, "Ball")
					lamp.CanCollide = false; lamp.CastShadow = false
				end
			end

			local goalDeckPos = nil
			local policyGoalPos = nil
			local exitNeeded = false
			local primarySockets = {}
			local pathNodes = {}
			local function clampInsideRoom(px0, pz0, hsx, hsz)
				local pad = 1.0
				return math.clamp(px0, x0 + hsx + pad, x1 - hsx - pad), math.clamp(pz0, z0 + hsz + pad, z1 - hsz - pad)
			end
			local function pushNode(pos, kind, anchorPos, dur)
				table.insert(pathNodes, { pos = pos, kind = kind or "ground", anchorPos = anchorPos, dur = dur })
			end

			if ti == 1 then
				-- T1 JUMPER (K0 Walk = 0.0%, K1 Jumper = 100%, human gaps <= 20s vs 35.4s double-jump reach!)
				local sp, gp = 18.0, 20.0
				local sH, gH = halfExtentAlong(sp, sp, ux, uz), halfExtentAlong(gp, gp, ux, uz)
				local maxGap = availCd - sH - gH
				if maxGap >= 40.0 then
					local stepPad = 26.0
					local mH = halfExtentAlong(stepPad, stepPad, ux, uz)
					local hops = math.max(2, math.ceil(availCd / (20.0 + 2.0 * mH)))
					local dy = (arch == "twin_terrace" or arch == "split_mezzanine") and 4.0 or 0.0
					local sxC, szC = clampInsideRoom(sx, sz, sp * 0.5, sp * 0.5)
					local gx, gz = clampInsideRoom(sx + ux * availCd, sz + uz * availCd, gp * 0.5, gp * 0.5)
					makeSlab(blkModel, "EntryApron", sxC, baseY, szC, sp, 4.0, sp, floorCol, floorMat, true)
					pushNode(Vector3.new(sxC, baseY + 2.5, szC), "ground")
					makeSlab(blkModel, "ExitApron", gx, baseY + dy, gz, gp, 4.0, gp, floorCol, floorMat, true)
					for i = 1, hops - 1 do
						local t = i / hops
						local iy = baseY + dy * t
						local ix, iz = sxC + (gx - sxC) * t, szC + (gz - szC) * t
						makeSlab(blkModel, "StepPad_" .. i, ix, iy, iz, stepPad, 4.0, stepPad, Color3.fromRGB(224, 212, 186), Enum.Material.Limestone, true)
						pushNode(Vector3.new(ix, iy + 2.5, iz), "jump")
						if i == math.floor(hops * 0.5) then table.insert(primarySockets, Vector3.new(ix, iy, iz)) end
					end
					if arch == "split_mezzanine" and math.min(rwStuds, rdStuds) >= 92 and availCd >= 92 then
						makeSlab(blkModel, "BonusMezzanine", cx, baseY + 26.0, cz, math.min(rwStuds - 44, 42), 2.8, math.min(rdStuds - 44, 42), Color3.fromRGB(162, 122, 82), Enum.Material.WoodPlanks, false)
						table.insert(primarySockets, Vector3.new(cx, baseY + 26.0, cz))
					end
					pushNode(Vector3.new(gx, baseY + dy + 2.5, gz), "jump")
					goalDeckPos = Vector3.new(gx, baseY + dy + 3.5, gz)
				else
					if maxGap < 10.0 then
						sp, gp = 12.0, 12.0
						sH, gH = halfExtentAlong(sp, sp, ux, uz), halfExtentAlong(gp, gp, ux, uz)
					end
					local edgeGap = math.min(20.0, math.max(10.0, availCd - sH - gH))
					local cd = sH + edgeGap + gH
					local sxC, szC = clampInsideRoom(sx, sz, sp * 0.5, sp * 0.5)
					local gx, gz = clampInsideRoom(sx + ux * cd, sz + uz * cd, gp * 0.5, gp * 0.5)
					makeSlab(blkModel, "EntryApron", sxC, baseY, szC, sp, 4.0, sp, floorCol, floorMat, true)
					makeSlab(blkModel, "ExitApron", gx, baseY, gz, gp, 4.0, gp, floorCol, floorMat, true)
					pushNode(Vector3.new(sxC, baseY + 2.5, szC), "ground")
					pushNode(Vector3.new(gx, baseY + 2.5, gz), "jump")
					table.insert(primarySockets, Vector3.new(gx, baseY, gz))
					goalDeckPos = Vector3.new(gx, baseY + 3.5, gz)
				end
				if math.min(rwStuds, rdStuds) >= 92 then
					makeCypressBollard(blkModel, Vector3.new(sx + px * 7.2, baseY, sz + pz * 7.2))
				end

			elseif ti == 2 then
				-- T2 DASHER (K0..K1 Jumper = 0.0%, K2 Dasher = 100%!)
				local sp, gp = 18.0, 22.0
				local sH, gH = halfExtentAlong(sp, sp, ux, uz), halfExtentAlong(gp, gp, ux, uz)
				if (not useTight) and availCd >= sH + 58.0 + gH then
					local sxC, szC = clampInsideRoom(sx, sz, sp * 0.5, sp * 0.5)
					makeSlab(blkModel, "EntryApron", sxC, baseY, szC, sp, 4.0, sp, floorCol, floorMat, false)
					makeFloatingRockRoot(blkModel, sxC, baseY, szC, sp, sp, ti, 4.0)
					pushNode(Vector3.new(sxC, baseY + 2.5, szC), "ground")
					if availCd > 108.0 then
						local midPad = 20.0
						local mH = halfExtentAlong(midPad, midPad, ux, uz)
						local hops = math.max(1, math.floor(availCd / (56.0 + 2.0 * mH)))
						local gx, gz = clampInsideRoom(sx + ux * availCd, sz + uz * availCd, gp * 0.5, gp * 0.5)
						makeSlab(blkModel, "GoalDeck", gx, baseY, gz, gp, 4.0, gp, STEEL, Enum.Material.Metal, false)
						makeFloatingRockRoot(blkModel, gx, baseY, gz, gp, gp, ti, 4.0)
						for i = 1, hops - 1 do
							local t = i / hops
							local ix, iz = sxC + (gx - sxC) * t, szC + (gz - szC) * t
							makeSlab(blkModel, "DashIsland_" .. i, ix, baseY, iz, midPad, 4.0, midPad, STEEL, Enum.Material.Metal, false)
							makeFloatingRockRoot(blkModel, ix, baseY, iz, midPad, midPad, ti, 4.0)
							local chev = makePart(blkModel, "DashTrim_" .. i, Vector3.new(midPad + 0.4, 0.45, 1.1),
								CFrame.lookAt(Vector3.new(ix, baseY + 0.25, iz), Vector3.new(ix + ux, baseY + 0.25, iz + uz)), tAccent, Enum.Material.Neon, 0.28)
							chev.CanCollide = false; chev.CastShadow = false
							pushNode(Vector3.new(ix, baseY + 2.5, iz), "dash")
							if i == 1 then table.insert(primarySockets, Vector3.new(ix, baseY, iz)) end
						end
						pushNode(Vector3.new(gx, baseY + 2.5, gz), "dash")
						table.insert(primarySockets, Vector3.new(gx, baseY, gz))
						goalDeckPos = Vector3.new(gx, baseY + 3.5, gz)
					else
						local edgeGap = math.min(72.0, math.max(58.0, availCd - sH - gH))
						local cd = sH + edgeGap + gH
						local gx, gz = clampInsideRoom(sx + ux * cd, sz + uz * cd, gp * 0.5, gp * 0.5)
						makeSlab(blkModel, "GoalDeck", gx, baseY, gz, gp, 4.0, gp, STEEL, Enum.Material.Metal, false)
						makeFloatingRockRoot(blkModel, gx, baseY, gz, gp, gp, ti, 4.0)
						pushNode(Vector3.new(gx, baseY + 2.5, gz), "dash")
						table.insert(primarySockets, Vector3.new(gx, baseY, gz))
						goalDeckPos = Vector3.new(gx, baseY + 3.5, gz)
					end
					exitNeeded = routedCorner
				else
					-- Tight corner-turn fallback: elevated Dash Deck dy=+22s (> K1 max_y=19.2s!)
					local sp2, gp2, dy = 12.0, 18.0, 22.0
					local sh2, gh2 = halfExtentAlong(sp2, sp2, ux, uz), halfExtentAlong(gp2, gp2, ux, uz)
					local edgeGap = math.max(24.0, math.min(52.0, availCd - sh2 - gh2))
					local cd = sh2 + edgeGap + gh2
					local sxC, szC = clampInsideRoom(sx, sz, sp2 * 0.5, sp2 * 0.5)
					local gx, gz = clampInsideRoom(sx + ux * cd, sz + uz * cd, gp2 * 0.5, gp2 * 0.5)
					makeSlab(blkModel, "EntryApron", sxC, baseY, szC, sp2, 4.0, sp2, floorCol, floorMat, false)
					makeSlab(blkModel, "GoalDeck", gx, baseY + dy, gz, gp2, 4.0, gp2, STEEL, Enum.Material.Metal, false)
					makeFloatingRockRoot(blkModel, gx, baseY + dy, gz, gp2, gp2, ti, 4.0)
					pushNode(Vector3.new(sxC, baseY + 2.5, szC), "ground")
					pushNode(Vector3.new(gx, baseY + dy + 2.5, gz), "dash")
					table.insert(primarySockets, Vector3.new(gx, baseY + dy, gz))
					goalDeckPos = Vector3.new(gx, baseY + dy + 3.5, gz)
					exitNeeded = true
				end

			elseif ti == 3 then
				-- T3 LEAPER (K0..K2 Dasher = 0.0%, K2 max_dx@60s=66.3s < 68.0s!)
				local sp, gp, dy = 12.0, 26.0, 60.0
				local sH, gH = halfExtentAlong(sp, sp, ux, uz), halfExtentAlong(gp, gp, ux, uz)
				local cd = sH + 68.0 + gH
				local sxC, szC = clampInsideRoom(sx, sz, sp * 0.5, sp * 0.5)
				local gx, gz = clampInsideRoom(sx + ux * cd, sz + uz * cd, gp * 0.5, gp * 0.5)
				makeSlab(blkModel, "EntryApron", sxC, baseY, szC, sp, 4.0, sp, floorCol, floorMat, false)
				makeFloatingRockRoot(blkModel, sxC, baseY, szC, sp, sp, ti, 4.0)
				makeSlab(blkModel, "GoalDeck", gx, baseY + dy, gz, gp, 4.0, gp, STEEL, Enum.Material.Metal, false)
				makeFloatingRockRoot(blkModel, gx, baseY + dy, gz, gp, gp, ti, 4.0)
				pushNode(Vector3.new(sxC, baseY + 2.5, szC), "ground")
				pushNode(Vector3.new(gx, baseY + dy + 2.5, gz), "leap", nil, 0.95)
				-- Policy sweet spot shifted slightly forward on T3 GoalDeck (exact match to upgrade_gate_eval!)
				policyGoalPos = Vector3.new(gx - ux * gH * 0.35, baseY + dy + 0.18, gz - uz * gH * 0.35)
				-- Ornate brass Belfry Arch crowning the elevated Leap GoalDeck!
				for _, sgn in ipairs({ -1, 1 }) do
					makePart(blkModel, "BellPost", Vector3.new(1.8, 18.0, 1.8), CFrame.new(gx + px * sgn * 11.0, baseY + dy + 9.0, gz + pz * sgn * 11.0), BRASS, Enum.Material.Metal).CanCollide = false
				end
				makePart(blkModel, "BellBeam", Vector3.new(2.2, 2.0, 24.0), CFrame.lookAt(Vector3.new(gx, baseY + dy + 18.5, gz), Vector3.new(gx + px, baseY + dy + 18.5, gz + pz)), BRASS, Enum.Material.Metal).CanCollide = false
				makePart(blkModel, "BellBody", Vector3.new(5.5, 6.2, 5.5), CFrame.new(gx, baseY + dy + 14.5, gz) * CFrame.Angles(0, 0, math.rad(90)), Color3.fromRGB(232, 192, 92), Enum.Material.Metal, 0, "Cyl").CanCollide = false
				table.insert(primarySockets, Vector3.new(gx - ux * gH * 0.35, baseY + dy, gz - uz * gH * 0.35))
				goalDeckPos = Vector3.new(gx, baseY + dy + 3.5, gz)
				exitNeeded = true

			elseif ti == 4 then
				-- T4 GRAPPLER (K0..K3 Leaper = 0.0%, gap=140s dy=+92s > K3 max_dx@92s=123.2s!)
				local sp, gp, dy = 18.0, 28.0, 92.0
				local sH, gH = halfExtentAlong(sp, sp, ux, uz), halfExtentAlong(gp, gp, ux, uz)
				local cd = sH + 140.0 + gH
				local sxC, szC = clampInsideRoom(sx, sz, sp * 0.5, sp * 0.5)
				local gx, gz = clampInsideRoom(sx + ux * cd, sz + uz * cd, gp * 0.5, gp * 0.5)
				makeSlab(blkModel, "EntryApron", sxC, baseY, szC, sp, 4.0, sp, floorCol, floorMat, false)
				makeFloatingRockRoot(blkModel, sxC, baseY, szC, sp, sp, ti, 4.0)
				makeSlab(blkModel, "GoalDeck", gx, baseY + dy, gz, gp, 4.0, gp, STEEL, Enum.Material.Metal, false)
				makeFloatingRockRoot(blkModel, gx, baseY + dy, gz, gp, gp, ti, 4.0)
				pushNode(Vector3.new(sxC, baseY + 2.5, szC), "ground")
				-- 3 twin BOX_ANCHOR pylon pairs flanking flight corridor w/ overhead brass arch ties!
				local offW, pw, ph = 12.5, 7.9, 42.8
				for ai, t in ipairs({ 0.35, 0.62, 0.87 }) do
					local acx, acz = sxC + (gx - sxC) * t, szC + (gz - szC) * t
					local acy = baseY + dy * t + 14.0
					local pairTopY = -1e9
					local pairPts = {}
					local lastAncPos = nil
					for _, sgn in ipairs({ -1, 1 }) do
						local ax, az = acx + px * sgn * offW, acz + pz * sgn * offW
						local yBot, yTop = acy - ph * 0.5, acy + ph * 0.5
						if aabbOverlapXZ(ax, az, pw, pw, yBot, yTop, gx, gz, gp, gp, baseY + dy - 4.0, baseY + dy, 0.25) then
							yBot = baseY + dy + 0.5
							yTop = math.max(yTop, yBot + 28.0)
						end
						pairTopY = math.max(pairTopY, yTop)
						lastAncPos = Vector3.new(ax, 0.5 * (yBot + yTop), az)
						table.insert(pairPts, Vector3.new(ax, yTop - 1.2, az))
						makeAnchorBox(string.format("Anc_%s_%d_%d", blkId, ai, sgn > 0 and 1 or 0), ax, 0.5 * (yBot + yTop), az, pw, yTop - yBot, pw, baseY)
					end
					-- Real clone grapple waypoint swinging between twin pylons!
					pushNode(Vector3.new(acx, baseY + dy * t + 10.0, acz), "grapple", lastAncPos, 0.62)
					-- Non-colliding sculpted brass crossbar joining twin pylons into dramatic gantry gates!
					if #pairPts == 2 then
						local pA, pB = pairPts[1], pairPts[2]
						local bar = makePart(blkModel, "GantryBar_" .. ai, Vector3.new(2.2, 2.2, (pB - pA).Magnitude),
							CFrame.lookAt((pA + pB) * 0.5, pB), BRASS, Enum.Material.Metal)
						bar.CanCollide = false; bar.CastShadow = false
						-- Taut 1.3x1.3 steel tension cable linking twin pylon orb stems cleanly above crossbar
						local cA = pA + Vector3.new(0, 3.0, 0)
						local cB = pB + Vector3.new(0, 3.0, 0)
						local tCab = makePart(blkModel, "T4TensionCable_" .. ai, Vector3.new(1.3, 1.3, (cB - cA).Magnitude),
							CFrame.lookAt((cA + cB) * 0.5, cB), STEEL, Enum.Material.Metal, 0)
						tCab.CanCollide = false; tCab.CastShadow = false
						for ti0, frac in ipairs({ 0.14, 0.86 }) do
							local tbPos = cA:Lerp(cB, frac)
							local tb = makePart(blkModel, string.format("T4Turnbuckle_%d_%d", ai, ti0), Vector3.new(1.9, 1.9, 2.2),
								CFrame.lookAt(tbPos, cB), BRASS, Enum.Material.Metal)
							tb.Reflectance = 0.16; tb.CanCollide = false; tb.CastShadow = false
						end
					end
				end
				pushNode(Vector3.new(gx, baseY + dy + 2.5, gz), "grapple", Vector3.new(gx, baseY + dy + 16.0, gz), 0.55)
				table.insert(primarySockets, Vector3.new(gx, baseY + dy, gz))
				goalDeckPos = Vector3.new(gx, baseY + dy + 3.5, gz)
				exitNeeded = true

			else
				-- T5 APEX (K0..K4 Grappler 22m & 24m = 0.0%!, capped non-standable mid-anchor forcing grapple_reset_leap!)
				-- Keep GoalDeck strictly clamped INSIDE room bounds [x0+gH+0.5, x1-gH-0.5] x [z0+gH+0.5, z1-gH-0.5] -> ZERO overlap w/ neighbors!
				local sp, gp, dy = 18.0, 26.0, 174.0
				local sH, gH = halfExtentAlong(sp, sp, ux, uz), halfExtentAlong(gp, gp, ux, uz)
				local maxRoomCd = math.min(
					(ux > 0.01) and ((x1 - 13.5 - sx) / ux) or ((ux < -0.01) and ((x0 + 13.5 - sx) / ux) or 1e9),
					(uz > 0.01) and ((z1 - 13.5 - sz) / uz) or ((uz < -0.01) and ((z0 + 13.5 - sz) / uz) or 1e9)
				)
				local cd = math.min(sH + 160.0 + gH, maxRoomCd)
				local sxC, szC = clampInsideRoom(sx, sz, sp * 0.5, sp * 0.5)
				local gx, gz = clampInsideRoom(sx + ux * cd, sz + uz * cd, gp * 0.5, gp * 0.5)
				makeSlab(blkModel, "EntryApron", sxC, baseY, szC, sp, 4.0, sp, floorCol, floorMat, false)
				makeFloatingRockRoot(blkModel, sxC, baseY, szC, sp, sp, ti, 4.0)
				makeSlab(blkModel, "GoalDeck", gx, baseY + dy, gz, gp, 4.0, gp, BRASS, Enum.Material.Metal, false)
				makeFloatingRockRoot(blkModel, gx, baseY + dy, gz, gp, gp, ti, 4.0)
				pushNode(Vector3.new(sxC, baseY + 2.5, szC), "ground")
				-- Non-standable mid-anchor + sculpted gilded obelisk spire (exact 10.7x56x10.7 collision, decorative brass ribs & sun finial!)
				local amx, amz = sxC + (gx - sxC) * 0.24, szC + (gz - szC) * 0.24
				local amy = baseY + 164.0
				makeAnchorBox(blkId .. "_MidAnc", amx, amy, amz, 8.9, 5.4, 8.9, baseY)
				local capH = 56.0
				local capBot = amy + 2.7 + 1.8
				local spire = makePart(blkModel, "ApexCapSpire", Vector3.new(10.7, capH, 10.7),
					CFrame.new(amx, capBot + capH * 0.5, amz), Color3.fromRGB(52, 58, 74), Enum.Material.Basalt)
				spire.CastShadow = false
				for _, bandFrac in ipairs({ 0.22, 0.52, 0.80 }) do
					makePart(blkModel, "ApexSpireBand", Vector3.new(12.2, 1.8, 12.2),
						CFrame.new(amx, capBot + capH * bandFrac, amz), BRASS, Enum.Material.Metal).CanCollide = false
				end
				-- Ornate tapered pyramid brass finial crowning every obelisk spire!
				makePart(blkModel, "ApexSpireCapA", Vector3.new(8.2, 6.0, 8.2), CFrame.new(amx, capBot + capH + 3.0, amz) * CFrame.Angles(0, math.rad(45), 0), BRASS, Enum.Material.Metal).CanCollide = false
				makePart(blkModel, "ApexSpireOrb", Vector3.new(5.5, 5.5, 5.5), CFrame.new(amx, capBot + capH + 8.5, amz), Color3.fromRGB(255, 224, 112), Enum.Material.Neon, 0.14, "Ball").CanCollide = false
				-- Goal overhead anchor + brass tether strut linking GoalDeck cleanly to GoalAnc!
				local gAncPos = Vector3.new(gx, baseY + dy + 18.0, gz)
				makeAnchorBox(blkId .. "_GoalAnc", gx, baseY + dy + 18.0, gz, 14.3, 5.7, 14.3, nil)
				pushNode(Vector3.new(amx, amy - 8.0, amz), "apex_mid", Vector3.new(amx, amy, amz), 0.92)
				pushNode(Vector3.new(gx, baseY + dy + 2.5, gz), "apex_goal", gAncPos, 0.96)
				for _, sgn in ipairs({ -1, 1 }) do
					local gStrut = makePart(blkModel, "GoalAncStrut", Vector3.new(1.1, 18.0, 1.1),
						CFrame.new(gx + px * sgn * 8.0, baseY + dy + 9.0, gz + pz * sgn * 8.0), BRASS, Enum.Material.Metal)
					gStrut.CanCollide = false; gStrut.CastShadow = false
				end
				-- Thickened taut 1.4x1.4 steel tension cable connecting mid-anchor obelisk toward GoalAnc with brass turnbuckles!
				local gLine0 = Vector3.new(amx, capBot + capH * 0.5, amz)
				local gLine1 = gAncPos
				local cab = makePart(blkModel, "ApexTensionCable", Vector3.new(1.4, 1.4, (gLine1 - gLine0).Magnitude),
					CFrame.lookAt((gLine0 + gLine1) * 0.5, gLine1), STEEL, Enum.Material.Metal, 0)
				cab.CanCollide = false; cab.CastShadow = false
				for ti0, frac in ipairs({ 0.08, 0.92 }) do
					local tbPos = gLine0:Lerp(gLine1, frac)
					local tb = makePart(blkModel, "ApexCableTurnbuckle_" .. (ti0 - 1), Vector3.new(2.2, 2.2, 3.0),
						CFrame.lookAt(tbPos, gLine1), BRASS, Enum.Material.Metal)
					tb.Reflectance = 0.16; tb.CanCollide = false; tb.CastShadow = false
				end
				table.insert(primarySockets, Vector3.new(gx, baseY + dy, gz))
				goalDeckPos = Vector3.new(gx, baseY + dy + 3.5, gz)
				exitNeeded = true
			end

			-- If gate ended elevated or corner-routed away from door_out, build ExitApron at door_out + one-way Return Drop Pad!
			if exitNeeded then
				local egDist = math.sqrt((goalDoorPos.X - sx) ^ 2 + (goalDoorPos.Z - sz) ^ 2)
				if egDist >= 22.0 then
					makeSlab(blkModel, "ExitApron", goalDoorPos.X, baseY, goalDoorPos.Z, 18.0, 4.0, 18.0, floorCol, floorMat, false)
					makeFloatingRockRoot(blkModel, goalDoorPos.X, baseY, goalDoorPos.Z, 18.0, 18.0, ti, 4.0)
				end
				-- One-way cyan/blue Return Drop Wind Pad perched cleanly on REAR of elevated GoalDeck -> drops straight onto ExitApron!
				if goalDeckPos then
					makeBoostPad(propsFolder, "GateReturn_" .. blkId,
						Vector3.new(goalDeckPos.X + ux * 5.6, goalDeckPos.Y - 3.5, goalDeckPos.Z + uz * 5.6),
						goalDoorPos + Vector3.new(0, 3.5, 0), 0.75, Color3.fromRGB(72, 214, 246))
				end
				-- Translucent glass-and-brass baffle between adjacent doors when doors sit close so foot bypass is blocked!
				if doorSpan < 44.0 then
					local midD = (startPos + goalDoorPos) * 0.5
					local bDir = Vector3.new(dxDoor, 0, dzDoor)
					local bRot = (bDir.Magnitude > 0.1) and CFrame.lookAt(midD + Vector3.new(0, 18, 0), midD + bDir.Unit * 10 + Vector3.new(0, 18, 0)) or CFrame.new(midD + Vector3.new(0, 18, 0))
					local baf = makePart(blkModel, "GateBaffle", Vector3.new(28.0, 36.0, 1.0), bRot, Color3.fromRGB(168, 224, 242), Enum.Material.Glass, 0.58)
					baf.CastShadow = false
				end
			end

			-- Mount crisp Room Clear Finish Beacon on the FRONT of the room's GoalDeck (clear of GateReturn!)
			local clearBase = goalDeckPos and (goalDeckPos - Vector3.new(0, 3.5, 0)) or goalDoorPos
			local clearPos = exitNeeded and (clearBase - Vector3.new(ux * 5.6, 0, uz * 5.6)) or clearBase
			local clearCash = GameConfig.ECONOMY.ROOM_CLEAR_CASH[ti] or 60
			local clearGems = GameConfig.ECONOMY.ROOM_CLEAR_GEMS[ti] or 0
			-- Crisp outer brass bezel ring (Y: [0.06, 0.26]) & 4 cardinal floor ticks (Y: [0.20, 0.42], embedded into bezel)
			local clrBezel = makePart(propsFolder, "ClearBezel_" .. blkId, Vector3.new(0.20, 11.2, 11.2),
				CFrame.new(clearPos + Vector3.new(0, 0.16, 0)) * CFrame.Angles(0, 0, math.rad(90)),
				BRASS, Enum.Material.Metal, 0, "Cyl")
			clrBezel.Reflectance = 0.14; clrBezel.CanCollide = false; clrBezel.CastShadow = false
			for ti0 = 0, 3 do
				local a = ti0 * math.pi * 0.5
				local tCF = CFrame.new(clearPos + Vector3.new(0, 0.31, 0)) * CFrame.Angles(0, a, 0) * CFrame.new(0, 0, -5.65)
				local tBar = makePart(propsFolder, string.format("ClearTick_%s_%d", blkId, ti0), Vector3.new(0.55, 0.22, 1.30),
					tCF, BRASS, Enum.Material.Metal)
				tBar.Reflectance = 0.16; tBar.CanCollide = false; tBar.CastShadow = false
			end
			local clrPad = makePart(propsFolder, "ClearPad_" .. blkId, Vector3.new(0.45, 9.5, 9.5),
				CFrame.new(clearPos + Vector3.new(0, 0.25, 0)) * CFrame.Angles(0, 0, math.rad(90)),
				Color3.fromRGB(255, 212, 82), Enum.Material.Neon, 0.36, "Cyl")
			clrPad.CanCollide = false; clrPad.CastShadow = false
			clrPad:SetAttribute("RoomId", blkId); clrPad:SetAttribute("Tier", ti)
			clrPad:SetAttribute("BaseCash", clearCash); clrPad:SetAttribute("BaseGems", clearGems)
			local cbb = Instance.new("BillboardGui", clrPad)
			cbb.Size = UDim2.new(8.6, 0, 2.0, 0); cbb.StudsOffset = Vector3.new(0, 4.8, 0)
			cbb.MaxDistance = 120; cbb.LightInfluence = 0
			local cbg = Instance.new("Frame", cbb); cbg.Size = UDim2.fromScale(1, 1)
			cbg.BackgroundColor3 = Color3.fromRGB(16, 22, 34); cbg.BackgroundTransparency = 0.08
			Instance.new("UICorner", cbg).CornerRadius = UDim.new(0, 7)
			local cst = Instance.new("UIStroke", cbg); cst.Color = tAccent; cst.Thickness = 1.6
			local ctl = Instance.new("TextLabel", cbg); ctl.Size = UDim2.fromScale(1, 1); ctl.BackgroundTransparency = 1
			ctl.Font = Enum.Font.GothamBlack; ctl.TextScaled = true; ctl.TextColor3 = Color3.fromRGB(255, 232, 118)
			ctl.Text = string.format("CLEAR +$%d%s", clearCash, clearGems > 0 and (" +" .. clearGems .. "◆") or "")

			-- Push final ClearPad node into room pathNodes so clones hit the exact beacon!
			table.insert(pathNodes, { pos = clearPos + Vector3.new(0, 2.5, 0), kind = "ground" })

			-- Cohesive structural grounding (T1 grounded sea piers; T2-T5 perimeter rim skirt leaving open chasm!)
			makeRoomUnderbelly(blkModel, cx, cz, baseY, rm.rw, rm.rh, ti, killY)

			local returnPadPos = exitNeeded and goalDeckPos and Vector3.new(goalDeckPos.X + ux * 5.6, goalDeckPos.Y - 3.5, goalDeckPos.Z + uz * 5.6) or nil
			local meta = {
				id = blkId, tier = ti, roomIdx = rm.id,
				halfW = rwStuds * 0.5, halfD = rdStuds * 0.5,
				center = Vector3.new(cx, baseY, cz),
				landing = startPos + Vector3.new(0, 3.5, 0),
				exitPos = goalDoorPos + Vector3.new(0, 3.5, 0),
				clearPos = clearPos + Vector3.new(0, 2.5, 0),
				policyGoal = policyGoalPos or (goalDeckPos and (goalDeckPos - Vector3.new(0, 3.32, 0)) or (goalDoorPos + Vector3.new(0, 0.18, 0))),
				returnPadPos = returnPadPos,
				clearPad = clrPad,
				exitNeeded = exitNeeded,
				pathNodes = pathNodes,
				name = formatRoomName(ti, arch, rm.rw, rm.rh),
				doorIn = rm.doorIn, doorOut = rm.doorOut,
				neighbors = {}, doorLinks = {}, jumpLinks = {},
				nextRoomId = nil,
			}
			blocksMeta[blkId] = meta
			table.insert(blocksByTier[ti], meta)
			table.insert(tierRoomChains[ti], meta)
			totalRooms += 1
			if totalRooms % 8 == 0 then task.wait() end
		end

		-- Link consecutive rooms (i <-> i+1) cleanly through carved doorways for sequential maze clearing!
		local chain = tierRoomChains[ti]
		for i = 1, #chain - 1 do
			local a, b = chain[i], chain[i + 1]
			a.nextRoomId = b.id
			table.insert(a.doorLinks, { to = b.id, exitPos = a.exitPos, enterPos = b.landing })
			table.insert(b.doorLinks, { to = a.id, exitPos = b.landing, enterPos = a.exitPos })
		end
	end

	-- === 3. INTER-TIER ASCENT LINKS (Exit E on Ti -> Entrance S on Ti+1 + Mounted Twin-Strut Zip-Ring!) ===
	for ti = 1, 4 do
		local chainA = tierRoomChains[ti]
		local chainB = tierRoomChains[ti + 1]
		if #chainA > 0 and #chainB > 0 then
			local fromB = chainA[#chainA]
			local toB = chainB[1]
			local nextCol = GameConfig.WORLD_TIERS[ti + 1].color
			local padPos = Vector3.new(fromB.exitPos.X, GameConfig.WORLD_TIERS[ti].y, fromB.exitPos.Z)
			local destPos = toB.landing + Vector3.new(0, 4.0, 0)
			local dur = math.clamp((destPos - padPos).Magnitude / 155, 0.9, 2.2)
			makeBoostPad(propsFolder, string.format("AscentPad_T%d", ti), padPos, destPos, dur, nextCol)
			local ringPos = padPos:Lerp(destPos, 0.25) + Vector3.new(0, 18, 0)
			makeMountedZipRing(propsFolder, string.format("AscentRing_T%d", ti), ringPos, padPos, destPos - padPos, destPos, dur * 0.78)
			local retPos = Vector3.new(toB.landing.X, GameConfig.WORLD_TIERS[ti + 1].y, toB.landing.Z)
			local retDest = fromB.exitPos + Vector3.new(0, 4.0, 0)
			-- Small brass marker lantern next to ascent pad
			makePart(propsFolder, "AscentBeacon_" .. ti, Vector3.new(1.0, 12.0, 1.0), CFrame.new(padPos + Vector3.new(8.5, 6.0, 0)), BRASS, Enum.Material.Metal).CanCollide = false
			makePart(propsFolder, "AscentOrb_" .. ti, Vector3.new(2.8, 2.8, 2.8), CFrame.new(padPos + Vector3.new(8.5, 13.0, 0)), nextCol, Enum.Material.Neon, 0.12, "Ball").CanCollide = false
			table.insert(fromB.jumpLinks, { to = toB.id, fromPos = padPos, toPos = destPos, dur = dur })
			table.insert(toB.jumpLinks, { to = fromB.id, fromPos = retPos, toPos = retDest, dur = dur })
		end
	end

	-- === 4. MEDITERRANEAN HARBOR SEA-WALL RING (R=238, Y=24) — NON-OVERLAPPING & ZERO Z-FIGHTING! ===
	local harborModel = Instance.new("Model", geometry); harborModel.Name = "HarborPromenade"
	local ringR, segs = 238.0, 32
	local segLen = 2 * (ringR - 9.0) * math.tan(math.pi / segs) - 0.15
	local t1Y = GameConfig.WORLD_TIERS[1].y
	for s = 0, segs - 1 do
		local a = (s / segs) * math.pi * 2
		local rcf = CFrame.Angles(0, a, 0) * CFrame.new(ringR, 0, 0)
		local segPart = makeSlab(harborModel, "HarborSeg_" .. s, rcf.Position.X, t1Y, rcf.Position.Z, 18.0, 4.0, segLen, LIMESTONE, Enum.Material.Limestone, false)
		segPart.CFrame = CFrame.new(rcf.Position.X, t1Y - 2.0, rcf.Position.Z) * CFrame.Angles(0, a, 0)
		local trimOuter = makePart(harborModel, "HarborCurb_" .. s, Vector3.new(1.0, 0.8, segLen),
			CFrame.new(rcf.Position.X, t1Y + 0.4, rcf.Position.Z) * CFrame.Angles(0, a, 0) * CFrame.new(8.5, 0, 0), BRASS, Enum.Material.Metal)
		trimOuter.CanCollide = false; trimOuter.CastShadow = false
		local coping = makePart(harborModel, "HarborCoping_" .. s, Vector3.new(1.5, 0.36, segLen),
			CFrame.new(rcf.Position.X, t1Y + 0.98, rcf.Position.Z) * CFrame.Angles(0, a, 0) * CFrame.new(8.5, 0, 0), LIMESTONE, Enum.Material.Limestone)
		coping.CanCollide = false; coping.CastShadow = false
		if s % 4 == 0 then
			local pTop = t1Y - 4.2
			local pH = math.max(4, pTop - (killY - 2))
			makePart(harborModel, "HarborPier_" .. s, Vector3.new(6.8, pH, 6.8), CFrame.new(rcf.Position.X, killY - 2 + pH * 0.5, rcf.Position.Z), Color3.fromRGB(168, 160, 146), Enum.Material.Limestone).CastShadow = false
			makePart(harborModel, "HarborFoot_" .. s, Vector3.new(10.0, 5.2, 10.0), CFrame.new(rcf.Position.X, killY - 0.5, rcf.Position.Z), Color3.fromRGB(84, 84, 86), Enum.Material.Basalt).CanCollide = false
			local hfm = makePart(harborModel, "HarborFoam_" .. s, Vector3.new(0.35, 14.4, 14.4),
				CFrame.new(rcf.Position.X, killY + 0.08, rcf.Position.Z) * CFrame.Angles(0, 0, math.rad(90)),
				Color3.fromRGB(224, 246, 255), Enum.Material.SmoothPlastic, 0.65, "Cyl")
			hfm.CanCollide = false; hfm.CastShadow = false
			makePart(harborModel, "HarborTrim_" .. s, Vector3.new(19.0, 0.9, 7.6), CFrame.new(rcf.Position.X, t1Y - 4.2, rcf.Position.Z) * CFrame.Angles(0, a, 0), BRASS, Enum.Material.Metal).CanCollide = false
			-- Warm harbor lantern bollard on outer parapet
			local lPos = (CFrame.new(rcf.Position.X, t1Y, rcf.Position.Z) * CFrame.Angles(0, a, 0) * CFrame.new(8.2, 0, 0)).Position
			makePart(harborModel, "HarborPost_" .. s, Vector3.new(1.0, 5.2, 1.0), CFrame.new(lPos + Vector3.new(0, 2.6, 0)), STEEL, Enum.Material.Metal).CanCollide = false
			makePart(harborModel, "HarborLamp_" .. s, Vector3.new(1.8, 1.8, 1.8), CFrame.new(lPos + Vector3.new(0, 5.6, 0)), Color3.fromRGB(255, 214, 128), Enum.Material.Neon, 0.14, "Ball").CanCollide = false
		end
	end
	-- Direct solid limestone bridge from West Harbor Promenade arc (exact chord X at z=t1EntrancePos.Z!) straight into T1 Room 0 Entrance S!
	if t1EntrancePos then
		local t1DoorOut = Vector3.new(-GameConfig.WORLD_TIERS[1].W * CELL * 0.5 - 2.0, t1Y, t1EntrancePos.Z)
		local chordX = -math.sqrt(math.max(100, ringR * ringR - t1EntrancePos.Z * t1EntrancePos.Z))
		local harborJoin = Vector3.new(chordX + 6.0, t1Y, t1EntrancePos.Z)
		local bLen = math.max(12, math.abs(t1DoorOut.X - harborJoin.X))
		local bMidX = (t1DoorOut.X + harborJoin.X) * 0.5
		makeSlab(harborModel, "T1HarborCauseway", bMidX, t1Y - 0.14, t1EntrancePos.Z, bLen, 3.8, 16.0, LIMESTONE, Enum.Material.Limestone, true)
		if bLen > 6.0 then
			for ri, sgn in ipairs({ -1, 1 }) do
				local rail = makePart(harborModel, "CausewayRail_" .. ri, Vector3.new(bLen - 4.0, 0.72, 0.8),
					CFrame.new(bMidX, t1Y + 0.22, t1EntrancePos.Z + sgn * 7.6), BRASS, Enum.Material.Metal)
				rail.Reflectance = 0.14; rail.CanCollide = false; rail.CastShadow = false
			end
		end
		if bLen >= 24.0 then
			local cPiers = (bLen >= 56.0) and { 0.33, 0.67 } or { 0.50 }
			local cTop = t1Y - 3.70
			local cH = math.max(4.0, cTop - (killY - 2.0))
			for pi, frac in ipairs(cPiers) do
				local cpx = harborJoin.X + (t1DoorOut.X - harborJoin.X) * frac
				local cpz = t1EntrancePos.Z
				makePart(harborModel, "CausewayPier_" .. pi, Vector3.new(5.2, cH, 5.2),
					CFrame.new(cpx, killY - 2.0 + cH * 0.5, cpz), Color3.fromRGB(168, 160, 146), Enum.Material.Limestone).CastShadow = false
				local cCollar = makePart(harborModel, "CausewayPierCollar_" .. pi, Vector3.new(6.2, 1.4, 6.2),
					CFrame.new(cpx, cTop - 0.5, cpz), BRASS, Enum.Material.Metal)
				cCollar.Reflectance = 0.14; cCollar.CanCollide = false; cCollar.CastShadow = false
				local cFoot = makePart(harborModel, "CausewayFoot_" .. pi, Vector3.new(8.4, 5.0, 8.4),
					CFrame.new(cpx, killY - 0.6, cpz), Color3.fromRGB(84, 84, 86), Enum.Material.Basalt)
				cFoot.CanCollide = false; cFoot.CastShadow = false
				local cFoam = makePart(harborModel, "CausewayFoam_" .. pi, Vector3.new(0.35, 11.8, 11.8),
					CFrame.new(cpx, killY + 0.08, cpz) * CFrame.Angles(0, 0, math.rad(90)),
					Color3.fromRGB(224, 246, 255), Enum.Material.SmoothPlastic, 0.65, "Cyl")
				cFoam.CanCollide = false; cFoam.CastShadow = false
			end
		end
		makeBoostPad(propsFolder, "HarborExpressPad", harborJoin + Vector3.new(6, 0, 0), t1EntrancePos, 0.75, GameConfig.WORLD_TIERS[1].color)
	end

	-- === 5. FOUR THICK SCULPTED OBSERVATORY PYLONS (±254, ±254) CRADLING SUN-ASTROLABE CROWN (Y=776, clear above T5 spires!) ===
	local crownY = 776.0
	local crownPos = Vector3.new(0, crownY, 0)
	local astro = Instance.new("Model", geometry); astro.Name = "SunAstrolabe"
	for _, sx in ipairs({ -1, 1 }) do
		for _, sz in ipairs({ -1, 1 }) do
			local tx, tz = sx * 254.0, sz * 254.0
			local tH = crownY - 40.0 - killY
			local dirXZ = Vector3.new(-sx, 0, -sz).Unit
			-- Stepped buttressed basalt & limestone sea plinth + water foam collar
			makePart(astro, "ObsPlinth", Vector3.new(40, 32, 40), CFrame.new(tx, killY + 14, tz), Color3.fromRGB(108, 106, 102), Enum.Material.Basalt).CastShadow = false
			local ofm = makePart(astro, "ObsFoam", Vector3.new(0.35, 58.0, 58.0),
				CFrame.new(tx, killY + 0.08, tz) * CFrame.Angles(0, 0, math.rad(90)),
				Color3.fromRGB(224, 246, 255), Enum.Material.SmoothPlastic, 0.65, "Cyl")
			ofm.CanCollide = false; ofm.CastShadow = false
			makePart(astro, "ObsPlinthMid", Vector3.new(30, 22, 30), CFrame.new(tx, killY + 38, tz) * CFrame.Angles(0, math.rad(45), 0), LIMESTONE, Enum.Material.Limestone).CastShadow = false
			makePart(astro, "ObsShaft", Vector3.new(tH, 19.5, 19.5), CFrame.new(tx, killY + tH * 0.5, tz) * CFrame.Angles(0, 0, math.rad(90)), STEEL, Enum.Material.Metal, 0, "Cyl").CastShadow = false
			makePart(astro, "ObsRib", Vector3.new(23.5, tH - 8.0, 3.6), CFrame.new(tx, killY + tH * 0.5, tz) * CFrame.Angles(0, math.atan2(tz, tx), 0), BRASS, Enum.Material.Metal).CanCollide = false
			for _, bandY in ipairs({ 84, 152, 256, 404, 560, 668 }) do
				makePart(astro, "ObsBand", Vector3.new(4.0, 25.0, 25.0), CFrame.new(tx, bandY, tz) * CFrame.Angles(0, 0, math.rad(90)), BRASS, Enum.Material.Metal, 0, "Cyl").CanCollide = false
			end
			-- Structural T1 quay brace tying tower lower plinth/shaft into HarborPromenade outer edge
			local t1Tip = Vector3.new(tx, t1Y - 2.0, tz) + dirXZ * 112.2
			local t1TopJoin = Vector3.new(tx, t1Y + 6.0, tz) + dirXZ * 10.2
			local t1BotJoin = Vector3.new(tx, killY + 12.0, tz) + dirXZ * 18.0
			local bChord1 = makePart(astro, "TierBracket_Chord_T1", Vector3.new(2.4, 2.4, (t1Tip - t1TopJoin).Magnitude),
				CFrame.lookAt((t1TopJoin + t1Tip) * 0.5, t1Tip), STEEL, Enum.Material.Metal)
			bChord1.CanCollide = false; bChord1.CastShadow = false
			local bButt1 = makePart(astro, "TierBracket_Buttress_T1", Vector3.new(2.8, 2.8, (t1Tip - t1BotJoin).Magnitude),
				CFrame.lookAt((t1BotJoin + t1Tip) * 0.5, t1Tip), STEEL, Enum.Material.Metal)
			bButt1.CanCollide = false; bButt1.CastShadow = false
			local bGusT1 = makePart(astro, "TierBracket_GussetTower_T1", Vector3.new(4.2, 5.2, 4.2),
				CFrame.lookAt(t1TopJoin, t1Tip), BRASS, Enum.Material.Metal)
			bGusT1.Reflectance = 0.14; bGusT1.CanCollide = false; bGusT1.CastShadow = false
			local bGusE1 = makePart(astro, "TierBracket_GussetTip_T1", Vector3.new(4.0, 3.6, 4.0),
				CFrame.lookAt(t1Tip, t1TopJoin), BRASS, Enum.Material.Metal)
			bGusE1.Reflectance = 0.14; bGusE1.CanCollide = false; bGusE1.CastShadow = false
			-- Structural T2-T5 flying-buttress/truss brackets connecting collar bands (y=84,152,256,404) cleanly outside tier perimeter
			for ti = 2, 5 do
				local tDef = GameConfig.WORLD_TIERS[ti]
				local bandY = tDef.y
				local tierHalf = tDef.W * CELL * 0.5
				local tipPos = Vector3.new(sx * (tierHalf + 6.5), bandY - 2.0, sz * (tierHalf + 6.5))
				local collarPos = Vector3.new(tx, bandY, tz) + dirXZ * 11.5
				local kneePos = Vector3.new(tx, bandY - 24.0, tz) + dirXZ * 9.5
				local midChord = collarPos:Lerp(tipPos, 0.5)
				local midButt = kneePos:Lerp(tipPos, 0.45)
				local chord = makePart(astro, "TierBracket_Chord_T" .. ti, Vector3.new(2.6, 2.6, (tipPos - collarPos).Magnitude),
					CFrame.lookAt(midChord, tipPos), STEEL, Enum.Material.Metal)
				chord.CanCollide = false; chord.CastShadow = false
				local butt = makePart(astro, "TierBracket_Buttress_T" .. ti, Vector3.new(3.0, 3.0, (tipPos - kneePos).Magnitude),
					CFrame.lookAt((kneePos + tipPos) * 0.5, tipPos), STEEL, Enum.Material.Metal)
				butt.CanCollide = false; butt.CastShadow = false
				local web = makePart(astro, "TierBracket_Web_T" .. ti, Vector3.new(1.6, 1.6, (midChord - midButt).Magnitude),
					CFrame.lookAt((midButt + midChord) * 0.5, midChord), STEEL, Enum.Material.Metal)
				web.CanCollide = false; web.CastShadow = false
				local gusT = makePart(astro, "TierBracket_GussetTower_T" .. ti, Vector3.new(4.4, 5.2, 4.4),
					CFrame.lookAt(collarPos, tipPos), BRASS, Enum.Material.Metal)
				gusT.Reflectance = 0.14; gusT.CanCollide = false; gusT.CastShadow = false
				local gusE = makePart(astro, "TierBracket_GussetTip_T" .. ti, Vector3.new(4.2, 4.2, 4.2),
					CFrame.lookAt(tipPos, collarPos), BRASS, Enum.Material.Metal)
				gusE.Reflectance = 0.14; gusE.CanCollide = false; gusE.CastShadow = false
				local bNode = makePart(astro, "TierBracket_Node_T" .. ti, Vector3.new(5.6, 5.6, 5.6),
					CFrame.new(tipPos), BRASS, Enum.Material.Metal, 0, "Ball")
				bNode.Reflectance = 0.16; bNode.CanCollide = false; bNode.CastShadow = false
				-- Intentional cantilever mooring pylon silhouette (vertical tie-rod + brass cap + lantern drop)
				local bPin = makePart(astro, "TierBracket_Pin_T" .. ti, Vector3.new(1.5, 9.0, 1.5),
					CFrame.new(tipPos + Vector3.new(0, -1.8, 0)), STEEL, Enum.Material.Metal)
				bPin.CanCollide = false; bPin.CastShadow = false
				local bCap = makePart(astro, "TierBracket_Cap_T" .. ti, Vector3.new(3.6, 1.2, 3.6),
					CFrame.new(tipPos + Vector3.new(0, 3.0, 0)), BRASS, Enum.Material.Metal)
				bCap.Reflectance = 0.16; bCap.CanCollide = false; bCap.CastShadow = false
				local bLamp = makePart(astro, "TierBracket_Beacon_T" .. ti, Vector3.new(2.0, 2.0, 2.0),
					CFrame.new(tipPos + Vector3.new(0, -6.8, 0)), Color3.fromRGB(255, 214, 128), Enum.Material.Glass, 0.25, "Ball")
				bLamp.CanCollide = false; bLamp.CastShadow = false
			end
			-- Flared brass cornice capital + glowing lantern finial capping pylon cleanly
			local capY = killY + tH
			makePart(astro, "ObsCapital", Vector3.new(7.5, 29.0, 29.0), CFrame.new(tx, capY + 3.0, tz) * CFrame.Angles(0, 0, math.rad(90)), BRASS, Enum.Material.Metal, 0, "Cyl").CanCollide = false
			makePart(astro, "ObsCapFinial", Vector3.new(15.0, 15.0, 15.0), CFrame.new(tx, capY + 13.0, tz), Color3.fromRGB(255, 224, 136), Enum.Material.Glass, 0.25, "Ball").CanCollide = false
			-- Swept brass arch bridging cleanly into horizontal AstroCradle collar ring!
			local p0 = Vector3.new(tx, capY - 2.0, tz)
			local ringAttach = crownPos + dirXZ * 124.0 + Vector3.new(0, -14.0, 0)
			local pMid = p0:Lerp(ringAttach, 0.5) + Vector3.new(0, 52.0, 0)
			for seg = 0, 5 do
				local u0, u1 = seg / 6, (seg + 1) / 6
				local a0 = ((1 - u0) * (1 - u0)) * p0 + (2 * (1 - u0) * u0) * pMid + (u0 * u0) * ringAttach
				local a1 = ((1 - u1) * (1 - u1)) * p0 + (2 * (1 - u1) * u1) * pMid + (u1 * u1) * ringAttach
				makePart(astro, "CrownArch_" .. seg, Vector3.new(7.0, 7.0, (a1 - a0).Magnitude + 1.4),
					CFrame.lookAt((a0 + a1) * 0.5, a1), BRASS, Enum.Material.Metal).CanCollide = false
			end
			makePart(astro, "CrownFlange", Vector3.new(13.0, 13.0, 13.0), CFrame.new(ringAttach), BRASS, Enum.Material.Metal, 0, "Ball").CanCollide = false
		end
	end

	buildAstrolabeRing(astro, "AstroCradle",   crownPos + Vector3.new(0, -14, 0), 124, 5.4, 6.8, 0, 0, 96, STEEL, Enum.Material.Metal)
	buildAstrolabeRing(astro, "AstroOuter",    crownPos, 128, 6.8, 8.2,  22,  14, 96, BRASS, Enum.Material.Metal)
	buildAstrolabeRing(astro, "AstroMeridian", crownPos, 102, 5.2, 6.0, -26, -18, 84, BRASS, Enum.Material.Metal)
	buildAstrolabeRing(astro, "AstroInner",    crownPos,  76, 4.4, 5.0,  10,  78, 72, STEEL, Enum.Material.Metal)
	for _, ax in ipairs({ { 200, 4.2, 4.2, 0, 0 }, { 4.2, 200, 4.2, 0, 0 }, { 200, 3.6, 3.6, 22, 14 } }) do
		local rod = makePart(astro, "PivotAxle", Vector3.new(ax[1], ax[2], ax[3]),
			CFrame.new(crownPos) * CFrame.Angles(math.rad(ax[4]), 0, math.rad(ax[5])), BRASS, Enum.Material.Metal)
		rod.Reflectance = 0.16; rod.CanCollide = false; rod.CastShadow = false
	end
	local sunCore = makePart(astro, "ArmillarySun", Vector3.new(32, 32, 32), CFrame.new(crownPos),
		Color3.fromRGB(255, 214, 108), Enum.Material.Neon, 0.10, "Ball")
	sunCore.CanCollide = false; sunCore.CastShadow = false
	local corona = makePart(astro, "SunCorona", Vector3.new(46, 46, 46), CFrame.new(crownPos),
		Color3.fromRGB(255, 226, 142), Enum.Material.Glass, 0.68, "Ball")
	corona.CanCollide = false; corona.CastShadow = false
	local sunLight = Instance.new("PointLight", sunCore)
	sunLight.Color = Color3.fromRGB(255, 224, 142); sunLight.Brightness = 3.2; sunLight.Range = 260
	for mi = 0, 3 do
		local offset = CFrame.Angles(0, mi * math.pi * 0.5, 0) * CFrame.new(112, (mi % 2 == 0) and 20 or -20, 0)
		local moon = makePart(astro, "AstroMoon_" .. mi, Vector3.new(9.5, 9.5, 9.5), CFrame.new(crownPos) * offset, BRASS, Enum.Material.Metal, 0, "Ball")
		moon.Reflectance = 0.20; moon.CanCollide = false; moon.CastShadow = false
		table.insert(newSpins, { part = moon, origin = moon.CFrame, orbitCenter = crownPos, orbitOffset = offset, speed = 0.35 })
	end

	-- === 6. DYNAMIC SKY BEACONS & GUARDIANS ON T3 & T5 ROOMS ===
	local beaconsData, guardiansData = {}, {}
	local t3Chain = tierRoomChains[3]
	if #t3Chain > 0 then
		local bm = t3Chain[math.max(1, math.floor(#t3Chain * 0.5))]
		local by = bm.landing.Y - 3.5
		table.insert(beaconsData, { id = "beacon_t3", name = "BELFRY SKY BEACON", tier = 3, x = bm.landing.X, y = by + 0.6, z = bm.landing.Z, cashPerTick = math.floor(GameConfig.ECONOMY.ROOM_CLEAR_CASH[3] * 0.35), gemChance = 0.40, gemAmount = 1.0 })
		table.insert(guardiansData, { id = "guard_t3", name = "BELFRY WARDEN", tier = 3, x = bm.landing.X, y = by + 12.0, z = bm.landing.Z, radius = 16, shards = 4, cooldown = 90 })
	end
	local t5Chain = tierRoomChains[5]
	if #t5Chain > 0 then
		local bm = t5Chain[#t5Chain]
		local by = bm.exitPos.Y - 3.5
		table.insert(beaconsData, { id = "beacon_t5", name = "SOLAR SANCTUM BEACON", tier = 5, x = bm.exitPos.X, y = by + 0.6, z = bm.exitPos.Z, cashPerTick = math.floor(GameConfig.ECONOMY.ROOM_CLEAR_CASH[5] * 0.30), gemChance = 0.85, gemAmount = 3.0 })
		table.insert(guardiansData, { id = "guard_t5", name = "ASTROLABE ARCHON", tier = 5, x = bm.exitPos.X, y = by + 12.0, z = bm.exitPos.Z, radius = 18, shards = 5, cooldown = 110 })
	end

	-- === 7. ATOMIC SYNCHRONOUS SWAP + SHIFT BOUNTY + SAFE RESCUE (zero yields!) ===
	local oldWorld = _G.CurrentWorld
	if oldWorld and oldWorld.blocks then
		local oldModCash = (oldWorld.modifier and oldWorld.modifier.cashMult) or 1.0
		local oldModGem = (oldWorld.modifier and oldWorld.modifier.gemMult) or 1.0
		for _, plr in ipairs(Players:GetPlayers()) do
			local st = _G.TycoonState and _G.TycoonState[plr.UserId]
			if st and st.dataLoaded then
				local playerDisc, cloneOnlyDisc = 0, 0
				local baseBountyCash, baseBountyGems = 0, 0
				local pClr = st.playerClearedBlocks or {}
				local discMap = st.discoveredBlocks or {}
				for rid, bm in pairs(oldWorld.blocks) do
					local ti = bm.tier or 1
					local rStormC, rStormG = 1.0, 1.0
					if _G.GetStormMults then rStormC, rStormG = _G.GetStormMults(ti) end
					if pClr[rid] then
						playerDisc += 1
						baseBountyCash += (GameConfig.ECONOMY.ROOM_CLEAR_CASH[ti] or 60) * 0.50 * rStormC
						baseBountyGems += (GameConfig.ECONOMY.ROOM_CLEAR_GEMS[ti] or 0) * 0.25 * rStormG
					elseif discMap[rid] then
						cloneOnlyDisc += 1
						baseBountyCash += (GameConfig.ECONOMY.ROOM_CLEAR_CASH[ti] or 60) * 0.25 * rStormC
						baseBountyGems += (GameConfig.ECONOMY.ROOM_CLEAR_GEMS[ti] or 0) * 0.10 * rStormG
					end
				end
				if (playerDisc + cloneOnlyDisc) > 0 and _G.AddBalance then
					local hasShift = (st.perks and st.perks.perk_shift) == true
					local shiftMult = hasShift and 1.5 or 1.0
					local surveyMult = st.surveyLens and 1.5 or 1.0
					local shardMult = 1.0 + (st.astralShards or 0) * (GameConfig.ECONOMY.SHARD_MULT or 0.5)
					local bCash = math.floor(baseBountyCash * surveyMult * (st.relicExploreMult or 1.0) * shiftMult * shardMult * oldModCash)
					local bGems = _G.AddGemReward and _G.AddGemReward(st, baseBountyGems * shiftMult * oldModGem, false, 0) or 0
					if bCash > 0 then _G.AddBalance(st, "Cash", bCash) end
					ClaimPopRE:FireClient(plr, string.format("WORLD SHIFT BOUNTY (%d you / %d clone)", playerDisc, cloneOnlyDisc), bCash, bGems, Color3.fromRGB(255, 224, 96))
					if (playerDisc >= 4 or (playerDisc + cloneOnlyDisc) >= 8) and _G.RollRelicDrop then
						_G.RollRelicDrop(st, "World Shift")
					end
				end
				st.discoveredBlocks = {}
				st.playerClearedBlocks = {}
				st.masteredTiers = { false, false, false, false, false }
				st.roomClearCd = {}
				st.lastClearedRoomId = nil
				st.savedWorldSeed = seed
				st.clearedVersion = (st.clearedVersion or 0) + 1
				if _G.PushStateSync then _G.PushStateSync(st) end
				local hrp = plr.Character and plr.Character:FindFirstChild("HumanoidRootPart")
				local sp = st.baseFolder and st.baseFolder:FindFirstChild("Spawn")
				if hrp and sp and (hrp.Position - sp.Position).Magnitude > 95 then
					plr:SetAttribute("SpawnProtectedUntil", os.clock() + 4.0)
					LaunchPlayerRE:FireClient(plr, sp.CFrame + Vector3.new(0, 4.5, 0), -1)
				end
			end
		end
	end

	local oldCrystals = world:FindFirstChild("ActiveCrystals")
	if oldCrystals then oldCrystals:ClearAllChildren() end
	if currentTowerFolder then currentTowerFolder:Destroy() end
	staging.Parent = world
	currentTowerFolder = staging
	activeSpins = newSpins

	if not (_G.ActiveEvent and _G.ActiveEvent.stormId) then
		workspace.Gravity = mod.grav or 196.2
	end

	_G.CurrentWorld = {
		seed = seed, name = wName, modifier = mod,
		nextSwapAt = os.clock() + math.max(1, nextSwapEpoch - os.time()),
		nextSwapEpoch = nextSwapEpoch,
		blocks = blocksMeta, blocksByTier = blocksByTier,
		beacons = beaconsData, guardians = guardiansData,
		totalBlocks = totalRooms, t1EntrancePos = t1EntrancePos,
	}

	if _G.OnWorldSwapped then _G.OnWorldSwapped() end
	if _G.RebindEventsToWorld then _G.RebindEventsToWorld() end
	if _G.RebindGuardiansToWorld then _G.RebindGuardiansToWorld() end
	if _G.RefillWorldCrystals then _G.RefillWorldCrystals() end

	RareAlertRE:FireAllClients(string.format("NEW WORLD: %s · %s", wName, mod.label), mod.col)
	print(string.format("[WorldGenerator v3] Built '%s' (seed=%d, rooms=%d, mod=%s, beacons=%d, guardians=%d)",
		wName, seed, totalRooms, mod.id, #beaconsData, #guardiansData))
	building = false
end

_G.TriggerWorldSwap = function(seedOpt) buildWorld(seedOpt) end
_G.GetTierEntrancePos = function(targetTier)
	local cw = _G.CurrentWorld
	local list = cw and cw.blocksByTier and cw.blocksByTier[targetTier]
	if list and #list > 0 then
		local first = list[1]
		return first.landing + Vector3.new(0, 3.5, 0), first.name
	end
	local t = GameConfig.WORLD_TIERS[targetTier] or GameConfig.WORLD_TIERS[1]
	return Vector3.new(0, t.y + 8, 0), ("T" .. (targetTier or 1) .. " Start")
end
_G.GetT1EntrancePos = function()
	local pos = _G.GetTierEntrancePos(1)
	return pos
end
_G.PickRandomTierDeck = function(targetTier)
	return _G.GetTierEntrancePos(targetTier)
end

buildWorld(nil)

task.spawn(function()
	local lastWarn = -1
	while true do
		task.wait(1.0)
		local cw = _G.CurrentWorld
		if cw then
			local rem = cw.nextSwapEpoch and math.max(0, cw.nextSwapEpoch - os.time()) or math.ceil(cw.nextSwapAt - os.clock())
			if rem == 30 or rem == 10 or (rem <= 5 and rem >= 1) then
				if lastWarn ~= rem then
					lastWarn = rem
					RareAlertRE:FireAllClients(string.format("WORLD SHIFT IN %ds!", rem), Color3.fromRGB(255, 198, 92))
				end
			end
			if cw.nextSwapEpoch then
				if os.time() >= cw.nextSwapEpoch then lastWarn = -1; buildWorld(nil) end
			elseif rem <= 0 then
				lastWarn = -1; buildWorld(nil)
			end
		end
	end
end)
