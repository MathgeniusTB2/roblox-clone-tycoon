-- Reproducible native-vector numerical stress of the production MotionController
-- and five baked policies. Simplified raycasts/floor/wall integration; this is
-- not Roblox solver, live character, UI, animation, or gameplay proof.
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local rb = require("@lune/roblox")
local V, C = rb.Vector3, rb.CFrame
local function noImports()
    error("QA data modules cannot import host modules")
end
local cfg = luau.load(fs.readFile("src/ReplicatedStorage/Shared/GameConfig.luau"), {
    environment = { Vector3 = V, Color3 = rb.Color3, Enum = rb.Enum, require = noImports },
    debugName = "candidate GameConfig",
})()
local P = cfg.PHYSICS
local DT = P.FIXED_DT
local world = { Gravity = 196.2, gaps = false, anchors = true }

-- Deterministic geometry: floor with holes, boundary walls and three elevated
-- anchors. Intersect ray segments analytically, returning the nearest hit.
local function floorAt(x, z)
    return not world.gaps or math.abs(x) < 14 or (math.floor((x + 60) / 12) + math.floor((z + 60) / 12)) % 4 ~= 0
end
function world:Raycast(origin, direction)
    local bestT, best = math.huge, nil
    local function hit(t, normal)
        if t >= 0 and t <= 1 and t < bestT then
            bestT = t
            best = { Position = origin + direction * t, Normal = normal }
        end
    end
    if direction.Y < 0 and origin.Y >= 0 then
        local t = -origin.Y / direction.Y
        local p = origin + direction * t
        if floorAt(p.X, p.Z) then hit(t, V.yAxis) end
    end
    for _, wall in ipairs({-60, 60}) do
        if math.abs(direction.X) > 1e-8 then
            local t = (wall - origin.X) / direction.X
            local p = origin + direction * t
            if p.Y >= 0 and p.Y <= 70 and math.abs(p.Z) <= 60 then hit(t, V.new(-math.sign(wall), 0, 0)) end
        end
        if math.abs(direction.Z) > 1e-8 then
            local t = (wall - origin.Z) / direction.Z
            local p = origin + direction * t
            if p.Y >= 0 and p.Y <= 70 and math.abs(p.X) <= 60 then hit(t, V.new(0, 0, -math.sign(wall))) end
        end
    end
    if world.anchors and direction.Magnitude > 5 then
        for _, center in ipairs({V.new(0, 18, 25), V.new(25, 35, 0), V.new(-22, 50, -25)}) do
            local q = origin - center
            local b, aa, cc = q:Dot(direction), direction:Dot(direction), q:Dot(q) - 4
            local discriminant = b * b - aa * cc
            if discriminant >= 0 then
                local t = (-b - math.sqrt(discriminant)) / aa
                if t >= 0 and t <= 1 then hit(t, (origin + direction * t - center).Unit) end
            end
        end
    end
    return best
end
local function loadModule(path, env)
    return luau.load(fs.readFile(path), { environment = env, debugName = path })()
end
local configModule = {}
local Motion = loadModule("src/ReplicatedStorage/Shared/MotionController.luau", {
    Vector3 = V, CFrame = C, workspace = world,
    script = { Parent = { GameConfig = configModule } },
    require = function(module)
        assert(module == configModule, "Unexpected motion module import")
        return cfg
    end,
})
local Runner = loadModule("src/ReplicatedStorage/Shared/PolicyRunner.luau", { require = noImports })

local function makeRoot(pos)
    local data = { Position = pos, CFrame = C.new(pos), AssemblyLinearVelocity = V.zero, AssemblyMass = 1, snaps = 0 }
    local force = { Force = V.zero, Enabled = true }
    data.FindFirstChild = function(_, name) return if name == "MotionAntiGrav" then force else nil end
    return setmetatable({}, {
        __index = data,
        __newindex = function(_, k, v)
            data[k] = v
            if k == "CFrame" then data.Position = v.Position; data.snaps += 1
            elseif k == "Position" then data.CFrame = C.new(v) end
        end,
    })
end
local function rng(seed)
    local state = seed
    return function()
        state = (state * 48271) % 2147483647
        return state / 2147483647
    end
end
local function finite(x) return x == x and math.abs(x) < 1e12 end
local assertions = 0
local function check(ok, where)
    assert(ok, where)
    assertions += 1
