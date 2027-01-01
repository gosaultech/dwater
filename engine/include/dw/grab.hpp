// damned_waters/engine/include/dw/grab.hpp
// Purpose: a Drowned takes hold of him. The rules (how long he has, what a tap is worth, when it bites, when he throws it off) and the
// movements of both, worked out from the one state so their bodies always answer each other:
//  - the lunge: it goes still, sinks, and falls forward off its feet with its hands out for him;
//  - the clutch: its hands are on his coat and its weight comes down on him (a little damage, every time);
//  - the struggle: every tap drives it off a little, and it comes back for his neck in between;
//  - thrown off, and it reels away, open; or out of time, and it bites before he tears loose.
// Pure, no allocation, unit-tested (tests/test_grab.cpp). dw/game_grab.cpp plays it on the two bodies.
//
// ELI5: arm wrestling. Each tap is a push. Stop pushing and the arm comes back; too slow, and it's down.
#ifndef DW_GRAB_HPP
#define DW_GRAB_HPP
#include <raylib.h>

#include <algorithm>
#include <cmath>

#include "dw/moves.hpp"

namespace dw::grab {

enum class Phase { None, Clutch, Struggle, Bitten, Free };
enum class Event { None, Bite, Shove, Over };

constexpr float CLUTCH = 0.32f;                     // s from its hands landing until he can push back (taps in it count)
constexpr float LIMIT = 2.4f;                       // s of struggle before it gets to his neck
constexpr float TAP = 0.20f, SLIP = 0.12f;          // what a tap wins of the 1 he needs; what slips back a second
constexpr float FULL_TAP = 0.27f;                   // s between taps for each to count in full: hammering faster wins nothing more
constexpr float HOLD_RATE = 3.6f;                   // holding the button instead (an option): worth this many taps a second
constexpr float BITE_AT = 0.22f, BITTEN = 0.62f;    // s into the bite its teeth close; s until he tears loose
constexpr float SHOVE_AT = 0.17f, FREE = 0.58f;     // s into the shove it leaves his hands; s until he has his footing again
constexpr float CATCH_DAMAGE = 4.0f;                // on every grab
constexpr float REELS = 1.5f;                       // s it is open afterwards (to a kick, a shot)
constexpr float REST = 1.6f;                        // s before another may take hold of him
constexpr float REACH = 1.05f;                      // m: its hands find him from here

inline float ease(float x) { x = std::clamp(x, 0.0f, 1.0f); return x * x * (3 - 2 * x); }

struct Grab {
    Phase phase = Phase::None;
    float t = 0;            // s in this phase
    float clock = 0;        // s since its hands landed
    float won = 0;          // 0..1: how far he has it off him
    float lean = 0;         // 0..1: how near its mouth is to his neck (follows the fight smoothly)
    float jolt = 0;         // 1 at a tap, dying away: the push to be seen
    float since = 1;        // s since the last tap
    float grip = 1;         // how strong its hold is (one hand left: weaker)
    bool struck = false;    // this phase's moment has happened

    bool on() const { return phase != Phase::None; }
    bool struggling() const { return phase == Phase::Clutch || phase == Phase::Struggle; }
    float left() const { return phase == Phase::Struggle ? std::max(0.0f, 1 - t / LIMIT) : phase == Phase::Clutch ? 1.0f : 0.0f; }
    void go(Phase p) { phase = p, t = 0, struck = false; }
    void begin(int hands) { *this = {}; grip = hands >= 2 ? 1.0f : 0.6f; lean = 0.25f; go(Phase::Clutch); }
    void end() { *this = {}; }

