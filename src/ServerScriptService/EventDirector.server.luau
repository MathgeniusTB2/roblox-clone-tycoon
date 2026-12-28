--!strict
-- Apex Clone Tycoon v2: Dynamic World Event Director (rebinds seamlessly on every 10-min World Swap!)
--   - Zero dependency on ParkourMapData (binds to eventGlobals.CurrentWorld.beacons + ActiveTower sockets!)
--   - Broadcasts World Name, Modifier, and 10-min Rotation Countdown to HUD

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local GameConfig = require(ReplicatedStorage.Shared.GameConfig)

local remotes = ReplicatedStorage:FindFirstChild("Remotes") or Instance.new("Folder", ReplicatedStorage)
remotes.Name = "Remotes"
local function getRE(n: string): RemoteEvent
	local r = remotes:FindFirstChild(n)
	if not r then r = Instance.new("RemoteEvent", remotes); r.Name = n end
	return r :: RemoteEvent
end
local RareAlertRE = getRE("RareAlert")
local EventSyncRE = getRE("EventSync")

-- Concrete shared-state views keep the cross-script _G boundary from
-- propagating inferred types into the storm, reward and remote handlers.
type WorldModifier = { id: string, label: string?, cashMult: number?, gemMult: number? }
type BeaconDefinition = { id: string, name: string, tier: number, x: number, y: number, z: number, cashPerTick: number, gemChance: number, gemAmount: number? }
type Room = { clearPos: Vector3?, landing: Vector3? }
type WorldState = {
	name: string?, modifier: WorldModifier?, nextSwapAt: number,
	beacons: { BeaconDefinition }?, blocksByTier: { [number]: { Room } }?,
}
type EventOwner = {
	player: Player?, ownerName: string, baseFolder: Instance?, isVirtual: boolean,
	dataLoaded: boolean, astralShards: number?, flowStacks: number?,
}
type Beacon = {
	id: string, name: string, tier: number, pos: Vector3,
	ownerId: number?, ownerName: string?, progress: number, contesterId: number?,
	cashPerTick: number, gemChance: number, gemAmount: number, part: Part?, lbl: TextLabel?, payAcc: number,
}
type EventState = {
	stormId: string?, stormLabel: string, stormCashMult: number, stormCashMin: number, stormCashMax: number,
	stormGemMult: number, stormGemMin: number, stormGemMax: number,
	stormEndsAt: number, surgeActive: boolean, surgePos: Vector3?, surgeTier: number,
	surgeHP: number, surgeMaxHP: number, surgeExpiresAt: number?, beacons: { [string]: Beacon },
}
type EventGlobals = {
	CurrentWorld: WorldState?, TycoonState: { [number]: EventOwner }?,
	GetMaxPlayerTier: ((EventOwner) -> number)?,
	HasValidEconomyLedger: ((EventOwner) -> boolean)?,
	AddBalance: ((EventOwner, string, number) -> number)?,
	AddGemReward: ((EventOwner, number, boolean, number) -> number)?,
	RollRelicDrop: ((EventOwner, string) -> ())?,
	NotifyQuestEvent: ((EventOwner, string, number) -> ())?,
	IsGuardianAlive: ((number) -> boolean)?, GetGuardianRemaining: ((number) -> number)?,
}
type ContributionKey = number | string
type Contribution = { st: EventOwner, dmg: number, questCredited: boolean }
type Storm = {
	id: string, label: string, cash: number, cMin: number, cMax: number,
	gem: number, gMin: number, gMax: number, col: Color3,
}
local eventGlobals = _G :: EventGlobals
local MAX_ACCOUNT_INTEGER = 9007199254740991

local function canSettleReward(st: EventOwner): boolean
	local validate = eventGlobals.HasValidEconomyLedger
	return st.dataLoaded and validate ~= nil and eventGlobals.AddBalance ~= nil
		and eventGlobals.AddGemReward ~= nil and validate(st)
end

local ActiveEvent: EventState = {
	stormId = nil,
	stormLabel = "Clear Skies",
	stormCashMult = 1.0,
	stormCashMin = 1, stormCashMax = 5,
	stormGemMult = 1.0,
	stormGemMin = 1, stormGemMax = 5,
	stormEndsAt = 0,
	surgeActive = false,
	surgePos = nil,
	surgeTier = 0,
	surgeHP = 0,
	surgeMaxHP = 0,
	beacons = {},
}
_G.ActiveEvent = ActiveEvent

