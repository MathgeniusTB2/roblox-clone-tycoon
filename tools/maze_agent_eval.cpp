// Fast CPU RL Agent Path Verifier for Random-Size Room Maze!
// Loads ALL 5 REAL trained .col1 networks (jumper, dasher, leaper, grappler, apex)
// and compares each tier's real RL agent vs a Walk-Only baseline across every room.
// Ensures the interesting mechanical path is BOTH solvable AND used by the real bots!

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>

#include "/home/james/Documents/Code/grapple-colony/src/colony_physics.hpp"

using namespace col;

struct Box { float x0, x1, y0, y1, z0, z1; };
struct RoomSpec {
  int tier, room_id, rw, rh, num_anchors;
  std::string arch;
  float span_studs, kill_y;
  Vec3 start, goal;
  std::vector<Box> boxes;
};

struct Policy {
  int obs_dim = 0, act_dim = 0, h_dim = 0;
  uint8_t mask = 0;
  std::vector<float> mean, stdv, w1, b1, w2, b2, wm, bm;

  bool load(const std::string& path) {
    FILE* f = fopen(path.c_str(), "rb");
    if (!f) return false;
    uint8_t hdr[56];
    if (fread(hdr, 1, 56, f) != 56 || memcmp(hdr, "COL1", 4) != 0) { fclose(f); return false; }
    memcpy(&obs_dim, hdr + 8, 4);
    memcpy(&act_dim, hdr + 12, 4);
    memcpy(&h_dim, hdr + 16, 4);
    float norm_steps = 1.f;
    memcpy(&norm_steps, hdr + 44, 4);
    mask = hdr[48];
    size_t n_floats = (size_t)obs_dim * 2 + (size_t)h_dim * obs_dim + h_dim + (size_t)h_dim * h_dim + h_dim + (size_t)act_dim * h_dim + act_dim;
    std::vector<float> buf(n_floats);
    if (fread(buf.data(), sizeof(float), n_floats, f) != n_floats) { fclose(f); return false; }
    fclose(f);
    size_t off = 0;
    mean.assign(buf.begin() + off, buf.begin() + off + obs_dim); off += obs_dim;
    stdv.resize(obs_dim);
    float inv_n = 1.f / fmaxf(norm_steps, 1.f);
    for (int i = 0; i < obs_dim; ++i) stdv[i] = sqrtf(fmaxf(buf[off + i] * inv_n, 1e-4f));
    off += obs_dim;
    w1.assign(buf.begin() + off, buf.begin() + off + (size_t)h_dim * obs_dim); off += (size_t)h_dim * obs_dim;
    b1.assign(buf.begin() + off, buf.begin() + off + h_dim); off += h_dim;
    w2.assign(buf.begin() + off, buf.begin() + off + (size_t)h_dim * h_dim); off += (size_t)h_dim * h_dim;
    b2.assign(buf.begin() + off, buf.begin() + off + h_dim); off += h_dim;
    wm.assign(buf.begin() + off, buf.begin() + off + (size_t)act_dim * h_dim); off += (size_t)act_dim * h_dim;
    bm.assign(buf.begin() + off, buf.begin() + off + act_dim);
    return true;
  }

  void infer(const float* obs, float* out, uint8_t ov_mask) const {
    float xn[128], h1[128], h2[128];
    for (int i = 0; i < obs_dim; ++i) xn[i] = clampf((obs[i] - mean[i]) / stdv[i], -5.f, 5.f);
    for (int r = 0; r < h_dim; ++r) {
      float s = b1[r];
      const float* row = &w1[(size_t)r * obs_dim];
      for (int c = 0; c < obs_dim; ++c) s += row[c] * xn[c];
      h1[r] = s / (1.f + expf(-s));
    }
    for (int r = 0; r < h_dim; ++r) {
      float s = b2[r];
      const float* row = &w2[(size_t)r * h_dim];
      for (int c = 0; c < h_dim; ++c) s += row[c] * h1[c];
      h2[r] = s / (1.f + expf(-s));
    }
    for (int a = 0; a < act_dim; ++a) {
      float s = bm[a];
      const float* row = &wm[(size_t)a * h_dim];
      for (int c = 0; c < h_dim; ++c) s += row[c] * h2[c];
      bool on = (a < 4) || (a == 4 && (ov_mask & 2)) || (a == 5 && (ov_mask & 4)) || (a == 6 && (ov_mask & 8)) || (a == 7 && (ov_mask & 16));
      out[a] = on ? tanhf(clampf(s, -5.f, 5.f)) : -1.f;
    }
  }
};