    Event update(float dt, bool tapped, bool held = false) {
        if (!on()) return Event::None;
        t += dt, clock += dt, since += dt;
        jolt *= std::exp(-dt * 7.0f);
        if (struggling()) {
            if (tapped) {
                const float whole = std::min(1.0f, since / FULL_TAP);
                won += TAP / grip * whole, jolt = std::max(jolt, 0.4f + 0.6f * whole), since = 0;
            }
            else if (held) {
                won += HOLD_RATE * TAP / grip * dt;
                if (jolt < 0.25f) jolt = 1;
            }
            if (!tapped && !held) won -= SLIP * dt;
            won = std::clamp(won, 0.0f, 1.0f);
        }
        const float to = phase == Phase::Bitten ? 1.15f : phase == Phase::Free ? 0.0f
                                                       : std::clamp(0.35f + 0.65f * (phase == Phase::Struggle ? t / LIMIT : 0.0f) - 0.55f * won, 0.0f, 1.0f);
        lean += (to - lean) * (1 - std::exp(-dt * (phase == Phase::Bitten ? 16.0f : 7.0f)));
        switch (phase) {
            case Phase::Clutch:
                if (t >= CLUTCH) go(won >= 1 ? Phase::Free : Phase::Struggle);
                break;
            case Phase::Struggle:
                if (won >= 1) go(Phase::Free);
                else if (t >= LIMIT) go(Phase::Bitten);
                break;
            case Phase::Bitten:
                if (!struck && t >= BITE_AT) { struck = true; return Event::Bite; }
                if (t >= BITTEN) go(Phase::Free);
                break;
            case Phase::Free:
                if (!struck && t >= SHOVE_AT) { struck = true; return Event::Shove; }
                if (t >= FREE) { end(); return Event::Over; }
                break;
            case Phase::None: break;
        }
        return Event::None;
    }
};

// How far apart the two stand (m, middle to middle).
// `arm`: how long its arms are (m, shoulder to wrist): they set how far off he can push it.
inline float gap(const Grab& g, float arm = 0.52f) {
    if (g.phase == Phase::Free) return 0.60f + 0.28f * ease(g.t / (SHOVE_AT + 0.05f));
    return 0.66f - 0.10f * g.lean + 0.02f * g.jolt + 0.9f * std::min(0.0f, arm - 0.52f);
}

// Its mouth looking for his neck: how far its hips go along and across after it, and how much its back gives (rad). Worked out from
// where the mouth was a frame ago, so whoever holds him, tall or short, gets there, and no head goes through a chest.
struct Seek {
    float along = 0, across = 0, bow = 0;
    void update(float ahead, float aside, float up, float dt) {      // what's left to go (m): ahead of it, to its right, upward
        const float k = 1 - std::exp(-dt * 11.0f);
        along = std::clamp(along + ahead * k, -0.04f, 0.16f);
        across = std::clamp(across + aside * k, -0.12f, 0.12f);
        bow = std::clamp(bow + 1.6f * up * k, -0.30f, 0.45f);
    }
    void on(moves::Body& b) const {
        b.hips.z -= along, b.hips.x += across;
        b.spine.x += 0.6f * bow, b.chest.x += 0.4f * bow;
    }
};

// A moment of a body held or holding: the upper half as dw/moves.hpp has it, and what that doesn't cover.
struct Shape {
    moves::Body body{};
    Vector3 neck{}, head{};         // on top of what keeps the face level
    float jaw = 0;                  // rad, open
    float split = 0.25f;            // rad: how far fore and aft the feet stand (+ the left ahead)
    float hands = 0;                // 0..1: how much of its hold the hands have
    float fist = 0;                 // 0..1: the fingers closed
};

// The lunge, `t` s into it, its hands landing at `lands`. `side` (-1, 1): which hand goes first.
inline Shape lunge(float t, float lands, float side) {
    // It sags (the stillness before), then everything goes at once: the head first, the arms flung after it, the body falling behind them.
    const float sag = ease(t / (0.34f * lands)), fall = ease((t - 0.42f * lands) / (0.58f * lands)), past = ease((t - lands) / 0.25f);
    const float first = ease((t - 0.36f * lands) / (0.40f * lands)), then = ease((t - 0.50f * lands) / (0.44f * lands));
    Shape s;
    s.body.hips = {0, -0.055f * sag - 0.045f * fall - 0.05f * past, 0.05f * sag - 0.12f * fall};
    s.body.pelvis = {-0.10f * sag - 0.14f * fall, 0.10f * side * (first - then), 0.05f * side * sag};
    s.body.spine = {-0.16f * sag - 0.24f * fall - 0.18f * past, 0.28f * side * (first - then), 0.06f * side * sag};
    s.body.chest = {-0.10f * sag - 0.10f * fall - 0.10f * past, 0.22f * side * (first - then), 0};
    const auto arm = [&](float k) { return 0.10f + 0.20f * sag + 1.75f * k; };
    const float l = side < 0 ? first : then, r = side < 0 ? then : first;
    s.body.sho_l = {arm(l), 0, -0.16f + 0.24f * l}, s.body.sho_r = {arm(r), 0, 0.16f - 0.24f * r};
    s.body.elb_l = 0.25f + 0.55f * l * (1 - 0.6f * fall), s.body.elb_r = 0.25f + 0.55f * r * (1 - 0.6f * fall);
    s.neck = {-0.30f * sag * (1 - first) + 0.10f * first, 0, 0.18f * side * sag * (1 - fall)};
    s.head = {-0.20f * sag * (1 - first) + 0.16f * first, 0, 0.22f * side * sag * (1 - fall)};
    s.jaw = 0.25f * sag + 0.75f * first;
    s.split = 0.20f + 0.35f * fall * side;
    s.fist = 0.15f * (1 - first);
    return s;
}

// Holding him.
inline Shape holder(const Grab& g, float side) {
    const float n = g.lean, c = g.clock, j = g.jolt;
    Shape s;
    // It wrenches from side to side, never quite in time with itself, and a push rocks it back from the chest up.
    const float wrench = std::sin(c * 5.3f) * 0.6f + std::sin(c * 8.9f + 1.1f) * 0.4f, heave = std::sin(c * 6.7f + 0.6f);
    s.body.hips = {0.045f * wrench, -0.085f - 0.03f * heave, -0.03f - 0.06f * n + 0.05f * j};
    s.body.pelvis = {-0.18f - 0.06f * n, 0.15f * wrench, 0.06f * wrench};
    s.body.spine = {-0.20f - 0.15f * n + 0.20f * j, 0.24f * wrench, 0.11f * wrench};
    s.body.chest = {-0.12f - 0.12f * n + 0.16f * j + 0.04f * heave, 0.18f * wrench, 0.05f * wrench};
    s.body.sho_l = {1.35f, 0, -0.10f}, s.body.sho_r = {1.35f, 0, 0.10f};
    s.body.elb_l = s.body.elb_r = 1.0f;
    // Its head goes past his cheek for the side of his neck, and snaps.
    const float snap = std::max(0.0f, std::sin(c * 11.0f));
    s.neck = {-0.05f - 0.22f * n + 0.24f * j, 0.16f * side * n, 0.20f * side * n};
    s.head = {0.16f - 0.06f * n + 0.22f * j + 0.14f * snap, 0.20f * side * n, 0.26f * side * n + 0.18f * wrench};
    s.jaw = 0.45f + 0.55f * (1 - snap) * (0.4f + 0.6f * n);
    s.split = 0.34f * side;
    s.hands = 1, s.fist = 1;
    if (g.phase == Phase::Bitten) {       // open wide, then shut and shaking
        const float shut = ease((g.t - BITE_AT + 0.05f) / 0.06f);
        s.jaw = 1.15f + (0.16f - 1.15f) * shut;
        s.head.z += 0.20f * shut * std::sin(g.t * 26.0f);
        s.head.y += 0.12f * shut * std::sin(g.t * 21.0f);
    }
    if (g.phase == Phase::Free) s.hands = 1 - ease((g.t - 0.06f) / 0.14f), s.fist = s.hands;
    return s;
}

// Thrown off him, `t` s since it left his hands: its chest goes first, its arms and its head are left behind, its feet run to catch it up.
inline Shape thrown(float t, float side) {
    const float hit = ease(t / 0.12f), sit = ease((t - 0.14f) / 0.50f), back = ease((t - 0.75f) / 0.60f);
    const float sway = std::sin(t * 4.2f) * sit * (1 - 0.6f * back);
    Shape s;
    s.body.hips = {0.04f * sway, -0.05f - 0.07f * sit * (1 - back), 0.06f * hit * (1 - sit)};
    s.body.pelvis = {0.10f * hit * (1 - sit) - 0.12f * sit, 0.16f * side * hit * (1 - back), 0.05f * sway};
    s.body.spine = {0.34f * hit * (1 - sit) - 0.26f * sit, 0.24f * side * hit * (1 - back), 0.10f * sway};
    s.body.chest = {0.20f * hit * (1 - sit) - 0.16f * sit, 0.16f * side * hit * (1 - back), 0.04f * sway};
    const float fling = hit * (1 - sit), low = sit;
    s.body.sho_l = {1.25f * fling + 0.45f * low + 0.16f * sway, 0, -0.75f * fling - 0.30f * low};
    s.body.sho_r = {1.05f * fling + 0.30f * low - 0.16f * sway, 0, 0.85f * fling + 0.34f * low};
    s.body.elb_l = 0.55f * fling + 0.40f * low, s.body.elb_r = 0.80f * fling + 0.28f * low;
    s.neck = {-0.30f * fling - 0.12f * sit, 0, 0.14f * side * sit};
    s.head = {0.42f * fling - 0.10f * sit, 0.10f * side * sit, 0.24f * side * sit + 0.10f * sway};
    s.jaw = 0.9f * fling + 0.35f;
    s.split = -0.30f * side;
    return s;
}

// Him, held.
inline Shape victim(const Grab& g, float side) {
    const float n = g.lean, c = g.clock, j = g.jolt;
    Shape s;
    const float wrench = std::sin(c * 5.3f - 0.5f) * 0.6f + std::sin(c * 8.9f + 0.6f) * 0.4f;
    const float caught = ease(g.phase == Phase::Clutch ? g.t / 0.10f : 1) * (g.phase == Phase::Clutch ? 1 - 0.6f * ease((g.t - 0.12f) / 0.2f) : 0.4f);
    s.body.hips = {-0.030f * wrench, -0.095f - 0.03f * n - 0.03f * j, 0.015f + 0.03f * n - 0.04f * j};
    s.body.pelvis = {-0.06f + 0.06f * n, 0.12f * wrench, 0.04f * wrench};
    s.body.spine = {0.02f + 0.16f * n + 0.10f * caught - 0.24f * j, 0.20f * wrench, -0.10f * wrench};
    s.body.chest = {0.02f + 0.11f * n + 0.08f * caught - 0.14f * j, 0.15f * wrench - 0.05f * side, -0.05f * side * n};
    s.body.sho_l = {1.2f, 0, 0.10f}, s.body.sho_r = {0.9f, 0, -0.05f};
    s.body.elb_l = 1.2f, s.body.elb_r = 1.9f;
    // His face goes away from its mouth, his chin down into his collar.
    s.neck = {-0.05f + 0.16f * n, 0.22f * side * n, 0.16f * side * n};
    s.head = {-0.10f + 0.10f * n, 0.30f * side * (0.3f + 0.7f * n), 0.18f * side * n};
    s.split = -0.36f * side;
    s.hands = ease(g.clock / 0.22f);
    if (g.phase == Phase::Bitten) {
        const float in = ease((g.t - BITE_AT) / 0.06f);
        s.body.spine.x += 0.10f * in, s.head.z += 0.16f * side * in, s.head.x += 0.18f * in;
    }
    if (g.phase == Phase::Free) {         // he gets under it, and drives it off with both arms and his legs
        const float load = ease(g.t / 0.09f) * (1 - ease((g.t - 0.09f) / 0.09f)), drive = ease((g.t - 0.08f) / 0.11f), home = ease((g.t - 0.30f) / 0.26f);
        const float out = drive * (1 - home);
        s.body.hips = {0, -0.10f - 0.06f * load + 0.05f * out + 0.04f * home, 0.05f * load - 0.14f * out};
        s.body.pelvis = {-0.05f - 0.10f * out, 0.10f * side * out, 0};
        s.body.spine = {0.06f * load - 0.28f * out, 0.10f * side * out, 0};
        s.body.chest = {0.04f * load - 0.14f * out, 0.06f * side * out, 0};
        s.neck = s.head = {0.03f, 0, 0};
        s.body.sho_l = {1.5f - 0.7f * home, 0, 0.05f}, s.body.sho_r = {1.4f - 0.7f * home, 0, -0.05f};
        s.body.elb_l = 1.2f - 0.95f * out, s.body.elb_r = 1.4f - 1.0f * out;
        s.hands = 1 - ease((g.t - SHOVE_AT - 0.03f) / 0.12f);
        s.split = -0.42f * side;
    }
    s.fist = 0.25f;
    return s;
}

}  // namespace dw::grab
#endif
