// damned_waters/engine/include/dw/manner.hpp
// Purpose: how each of the Drowned carries what's left of it. No two alike, and nothing in them that a living body does:
//  - Manner: its own walk, out of the captured ones (dw/mocap.hpp): two of them mixed, or seen in a mirror, at its own unevenness; how far it
//    hangs forward and to which side; which arm still answers;
//  - Hang: an arm as dead weight, a pendulum from a shoulder that moves; it is dragged along, swings past, and comes up only when it means to;
//  - Spring, Hit: a round goes in, and the part it hit goes with it, the rest of the body after; a joint is thrown, overshoots and hangs there;
//  - Fit: its nerves firing: nothing for a while, then three or four jerks on top of one another.
// Pure, no allocation, unit-tested (tests/test_manner.cpp). Character (character.cpp) puts it on the bodies.
//
// ELI5: a puppet show where every puppet has different strings cut. Shake the sticks and the loose parts swing after.
#ifndef DW_MANNER_HPP
#define DW_MANNER_HPP
#include <raylib.h>
#include <raymath.h>

#include <algorithm>
#include <cmath>

#include "dw/anatomy.hpp"
#include "dw/mocap.hpp"

namespace dw::manner {

inline float ease(float x) { x = std::clamp(x, 0.0f, 1.0f); return x * x * (3 - 2 * x); }

struct Dice {                       // the same seed, the same one, every time
    unsigned s;
    explicit Dice(unsigned seed) : s(seed * 2654435761u ^ 0x5bd1e995u) { if (!s) s = 1; roll(), roll(); }
    float roll() { s ^= s << 13; s ^= s >> 17; s ^= s << 5; return float(s >> 8) / 16777216.0f; }
    float between(float a, float b) { return a + (b - a) * roll(); }
};

struct Manner {
    int walk = 0, other = 0;        // which captured walks (0 dragging a leg, 1 staggering, 2 lurching)
    float mixed = 0;                // 0..1: how much of the other is in it
    bool mirror = false;            // the other leg is the bad one
    float uneven = 0.2f;            // 0..1: how much it goes in heaves
    float start = 0;                // where in its stride it begins: a crowd of them isn't a parade
    float sunk = 0.15f;             // rad: how far its knees have given
    float hunch = 0, list = 0, twist = 0;            // rad: forward, to a side, one shoulder ahead
    float head_down = 0, head_side = 0;              // rad: where the head hangs when it wants nothing
    float lifts[2]{1, 1};           // 0..1: how far each arm still comes up
    float bend[2]{0.2f, 0.2f};      // rad: how far each elbow stays bent, hanging
    float slow = 1;                 // its own clock
};

inline Manner of(unsigned seed, int walk) {
    Dice d(seed);
    Manner m;
    m.walk = ((walk % 3) + 3) % 3;
    m.other = (m.walk + 1 + int(d.roll() * 1.999f)) % 3;
    m.mixed = d.between(0.0f, m.walk == 0 || m.other == 0 ? 0.35f : 0.5f);      // (a dragged leg and a lurch don't add up to much past that)
    m.mirror = d.roll() < 0.5f;
    m.uneven = d.between(0.14f, 0.42f);
    m.start = d.roll();
    m.sunk = d.between(0.08f, 0.26f);
    m.hunch = d.between(-0.05f, 0.24f);
    m.list = d.between(-0.13f, 0.13f);
    m.twist = d.between(-0.20f, 0.20f);
    m.head_down = d.between(-0.10f, 0.55f);
    m.head_side = d.between(0.10f, 0.50f) * (d.roll() < 0.5f ? -1.0f : 1.0f);
    const int dead = d.roll() < 0.5f ? 0 : 1;                                    // one arm is worse than the other; in two out of five it's no use at all
    m.lifts[dead] = d.roll() < 0.4f ? 0.0f : d.between(0.35f, 0.75f);
    m.lifts[1 - dead] = d.between(0.8f, 1.0f);
    m.bend[0] = d.between(0.05f, 0.45f), m.bend[1] = d.between(0.05f, 0.45f);
    m.slow = d.between(0.85f, 1.18f);
    return m;
}

// It goes in heaves: dragged along slowly on the bad leg, falling onto the good one. What its speed is multiplied by, `phase` loops into its
// stride. However uneven, it gets as far in a minute as one that isn't.
inline float heave(const Manner& m, float phase) { return (1 + m.uneven * std::sin(6.2831853f * phase)) / std::sqrt(1 - m.uneven * m.uneven); }

// The same step, the other leg's.
inline mocap::Frame mirrored(const mocap::Frame& f) {
    mocap::Frame r;
    r.off = {-f.off.x, f.off.y, f.off.z};
    auto flip = [](Vector3 a) { return Vector3{a.x, -a.y, -a.z}; };
    for (int k : {mocap::PELVIS, mocap::SPINE, mocap::CHEST, mocap::NECK, mocap::HEAD}) r.ang[k] = flip(f.ang[k]);
    for (int k = 0; k < 3; ++k) r.ang[mocap::HIP_L + k] = flip(f.ang[mocap::HIP_R + k]), r.ang[mocap::HIP_R + k] = flip(f.ang[mocap::HIP_L + k]);
    return r;
}

// Its walk at `speed`: the loops mixed. (The runner has a run's legs under the same wreck of a body.)
inline mocap::Pace pace(const Manner& m, float speed, float scale) {
    static const mocap::Clip* const WALKS[3] = {&mocap::DRAG, &mocap::DRUNK, &mocap::LURCH};
    const mocap::Clip *a = WALKS[m.walk], *b = WALKS[m.other];
    float w = m.mixed;
    if (speed > 1.5f) a = WALKS[m.walk == 0 ? 2 : m.walk], b = &mocap::RUN, w = std::clamp((speed - 1.3f) / 1.1f, 0.0f, 0.8f);
    const mocap::Pace p = mocap::pace(*a, speed, scale), q = mocap::pace(*b, speed, scale);
    mocap::Pace r;
    r.a = a, r.b = b, r.w = w, r.stride = p.stride + (q.stride - p.stride) * w, r.stretch = p.stretch + (q.stretch - p.stretch) * w;
    return r;
}

// A joint thrown out of its place, and hanging there: a weak spring, exact at any frame rate.
struct Spring {
    Vector3 x{}, v{}, due{};      // (due: a blow takes a few hundredths of a second to go in; all at once it looks like a skipped frame)
    void step(float dt, float hz, float damping) {
        const float in = 1 - std::exp(-dt * 38.0f);
        v = Vector3Add(v, Vector3Scale(due, in)), due = Vector3Scale(due, 1 - in);
        const float w = 6.2831853f * hz, z = std::min(damping, 0.99f), wd = w * std::sqrt(1 - z * z), e = std::exp(-z * w * dt), c = std::cos(wd * dt), s = std::sin(wd * dt);
        const Vector3 b = Vector3Scale(Vector3Add(v, Vector3Scale(x, z * w)), 1 / wd), was = x;
        x = Vector3Scale(Vector3Add(Vector3Scale(was, c), Vector3Scale(b, s)), e);
        v = Vector3Subtract(Vector3Scale(Vector3Subtract(Vector3Scale(b, wd * c), Vector3Scale(was, wd * s)), e), Vector3Scale(x, z * w));
    }
    void kick(Vector3 by) { due = Vector3Add(due, by); }
};

// An arm hanging from its shoulder: how far it stands off straight down (rad: x ahead, z to the right), dragged by whatever the shoulder does.
struct Hang {
    Vector2 a{}, v{};
    Vector3 was{}, went{};
    bool started = false;
    // `at`: the shoulder (world); `fx, fz`: the way the body faces. `length`: shoulder to hand.
    void step(Vector3 at, float fx, float fz, float dt, float length = 0.55f) {
        if (!started || dt <= 1e-5f || Vector3Distance(at, was) > 0.5f) { started = true, was = at, went = {}, v = {}; return; }
        const Vector3 now = Vector3Scale(Vector3Subtract(at, was), 1 / dt), jolt = Vector3Subtract(now, went);
        was = at, went = now;
        const auto cap = [](float x) { return std::clamp(x, -1.6f, 1.6f); };                 // (a blow throws it about; nothing throws it over its head)
        v.x -= cap(jolt.x * fx + jolt.z * fz) / length, v.y -= cap(jolt.x * -fz + jolt.z * fx) / length;
        const float w = std::sqrt(9.8f / (0.8f * length)), z = 0.24f;                        // (the arm's weight is nearer than its hand; water and stiff cloth slow it)
        for (int left = std::max(1, int(std::ceil(dt * 120))), n = left; left > 0; --left) {
            const float h = dt / float(n);
            v.x += (-w * w * a.x - 2 * z * w * v.x) * h, v.y += (-w * w * a.y - 2 * z * w * v.y) * h;
            a.x = std::clamp(a.x + v.x * h, -1.0f, 1.5f), a.y = std::clamp(a.y + v.y * h, -1.1f, 1.1f);
        }
    }
};

// Where a round goes in says what goes with it. What each joint is thrown by (rad/s, as the rig turns them: + x backward, - z to the right),
// and how far each knee gives (rad/s).
struct Hit { Vector3 pelvis{}, spine{}, chest{}, neck{}, head{}, jaw{}, sho[2]{}; float elbow[2]{}, knee[2]{}; };
// `back`, `right`: which way it is pushed, as it faces (-1..1). `force`: 1, a pistol round.
inline Hit struck(int region, float back, float right, float force) {
    Hit h;
    const float b = back * force, r = right * force;
    const int side = region == R_UARM_R || region == R_FARM_R || region == R_THIGH_R || region == R_SHIN_R ? 1 : 0;
    const float s = side ? 1.0f : -1.0f;
    switch (region) {
        case R_HEAD: case R_JAW:           // the head goes, the shoulders after it, and the arms don't know yet
            h.head = {7.5f * b, 3.0f * r, -5.0f * r}, h.neck = {5.0f * b, 0, -3.5f * r}, h.chest = {2.6f * b, 0, -1.0f * r}, h.spine = {1.4f * b, 0, 0};
            h.jaw = {-5.0f * force, 2.0f * r, 0};
            break;
        case R_UARM_L: case R_UARM_R: case R_FARM_L: case R_FARM_R: {      // spun round by it
            const bool high = region == R_UARM_L || region == R_UARM_R;
            h.sho[side] = {-9.0f * b, 0, 4.0f * s * force}, h.elbow[side] = 6.0f * std::fabs(b);
            const float spin = (high ? 1.0f : 0.5f) * b * -s;              // (+ y: to its left)
            h.chest = {0.8f * b, 5.5f * spin, 0}, h.spine = {0.4f * b, 3.2f * spin, -0.8f * r}, h.head = {-1.5f * b, -2.5f * spin, 0};
            break;
        }
        case R_THIGH_L: case R_THIGH_R: case R_SHIN_L: case R_SHIN_R:      // that leg goes from under it, and it folds over that side
            h.knee[side] = 7.5f * force, h.knee[1 - side] = 1.5f * force;
            h.pelvis = {0, 2.0f * b * -s, -3.0f * s * force}, h.spine = {-3.0f * force, 0, 1.2f * s * force}, h.chest = {-1.5f * force, 0, 0}, h.head = {-2.5f * force, 0, -1.5f * s * force};
            break;
        default:                           // in the chest: the middle goes back, the head and the arms are left in front
            h.chest = {4.6f * b, 2.4f * r, -1.6f * r}, h.spine = {2.6f * b, 1.2f * r, -1.2f * r}, h.neck = {-3.2f * b, 0, 0}, h.head = {-4.6f * b, 0, 1.5f * r}, h.pelvis = {-1.2f * b, 0, 0};
            h.sho[0] = {4.5f * b, 0, -1.5f * force}, h.sho[1] = {4.5f * b, 0, 1.5f * force}, h.knee[0] = h.knee[1] = 1.2f * force;
            break;
    }
    return h;
}

// Its nerves. Most of the time nothing; then a handful of jerks, each on top of the last. `keen` 0..1: nearer to what it wants, more often.
struct Fit {
    float wait = 1.5f;
    int left = 0;
    // True: a jerk, this frame.
    bool step(float dt, float keen, Dice& d) {
        if ((wait -= dt) > 0) return false;
        if (left <= 0) { left = 1 + int(d.roll() * 3.999f); }
        --left;
        wait = left > 0 ? d.between(0.05f, 0.13f) : d.between(1.6f, 5.0f) * (1 - 0.55f * std::clamp(keen, 0.0f, 1.0f));
        return true;
    }
};

}  // namespace dw::manner
#endif
