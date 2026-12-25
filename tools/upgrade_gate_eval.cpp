// Strict Upgrade-Gate Verifier for Apex Clone Tycoon v3 Room Maze.
// Uses /home/james/Documents/Code/grapple-colony/src/colony_physics.hpp directly.
// Evaluates every room against ALL 6 kits (K0 Walk .. K5 Apex) using:
//   1) Real trained 360-deg .col1 policies (exact EPSILON_DIST=1.8m from colony_physics.hpp)
//   2) Analytical + simulated TAS/optimal geometric reach upper bound for every lower kit K0..K_{t-1}
//      (including exact 3D platform-to-platform BFS + real-room scripted probe with ceiling/wall/anchor checks)
//
// Input text format (backwards-compatible with room_builder.py eval_rooms.txt):
//   N_ROOMS
//   tier room_id rw rh arch span_studs num_anchors
//   sx sy sz gx gy gz kill_y
//   N_BOXES
//   x0 x1 y0 y1 z0 z1 [kind]   (kind: 0=TERRAIN, 1=ACCENT, 2=ANCHOR; optional)
//
// Usage:
//   ./upgrade_gate_eval <rooms.txt> [--trials 16] [--seed-audit] [--verbose] [--win-rad 1.8]

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <queue>
#include <string>
#include <vector>

#include "/home/james/Documents/Code/grapple-colony/src/colony_physics.hpp"

using namespace col;

static constexpr float M2S = 3.57f;

struct RoomSpec {
  int tier = 0, room_id = 0, rw = 0, rh = 0, num_anchors = 0;
  std::string arch;
  float span_studs = 0.f, kill_y = -10.f;
  Vec3 start{}, goal{};
  std::vector<AABB> boxes;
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
    size_t n_floats = (size_t)obs_dim * 2 + (size_t)h_dim * obs_dim + h_dim
                    + (size_t)h_dim * h_dim + h_dim + (size_t)act_dim * h_dim + act_dim;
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
      bool on = (a < 4)
             || (a == 4 && (ov_mask & ACT_BIT_JUMP))
             || (a == 5 && (ov_mask & ACT_BIT_DASH))
             || (a == 6 && (ov_mask & ACT_BIT_LEAP))
             || (a == 7 && (ov_mask & ACT_BIT_GRAPPLE));
      out[a] = on ? tanhf(clampf(s, -5.f, 5.f)) : -1.f;
    }
  }
};

static TechState make_kit_tech(int k, bool use_gameconfig_k4 = false) {
  if (k == 0) return default_tech(ACT_BIT_MOVE);
  if (k == 1) return default_tech(ACT_BIT_MOVE | ACT_BIT_JUMP);
  if (k == 2) return default_tech(ACT_BIT_MOVE | ACT_BIT_JUMP | ACT_BIT_DASH);
  if (k == 3) return default_tech(ACT_BIT_MOVE | ACT_BIT_JUMP | ACT_BIT_DASH | ACT_BIT_LEAP);
  if (k == 4) {
    TechState t = default_tech(ACT_BIT_MOVE | ACT_BIT_JUMP | ACT_BIT_DASH | ACT_BIT_LEAP | ACT_BIT_GRAPPLE);
    if (use_gameconfig_k4) { t.grapple_dist = 24.0f; t.grapple_accel = 12.0f; }
    return t;
  }
  TechState t = default_tech(ACT_BIT_MOVE | ACT_BIT_JUMP | ACT_BIT_DASH | ACT_BIT_LEAP | ACT_BIT_GRAPPLE);
  t.dash_cancel = 1;
  t.grapple_reset_leap = 1;
  t.grapple_dist = 32.0f;
  t.grapple_accel = 16.0f;
  t.dash_cd = 0.55f;
  return t;
}

static ZoneDef make_zone_from_room(const RoomSpec& rm, int max_ticks = 640) {
  ZoneDef z{};
  z.id = rm.room_id;
  z.death_y = rm.kill_y;
  z.death_half_xz = 2000.0f;
  z.max_ticks = max_ticks;
  z.n_boxes = std::min((int)rm.boxes.size(), MAX_BOXES);
  if ((int)rm.boxes.size() > MAX_BOXES) {
    fprintf(stderr, "WARNING: Room %d tier %d has %zu boxes (> MAX_BOXES=%d), truncating!\n",
            rm.room_id, rm.tier, rm.boxes.size(), MAX_BOXES);
  }
  for (int i = 0; i < z.n_boxes; ++i) z.boxes[i] = rm.boxes[i];
  z.n_spawns = 1;
  z.spawns[0][0] = rm.start.x; z.spawns[0][1] = rm.start.y; z.spawns[0][2] = rm.start.z;
  z.n_base_goals = 1;
  z.base_goals[0][0] = rm.goal.x; z.base_goals[0][1] = rm.goal.y; z.base_goals[0][2] = rm.goal.z;
  z.n_relic_goals = 0;
  return z;
}

// ---------- Exact simulated reach tables for K0..K3 (computed once at startup via colony_physics.hpp) ----------
struct KitReachEnv {
  float max_y = 0.f;
  // dy from -20..+32m (53 bins), stores max horizontal center-dist z from start ledge edge (add +0.6m for lip catch!)
  static constexpr int DY_MIN = -20, DY_MAX = 32, DY_N = DY_MAX - DY_MIN + 1;
  float max_h[DY_N];
  KitReachEnv() { for (int i = 0; i < DY_N; ++i) max_h[i] = -1.f; }
  float query_h(float dy) const {
    if (dy > max_y + 0.05f) return -1.f;
    int idx = (int)std::ceil(dy) - DY_MIN; // conservative: take upper bin
    if (idx < 0) idx = 0;
    if (idx >= DY_N) return -1.f;
    // Actually take max of floor(dy) for TRUE upper bound (safe: never underestimates reach!)
    int idx_lo = (int)std::floor(dy) - DY_MIN;
    if (idx_lo < 0) idx_lo = 0;
    if (idx_lo >= DY_N) return -1.f;
    return max_h[idx_lo];
  }
};