end
local function advance(root, feet, dt)
    -- Simple floor/wall clamp, deliberately not an actual Roblox solver.
    local v = root.AssemblyLinearVelocity
    local p = root.Position + v * dt
    if p.Y < feet and floorAt(p.X, p.Z) then p = V.new(p.X, feet, p.Z); v = V.new(v.X, 0, v.Z) end
    if math.abs(p.X) > 58.5 and p.Y < 70 then p = V.new(math.clamp(p.X, -58.5, 58.5), p.Y, p.Z); v = V.new(0, v.Y, v.Z) end
    if math.abs(p.Z) > 58.5 and p.Y < 70 then p = V.new(p.X, p.Y, math.clamp(p.Z, -58.5, 58.5)); v = V.new(v.X, v.Y, 0) end
    root.Position = p
    root.AssemblyLinearVelocity = v
end
-- Positive functionality checks, not merely bounds on invalid behavior. Use
-- trained clone conventions here (human input/Studio has a separate test).
local function action(fwd, strafe, jump, dash, leap, grapple)
    return { fwd or 0, strafe or 0, 0, 0, jump and 1 or -1,
        dash and 1 or -1, leap and 1 or -1, grapple and 1 or -1 }
end
local idle = action()
local feet = 1.5
local function fixture(name, pos, yaw, pitch)
    local arch = assert(cfg.ARCHETYPES[name], "Missing fixture archetype: " .. name)
    local root = makeRoot(pos)
    local st = Motion.newState(pos, pos + V.new(0, 4, 20), {
        mask = arch.mask, feetOffsetStuds = feet, dashCancel = arch.dashCancel,
        grappleResetLeap = arch.grappleResetLeap, grappleDist = arch.grappleDist,
        grappleAccel = arch.grappleAccel, dashCd = arch.dashCd,
    })
    st.yawDeg, st.pitchDeg = yaw or 0, pitch or 0
    st.isGrounded = pos.Y <= feet + .05
    return st, root
end
local function tick(st, root, act)
    Motion.stepTick(st, act, root, {}, { skipYawPitch = true })
end
local function recentFrame(st)
    local out = {}
    for i = P.OBS_DIM - P.FRAME_OBS + 1, P.OBS_DIM do table.insert(out, st.obs[i]) end
    return out
end
local function frameChanged(a, b)
    for i = 1, #a do if math.abs(a[i] - b[i]) > 1e-5 then return true end end
    return false
end
local function snapshotObs(st)
    local copy = {}
    for i = 1, P.OBS_DIM do copy[i] = st.obs[i] end
    return copy
end
local function observe(st)
    -- Trained layout contract: goal direction/magnitude, quaternion, velocity,
    -- delta velocity, then capability flags. Verify values and FIFO history,
    -- not just any nonzero component or an arbitrary changed counter.
    local before, oldVel = snapshotObs(st), st.oldVel
    Motion.pushObs(st, {})
    for i = 1, P.OBS_DIM - P.FRAME_OBS do
        check(math.abs(st.obs[i] - before[i + P.FRAME_OBS]) < 1e-6, "MOTION_ACTIVITY observation history did not shift")
    end
    local frame = recentFrame(st)
    local goalDelta = st.goal - V.new(st.pos.X, st.pos.Y + P.BASE_OFFSET_Y, st.pos.Z)
    local function tuple(offset, vec, norm, label)
        local length = vec.Magnitude
        local unit = if length > 1e-5 then vec / length else V.zero
        local actual = V.new(frame[offset], frame[offset + 1], frame[offset + 2])
        check((actual - unit).Magnitude < 1e-4 and math.abs(frame[offset + 3] - (if length > 1e-5 then length / norm else 0)) < 1e-5,
            "MOTION_ACTIVITY incorrect observation " .. label)
    end
    tuple(1, goalDelta, P.NORM_DIST, "goal")
    -- Quaternion components are part of the trained observation layout. Build
    -- the expected yaw-then-pitch rotation from independent half-angle terms;
    -- signed components matter to the baked policies, not just orientation.
    local y, x = math.rad(st.yawDeg) / 2, math.rad(st.pitchDeg) / 2
    local expected = {math.cos(y)*math.sin(x), math.sin(y)*math.cos(x), -math.sin(y)*math.sin(x), math.cos(y)*math.cos(x)}
    for i = 1, 4 do check(math.abs(frame[4+i] - expected[i]) < 1e-5, "MOTION_ACTIVITY incorrect orientation quaternion") end
    tuple(9, st.vel, P.VEL_LIMIT, "velocity")
    tuple(13, st.vel - oldVel, 2 * P.VEL_LIMIT, "delta velocity")
    check(frame[17] == (st.isGrounded and 1 or 0), "MOTION_ACTIVITY grounded observation stale")
    check(frame[18] == ((bit32.band(st.mask, 2) ~= 0 and st.remainingJumps > 0 and st.jumpTimer <= 0) and 1 or 0), "MOTION_ACTIVITY jump observation stale")
    check(frame[20] == (st.dashDurTimer > 0 and 1 or 0), "MOTION_ACTIVITY dash observation stale")
    check(frame[23] == ((bit32.band(st.mask, 8) ~= 0 and not st.hasLeapt) and 1 or 0), "MOTION_ACTIVITY leap observation stale")
    check(frame[25] == (st.isGrappling and 1 or 0), "MOTION_ACTIVITY grapple observation stale")
    check((st.oldVel - st.vel).Magnitude < 1e-4, "MOTION_ACTIVITY observation velocity not updated")
    return frame
