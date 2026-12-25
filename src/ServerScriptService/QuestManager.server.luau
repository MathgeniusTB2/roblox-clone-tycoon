--!strict
-- Apex Clone Tycoon v2: 3-Slot Rolling Mini-Quests (supports explore_blk + bank_streak!)

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local GameConfig = require(ReplicatedStorage.Shared.GameConfig)

local remotes = ReplicatedStorage:FindFirstChild("Remotes") or Instance.new("Folder", ReplicatedStorage)
remotes.Name = "Remotes"
local QuestSyncRE = remotes:FindFirstChild("QuestSync") or Instance.new("RemoteEvent", remotes)
QuestSyncRE.Name = "QuestSync"
local ClaimPopRE = remotes:FindFirstChild("ClaimPop") or Instance.new("RemoteEvent", remotes)
ClaimPopRE.Name = "ClaimPop"

local function rollQuest(st, usedKinds)
	local unbought = 0
	if st and st.ownedPads then
		for _, d in ipairs(GameConfig.BASE_PADS) do
			if not st.ownedPads[d.id] then unbought += 1 end
		end
	end
	local pTier = _G.GetMaxPlayerTier and _G.GetMaxPlayerTier(st) or 1
	local cTier = _G.GetMaxCloneTier and _G.GetMaxCloneTier(st) or 1
	local pool = {}
	for _, q in ipairs(GameConfig.QUEST_POOL) do
		local okBuy = (q.kind ~= "buy_pad") or (unbought >= 2)
		local eligTier = q.hybrid and math.max(pTier, cTier) or pTier
		local okTier = (eligTier >= (q.minTier or 1))
		if not usedKinds[q.kind] and okBuy and okTier then table.insert(pool, q) end
	end
	if #pool == 0 then pool = GameConfig.QUEST_POOL end
	local tpl = pool[math.random(1, #pool)]
	local goal = tpl.goal
	local label = tpl.label
	local targetTier = math.min(5, math.max(1, tpl.hybrid and math.max(pTier, cTier) or pTier))
	if tpl.kind == "clear_tier" then
		label = string.format(tpl.label, goal, targetTier)
	elseif tpl.kind == "bank_streak" then
		label = string.format(tpl.label, goal * 1.0)
	elseif label:find("%%d") then
		label = string.format(tpl.label, goal)
	end
	local baseCash = GameConfig.ECONOMY.ROOM_CLEAR_CASH[targetTier] or 60
	local baseGems = GameConfig.ECONOMY.ROOM_CLEAR_GEMS[targetTier] or 0
	return {
		kind = tpl.kind, label = label, targetTier = targetTier,
		prog = 0, goal = goal,
		rewardCash = math.floor(baseCash * (tpl.cashMult or 2.0)),
		rewardGems = math.max(tpl.minGems or 1, math.floor(baseGems * (tpl.gemMult or 1.0) + 0.5)),
	}
end

local function ensureQuests(st)
	if not st.quests then st.quests = {} end
	local used = {}
	for _, q in ipairs(st.quests) do used[q.kind] = true end
	while #st.quests < 3 do
		local nq = rollQuest(st, used)
		used[nq.kind] = true
		table.insert(st.quests, nq)
	end
end

local function pushQuests(st)
	if st.isVirtual or not st.player or not st.player.Parent then return end
	local out = {}
	for _, q in ipairs(st.quests or {}) do
		table.insert(out, { label = q.label, prog = q.prog, goal = q.goal, cash = q.rewardCash, gems = q.rewardGems })
	end
	QuestSyncRE:FireClient(st.player, out)
end

_G.NotifyQuestEvent = function(st, kind, val, tierOpt)
	if not st then return end
	ensureQuests(st)
	local changed = false
	for i = #st.quests, 1, -1 do
		local q = st.quests[i]
		local match = (q.kind == kind)
		if kind == "clear_tier" and match then
			match = (tierOpt == nil) or (tierOpt >= q.targetTier)
		end
		if match then
			if kind == "flow_chain" or kind == "bank_streak" then
				q.prog = math.max(q.prog, val or 0)
			else
				q.prog += (val or 1)
			end
			changed = true
			if q.prog >= q.goal then
				local shardMult = 1.0 + (st.astralShards or 0) * (GameConfig.ECONOMY.SHARD_MULT or 0.5)
				local payCash = math.floor(q.rewardCash * shardMult)
				local payGems = q.rewardGems
				if _G.AddBalance then
					_G.AddBalance(st, "Cash", payCash)
					if _G.AddGemReward then payGems = _G.AddGemReward(st, q.rewardGems, false, 0) end
				end
				if not st.isVirtual and st.player and st.player.Parent then
					ClaimPopRE:FireClient(st.player, "QUEST: " .. q.label, payCash, payGems, Color3.fromRGB(98, 255, 162))
				end
				table.remove(st.quests, i)
			end
		end
	end
	if changed then ensureQuests(st); pushQuests(st) end
end

task.spawn(function()
	while true do
		task.wait(2.5)
		local ts = _G.TycoonState
		if ts then
			for _, st in pairs(ts) do
				ensureQuests(st)
				pushQuests(st)
			end
		end
	end
end)
