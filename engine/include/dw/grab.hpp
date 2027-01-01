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
#include <raymath.h>

#include <algorithm>
#include <cmath>

#include "dw/moves.hpp"

namespace dw::grab {

enum class Phase { None, Clutch, Struggle, Bitten, Free };
// How he ends it, never the same way twice running. Forehead: it is dazed for longer. Shove: it flies furthest, into whoever is behind it.
// Kick: it goes down on its back.
enum class Counter { Headbutt, Shove, Kick };
constexpr int COUNTERS = 3;
enum class Event { None, Bite, Shove, Hurl, Over };
// What it has him by, each kind its own (dw/holds.hpp): his coat; round the waist; up off his feet, to bite or to throw him; the ankle.
enum class Hold { Coat, Tackle, Lift, Hurl, Ankle };
constexpr float kHalfTurn = 3.14159265f;

constexpr float CLUTCH = 0.32f;                     // s from its hands landing until he can push back (taps in it count)
constexpr float LIMIT = 2.4f;                       // s of struggle before it gets to his neck
constexpr float TAP = 0.20f, SLIP = 0.12f;          // what a tap wins of the 1 he needs; what slips back a second
constexpr float FULL_TAP = 0.27f;                   // s between taps for each to count in full: hammering faster wins nothing more
constexpr float HOLD_RATE = 3.6f;                   // holding the button instead (an option): worth this many taps a second
constexpr float BITE_AT = 0.22f, BITTEN = 1.05f;    // s into the bite its teeth close; s until he tears loose
constexpr float SHOVE_AT = 0.30f, FREE = 0.78f;     // s into the break his forehead meets its face, and it is off him; s until he has his footing again
constexpr float HURL_AT = 0.55f, HURLED = 1.95f;     // the Canal Prince, instead of a bite: s until it lets go of him in the air; s until he is up again
constexpr float NURSE = 0.34f;                      // ... and this much longer after a bite, his hand going to his neck
constexpr float CATCH_DAMAGE = 4.0f;                // on every grab
constexpr float REELS = 1.5f;                       // s it is open afterwards (to a kick, a shot)
constexpr float DAZED = 2.2f;                       // ... and after his forehead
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
    Counter counter = Counter::Headbutt;
    Hold hold = Hold::Coat;
    float high = 0;         // m: how far up it lifts him
    float panic = 0;        // 0..1: how frightened he is. All of it when it takes hold; less as he gets the better of it; gone when he strikes
    bool bitten = false;    // it got its teeth in him
    bool struck = false;    // this phase's moment has happened

    bool on() const { return phase != Phase::None; }
    bool struggling() const { return phase == Phase::Clutch || phase == Phase::Struggle; }
    bool hurting() const { return phase == Phase::Bitten && t >= BITE_AT; }
    float left() const { return phase == Phase::Struggle ? std::max(0.0f, 1 - t / LIMIT) : phase == Phase::Clutch ? 1.0f : 0.0f; }
    void go(Phase p) { phase = p, t = 0, struck = false; }
    bool hurled() const { return hold == Hold::Hurl && phase == Phase::Bitten && t >= HURL_AT; }
    void begin(int hands, Counter c = Counter::Headbutt, Hold h = Hold::Coat, float lift = 0) { *this = {}; counter = c, hold = h, high = lift; grip = hands >= 2 ? 1.0f : 0.6f; lean = 0.25f; go(Phase::Clutch); }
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
        const float fright = struggling() ? std::clamp(1.05f - 1.25f * won, 0.0f, 1.0f) : phase == Phase::Bitten && t < 0.70f ? 1.0f : 0.0f;
        panic += (fright - panic) * (1 - std::exp(-dt * (clock < 0.2f ? 22.0f : 7.0f)));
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
                if (hold == Hold::Hurl) {
                    if (!struck && t >= HURL_AT) { struck = true; return Event::Hurl; }
                    if (t >= HURLED) { end(); return Event::Over; }
                    break;
                }
                if (!struck && t >= BITE_AT) { struck = bitten = true; return Event::Bite; }
                if (t >= BITTEN) go(Phase::Free);
                break;
            case Phase::Free:
                if (!struck && t >= SHOVE_AT) { struck = true; return Event::Shove; }
                if (t >= FREE + (bitten ? NURSE : 0)) { end(); return Event::Over; }
                break;
            case Phase::None: break;
        }
        return Event::None;
    }
};