end
world.gaps, world.anchors = false, false
local function yawDelta(a, b) return (a - b + 180) % 360 - 180 end
-- Non-skip mode is the trained clone's actual rotation path. Test both axes
-- separately from translation, at wrap and clamp edges and intermediate poses.
-- Rate comes from the RL configuration, with the existing trained pitch limits.
local turnStep = P.ROTATE_SPEED * DT
for _, yaw0 in ipairs({1, 72, 359}) do
    for _, pitch0 in ipairs({-88, -25, 0, 41, 88}) do
        for _, sign in ipairs({-1, 1}) do
            local s, r = fixture("jumper", V.new(0, feet, 0), yaw0, pitch0)
            local before = observe(s)
            local a = action(); a[3] = sign; a[4] = sign
            Motion.stepTick(s, a, r, {}, nil)
            local yawWant = (yaw0 + sign * turnStep) % 360
            local pitchWant = math.clamp(pitch0 - sign * turnStep, -89, 89)
            check(s.yawDeg >= 0 and s.yawDeg < 360 and math.abs(yawDelta(s.yawDeg, yawWant)) < 1e-4,
                "MOTION_ACTIVITY signed yaw update/wrap missing")
            check(math.abs(s.pitchDeg - pitchWant) < 1e-4, "MOTION_ACTIVITY signed pitch update/clamp missing")
            local after = observe(s)
            local turnChanged = false
            for i = 5, 8 do if math.abs(before[i] - after[i]) > 1e-5 then turnChanged = true end end
            check(turnChanged, "MOTION_ACTIVITY orientation observation frozen")
            -- Human skip path must leave the camera-owned orientation intact.
            tick(s, r, a)
            check(math.abs(yawDelta(s.yawDeg, yawWant)) < 1e-4 and math.abs(s.pitchDeg - pitchWant) < 1e-4,
                "MOTION_ACTIVITY skipYawPitch changed camera orientation")
        end
    end
end
for _, yaw in ipairs({0, 90, 180, 270}) do
    local angle = math.rad(yaw)
    local forward = V.new(math.sin(angle), 0, math.cos(angle))
    -- Original trained RL right-vector convention, intentionally not human strafe.
    local strafe = V.new(math.cos(angle), 0, -math.sin(angle))
    for _, axis in ipairs({"forward", "strafe"}) do
        for _, sign in ipairs({-1, 1}) do
            local s, r = fixture("jumper", V.new(0, feet, 0), yaw)
            local p0, before = r.Position, recentFrame(s)
            local a = if axis == "forward" then action(sign, 0) else action(0, sign)
            local expected = (if axis == "forward" then forward else strafe) * sign
            for _ = 1, 5 do tick(s, r, a); advance(r, feet, DT) end
            check(s.vel:Dot(expected) > 0.01 and r.AssemblyLinearVelocity:Dot(expected) > 0.01,
                string.format("MOTION_ACTIVITY forward/strafe velocity missing: yaw=%d axis=%s sign=%d", yaw, axis, sign))
            check((r.Position - p0):Dot(expected) > 0.001, "MOTION_ACTIVITY applied movement frozen")
            local frame = observe(s)
            check(frameChanged(before, frame), "MOTION_ACTIVITY recent observation frame frozen")
            -- Change the actual goal too; value-level assertions distinguish
            -- a frozen goal tuple from a functioning velocity/flag update.
            s.goal += V.new(5, 2, -7) * cfg.STUDS_TO_M
            local nextFrame = observe(s)
            check(math.abs(nextFrame[4] - frame[4]) > 1e-5 or (V.new(nextFrame[1],nextFrame[2],nextFrame[3]) - V.new(frame[1],frame[2],frame[3])).Magnitude > 1e-5,
                "MOTION_ACTIVITY goal observation frozen")
        end
    end
