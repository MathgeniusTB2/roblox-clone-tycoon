--!strict
-- Apex Clone Tycoon v2: Dynamic Tier Guardian Mini-Bosses (rebinds cleanly on every 10-min World Swap!)
--   - Zero dependency on ParkourMapData (binds to _G.CurrentWorld.guardians)
--   - Awards Relic Drop chances to contributors when shattered!

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local GameConfig = require(ReplicatedStorage.Shared.GameConfig)
local MAX_ACCOUNT_INTEGER = 9007199254740991

local remotes = ReplicatedStorage:FindFirstChild("Remotes") or Instance.new("Folder", ReplicatedStorage)
remotes.Name = "Remotes"
local RareAlertRE = remotes:FindFirstChild("RareAlert") or Instance.new("RemoteEvent", remotes)
RareAlertRE.Name = "RareAlert"
local BoostPlayerRE = remotes:FindFirstChild("BoostPlayer") or Instance.new("RemoteEvent", remotes)
BoostPlayerRE.Name = "BoostPlayer"

local world = workspace:WaitForChild("CloneWorld")
local crystalsFolder = world:WaitForChild("ActiveCrystals")
local gFolder = world:FindFirstChild("Guardians") or Instance.new("Folder", world)
gFolder.Name = "Guardians"

local guardians = {}

_G.IsGuardianAlive = function(tier)
	for _, g in ipairs(guardians) do
		if g.tier == tier and g.alive then return true end
	end
	return false
end

_G.GetGuardianRemaining = function(tier)
	for _, g in ipairs(guardians) do
		if g.tier == tier and g.alive then return g.remaining end
	end
	return 0
end

local function findDeckTopY(center)
	local activeTower = world:FindFirstChild("ActiveTower")
	local geo = activeTower and activeTower:FindFirstChild("Geometry")
	if geo then
		local rp = RaycastParams.new(); rp.FilterType = Enum.RaycastFilterType.Include
		rp.FilterDescendantsInstances = { geo }
		rp.RespectCanCollide = true
		local hit = workspace:Raycast(Vector3.new(center.X, center.Y + 12, center.Z), Vector3.new(0, -80, 0), rp)
		if hit then return hit.Position.Y end
	end
	return center.Y - 12.0
end

