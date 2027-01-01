// damned_waters/engine/src/character_drowned.cpp
// Purpose: how the Drowned move on their feet (the rules are dw/manner.hpp's; here they go onto the joints):
//  * shamble(): standing, coming on and reeling are one thing, not three poses: its own captured walk, its knees given, its back hanging, its
//    head lolling till it wants something, its arms dead weight till it is near enough to take hold of him;
//  * nerves(): the jerks that come by themselves, and where a round has thrown a joint;
//  * struck(): a round going in.
// ELI5: a marionette whose strings are half cut: the sticks say where it goes, the loose parts say when they get there.
#include <algorithm>
#include <cmath>

#include "dw/character.hpp"

namespace dw {
namespace {
float smooth(float rate, float dt) { return 1 - std::exp(-rate * dt); }
}  // namespace

void Character::set_manner(unsigned seed) {
    manner_ = manner::of(seed, gait_);
    dice_ = manner::Dice(seed + 77);
    fit_.wait = dice_.between(0.4f, 4.0f);
    loco_ = manner_.start, idle_ = dice_.roll(), sway_c_ = 40 * dice_.roll();
}

void Character::shamble(Pose pose, float speed, float dt, Vector3* T, float& bob) {
    const manner::Manner& m = manner_;
    const bool reels = pose == Pose::Stagger;
    reels_ += ((reels ? 1.0f : 0.0f) - reels_) * smooth(reels ? 14.0f : 4.0f, dt);
    still_w_ += (1 - std::clamp((speed - 0.04f) / 0.26f, 0.0f, 1.0f) * (reels ? 0.0f : 1.0f) - still_w_) * smooth(6.0f, dt);
    const float live = 1 - hush_, c = sway_c_ += dt * m.slow * (0.06f + 0.94f * live), want = manner::ease(hunger_);      // (gone still, it hardly so much as sways)

    // Its legs, hips and back: a real person's wreck of a walk, its own one.
    const float scale = pelvis_h_ / mocap::DRAG.hip_height;
    const mocap::Pace p = manner::pace(m, speed, scale);
    if (!reels) loco_ += dt * speed / std::max(p.stride, 0.2f), loco_ -= std::floor(loco_);
    idle_ += dt * 0.5f * live / mocap::IDLE.time, idle_ -= std::floor(idle_);
    mocap::Frame f = mocap::at(p, loco_, still_w_, idle_);
    if (m.mirror) f = manner::mirrored(f);
    static constexpr int JM[mocap::NJ] = {J_PELVIS, J_SPINE, J_CHEST, J_NECK, J_HEAD, J_HIP_L, J_KNE_L, J_ANK_L, J_HIP_R, J_KNE_R, J_ANK_R};
    for (int k = 0; k < mocap::NJ; ++k)
        if (k != mocap::NECK && k != mocap::HEAD) T[JM[k]] = f.ang[k];
    bob = f.off.y * scale - pelvis_h_;
    sway_t_ = {f.off.x * scale, f.off.z * scale};
    phase_ = loco_ * 2 * PI;
    mocap_feet_ = true;
    // Its knees have given, more as it gets ready to go for him; a round in a leg takes that one from under it.
    const float gl = std::clamp(gives_.x.x, 0.0f, 0.75f), gr = std::clamp(gives_.x.y, 0.0f, 0.75f), sunk = m.sunk + 0.10f * want + 0.16f * reels_;
    for (int side = 0; side < 2; ++side) {
        const float fold = sunk + (side ? gr : gl);
        T[side ? J_HIP_R : J_HIP_L].x += fold, T[side ? J_KNE_R : J_KNE_L].x -= 2 * fold, T[side ? J_ANK_R : J_ANK_L].x += fold;
    }
    bob -= 0.87f * (1 - std::cos(sunk + 0.5f * (gl + gr)));
    T[J_PELVIS].z += 0.35f * (gl - gr) + 0.030f * std::sin(c * 0.83f);
    sway_t_.x += 0.018f * std::sin(c * 0.83f) * (0.4f + 0.6f * still_w_);

    // Its back hangs from its hips, over to its own side; it sways as weed does.
    const float stands = still_w_, heave = std::sin(6.2831853f * loco_) * m.uneven * (1 - stands);
    T[J_SPINE] = Vector3Add(T[J_SPINE], {-(m.hunch + 0.24f * stands + 0.08f * want) + 0.030f * std::sin(c * 0.61f) - 0.16f * heave + 0.10f * reels_, 0.6f * m.twist + 0.05f * std::sin(c * 0.47f), m.list + 0.050f * std::sin(c * 0.83f - 0.7f)});
    T[J_CHEST] = Vector3Add(T[J_CHEST], {-0.10f * stands - 0.5f * m.hunch - 0.022f * std::sin(c * 1.15f) - 0.08f * heave + 0.08f * reels_, 0.4f * m.twist, 0.4f * m.list});
    const Vector3 back = Vector3Add(T[J_PELVIS], Vector3Add(T[J_SPINE], T[J_CHEST]));

    // The head: a weight on the end of a string. Wanting him it comes up, out ahead of the rest, and stays on him, still crooked.
    prey_yaw_ += (std::clamp(prey.yaw, -1.2f, 1.2f) - prey_yaw_) * smooth(hush_ > 0.3f ? 2.2f : 5.0f, dt);
    const float nod = 0.07f * std::sin(c * 0.97f + 1) + 0.10f * heave, loll = 0.08f * std::sin(c * 0.71f);
    const Vector3 limp{-0.35f * m.head_down - 0.4f * bow_ + 0.4f * nod, 0.10f * m.twist, 0.40f * (m.head_side + loll)}, limp2{-0.65f * m.head_down - 0.5f * bow_ + 0.6f * nod, 0.25f * m.head_side, 0.60f * (m.head_side + loll)};
    const float up = -0.90f * back.x, round = std::clamp(prey_yaw_ - 0.8f * back.y, -1.1f, 1.1f);
    const Vector3 keen{0.30f * up - 0.16f, 0.40f * round, 0.20f * m.head_side - 0.4f * back.z}, keen2{0.70f * up + 0.10f + 0.4f * nod, 0.60f * round, 0.50f * m.head_side + 0.5f * loll - 0.3f * back.z};
    T[J_NECK] = Vector3Lerp(limp, keen, want), T[J_HEAD] = Vector3Lerp(limp2, keen2, want);
    T[J_JAW] = {-(0.55f + 0.40f * want + 0.30f * reels_) + 0.10f * std::sin(c * 1.15f), 0.18f, 0.09f};

    // Its arms hang, and are dragged along. Near enough, they come up: the better one first, neither of them high.
    for (int side = 0; side < 2; ++side) {
        const float s = side ? 1.0f : -1.0f, near = manner::ease((hunger_ - 0.55f) / 0.40f) * m.lifts[side] * (1 - reels_);
        up_[side] += (near - up_[side]) * smooth(m.lifts[side] > m.lifts[1 - side] ? 3.2f : 1.7f, dt);
        const float u = up_[side], hungry = 0.5f + 0.5f * std::sin(c * 1.9f + 1.3f * s);
        const Vector3 down{-0.92f * back.x + hang_[side].a.x, 0, -0.92f * back.z + 0.07f * s + hang_[side].a.y};
        const Vector3 out{0.95f - 0.8f * back.x + 0.10f * std::sin(c * 1.3f + s), 0, -0.10f * s - 0.3f * back.z};
        T[side ? J_SHO_R : J_SHO_L] = Vector3Lerp(down, out, u);
        T[side ? J_ELB_R : J_ELB_L] = {Lerp(m.bend[side] + 0.5f * std::max(0.0f, hang_[side].a.x), 0.38f + 0.16f * hungry, u), 0, 0};
        T[side ? J_WRI_R : J_WRI_L] = {0, 0, 0};
    }
}

void Character::nerves(Pose pose, float dt) {
    const bool dead = pose == Pose::Dead, held = pose == Pose::Grapple;
    hunger_ += ((dead ? 0.0f : prey.hunger) - hunger_) * smooth(prey.hunger > hunger_ ? 3.0f : 1.1f, dt);
    hush_ += ((prey.still && !dead ? 1.0f : 0.0f) - hush_) * smooth(prey.still ? 12.0f : 5.0f, dt);
    if (!dead && !held && hush_ < 0.5f && fit_.step(dt, hunger_, dice_)) {
        const float s = dice_.roll() < 0.5f ? -1.0f : 1.0f, k = dice_.between(0.6f, 1.15f), r = dice_.roll();
        if (r < 0.50f) loose_[J_HEAD].kick({2.5f * k * (dice_.roll() - 0.4f), 5.0f * k * s, 7.5f * k * s}), loose_[J_NECK].kick({0, 0, 2.5f * k * s});
        else if (r < 0.70f) loose_[J_NECK].kick({5.0f * k, 2.5f * k * s, 4.0f * k * s}), loose_[J_CHEST].kick({1.2f * k, 2.0f * k * s, 0});
        else if (r < 0.90f) loose_[s < 0 ? J_SHO_L : J_SHO_R].kick({5.5f * k, 0, 3.0f * k * s}), loose_[s < 0 ? J_ELB_L : J_ELB_R].kick({6.0f * k, 0, 0}), loose_[J_CHEST].kick({0, -1.2f * k * s, 0});
        else gives_.kick(s < 0 ? Vector3{3.0f * k, 0, 0} : Vector3{0, 3.0f * k, 0}), loose_[J_SPINE].kick({-1.6f * k, 0, 1.2f * k * s});
        loose_[J_JAW].kick({-3.0f * k, 0, 0});
    }
    struct Give { int joint; float hz, damping, most; };
    static constexpr Give GIVE[] = {{J_PELVIS, 1.7f, 0.50f, 0.30f}, {J_SPINE, 1.5f, 0.50f, 0.50f}, {J_CHEST, 1.8f, 0.42f, 0.50f}, {J_NECK, 2.1f, 0.36f, 0.55f}, {J_HEAD, 2.5f, 0.28f, 0.75f},
                                    {J_JAW, 3.0f, 0.30f, 0.50f}, {J_SHO_L, 1.4f, 0.32f, 1.10f}, {J_SHO_R, 1.4f, 0.32f, 1.10f}, {J_ELB_L, 1.9f, 0.40f, 0.90f}, {J_ELB_R, 1.9f, 0.40f, 0.90f}};
    for (const Give& g : GIVE) {
        loose_[g.joint].step(dt, g.hz, held ? 0.9f : g.damping);
        const auto cap = [&](float x) { return g.most * std::tanh(x / g.most); };
        const Vector3 x = loose_[g.joint].x;
        twitch_[g.joint] = {cap(x.x), cap(x.y), cap(x.z)};
    }
    gives_.step(dt, 1.1f, 0.55f);
    const float fx = -std::sin(yaw_), fz = -std::cos(yaw_);
    for (int side = 0; side < 2; ++side) hang_[side].step(joint(side ? J_SHO_R : J_SHO_L), fx, fz, dt);
}

void Character::struck(int region, Vector3 way, float force) {
    const float l = std::max(std::hypot(way.x, way.z), 1e-3f), x = way.x / l, z = way.z / l, fx = -std::sin(yaw_), fz = -std::cos(yaw_);
    const manner::Hit h = manner::struck(region, -(x * fx + z * fz), x * -fz + z * fx, force);
    loose_[J_PELVIS].kick(h.pelvis), loose_[J_SPINE].kick(h.spine), loose_[J_CHEST].kick(h.chest), loose_[J_NECK].kick(h.neck), loose_[J_HEAD].kick(h.head), loose_[J_JAW].kick(h.jaw);
    loose_[J_SHO_L].kick(h.sho[0]), loose_[J_SHO_R].kick(h.sho[1]), loose_[J_ELB_L].kick({h.elbow[0], 0, 0}), loose_[J_ELB_R].kick({h.elbow[1], 0, 0});
    gives_.kick({h.knee[0], h.knee[1], 0});
}

}  // namespace dw