// How far apart the two stand (m, middle to middle).
// `arm`: how long its arms are (m, shoulder to wrist): they set how far off he can push it.
inline float gap(const Grab& g, float arm = 0.52f) {
    if (g.phase == Phase::Free) {
        const float k = ease(g.t / SHOVE_AT);      // (he drags it in to meet his forehead; or gets it off to where his arms or his leg are long enough)
        return g.counter == Counter::Headbutt ? 0.64f + (g.bitten ? 0.08f : 0.05f) * k : g.counter == Counter::Shove ? 0.62f + 0.10f * k : 0.62f + 0.20f * k;
    }
    return 0.670f - 0.10f * g.lean + 0.04f * (1 - g.panic) + 0.02f * g.jolt + 0.9f * std::min(0.0f, arm - 0.52f);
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
    void let_go(float dt) { const float k = std::exp(-dt * 14.0f); along *= k, across *= k, bow *= k; }      // (he has it: back to the middle)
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
    float dangle = 0;               // 0..1: off the floor: his legs hang, and go as these say (0 left, 1 right; rad)
    float thigh[2]{}, shin[2]{};
    float knee = 0, leg = 0;        // a kick: 0..1 the back foot up in front of him, and then out into it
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
    if (g.phase == Phase::Free) s.hands = 1 - ease((g.t - SHOVE_AT + 0.04f) / 0.10f), s.fist = s.hands, s.neck.x += 0.16f * ease(g.t / 0.2f), s.head.x += 0.16f * ease(g.t / 0.2f);      // (its face comes up at him)
    return s;
}

// Thrown off him, `t` s since it left his hands: its chest goes first, its arms and its head are left behind, its feet run to catch it up.
inline Shape thrown(float t, float side, Counter how = Counter::Headbutt) {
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
    const float crack = ease(t / 0.06f) * (1 - ease((t - 0.10f) / 0.45f)) * (how == Counter::Headbutt ? 1.0f : 0.0f);      // (his forehead: its head goes before anything else does)
    s.neck = {-0.30f * fling - 0.12f * sit + 0.55f * crack, 0, 0.14f * side * sit};
    s.head = {0.42f * fling - 0.10f * sit + 0.50f * crack, 0.10f * side * sit, 0.24f * side * sit + 0.10f * sway};
    s.jaw = 0.9f * fling + 0.35f;
    if (how == Counter::Kick) {      // a boot in the stomach: it folds over it, its arms and head thrown forward
        const float fold = ease(t / 0.07f) * (1 - ease((t - 0.16f) / 0.40f));
        s.body.hips.z += 0.13f * fold;
        s.body.pelvis.x -= 0.20f * fold, s.body.spine.x -= 0.75f * fold, s.body.chest.x -= 0.35f * fold;
        s.body.sho_l.x += 0.35f * fold, s.body.sho_r.x += 0.45f * fold, s.body.sho_l.z += 0.55f * fold, s.body.sho_r.z -= 0.60f * fold;
        s.head.x -= 0.25f * fold;
    }
    s.split = -0.30f * side;
    return s;
}