end

local jump, jumpRoot = fixture("jumper", V.new(0, feet, 0), 0)
local initialJumps = jump.remainingJumps
check(initialJumps > 0, "MOTION_ACTIVITY fixture has no jump resource")
tick(jump, jumpRoot, action(0, 0, true))
check(jump.jumpFires == 1 and jump.remainingJumps == initialJumps - 1 and jump.jumpTimer > 0, "MOTION_ACTIVITY owned jump did not fire/spend resource")
check(jump.vel.Y > 0.1 and jumpRoot.AssemblyLinearVelocity.Y > 0.1, "MOTION_ACTIVITY jump did not lift")
observe(jump)
advance(jumpRoot, feet, DT)
check(jumpRoot.Position.Y > feet + .001, "MOTION_ACTIVITY jump displacement frozen")
for _ = 1, 250 do tick(jump, jumpRoot, idle); advance(jumpRoot, feet, DT) end
check(jump.isGrounded and jump.remainingJumps == jump.maxJumps and jump.jumpTimer <= 1e-5, "MOTION_ACTIVITY landing did not restore jumps")

for _, yaw in ipairs({0, 90, 180, 270}) do
    local dash, root = fixture("dasher", V.new(0, 100, 0), yaw, 0)
    local angle = math.rad(yaw)
    local forward = V.new(math.sin(angle), 0, math.cos(angle))
    local p0 = root.Position
    tick(dash, root, action(0, 0, false, true))
    check(dash.dashFires == 1 and dash.dashDurTimer > 0 and not dash.gravityEnabled and not dash.checkForGround,
        "MOTION_ACTIVITY owned dash did not fire / enter zero-g state")
    check(dash.vel:Dot(forward) > 0.1 and root.AssemblyLinearVelocity:Dot(forward) > 0.1, "MOTION_ACTIVITY dash velocity missing")
    observe(dash)
    advance(root, feet, DT)
    check((root.Position - p0):Dot(forward) > .001, "MOTION_ACTIVITY dash displacement frozen")
    local count = 0
    while dash.dashDurTimer > 0 and count < 100 do tick(dash, root, idle); advance(root, feet, DT); count += 1 end
    check(dash.dashDurTimer <= 0 and dash.gravityEnabled and dash.checkForGround and dash.dashCdTimer > 0, "MOTION_ACTIVITY dash did not complete and enter cooldown")
    tick(dash, root, action(0, 0, false, true))
    check(dash.dashFires == 1, "MOTION_ACTIVITY dash cooldown did not block immediate repeat")
end

local leap, leapRoot = fixture("leaper", V.new(0, 80, 0), 0, 0)
local leapY = leapRoot.Position.Y
tick(leap, leapRoot, action(0, 0, false, false, true))
check(leap.leapFires == 1 and leap.hasLeapt and leap.gravityEnabled, "MOTION_ACTIVITY owned leap did not fire / consume resource")
check(leap.vel.Y > .1 and leapRoot.AssemblyLinearVelocity.Y > .1, "MOTION_ACTIVITY leap vertical velocity missing")
observe(leap)
advance(leapRoot, feet, DT)
check(leapRoot.Position.Y > leapY + .001, "MOTION_ACTIVITY leap displacement frozen")
tick(leap, leapRoot, action(0, 0, false, false, true))
check(leap.leapFires == 1 and leap.hasLeapt, "MOTION_ACTIVITY leap reused while still airborne")
for _ = 1, 500 do tick(leap, leapRoot, idle); advance(leapRoot, feet, DT) end
check(leap.isGrounded and not leap.hasLeapt, "MOTION_ACTIVITY landing did not restore leap")

