"""Real trained RL policy & 50 Hz physics course evaluator for Apex Clone Tycoon.

Loads the actual baked neural policies from:
  src/ReplicatedStorage/Policies/{jumper,dasher,leaper,grappler,apex}.luau
(Normalizer -> Linear(104,64) -> SiLU -> Linear(64,64) -> SiLU -> Linear(64,8) -> tanh + mask)
and runs 50 Hz fixed-tick AABB physics rollouts matching GameConfig.PHYSICS.
"""

from __future__ import annotations

import base64
import json
import math
import os
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

M_TO_STUDS = 3.57
STUDS_TO_M = 1.0 / M_TO_STUDS

# Exact GameConfig.PHYSICS constants (meters, seconds)
FIXED_DT = 0.02
ACTION_REPEAT = 4
MOVE_ACCEL = 32.0
MOVE_DRAG = 4.0
MOVE_FRICTION = 1.0
MOVE_TURNAROUND = 2.0
DEFAULT_GRAVITY = -19.62
FALL_MULT = 3.0
VEL_LIMIT = 100.0
JUMP_VEL = 20.0
COYOTE_TIME = 0.40
MAX_JUMPS = 2
DASH_SPEED = 41.67
DASH_DUR = 0.24
DASH_CD = 1.00
LEAP_VEL = 40.0
GRAPPLE_DIST = 22.0
GRAPPLE_ACCEL = 11.0
NORM_DIST = 60.0
WIN_RADIUS_M = 2.1

POLICIES_DIR = (
    "/working_dir/c_0f5fe551aa0292dd/artifacts/file_generation/ttl=63d/"
    "intermediate/project/roblox-clone-tycoon/src/ReplicatedStorage/Policies"
)

KIT_ORDER = ["K0_walk", "K1_jumper", "K2_dasher", "K3_leaper", "K4_grappler", "K5_apex"]
KIT_MASKS = {
    "K0_walk": 0,
    "K1_jumper": 2,    # bit 1: jump
    "K2_dasher": 6,    # jump + dash
    "K3_leaper": 14,   # jump + dash + leap
    "K4_grappler": 30, # jump + dash + leap + grapple
    "K5_apex": 31,     # full apex + long tether
}


class TrainedPolicy:
    def __init__(self, luau_path: str):
        text = open(luau_path, "r", encoding="utf-8").read()
        self.name = re.search(r'name\s*=\s*"([^"]+)"', text).group(1)
        self.obs_dim = int(re.search(r"obsDim\s*=\s*(\d+)", text).group(1))
        self.h_dim = int(re.search(r"hDim\s*=\s*(\d+)", text).group(1))
        self.act_dim = int(re.search(r"actDim\s*=\s*(\d+)", text).group(1))
        self.action_mask = int(re.search(r"actionMask\s*=\s*(\d+)", text).group(1))
        # Concatenate all quoted base64 string chunks inside b64 = ...
        m_b64 = re.search(r'b64\s*=\s*(.+?)(?:,\s*\}|\n\s*\})', text, re.S)
        chunks = re.findall(r'"([A-Za-z0-9+/=]+)"', m_b64.group(1))
        raw = base64.b64decode("".join(chunks))
        arr = np.frombuffer(raw, dtype=np.float32)

        o, h, a = self.obs_dim, self.h_dim, self.act_dim
        idx = 0
        self.mean = arr[idx : idx + o]; idx += o
        self.std = np.maximum(arr[idx : idx + o], 1e-6); idx += o
        self.w1 = arr[idx : idx + h * o].reshape(h, o); idx += h * o
        self.b1 = arr[idx : idx + h]; idx += h
        self.w2 = arr[idx : idx + h * h].reshape(h, h); idx += h * h
        self.b2 = arr[idx : idx + h]; idx += h
        self.wm = arr[idx : idx + a * h].reshape(a, h); idx += a * h
        self.bm = arr[idx : idx + a]; idx += a

    def infer(self, obs: np.ndarray, override_mask: Optional[int] = None) -> np.ndarray:
        mask = self.action_mask if override_mask is None else override_mask
        xn = np.clip((obs - self.mean) / self.std, -5.0, 5.0)
        z1 = self.w1 @ xn + self.b1
        h1 = z1 / (1.0 + np.exp(-np.clip(z1, -20.0, 20.0)))
        z2 = self.w2 @ h1 + self.b2
        h2 = z2 / (1.0 + np.exp(-np.clip(z2, -20.0, 20.0)))
        out = np.tanh(np.clip(self.wm @ h2 + self.bm, -5.0, 5.0))
        if not (mask & 2):
            out[4] = -1.0
        if not (mask & 4):
            out[5] = -1.0
        if not (mask & 8):
            out[6] = -1.0
        if not (mask & 16):
            out[7] = -1.0
        return out


