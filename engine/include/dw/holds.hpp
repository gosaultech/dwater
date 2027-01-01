// damned_waters/engine/include/dw/holds.hpp
// Purpose: the other ways of taking hold of him, one for each kind of Drowned, on the same rules as the walker's (dw/grab.hpp):
//  - the runner goes in under his arms and round his waist, and drives him back across the floor;
//  - the giant takes him under the arms and lifts him off his feet; the Canal Prince does too, and hurls him away if he's too slow;
//  - the crawler gets him by the ankle;
// and the swing of the arm the two big ones have besides. Pure, no allocation, unit-tested (tests/test_holds.cpp).
//
// ELI5: the same dance with four partners. The steps are counted the same; who leans on whom, and where the hands go, differs.
#ifndef DW_HOLDS_HPP
#define DW_HOLDS_HPP
#include "dw/grab.hpp"

namespace dw::grab {

constexpr float RUSH = 0.50f;          // s the runner drives him back
constexpr float PAST = 0.18f;          // m to the side: where its head goes, past his hip
constexpr float RISE = 0.42f;          // s until he is as high as it lifts him

// Which one a kind has: the runner 1, the giant 2, the Canal Prince 3; anything on its belly, his ankle.
inline Hold hold_of(int breed, bool crawling) { return crawling ? Hold::Ankle : breed == 1 ? Hold::Tackle : breed == 2 ? Hold::Lift : breed == 3 ? Hold::Hurl : Hold::Coat; }
inline bool lifts(Hold h) { return h == Hold::Lift || h == Hold::Hurl; }

// From how far off (m) its hands find him.
inline float reaches(Hold h) { return h == Hold::Coat ? REACH : h == Hold::Tackle ? 1.15f : h == Hold::Ankle ? 1.25f : 1.35f; }

// What he can answer it with: no forehead for one that hangs round his waist, no arms long enough for one that holds him up.
inline bool answers(Hold h, Counter c) {
    switch (h) {
        case Hold::Coat: return true;
        case Hold::Tackle: return c != Counter::Headbutt;
        case Hold::Lift: case Hold::Hurl: return c != Counter::Shove;
        case Hold::Ankle: return c == Counter::Kick;
    }
    return false;
}
// The next one: never the same twice running, where there is another. `roll` 0..1.
inline Counter answer(Hold h, int last, float roll) {
    const int first = last + 1 + int(std::clamp(roll, 0.0f, 0.999f) * float(COUNTERS - 1));
    for (int k = 0; k < COUNTERS; ++k)
        if (const auto c = Counter((first + k) % COUNTERS); answers(h, c) && int(c) != last) return c;
    return answers(h, Counter(last)) ? Counter(last) : Counter::Kick;
}

// How far his feet are off the floor (m).
inline float air(const Grab& g) {
    if (!lifts(g.hold) || !g.on()) return 0;
    const float up = g.high * (ease(g.clock / RISE) + 0.05f * std::sin(g.clock * 4.1f) * ease((g.clock - RISE) / 0.3f));
    if (g.phase == Phase::Free) {
        const float s = std::max(0.0f, g.t - SHOVE_AT);
        return std::max(0.0f, up - 4.9f * s * s);
    }
    if (g.hurled()) {
        const float s = g.t - HURL_AT;
        return std::max(0.0f, g.high + 0.15f + 1.7f * s - 4.9f * s * s);
    }
    return up + (g.hold == Hold::Hurl && g.phase == Phase::Bitten ? 0.15f * ease(g.t / HURL_AT) : 0.0f);
}
// How fast the runner drives him back (m/s).
inline float rush(const Grab& g) { return g.hold == Hold::Tackle && g.struggling() && g.clock < RUSH ? 4.2f * (1 - ease(g.clock / RUSH)) : 0.0f; }

// How far apart the two stand.
inline float apart(const Grab& g, float arm) {
    const float k = ease(g.t / SHOVE_AT);
    switch (g.hold) {
        case Hold::Coat: return gap(g, arm);
        case Hold::Tackle: return 0.56f + (g.phase == Phase::Free ? 0.14f * k : 0.015f * g.jolt);
        case Hold::Lift: case Hold::Hurl: {
            const float holds = 0.14f + 0.86f * arm - (g.hold == Hold::Lift ? 0.10f * g.lean : 0.0f) + 0.02f * g.jolt;
            return g.phase != Phase::Free ? holds : g.counter == Counter::Headbutt ? holds + ((g.bitten ? 0.63f : 0.58f) - holds) * k : holds + 0.06f * k;
        }
        case Hold::Ankle: return 1.02f + 0.03f * g.jolt;
    }
    return gap(g, arm);
}

// Each of them is built differently: from how far its hands were from where they belong a frame ago, and how far its head was into him,
// how much nearer it comes and how much further to the side it leans (m).
struct Snug {
    float nearer = 0, aside = 0;
    float slack[2]{};      // -1..1: an arm that can't get right round him takes hold further to the front; one with too little room, further behind him
    void update(Hold h, const float (&offs)[2], const bool (&cramped)[2], float into, float dt) {
        if (h == Hold::Coat) return;
        const float off = std::max(cramped[0] ? 0.0f : offs[0], cramped[1] ? 0.0f : offs[1]), k = 1 - std::exp(-dt * 12.0f), most = h == Hold::Ankle ? 0.32f : h == Hold::Tackle ? 0.28f : 0.24f;
        nearer = std::clamp(nearer + (off > 0.004f ? 2.5f * off : -0.001f) * k, 0.0f, most);
        if (h == Hold::Tackle)
            for (int s = 0; s < 2; ++s) slack[s] = std::clamp(slack[s] + (offs[s] > 0.004f ? (cramped[s] ? -8.0f : 8.0f) * offs[s] : 0.0f) * k, -1.0f, 1.0f);
        if (h == Hold::Tackle) aside = std::clamp(aside + (into > 0 ? 2.0f * into : into < -0.015f ? -0.010f : 0.0f) * k, 0.0f, 0.30f);
    }
};

// ── Coming at him ──────────────────────────────────────────────────────────────
// The runner's dive: no stillness to warn him but a dip, then head down and arms wide for his waist.
inline Shape dive(float t, float lands, float side) {
    const float dip = ease(t / (0.35f * lands)), go = ease((t - 0.35f * lands) / (0.60f * lands)), past = ease((t - lands) / 0.25f);
    Shape s;
    s.body.hips = {-(PAST + 0.10f) * side * go, -0.08f * dip - 0.15f * go - 0.05f * past, 0.04f * dip - 0.14f * go};
    s.body.pelvis = {-0.15f * dip - 0.30f * go, 0.12f * side * dip * (1 - go), 0};
    s.body.spine = {-0.10f * dip - 0.38f * go - 0.10f * past, 0.20f * side * dip * (1 - go), 0};
    s.body.chest = {-0.05f * dip - 0.14f * go, 0.12f * side * dip * (1 - go), 0};
    s.body.sho_l = {0.35f * dip - 0.50f * dip * (1 - go) + 1.10f * go, 0, -0.35f * dip - 0.45f * go * (1 - past)};
    s.body.sho_r = {0.35f * dip - 0.50f * dip * (1 - go) + 1.10f * go, 0, 0.35f * dip + 0.45f * go * (1 - past)};
    s.body.elb_l = s.body.elb_r = 0.9f - 0.3f * go;
    s.neck = {0.15f * dip + 0.25f * go, 0, 0}, s.head = {0.10f * dip + 0.25f * go, 0, 0.10f * side * go};
    s.jaw = 0.3f + 0.6f * go;
    s.split = (0.25f + 0.35f * go) * side;
    return s;
}
// The big ones reach: they draw themselves up, the arms come out low and wide, and close under his.
inline Shape reach(float t, float lands, float side) {
    const float draw = ease(t / (0.45f * lands)), go = ease((t - 0.45f * lands) / (0.50f * lands)), past = ease((t - lands) / 0.25f);
    Shape s;
    s.body.hips = {0.03f * side * draw * (1 - go), 0.01f * draw - 0.09f * go - 0.03f * past, 0.05f * draw - 0.15f * go};
    s.body.pelvis = {0.06f * draw - 0.16f * go, 0.14f * side * draw * (1 - go), 0};
    s.body.spine = {0.12f * draw - 0.30f * go - 0.08f * past, 0.18f * side * draw * (1 - go), 0.05f * side * draw};
    s.body.chest = {0.08f * draw - 0.14f * go, 0.10f * side * draw * (1 - go), 0};
    s.body.sho_l = {0.20f * draw + 1.15f * go, 0, -0.55f * draw + 0.35f * go}, s.body.sho_r = {0.10f * draw + 1.25f * go, 0, 0.55f * draw - 0.35f * go};
    s.body.elb_l = 0.35f + 0.35f * draw - 0.25f * go, s.body.elb_r = 0.35f + 0.45f * draw - 0.35f * go;
    s.neck = {-0.20f * draw + 0.20f * go, 0, 0.10f * side * draw}, s.head = {-0.12f * draw + 0.14f * go, 0, 0.16f * side * draw * (1 - go)};
    s.jaw = 0.2f * draw + 0.6f * go;
    s.split = (0.22f + 0.26f * go) * side;
    s.fist = 0.1f;
    return s;
}
// ... or swing: the whole body winds round behind one arm, and that comes over and across like a gate in the wind.
inline Shape swipe(float t, float lands, float side) {
    const float wind = ease(t / (0.62f * lands)) * (1 - ease((t - 0.72f * lands) / (0.28f * lands))), through = ease((t - 0.72f * lands) / (0.34f * lands)), ends = ease((t - 1.10f * lands) / 0.45f);
    const float w = -side, k = through * (1 - 0.7f * ends);      // (w: toward the arm it swings; side > 0: the right)
    Shape s;
    s.body.hips = {-0.05f * w * wind, -0.05f * wind - 0.09f * k, 0.05f * wind - 0.14f * k};
    s.body.pelvis = {0.05f * wind - 0.14f * k, 0.30f * w * wind - 0.26f * w * k, 0};
    s.body.spine = {0.14f * wind - 0.28f * k, 0.38f * w * wind - 0.40f * w * k, 0.10f * w * wind};
    s.body.chest = {0.10f * wind - 0.14f * k, 0.26f * w * wind - 0.26f * w * k, 0};
    const float out = side > 0 ? 1.0f : -1.0f;
    const Vector3 arm = {0.35f + 1.75f * wind + 1.05f * k, 0, out * (0.15f + 0.75f * wind - 0.60f * k)}, rest = {0.25f + 0.30f * wind - 0.15f * k, 0, -out * (0.14f + 0.30f * k)};
    (side > 0 ? s.body.sho_r : s.body.sho_l) = arm, (side > 0 ? s.body.sho_l : s.body.sho_r) = rest;
    (side > 0 ? s.body.elb_r : s.body.elb_l) = 0.30f + 0.85f * wind, (side > 0 ? s.body.elb_l : s.body.elb_r) = 0.35f + 0.3f * wind;
    s.neck = {-0.10f * wind, -0.20f * w * wind, 0}, s.head = {0.05f, -0.30f * w * wind + 0.20f * w * k, 0.12f * w * wind};
    s.jaw = 0.25f + 0.75f * std::max(wind, k);
    s.split = (0.26f + 0.20f * k) * -out;
    s.fist = 0.35f;
    return s;
}

// ── Its half ────────────────────────────────────────────────────────────────
inline Shape holds_him(const Grab& g, float side) {
    if (g.hold == Hold::Coat || g.hold == Hold::Ankle) return holder(g, side);
    const float c = g.clock, j = g.jolt, wrench = std::sin(c * 4.3f) * 0.6f + std::sin(c * 7.1f + 1.1f) * 0.4f;
    const float go = g.phase == Phase::Free ? ease((g.t - SHOVE_AT + 0.04f) / 0.10f) : g.hurled() ? 1.0f : 0.0f;
    Shape s;
    s.hands = 1 - go, s.fist = 0.7f * s.hands;
    if (g.hold == Hold::Tackle) {      // bent double, its shoulder in his stomach, shoving; its head past his hip
        const float drives = 1 - ease(c / RUSH), snap = std::max(0.0f, std::sin(c * 10.0f));
        s.body.hips = {-0.10f * side + 0.012f * wrench, -0.30f + 0.03f * j, 0.04f + 0.04f * j};
        s.body.pelvis = {-0.58f, 0.03f * wrench, 0.03f * wrench};
        s.body.spine = {-0.42f + 0.06f * j, 0.04f * wrench, 0.04f * wrench};
        s.body.chest = {-0.12f + 0.04f * j, 0.03f * wrench + 0.14f * side, 0.03f * wrench};
        s.body.sho_l = {1.25f, 0, -0.30f}, s.body.sho_r = {1.25f, 0, 0.30f}, s.body.elb_l = s.body.elb_r = 0.9f;
        s.neck = {0.28f, 0.15f * side, 0.12f * side}, s.head = {0.22f + 0.12f * snap, 0.22f * side, 0.14f * side};
        s.jaw = 0.4f + 0.5f * (1 - snap);
        s.split = (0.42f + 0.16f * drives * std::sin(c * 22.0f)) * side;
        if (g.phase == Phase::Bitten) s.jaw = 1.1f - 0.9f * ease((g.t - BITE_AT + 0.05f) / 0.06f), s.head.z += 0.1f * std::sin(g.t * 26.0f) * ease((g.t - BITE_AT) / 0.05f);
        return s;
    }
    // Holding him up: its back hollow under the weight, its arms out straight; then it brings him in to its mouth, or back over, to throw.
    const float up = ease(c / RISE), shakes = std::sin(c * 9.0f) * 0.5f + std::sin(c * 13.3f) * 0.5f;
    s.body.hips = {0.03f * wrench, -0.08f + 0.05f * up, -0.02f + 0.05f * up};
    s.body.pelvis = {-0.05f + 0.06f * up, 0.10f * wrench, 0};
    s.body.spine = {-0.14f + 0.20f * up + 0.10f * j, 0.13f * wrench + 0.02f * shakes, 0.05f * wrench};
    s.body.chest = {-0.06f + 0.10f * up + 0.08f * j, 0.10f * wrench, 0};
    s.body.sho_l = {1.15f + 0.35f * up, 0, -0.06f}, s.body.sho_r = {1.15f + 0.35f * up, 0, 0.06f}, s.body.elb_l = s.body.elb_r = 0.35f;
    s.neck = {0.02f + 0.18f * j, 0.08f * side, 0.08f * side}, s.head = {0.06f + 0.16f * j, 0.10f * side, 0.14f * side + 0.05f * shakes};
    s.jaw = 0.45f + 0.35f * up * std::fabs(shakes);
    s.split = 0.40f * side;
    if (g.phase == Phase::Bitten && g.hold == Hold::Lift) s.jaw = 1.15f - ease((g.t - BITE_AT + 0.05f) / 0.06f), s.head.z += 0.16f * std::sin(g.t * 26.0f) * ease((g.t - BITE_AT) / 0.05f);
    if (g.phase == Phase::Bitten && g.hold == Hold::Hurl) {
        const float back = ease(g.t / (0.75f * HURL_AT)) * (1 - ease((g.t - 0.78f * HURL_AT) / (0.22f * HURL_AT))), over = ease((g.t - 0.78f * HURL_AT) / (0.30f * HURL_AT)) * (1 - 0.7f * ease((g.t - HURL_AT - 0.25f) / 0.4f));
        s.body.spine.x += 0.18f * back - 0.50f * over, s.body.chest.x += 0.16f * back - 0.24f * over, s.body.pelvis.x += 0.08f * back - 0.16f * over;
        s.body.hips.z += 0.05f * back - 0.16f * over, s.body.hips.y -= 0.06f * back + 0.05f * over;
        s.jaw = 0.5f + 0.6f * std::max(back, over);
    }
    return s;
}

// ── His half ──────────────────────────────────────────────────────────────────
// His legs, hanging: each a pendulum with a mind to kick.
inline void dangles(Shape& s, float c, float wild) {
    s.dangle = 1;
    for (int k = 0; k < 2; ++k) {
        const float a = c * 9.3f + (k ? kHalfTurn : 0.0f), kick = std::sin(a) * 0.7f + std::sin(a * 1.47f + 0.8f) * 0.3f;
        s.thigh[k] = 0.22f + 0.52f * wild * kick, s.shin[k] = 0.30f + 0.55f * wild * (0.5f + 0.5f * std::sin(a - 1.2f));
    }
}
// Hurled: `t` s since it let go of him. Through the air on his back, all arms and legs; down on his feet with the floor coming up at him,
// folding as he slides; and up.
inline Shape hurled(float t, float lands, float side) {
    const float fly = ease(t / 0.10f) * (1 - ease((t - lands + 0.04f) / 0.10f)), down = ease((t - lands) / 0.10f) * (1 - ease((t - lands - 0.36f) / 0.42f)), up = ease((t - lands - 0.36f) / 0.42f);
    Shape s;
    s.body.hips = {0, -0.06f - 0.34f * down, 0.03f * fly + 0.10f * down};
    s.body.pelvis = {0.26f * fly - 0.34f * down, 0.16f * side * fly, 0.06f * side * down};
    s.body.spine = {0.20f * fly - 0.48f * down - 0.04f * up, 0.20f * side * (fly + 0.5f * down), 0};
    s.body.chest = {0.14f * fly - 0.20f * down, 0.10f * side * fly, 0};
    s.body.sho_l = {1.55f * fly + 0.95f * down + 0.35f * up, 0, -0.80f * fly - 0.45f * down}, s.body.sho_r = {1.25f * fly + 0.45f * down + 0.45f * up, 0, 0.90f * fly + 0.55f * down};
    s.body.elb_l = 0.5f + 0.1f * down, s.body.elb_r = 0.7f;
    s.neck = {-0.25f * fly + 0.24f * down, 0, 0}, s.head = {-0.20f * fly + 0.20f * down, 0, 0.10f * side * fly};
    s.split = -0.42f * side;
    s.hands = 0, s.fist = 0.3f;
    if (t < lands) {
        s.dangle = 1;
        s.thigh[0] = 0.75f * fly + 0.1f * side, s.thigh[1] = 0.55f * fly - 0.1f * side, s.shin[0] = 0.35f + 0.25f * fly, s.shin[1] = 0.70f;
    }
    return s;
}
// How long he is in the air from `high` metres up, as air() has it.
inline float lands_after(float high) { return (1.7f + std::sqrt(1.7f * 1.7f + 4 * 4.9f * (high + 0.15f))) / (2 * 4.9f); }

inline Shape held_by(const Grab& g, float side) {
    if (g.hold == Hold::Coat) return victim(g, side);
    if (g.hurled()) return hurled(g.t - HURL_AT, lands_after(g.high), side);
    Shape s = victim(g, side);
    const float c = g.clock, p = g.panic, j = g.jolt;
    if (lifts(g.hold)) {
        const bool off = air(g) > 0.015f;
        if (g.phase != Phase::Free) {
            s.body.hips = {0.02f * std::sin(c * 9.3f), 0, 0};
            s.body.pelvis.x = 0.16f - 0.10f * j, s.body.spine.x = -0.10f + 0.08f * std::sin(c * 8.0f) * p, s.body.chest.x = -0.04f;
            s.neck = {-0.14f, 0.12f * std::sin(c * 6.1f) * p, 0}, s.head = {-0.10f + 0.10f * p, 0.14f * std::sin(c * 6.1f) * p, 0.08f * side};
            if (off) dangles(s, c, 0.35f + 0.65f * std::max(p, j));
            if (g.phase == Phase::Bitten && g.hold == Hold::Lift) { const float in = ease((g.t - BITE_AT) / 0.07f); s.neck.x += 0.30f * in, s.head.x += 0.36f * in, s.body.spine.x += 0.20f * in; }
        } else if (off) {
            dangles(s, c, 0.15f);
            if (g.counter == Counter::Kick) {      // both knees up to his chest between them, and out
                const float knees = ease(g.t / 0.19f), out = ease((g.t - 0.19f) / 0.11f);
                s.knee = s.leg = 0;
                for (int k = 0; k < 2; ++k) s.thigh[k] = 0.22f + 1.55f * knees - 0.35f * out - (k ? 0.08f : 0.0f), s.shin[k] = 0.30f + 1.55f * knees - 1.55f * out;
                const float falls = 1 - ease((g.t - 0.38f) / 0.20f);
                s.body.pelvis.x = (0.10f + 0.20f * out) * falls, s.body.spine.x = (-0.20f * knees + 0.30f * out) * falls;
                s.hands = 1 - ease((g.t - 0.27f) / 0.08f);
            }
        } else {      // down again: his knees take it
            const float land = ease((g.t - SHOVE_AT - 0.10f) / 0.10f) * (1 - ease((g.t - SHOVE_AT - 0.24f) / 0.26f));
            s.knee = s.leg = 0, s.hands = 0;
            s.body.hips.y -= 0.16f * land, s.body.spine.x -= 0.25f * land, s.body.chest.x -= 0.10f * land;
        }
        return s;
    }
    if (g.hold == Hold::Tackle) {
        const float hit = ease(c / 0.10f) * (1 - ease((c - 0.30f) / 0.35f));
        if (g.phase != Phase::Free) {      // doubled over it; running backwards to stay up, then braced
            s.body.hips = {0.01f * std::sin(c * 8.0f), -0.13f - 0.04f * hit, 0.16f + 0.05f * hit - 0.03f * j};
            s.body.pelvis.x = -0.30f - 0.10f * hit, s.body.spine.x = -0.20f - 0.28f * hit + 0.10f * j, s.body.chest.x = -0.08f - 0.10f * hit;
            s.neck = {-0.02f + 0.30f * hit, 0.10f * std::sin(c * 6.0f) * p, 0}, s.head = {-0.10f + 0.25f * hit, 0.14f * std::sin(c * 6.0f) * p, 0};
            s.body.spine.y *= 0.25f, s.body.chest.y *= 0.25f, s.body.pelvis.y *= 0.25f, s.body.spine.z *= 0.25f, s.body.chest.z = 0, s.body.pelvis.z = 0;      // (held round the middle, only his shoulders still turn)
            s.split = -(0.42f + 0.10f * hit) * side;
            if (g.phase == Phase::Bitten) { const float in = ease((g.t - BITE_AT) / 0.07f) * (1 - 0.7f * ease((g.t - 0.72f) / 0.28f)); s.neck.x += 0.34f * in, s.head.x += 0.40f * in, s.body.chest.x += 0.16f * in; }
        } else if (g.counter == Counter::Kick) {      // his knee, up into its face
            s.leg = 0;
            const float knee = ease((g.t - 0.12f) / 0.16f) * (1 - ease((g.t - 0.46f) / 0.22f));
            s.knee = knee;
            s.body.spine.x = -0.30f * (1 - ease((g.t - 0.35f) / 0.25f)), s.body.pelvis.x = -0.12f + 0.14f * knee;
        }
        return s;
    }
    // By the ankle: he pulls, it doesn't come; he looks down at what has him. Then his other boot comes down on its head.
    const float tug = std::max(0.0f, std::sin(c * 6.6f)), startled = ease(c / 0.10f) * (1 - ease((c - 0.25f) / 0.3f));
    if (g.phase != Phase::Free) {
        s.body.hips = {0.05f * side, -0.10f - 0.04f * tug, 0.12f + 0.10f * tug * p + 0.06f * j};
        s.body.pelvis = {0.02f - 0.10f * startled, 0.14f * side, 0}, s.body.spine = {-0.14f + 0.12f * tug * p - 0.16f * startled, 0.12f * side + 0.08f * std::sin(c * 7.0f) * p, 0.06f * std::sin(c * 5.0f)}, s.body.chest = {-0.10f, 0.08f * side, 0};
        s.neck = {-0.32f, 0, 0}, s.head = {-0.26f, 0.08f * std::sin(c * 6.0f) * p, 0};
        s.split = 0.50f * side;
        if (g.phase == Phase::Bitten) { const float in = ease((g.t - BITE_AT) / 0.07f) * (1 - 0.7f * ease((g.t - 0.72f) / 0.28f)); s.body.hips.y -= 0.08f * in, s.neck.x += 0.55f * in, s.head.x += 0.60f * in, s.body.spine.x += 0.20f * in; }
    } else {
        const float over = 1 - ease((g.t - 0.45f) / 0.25f);
        s.split = 0.50f * side;
        s.body.hips = {0.04f * side, -0.07f, 0.02f - 0.05f * ease((g.t - 0.19f) / 0.11f) * over}, s.body.pelvis = {0.04f, 0, 0}, s.body.spine = {-0.12f * over, 0, 0}, s.body.chest = {-0.08f * over, 0, 0};
        s.neck = {-0.30f * over, 0, 0}, s.head = {-0.24f * over, 0, 0};
    }
    s.hands = 0, s.fist = 0.4f;      // (nothing for them to hold: out, for his balance)
    s.body.sho_l = {0.55f + 0.35f * startled, 0, -0.62f - 0.20f * std::sin(c * 6.6f)}, s.body.sho_r = {0.75f, 0, 0.28f}, s.body.elb_l = 0.75f, s.body.elb_r = 0.55f;
    return s;
}

}  // namespace dw::grab
#endif
