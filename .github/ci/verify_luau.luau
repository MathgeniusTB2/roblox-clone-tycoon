-- Headless deterministic checks for the offline CI gate. No Roblox Studio claim.
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local serde = require("@lune/serde")
local process = require("@lune/process")

local function filesUnder(root: string): {string}
    local out = {}
    local function visit(path: string)
        for _, name in ipairs(fs.readDir(path)) do
            local child = path .. "/" .. name
            if fs.isDir(child) then
                visit(child)
            elseif name:sub(-5) == ".luau" then
                table.insert(out, child)
            end
        end
    end
    visit(root)
    table.sort(out)
    return out
end

local function compile(path: string)
    -- Explicitly compile every source, including Roblox-only scripts that
    -- cannot be executed headlessly. A Rojo build alone does not do this.
    return luau.load(fs.readFile(path), {debugName = path})
end

local function loadDataModule(path: string)
    -- Policies and block packs are self-contained data modules. Prevent them
    -- from importing Lune I/O process modules through the verifier.
    return luau.load(fs.readFile(path), {
        debugName = path,
        environment = {
            require = function()
                error("Module imports are not allowed in offline data verification")
            end,
        },
    })()
end

local function finite(x: any): boolean
    return type(x) == "number" and x == x and math.abs(x) < math.huge
end

local function triple(t: any): boolean
    return type(t) == "table" and #t == 3 and finite(t[1]) and finite(t[2]) and finite(t[3])
end

local sourceFiles = filesUnder("src")
assert(#sourceFiles > 0, "no Luau source files")
for _, path in ipairs(sourceFiles) do
    compile(path)
end
print(string.format("LUAU_COMPILE PASS: %d source files", #sourceFiles))

-- Cross-check real PolicyRunner numerics against reference vectors freshly
-- computed from baked checkpoints by the trusted main-branch Python exporter.
local refPath = process.env.PARITY_REF_FILE
assert(refPath and #refPath > 0, "PARITY_REF_FILE must point to trusted exporter output")
local refs = serde.decode("json", fs.readFile(refPath))
local Runner = loadDataModule("src/ReplicatedStorage/Shared/PolicyRunner.luau")
local remaining = {jumper = true, dasher = true, leaper = true, grappler = true, apex = true}
local maxErr = 0
local tolerance = 1e-5
assert(type(refs) == "table" and #refs == 5, "expected exactly five policy references")
for _, ref in ipairs(refs) do
    assert(remaining[ref.name], "unexpected or duplicate policy: " .. tostring(ref.name))
    remaining[ref.name] = nil
    local module = loadDataModule("src/ReplicatedStorage/Policies/" .. ref.name .. ".luau")
    local runner = Runner.new(module)
    assert(#ref.test_obs == runner.obsDim and #ref.ref_out == runner.actDim, ref.name .. ": invalid reference shape")
    local output = runner:infer(ref.test_obs, runner:createScratch())
    assert(type(output) == "table" and #output == #ref.ref_out, ref.name .. ": output shape")
    for i, expected in ipairs(ref.ref_out) do
        assert(finite(output[i]) and finite(expected), ref.name .. ": non-finite value")
        local err = math.abs(output[i] - expected)
        maxErr = math.max(maxErr, err)
        assert(err <= tolerance, string.format("%s policy parity error at action %d: %.9g", ref.name, i, err))
    end
end
assert(next(remaining) == nil, "missing expected policy")
print(string.format("POLICY_PARITY PASS: 5 networks, worst error %.9g", maxErr))

-- Execute every pure-data block pack. The existing Python validator checks
-- source structure, but can silently skip runtime validation without lua.
-- These bounds/port/socket/landing checks use the same conservative
-- axis-aligned approximation as that validator (not a Studio collision test).
local mats = {sand=1,wood=1,slate=1,metal=1,steel=1,gold=1,dark=1,
    stone=1,water=1,leaf=1,glass=1,lantern=1,accent=1,anchor=1}
local shapes = {Block=1,Cyl=1,Ball=1,Wedge=1}
local nonSolid = {water=1,leaf=1,glass=1,lantern=1,accent=1}
local ports = {{"N",0,-29},{"S",0,29},{"E",29,0},{"W",-29,0}}
local seen = {}
local presetCount = 0
local packCount = 0
for tier=1,5 do
    local tierPath = "src/ReplicatedStorage/Blocks/T" .. tier
    local paths = filesUnder(tierPath)
    assert(#paths > 0, tierPath .. ": missing block packs")
    for _, path in ipairs(paths) do
        local pack = loadDataModule(path)
        assert(type(pack) == "table" and #pack > 0, path .. ": empty or invalid pack")
        packCount += 1
        for _, block in ipairs(pack) do
            assert(type(block) == "table" and type(block.id) == "string" and #block.id > 0, path .. ": invalid block id")
            local id = path .. ":" .. block.id
            assert(not seen[block.id], id .. ": globally duplicate id")
            seen[block.id] = true
            presetCount += 1
            assert(block.tier == tier, id .. ": tier mismatch")
            assert(type(block.parts) == "table" and #block.parts >= 12 and #block.parts <= 95, id .. ": invalid part count")
            local colliders = {}
            for i, part in ipairs(block.parts) do
                local label = id .. ": part " .. i
                assert(type(part) == "table" and triple(part.sz) and triple(part.p), label .. ": invalid vectors")
                assert(mats[part.m] and shapes[part.s or "Block"], label .. ": invalid material/shape")
                if part.r ~= nil then
                    assert(triple(part.r), label .. ": invalid rotation")
                end
                local sx, sy, sz = table.unpack(part.sz)
                local px, py, pz = table.unpack(part.p)
                assert(sx > 0 and sy > 0 and sz > 0, label .. ": nonpositive size")
                assert(math.abs(px) <= 40 and math.abs(pz) <= 40 and py >= -18 and py <= 56, label .. ": position out of bounds")
                if part.c ~= false and not nonSolid[part.m] then
                    table.insert(colliders, {px-sx/2,py-sy/2,pz-sz/2,px+sx/2,py+sy/2,pz+sz/2,part.m})
                end
            end
            local function hasGround(x: number, y: number, z: number, tol: number): boolean
                for _, b in ipairs(colliders) do
                    if x >= b[1]-1.2 and x <= b[4]+1.2 and z >= b[3]-1.2 and z <= b[6]+1.2
                        and math.abs(b[5]-y) <= tol then
                        return true
                    end
                end
                return false
            end
            local function blocked(x: number,z: number): boolean
                for _, b in ipairs(colliders) do
                    if b[7] ~= "anchor" and b[5] > 1.2 and b[2] < 10
                        and x >= b[1]+0.4 and x <= b[4]-0.4 and z >= b[3]+0.4 and z <= b[6]-0.4 then
                        return true
                    end
                end
                return false
            end
            for _, port in ipairs(ports) do
                assert(hasGround(port[2],0,port[3],1.8), id .. ": missing ground at " .. port[1])
                assert(not blocked(port[2],port[3]), id .. ": blocked " .. port[1])
            end
            assert(type(block.sockets) == "table" and #block.sockets >= 1, id .. ": no sockets")
            for i, socket in ipairs(block.sockets) do
                assert(triple(socket) and hasGround(socket[1],socket[2]-0.2,socket[3],1.8), id .. ": unsupported socket " .. i)
            end
            assert(triple(block.landing) and hasGround(block.landing[1],block.landing[2]-1,block.landing[3],2.2), id .. ": unsupported landing")
        end
    end
end
print(string.format("BLOCK_RUNTIME PASS: %d packs, %d unique presets (axis-aligned support approximation)", packCount, presetCount))