// Him, held. Three things one after another: fright (he thrashes, looks for a way out, his hands slip off it), pain if it bites him
// (he folds over it, his head thrown back), and then he has had enough: he gets his feet under him, and his forehead goes into its face.
inline Shape victim(const Grab& g, float side) {
    const float n = g.lean, c = g.clock, j = g.jolt, p = g.panic, calm = 1 - p;
    Shape s;
    const float wrench = std::sin(c * 5.3f - 0.5f) * 0.6f + std::sin(c * 8.9f + 0.6f) * 0.4f;
    const float thrash = p * (std::sin(c * 12.7f) * 0.6f + std::sin(c * 18.9f + 0.7f) * 0.4f), pant = p * std::sin(c * 17.0f);
    const float caught = g.phase == Phase::Clutch ? ease(g.t / 0.10f) * (1 - 0.6f * ease((g.t - 0.12f) / 0.2f)) : 0.4f * p;
    s.body.hips = {-0.030f * wrench + 0.020f * thrash, -0.060f - 0.065f * calm - 0.03f * n - 0.03f * j, 0.015f + 0.03f * n + 0.050f * p - 0.04f * j};
    s.body.pelvis = {-0.06f - 0.06f * calm + 0.06f * n, 0.12f * wrench + 0.07f * thrash, 0.04f * wrench};
    s.body.spine = {0.02f + 0.05f * calm + 0.16f * n + 0.20f * caught - 0.24f * j, 0.20f * wrench + 0.09f * thrash, -0.10f * wrench};
    s.body.chest = {0.02f + 0.035f * calm + 0.09f * n + 0.14f * caught - 0.14f * j - 0.025f * p + 0.03f * pant, 0.15f * wrench - 0.05f * side + 0.09f * thrash, -0.05f * side * n};
    s.body.sho_l = {1.2f, 0, 0.10f}, s.body.sho_r = {0.9f, 0, -0.05f};
    s.body.elb_l = 1.2f, s.body.elb_r = 1.9f;
    // Frightened, his face goes anywhere but to it, and his eyes look for the way out; over it, his chin goes down and he looks at it.
    const float about = p * std::sin(c * 6.1f + 0.4f);
    s.neck = {-0.05f + 0.16f * n + 0.10f * caught - 0.03f * calm, (0.22f * side * n) * (0.4f + 0.6f * p) + 0.14f * about, 0.16f * side * n};
    s.head = {-0.10f + 0.10f * n + 0.26f * caught - 0.03f * calm, 0.30f * side * (0.3f + 0.7f * n) * (0.3f + 0.7f * p) + 0.20f * about, 0.18f * side * n + 0.05f * thrash};
    s.split = -(0.26f + 0.18f * calm) * side;
    s.hands = ease(g.clock / 0.22f);
    s.fist = 0.25f + 0.5f * calm;
    if (g.phase == Phase::Bitten) {       // his knees go, he doubles up round it, and his head goes back
        const float in = ease((g.t - BITE_AT) / 0.07f) * (1 - 0.8f * ease((g.t - 0.72f) / 0.28f)), shiver = in * std::sin(g.t * 31.0f);
        s.body.hips.y -= 0.085f * in, s.body.hips.x += 0.035f * side * in;
        s.body.pelvis.z += 0.08f * side * in;
        s.body.spine = Vector3Add(s.body.spine, {0.10f * in, 0.05f * shiver, 0.13f * side * in});
        s.body.chest = Vector3Add(s.body.chest, {0.11f * in + 0.02f * shiver, 0.03f * shiver, 0.10f * side * in});
        s.neck = Vector3Add(s.neck, {0.20f * in, 0.16f * side * in, 0.10f * side * in});
        s.head = Vector3Add(s.head, {0.36f * in + 0.03f * shiver, 0.10f * side * in, 0.14f * side * in});
    }
    if (g.phase == Phase::Free) {
        const float load = ease(g.t / 0.14f) * (1 - ease((g.t - 0.14f) / 0.10f)), strike = ease((g.t - 0.14f) / 0.11f), home = ease((g.t - 0.40f) / 0.30f);
        const float in = strike * (1 - home), out = ease((g.t - SHOVE_AT + 0.02f) / 0.12f) * (1 - home);
        s.body.sho_l = {1.5f - 0.7f * home, 0, 0.05f}, s.body.sho_r = {1.4f - 0.7f * home, 0, -0.05f};
        s.hands = 1 - ease((g.t - SHOVE_AT - 0.06f) / 0.12f);
        s.split = -0.44f * side;
        s.fist = 0.8f * (1 - out) + 0.2f;
        float push = out;
        switch (g.counter) {
            case Counter::Headbutt:      // back, out of its reach and up; then all of him behind his forehead; then both hands throw what's left off
                s.body.hips = {0, -0.11f + 0.03f * load - 0.01f * in + 0.05f * home, 0.06f * load - 0.125f * in};
                s.body.pelvis = {-0.05f + 0.05f * load - 0.06f * in, 0.10f * side * out, 0};
                s.body.spine = {0.20f * load - 0.15f * in, 0.10f * side * out, 0};
                s.body.chest = {0.20f * load - 0.10f * in, 0.06f * side * out, 0};
                s.neck = {0.26f * load - 0.26f * in, 0, 0};
                s.head = {0.24f * load - 0.30f * in, 0, 0};
                break;
            case Counter::Shove:         // down under it, and up through both arms from his back foot
                push = in;
                s.body.hips = {0, -0.11f - 0.08f * load + 0.05f * in + 0.05f * home, 0.06f * load - 0.19f * in};
                s.body.pelvis = {-0.05f - 0.14f * in, 0.10f * side * in, 0};
                s.body.spine = {0.08f * load - 0.34f * in, 0.12f * side * in, 0};
                s.body.chest = {0.05f * load - 0.17f * in, 0.08f * side * in, 0};
                s.neck = s.head = {0.04f, 0, 0};
                break;
            case Counter::Kick: {        // he leans off it, his knee comes up between them, and his boot goes into its stomach
                const float lean = ease(g.t / 0.20f) * (1 - home);
                s.body.hips = {-0.03f * side * lean, -0.10f + 0.04f * lean + 0.03f * home, 0.07f * lean - 0.11f * in};
                s.body.pelvis = {0.12f * lean + 0.10f * in, -0.20f * side * in, 0};
                s.body.spine = {0.10f * lean + 0.06f * in, -0.10f * side * in, 0};
                s.body.chest = {0.03f * lean, 0.10f * side * in, 0};
                s.neck = {-0.06f * lean, 0, 0};
                s.knee = ease(g.t / 0.19f) * (1 - ease((g.t - 0.52f) / 0.20f));
                s.leg = ease((g.t - 0.19f) / 0.11f) * (1 - ease((g.t - 0.38f) / 0.16f));
                s.hands = 1 - ease((g.t - 0.20f) / 0.10f);
                push = ease((g.t - 0.06f) / 0.16f) * (1 - home);
                s.body.sho_l.x -= 0.45f * lean, s.body.sho_r.x -= 0.65f * lean;
                break;
            }
        }
        s.body.elb_l = 1.3f - 1.0f * push, s.body.elb_r = 1.5f - 1.1f * push;
        if (g.bitten) {      // and it hurts again
            const float n2 = ease((g.t - 0.52f) / 0.25f);
            s.body.spine.x -= 0.14f * n2, s.head.z += 0.20f * side * n2, s.head.x -= 0.10f * n2;
        }
    }
    return s;
}
// After a bite: how far his left hand has gone to the place (0..1).
inline float nursing(const Grab& g) { return g.bitten && g.phase == Phase::Free ? ease((g.t - 0.50f) / 0.24f) : 0.0f; }

}  // namespace dw::grab
#endif