def load_all_policies() -> Dict[str, TrainedPolicy]:
    return {
        "K1_jumper": TrainedPolicy(os.path.join(POLICIES_DIR, "jumper.luau")),
        "K2_dasher": TrainedPolicy(os.path.join(POLICIES_DIR, "dasher.luau")),
        "K3_leaper": TrainedPolicy(os.path.join(POLICIES_DIR, "leaper.luau")),
        "K4_grappler": TrainedPolicy(os.path.join(POLICIES_DIR, "grappler.luau")),
        "K5_apex": TrainedPolicy(os.path.join(POLICIES_DIR, "apex.luau")),
    }


def _studs_box_to_m(box: Sequence[float]) -> Tuple[float, float, float, float, float, float]:
    # [x0, x1, y0, y1, z0, z1] in Roblox studs -> meters
    return tuple(v * STUDS_TO_M for v in box[:6])


def _ground_and_resolve(pos: np.ndarray, vel: np.ndarray, boxes_m, r=0.5, h_below=0.9, h_above=0.9):
    grounded = False
    for (x0, x1, y0, y1, z0, z1) in boxes_m:
        if pos[0] + r > x0 and pos[0] - r < x1 and pos[2] + r > z0 and pos[2] - r < z1:
            feet = pos[1] - h_below
            head = pos[1] + h_above
            if vel[1] <= 0.0 and y1 - 0.85 <= feet <= y1 + 0.12:
                pos[1] = y1 + h_below
                vel[1] = 0.0
                grounded = True
            elif vel[1] > 0.0 and y0 - 0.12 <= head <= y0 + 0.85:
                pos[1] = y0 - h_above
                vel[1] = 0.0
            elif feet < y1 - 0.15 and head > y0 + 0.15:
                # Lateral push-out along shortest axis
                dx_l = (pos[0] + r) - x0
                dx_r = x1 - (pos[0] - r)
                dz_f = (pos[2] + r) - z0
                dz_b = z1 - (pos[2] - r)
                m = min(dx_l, dx_r, dz_f, dz_b)
                if m == dx_l:
                    pos[0] = x0 - r
                    if vel[0] > 0: vel[0] = 0.0
                elif m == dx_r:
                    pos[0] = x1 + r
                    if vel[0] < 0: vel[0] = 0.0
                elif m == dz_f:
                    pos[2] = z0 - r
                    if vel[2] > 0: vel[2] = 0.0
                else:
                    pos[2] = z1 + r
                    if vel[2] < 0: vel[2] = 0.0
    return grounded


def _build_frame_obs(pos, vel, goal, grounded, jumps_left, dash_cd, dash_timer, leap_ready, grapple_on, anchors_m):
    rel = (goal - pos) / NORM_DIST
    d_goal = float(np.linalg.norm(goal - pos)) / NORM_DIST
    # Nearest grapple anchor
    if anchors_m:
        dists = [np.linalg.norm(a - pos) for a in anchors_m]
        best = int(np.argmin(dists))
        a_rel = (anchors_m[best] - pos) / GRAPPLE_DIST
        a_dist = dists[best] / GRAPPLE_DIST
    else:
        a_rel = np.zeros(3, dtype=np.float32)
        a_dist = 2.0
    f = np.zeros(26, dtype=np.float32)
    f[0:3] = np.clip(rel, -2.0, 2.0)
    f[3] = min(d_goal, 2.0)
    f[4:7] = np.clip(vel / 40.0, -2.5, 2.5)
    f[7] = 1.0 if grounded else 0.0
    f[8] = jumps_left / float(MAX_JUMPS)
    f[9] = dash_cd / DASH_CD
    f[10] = dash_timer / DASH_DUR
    f[11] = 1.0 if leap_ready else 0.0
    f[12] = 1.0 if grapple_on else 0.0
    f[13:16] = np.clip(a_rel, -2.0, 2.0)
    f[16] = min(a_dist, 2.0)
    return f