static KitReachEnv g_env[4];

static void step_raw(const ZoneDef& z, const TechState& tech, AgentState& st,
                     float fwd, float pitch_deg, bool jump, bool dash, bool leap, bool grapple) {
  st.pitch_deg = clamp_pitch_deg(pitch_deg);
  float act[8] = { fwd, 0.f, 0.f, 0.f, jump ? 1.f : -1.f, dash ? 1.f : -1.f, leap ? 1.f : -1.f, grapple ? 1.f : -1.f };
  float r = 0.f;
  step_tick(z, tech, st, act, r);
}

static AgentState run_to_edge(const ZoneDef& z, const TechState& tech, float edge_z = 0.f) {
  AgentState st{};
  st.pos = v3(0.f, 0.9f, edge_z - 12.f);
  st.goal = v3(0.f, 0.f, 500.f);
  st.yaw_deg = 0.f;
  st.ground_normal = v3(0.f, 1.f, 0.f);
  st.remaining_jumps = tech.max_jumps;
  st.is_grounded = 1; st.check_for_ground = 1; st.gravity_enabled = 1; st.can_grapple = 1;
  for (int i = 0; i < 200; ++i) {
    step_raw(z, tech, st, 1.f, 0.f, false, false, false, false);
    if (st.pos.z >= edge_z - 0.3f) break;
  }
  return st;
}

static void record_env(KitReachEnv& e, const AgentState& st) {
  float fy = st.pos.y + BASE_OFFSET_Y;
  float dz = st.pos.z;
  if (fy > e.max_y) e.max_y = fy;
  if (dz < 0.f) return;
  for (int d = KitReachEnv::DY_MIN; d <= KitReachEnv::DY_MAX; ++d) {
    if (fy >= float(d) && dz > e.max_h[d - KitReachEnv::DY_MIN]) e.max_h[d - KitReachEnv::DY_MIN] = dz;
  }
}

static void build_reach_envelopes() {
  ZoneDef z{};
  z.death_y = -1000.f; z.death_half_xz = 1000.f; z.max_ticks = 2000;
  z.n_boxes = 1;
  z.boxes[0] = make_box(-10.f, -2.f, -20.f, 10.f, 0.f, 0.f, BOX_TERRAIN);

  // K0 Walk
  {
    TechState tech = make_kit_tech(0);
    AgentState s = run_to_edge(z, tech);
    for (int t = 0; t < 180; ++t) {
      step_raw(z, tech, s, 1.f, 0.f, false, false, false, false);
      record_env(g_env[0], s);
      if (s.pos.y + BASE_OFFSET_Y < -22.f) break;
    }
    // Add lip catch tolerance for dy <= 0
    g_env[0].max_y = 0.0f;
  }
  // K1 Jumper
  {
    TechState tech = make_kit_tech(1);
    for (int j1 = 0; j1 <= 24; ++j1) {
      for (int j2 = 20; j2 <= 52; j2 += 2) {
        AgentState s = run_to_edge(z, tech);
        for (int t = 0; t < 160; ++t) {
          step_raw(z, tech, s, 1.f, 0.f, (t == j1 || t == j1 + j2), false, false, false);
          record_env(g_env[1], s);
          if (s.pos.y + BASE_OFFSET_Y < -22.f) break;
        }
      }
    }
    // Pure vertical
    for (int j2 = 20; j2 <= 45; ++j2) {
      AgentState s = run_to_edge(z, tech); s.vel = v3(0,0,0); s.pos = v3(0,0.9f,-5.f);
      for (int t = 0; t < 120; ++t) {
        step_raw(z, tech, s, 0.f, 0.f, (t == 0 || t == j2), false, false, false);
        g_env[1].max_y = fmaxf(g_env[1].max_y, s.pos.y + BASE_OFFSET_Y);
      }
    }
  }
  // K2 Dasher (mash dash, full cooldown exploit!)
  {
    TechState tech = make_kit_tech(2);
    for (int j1 : {0, 18}) {
      for (int j2 : {20, 45, 70, 95, 120}) {
        for (int d1 : {0, 10, 22, 36}) {
          for (float p : {-89.f, -60.f, -45.f, -30.f, -15.f, 0.f}) {
            AgentState s = run_to_edge(z, tech);
            for (int t = 0; t < 280; ++t) {
              step_raw(z, tech, s, 1.f, p, (t == j1 || t == j1 + j2), (t >= d1), false, false);
              record_env(g_env[2], s);
              if (s.pos.y + BASE_OFFSET_Y < -22.f) break;
            }
          }
        }
      }
    }
  }
  // K3 Leaper (mash dash + leap + optimal jump timing)
  {
    TechState tech = make_kit_tech(3);
    for (int j1 : {0, 18}) {
      for (int j2 : {20, 50, 85, 120}) {
        for (int l1 : {0, 18, 40, 65, 90}) {
          for (int d1 : {0, 1, 20, 45}) {
            for (float lp : {-89.f, -45.f, 0.f}) {
              for (float dp : {-89.f, -45.f, -20.f, 0.f}) {
                if (lp == -89.f && dp > -45.f) continue;
                AgentState s = run_to_edge(z, tech);
                for (int t = 0; t < 300; ++t) {
                  float p = (t == l1) ? lp : dp;
                  step_raw(z, tech, s, 1.f, p, (t == j1 || t == j1 + j2), (t >= d1), (t == l1), false);
                  record_env(g_env[3], s);
                  if (s.pos.y + BASE_OFFSET_Y < -22.f) break;
                }
              }
            }
          }
        }
      }
    }
  }
}