static inline bool ray_boxes(const std::vector<Box>& boxes, Vec3 orig, Vec3 dir, float max_d, float* out_t) {
  float ix = (fabsf(dir.x) > 1e-8f) ? (1.f / dir.x) : (dir.x >= 0 ? 1e30f : -1e30f);
  float iy = (fabsf(dir.y) > 1e-8f) ? (1.f / dir.y) : (dir.y >= 0 ? 1e30f : -1e30f);
  float iz = (fabsf(dir.z) > 1e-8f) ? (1.f / dir.z) : (dir.z >= 0 ? 1e30f : -1e30f);
  float best = max_d; bool hit = false;
  for (const auto& b : boxes) {
    float t1 = (b.x0 - orig.x) * ix, t2 = (b.x1 - orig.x) * ix;
    float ty1 = (b.y0 - orig.y) * iy, ty2 = (b.y1 - orig.y) * iy;
    float tz1 = (b.z0 - orig.z) * iz, tz2 = (b.z1 - orig.z) * iz;
    float tmin = fmaxf(fmaxf(fminf(t1, t2), fminf(ty1, ty2)), fminf(tz1, tz2));
    float tmax = fminf(fminf(fmaxf(t1, t2), fmaxf(ty1, ty2)), fmaxf(tz1, tz2));
    if (tmax >= fmaxf(tmin, 0.f) && tmin <= best) {
      float t = (tmin >= 0.f) ? tmin : 0.f;
      if (t <= best) { best = t; hit = true; }
    }
  }
  if (hit && out_t) *out_t = best;
  return hit;
}

static inline bool sph_boxes(const std::vector<Box>& boxes, Vec3 c, float r) {
  float r2 = r * r;
  for (const auto& b : boxes) {
    float dx = c.x - clampf(c.x, b.x0, b.x1);
    float dy = c.y - clampf(c.y, b.y0, b.y1);
    float dz = c.z - clampf(c.z, b.z0, b.z1);
    if (dx * dx + dy * dy + dz * dz <= r2) return true;
  }
  return false;
}

static inline void resolve_boxes(const std::vector<Box>& boxes, Vec3& pos, Vec3& vel) {
  for (int it = 0; it < 2; ++it) {
    for (const auto& b : boxes) {
      if (pos.x + 0.5f < b.x0 || pos.x - 0.5f > b.x1 || pos.z + 0.5f < b.z0 || pos.z - 0.5f > b.z1 || pos.y + 0.9f < b.y0 || pos.y - 0.9f > b.y1) continue;
      float sl = pos.y - 0.4f, sh = pos.y + 0.4f;
      float cy = (b.y1 < sl) ? sl : ((b.y0 > sh) ? sh : clampf((fmaxf(b.y0, sl) + fminf(b.y1, sh)) * 0.5f, sl, sh));
      Vec3 sc = v3(pos.x, cy, pos.z);
      float dx = sc.x - clampf(sc.x, b.x0, b.x1), dy = sc.y - clampf(sc.y, b.y0, b.y1), dz = sc.z - clampf(sc.z, b.z0, b.z1);
      float d2 = dx * dx + dy * dy + dz * dz;
      if (d2 >= 0.25f) continue;
      Vec3 n; float pen;
      if (d2 > 1e-10f) { float d = sqrtf(d2); n = v3(dx / d, dy / d, dz / d); pen = 0.5f - d; }
      else {
        float p0 = sc.x - b.x0, p1 = b.x1 - sc.x, p2 = sc.y - b.y0, p3 = b.y1 - sc.y, p4 = sc.z - b.z0, p5 = b.z1 - sc.z;
        float m = p0; n = v3(-1, 0, 0);
        if (p1 < m) { m = p1; n = v3(1, 0, 0); } if (p2 < m) { m = p2; n = v3(0, -1, 0); }
        if (p3 < m) { m = p3; n = v3(0, 1, 0); }  if (p4 < m) { m = p4; n = v3(0, 0, -1); }
        if (p5 < m) { m = p5; n = v3(0, 0, 1); }  pen = m + 0.5f;
      }
      sc += n * pen; float vn = dot(vel, n); if (vn < 0.f) vel -= n * vn;
      pos.x = sc.x; pos.y += (sc.y - cy); pos.z = sc.z;
    }
  }
}

