--!native
--!optimize 2
-- Zero-allocation Luau buffer MLP inference engine for pre-trained RL clone policies.
-- Runs cleanly in Roblox (with native buffer library + Parallel Luau Actors)
-- and also accepts a pure-Lua buffer shim for offline parity testing!

local PolicyRunner = {}
PolicyRunner.__index = PolicyRunner

local B64_MAP = {}
do
	local chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
	for i = 1, #chars do
		B64_MAP[string.byte(chars, i)] = i - 1
	end
end

-- Fast pure-Luau Base64 -> buffer decoder (runs once per policy at server start)
local function decodeBase64ToBuffer(b64, expectedBytes)
	local buf = buffer.create(expectedBytes)
	local out = 0
	local len = #b64
	local i = 1
	while i <= len and out < expectedBytes do
		local c1 = B64_MAP[string.byte(b64, i)] or 0
		local c2 = B64_MAP[string.byte(b64, i + 1)] or 0
		local b3 = string.byte(b64, i + 2)
		local b4 = string.byte(b64, i + 3)
		local c3 = b3 and B64_MAP[b3] or nil
		local c4 = b4 and B64_MAP[b4] or nil
		local n = c1 * 262144 + c2 * 4096 + (c3 or 0) * 64 + (c4 or 0)
		buffer.writeu8(buf, out, math.floor(n / 65536) % 256)
		out = out + 1
		if c3 and out < expectedBytes then
			buffer.writeu8(buf, out, math.floor(n / 256) % 256)
			out = out + 1
		end
		if c4 and out < expectedBytes then
			buffer.writeu8(buf, out, n % 256)
			out = out + 1
		end
		i = i + 4
	end
	return buf
end

local function tanhClamped(x)
	if x > 5.0 then x = 5.0 elseif x < -5.0 then x = -5.0 end
	local e = math.exp(2.0 * x)
	return (e - 1.0) / (e + 1.0)
end

function PolicyRunner.new(policyData)
	local self = setmetatable({}, PolicyRunner)
	local obsDim = policyData.obsDim
	local hDim = policyData.hDim
	local actDim = policyData.actDim
	self.name = policyData.name
	self.obsDim = obsDim
	self.hDim = hDim
	self.actDim = actDim
	self.actionMask = policyData.actionMask

	-- Byte offsets inside the contiguous float32 buffer (pre-baked r_std!)
	self.offMean = 0
	self.offStd = self.offMean + obsDim * 4
	self.offW1 = self.offStd + obsDim * 4
	self.offB1 = self.offW1 + hDim * obsDim * 4
	self.offW2 = self.offB1 + hDim * 4
	self.offB2 = self.offW2 + hDim * hDim * 4
	self.offWm = self.offB2 + hDim * 4
	self.offBm = self.offWm + actDim * hDim * 4

	self.weights = decodeBase64ToBuffer(policyData.b64, policyData.floatCount * 4)
	return self
end

-- Create reusable per-clone scratch buffers (zero GC allocations in hot loop!)
function PolicyRunner:createScratch()
	return {
		xn = buffer.create(self.obsDim * 4),
		h1 = buffer.create(self.hDim * 4),
		h2 = buffer.create(self.hDim * 4),
		out = buffer.create(self.actDim * 4),
	}
end

-- Exact forward pass: Normalizer -> Linear(OBS,H) -> SiLU -> Linear(H,H) -> SiLU -> Linear(H,ACT) -> tanh
-- obs: 1-indexed array or float32 buffer of length obsDim
-- outTbl: optional 1-indexed table filled with ACT=8 floats in [-1, 1]
function PolicyRunner:infer(obs, scratch, outTbl, overrideMask)
	local w = self.weights
	local obsDim = self.obsDim
	local hDim = self.hDim
	local actDim = self.actDim
	local mask = overrideMask or self.actionMask

	local offMean = self.offMean
	local offStd = self.offStd
	local xn = scratch.xn
	local h1 = scratch.h1
	local h2 = scratch.h2
	local out = outTbl or {}

	-- 1. Normalize observations
	for c = 0, obsDim - 1 do
		local raw = (type(obs) == "table") and obs[c + 1] or buffer.readf32(obs, c * 4)
		local v = (raw - buffer.readf32(w, offMean + c * 4)) / buffer.readf32(w, offStd + c * 4)
		if v > 5.0 then v = 5.0 elseif v < -5.0 then v = -5.0 end
		buffer.writef32(xn, c * 4, v)
	end

	-- 2. Layer 1 + SiLU
	local offW1 = self.offW1
	local offB1 = self.offB1
	for r = 0, hDim - 1 do
		local s = buffer.readf32(w, offB1 + r * 4)
		local rowOff = offW1 + r * obsDim * 4
		for c = 0, obsDim - 1 do
			s = s + buffer.readf32(w, rowOff + c * 4) * buffer.readf32(xn, c * 4)
		end
		buffer.writef32(h1, r * 4, s / (1.0 + math.exp(-s)))
	end

	-- 3. Layer 2 + SiLU
	local offW2 = self.offW2
	local offB2 = self.offB2
	for r = 0, hDim - 1 do
		local s = buffer.readf32(w, offB2 + r * 4)
		local rowOff = offW2 + r * hDim * 4
		for c = 0, hDim - 1 do
			s = s + buffer.readf32(w, rowOff + c * 4) * buffer.readf32(h1, c * 4)
		end
		buffer.writef32(h2, r * 4, s / (1.0 + math.exp(-s)))
	end

	-- 4. Head + tanh + action mask
	local offWm = self.offWm
	local offBm = self.offBm
	for a = 0, actDim - 1 do
		local s = buffer.readf32(w, offBm + a * 4)
		local rowOff = offWm + a * hDim * 4
		for c = 0, hDim - 1 do
			s = s + buffer.readf32(w, rowOff + c * 4) * buffer.readf32(h2, c * 4)
		end
		local on = (a < 4)
			or (a == 4 and (mask % 4 >= 2))
			or (a == 5 and (mask % 8 >= 4))
			or (a == 6 and (mask % 16 >= 8))
			or (a == 7 and (mask % 32 >= 16))
		if on then
			out[a + 1] = tanhClamped(s)
		else
			out[a + 1] = -1.0
		end
	end
	return out
end

return PolicyRunner