local function clearStorm()
	ActiveEvent.stormId = nil; ActiveEvent.stormLabel = "Clear Skies"
	ActiveEvent.stormCashMult = 1.0; ActiveEvent.stormCashMin = 1; ActiveEvent.stormCashMax = 5
	ActiveEvent.stormGemMult = 1.0; ActiveEvent.stormGemMin = 1; ActiveEvent.stormGemMax = 5
	ActiveEvent.stormEndsAt = 0
end

-- Expire rewards before synchronization or payout, even between director ticks.
local function reconcileStorm(now: number)
	if ActiveEvent.stormId and now >= ActiveEvent.stormEndsAt then
		clearStorm()
	end
end

local function getStormMults(tier: number): (number, number)
	-- Reward producers can run between director ticks.
	reconcileStorm(os.clock())
	local sCash = (tier >= (ActiveEvent.stormCashMin or 1) and tier <= (ActiveEvent.stormCashMax or 5)) and (ActiveEvent.stormCashMult or 1.0) or 1.0
	local sGem = (tier >= (ActiveEvent.stormGemMin or 1) and tier <= (ActiveEvent.stormGemMax or 5)) and (ActiveEvent.stormGemMult or 1.0) or 1.0
	return sCash, sGem
end
_G.GetStormMults = getStormMults

_G.ClearPlayerBeacons = function(userId: number)
	for _, bc in pairs(ActiveEvent.beacons or {}) do
		if bc.ownerId == userId then
			bc.ownerId = nil; bc.ownerName = nil; bc.progress = 0; bc.payAcc = 0
			if bc.part then bc.part.Color = GameConfig.WORLD_TIERS[bc.tier].color end
		end
	end
end

local world = workspace:WaitForChild("CloneWorld")
local crystalsFolder = world:WaitForChild("ActiveCrystals")
local eventsFolder = world:FindFirstChild("Events") or Instance.new("Folder", world)
eventsFolder.Name = "Events"

local surgePart: Part? = nil
local surgeFill: Frame? = nil
local surgeLbl: TextLabel? = nil
local surgeDamage: { [ContributionKey]: Contribution } = {}