// ---------- Analytical / Upper-Bound Platform Graph Reachability ----------
static float aabb_horiz_gap(const AABB& a, const AABB& b) {
  float dx = 0.f;
  if (b.maxx < a.minx) dx = a.minx - b.maxx;
  else if (a.maxx < b.minx) dx = b.minx - a.maxx;
  float dz = 0.f;
  if (b.maxz < a.minz) dz = a.minz - b.maxz;
  else if (a.maxz < b.minz) dz = b.minz - a.maxz;
  return sqrtf(dx * dx + dz * dz);
}

static bool point_on_box_top(const AABB& b, Vec3 p, float margin = 0.8f) {
  return p.x >= b.minx - margin && p.x <= b.maxx + margin
      && p.z >= b.minz - margin && p.z <= b.maxz + margin
      && fabsf(p.y - b.maxy) <= 2.2f;
}

static float point_dist_to_box_top(const AABB& b, Vec3 p) {
  float dx = p.x - clampf(p.x, b.minx, b.maxx);
  float dz = p.z - clampf(p.z, b.minz, b.maxz);
  float dy = p.y - b.maxy;
  return sqrtf(dx * dx + dy * dy + dz * dz);
}

// Returns true if upper-bound BFS ignoring walls/ceilings finds a path from start box to goal box.
// For K4, also checks whether ANY reachable point from a platform is within grapple_dist of any anchor,
// and if so conservatively assumes the anchor lets K4 reach any box within grapple swing range (or tests via scripted sim).
static bool upper_bound_reach(const RoomSpec& rm, int kit, bool use_gc_k4, bool* out_used_anchor = nullptr) {
  if (out_used_anchor) *out_used_anchor = false;
  int nb = (int)rm.boxes.size();
  // Filter walkable surface boxes (exclude thin overhead anchors for standing, and exclude pure tiny anchors)
  std::vector<int> walkable;
  std::vector<int> anchors;
  for (int i = 0; i < nb; ++i) {
    const AABB& b = rm.boxes[i];
    if (b.kind == BOX_ANCHOR) {
      anchors.push_back(i);
      continue;
    }
    // Check if box has walkable top (>= 0.8m x 0.8m)
    if ((b.maxx - b.minx) >= 0.8f && (b.maxz - b.minz) >= 0.8f) walkable.push_back(i);
  }
  if (walkable.empty()) return false;

  int nw = (int)walkable.size();
  std::vector<uint8_t> vis(nw, 0);
  std::queue<int> q;
  for (int wi = 0; wi < nw; ++wi) {
    if (point_on_box_top(rm.boxes[walkable[wi]], v3(rm.start.x, rm.start.y - 0.9f, rm.start.z), 1.5f)
        || point_dist_to_box_top(rm.boxes[walkable[wi]], v3(rm.start.x, rm.start.y - 0.9f, rm.start.z)) <= 2.2f) {
      vis[wi] = 1; q.push(wi);
    }
  }
  if (q.empty()) {
    // Fallback: closest box to start
    int best = 0; float bd = 1e9f;
    for (int wi = 0; wi < nw; ++wi) {
      float d = point_dist_to_box_top(rm.boxes[walkable[wi]], rm.start);
      if (d < bd) { bd = d; best = wi; }
    }
    vis[best] = 1; q.push(best);
  }

  // Goal box: any walkable box touching goal (within EPSILON_DIST=1.8m) OR closest top surface containing goal
  std::vector<uint8_t> is_goal(nw, 0);
  for (int wi = 0; wi < nw; ++wi) {
    const AABB& b = rm.boxes[walkable[wi]];
    if (point_dist_to_box_top(b, rm.goal) <= EPSILON_DIST + 0.5f) is_goal[wi] = 1;
    // Also mark if goal lies directly above box top (human standing on box reaches goal)
    if (rm.goal.x >= b.minx - 0.5f && rm.goal.x <= b.maxx + 0.5f
        && rm.goal.z >= b.minz - 0.5f && rm.goal.z <= b.maxz + 0.5f
        && rm.goal.y >= b.maxy - 0.5f && rm.goal.y <= b.maxy + 2.5f) is_goal[wi] = 1;
  }

  // Conservative lip margin for edge-to-edge jumps (+0.75m = CAPSULE_RADIUS 0.5 + GROUND_RADIUS 0.25)
  const float LIP_MARGIN = 0.75f;
  const float gdist = (kit == 4) ? (use_gc_k4 ? 24.0f : 22.0f) : 0.f;

  // Track which anchors K4 could latch onto from visited platforms
  std::vector<uint8_t> vis_anc(anchors.size(), 0);

  while (!q.empty()) {
    int ui = q.front(); q.pop();
    if (is_goal[ui]) return true;
    const AABB& A = rm.boxes[walkable[ui]];

    // Direct K0..K3 platform-to-platform jump
    int env_k = std::min(kit, 3);
    for (int vi = 0; vi < nw; ++vi) {
      if (vis[vi]) continue;
      const AABB& B = rm.boxes[walkable[vi]];
      float dy = B.maxy - A.maxy;
      float gap = aabb_horiz_gap(A, B);
      if (kit == 0) {
        if (dy <= 0.50f && gap <= 1.25f) { vis[vi] = 1; q.push(vi); }
        else if (dy < -0.50f) {
          float mh = g_env[0].query_h(dy);
          if (mh >= 0.f && gap <= mh + LIP_MARGIN) { vis[vi] = 1; q.push(vi); }
        }
      } else {
        // Also check stepping up onto a taller platform when already horizontally adjacent (gap=0)
        float mh = g_env[env_k].query_h(dy);
        if (mh >= 0.f && gap <= mh + LIP_MARGIN) {
          vis[vi] = 1; q.push(vi);
        } else if (gap <= 0.6f && dy <= g_env[env_k].max_y + 0.5f) {
          vis[vi] = 1; q.push(vi);
        }
      }
    }

    // For K4, also allow grappling ANY anchor or ANY box face within (K3 reach + gdist)!
    if (kit == 4) {
      // Check every anchor: can K3's air envelope get within gdist of the anchor surface?
      for (size_t ai = 0; ai < anchors.size(); ++ai) {
        if (vis_anc[ai]) continue;
        const AABB& ANC = rm.boxes[anchors[ai]];
        float gap = aabb_horiz_gap(A, ANC);
        // Minimum vertical separation between A's reachable height [A.maxy .. A.maxy + g_env[3].max_y] and ANC
        // Conservative: assume agent can fly anywhere within horiz = max_h(dy) around A, up to max_y = 29.7m!
        float anc_dy_lo = ANC.miny - A.maxy;
        // Distance from K3 apex (A.maxy + 20m horiz, or direct edge) to ANC: check coarse radial check
        bool in_range = false;
        // Check direct from A surface (offset +1.0m center height)
        float vgap_lo = std::max(0.f, ANC.miny - (A.maxy + 1.0f));
        if (gap * gap + vgap_lo * vgap_lo <= (gdist + 0.5f) * (gdist + 0.5f)) in_range = true;
        // Check from K3 flying envelope toward ANC
        for (int dy_off = -4; dy_off <= 30; dy_off += 2) {
          float mh = g_env[3].query_h((float)dy_off);
          if (mh < 0.f) continue;
          float hrem = std::max(0.f, gap - mh);
          float ay = A.maxy + float(dy_off) + 0.9f;
          float vrem = 0.f;
          if (ay < ANC.miny) vrem = ANC.miny - ay;
          else if (ay > ANC.maxy) vrem = ay - ANC.maxy;
          if (hrem * hrem + vrem * vrem <= (gdist + 0.5f) * (gdist + 0.5f)) { in_range = true; break; }
        }
        (void)anc_dy_lo;
        if (in_range) {
          vis_anc[ai] = 1;
          if (out_used_anchor) *out_used_anchor = true;
          // From an anchor, K4 gets pulled near the anchor and can swing/drop onto any box B within K2+dash swing range!
          // Very conservative upper bound: from anchor top/center, can reach any box B within 25m horiz & dy <= +8m!
          for (int vi = 0; vi < nw; ++vi) {
            if (vis[vi]) continue;
            const AABB& B = rm.boxes[walkable[vi]];
            float g2 = aabb_horiz_gap(ANC, B);
            float dy2 = B.maxy - (ANC.miny);
            if (dy2 <= 10.f && g2 <= 32.f) { vis[vi] = 1; q.push(vi); }
          }
        }
      }
      // Also check direct grapple onto any tall non-anchor solid box B within K3_reach + gdist!
      for (int vi = 0; vi < nw; ++vi) {
        if (vis[vi]) continue;
        const AABB& B = rm.boxes[walkable[vi]];
        float gap = aabb_horiz_gap(A, B);
        // If agent can get within gdist of B's side face while >= B.maxy - 16m, can grapple onto B's lip!
        bool can_latch_B = false;
        for (int dy_off = -4; dy_off <= 30; dy_off += 2) {
          float mh = g_env[3].query_h((float)dy_off);
          if (mh < 0.f) continue;
          float hrem = std::max(0.f, gap - mh);
          float ay = A.maxy + float(dy_off) + 0.9f;
          float vrem = (ay < B.miny) ? (B.miny - ay) : ((ay > B.maxy) ? (ay - B.maxy) : 0.f);
          if (hrem * hrem + vrem * vrem <= (gdist + 0.5f) * (gdist + 0.5f) && ay >= B.maxy - gdist) {
            can_latch_B = true;
            break;
          }
        }
        if (can_latch_B) { vis[vi] = 1; q.push(vi); }
      }
    }
  }
  return false;
}