-- Aim the trained grapple directly at a known sphere in the test geometry.
world.anchors = true
local grap, grapRoot = fixture("apex", V.new(0, 16, 0), 0, 0)
local origin = grapRoot.Position - V.new(0, feet + P.BASE_OFFSET_Y * cfg.M_TO_STUDS, 0)
local delta = V.new(0, 18, 25) - origin
local dir = delta.Unit
grap.yawDeg, grap.pitchDeg = math.deg(math.atan2(dir.X, dir.Z)), -math.deg(math.asin(dir.Y))
grap.hasLeapt, grap.remainingJumps = true, 0
local grappleAction = action(0, 0, false, false, false, true)
tick(grap, grapRoot, grappleAction)
check(grap.grappleFires == 1 and grap.isGrappling and not grap.canGrapple, "MOTION_ACTIVITY owned grapple did not latch known raycast anchor")
check(grap.vel:Dot(dir) > .01 and grapRoot.AssemblyLinearVelocity:Dot(dir) > .01, "MOTION_ACTIVITY grapple spring movement missing")
observe(grap)
if cfg.ARCHETYPES.apex.grappleResetLeap then
    check(not grap.hasLeapt and grap.remainingJumps == grap.maxJumps, "MOTION_ACTIVITY grapple chain reset missing")
end
tick(grap, grapRoot, idle)
check(grap.canUngrapple, "MOTION_ACTIVITY grapple release did not arm detach")
tick(grap, grapRoot, grappleAction)
check(not grap.isGrappling and grap.grappleFires == 1, "MOTION_ACTIVITY grapple repress did not detach")

-- Reset a deliberately depleted old state through actual constructor/resetObs,
-- not a claimed real Roblox respawn. Original state must not leak into new life.
local resetState, resetRoot = fixture("apex", V.new(0, feet, 0), 0, 0)
check(resetState.remainingJumps == resetState.maxJumps and not resetState.hasLeapt and resetState.dashDurTimer == 0
    and resetState.dashCdTimer == 0 and resetState.gravityEnabled and resetState.jumpFires == 0
    and resetState.dashFires == 0 and resetState.leapFires == 0 and resetState.grappleFires == 0,
    "MOTION_ACTIVITY new-life resources not reset")
tick(resetState, resetRoot, action(1, 0))
Motion.pushObs(resetState, {})
Motion.resetObs(resetState, {})
for i = 1, P.OBS_DIM - P.FRAME_OBS do check(resetState.obs[i] == 0, "MOTION_ACTIVITY reset retained stale observation history") end
check((resetState.oldVel - resetState.vel).Magnitude < 1e-4, "MOTION_ACTIVITY reset old velocity stale")
print("MOTION_ACTIVITY PASS: forward/strafe, jump/landing, dash/cooldown, leap/landing, grapple latch/detach/reset, fresh motion state and observation updates")