local function shatterSurge()
	if not ActiveEvent.surgeActive then return end
	local pos = ActiveEvent.surgePos :: Vector3
	local tier = ActiveEvent.surgeTier
	local rarIdx = math.min(5, math.max(2, tier))
	ActiveEvent.surgeActive = false
	if surgePart then surgePart:Destroy(); surgePart = nil end

	local activeDmg: { [ContributionKey]: Contribution } = {}
	local totalDmg = 0
	for uid, rec in pairs(surgeDamage) do
		local stillHere = rec.st and rec.st.dataLoaded and (rec.st.isVirtual or (rec.st.player and rec.st.player.Parent))
		if stillHere then activeDmg[uid] = rec; totalDmg += rec.dmg end
	end
	if totalDmg > 0 and eventGlobals.AddBalance and eventGlobals.AddGemReward then
		local cw = eventGlobals.CurrentWorld
		local modCash = (cw and cw.modifier and cw.modifier.cashMult) or 1.0
		local modGem = (cw and cw.modifier and cw.modifier.gemMult) or 1.0
		local sCash, sGem = getStormMults(tier)
		local baseCashPool = (GameConfig.ECONOMY.ROOM_CLEAR_CASH[tier] or 60) * 3.0
		local baseGemPool = math.max(3, (GameConfig.ECONOMY.ROOM_CLEAR_GEMS[tier] or 0) * 2.0)
		for _, rec in pairs(activeDmg) do
			-- Damage share is physical participation; do not redistribute an invalid account's share.
			if not canSettleReward(rec.st) then continue end
			local share = rec.dmg / totalDmg
			local shardMult = 1.0 + (rec.st.astralShards or 0) * (GameConfig.ECONOMY.SHARD_MULT or 0.5)
			local rawCash = baseCashPool * share * shardMult * modCash * sCash
			local rawGems = baseGemPool * share * modGem * sGem
			if not (rawCash >= 0 and rawGems >= 0) then continue end
			local cGain = math.max(1, math.floor(math.min(rawCash, MAX_ACCOUNT_INTEGER)))
			eventGlobals.AddBalance(rec.st, "Cash", cGain)
			eventGlobals.AddGemReward(rec.st, rawGems, false, 0)
			if share >= 0.25 and eventGlobals.RollRelicDrop then eventGlobals.RollRelicDrop(rec.st, "Core Surge") end
		end
	end
	surgeDamage = {}

	RareAlertRE:FireAllClients(string.format("CORE SURGE SHATTERED on T%d! Bonus Cash/Gems + %d shards!", tier, GameConfig.EVENTS.CORE_SURGE_SHARDS), Color3.fromRGB(255, 232, 92))
	local shardCash = math.floor((GameConfig.ECONOMY.ROOM_CLEAR_CASH[tier] or 60) * 0.18)
	local shardGems = math.max(1, math.floor((GameConfig.ECONOMY.ROOM_CLEAR_GEMS[tier] or 0) * 0.25 + 0.5))
	for i = 1, GameConfig.EVENTS.CORE_SURGE_SHARDS do
		local ang = math.rad(i * (360 / GameConfig.EVENTS.CORE_SURGE_SHARDS) + math.random(-10, 10))
		local dist = math.random(8, 18)
		local rar = GameConfig.RARITIES[math.max(1, rarIdx - ((i % 3 == 0) and 0 or 1))]
		local c = Instance.new("Part")
		c.Name = "SurgeShard_T" .. tier
		c.Size = Vector3.new(rar.size * 0.65, rar.size * 1.1, rar.size * 0.65)
		c.CFrame = CFrame.new(pos + Vector3.new(math.cos(ang) * dist, -4.5, math.sin(ang) * dist))
		c.Anchored = true; c.CanCollide = false
		c.Color = rar.color; c.Material = Enum.Material.Neon
		c:SetAttribute("Tier", tier); c:SetAttribute("Rarity", rar.id)
		c:SetAttribute("Cash", shardCash)
		c:SetAttribute("Gems", (i % 3 == 0) and shardGems or 0)
		c:SetAttribute("Claimed", false)
		c.Parent = crystalsFolder
	end
end

local function surgeContributorKey(st: EventOwner): ContributionKey
	return (st.player and st.player.UserId) or st.ownerName or "Player"
end

-- Share the same contribution gate as damageSurge. A participant gets
-- exactly one surge_hit notification per live surge, regardless of damage.
_G.CanCreditCurrentSurgeQuest = function(st: EventOwner?): boolean
	return st ~= nil and ActiveEvent.surgeActive and surgePart ~= nil
		and (surgeDamage[surgeContributorKey(st)] == nil or not surgeDamage[surgeContributorKey(st)].questCredited)
end

local function damageSurge(st: EventOwner?, dmg: number)
	if not ActiveEvent.surgeActive or not surgePart then return end
	ActiveEvent.surgeHP = math.max(0, ActiveEvent.surgeHP - dmg)
	if st then
		local key = surgeContributorKey(st)
		if not surgeDamage[key] then
			surgeDamage[key] = { st = st, dmg = 0, questCredited = false }
		end
		local rec = surgeDamage[key]
		rec.dmg += dmg
		-- Physical damage still counts while an economy is unavailable. A later
		-- eligible hit can credit the quest without duplicating prior damage.
		if not rec.questCredited and canSettleReward(st) and eventGlobals.NotifyQuestEvent then
			rec.questCredited = true
			eventGlobals.NotifyQuestEvent(st, "surge_hit", 1)
		end
	end
	if surgeFill then
		surgeFill.Size = UDim2.fromScale(math.clamp(ActiveEvent.surgeHP / math.max(1, ActiveEvent.surgeMaxHP), 0, 1), 1)
	end
	if surgeLbl then
		surgeLbl.Text = string.format("CORE SURGE T%d · %d/%d HP", ActiveEvent.surgeTier, math.ceil(ActiveEvent.surgeHP), ActiveEvent.surgeMaxHP)
	end
	if ActiveEvent.surgeHP <= 0 then shatterSurge() end
end
_G.DamageCoreSurge = damageSurge

