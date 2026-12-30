// damned_waters/engine/src/character_carry.cpp
// Purpose: a tool (--fitcarry): how he carries a gun in both hands when he isn't aiming it. Told where the grip should be in front of
// his chest and which way the barrel points, it turns both arms onto the gun and shifts it, a little at a time, to where his wrists,
// elbows and coat are all content. Prints the angles for the pose table (character.cpp, targets()).
//
// ELI5: hand someone a heavy box and watch: nobody thinks about their elbows, they wriggle until it sits right. This is the wriggling.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <string>

#include "cast_guns.hpp"
#include "dw/character.hpp"
#include "dw/two_bone.hpp"
#include "grips.hpp"

namespace dw {
namespace {
Vector3 angles_of(const Matrix& m) {        // a joint's turn as the rig writes it (z, then x, then y); of the two ways, the smaller
    const Vector3 a{std::asin(std::clamp(-m.m9, -1.0f, 1.0f)), std::atan2(m.m8, m.m10), std::atan2(m.m1, m.m5)};
    auto wrap = [](float v) { return std::remainder(v, 2 * PI); };
    const Vector3 b{wrap(PI - a.x), wrap(a.y + PI), wrap(a.z + PI)};
    auto size = [](Vector3 v) { return std::fabs(v.x) + std::fabs(v.y) + std::fabs(v.z); };
    return size(b) < size(a) ? b : a;
}
Matrix turn_of(Vector3 a) { return MatrixMultiply(MatrixMultiply(MatrixRotateZ(a.z), MatrixRotateX(a.x)), MatrixRotateY(a.y)); }
float over(float x, float most) { return std::max(0.0f, x - most); }
}  // namespace

std::string Character::fit_carry(const CarryFit& goal) {
    set_weapon(goal.gun);
    limp = 0;
    reloading.on = false;
    pitch_ = pivot_ = lift_ = yaw_ = 0;
    pos_ = {};
    for (auto& t : twitch_) t = {};
    Vector3 T[J_COUNT]{};
    float bob = 0;
    targets(goal.pose, goal.speed, 0, 0, T, bob);
    bob_ = bob;
    T[J_SPINE].y = T[J_CHEST].y = 0;
    T[J_CHEST].y = goal.turned;
    press_ = goal.gun == 1 ? 0.0f : 0.045f;
    dt_ = 10;                                                         // (an elbow finds its place at once)
    const Grip& right = goal.gun == 1 ? grips::SHOTGUN_RIGHT : grips::PISTOL_RIGHT;
    const Grip& left = goal.gun == 1 ? grips::SHOTGUN_LEFT : grips::PISTOL_LEFT;
    // Points along the gun, as built: the grip's middle, then what mustn't go into him.
    const Vector3 mid = goal.gun == 1 ? cast::r870_at(-60, -45, 0) : cast::m92fs_at(20, -75);
    const Vector3 along[5] = {mid, goal.gun == 1 ? Vector3{0, 0.2323f, 0.0512f} : cast::m92fs_at(-10, 0), goal.gun == 1 ? cast::r870_at(-318, -75) : cast::m92fs_at(85, -50),
                              goal.gun == 1 ? cast::r870_at(200, -30, 0) : cast::m92fs_at(208, 0), goal.gun == 1 ? cast::r870_at(420, -30, 0) : cast::m92fs_at(208, -20)};
    constexpr int K = 6;                                              // the grip's place (3), the barrel's yaw and pitch, the gun's roll about it
    const float span[K] = {goal.give.x, goal.give.y, goal.give.z, goal.swing, goal.swing, goal.roll};
    struct Told { float wide[2]{}; Vector2 wrist[2]{}; float into = 0, reach = 0, bend[2]{}; Vector3 ang[6]{}; Vector3 at{}, bore{}; } told;
    auto eval = [&](const float* q) {
        for (int j = 0; j < J_COUNT; ++j) ang_[j] = T[j];
        ang_[J_SHO_R] = {0.4f, 0.2f, -0.05f}, ang_[J_ELB_R] = {1.5f, 0, 0}, ang_[J_WRI_R] = {};
        ang_[J_SHO_L] = {0.4f, -0.2f, 0.05f}, ang_[J_ELB_L] = {1.5f, 0, 0}, ang_[J_WRI_L] = {};
        swivel_[0] = swivel_[1] = 0;
        fk();
        // The gun as asked: built pointing down -y with its top to -z; first level ahead of him, then rolled, tipped, turned and put there.
        const Matrix level = MatrixRotateX(PI / 2);
        const Matrix R = MatrixMultiply(MatrixMultiply(MatrixMultiply(level, MatrixRotateZ(goal.cant + q[5])), MatrixRotateX(goal.pitch + q[4])), MatrixRotateY(goal.yaw + q[3]));
        const Vector3 g = Vector3Transform(mid, R), at = Vector3Add(goal.at, {q[0], q[1], q[2]});
        const Matrix G = MatrixMultiply(MatrixMultiply(R, MatrixTranslate(at.x - g.x, at.y - g.y, at.z - g.z)), W_[J_CHEST]);
        const Vector3 wr = arm_to(true, MatrixMultiply(MatrixInvert(right.hold), G), 1, true);
        const Matrix lw = MatrixMultiply(MatrixInvert(left.hold), G);
        const Vector3 wl = arm_to(false, lw, 1, true);
        told.reach = Vector3Distance(joint(J_WRI_L), {lw.m12, lw.m13, lw.m14}) + Vector3Distance(Vector3Transform(mid, gun_frame()), Vector3Transform(mid, G));
        float cost = 6000.0f * told.reach * told.reach;
        told.into = -1;
        for (int s = 0; s < 2; ++s) {
            const Vector3 sh = joint(s ? J_SHO_R : J_SHO_L), el = joint(s ? J_ELB_R : J_ELB_L), w = joint(s ? J_WRI_R : J_WRI_L);
            swing_twist(QuaternionFromMatrix(turn_of(s ? wr : wl)), off_[s ? J_WRI_R : J_WRI_L], told.wrist[s].x, told.wrist[s].y);
            const float sw = over(told.wrist[s].x, 0.52f), tw = over(std::fabs(told.wrist[s].y), 0.9f);
            told.bend[s] = elbow_bend(sh, el, w);
            const float open = over(goal.bent - told.bend[s], 0) + over(told.bend[s], 2.1f);
            cost += 14.0f * (sw * sw + tw * tw) + 0.6f * (told.wrist[s].x * told.wrist[s].x) + (goal.gun == 1 && s ? 0.15f : 0.8f) * elbow_not_down(sh, el, w) + 14.0f * open * open;      // (a long gun across him: the right elbow out)
            const Vector3 seen = Vector3Transform(el, MatrixInvert(W_[J_CHEST]));      // his elbow, from his chest
            const float wide = goal.gun == 1 ? 0.0f : over((s ? seen.x : -seen.x) - (std::fabs(off_[J_SHO_R].x) + 0.02f), 0);      // (a pistol's: no wider than his shoulders)
            cost += 9000.0f * wide * wide + 60.0f * wide;
            told.wide[s] = (s ? seen.x : -seen.x);
            for (float k : {0.65f, 0.85f, 1.0f}) told.into = std::max(told.into, torso_in(Vector3Lerp(sh, el, k), 0.055f + 0.025f * k) - press_);
            for (float k : {0.3f, 0.6f, 1.0f}) told.into = std::max(told.into, torso_in(Vector3Lerp(el, w, k), 0.05f) - press_);
        }
        for (const Vector3& p : along) told.into = std::max(told.into, torso_in(Vector3Transform(p, G), goal.gun == 1 ? 0.045f : 0.025f));
        const float in = over(told.into, 0);
        cost += 30000.0f * in * in + 300.0f * in;
        for (int k = 0; k < K; ++k) cost += 0.25f * (q[k] / span[k]) * (q[k] / span[k]);
        const int js[6] = {J_SHO_R, J_ELB_R, J_WRI_R, J_SHO_L, J_ELB_L, J_WRI_L};
        for (int i = 0; i < 6; ++i) {
            const Matrix own = MatrixMultiply(W_[js[i]], MatrixInvert(W_[i % 3 == 0 ? int(J_CHEST) : js[i - 1]]));
            Matrix r = own;
            r.m12 = r.m13 = r.m14 = 0;
            told.ang[i] = angles_of(r);
        }
        told.at = at;
        told.bore = Vector3Normalize(Vector3Subtract(Vector3Transform({0, -1, 0}, R), Vector3{0, 0, 0}));
        return cost;
    };
    unsigned rng = 0x51ED270Bu;
    auto rnd = [&rng]() { rng ^= rng << 13; rng ^= rng >> 17; rng ^= rng << 5; return float(rng & 0xFFFFFF) / 16777215.0f; };
    float best[K]{}, least = eval(best);
    for (int start = 0; start < 6; ++start) {
        float q[K]{};
        if (start) for (int k = 0; k < K; ++k) q[k] = span[k] * (2 * rnd() - 1);
        float now = eval(q);
        for (int it = 0; it < 1500; ++it) {
            const float step = 0.6f * std::pow(0.03f, float(it) / 1500);
            float t[K];
            for (int k = 0; k < K; ++k) t[k] = std::clamp(q[k] + (rnd() < 0.5f ? span[k] * step * (2 * rnd() - 1) : 0), -span[k], span[k]);
            const float c = eval(t);
            if (c < now) { now = c; std::copy(t, t + K, q); }
        }
        if (now < least) { least = now; std::copy(q, q + K, best); }
    }
    eval(best);
    dt_ = 1.0f / 60;
    const float deg = RAD2DEG;
    char b[1100];
    std::snprintf(b, sizeof b,
                  "cost %.2f: grip at {%.3f, %.3f, %.3f}, barrel {%.2f, %.2f, %.2f}, %.0f mm into him, hands %.1f mm off\n"
                  "  wrists L / R: swing %.0f / %.0f, twist %.0f / %.0f deg; elbows %.0f / %.0f deg, %.2f / %.2f m out\n"
                  "            T[J_SHO_R] = {%.3ff, %.3ff, %.3ff}, T[J_ELB_R] = {%.3ff, 0, 0}, T[J_WRI_R] = {%.3ff, %.3ff, %.3ff};\n"
                  "            T[J_SHO_L] = {%.3ff, %.3ff, %.3ff}, T[J_ELB_L] = {%.3ff, 0, 0}, T[J_WRI_L] = {%.3ff, %.3ff, %.3ff};",
                  least, told.at.x, told.at.y, told.at.z, told.bore.x, told.bore.y, told.bore.z, over(told.into, 0) * 1000, told.reach * 1000,
                  told.wrist[0].x * deg, told.wrist[1].x * deg, told.wrist[0].y * deg, told.wrist[1].y * deg, told.bend[0] * deg, told.bend[1] * deg, told.wide[0], told.wide[1],
                  told.ang[0].x, told.ang[0].y, told.ang[0].z, told.ang[1].x, told.ang[2].x, told.ang[2].y, told.ang[2].z,
                  told.ang[3].x, told.ang[3].y, told.ang[3].z, told.ang[4].x, told.ang[5].x, told.ang[5].y, told.ang[5].z);
    return b;
}

}  // namespace dw