static void push_obs_r(const RoomSpec& rm, const TechState& tech, AgentState& st) {
  for (int i = 0; i < OBS_DIM - FRAME_OBS; ++i) st.obs_stack[i] = st.obs_stack[i + FRAME_OBS];
  float* dst = st.obs_stack + (OBS_DIM - FRAME_OBS); int k = 0;
  Vec3 feet = v3(st.pos.x, st.pos.y + BASE_OFFSET_Y, st.pos.z);
  push_dir_mag(dst, k, st.goal - feet, NORM_DIST);
  Quat q = quat_from_pitch_yaw_deg(st.pitch_deg, st.yaw_deg);
  dst[k++] = q.x; dst[k++] = q.y; dst[k++] = q.z; dst[k++] = q.w;
  push_dir_mag(dst, k, st.vel, VEL_LIMIT);
  push_dir_mag(dst, k, st.vel - st.old_vel, 2.f * VEL_LIMIT);
  dst[k++] = st.is_grounded ? 1.f : 0.f;
  dst[k++] = ((tech.action_mask & ACT_BIT_JUMP) && st.remaining_jumps > 0 && st.jump_timer <= 0.f) ? 1.f : 0.f;
  bool id = st.dash_dur_timer > 0.f, ic = st.dash_cd_timer > 0.f;
  dst[k++] = ((tech.action_mask & ACT_BIT_DASH) && !id && !ic) ? 1.f : 0.f;
  dst[k++] = id ? 1.f : 0.f;
  bool gb = false;
  if (tech.action_mask & ACT_BIT_DASH) {
    Vec3 d = forward_from_pitch_yaw(st.pitch_deg, st.yaw_deg);
    float th = 0.f; bool h = ray_boxes(rm.boxes, st.pos, d, 10.f, &th);
    gb = ray_boxes(rm.boxes, st.pos + d * (h ? th - 0.5f : 10.f), v3(0, -1, 0), 80.f, nullptr);
  }
  dst[k++] = gb ? 1.f : 0.f;
  dst[k++] = st.dash_cd_timer / fmaxf(tech.dash_cd, 1e-4f);
  dst[k++] = ((tech.action_mask & ACT_BIT_LEAP) && !st.has_leapt) ? 1.f : 0.f;
  dst[k++] = ((tech.action_mask & ACT_BIT_GRAPPLE) && st.can_grapple) ? 1.f : 0.f;
  dst[k++] = st.is_grappling ? 1.f : 0.f;
  dst[k++] = st.avail_grapple ? 1.f : 0.f;
  st.old_vel = st.vel;
}

struct EvalStats {
  int wins = 0, falls = 0, timeouts = 0;
  float avg_steps = 0, avg_j = 0, avg_d = 0, avg_l = 0, avg_g = 0, max_dy = 0;
};

