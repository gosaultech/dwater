// damned_waters/engine/include/dw/moves.hpp
// Purpose: his kick, his dodge and the blow he takes, as movements in time. Each used to be a single pose he slid into and out of. Now:
//  - a kick: the weight goes onto the left leg and the right hip draws back; the knee comes up to his chest; the hip drives through and
//    the leg goes out behind it, all of him leaning away from it, his gun up in front of his chest and clear of the leg; it snaps back to the knee, comes down in front of him and he settles;
//  - a dodge, any way: he drops and pushes off the far foot, the near one reaches out, he lands low on it with his body still going, and
//    the far foot is drawn in after; his chest leans into it, then out of it, and his face stays where the danger is;
//  - a blow: his head and shoulders go first, his hips after, and he folds over it (his feet step by themselves: Character::feet).
// Where the feet are is given from where he stood when it began, so a foot on the ground stays where it is while he moves over it.
// Pure, unit-tested (tests/test_moves.cpp). Times go with dw/combat.hpp's: the kick lands at KICK_AT.
//
// ELI5: a flip-book's key drawings. Only the moments that matter are drawn; what's between them follows.
#ifndef DW_MOVES_HPP
#define DW_MOVES_HPP
#include <raylib.h>

#include <algorithm>
#include <cmath>

#include "dw/combat.hpp"

