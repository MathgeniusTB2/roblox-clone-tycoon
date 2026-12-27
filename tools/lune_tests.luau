-- Pure Luau offline unit test suite (run via: lune run tools/lune_tests.luau)
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")

-- Minimal Roblox globals shim so shared pure-Luau modules execute headlessly in Lune
local Color3 = {}
Color3.__index = Color3
function Color3.fromRGB(r: number, g: number, b: number)
	return setmetatable({ R = r / 255, G = g / 255, B = b / 255 }, Color3)
end
function Color3.new(r: number?, g: number?, b: number?)
	return setmetatable({ R = r or 0, G = g or 0, B = b or 0 }, Color3)
end

local Vector3 = {}
Vector3.__index = Vector3
function Vector3.new(x: number?, y: number?, z: number?)
	local vx, vy, vz = x or 0, y or 0, z or 0
	return setmetatable({ X = vx, Y = vy, Z = vz, Magnitude = math.sqrt(vx * vx + vy * vy + vz * vz) }, Vector3)
end
Vector3.zero = Vector3.new(0, 0, 0)
Vector3.one = Vector3.new(1, 1, 1)

local Enum = setmetatable({}, {
	__index = function(_, enumName)
		return setmetatable({}, {
			__index = function(_, itemName)
				return enumName .. "." .. itemName
			end,
		})
	end,
})

local function loadModule(path: string, extraEnv: { [string]: any }?)
	local src = fs.readFile(path)
	local env: { [string]: any } = {
		Color3 = Color3,
		Vector3 = Vector3,
		Enum = Enum,
	}
	if extraEnv then
		for k, v in pairs(extraEnv) do
			env[k] = v
		end
	end
	local fn = luau.load(src, { debugName = path, environment = env })
	return fn()
end

local passed = 0
local function check(cond: boolean, msg: string)
	if not cond then
		error("FAIL: " .. msg, 2)
	end
	passed += 1
end

-- 1. GameConfig invariants
local GameConfig = loadModule("src/ReplicatedStorage/Shared/GameConfig.luau")
check(type(GameConfig) == "table", "GameConfig returned table")
check(#GameConfig.WORLD_TIERS == 5, "Expected 5 WORLD_TIERS")
local expectedY = { 24, 84, 152, 256, 404 }
for i = 1, 5 do
	check(GameConfig.WORLD_TIERS[i].y == expectedY[i], "Tier " .. i .. " y invariant")
end
check(GameConfig.PHYSICS.FIXED_DT == 0.02, "PHYSICS.FIXED_DT == 0.02 (50 Hz)")
check(GameConfig.PHYSICS.MAX_JUMPS == 2, "PHYSICS.MAX_JUMPS == 2")
check(#GameConfig.BASE_PADS >= 30, "BASE_PADS populated")

-- 2. PolicyRunner + all 5 baked RL policies
local PolicyRunner = loadModule("src/ReplicatedStorage/Shared/PolicyRunner.luau")
check(type(PolicyRunner) == "table" and type(PolicyRunner.new) == "function", "PolicyRunner.new exists")

local policyNames = { "jumper", "dasher", "leaper", "grappler", "apex" }
for _, name in ipairs(policyNames) do
	local pData = loadModule("src/ReplicatedStorage/Policies/" .. name .. ".luau")
	local runner = PolicyRunner.new(pData)
	local scratch = runner:createScratch()
	local obs = table.create(runner.obsDim, 0.0)
	local out = runner:infer(obs, scratch)
	check(type(out) == "table", "Policy " .. name .. " returned action table")
	for k, v in pairs(out) do
		if type(v) == "number" then
			check(v == v, "Policy " .. name .. " action[" .. tostring(k) .. "] is not NaN")
		end
	end
end

print(string.format("LUNE_TESTS PASS: %d assertions across GameConfig + PolicyRunner (5 RL policies)", passed))
-- Trusted relative imports resolve beside this test file (the base/main
-- checkout in CI), while the modules intentionally read candidate src/ from
-- the current working directory. Any assertion/changed source boundary fails CI.
assert(require("./qa/gameplay_qa") == true)
assert(require("./qa/motion_stress") == true)

process.exit(0)