EvalStats run_eval(const RoomSpec& rm, const Policy& pol, uint8_t mask, int trials, bool walk_only) {
  EvalStats out{};
  TechState tech = default_tech(mask);
  if (rm.tier == 5) { tech.dash_cancel = 1; tech.grapple_reset_leap = 1; tech.grapple_dist = 32.f; tech.grapple_accel = 16.f; tech.dash_cd = 0.55f; }
  const int max_steps = 160;
  float win_steps = 0;

  for (int tr = 0; tr < trials; ++tr) {
    AgentState st{};
    float jx = ((tr % 4) - 1.5f) * 0.4f;
    float jz = ((tr / 4) - 1.5f) * 0.4f;
    st.pos = v3(rm.start.x + jx, rm.start.y, rm.start.z + jz);
    st.goal = rm.goal;
    Vec3 dg = st.goal - st.pos;
    st.yaw_deg = wrap_yaw_deg(atan2f(dg.x, dg.z) * 57.29578f);
    st.remaining_jumps = tech.max_jumps;
    st.is_grounded = true;
    push_obs_r(rm, tech, st);

    int cj = 0, cd = 0, cl = 0, cg = 0;
    float peak_y = st.pos.y;
    bool won = false, fell = false;

    int step = 0;
    for (; step < max_steps; ++step) {
      float act[8];
      if (walk_only) {
        Vec3 toG = st.goal - st.pos;
        float aim = wrap_yaw_deg(atan2f(toG.x, toG.z) * 57.29578f);
        float dYaw = fmodf(aim - st.yaw_deg + 540.f, 360.f) - 180.f;
        act[0] = 1.f; act[1] = 0.f; act[2] = clampf(dYaw / 32.f, -1.f, 1.f); act[3] = 0.f;
        act[4] = -1.f; act[5] = -1.f; act[6] = -1.f; act[7] = -1.f;
      } else {
        pol.infer(st.obs_stack, act, mask);
      }
      bool want_j = (mask & 2) && act[4] > 0.f;
      bool want_d = (mask & 4) && act[5] > 0.f;
      bool want_l = (mask & 8) && act[6] > 0.f;
      bool want_g = (mask & 16) && act[7] > 0.f;

      for (int sub = 0; sub < ACTION_REPEAT; ++sub) {
        Vec3 acc = v3(0, 0, 0);
        float norm = fmaxf(sqrtf(act[0] * act[0] + act[1] * act[1]), 1e-7f);
        Vec3 fwd = forward_from_yaw(st.yaw_deg), right = right_from_yaw(st.yaw_deg);
        if (fabsf(act[0]) > 1e-7f) acc += fwd * (MOVE_ACCEL * act[0] / norm);
        if (fabsf(act[1]) > 1e-7f) acc += right * (MOVE_ACCEL * act[1] / norm);
        st.yaw_deg = wrap_yaw_deg(st.yaw_deg + act[2] * ROTATE_SPEED * FIXED_DT);
        st.pitch_deg = clampf(st.pitch_deg - act[3] * ROTATE_SPEED * FIXED_DT, -89.f, 89.f);
        if (want_j && st.remaining_jumps > 0 && st.jump_timer <= 0.f) {
          st.jump_timer = 0.4f; st.remaining_jumps--; st.coyote_timer = 0.f; st.vel.y = tech.jump_vel; acc.x = acc.z = 0.f; cj++;
        }
        if (want_d && st.dash_dur_timer <= 0.f && st.dash_cd_timer <= 0.f) {
          Vec3 dd = forward_from_pitch_yaw(st.pitch_deg, st.yaw_deg);
          st.vel += dd * (tech.dash_speed * ((tech.dash_cancel && st.is_grappling) ? 1.15f : 1.f));
          if (tech.dash_cancel && st.is_grappling) st.is_grappling = false;
          st.dash_dur_timer = tech.dash_dur; cd++;
        }
        if (want_l && !st.has_leapt) {
          st.has_leapt = true; Vec3 ld = forward_from_pitch_yaw(st.pitch_deg, st.yaw_deg);
          if (ld.y < 0.5f) ld = v3(fwd.x, 0.5f, fwd.z);
          st.vel = v3(0, 0, 0) + ld * tech.leap_vel; acc = v3(0, 0, 0); cl++;
        }
        if (!want_g && st.is_grappling) st.can_ungrapple = true;
        else if (!want_g && !st.is_grappling) st.can_grapple = true;
        else if (want_g) {
          if (st.can_ungrapple) { st.is_grappling = false; st.can_ungrapple = false; }
          if (st.can_grapple) {
            float t = 0.f; Vec3 ad = forward_from_pitch_yaw(st.pitch_deg, st.yaw_deg);
            if (ray_boxes(rm.boxes, st.pos, ad, tech.grapple_dist, &t)) {
              st.grapple_anchor = st.pos + ad * t; st.is_grappling = true; st.can_grapple = false; cg++;
              if (tech.grapple_reset_leap) { st.has_leapt = false; st.remaining_jumps = tech.max_jumps; }
            }
          }
        }
        if (st.dash_dur_timer <= 0.f) acc.y += (st.vel.y < 0.f) ? (DEFAULT_GRAVITY * FALL_MULT) : DEFAULT_GRAVITY;
        acc -= st.vel * MOVE_DRAG;
        if (st.is_grappling) acc += (st.grapple_anchor - st.pos) * tech.grapple_accel;
        st.vel += acc * FIXED_DT;
        float vm = len(st.vel); if (vm > VEL_LIMIT) st.vel *= (VEL_LIMIT / vm);
        st.pos += st.vel * FIXED_DT;
        resolve_boxes(rm.boxes, st.pos, st.vel);
        if (st.pos.y > peak_y) peak_y = st.pos.y;
        if (st.jump_timer > 0.f) st.jump_timer = fmaxf(0.f, st.jump_timer - FIXED_DT);
        if (st.dash_dur_timer > 0.f) { st.dash_dur_timer -= FIXED_DT; if (st.dash_dur_timer <= 0.f) { st.dash_dur_timer = 0.f; st.vel *= 0.5f; st.dash_cd_timer = tech.dash_cd; } }
        if (st.dash_cd_timer > 0.f) st.dash_cd_timer = fmaxf(0.f, st.dash_cd_timer - FIXED_DT);
        st.is_grounded = sph_boxes(rm.boxes, v3(st.pos.x, st.pos.y + BASE_OFFSET_Y + GROUND_OFFSET, st.pos.z), GROUND_RADIUS);
        if (st.is_grounded && st.vel.y <= 0.f) { st.remaining_jumps = tech.max_jumps; st.has_leapt = false; }
      }
      Vec3 ad = forward_from_pitch_yaw(st.pitch_deg, st.yaw_deg);
      st.avail_grapple = ray_boxes(rm.boxes, st.pos, ad, tech.grapple_dist, nullptr);
      push_obs_r(rm, tech, st);
      if (len(st.goal - st.pos) <= 3.6f) { won = true; break; }
      if (st.pos.y <= rm.kill_y) { fell = true; break; }
    }
    if (won) { out.wins++; win_steps += (step + 1); }
    else if (fell) out.falls++;
    else out.timeouts++;
    out.avg_j += cj; out.avg_d += cd; out.avg_l += cl; out.avg_g += cg;
    out.max_dy += (peak_y - rm.start.y);
  }
  out.avg_steps = out.wins ? (win_steps / out.wins) : 999.f;
  out.avg_j /= trials; out.avg_d /= trials; out.avg_l /= trials; out.avg_g /= trials; out.max_dy /= trials;
  return out;
}