local function spawnVaultDrop(g)
	local rarList = (g.tier >= 5) and { 5, 4, 4 } or { 4, 3, 3 }
	local deckTopY = g.deckTopY or findDeckTopY(g.center)
	for i, rarIdx in ipairs(rarList) do
		local rar = GameConfig.RARITIES[rarIdx]
		local ang = math.rad(i * (360 / #rarList))
		local c = Instance.new("Part")
		c.Name = "VaultDrop_T" .. g.tier
		c.Size = Vector3.new(rar.size * 0.8, rar.size * 1.3, rar.size * 0.8)
		c.CFrame = CFrame.new(g.center.X + math.cos(ang) * math.min(18, g.radius * 0.7), deckTopY + rar.size * 0.65 + 1.0, g.center.Z + math.sin(ang) * math.min(18, g.radius * 0.7))
		c.Anchored = true; c.CanCollide = false
		c.Color = rar.color; c.Material = Enum.Material.Neon
		c:SetAttribute("Tier", g.tier); c:SetAttribute("Rarity", rar.id)
		c:SetAttribute("Cash", math.floor((GameConfig.ECONOMY.ROOM_CLEAR_CASH[g.tier] or 60) * (i == 1 and 0.65 or 0.40)))
		c:SetAttribute("Gems", math.max(1, math.floor((GameConfig.ECONOMY.ROOM_CLEAR_GEMS[g.tier] or 0) * (i == 1 and 0.60 or 0.35) + 0.5)))
		c:SetAttribute("Claimed", false)
		c.Parent = crystalsFolder
	end
end

local function spawnGuardianBody(g)
	local col = GameConfig.WORLD_TIERS[g.tier].color
	local deckTopY = findDeckTopY(g.center)
	g.deckTopY = deckTopY
	local coreY = deckTopY + 11.5
	g.corePos = Vector3.new(g.center.X, coreY, g.center.Z)

	local core = Instance.new("Part", gFolder)
	core.Name = g.id .. "_Core"; core.Shape = Enum.PartType.Ball
	core.Size = Vector3.new(9.5, 9.5, 9.5); core.CFrame = CFrame.new(g.corePos)
	core.Anchored = true; core.CanCollide = false; core.CastShadow = false
	core.Material = Enum.Material.Glass; core.Color = col; core.Transparency = 0.18
	local inner = Instance.new("Part", core)
	inner.Shape = Enum.PartType.Ball; inner.Size = Vector3.new(5.2, 5.2, 5.2); inner.CFrame = core.CFrame
	inner.Anchored = true; inner.CanCollide = false; inner.CastShadow = false
	inner.Material = Enum.Material.Neon; inner.Color = col; inner.Transparency = 0.25

	local bb = Instance.new("BillboardGui", core)
	bb.Size = UDim2.new(15, 0, 3.2, 0); bb.StudsOffset = Vector3.new(0, 8.2, 0); bb.MaxDistance = 320
	local tl = Instance.new("TextLabel", bb); tl.Size = UDim2.fromScale(1, 1); tl.BackgroundTransparency = 1
	tl.Font = Enum.Font.GothamBold; tl.TextScaled = true; tl.TextColor3 = Color3.fromRGB(244, 240, 228); tl.TextStrokeTransparency = 0.35
	tl.Text = string.format("%s\nSHARDS LEFT: %d", g.name, g.shardCount)

	local pulseRing = Instance.new("Part", gFolder)
	pulseRing.Name = g.id .. "_Ring"; pulseRing.Shape = Enum.PartType.Cylinder
	pulseRing.Size = Vector3.new(0.25, 11, 11)
	pulseRing.CFrame = CFrame.new(g.center.X, deckTopY + 0.25, g.center.Z) * CFrame.Angles(0, 0, math.rad(90))
	pulseRing.Anchored = true; pulseRing.CanCollide = false; pulseRing.CastShadow = false
	pulseRing.Material = Enum.Material.ForceField; pulseRing.Color = Color3.fromRGB(224, 148, 86); pulseRing.Transparency = 0.72

	local tLen = math.max(4, coreY - deckTopY)
	local tether = Instance.new("Part", gFolder)
	tether.Name = g.id .. "_BeaconTether"; tether.Size = Vector3.new(0.9, tLen, 0.9)
	tether.CFrame = CFrame.new(g.center.X, deckTopY + tLen * 0.5, g.center.Z)
	tether.Anchored = true; tether.CanCollide = false; tether.CastShadow = false
	tether.Material = Enum.Material.Neon; tether.Color = Color3.fromRGB(228, 108, 72); tether.Transparency = 0.62

	local shards = {}
	for i = 1, g.shardCount do
		local sh = Instance.new("Part", gFolder)
		sh.Name = g.id .. "_Shard_" .. i; sh.Size = Vector3.new(4.5, 7.0, 4.5)
		sh.Anchored = true; sh.CanCollide = false; sh.CastShadow = false
		sh.Material = Enum.Material.Neon; sh.Color = Color3.fromRGB(255, 240, 92)
		sh:SetAttribute("Alive", true)
		table.insert(shards, sh)
	end

	g.core = core; g.lbl = tl; g.ring = pulseRing; g.tether = tether; g.shards = shards; g.contributors = {}
	g.alive = true; g.remaining = g.shardCount; g.pulseTimer = 0
end

local function rebindGuardians()
	gFolder:ClearAllChildren()
	guardians = {}
	local cw = _G.CurrentWorld
	if not cw or not cw.guardians then return end
	for _, gd in ipairs(cw.guardians) do
		local g = {
			id = gd.id, name = gd.name, tier = gd.tier,
			center = Vector3.new(gd.x, gd.y, gd.z),
			radius = gd.radius, shardCount = gd.shards, cooldown = gd.cooldown,
			alive = false, respawnAt = 0, remaining = 0, pulseTimer = 0,
			core = nil, lbl = nil, ring = nil, tether = nil, shards = {}, contributors = {},
		}
		spawnGuardianBody(g)
		table.insert(guardians, g)
	end
end
_G.RebindGuardiansToWorld = rebindGuardians

if _G.CurrentWorld then rebindGuardians() end

local scanAcc = 0
RunService.Heartbeat:Connect(function(dt)
	local now = os.clock()
	scanAcc += dt
	local doScan = (scanAcc >= 0.1)
	if doScan then scanAcc = 0 end

	for _, g in ipairs(guardians) do
		if not g.alive then
			if now >= g.respawnAt then spawnGuardianBody(g) end
		elseif g.core and g.core.Parent then
			g.pulseTimer = (g.pulseTimer or 0) + dt
			local deckY = g.deckTopY or (g.center.Y - 12.0)
			local cy = deckY + 11.5 + math.sin(now * 2.0) * 1.6
			g.core.CFrame = CFrame.new(g.center.X, cy, g.center.Z)
			for i, sh in ipairs(g.shards) do
				if sh.Parent and sh:GetAttribute("Alive") then
					local ang = now * 1.1 + i * (math.pi * 2 / g.shardCount)
					local sp = Vector3.new(g.center.X + math.cos(ang) * g.radius, deckY + 5.8 + math.sin(now * 3.0 + i) * 1.2, g.center.Z + math.sin(ang) * g.radius)
					sh.CFrame = CFrame.new(sp) * CFrame.Angles(0, ang, 0)
					if doScan then
						for _, plr in ipairs(Players:GetPlayers()) do
							local ch = plr.Character
							local hrp = ch and ch:FindFirstChild("HumanoidRootPart")
							local hum = ch and ch:FindFirstChildOfClass("Humanoid")
							if hrp and hum and hum.Health > 0 and (hrp.Position - sp).Magnitude <= 12.5 then
								sh:SetAttribute("Alive", false)
								sh:Destroy()
								g.remaining -= 1
								local hitterSt = _G.TycoonState and _G.TycoonState[plr.UserId]
								if hitterSt then g.contributors[plr.UserId] = hitterSt end
								g.lbl.Text = string.format("%s\nSHARDS LEFT: %d", g.name, g.remaining)
								if g.remaining <= 0 then
									g.alive = false; g.respawnAt = now + g.cooldown; g.pulseTimer = 0
									if g.core then g.core:Destroy() end
									if g.ring then g.ring:Destroy() end
									if g.tether then g.tether:Destroy() end
									spawnVaultDrop(g)
									RareAlertRE:FireAllClients(g.name .. " SHATTERED by " .. plr.Name .. "! Vault Loot spawned!", Color3.fromRGB(255, 224, 72))
									for _, cst in pairs(g.contributors) do
										if not cst.dataLoaded or not _G.HasValidEconomyLedger
											or not _G.AddBalance or not _G.AddGemReward
											or not _G.HasValidEconomyLedger(cst) then continue end
										if _G.AddBalance then
											local cw = _G.CurrentWorld
											local modCash = (cw and cw.modifier and cw.modifier.cashMult) or 1.0
											local modGem = (cw and cw.modifier and cw.modifier.gemMult) or 1.0
											local sCash, sGem = 1.0, 1.0
											if _G.GetStormMults then sCash, sGem = _G.GetStormMults(g.tier) end
											local shardMult = 1.0 + (cst.astralShards or 0) * (GameConfig.ECONOMY.SHARD_MULT or 0.5)
											local rawCash = (GameConfig.ECONOMY.ROOM_CLEAR_CASH[(g :: any).tier] or 60) * 2.5 * shardMult * modCash * sCash
											local rawGems = math.max(2, (GameConfig.ECONOMY.ROOM_CLEAR_GEMS[(g :: any).tier] or 0) * 2.0) * modGem * sGem
											if not (rawCash >= 0 and rawGems >= 0) then continue end
											local gCash = math.floor(math.min(rawCash, MAX_ACCOUNT_INTEGER))
											if _G.NotifyQuestEvent then _G.NotifyQuestEvent(cst, "guard_break", 1) end
											_G.AddBalance(cst, "Cash", gCash)
											_G.AddGemReward(cst, rawGems, false, 0)
										end
										if _G.RollRelicDrop then _G.RollRelicDrop(cst, g.name) end
									end
								end
								break
							end
						end
					end
				end
			end

			if g.ring and g.ring.Parent then
				local prog = math.min(1, g.pulseTimer / 7.5)
				local rad = 10 + prog * (g.radius * 2.2 - 10)
				g.ring.Size = Vector3.new(0.25, rad, rad)
				if prog >= 0.84 then
					g.ring.Color = Color3.fromRGB(244, 198, 96)
					g.ring.Transparency = 0.45 + math.sin(now * 26) * 0.12
				else
					g.ring.Color = Color3.fromRGB(218, 128, 78)
					g.ring.Transparency = 0.76 + prog * 0.14
				end
				if g.pulseTimer >= 7.5 then
					g.pulseTimer = 0
					for _, plr in ipairs(Players:GetPlayers()) do
						local hrp = plr.Character and plr.Character:FindFirstChild("HumanoidRootPart")
						if hrp then
							local diff = hrp.Position - g.center
							if Vector3.new(diff.X, 0, diff.Z).Magnitude <= g.radius * 1.1 and math.abs(diff.Y) <= 18 then
								local push = Vector3.new(diff.X, 0, diff.Z)
								local dir = (push.Magnitude > 0.5) and push.Unit or Vector3.new(1, 0, 0)
								BoostPlayerRE:FireClient(plr, dir * 58 + Vector3.new(0, 38, 0), "knockback")
							end
						end
					end
				end
			end
		end
	end
end)
