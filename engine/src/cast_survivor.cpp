// damned_waters/engine/src/cast_survivor.cpp
// Purpose: the survivor. His body, clothes, face and hair cap come from
// engine/assets/characters/survivor.dwc (built from MakeHuman's CC0 human by
// tools/characters); here we add what moves or is held: his locs and the cloth that ties
// them, the lens of the torch on his harness, and his guns (cast_guns.cpp).
#include <cmath>
#include <vector>

#include "cast_common.hpp"
#include "cast_guns.hpp"
#include "dw/loc_style.hpp"
#include "dw/room_spec.hpp"
#include "dw/strand_tube.hpp"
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
                    {J_HEAD, J_HEAD, {0, 0.0f, -0.035f}, {0, 0.1f, -0.035f}, 0.071f}};          // the face
    // The pack on his back: hair falls over it, not through it.
    c.colliders_.push_back({J_CHEST, J_CHEST, {-0.075f, 0.075f, 0.165f}, {0.075f, 0.075f, 0.165f}, 0.088f});
    c.colliders_.push_back({J_CHEST, J_CHEST, {-0.075f, -0.05f, 0.17f}, {0.075f, -0.05f, 0.17f}, 0.09f});
    // His locs, his signature: black, thick and long, and so many of them that no scalp shows. Where each
    // one lies is worked out in dw/loc_style.hpp; here they become ropes that swing.
    std::vector<locs::Root> roots;
    for (const auto& a : c.anchors_)
        if (a.name.rfind("loc", 0) == 0) roots.push_back({a.pos, a.dir});
    std::vector<locs::Capsule> body;   // what they hang over, as it stands round his head at rest
    for (const auto& k : c.colliders_)
        if (k.a != J_HEAD)
            body.push_back({Vector3Subtract(Vector3Add(k.oa, c.rest_[k.a]), c.rest_[J_HEAD]), Vector3Subtract(Vector3Add(k.ob, c.rest_[k.b]), c.rest_[J_HEAD]), k.r});
    const locs::Style style = locs::comb(roots, {skA, skB, skR}, body);
    c.rope_ = Character::shared_maps(repo_root() + "/engine/assets/detail/loc", true);
    Character::Strands hair;
    hair.joint = J_HEAD;
    hair.n = style.n;
    hair.sides = 8;
    hair.mat = MAT_LOCS;
    hair.sub = 2;           // a smooth curve through the points
    hair.aux_along = true;
    hair.lump = 0.06f;     // hand-rolled: not quite pipe
    hair.wave = 0.0011f;
    hair.root = 1.62f;      // full where it leaves the scalp: new growth spreading to the edges of its section
    hair.fluff = 1.24f;     // the margin the shader leaves to single hairs standing off the rope
    hair.taper = 0.1f;      // nearly as thick at the end as at the root: healthy
    hair.col = {43, 38, 36, 255};
    // (A mesh numbers its points in sixteen bits: as many locs to each as fit.)
    const size_t per = size_t(strand::rings(hair.n, hair.sub) * (hair.sides + 1) + 1), fit = 65000 / per;
    for (size_t from = 0; from < style.count(); from += fit) {
        Character::Strands part = hair;
        for (size_t i = from; i < std::min(style.count(), from + fit); ++i) {
            const auto first = style.rest.begin() + long(i) * style.n;
            part.anchor.push_back(*first);
            part.rest.insert(part.rest.end(), first, first + style.n);
            part.seg.push_back(style.seg[i]);
            part.radius.push_back(style.radius[i]);
            part.stiff.push_back(style.stiff[i]);
            part.pinned.push_back(style.pinned[i]);
            part.light.insert(part.light.end(), style.light.begin() + long(i) * style.n, style.light.begin() + long(i + 1) * style.n);
            part.cuff.push_back(style.layer[i] > 1 && i % 19 == 5 ? style.seg[i] * float(style.n - 1) - 0.045f : 0.0f);   // a few brass cuffs, low down
        }
        c.add_strands(std::move(part));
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
