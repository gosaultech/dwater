// damned_waters/engine/src/cast_survivor.cpp
// Purpose: the survivor. His body, clothes, face and hair cap come from
// engine/assets/characters/survivor.dwc (built from MakeHuman's CC0 human by
// tools/characters); here we add what moves or is held: his locs and the cloth that ties
// them, the lens of the torch on his harness, and his guns (cast_guns.cpp).
#include <cmath>

#include "cast_common.hpp"
#include "cast_guns.hpp"
#include "dw/room_spec.hpp"
#include "gear.hpp"

namespace dw {
using namespace cast;
Character build_survivor() {
    Character c;
    c.kind = Kind::Survivor;
    c.thickness_ = 0.12f;
    if (!c.load_body(repo_root() + "/engine/assets/characters/survivor.dwc")) return c;
    c.head_c_ = {0, 0.075f, -0.02f};
    // The skull, fitted to this scalp (tools/characters measures it): a short capsule running front
    // to back, since a head is longer than it is wide. The locs hug it and collide with it, along
    // with the neck, shoulders and upper back.
    const Vector3 skA{0, 0.07f, -0.01f}, skB{0, 0.07f, 0.02f};
    const float skR = 0.08f;
    c.colliders_ = {{J_HEAD, J_HEAD, skA, skB, skR},
                    {J_NECK, J_HEAD, {0, 0, 0.005f}, {0, 0, 0.01f}, 0.058f},
                    {J_SHO_L, J_SHO_R, {0, 0.035f, 0.02f}, {0, 0.035f, 0.02f}, 0.075f},
                    {J_CHEST, J_CHEST, {0, 0.06f, 0.07f}, {0, 0.06f, 0.07f}, 0.14f},
                    {J_CHEST, J_CHEST, {-0.07f, 0.03f, -0.1f}, {0.07f, 0.03f, -0.1f}, 0.11f},   // the front of the hoodie
                    {J_HEAD, J_HEAD, {0, 0.0f, -0.035f}, {0, 0.1f, -0.035f}, 0.08f}};          // the face
    auto axis_at = [&](Vector3 p) { return Vector3{0, skA.y, std::clamp(p.z, skA.z, skB.z)}; };   // nearest point on the skull's axis
    // His locs: rooted in sections all over the scalp, worn half up. Everything from the brow over the
    // crown is drawn back over the head and tied high behind it with a strip of ochre cloth, the ends
    // spilling out of the knot and down his back; the ones round the sides and the nape hang loose to
    // the shoulder, two have worked free at the brow, and a few wear a brass cuff. Tied hair goes where
    // the head goes up to the knot (Strands::pinned) and swings from there.
    Character::Strands locs;
    locs.joint = J_HEAD;
    locs.n = 15;
    locs.sides = 10;
    locs.mat = MAT_LOCS;
    locs.sub = 2;          // a smooth curve through the points
    locs.aux_along = true;
    locs.lump = 0.12f;     // palm-rolled: it swells and thins
    locs.wave = 0.0016f;   // and wanders a little off its line
    locs.root = 0.8f;      // slimmer new growth at the scalp
    locs.fluff = 1.16f;    // the margin the shader frays into loose hairs
    locs.taper = 0.2f;
    locs.col = {40, 32, 27, 255};
    locs.tip = {66, 50, 38, 255};   // sun-bleached ends
    c.rope_ = Character::shared_maps(repo_root() + "/engine/assets/detail/loc", true);
    unsigned h = 0x2545F491u;
    auto rnd = [&h]() { h ^= h << 13; h ^= h >> 17; h ^= h << 5; return float(h & 0xFFFF) / 65535.0f; };
    const Vector3 faceA{0, 0.0f, -0.035f}, faceB{0, 0.1f, -0.035f};   // the face, for the loose ones to lie over
    const float faceR = 0.08f;
    const Vector3 out_at_knot = Vector3Normalize({0, 0.62f, 0.78f});           // which way the knot faces
    const Vector3 knot = Vector3Add(skB, Vector3Scale(out_at_knot, skR + 0.026f));
    auto push_out = [](Vector3 p, Vector3 a, Vector3 b, float r) {   // p moved out of the capsule a-b of radius r
        const Vector3 ab = Vector3Subtract(b, a);
        const float t = std::clamp(Vector3DotProduct(Vector3Subtract(p, a), ab) / std::max(Vector3LengthSqr(ab), 1e-8f), 0.0f, 1.0f);
        const Vector3 q = Vector3Add(a, Vector3Scale(ab, t)), d = Vector3Subtract(p, q);
        const float l = Vector3Length(d);
        return l < r ? Vector3Add(q, Vector3Scale(d, r / std::max(l, 1e-5f))) : p;
    };
    int forelocks = 0, tied = 0, loose = 0;
    for (const auto& a : c.anchors_) {
        if (a.name.rfind("loc", 0) != 0) continue;
        const Vector3 n = Vector3Normalize(a.dir), p0 = a.pos;
        const Vector3 from = Vector3Normalize(Vector3Subtract(p0, axis_at(p0)));
        const bool forelock = forelocks < 2 && p0.z < -0.05f && std::fabs(p0.x) > 0.028f && std::fabs(p0.x) < 0.055f;
        const bool up = !forelock && from.y > (p0.z < 0 ? 0.3f : 0.12f);       // above the ears: into the knot
        forelocks += forelock;
        const float radius = 0.0052f + 0.002f * rnd();
        const float len = up ? 0.33f + 0.1f * rnd() : forelock ? 0.2f + 0.04f * rnd() : 0.235f + 0.07f * rnd();
        const float seg = len / float(locs.n - 1);
        std::vector<Vector3> path{Vector3Subtract(p0, Vector3Scale(n, 0.003f))};   // rooted in the scalp, no gap
        int pinned = 1;
        if (up) {
            // Over the skull to the knot, the ones from the brow lying on the ones rooted nearer it;
            // then out of the knot, each its own way, and down.
            const float ang = std::acos(std::clamp(Vector3DotProduct(from, out_at_knot), -1.0f, 1.0f));
            const float spin = 2.39996f * float(tied), ring = 0.0165f * std::sqrt((float(tied % 48) + 0.5f) / 48.0f);
            const Vector3 across{1, 0, 0}, along = Vector3CrossProduct(out_at_knot, across);
            const Vector3 through = Vector3Add(knot, Vector3Add(Vector3Scale(across, ring * std::cos(spin)), Vector3Scale(along, ring * std::sin(spin))));
            const float lie = skR + radius + 0.002f + 0.011f * std::clamp(ang / 2.0f, 0.0f, 1.0f) + 0.003f * rnd();
            std::vector<Vector3> fine;
            for (int i = 0; i <= 24; ++i) {
                const float t = float(i) / 24.0f, s = std::max(std::sin(ang), 1e-3f);
                const Vector3 dir = Vector3Normalize(Vector3Add(Vector3Scale(from, std::sin((1 - t) * ang) / s), Vector3Scale(out_at_knot, std::sin(t * ang) / s)));
                const Vector3 base = Vector3Lerp(axis_at(p0), skB, t);
                const float rise = std::min(1.0f, t / 0.12f), in = t * t * t;
                Vector3 q = Vector3Add(base, Vector3Scale(dir, Lerp(skR - 0.002f, lie, rise) + 0.004f * std::sin(t * PI)));
                fine.push_back(Vector3Lerp(q, through, in));
            }
            const float a2 = spin + 0.6f * rnd(), fan = 0.5f + 0.6f * rnd();
            Vector3 dir = Vector3Normalize(Vector3Add(out_at_knot, Vector3Add(Vector3Scale(across, fan * std::cos(a2)), Vector3Scale(along, fan * std::sin(a2)))));
            float before = 0;
            for (size_t i = 1; i < fine.size(); ++i) before += Vector3Distance(fine[i], fine[i - 1]);
            for (int i = 0; i < 60; ++i) {   // spilling: outward, then falling
                dir = Vector3Normalize(Vector3Add(dir, Vector3{0, -0.24f, 0}));
                dir.y = std::min(dir.y, 0.3f);
                Vector3 q = Vector3Add(fine.back(), Vector3Scale(dir, 0.008f));
                q = push_out(q, skA, skB, lie + 0.004f);
                fine.push_back(q);
            }
            float run = 0, want = seg;
            for (size_t i = 1; i < fine.size() && int(path.size()) < locs.n; ++i) {   // even steps along it
                const float d = Vector3Distance(fine[i], fine[i - 1]);
                while (run + d >= want && int(path.size()) < locs.n) {
                    path.push_back(Vector3Lerp(fine[i - 1], fine[i], (want - run) / std::max(d, 1e-6f)));
                    if (want <= before + 0.004f) pinned = int(path.size());
                    want += seg;
                }
                run += d;
            }
            while (int(path.size()) < locs.n) path.push_back(Vector3Add(path.back(), {0, -seg, 0}));
            ++tied;
        } else {
            const float side = p0.x < 0 ? -1.0f : 1.0f;
            Vector3 dir = Vector3Normalize(Vector3Add(Vector3Scale(n, 0.7f), forelock ? Vector3{0.75f * side, 0.1f, -0.35f} : Vector3{0, -0.35f, 0.15f}));
            for (int i = 1; i < locs.n; ++i) {
                const Vector3 fall = Vector3Normalize({from.x * 0.1f + (forelock ? 0.14f * side : 0.0f), -1.0f, forelock ? -0.06f : 0.05f + 0.06f * rnd()});
                dir = Vector3Normalize(Vector3Lerp(dir, fall, i == 1 ? 0.2f : 0.42f));
                Vector3 q = Vector3Add(path.back(), Vector3Scale(dir, seg));
                q = push_out(q, skA, skB, i < 2 ? skR : skR + radius + 0.003f + 0.006f * rnd());
                q = push_out(q, faceA, faceB, faceR + radius + 0.005f);
                path.push_back(q);
            }
            ++loose;
        }
        locs.anchor.push_back(path[0]);
        locs.rest.insert(locs.rest.end(), path.begin(), path.end());
        locs.seg.push_back(seg);
        locs.radius.push_back(radius);
        locs.pinned.push_back(pinned);
        locs.stiff.push_back(up ? 0.1f : forelock ? 0.2f : 0.13f);
        locs.cuff.push_back(forelock ? 0.125f : !up && loose % 6 == 2 ? 0.13f + 0.06f * rnd() : up && tied % 17 == 5 ? len - 0.05f : 0.0f);
        locs.shade.push_back(up ? 1.0f : 0.86f);   // under the ones that lie over it: in their shade
    }
    c.add_strands(std::move(locs));
    {   // the knot: a strip torn off something ochre, wound five times round and tied, its two ends hanging
        MeshData t;
        MeshBuilder b(t);
        const Color OCHRE{150, 104, 44, 255};
        const Vector3 across{1, 0, 0}, along = Vector3CrossProduct(out_at_knot, across);
        b.material(MAT_COTTON).color(OCHRE);
        const int N = 90;
        auto at = [&](int i) {
            const float w = float(i) / float(N) * 5.0f, a = w * 2.0f * PI, r = 0.0225f + 0.0012f * std::sin(w * 7.0f);
            const Vector3 q = Vector3Add(knot, Vector3Scale(out_at_knot, -0.007f + 0.0032f * w + 0.002f * std::sin(a + w)));
            return Vector3Add(q, Vector3Add(Vector3Scale(across, r * std::cos(a)), Vector3Scale(along, r * std::sin(a))));
        };
        for (int i = 0; i < N; ++i) b.tube(at(i), at(i + 1), 0.0034f, 0.0034f, 6);
        const Vector3 tie = Vector3Add(knot, Vector3Scale(along, -0.026f));
        b.ellipsoid(tie, {0.0085f, 0.007f, 0.0075f}, 10, 8);
        c.add_rigid(J_HEAD, R_HEAD, t);
        for (float x : {-0.006f, 0.007f})
            c.add_dangle(J_HEAD, R_HEAD, {tie.x + x, tie.y - 0.002f, tie.z + 0.004f}, {x * 40.0f, -1, 0.8f}, 5, x < 0 ? 0.02f : 0.027f,
                         Profile{{{0, 0.004f, 0.002f, 0}, {0.7f, 0.0075f, 0.0014f, 0}, {1, 0.0065f, 0.0012f, 0}}}, MAT_COTTON, OCHRE, 0.95f, 0.02f);
    }
    MeshData d;
    // The guns (cast_guns.cpp), each in two parts: the one that moves when it's worked (the M92FS's
    // slide, the 870's fore-end) and the rest.
    const Matrix pistol = Character::pistol_hold(), shotgun = Character::shotgun_hold();   // held as --fitgrips fitted them
    for (int k = 0; k < 2; ++k) {   // the M92FS (tag 1, shown while it's in hand), the Remington 870 (tag 2)
        const Matrix& hold = k ? shotgun : pistol;
        const char* name = k ? "shotgun" : "pistol";
        bool made = false;
        cast::GunParts gun = gear::dressed(k ? cast::r870(hold) : cast::m92fs(hold), name, hold, made);
        const gear::Maps maps = made ? gear::maps(name) : gear::Maps{};
        const Matrix lay = made ? hold : MatrixIdentity();
        c.add_rigid(J_WRI_R, R_FARM_R, gun.fixed, k + 1, 0, {}, maps, lay);
        c.add_rigid(J_WRI_R, R_FARM_R, gun.moving, k + 1, k + 1, gun.travel, maps, lay);
        c.add_rigid(J_WRI_R, R_FARM_R, gun.load, k + 1, 3, {}, maps, lay);   // its magazine; a shell for it, while he loads one
    }
    // The torch on his harness is part of the sculpted body; here only its lens, which lights up.
    if (const auto* a = c.anchor("lens")) {
        d = {};
        MeshBuilder(d).material(MAT_LAMP).color(Color{255, 238, 204, 255}).ellipsoid(a->pos, {0.0155f, 0.0155f, 0.002f}, 14, 6);
        c.add_rigid(a->joint, R_BODY, d);
        c.lamp_joint_ = a->joint;
        c.lamp_off_ = Vector3Add(a->pos, {0, 0, -0.006f});   // just in front of it
    }
    return c;
}

}  // namespace dw