// ---------- Scripted Optimal Physics Probe inside the REAL room AABBs ----------
// Tries direct optimal jump/dash/leap/grapple trajectories from start toward goal AND toward each anchor/wall!
static bool scripted_probe_room(const RoomSpec& rm, int kit, bool use_gc_k4 = false) {
  ZoneDef z = make_zone_from_room(rm, 700);
  TechState tech = make_kit_tech(kit, use_gc_k4);

  auto try_target = [&](Vec3 target, int mode, float pitch_jump, int j1, int j2, int l1, int d1, bool hold_g) -> bool {
    AgentState st{};
    st.pos = v3(rm.start.x, rm.start.y + 0.2f, rm.start.z);
    st.goal = rm.goal;
    Vec3 dg = target - st.pos;
    st.yaw_deg = wrap_yaw_deg(atan2f(dg.x, dg.z) * 57.2957795f);
    st.pitch_deg = pitch_jump;
    st.ground_normal = v3(0, 1, 0);
    st.remaining_jumps = tech.max_jumps;
    st.is_grounded = 1; st.check_for_ground = 1; st.gravity_enabled = 1; st.can_grapple = 1;

    for (int t = 0; t < 350; ++t) {
      Vec3 toG = rm.goal - st.pos;
      float aim_g = wrap_yaw_deg(atan2f(toG.x, toG.z) * 57.2957795f);
      Vec3 toT = target - st.pos;
      float aim_t = wrap_yaw_deg(atan2f(toT.x, toT.z) * 57.2957795f);
      bool near_t = (sqrtf(toT.x * toT.x + toT.z * toT.z) < 2.5f && st.pos.y >= target.y - 1.5f);
      st.yaw_deg = (mode == 1 && !near_t) ? aim_t : aim_g;

      float dist_t = len(toT);
      float pitch_t = -atan2f(toT.y, fmaxf(sqrtf(toT.x * toT.x + toT.z * toT.z), 0.1f)) * 57.2957795f;
      bool want_j = false, want_d = false, want_l = false, want_g = false;
      float use_p = pitch_jump;

      if (kit == 0) {
        use_p = 0.f;
      } else if (kit == 1) {
        want_j = (t == j1 || t == j1 + j2);
        use_p = 0.f;
      } else if (kit == 2) {
        want_j = (t == j1 || t == j1 + j2);
        want_d = (t >= d1);
        use_p = pitch_jump;
      } else if (kit == 3) {
        want_j = (t == j1 || t == j1 + j2);
        want_l = (t == l1);
        want_d = (t >= d1);
        use_p = (t == l1 && pitch_jump > -35.f) ? 0.f : pitch_jump;
      } else {
        // K4 scripted optimal grapple: aim at target when in range & hold grapple until past/above it!
        want_j = (t == j1 || t == j1 + j2);
        want_l = (t == l1);
        want_d = (t >= d1);
        if (hold_g && dist_t <= tech.grapple_dist + 0.5f && toT.y >= -6.0f) {
          use_p = pitch_t;
          want_g = true;
        }
        if (st.is_grappling && (len(st.grapple_anchor - st.pos) < 3.5f || st.pos.y > st.grapple_anchor.y - 0.5f)) {
          want_g = false;
        }
      }
      step_raw(z, tech, st, 1.f, use_p, want_j, want_d, want_l, want_g);
      Vec3 feet = v3(st.pos.x, st.pos.y + BASE_OFFSET_Y, st.pos.z);
      if (dist(feet, rm.goal) <= EPSILON_DIST) return true;
      // Also count landing on the goal box top surface (human can just walk to the crystal!)
      if (fabsf(feet.x - rm.goal.x) <= 2.8f && fabsf(feet.z - rm.goal.z) <= 2.8f && fabsf(feet.y - rm.goal.y) <= 1.2f && st.is_grounded) return true;
      if (st.pos.y <= rm.kill_y) return false;
    }
    return false;
  };

  if (kit == 0) return try_target(rm.goal, 0, 0.f, 0, 0, 0, 999, false);
  if (kit == 1) {
    for (int j1 : {0, 8, 18, 28, 38, 50})
      for (int j2 : {20, 32, 46})
        if (try_target(rm.goal, 0, 0.f, j1, j2, 999, 999, false)) return true;
    return false;
  }
  if (kit == 2) {
    for (int j1 : {0, 12, 24, 38})
      for (int j2 : {22, 45, 70})
        for (int d1 : {0, 12, 28, 45})
          for (float p : {-89.f, -60.f, -45.f, -25.f, 0.f})
            if (try_target(rm.goal, 0, p, j1, j2, 999, d1, false)) return true;
    return false;
  }
  if (kit == 3) {
    for (int j1 : {0, 18, 35})
      for (int j2 : {25, 55, 85})
        for (int l1 : {0, 18, 40, 65})
          for (int d1 : {0, 1, 20, 45})
            for (float p : {-89.f, -45.f, -20.f, 0.f})
              if (try_target(rm.goal, 0, p, j1, j2, l1, d1, false)) return true;
    return false;
  }
  // K4: try direct to goal AND via every anchor box center AND elevated box edges
  // Includes save-leap (climb w/ jumps+dash, latch anchor, release w/ leap!) AND hang-to-recharge-dash!
  std::vector<Vec3> targets = { rm.goal };
  for (const auto& b : rm.boxes) {
    if (b.kind == BOX_ANCHOR) {
      targets.push_back(v3((b.minx + b.maxx) * 0.5f, (b.miny + b.maxy) * 0.5f, (b.minz + b.maxz) * 0.5f));
    } else if (b.maxy > rm.start.y + 3.f) {
      targets.push_back(v3((b.minx + b.maxx) * 0.5f, b.maxy - 0.5f, (b.minz + b.maxz) * 0.5f));
    }
  }
  for (const auto& tgt : targets) {
    for (int l1 : {0, 18, 40})
      for (int d1 : {0, 1, 22})
        for (float p : {-45.f, -15.f, 0.f})
          if (try_target(tgt, 1, p, 12, 42, l1, d1, true)) return true;
  }
  // Extra K4 hang-recharge-dash + save-leap 2-stage exploit probe (targets mid-anchor -> goal/goal-anchor)
  std::vector<Vec3> ancs;
  for (const auto& b : rm.boxes) {
    if (b.kind == BOX_ANCHOR) ancs.push_back(v3((b.minx + b.maxx) * 0.5f, (b.miny + b.maxy) * 0.5f, (b.minz + b.maxz) * 0.5f));
  }
  for (const auto& mid_a : ancs) {
    if (len(mid_a - rm.goal) < 5.0f) continue;
    for (int wait_t : {0, 50, 100}) {
      for (int save_l : {0, 1}) {
        for (float rel_p : {-60.f, -35.f, -10.f}) {
          AgentState st{};
          st.pos = v3(rm.start.x, rm.start.y + 0.2f, rm.start.z);
          st.goal = rm.goal;
          Vec3 dg = rm.goal - st.pos;
          st.yaw_deg = wrap_yaw_deg(atan2f(dg.x, dg.z) * 57.2957795f);
          st.ground_normal = v3(0, 1, 0);
          st.remaining_jumps = tech.max_jumps;
          st.is_grounded = 1; st.check_for_ground = 1; st.gravity_enabled = 1; st.can_grapple = 1;
          bool hit = false, rel = false; int ht = 0;
          for (int t = 0; t < 550; ++t) {
            bool wj = (t == 18 || t == 48);
            bool wd = (!hit) || rel;
            bool wl = (!save_l && t == 18) || (save_l && rel && !st.has_leapt);
            bool wg = false;
            float use_p = -65.f;
            Vec3 aim_v = rm.goal - st.pos;
            if (!hit) {
              Vec3 toM = mid_a - st.pos;
              aim_v = toM;
              if (len(toM) <= tech.grapple_dist + 0.5f && toM.y > -4.f) {
                use_p = -atan2f(toM.y, fmaxf(sqrtf(toM.x * toM.x + toM.z * toM.z), 0.01f)) * 57.2957795f;
                wg = true;
              }
            } else if (!rel) {
              wg = true; wd = false;
              if (t - ht >= wait_t) { wg = false; rel = true; }
            } else {
              use_p = rel_p;
              // Latch closest reachable anchor closer to goal!
              float best_gd = 1e9f;
              for (const auto& ga : ancs) {
                if (len(ga - mid_a) < 2.0f) continue;
                float d = len(ga - st.pos);
                if (d <= tech.grapple_dist + 0.5f && len(ga - rm.goal) < best_gd) {
                  best_gd = len(ga - rm.goal);
                  aim_v = ga - st.pos;
                  use_p = -atan2f(aim_v.y, fmaxf(sqrtf(aim_v.x * aim_v.x + aim_v.z * aim_v.z), 0.01f)) * 57.2957795f;
                  wg = true;
                }
              }
            }
            st.yaw_deg = wrap_yaw_deg(atan2f(aim_v.x, aim_v.z) * 57.2957795f);
            int pg = st.grapple_fires;
            step_raw(z, tech, st, 1.f, use_p, wj, wd, wl, wg);
            if (st.grapple_fires > pg && !hit) { hit = true; ht = t; }
            Vec3 feet = v3(st.pos.x, st.pos.y + BASE_OFFSET_Y, st.pos.z);
            if (dist(feet, rm.goal) <= EPSILON_DIST) return true;
            if (fabsf(feet.x - rm.goal.x) <= 3.5f && fabsf(feet.z - rm.goal.z) <= 3.5f && fabsf(feet.y - rm.goal.y) <= 1.2f && st.is_grounded) return true;
            if (st.pos.y <= rm.kill_y) break;
          }
        }
      }
    }
  }
  return false;
}