int main(int argc, char** argv) {
  const char* in_path = (argc > 1) ? argv[1] : "/home/james/Documents/Code/roblox-clone-tycoon/tools/eval_rooms.txt";
  std::ifstream in(in_path);
  if (!in) { fprintf(stderr, "Missing %s\n", in_path); return 1; }
  const char* pnames[6] = { "", "jumper", "dasher", "leaper", "grappler", "apex" };
  uint8_t masks[6] = { 0, 3, 7, 15, 31, 31 };
  Policy pols[6];
  for (int t = 1; t <= 5; ++t) {
    std::string path = std::string("/home/james/Documents/Code/roblox-clone-tycoon/baked/") + pnames[t] + ".col1";
    if (!pols[t].load(path)) { fprintf(stderr, "Failed loading %s\n", path.c_str()); return 1; }
  }
  int n_rooms = 0; in >> n_rooms;
  int t_wins[6] = {}, t_tot[6] = {}, w_wins[6] = {}, t_pass[6] = {};
  printf("TIER ROOM   SIZE   ARCH              SPAN   | RL%%   STEP | WALK%% |  J   D   L   G  dY(m) | VERDICT\n");
  printf("-----------------------------------------------------------------------------------------------------\n");
  for (int i = 0; i < n_rooms; ++i) {
    RoomSpec rm; int nb = 0;
    in >> rm.tier >> rm.room_id >> rm.rw >> rm.rh >> rm.arch >> rm.span_studs >> rm.num_anchors;
    in >> rm.start.x >> rm.start.y >> rm.start.z >> rm.goal.x >> rm.goal.y >> rm.goal.z >> rm.kill_y >> nb;
    rm.boxes.resize(nb);
    for (int b = 0; b < nb; ++b) in >> rm.boxes[b].x0 >> rm.boxes[b].x1 >> rm.boxes[b].y0 >> rm.boxes[b].y1 >> rm.boxes[b].z0 >> rm.boxes[b].z1;
    EvalStats rl = run_eval(rm, pols[rm.tier], masks[rm.tier], 16, false);
    EvalStats wk = run_eval(rm, pols[rm.tier], 1, 8, true);
    float rlp = 100.f * rl.wins / 16.f;
    float wkp = 100.f * wk.wins / 8.f;
    bool used_mech = (rl.avg_j + rl.avg_d + rl.avg_l + rl.avg_g) >= 0.8f;
    bool ok = (rlp >= 50.f) && (used_mech || rlp > wkp + 15.f);
    t_wins[rm.tier] += rl.wins; t_tot[rm.tier] += 16; w_wins[rm.tier] += wk.wins;
    if (ok) t_pass[rm.tier]++;
    printf(" T%d   #%02d   %dx%d   %-16s %5.0f  | %3.0f%%  %4.0f | %3.0f%%  | %3.1f %3.1f %3.1f %3.1f %4.1f | %s\n",
           rm.tier, rm.room_id + 1, rm.rw, rm.rh, rm.arch.c_str(), rm.span_studs,
           rlp, rl.avg_steps, wkp, rl.avg_j, rl.avg_d, rl.avg_l, rl.avg_g, rl.max_dy,
           ok ? "OK" : (rlp < 50.f ? "RL_HARD" : "BORING"));
  }
  printf("-----------------------------------------------------------------------------------------------------\n");
  for (int t = 1; t <= 5; ++t) {
    printf("SUMMARY T%d (%-8s): RL=%.1f%%  Walk=%.1f%%  PassedRooms=%d\n",
           t, pnames[t], 100.f * t_wins[t] / std::max(1, t_tot[t]), 100.f * w_wins[t] / std::max(1, t_tot[t] / 2), t_pass[t]);
  }
  return 0;
}