local function spawnCoreSurge(forcedTier: number?)
	if ActiveEvent.surgeActive then return end
	local activeTower = world:FindFirstChild("ActiveTower")
	local geo = activeTower and activeTower:FindFirstChild("Geometry")
	local cw = eventGlobals.CurrentWorld
	if not cw or not cw.blocksByTier then return end

	local tier: number
	if forcedTier then
		tier = forcedTier
	else
		local activeTiers: { number } = {}
		if eventGlobals.TycoonState and eventGlobals.GetMaxPlayerTier then
			for _, st in pairs(eventGlobals.TycoonState) do table.insert(activeTiers, eventGlobals.GetMaxPlayerTier(st)) end
		end
		tier = (#activeTiers > 0) and activeTiers[math.random(1, #activeTiers)] or math.random(1, 3)
	end
	local candidates = cw.blocksByTier[tier]
	if not candidates or #candidates == 0 then return end
	local room = candidates[math.random(1, #candidates)]
	local anchorPos = room.clearPos or room.landing
	if not anchorPos then return end
	local pos = anchorPos + Vector3.new(0, 8.5, 0)
	if geo then
		local rp = RaycastParams.new(); rp.FilterType = Enum.RaycastFilterType.Include
		rp.FilterDescendantsInstances = { geo }; rp.RespectCanCollide = true
		local ceilHit = workspace:Raycast(anchorPos + Vector3.new(0, 1.5, 0), Vector3.new(0, 18.0, 0), rp)
		if ceilHit then
			pos = anchorPos + Vector3.new(0, math.min(8.5, math.max(1.5, (ceilHit.Position.Y - anchorPos.Y) * 0.45)), 0)
		end
	end
	local pCount = math.max(1, #Players:GetPlayers())
	local maxHP = math.floor((110 * tier + 80) * (1 + (pCount - 1) * 0.45))

	ActiveEvent.surgeActive = true; ActiveEvent.surgePos = pos; ActiveEvent.surgeTier = tier
	ActiveEvent.surgeHP = maxHP; ActiveEvent.surgeMaxHP = maxHP; ActiveEvent.surgeExpiresAt = os.clock() + 180; surgeDamage = {}

	local p = Instance.new("Part", eventsFolder)
	p.Name = "CoreSurge_T" .. tier; p.Shape = Enum.PartType.Ball
	p.Size = Vector3.new(8.5, 8.5, 8.5)
	p.CFrame = CFrame.new(pos); p.Anchored = true; p.CanCollide = false
	p.Material = Enum.Material.Glass; p.Color = Color3.fromRGB(238, 182, 92); p.Transparency = 0.15
	surgePart = p

	local cage = Instance.new("Part", p)
	cage.Size = Vector3.new(1.0, 11.2, 11.2); cage.Shape = Enum.PartType.Cylinder
	cage.CFrame = CFrame.new(pos) * CFrame.Angles(0, 0, math.rad(90))
	cage.Anchored = true; cage.CanCollide = false
	cage.Material = Enum.Material.Metal; cage.Color = Color3.fromRGB(198, 162, 88)

	local core = Instance.new("Part", p)
	core.Shape = Enum.PartType.Ball; core.Size = Vector3.new(4.8, 4.8, 4.8)
	core.CFrame = CFrame.new(pos); core.Anchored = true; core.CanCollide = false
	core.Material = Enum.Material.Neon; core.Color = Color3.fromRGB(248, 198, 96)

	local bb = Instance.new("BillboardGui", p)
	bb.Size = UDim2.new(14, 0, 3.2, 0); bb.StudsOffset = Vector3.new(0, 9.5, 0); bb.MaxDistance = 260
	local bg = Instance.new("Frame", bb); bg.Size = UDim2.fromScale(1, 1); bg.BackgroundColor3 = Color3.fromRGB(16, 18, 28); bg.BackgroundTransparency = 0.14
	Instance.new("UICorner", bg).CornerRadius = UDim.new(0, 6)
	local lbl = Instance.new("TextLabel", bg); lbl.Size = UDim2.new(1, -8, 0.55, 0); lbl.Position = UDim2.new(0, 4, 0, 2)
	lbl.BackgroundTransparency = 1; lbl.Font = Enum.Font.GothamBlack; lbl.TextScaled = true; lbl.TextColor3 = Color3.fromRGB(248, 224, 142)
	lbl.Text = string.format("CORE SURGE T%d · %d/%d HP", tier, maxHP, maxHP)
	local barBg = Instance.new("Frame", bg); barBg.Size = UDim2.new(1, -12, 0.28, 0); barBg.Position = UDim2.new(0, 6, 0.64, 0)
	barBg.BackgroundColor3 = Color3.fromRGB(38, 42, 56)
	local fill = Instance.new("Frame", barBg); fill.Size = UDim2.fromScale(1, 1); fill.BackgroundColor3 = Color3.fromRGB(238, 188, 86)
	surgeFill = fill; surgeLbl = lbl

	RareAlertRE:FireAllClients(string.format("CORE SURGE on %s (T%d)! Break it together!", GameConfig.WORLD_TIERS[tier].name, tier), Color3.fromRGB(255, 168, 255))
end
_G.SpawnCoreSurge = spawnCoreSurge

local function rebindBeacons()
	ActiveEvent.surgeActive = false
	if surgePart then surgePart:Destroy(); surgePart = nil end
	surgeDamage = {}
	eventsFolder:ClearAllChildren()
	ActiveEvent.beacons = {}

	local cw = eventGlobals.CurrentWorld
	reconcileStorm(os.clock())
	if not cw or not cw.beacons then return end
	for _, bd in ipairs(cw.beacons) do
		local pos = Vector3.new(bd.x, bd.y, bd.z)
		local ring = Instance.new("Part", eventsFolder)
		ring.Name = "Beacon_" .. bd.id; ring.Shape = Enum.PartType.Cylinder
		ring.Size = Vector3.new(1.2, 40, 40); ring.CFrame = CFrame.new(pos) * CFrame.Angles(0, 0, math.rad(90))
		ring.Anchored = true; ring.CanCollide = false; ring.CastShadow = false
		ring.Material = Enum.Material.Neon; ring.Color = GameConfig.WORLD_TIERS[bd.tier].color; ring.Transparency = 0.62

		local bb = Instance.new("BillboardGui", ring)
		bb.Size = UDim2.new(18, 0, 4.0, 0); bb.StudsOffset = Vector3.new(0, 12, 0); bb.MaxDistance = 650
		local bg = Instance.new("Frame", bb); bg.Size = UDim2.fromScale(1, 1); bg.BackgroundColor3 = Color3.fromRGB(16, 20, 32); bg.BackgroundTransparency = 0.14
		Instance.new("UICorner", bg).CornerRadius = UDim.new(0, 8)
		local st = Instance.new("UIStroke", bg); st.Color = GameConfig.WORLD_TIERS[bd.tier].color; st.Thickness = 2
		local tl = Instance.new("TextLabel", bg); tl.Size = UDim2.fromScale(1, 1); tl.BackgroundTransparency = 1
		tl.Font = Enum.Font.GothamBlack; tl.TextScaled = true; tl.TextColor3 = Color3.new(1, 1, 1)
		tl.Text = bd.name .. "\nUNCLAIMED"

		ActiveEvent.beacons[bd.id] = {
			id = bd.id, name = bd.name, tier = bd.tier, pos = pos,
			ownerId = nil, ownerName = nil, progress = 0, contesterId = nil,
			cashPerTick = bd.cashPerTick, gemChance = bd.gemChance, gemAmount = bd.gemAmount or 1.0,
			part = ring, lbl = tl, payAcc = 0,
		}
	end
end
_G.RebindEventsToWorld = rebindBeacons

local STORMS: { Storm } = {
	{ id = "cash_low", label = "2x Cash (T1-T3)",     cash = 2.0, cMin = 1, cMax = 3, gem = 1.0, gMin = 1, gMax = 5, col = Color3.fromRGB(118, 242, 174) },
	{ id = "gem_high", label = "2x Gems (T3-T5)",     cash = 1.0, cMin = 1, cMax = 5, gem = 2.0, gMin = 3, gMax = 5, col = Color3.fromRGB(248, 218, 108) },
}

local function triggerRandomStorm()
	local s = STORMS[math.random(1, #STORMS)]
	ActiveEvent.stormId = s.id; ActiveEvent.stormLabel = s.label
	ActiveEvent.stormCashMult = s.cash; ActiveEvent.stormCashMin = s.cMin; ActiveEvent.stormCashMax = s.cMax
	ActiveEvent.stormGemMult = s.gem; ActiveEvent.stormGemMin = s.gMin; ActiveEvent.stormGemMax = s.gMax
	local now = os.clock()
	ActiveEvent.stormEndsAt = now + GameConfig.EVENTS.STORM_DURATION
	reconcileStorm(now)
	RareAlertRE:FireAllClients("EVENT: " .. s.label .. " (" .. GameConfig.EVENTS.STORM_DURATION .. "s)!", s.col)
end
_G.TriggerRandomStorm = triggerRandomStorm

if eventGlobals.CurrentWorld then rebindBeacons() end

task.spawn(function()
	local nextStorm = os.clock() + 35
	local nextSurge = os.clock() + 55
	while true do
		task.wait(1.0)
		local now = os.clock()
		local cw = eventGlobals.CurrentWorld
		reconcileStorm(now)
		if ActiveEvent.surgeActive and now >= (ActiveEvent.surgeExpiresAt or math.huge) then
			ActiveEvent.surgeActive = false
			local expiredPart = surgePart
			if expiredPart then expiredPart:Destroy(); surgePart = nil end
			surgeDamage = {}
		end
		if not ActiveEvent.stormId and now >= nextStorm then
			triggerRandomStorm(); nextStorm = now + GameConfig.EVENTS.STORM_INTERVAL
		end
		if not ActiveEvent.surgeActive and now >= nextSurge then
			spawnCoreSurge(nil); nextSurge = now + GameConfig.EVENTS.CORE_SURGE_INTERVAL
		end

		if ActiveEvent.surgeActive and ActiveEvent.surgePos then
			for _, plr in ipairs(Players:GetPlayers()) do
				local ch = plr.Character
				local hrp = ch and (ch:FindFirstChild("HumanoidRootPart") :: BasePart?)
				local hum = ch and (ch:FindFirstChildOfClass("Humanoid") :: Humanoid?)
				local states = eventGlobals.TycoonState
				local st = states and states[plr.UserId]
				local surgePos = ActiveEvent.surgePos
				if hrp and hum and hum.Health > 0 and st and surgePos and (hrp.Position - surgePos).Magnitude <= 28 then
					damageSurge(st, 28 + (st.flowStacks or 0) * 4)
				end
			end
		end

		for _, bc in pairs(ActiveEvent.beacons) do
			local isGuardianAlive = eventGlobals.IsGuardianAlive
			local guardUp = isGuardianAlive and isGuardianAlive(bc.tier)
			local inside: { { id: number, st: EventOwner } } = {}
			for _, plr in ipairs(Players:GetPlayers()) do
				local ch = plr.Character
				local hrp = ch and (ch:FindFirstChild("HumanoidRootPart") :: BasePart?)
				local hum = ch and (ch:FindFirstChildOfClass("Humanoid") :: Humanoid?)
				local states = eventGlobals.TycoonState
				local st = states and states[plr.UserId]
				if hrp and hum and hum.Health > 0 and st and (Vector3.new(hrp.Position.X - bc.pos.X, 0, hrp.Position.Z - bc.pos.Z)).Magnitude <= 24 and math.abs(hrp.Position.Y - bc.pos.Y) <= 18 then
					table.insert(inside, { id = plr.UserId, st = st })
				end
			end
			if #inside == 1 and not guardUp then
				local c = inside[1]
				if bc.ownerId ~= c.id then
					if bc.contesterId == c.id then
						bc.progress = math.min(GameConfig.EVENTS.BEACON_CAPTURE_SEC, bc.progress + 1.0)
					else bc.contesterId = c.id; bc.progress = 1.0 end
					if bc.progress >= GameConfig.EVENTS.BEACON_CAPTURE_SEC and canSettleReward(c.st) then
						-- A full deferred payout belongs to the preceding owner.
						if bc.payAcc >= GameConfig.EVENTS.BEACON_PAY_INTERVAL then bc.payAcc = 0 end
						bc.ownerId = c.id; bc.ownerName = c.st.ownerName; bc.progress = 0
						local tCol = c.st.baseFolder and c.st.baseFolder:GetAttribute("TeamColor")
						if typeof(tCol) == "Color3" and bc.part then bc.part.Color = tCol end
						RareAlertRE:FireAllClients(c.st.ownerName .. " captured " .. bc.name .. "!", Color3.fromRGB(255, 224, 82))
						local notifyQuest = eventGlobals.NotifyQuestEvent
						if notifyQuest then notifyQuest(c.st, "beacon_cap", 1) end
					end
				end
			elseif #inside == 0 then
				bc.progress = math.max(0, bc.progress - 0.5)
			end
			if bc.ownerId then
				local states = eventGlobals.TycoonState
				local ost = states and states[bc.ownerId]
				if not ost then
					bc.ownerId = nil; bc.ownerName = nil; bc.payAcc = 0
					if bc.part then bc.part.Color = GameConfig.WORLD_TIERS[bc.tier].color end
				else
					-- Hold one due payout until both economy operations are available.
					-- Do not accumulate unlimited backpay while the owner is invalid.
					bc.payAcc = math.min(GameConfig.EVENTS.BEACON_PAY_INTERVAL, bc.payAcc + 1.0)
					if bc.payAcc >= GameConfig.EVENTS.BEACON_PAY_INTERVAL then
						local addBalance = eventGlobals.AddBalance
						local addGemReward = eventGlobals.AddGemReward
						if addBalance and addGemReward and canSettleReward(ost) then
							local modCash = (cw and cw.modifier and cw.modifier.cashMult) or 1.0
							local modGem = (cw and cw.modifier and cw.modifier.gemMult) or 1.0
							local sCash, sGem = getStormMults(bc.tier)
							local shardMult = 1.0 + (ost.astralShards or 0) * (GameConfig.ECONOMY.SHARD_MULT or 0.5)
							local rawCash = bc.cashPerTick * shardMult * modCash * sCash
							local rawGems = (bc.gemAmount or 1.0) * modGem * sGem
							if rawCash >= 0 and rawGems >= 0 then
								addBalance(ost, "Cash", math.floor(math.min(rawCash, MAX_ACCOUNT_INTEGER)))
								if math.random() < bc.gemChance then
									addGemReward(ost, rawGems, false, 0)
								end
								bc.payAcc = 0
							end
						end
					end
				end
			end
			if bc.lbl then
				if bc.ownerName then
					bc.lbl.Text = string.format("%s\nOWNER: %s (+$%d/10s)", bc.name, bc.ownerName, bc.cashPerTick)
				elseif guardUp then
					local getGuardianRemaining = eventGlobals.GetGuardianRemaining
					local remSh = (getGuardianRemaining and getGuardianRemaining(bc.tier)) or 0
					bc.lbl.Text = string.format("%s\nBREAK %d SHARDS FIRST!", bc.name, math.max(1, remSh))
				elseif bc.progress > 0 then
					bc.lbl.Text = string.format("%s\nCAPTURING %.0f%%", bc.name, (bc.progress / GameConfig.EVENTS.BEACON_CAPTURE_SEC) * 100)
				else
					bc.lbl.Text = bc.name .. "\nSTAND TO CAPTURE"
				end
			end
		end

		local rem = ActiveEvent.stormId and math.max(0, math.floor(ActiveEvent.stormEndsAt - now)) or 0
		local swapRem = cw and math.max(0, math.floor(cw.nextSwapAt - now)) or 0
		local stormLabelBase = ActiveEvent.stormId and (ActiveEvent.stormLabel .. " · " .. rem .. "s") or "Clear Skies"
		EventSyncRE:FireAllClients({
			stormLabel = stormLabelBase,
			stormLabelBase = stormLabelBase,
			surgeText = ActiveEvent.surgeActive and string.format("Core Surge T%d · %d HP", ActiveEvent.surgeTier, math.ceil(ActiveEvent.surgeHP)) or "",
			surgePos = ActiveEvent.surgeActive and ActiveEvent.surgePos or nil,
			beaconT3 = ActiveEvent.beacons.beacon_t3 and ActiveEvent.beacons.beacon_t3.ownerName or nil,
			beaconT5 = ActiveEvent.beacons.beacon_t5 and ActiveEvent.beacons.beacon_t5.ownerName or nil,
			worldName = cw and cw.name or "Uncharted Skies",
			worldMod = cw and cw.modifier and cw.modifier.label or "",
			swapRem = swapRem,
		})
	end
end)
