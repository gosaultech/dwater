// damned_waters/engine/src/loc_style.cpp
// Purpose: see dw/loc_style.hpp: every loc's own place on and below his head.
#include "dw/loc_style.hpp"

#include <algorithm>
#include <cmath>
#include <numeric>

namespace dw::locs {
namespace {
constexpr float PART_X = -0.012f, PART_FRONT = -0.09f, PART_BACK = 0.022f;   // the parting: a little to his left, brow to crown
constexpr float FACE = 112.0f * DEG2RAD;     // how far round from the back hair may hang: past this is his face
constexpr float RISE = 0.0056f;              // one layer of locs over the next (m): they lie close, or his hair stands out like a bell
constexpr int LAYERS = 6;
constexpr float TIPS_BACK = -0.098f, TIPS_FRONT = -0.066f;  // how low they reach: his collar behind, just past the jaw in front
constexpr int LOOSE = 2;                     // this many a side fell forward and hang at the edges of his face
constexpr float GATHER = 0.20f;              // how much closer in they hang at the neck than at the ears

struct Rand {
    unsigned h = 0x2545F491u;
    float operator()() { h ^= h << 13; h ^= h >> 17; h ^= h << 5; return float(h & 0xFFFF) / 65535.0f; }
    float spread(float k) { return ((*this)() - 0.5f) * 2.0f * k; }
};

float smooth(float t) { t = std::clamp(t, 0.0f, 1.0f); return t * t * (3 - 2 * t); }

Vector3 nearest(const Capsule& c, Vector3 p) {
    const Vector3 ab = Vector3Subtract(c.b, c.a);
    const float t = std::clamp(Vector3DotProduct(Vector3Subtract(p, c.a), ab) / std::max(Vector3LengthSqr(ab), 1e-9f), 0.0f, 1.0f);
    return Vector3Add(c.a, Vector3Scale(ab, t));
}

Vector3 outside(Vector3 p, const Capsule& c, float extra) {   // p moved out of c
    const Vector3 q = nearest(c, p), d = Vector3Subtract(p, q);
    const float l = Vector3Length(d), r = c.r + extra;
    return l < r ? Vector3Add(q, Vector3Scale(d, r / std::max(l, 1e-5f))) : p;
}

Vector3 out_of(const Capsule& skull, Vector3 p) { return Vector3Normalize(Vector3Subtract(p, nearest(skull, p))); }

// Round from the back of the head: 0 behind him, + to his right, +-pi his nose.
float azimuth(const Capsule& skull, Vector3 p) {
    return std::atan2(p.x, p.z - 0.5f * (skull.a.z + skull.b.z));
}

// Which way hair lies on the scalp at p: away from the parting, a little back.
Vector3 flow(const Capsule& skull, Vector3 p) {
    const Vector3 part{PART_X, skull.a.y + skull.r, std::clamp(p.z, PART_FRONT, PART_BACK)};
    const Vector3 out = out_of(skull, p);
    Vector3 w = Vector3Subtract(p, part);
    if (Vector3LengthSqr(w) < 1e-6f) w = {p.x < PART_X ? -1.0f : 1.0f, 0, 0};
    w = Vector3Add(Vector3Normalize(w), {0, -0.25f, (1.15f + 2.4f * std::exp(-(p.x - PART_X) * (p.x - PART_X) / 0.0007f)) * std::clamp((0.045f - p.z) / 0.1f, 0.0f, 1.0f)});
    w = Vector3Subtract(w, Vector3Scale(out, Vector3DotProduct(w, out)));
    return Vector3LengthSqr(w) > 1e-9f ? Vector3Normalize(w) : Vector3{0, -1, 0};
}

// n points along a line of fine ones, each `seg` from the last as the crow flies (the physics holds the
// segments between them to that length); what the line lacks is made up straight down.
std::vector<Vector3> even(const std::vector<Vector3>& fine, int n, float seg) {
    std::vector<Vector3> out{fine.front()};
    for (size_t i = 1; i < fine.size() && int(out.size()) < n; ++i) {
        Vector3 a = fine[i - 1];
        const Vector3 b = fine[i];
        while (int(out.size()) < n && Vector3Distance(b, out.back()) >= seg) {
            float lo = 0, hi = 1;   // where this stretch passes seg from the last point
            for (int k = 0; k < 18; ++k) {
                const float m = 0.5f * (lo + hi);
                (Vector3Distance(Vector3Lerp(a, b, m), out.back()) < seg ? lo : hi) = m;
            }
            a = Vector3Lerp(a, b, hi);
            out.push_back(a);
        }
    }
    while (int(out.size()) < n) out.push_back(Vector3Add(out.back(), {0, -seg, 0}));
    return out;
}

float length_of(const std::vector<Vector3>& p) {
    float l = 0;
    for (size_t i = 1; i < p.size(); ++i) l += Vector3Distance(p[i], p[i - 1]);
    return l;
}

// The places in the curtain: at each layer, which stretches of the way round are taken.
struct Curtain {
    struct Place { float at, half; };
    std::vector<Place> taken[LAYERS];
    // The free place nearest to `want` (radians round), low layers first; -1 if there's none within reach.
    int find(float want, float r, float base, float& got) const {
        int best = -1;
        float cost = 1e9f;
        for (int layer = 0; layer < LAYERS; ++layer) {
            const float R = base + RISE * float(layer), half = r * 0.94f / R;
            for (int k = 0; k <= 56; ++k) {
                const float at = want + (k % 2 ? 1.0f : -1.0f) * float((k + 1) / 2) * 1.6f * DEG2RAD;
                if (std::fabs(at) > FACE) continue;
                const float c = std::fabs(at - want) * R + 0.017f * float(layer);
                if (c >= cost) continue;
                bool free = true;
                for (const Place& p : taken[layer]) free = free && std::fabs(p.at - at) > p.half + half;
                if (free) { cost = c; best = layer; got = at; }
            }
        }
        return best;
    }
};
}  // namespace

Style comb(const std::vector<Root>& roots, const Capsule& skull, const std::vector<Capsule>& body) {
    Style s;
    Rand rnd;
    const size_t N = roots.size();
    // The lowest-rooted first: they lie closest to the head.
    std::vector<size_t> order(N);
    std::iota(order.begin(), order.end(), size_t(0));
    std::sort(order.begin(), order.end(), [&](size_t a, size_t b) { return roots[a].pos.y < roots[b].pos.y; });
    std::vector<std::vector<Vector3>> path(N);
    s.seg.assign(N, 0); s.radius.assign(N, 0); s.stiff.assign(N, 0); s.pinned.assign(N, 1); s.layer.assign(N, 0);
    Curtain curtain;
    int fell[2] = {0, 0};
    const float base = skull.r + 0.0050f, brim = skull.a.y - 0.012f;   // the curtain's inner side; the height at which hair leaves the head
    for (const size_t i : order) {
        const Vector3 root = roots[i].pos, out = out_of(skull, root);
        const float r = 0.0044f + 0.0014f * rnd();
        s.radius[i] = r;
        std::vector<Vector3> fine{Vector3Subtract(root, Vector3Scale(out, 0.003f))};
        // Where it would leave the head if it simply followed the flow.
        Vector3 p = root;
        for (int k = 0; k < 60 && p.y > brim; ++k) {
            p = Vector3Add(p, Vector3Scale(flow(skull, p), 0.006f));
            p = Vector3Add(nearest(skull, p), Vector3Scale(out_of(skull, p), skull.r));
        }
        // A few have fallen forward and hang beside his face, at its edges: never over his eyes.
        const int side = root.x > PART_X;
        const float off = std::fabs(root.x - PART_X);
        const bool forward = root.z < -0.060f && off > 0.018f && off < 0.052f && fell[side] < LOOSE && rnd() < 0.5f;
        if (forward) ++fell[side];
        const float natural = std::clamp(azimuth(skull, p) + rnd.spread(0.05f), -FACE, FACE);
        float at = natural;
        int layer = forward ? 0 : curtain.find(natural, r, base, at);
        if (layer < 0) layer = LAYERS - 1;
        if (forward) at = (side ? 1.0f : -1.0f) * (2.25f + 0.12f * float(fell[side]));
        const float R = forward ? skull.r + 0.018f : base + RISE * float(layer);
        if (!forward) curtain.taken[layer].push_back({at, r * 0.94f / R});
        const float cz = 0.5f * (skull.a.z + skull.b.z), stretch = 0.5f * std::fabs(skull.b.z - skull.a.z);
        const Vector3 leave{std::sin(at) * R, std::min(brim, root.y - 0.004f), cz + std::cos(at) * (R + stretch)};
        // Along the scalp from the root to there, rising over whatever is rooted below it.
        // At this length a loc has body: it stands up out of its root before it bends over, bows a little to one
        // side on its way across the head, and no two rise by quite as much.
        const Vector3 to = out_of(skull, leave);
        const float ang = std::acos(std::clamp(Vector3DotProduct(out, to), -1.0f, 1.0f)), sn = std::max(std::sin(ang), 1e-3f);
        const float far = Vector3Distance(leave, nearest(skull, leave));
        const int steps = std::max(4, int(ang * 0.09f / 0.004f));
        const float lift = (0.5f + 1.5f * rnd()) * r, bow = rnd.spread(0.011f) * std::min(1.0f, ang), knee = rnd.spread(0.5f);
        const Vector3 across = Vector3Normalize(Vector3Add(Vector3CrossProduct(out, to), {1e-5f, 0, 0}));
        for (int k = 1; k <= steps; ++k) {
            const float t = float(k) / float(steps);
            const Vector3 dir = ang < 0.02f ? to : Vector3Normalize(Vector3Add(Vector3Scale(out, std::sin((1 - t) * ang) / sn), Vector3Scale(to, std::sin(t * ang) / sn)));
            const Vector3 c = Vector3Lerp(nearest(skull, root), nearest(skull, leave), t);
            const float rise = Lerp(skull.r + 0.55f * r, far, 0.3f * smooth(t * 2.5f) + 0.7f * t * t) + lift * std::sin(std::min(1.0f, t * 1.7f) * PI);
            fine.push_back(Vector3Add(Vector3Add(c, Vector3Scale(dir, rise)), Vector3Scale(across, bow * std::sin(PI * t + knee * t * (1 - t)))));
        }
        const float on_head = length_of(fine);
        // And down, each its own way: kicked out by the ones beneath it or tucked in behind them, bending once
        // or twice before it ends. No two are quite the same length.
        const float front = smooth((std::fabs(at) - 1.2f) / 0.6f);
        const float tip = std::min(Lerp(TIPS_BACK, TIPS_FRONT, front) + rnd.spread(0.046f) - 0.003f * float(layer), root.y - 0.055f);
        const Vector3 away{std::sin(at), 0, std::cos(at)}, aside{std::cos(at), 0, -std::sin(at)};
        const float lean = rnd.spread(0.13f), curl = rnd.spread(0.42f), loose = 0.012f * rnd() * rnd(), turn = 18.0f + 16.0f * rnd(), phase = 6.28f * rnd();
        Vector3 q = fine.back();
        Vector3 way = Vector3Normalize(Vector3Subtract(fine.back(), fine[fine.size() - 2]));
        const float from = q.y, drop = std::max(0.02f, from - tip);
        for (int k = 0; k < 160 && q.y > tip; ++k) {
            const float down = std::clamp((from - q.y) / drop, 0.0f, 1.0f);
            Vector3 want{0, -1, 0};
            // Its own weight: straight down, and in toward his neck.
            const float out_now = std::sin(at) * q.x + std::cos(at) * (q.z - cz) - stretch * std::fabs(std::cos(at)), home = R * (1.0f - (forward ? 0.0f : GATHER) * smooth(down * 1.1f)) + loose;
            want = Vector3Add(want, Vector3Scale(away, std::clamp((home - out_now) / 0.02f, -0.42f, 0.22f)));
            want = Vector3Add(want, Vector3Scale(aside, lean + curl * down * std::sin(turn * (from - q.y) + phase)));
            way = Vector3Normalize(Vector3Lerp(way, Vector3Normalize(want), 0.22f));   // (it bends, it doesn't snap)
            if (way.y > -0.25f) way = Vector3Normalize({way.x, -0.25f, way.z});
            q = Vector3Add(q, Vector3Scale(way, 0.003f));
            q = outside(q, skull, r + 0.4f * RISE * float(layer));
            for (const Capsule& c : body) q = outside(q, c, r + RISE * 0.5f * float(layer));
            fine.push_back(q);
        }
        for (size_t k = 1; k < fine.size(); ++k) fine[k] = outside(fine[k], skull, 0.25f * r);
        const float len = length_of(fine);
        s.seg[i] = len / float(s.n - 1);
        path[i] = even(fine, s.n, s.seg[i]);
        s.pinned[i] = std::clamp(int(on_head * 0.9f / s.seg[i]) + 1, 1, s.n - 2);
        s.stiff[i] = forward ? 0.24f : 0.12f;      // (short enough to have some spring of its own)
        s.layer[i] = layer;
    }
    for (const auto& p : path) s.rest.insert(s.rest.end(), p.begin(), p.end());
    // How much light finds its way to each point of each loc: what lies over it, outward and upward, takes it.
    s.light.assign(s.rest.size(), 1.0f);
    for (size_t a = 0; a < s.rest.size(); ++a) {
        const Vector3 p = s.rest[a], sky = Vector3Normalize(Vector3Add(out_of(skull, p), {0, 0.55f, 0}));
        float over = 0;
        for (size_t c = 0; c < s.rest.size(); ++c) {
            if (c / size_t(s.n) == a / size_t(s.n)) continue;
            const Vector3 v = Vector3Subtract(s.rest[c], p);
            const float d2 = Vector3LengthSqr(v);
            if (d2 > 0.0016f || d2 < 1e-9f) continue;      // (4 cm round it)
            const float d = std::sqrt(d2);
            over += std::max(0.0f, Vector3DotProduct(v, sky) / d) * (1.0f - d / 0.04f);
        }
        s.light[a] = std::clamp(1.15f / (1.0f + 0.42f * over), 0.2f, 1.0f);
    }
    return s;
}

float bare(const Style& s, const std::vector<Root>& roots, const Capsule& skull) {
    std::vector<Vector3> spots;
    for (size_t i = 0; i < roots.size(); ++i) {
        spots.push_back(roots[i].pos);
        for (size_t j = i + 1; j < roots.size(); ++j)   // and halfway to each neighbour
            if (Vector3Distance(roots[i].pos, roots[j].pos) < 0.027f) spots.push_back(Vector3Lerp(roots[i].pos, roots[j].pos, 0.5f));
    }
    size_t seen = 0;
    for (const Vector3& p : spots) {
        const Vector3 d = out_of(skull, p);
        bool under = false;
        for (size_t i = 0; i < s.count() && !under; ++i)
            for (int k = 0; k + 1 < s.n && !under; ++k)
                for (float t : {0.0f, 0.25f, 0.5f, 0.75f}) {
                    const Vector3 v = Vector3Subtract(Vector3Lerp(s.rest[i * size_t(s.n) + size_t(k)], s.rest[i * size_t(s.n) + size_t(k) + 1], t), p);
                    const float along = Vector3DotProduct(v, d);
                    const float full = (float(k) + t) * s.seg[i] < 0.02f ? 1.6f : 1.1f;   // (drawn that much fuller where it leaves the scalp: cast_survivor.cpp)
                    if (along > -0.006f && Vector3Length(Vector3Subtract(v, Vector3Scale(d, along))) < s.radius[i] * full) { under = true; break; }
                }
        seen += !under;
    }
    return spots.empty() ? 0.0f : float(seen) / float(spots.size());
}

}  // namespace dw::locs