// ---------- RL Policy Evaluation (exact colony_physics.hpp step_decision!) ----------
struct EvalStats {
  int wins = 0, falls = 0, timeouts = 0;
  float avg_steps = 0.f, avg_j = 0.f, avg_d = 0.f, avg_l = 0.f, avg_g = 0.f, max_dy = 0.f;
};

static EvalStats eval_rl(const RoomSpec& rm, const Policy& pol, int kit, int trials, float win_rad, bool use_gc_k4 = false) {
  EvalStats out{};
  TechState tech = make_kit_tech(kit, use_gc_k4);
  ZoneDef z = make_zone_from_room(rm, 640); // 160 decisions * 4 ticks
  const int max_dec = 160;
  float win_steps = 0.f;

  for (int tr = 0; tr < trials; ++tr) {
    AgentState st{};
    float jx = (trials == 1) ? 0.f : (((tr % 4) - 1.5f) * 0.35f);
    float jz = (trials == 1) ? 0.f : (((tr / 4) - 1.5f) * 0.35f);
    st.pos = v3(rm.start.x + jx, rm.start.y + 0.1f, rm.start.z + jz);
    st.goal = rm.goal;
    Vec3 dg = st.goal - st.pos;
    st.yaw_deg = wrap_yaw_deg(atan2f(dg.x, dg.z) * 57.2957795f);
    st.pitch_deg = 0.f;
    st.ground_normal = v3(0, 1, 0);
    st.initial_euc_dist = fmaxf(dist(st.pos, st.goal), 1e-6f);
    st.best_euc_dist = st.initial_euc_dist;
    st.remaining_jumps = tech.max_jumps;
    st.check_for_ground = 1;
    st.gravity_enabled = 1;
    st.can_grapple = 1;
    handle_ground(z, tech, st);
    update_avail_grapple(z, tech, st);
    for (int i = 0; i < OBS_DIM; ++i) st.obs_stack[i] = 0.f;
    collect_frame_obs(z, tech, st, st.obs_stack + (OBS_DIM - FRAME_OBS));

    float peak_y = st.pos.y;
    bool won = false, fell = false;
    int step = 0;
    for (; step < max_dec; ++step) {
      float act[8];
      if (kit == 0) {
        Vec3 toG = st.goal - st.pos;
        float aim = wrap_yaw_deg(atan2f(toG.x, toG.z) * 57.2957795f);
        float dYaw = fmodf(aim - st.yaw_deg + 540.f, 360.f) - 180.f;
        act[0] = 1.f; act[1] = 0.f; act[2] = clampf(dYaw / 32.f, -1.f, 1.f); act[3] = 0.f;
        act[4] = -1.f; act[5] = -1.f; act[6] = -1.f; act[7] = -1.f;
      } else {
        pol.infer(st.obs_stack, act, tech.action_mask);
      }
      float rw = 0.f;
      EndCond ec = step_decision(z, tech, st, act, rw);
      if (st.pos.y > peak_y) peak_y = st.pos.y;
      Vec3 feet = v3(st.pos.x, st.pos.y + BASE_OFFSET_Y, st.pos.z);
      if (ec == END_SUCCESS || dist(feet, rm.goal) <= win_rad) { won = true; break; }
      if (ec == END_FAIL) { fell = true; break; }
      if (ec == END_TIMEOUT) break;
    }
    if (won) { out.wins++; win_steps += (step + 1); }
    else if (fell) out.falls++;
    else out.timeouts++;
    out.avg_j += st.jump_fires;
    out.avg_d += st.dash_fires;
    out.avg_l += st.leap_fires;
    out.avg_g += st.grapple_fires;
    out.max_dy += (peak_y - rm.start.y);
  }
  out.avg_steps = out.wins ? (win_steps / out.wins) : 999.f;
  out.avg_j /= trials; out.avg_d /= trials; out.avg_l /= trials; out.avg_g /= trials; out.max_dy /= trials;
  return out;
}