local names = { "jumper", "dasher", "leaper", "grappler", "apex" }
local ticks, resets, infers = 0, 0, 0
local events = { jump = 0, dash = 0, leap = 0, grapple = 0 }
local mixedCoverage = {}
for seed = 1, 15 do
    local rand = rng(seed)
    local name = names[(seed - 1) % #names + 1]
    local arch = assert(cfg.ARCHETYPES[name], "Missing trained archetype " .. name)
    local usePolicy = seed > 10
    local feet = 1.5
    local root, state, runner, scratch
    if usePolicy then
        runner = Runner.new(loadModule("src/ReplicatedStorage/Policies/" .. arch.policyName .. ".luau", { require = noImports }))
        scratch = runner:createScratch()
    end
    local function restart()
        local pos = V.new(0, feet + rand() * 2, 0)
        root = makeRoot(pos)
        state = Motion.newState(pos, V.new((rand() - .5) * 60, 10 + rand() * 25, (rand() - .5) * 60), {
            mask = arch.mask, feetOffsetStuds = feet, dashCancel = arch.dashCancel,
            grappleResetLeap = arch.grappleResetLeap, grappleDist = arch.grappleDist,
            grappleAccel = arch.grappleAccel, dashCd = arch.dashCd,
        })
        state.isGrounded = pos.Y <= feet + .05
    end
    restart()
    world.gaps = seed % 3 == 0
    world.anchors = seed % 2 == 0
    local action = table.create(8, -1)
    local localResets = 0
    local distance, changedFrames, yawChanges, pitchChanges = 0, 0, 0, 0
    local seedEvents = {0, 0, 0, 0}
    local inputCoverage = {0, 0, 0, 0}
    for i = 1, (if usePolicy then 800 else 1800) do
        if usePolicy and (i - 1) % P.ACTION_REPEAT == 0 then
            action = runner:infer(state.obs, scratch)
            infers += 1
        elseif not usePolicy then
            action = { rand()*2-1, rand()*2-1, rand()*2-1, rand()*2-1,
                rand()<.06 and 1 or -1, rand()<.035 and 1 or -1,
                rand()<.025 and 1 or -1, rand()<.11 and 1 or -1 }
        end
        local prior = { state.jumpFires, state.dashFires, state.leapFires, state.grappleFires }
        local priorFrame = recentFrame(state)
        local priorPosition = root.Position
        local priorYaw, priorPitch = state.yawDeg, state.pitchDeg
        for k = 1, 4 do if (action[k + 4] or -1) > 0 then inputCoverage[k] += 1 end end
        local where = string.format("seed=%d tick=%d archetype=%s", seed, i, name)
        Motion.stepTick(state, action, root, {}, nil)
        if math.abs(yawDelta(state.yawDeg, priorYaw)) > 1e-5 then yawChanges += 1 end
        if math.abs(state.pitchDeg - priorPitch) > 1e-5 then pitchChanges += 1 end
        Motion.pushObs(state, {})
        if frameChanged(priorFrame, recentFrame(state)) then changedFrames += 1 end
        ticks += 1
        for _, v in ipairs({state.vel.X,state.vel.Y,state.vel.Z,state.pos.X,state.pos.Y,state.pos.Z,
            root.Position.X,root.Position.Y,root.Position.Z,state.yawDeg,state.pitchDeg}) do
            check(finite(v), where .. ": nonfinite motion")
        end
        check(state.vel.Magnitude <= P.VEL_LIMIT + 1e-3, where .. ": velocity cap")
        check(state.remainingJumps >= 0 and state.remainingJumps <= state.maxJumps, where .. ": jump budget")
        check(state.dashDurTimer >= -1e-6 and state.dashCdTimer >= -1e-6 and state.jumpTimer >= -1e-6 and state.coyoteTimer >= -1e-6, where .. ": timers")
        check(#state.obs == P.OBS_DIM, where .. ": observation length")
        for _, v in ipairs(state.obs) do check(finite(v), where .. ": nonfinite observation") end
        local now = { state.jumpFires, state.dashFires, state.leapFires, state.grappleFires }
        local keys, bits = {"jump", "dash", "leap", "grapple"}, {2, 4, 8, 16}
        for k = 1, 4 do
            local inc = now[k] - prior[k]
            check(inc >= 0 and inc <= 1, where .. ": event counter")
            check(bit32.band(arch.mask, bits[k]) ~= 0 or inc == 0, where .. ": unowned ability fired")
            events[keys[k]] += inc
            seedEvents[k] += inc
        end
        advance(root, feet, DT)
        distance += (root.Position - priorPosition).Magnitude
        if root.Position.Y < -30 or math.abs(root.Position.X) > 500 or math.abs(root.Position.Z) > 500 or root.Position.Y > 800 then
            restart(); resets += 1; localResets += 1
        end
    end
    check(distance > 0.1 and changedFrames > 0, "MOTION_ACTIVITY seed=" .. seed .. " has no meaningful physical/observation activity")
    if not usePolicy then
        check(yawChanges > 0 and pitchChanges > 0, "MOTION_ACTIVITY mixed seed=" .. seed .. " has frozen orientation")
        local cover = mixedCoverage[name] or { inputs = {0,0,0,0}, fired = {0,0,0,0}, mask = arch.mask }
        for k = 1, 4 do cover.inputs[k] += inputCoverage[k]; cover.fired[k] += seedEvents[k] end
        mixedCoverage[name] = cover
    end
    print("MOTION_QA seed", seed, name, usePolicy and "baked-policy" or "mixed-input", "simulated resets", localResets, "distance", math.floor(distance), "changed frames", changedFrames, "yaw/pitch changes", yawChanges, pitchChanges, "ability events", seedEvents)
end
-- Both deterministic mixed seeds per archetype must actually exercise each
-- owned ability. The baked-policy runs need movement/observation activity but
-- need not use every ability in simplified geometry (their tactics differ).
for name, cover in pairs(mixedCoverage) do
    for k, mask in ipairs({2,4,8,16}) do
        if bit32.band(cover.mask, mask) ~= 0 then
            check(cover.inputs[k] > 0 and cover.fired[k] > 0, "MOTION_ACTIVITY no exercised owned ability for " .. name .. " bit=" .. mask)
        end
    end
end
print(string.format("MOTION_QA PASS: %d ticks, %d baked inferences, %d simulated resets, %d assertions", ticks, infers, resets, assertions), events)
return true