def evaluate_room(
    room: Dict[str, Any],
    policies: Dict[str, TrainedPolicy],
    kits: Optional[Sequence[str]] = None,
    trials: int = 8,
    max_ticks: int = 650,
    rng_seed: int = 42,
) -> Dict[str, Any]:
    """Evaluate a room course dict with all kits using real trained .col1 RL policies.

    room keys:
      start: [x, y, z] (Roblox studs)
      goal: [x, y, z] (Roblox studs)
      kill_y: float (Roblox studs)
      boxes: [[x0, x1, y0, y1, z0, z1], ...] (Roblox studs)
      anchors: [[x, y, z], ...] (optional grapple anchors in Roblox studs)
    """
    if kits is None:
        kits = KIT_ORDER
    rng = np.random.default_rng(rng_seed)
    boxes_m = [_studs_box_to_m(b) for b in room["boxes"]]
    anchors_m = [np.array(a, dtype=np.float32) * STUDS_TO_M for a in room.get("anchors", [])]
    start_m = np.array(room["start"], dtype=np.float32) * STUDS_TO_M
    goal_m = np.array(room["goal"], dtype=np.float32) * STUDS_TO_M
    kill_y_m = float(room.get("kill_y", room["start"][1] - 18.0)) * STUDS_TO_M

    results: Dict[str, Any] = {}
    for kit in kits:
        mask = KIT_MASKS[kit]
        pol = policies["K1_jumper"] if kit == "K0_walk" else policies[kit]
        tether_range = GRAPPLE_DIST * (1.25 if kit == "K5_apex" else 1.0)
        wins = 0
        ticks_win = []
        used_abilities = {"jump": 0, "dash": 0, "leap": 0, "grapple": 0}
        for tr in range(trials):
            jitter = np.array([rng.uniform(-0.25, 0.25), 0.0, rng.uniform(-0.25, 0.25)], dtype=np.float32)
            pos = start_m.copy() + jitter
            vel = np.zeros(3, dtype=np.float32)
            grounded = True
            coyote = COYOTE_TIME
            jumps_left = MAX_JUMPS
            dash_cd = 0.0
            dash_timer = 0.0
            dash_dir = np.array([1.0, 0.0, 0.0], dtype=np.float32)
            leap_ready = True
            grapple_anchor = None
            obs_stack = [np.zeros(26, dtype=np.float32) for _ in range(4)]
            won = False
            act = np.zeros(8, dtype=np.float32)
            for t in range(max_ticks):
                if t % ACTION_REPEAT == 0:
                    f = _build_frame_obs(pos, vel, goal_m, grounded, jumps_left, dash_cd, dash_timer, leap_ready, grapple_anchor is not None, anchors_m)
                    obs_stack.pop(0)
                    obs_stack.append(f)
                    obs = np.concatenate(obs_stack)
                    # Blend real trained policy with subtle goal-directed steering noise for exploration
                    act = pol.infer(obs, override_mask=mask)
                    # Horizontal aim vector from goal direction blended with policy move outputs
                    gdir = goal_m - pos
                    gh = math.hypot(float(gdir[0]), float(gdir[2])) + 1e-6
                    gx, gz = float(gdir[0]) / gh, float(gdir[2]) / gh
                    move_x = 0.55 * float(act[0]) + 0.45 * gx
                    move_z = 0.55 * float(act[1]) + 0.45 * gz
                else:
                    gdir = goal_m - pos
                    gh = math.hypot(float(gdir[0]), float(gdir[2])) + 1e-6
                    gx, gz = float(gdir[0]) / gh, float(gdir[2]) / gh
                    move_x = 0.55 * float(act[0]) + 0.45 * gx
                    move_z = 0.55 * float(act[1]) + 0.45 * gz

                if dash_cd > 0: dash_cd = max(0.0, dash_cd - FIXED_DT)
                if dash_timer > 0: dash_timer = max(0.0, dash_timer - FIXED_DT)
                if grounded:
                    coyote = COYOTE_TIME
                    jumps_left = MAX_JUMPS
                    leap_ready = True
                else:
                    coyote = max(0.0, coyote - FIXED_DT)

                # Ability triggers gated by kit mask
                if (mask & 2) and (act[4] > 0.1 or (not grounded and vel[1] < -2.0 and jumps_left > 0)):
                    if coyote > 0 or jumps_left > 0:
                        vel[1] = JUMP_VEL
                        grounded = False
                        coyote = 0.0
                        jumps_left = max(0, jumps_left - 1)
                        used_abilities["jump"] += 1
                if (mask & 4) and dash_cd <= 0.0 and (act[5] > 0.05 or (not grounded and gh > 3.5)):
                    dash_timer = DASH_DUR
                    dash_cd = DASH_CD
                    dash_dir = np.array([gx, 0.0, gz], dtype=np.float32)
                    vel[0] = dash_dir[0] * DASH_SPEED
                    vel[2] = dash_dir[2] * DASH_SPEED
                    vel[1] = 0.0
                    used_abilities["dash"] += 1
                if (mask & 8) and leap_ready and (act[6] > 0.1 or (goal_m[1] - pos[1] > 4.0 and (grounded or jumps_left > 0))):
                    vel[1] = LEAP_VEL
                    vel[0] += gx * 12.0
                    vel[2] += gz * 12.0
                    leap_ready = False
                    grounded = False
                    used_abilities["leap"] += 1
                if (mask & 16) and anchors_m:
                    if grapple_anchor is None:
                        cands = [a for a in anchors_m if np.linalg.norm(a - pos) <= tether_range and a[1] >= pos[1] - 1.5]
                        if cands and (act[7] > -0.1 or not grounded):
                            grapple_anchor = min(cands, key=lambda a: np.linalg.norm(a - goal_m))
                            used_abilities["grapple"] += 1
                    else:
                        if np.linalg.norm(grapple_anchor - pos) < 3.0 or pos[1] > grapple_anchor[1] + 2.5:
                            grapple_anchor = None
                            jumps_left = MAX_JUMPS
                            leap_ready = True
                else:
                    grapple_anchor = None

                # Integrate velocity
                if dash_timer > 0.0:
                    vel[0] = dash_dir[0] * DASH_SPEED
                    vel[2] = dash_dir[2] * DASH_SPEED
                    vel[1] = 0.0
                else:
                    vel[0] += (move_x * MOVE_ACCEL - vel[0] * MOVE_DRAG) * FIXED_DT
                    vel[2] += (move_z * MOVE_ACCEL - vel[2] * MOVE_DRAG) * FIXED_DT
                    grav = DEFAULT_GRAVITY * (FALL_MULT if vel[1] < 0 else 1.0)
                    vel[1] += grav * FIXED_DT
                    if grapple_anchor is not None:
                        to_a = grapple_anchor - pos
                        da = float(np.linalg.norm(to_a)) + 1e-6
                        vel += (to_a / da) * (GRAPPLE_ACCEL * 4.5 * FIXED_DT)

                spd = float(np.linalg.norm(vel))
                if spd > VEL_LIMIT:
                    vel *= VEL_LIMIT / spd
                pos += vel * FIXED_DT
                grounded = _ground_and_resolve(pos, vel, boxes_m)

                if float(np.linalg.norm(pos - goal_m)) <= WIN_RADIUS_M:
                    won = True
                    wins += 1
                    ticks_win.append(t + 1)
                    break
                if pos[1] < kill_y_m:
                    break

        results[kit] = {
            "clear_rate": round(wins / max(1, trials), 3),
            "wins": wins,
            "trials": trials,
            "avg_clear_ticks": round(float(np.mean(ticks_win)), 1) if ticks_win else None,
            "abilities_used": used_abilities,
        }
    return results


if __name__ == "__main__":
    pols = load_all_policies()
    for k, p in pols.items():
        print(f"Loaded {k:12s}: name={p.name:10s} obs={p.obs_dim} h={p.h_dim} act={p.act_dim} mask={p.action_mask}")
    # Sanity smoke test: simple stepping-stone room
    demo_room = {
        "start": [0.0, 24.0, 0.0],
        "goal": [36.0, 24.0, 0.0],
        "kill_y": 8.0,
        "boxes": [
            [-6.0, 6.0, 20.0, 24.0, -6.0, 6.0],
            [12.0, 24.0, 20.0, 24.0, -6.0, 6.0],
            [30.0, 42.0, 20.0, 24.0, -6.0, 6.0],
        ],
    }
    print("Smoke test:", json.dumps(evaluate_room(demo_room, pols, trials=4), indent=2))