static std::vector<RoomSpec> load_rooms(const char* path) {
  std::ifstream in(path);
  std::vector<RoomSpec> rooms;
  if (!in) { fprintf(stderr, "Cannot open %s\n", path); return rooms; }
  int n = 0; in >> n;
  for (int i = 0; i < n; ++i) {
    RoomSpec rm;
    int nb = 0;
    in >> rm.tier >> rm.room_id >> rm.rw >> rm.rh >> rm.arch >> rm.span_studs >> rm.num_anchors;
    in >> rm.start.x >> rm.start.y >> rm.start.z >> rm.goal.x >> rm.goal.y >> rm.goal.z >> rm.kill_y >> nb;
    std::string dummy;
    std::getline(in, dummy); // consume rest of line
    rm.boxes.resize(nb);
    for (int b = 0; b < nb; ++b) {
      std::string line;
      std::getline(in, line);
      while (line.empty() && in.good()) std::getline(in, line);
      int kind = 0;
      int cnt = sscanf(line.c_str(), "%f %f %f %f %f %f %d",
                       &rm.boxes[b].minx, &rm.boxes[b].maxx,
                       &rm.boxes[b].miny, &rm.boxes[b].maxy,
                       &rm.boxes[b].minz, &rm.boxes[b].maxz, &kind);
      if (cnt < 6) { fprintf(stderr, "Bad box line: %s\n", line.c_str()); }
      rm.boxes[b].kind = uint8_t(kind);
      rm.boxes[b].pad[0] = rm.boxes[b].pad[1] = rm.boxes[b].pad[2] = 0;
    }
    rooms.push_back(rm);
  }
  return rooms;
}

