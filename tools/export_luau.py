#!/usr/bin/env python3
"""Export RX 6900 XT COL1 binary checkpoints into compact Base64 Luau buffer modules.
Zero nested Lua tables -> minimal memory, instant load, zero GC spikes inside Roblox!
Also writes a tiny JSON reference vector for numerical parity verification in Lua.
"""
import argparse
import base64
import json
import os
import struct
import sys

import math


def silu(x: float) -> float:
    return x / (1.0 + math.exp(-max(-50.0, min(50.0, x))))


def forward_ref(obs, r_mean, r_var, norm_steps, w1, b1, w2, b2, wm, bm, h_dim, obs_dim, act_dim, mask):
    xn = []
    inv_n = 1.0 / max(norm_steps, 1.0)
    for i in range(obs_dim):
        sd = math.sqrt(max(r_var[i] * inv_n, 1e-4))
        v = (obs[i] - r_mean[i]) / sd
        xn.append(max(-5.0, min(5.0, v)))
    h1 = []
    for r in range(h_dim):
        s = b1[r]
        off = r * obs_dim
        for c in range(obs_dim):
            s += w1[off + c] * xn[c]
        h1.append(silu(s))
    h2 = []
    for r in range(h_dim):
        s = b2[r]
        off = r * h_dim
        for c in range(h_dim):
            s += w2[off + c] * h1[c]
        h2.append(silu(s))
    out = []
    for a in range(act_dim):
        s = bm[a]
        off = a * h_dim
        for c in range(h_dim):
            s += wm[off + c] * h2[c]
        on = (
            a < 4
            or (a == 4 and (mask & 2))
            or (a == 5 and (mask & 4))
            or (a == 6 and (mask & 8))
            or (a == 7 and (mask & 16))
        )
        out.append(math.tanh(max(-5.0, min(5.0, s))) if on else -1.0)
    return out


def convert_one(col1_path: str, out_luau: str):
    with open(col1_path, "rb") as f:
        hdr_bytes = f.read(56)
        magic = hdr_bytes[:4]
        if magic != b"COL1":
            raise ValueError(f"Bad magic {magic!r} in {col1_path}")
        zone_id, obs_dim, act_dim, h_dim, seq = struct.unpack("<4iI", hdr_bytes[4:24])
        total_steps, succ_rate, mean_len, dps, norm_steps = struct.unpack("<Q4f", hdr_bytes[24:48])
        # Note C struct padding: total_steps is 8-byte aligned (offset 24), wait check actual size!
        f.seek(0)
        raw = f.read()

    # Exact C++ CheckpointHeader layout (with alignment padding after uint32_t seq):
    # 4s(magic) + 4i(zone,obs,act,h) + I(seq) + 0/padding? -> seq is at 20, next is uint64 at 24!
    # So total_steps@24..32, succ@32..36, len@36..40, dps@40..44, norm_steps@44..48, 4u8@48..52 -> 56 bytes (aligned to 8!)
    hdr_size = 56
    hdr = raw[:hdr_size]
    zone_id, obs_dim, act_dim, h_dim, seq = struct.unpack("<4iI", hdr[4:24])
    total_steps, succ_rate, mean_len, dps, norm_steps = struct.unpack("<Q4f", hdr[24:48])
    action_mask, anchors_on, relic_on, sparse_on = struct.unpack("<4B", hdr[48:52])

    float_payload = raw[hdr_size:]
    expected_floats = obs_dim * 2 + h_dim * obs_dim + h_dim + h_dim * h_dim + h_dim + act_dim * h_dim + act_dim
    assert len(float_payload) == expected_floats * 4, f"Size mismatch: {len(float_payload)} vs {expected_floats*4}"

    floats = list(struct.unpack(f"<{expected_floats}f", float_payload))
    inv_n = 1.0 / max(norm_steps, 1.0)
    # Pre-bake r_std = sqrt(max(r_var / norm_steps, 1e-4)) right into the exported buffer so Roblox skips sqrt!
    idx = 0
    r_mean = floats[idx : idx + obs_dim]; idx += obs_dim
    r_var = floats[idx : idx + obs_dim]; idx += obs_dim
    r_std = [math.sqrt(max(v * inv_n, 1e-4)) for v in r_var]
    w1 = floats[idx : idx + h_dim * obs_dim]; idx += h_dim * obs_dim
    b1 = floats[idx : idx + h_dim]; idx += h_dim
    w2 = floats[idx : idx + h_dim * h_dim]; idx += h_dim * h_dim
    b2 = floats[idx : idx + h_dim]; idx += h_dim
    wm = floats[idx : idx + act_dim * h_dim]; idx += act_dim * h_dim
    bm = floats[idx : idx + act_dim]; idx += act_dim

    packed = struct.pack(f"<{expected_floats}f", *(r_mean + r_std + w1 + b1 + w2 + b2 + wm + bm))
    b64 = base64.b64encode(packed).decode("ascii")
    # Split into clean 120-char Luau string lines
    chunks = [f'\t\t"{b64[i:i+120]}"' for i in range(0, len(b64), 120)]
    name = os.path.splitext(os.path.basename(col1_path))[0]

    luau = f"""--!native
--!optimize 2
-- Auto-generated from {os.path.basename(col1_path)} (RX 6900 XT baked, pre-normalized r_std).
return {{
\tname = "{name}",
\tobsDim = {obs_dim},
\tactDim = {act_dim},
\thDim = {h_dim},
\tactionMask = {action_mask},
\tanchorsEnabled = {str(bool(anchors_on)).lower()},
\trelicEnabled = {str(bool(relic_on)).lower()},
\tfloatCount = {expected_floats},
\tb64 = table.concat({{
{",\n".join(chunks)}
\t}}),
}}
"""
    os.makedirs(os.path.dirname(out_luau), exist_ok=True)
    with open(out_luau, "w") as f:
        f.write(luau)

    # Deterministic reference output for Lua parity check
    test_obs = [math.sin(i * 0.37) * 0.5 for i in range(obs_dim)]
    ref_out = forward_ref(test_obs, r_mean, r_var, norm_steps, w1, b1, w2, b2, wm, bm, h_dim, obs_dim, act_dim, action_mask)
    return {
        "name": name,
        "file": out_luau,
        "bytes": len(packed),
        "b64_len": len(b64),
        "mask": action_mask,
        "h_dim": h_dim,
        "test_obs": test_obs,
        "ref_out": ref_out,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in-dir", default="/home/james/Documents/Code/roblox-clone-tycoon/baked")
    ap.add_argument("--out-dir", default="/home/james/Documents/Code/roblox-clone-tycoon/src/ReplicatedStorage/Policies")
    ap.add_argument("--ref-json", default="/home/james/Documents/Code/roblox-clone-tycoon/tools/parity_ref.json")
    args = ap.parse_args()

    refs = []
    for fname in sorted(os.listdir(args.in_dir)):
        if not fname.endswith(".col1"):
            continue
        stem = os.path.splitext(fname)[0]
        info = convert_one(os.path.join(args.in_dir, fname), os.path.join(args.out_dir, f"{stem}.luau"))
        refs.append(info)
        print(f"Exported {stem}.luau  ({info['bytes']//1024} KB float32, H={info['h_dim']}, mask={info['mask']})")

    if refs:
        with open(args.ref_json, "w") as f:
            json.dump(refs, f, indent=2)
        print(f"Wrote parity reference: {args.ref_json} ({len(refs)} policies)")


if __name__ == "__main__":
    main()