namespace dw::moves {

// x to his right, y up, z behind him (m); angles as the rig has them (rad: x - bows, + leans back or brings a leg or an arm forward;
// y + to his left; z + tips him to his left).
struct Body {
    Vector3 hips{};                          // off where they are standing
    Vector3 pelvis{}, spine{}, chest{};
    Vector3 foot_l{}, foot_r{};              // off where each stands, from where he began (y up off the ground)
    float toe_l = 0, toe_r = 0;              // + toes up
    Vector3 sho_l{}, sho_r{};                // his arms, if there's nothing in them
    float elb_l = 0, elb_r = 0;
    // A gun in both hands: moved in his chest's frame (m); 0..1 raised from where he carries it to in front of his chest, the barrel level
    // and over whatever his legs do; and his elbows lifted out to the sides (rad).
    Vector3 gun{};
    float raise = 0, flare = 0;
};
constexpr int WIDE = int(sizeof(Body) / sizeof(float));
struct Key { float t; Body b; };

// Between the keys: a curve that never runs past them, so a foot that is down stays down.
template <int N>
Body at(const Key (&k)[N], float t) {
    t = std::clamp(t, k[0].t, k[N - 1].t);
    int i = 0;
    while (i < N - 2 && t > k[i + 1].t) ++i;
    const float h = k[i + 1].t - k[i].t, u = (t - k[i].t) / h, u2 = u * u, u3 = u2 * u;
    Body out;
    auto ch = [](const Body& b, int c) { return reinterpret_cast<const float*>(&b)[c]; };
    auto rise = [&](int a, int c) { return (ch(k[a + 1].b, c) - ch(k[a].b, c)) / (k[a + 1].t - k[a].t); };
    auto slope = [&](int a, int c) {
        if (a == 0 || a == N - 1) return 0.0f;
        const float p = rise(a - 1, c), q = rise(a, c);
        return p * q <= 0 ? 0.0f : 2 * p * q / (p + q);
    };
    for (int c = 0; c < WIDE; ++c)
        reinterpret_cast<float*>(&out)[c] = (2 * u3 - 3 * u2 + 1) * ch(k[i].b, c) + (u3 - 2 * u2 + u) * h * slope(i, c) + (-2 * u3 + 3 * u2) * ch(k[i + 1].b, c) + (u3 - u2) * h * slope(i + 1, c);
    return out;
}

// ── The kick ──
// How far it carries him forward by `t` (m): the step he comes down on.
constexpr float KICK_STEP = 0.22f;
inline float kick_travel(float t) {
    const float k = std::clamp((t - 0.05f) / 0.36f, 0.0f, 1.0f);
    return KICK_STEP * k * k * (3 - 2 * k);
}
inline Body kick(float t) {
    static const Key K[] = {
        {0.00f, {{0, 0, 0}, {}, {}, {}, {}, {}, 0, 0, {0.40f, 0, 0.20f}, {0.35f, 0, -0.20f}, 1.30f, 1.35f, {}, 0, 0}},
        {0.06f, {{-0.050f, -0.065f, 0.040f}, {-0.10f, -0.24f, 0.05f}, {-0.16f, 0.08f, 0}, {-0.08f, 0.14f, 0}, {}, {-0.01f, 0.06f, 0.09f}, 0, -0.50f, {0.45f, 0, 0.24f}, {0.28f, 0, -0.22f}, 1.70f, 1.70f, {0, 0.010f, 0.030f}, 0.40f, 0.06f}},
        {0.115f, {{-0.070f, -0.030f, 0.010f}, {0.10f, -0.06f, 0.08f}, {-0.24f, 0.04f, -0.04f}, {-0.16f, 0.04f, 0}, {}, {-0.03f, 0.52f, -0.24f}, 0, -0.10f, {0.45f, 0, 0.26f}, {0.22f, 0, -0.24f}, 1.95f, 1.85f, {0, 0.020f, 0.020f}, 0.92f, 0.16f}},
        {verbs::KICK_AT, {{-0.065f, -0.005f, -0.120f}, {0.36f, 0.38f, 0.12f}, {0.06f, -0.16f, -0.05f}, {0.02f, -0.24f, -0.05f}, {0, 0.020f, 0}, {-0.09f, 0.88f, -1.03f}, -0.12f, 1.25f, {0.32f, 0, 0.26f}, {0.02f, 0, -0.24f}, 2.02f, 1.80f, {0, 0.030f, -0.060f}, 1, 0.28f}},
        {0.235f, {{-0.060f, -0.020f, -0.145f}, {0.38f, 0.42f, 0.10f}, {0.10f, -0.20f, -0.04f}, {0.05f, -0.28f, -0.04f}, {0, 0.028f, 0}, {-0.09f, 0.86f, -1.10f}, -0.16f, 1.18f, {0.32f, 0, 0.26f}, {0.00f, 0, -0.24f}, 2.00f, 1.78f, {0, 0.035f, -0.070f}, 1, 0.30f}},
        {0.325f, {{-0.050f, -0.055f, -0.060f}, {0.12f, 0.15f, 0.05f}, {-0.18f, -0.06f, 0}, {-0.12f, -0.08f, 0}, {}, {-0.04f, 0.50f, -0.56f}, 0, 0.20f, {0.42f, 0, 0.25f}, {0.20f, 0, -0.24f}, 1.92f, 1.80f, {0, 0.010f, -0.010f}, 0.95f, 0.20f}},
        {0.425f, {{-0.010f, -0.130f, -0.050f}, {-0.14f, 0.04f, 0}, {-0.30f, 0, 0}, {-0.16f, 0.02f, 0}, {}, {0.0f, 0, -0.44f}, 0, 0.02f, {0.45f, 0, 0.22f}, {0.40f, 0, -0.22f}, 1.62f, 1.62f, {0, -0.045f, -0.020f}, 0.50f, 0.14f}},
        {0.520f, {{0, -0.085f, -0.010f}, {-0.09f, 0.01f, 0}, {-0.18f, 0, 0}, {-0.10f, 0, 0}, {0, 0.045f, -0.10f}, {0.0f, 0, -0.44f}, -0.20f, 0, {0.33f, 0, 0.17f}, {0.32f, 0, -0.17f}, 1.15f, 1.20f, {0, -0.015f, 0}, 0.14f, 0.05f}},
        {0.640f, {{0, -0.030f, 0}, {-0.04f, 0, 0}, {-0.08f, 0, 0}, {-0.04f, 0, 0}, {0, 0, -0.22f}, {0.0f, 0, -0.44f}, 0, 0, {0.18f, 0, 0.05f}, {0.18f, 0, -0.05f}, 0.70f, 0.72f, {}, 0, 0}},
    };
    return at(K, t);
}

// ── The dodge ──
constexpr float DODGE_FAR = verbs::DODGE_SPEED * verbs::DODGE_TIME / 3;       // m
// How far along it he is by `t`: a push, not a leap from nothing, then slowing as he lands.
inline float dodge_travel(float t) {
    const float k = std::clamp(t / verbs::DODGE_TIME, 0.0f, 1.0f), w = 1.12f * k * k / (k + 0.12f), left = 1 - w;
    return DODGE_FAR * (1 - left * left * left);
}
// `way`: where to, unit length, x to his right, y ahead of him.
inline Body dodge(float t, Vector2 way) {
    // Along the way he goes: his hips off his middle, the foot that reaches and the one that pushed; the rest as named. As if to his right.
    struct Go { float t, hips, drop, lean, bow, turn, reach, reach_up, push, push_up, push_toe, arms; };
    static const Go K[] = {
        {0.000f, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0},
        {0.050f, 0.025f, -0.105f, 0.12f, -0.20f, 0.10f, 0.03f, 0.030f, 0, 0, 0, 0.35f},
        {0.120f, 0.085f, -0.070f, 0.36f, -0.28f, 0.26f, 0.52f, 0.130f, 0, 0.015f, -0.45f, 1.0f},
        {0.205f, -0.010f, -0.120f, 0.30f, -0.36f, 0.20f, 1.00f, 0, 0.14f, 0.075f, -0.65f, 0.9f},
        {0.285f, 0.020f, -0.225f, 0.08f, -0.50f, 0.04f, 1.00f, 0, 0.50f, 0.085f, -0.25f, 0.55f},
        {0.360f, 0.045f, -0.190f, -0.08f, -0.44f, -0.06f, 1.00f, 0, 0.76f, 0, 0, 0.25f},
        {0.420f, 0.020f, -0.140f, -0.05f, -0.32f, -0.02f, 1.00f, 0, 0.76f, 0, 0, 0.1f},
    };
    constexpr int N = int(sizeof K / sizeof K[0]), W = int(sizeof(Go) / sizeof(float));
    t = std::clamp(t, 0.0f, K[N - 1].t);
    int i = 0;
    while (i < N - 2 && t > K[i + 1].t) ++i;
    auto ch = [](const Go& g, int c) { return reinterpret_cast<const float*>(&g)[c]; };
    const float h = K[i + 1].t - K[i].t, u = (t - K[i].t) / h, u2 = u * u, u3 = u2 * u;
    auto slope = [&](int a, int c) {
        if (a == 0 || a == N - 1) return 0.0f;
        const float p = (ch(K[a], c) - ch(K[a - 1], c)) / (K[a].t - K[a - 1].t), q = (ch(K[a + 1], c) - ch(K[a], c)) / (K[a + 1].t - K[a].t);
        return p * q <= 0 ? 0.0f : 2 * p * q / (p + q);
    };
    Go g{};
    for (int c = 0; c < W; ++c)
        reinterpret_cast<float*>(&g)[c] = (2 * u3 - 3 * u2 + 1) * ch(K[i], c) + (u3 - 2 * u2 + u) * h * slope(i, c) + (-2 * u3 + 3 * u2) * ch(K[i + 1], c) + (u3 - u2) * h * slope(i + 1, c);
    const float x = way.x, back = -way.y;
    const bool right = x > -0.3f;                                            // the foot that reaches out (straight back or ahead: the right)
    const float side = std::fabs(x);
    Body b;
    b.hips = {g.hips * x, g.drop, g.hips * back};
    // Sideways he tips into it; backward he sits back into it, bowed over his knees; ahead he goes in under it.
    b.pelvis = {0.30f * g.bow + 0.35f * g.lean * back, -0.80f * g.turn * x, -0.30f * g.lean * x};
    b.spine = {0.45f * g.bow + 0.20f * g.lean * back, 0.45f * g.turn * x, -0.40f * g.lean * x};
    b.chest = {0.25f * g.bow + 0.10f * g.lean * back, 0.35f * g.turn * x, -0.30f * g.lean * x};
    const Vector3 near{g.reach * DODGE_FAR * x + (right ? 1.0f : -1.0f) * 0.04f * std::min(g.reach, 1.0f), g.reach_up, g.reach * DODGE_FAR * back + 0.16f * back * std::min(g.reach, 1.0f)};
    const Vector3 far{g.push * DODGE_FAR * x, g.push_up, g.push * DODGE_FAR * back};
    (right ? b.foot_r : b.foot_l) = near, (right ? b.foot_l : b.foot_r) = far;
    (right ? b.toe_l : b.toe_r) = g.push_toe;
    (right ? b.toe_r : b.toe_l) = 0.18f * std::min(1.0f, g.reach_up / 0.1f);
    // Empty hands: the near arm goes out to catch him, the far one comes across.
    const float a = g.arms;
    const Vector3 out{0.35f + 0.35f * a * (1 - side), 0, 0.18f + 0.55f * a * side}, in{0.45f + 0.35f * a, 0, 0.12f - 0.10f * a};
    const float out_e = 0.9f - 0.15f * a, in_e = 1.1f + 0.5f * a;
    b.sho_r = right ? out : Vector3{in.x, in.y, -in.z}, b.elb_r = right ? out_e : in_e;      // (+ z takes his right arm away from him, his left in)
    b.sho_l = right ? in : Vector3{out.x, out.y, -out.z}, b.elb_l = right ? in_e : out_e;
    // A gun: up and in as he goes, dropping onto the landing, his elbows out for balance.
    b.gun = {-0.030f * a * x, 0.060f * a + 0.22f * (g.drop + 0.07f * a), 0.030f * a}, b.flare = 0.28f * a;
    return b;
}

// ── The blow ──  (his feet: Character's own steps)
inline Body blow(float t) {
    static const Key K[] = {
        {0.00f, {{}, {}, {}, {}, {}, {}, 0, 0, {0.30f, 0, -0.20f}, {0.30f, 0, 0.20f}, 0.9f, 0.9f, {}, 0, 0}},
        {0.07f, {{0.01f, -0.02f, 0.05f}, {0.04f, -0.05f, 0}, {0.20f, -0.10f, 0.05f}, {0.24f, -0.14f, 0.04f}, {}, {}, 0, 0, {0.75f, 0, -0.55f}, {0.60f, 0, 0.60f}, 0.6f, 0.6f, {0, 0.050f, 0.040f}, 0.25f, 0.55f}},
        {0.17f, {{0.02f, -0.07f, 0.10f}, {-0.10f, -0.06f, 0}, {0.02f, -0.12f, 0.08f}, {0.06f, -0.10f, 0.05f}, {}, {}, 0, 0, {0.65f, 0, -0.45f}, {0.55f, 0, 0.45f}, 1.0f, 1.0f, {0, 0.015f, 0.035f}, 0.10f, 0.40f}},
        {0.30f, {{0.01f, -0.13f, 0.06f}, {-0.20f, -0.02f, 0}, {-0.28f, -0.05f, 0.05f}, {-0.16f, -0.03f, 0.03f}, {}, {}, 0, 0, {0.50f, 0, -0.18f}, {0.50f, 0, 0.18f}, 1.6f, 1.6f, {0, -0.030f, 0.020f}, 0, 0.18f}},
        {0.45f, {{0, -0.08f, 0.02f}, {-0.12f, 0, 0}, {-0.20f, 0, 0.02f}, {-0.12f, 0, 0}, {}, {}, 0, 0, {0.30f, 0, -0.14f}, {0.30f, 0, 0.14f}, 1.3f, 1.3f, {0, -0.010f, 0}, 0, 0.05f}},
    };
    return at(K, t);
}

}  // namespace dw::moves
#endif