int main(int argc, char** argv) {
  if (argc < 2) { fprintf(stderr, "Usage: %s <rooms.txt> [--trials 16] [--verbose] [--win-rad 1.8] [--gc-k4] [--skip-opt]\n", argv[0]); return 1; }
  const char* path = argv[1];
  int trials = 16;
  bool verbose = false;
  bool gc_k4 = false;
  bool skip_opt = false;
  float win_rad = EPSILON_DIST; // 1.8f exact colony_physics.hpp!
  for (int i = 2; i < argc; ++i) {
    if (strcmp(argv[i], "--trials") == 0 && i + 1 < argc) trials = atoi(argv[++i]);
    else if (strcmp(argv[i], "--verbose") == 0) verbose = true;
    else if (strcmp(argv[i], "--win-rad") == 0 && i + 1 < argc) win_rad = (float)atof(argv[++i]);
    else if (strcmp(argv[i], "--gc-k4") == 0) gc_k4 = true;
    else if (strcmp(argv[i], "--skip-opt") == 0) skip_opt = true;
  }

  const char* pnames[6] = { "walk", "jumper", "dasher", "leaper", "grappler", "apex" };
  Policy pols[6];
  for (int k = 1; k <= 5; ++k) {
    std::string pp = std::string("/home/james/Documents/Code/roblox-clone-tycoon/baked/") + pnames[k] + ".col1";
    if (!pols[k].load(pp)) { fprintf(stderr, "Failed loading %s\n", pp.c_str()); return 1; }
  }

  if (!skip_opt) build_reach_envelopes();
  auto rooms = load_rooms(path);
  if (rooms.empty()) return 1;

  if (!skip_opt) {
    printf("Reach Envelopes (colony_physics.hpp exact simulation, mash-dash upper bound):\n");
    for (int k = 0; k <= 3; ++k) {
      printf("  K%d %-8s: max_y=%5.2fm(%5.1fs) | dx@dy=0=%5.2fm(%5.1fs) | dx@dy+4=%5.2fm(%5.1fs) | dx@dy+10=%5.2fm(%5.1fs) | dx@dy+15=%5.2fm(%5.1fs)\n",
             k, pnames[k],
             g_env[k].max_y, g_env[k].max_y * M2S,
             g_env[k].query_h(0), g_env[k].query_h(0) * M2S,
             g_env[k].query_h(4), g_env[k].query_h(4) * M2S,
             g_env[k].query_h(10), g_env[k].query_h(10) * M2S,
             g_env[k].query_h(15), g_env[k].query_h(15) * M2S);
    }
    printf("  K4 grappler: tether=%.1fm(%.1fs) | K5 apex: tether=32.0m(114.2s) reset_leap=1 dash_cancel=1 dash_cd=0.55\n\n",
           gc_k4 ? 24.0f : 22.0f, (gc_k4 ? 24.0f : 22.0f) * M2S);
  }

  // Per-tier aggregates across K0..K5 RL + Optimal upper bound & scripted probe for K_{t-1}
  int rl_wins[6][6] = {};
  int rl_tots[6][6] = {};
  int ub_pass[6][6] = {};    // upper bound BFS pass count
  int scr_pass[6][6] = {};   // scripted probe pass count
  int tier_cnt[6] = {};
  int strict_ok[6] = {};     // rooms where K_{t-1} RL==0 && OPT==0 && K_t RL>=85%

  if (verbose) {
    printf("T  ID  SIZE ARCH              SPAN  | K0   K1   K2   K3   K4   K5   | UB(k-1) SCR(k-1) | STATUS\n");
    printf("------------------------------------------------------------------------------------------------\n");
  }

  for (const auto& rm : rooms) {
    int t = rm.tier;
    if (t < 1 || t > 5) continue;
    tier_cnt[t]++;
    int kpct[6] = {};
    for (int k = 0; k <= 5; ++k) {
      int tr = (k == 0) ? std::min(trials, 8) : trials;
      EvalStats st = eval_rl(rm, pols[k], k, tr, win_rad, gc_k4);
      rl_wins[t][k] += st.wins;
      rl_tots[t][k] += tr;
      kpct[k] = (int)lroundf(100.f * st.wins / tr);
    }
    bool ub_prev = false, scr_prev = false;
    if (!skip_opt) {
      for (int k = 0; k < t; ++k) {
        bool u = upper_bound_reach(rm, k, gc_k4);
        bool s = u ? scripted_probe_room(rm, k, gc_k4) : false;
        if (u) ub_pass[t][k]++;
        if (s) scr_pass[t][k]++;
        if (k == t - 1) { ub_prev = u; scr_prev = s; }
      }
    }
    bool ok = (kpct[t] >= 85) && (kpct[t - 1] == 0) && (!ub_prev) && (!scr_prev);
    if (ok) strict_ok[t]++;
    if (verbose) {
      const char* status = ok ? "STRICT_OK"
        : (kpct[t - 1] > 0 ? "RL_BYPASS"
        : (scr_prev ? "TAS_BYPASS"
        : (ub_prev ? "UB_OPEN"
        : (kpct[t] < 85 ? "RL_LOW" : "OTHER"))));
      printf("T%d #%02d %dx%d %-17s %5.0f | %3d%% %3d%% %3d%% %3d%% %3d%% %3d%% | %-7s %-8s | %s\n",
             t, rm.room_id + 1, rm.rw, rm.rh, rm.arch.c_str(), rm.span_studs,
             kpct[0], kpct[1], kpct[2], kpct[3], kpct[4], kpct[5],
             skip_opt ? "SKIP" : (ub_prev ? "REACH" : "0_PROV"),
             skip_opt ? "SKIP" : (scr_prev ? "BYPASS" : "0%"),
             status);
    }
  }

  printf("\n=== RL POLICY PASS-RATE MATRIX (win_rad=%.2fm=%.1fs, %d trials/room) ===\n", win_rad, win_rad * M2S, trials);
  printf("TIER  N   |  K0_Walk  K1_Jump  K2_Dash  K3_Leap  K4_Grap  K5_Apex | K_{t-1} UB  K_{t-1} SCR | STRICT_OK\n");
  printf("---------------------------------------------------------------------------------------------------------\n");
  for (int t = 1; t <= 5; ++t) {
    if (tier_cnt[t] == 0) continue;
    printf(" T%d  %3d  |", t, tier_cnt[t]);
    for (int k = 0; k <= 5; ++k) {
      float pct = 100.f * rl_wins[t][k] / std::max(1, rl_tots[t][k]);
      printf("  %5.1f%% ", pct);
    }
    if (!skip_opt) {
      printf(" |   %3d/%-3d     %3d/%-3d   |  %3d/%-3d\n",
             ub_pass[t][t - 1], tier_cnt[t], scr_pass[t][t - 1], tier_cnt[t], strict_ok[t], tier_cnt[t]);
    } else {
      printf(" |    SKIP        SKIP     |   SKIP\n");
    }
  }
  if (!skip_opt) {
    printf("\n=== LOWER-TIER UPPER-BOUND (UB) & SCRIPTED TAS (SCR) BYPASS COUNTS ===\n");
    for (int t = 1; t <= 5; ++t) {
      if (tier_cnt[t] == 0) continue;
      printf(" T%d (%2d rooms):", t, tier_cnt[t]);
      for (int k = 0; k < t; ++k) printf("  K%d=%d/%d(scr=%d)", k, ub_pass[t][k], tier_cnt[t], scr_pass[t][k]);
      printf("\n");
    }
  }
  return 0;
}
