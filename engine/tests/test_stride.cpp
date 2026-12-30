// damned_waters/engine/tests/test_stride.cpp
// Purpose: the upper half of his stride (dw/stride.hpp): his shoulders go against his hips, his face stays ahead, a gun swings with him and
// is never let go, empty arms swing with the other side's leg, he breathes standing, and it all closes into a loop.
#include <gtest/gtest.h>

#include "dw/controls.hpp"
#include "dw/stride.hpp"

using namespace dw;
using namespace dw::stride;
namespace {
const stride::Gait RUNS = stride::Gait::at(RUN_SPEED, SNEAK_SPEED, WALK_SPEED, RUN_SPEED), WALKS = stride::Gait::at(WALK_SPEED, SNEAK_SPEED, WALK_SPEED, RUN_SPEED);
float turned(const Upper& u) { return u.spine.y + u.chest.y; }
}  // namespace

TEST(Stride, GaitsAddUp) {
    for (float v = 0; v < 4.2f; v += 0.1f) {
        const stride::Gait g = stride::Gait::at(v, SNEAK_SPEED, WALK_SPEED, RUN_SPEED);
        EXPECT_NEAR(g.sneak + g.walk + g.run, std::min(v / SNEAK_SPEED, 1.0f), 1e-4f);
    }
    EXPECT_FLOAT_EQ(RUNS.run, 1);
    EXPECT_FLOAT_EQ(WALKS.walk, 1);
}

TEST(Stride, HisShouldersGoAgainstHisHips) {
    const Upper left = upper(LEFT_FORE, RUNS, 0, 0, 0), right = upper(LEFT_FORE + 0.5f, RUNS, 0, 0, 0);
    EXPECT_GT(turned(left), 0.18f);                                        // the left leg ahead: the right shoulder is
    EXPECT_LT(turned(right), -0.18f);
    EXPECT_GT(turned(left), 1.8f * turned(upper(LEFT_FORE, WALKS, 0, 0, 0)));
}

TEST(Stride, HisFaceStaysAhead) {
    for (float p = 0; p < 1; p += 0.02f) {
        const Upper u = upper(p, RUNS, 0.3f, 1, 0);
        EXPECT_LT(std::fabs(turned(u) + u.neck.y + u.head.y), 0.05f) << p;
        EXPECT_LT(std::fabs(u.spine.z + u.chest.z + u.neck.z + u.head.z), 0.02f) << p;
    }
}

TEST(Stride, TheGunSwingsWithHim) {
    float lo = 1, hi = -1, drop = 0;
    for (float p = 0; p < 1; p += 0.01f) {
        const Upper u = upper(p, RUNS, 0, 0, 0);
        lo = std::min(lo, u.gun_shift.x), hi = std::max(hi, u.gun_shift.x), drop = std::min(drop, u.gun_shift.y);
        EXPECT_LT(std::hypot(u.gun_shift.x, u.gun_shift.y, u.gun_shift.z), 0.07f);                      // (his hands stay on it, so it stays where they reach)
    }
    EXPECT_GT(hi - lo, 0.08f);
    EXPECT_LT(drop, -0.015f);
    EXPECT_LT(std::fabs(upper(LEFT_FORE, RUNS, 0, 0, 1).gun_shift.x), 0.35f * std::fabs(upper(LEFT_FORE, RUNS, 0, 0, 0).gun_shift.x));   // aiming, he holds it still
}

TEST(Stride, EmptyArmsSwingWithTheOtherLeg) {
    const Arm r = free_arm(LEFT_FORE + 0.02f, RUNS, true, 0, 0), l = free_arm(LEFT_FORE + 0.02f, RUNS, false, 0, 0);
    EXPECT_GT(r.sho.x, 0.2f);
    EXPECT_LT(l.sho.x, -0.6f);
    for (float p = 0; p < 1; p += 0.05f) {
        const Arm a = free_arm(p, RUNS, true, 0, 0), b = free_arm(p + 0.5f, RUNS, false, 0, 0);
        EXPECT_NEAR(a.sho.x, b.sho.x, 1e-4f);
        EXPECT_NEAR(a.sho.z, -b.sho.z, 1e-4f);
        EXPECT_GT(a.elb.x, 1.3f);                                          // running, elbows bent
        EXPECT_LT(free_arm(p, WALKS, true, 0, 0).elb.x, 0.8f);
    }
}

TEST(Stride, HeBreathesHarderSpent) {
    auto heave = [](float spent) { return upper(0, {}, 0.42f, spent, 0).lift_r.y - upper(0, {}, 0.95f, spent, 0).lift_r.y; };
    EXPECT_GT(heave(0), 0.001f);
    EXPECT_GT(heave(1), 2 * heave(0));
    for (float t = 0; t < 2; t += 0.01f) { EXPECT_GE(breath(t), 0); EXPECT_LE(breath(t), 1); }
}

TEST(Stride, ItClosesIntoALoop) {
    const Upper a = upper(0, RUNS, 0, 0, 0), b = upper(1, RUNS, 0, 0, 0);
    EXPECT_NEAR(turned(a), turned(b), 1e-4f);
    EXPECT_NEAR(a.gun_shift.y, b.gun_shift.y, 1e-5f);
}

TEST(Stride, AGunLagsAndSettles) {
    Drag d;
    for (int i = 0; i < 12; ++i) d.step(1.0f / 60, {0, 0, -7});           // he sets off
    EXPECT_GT(d.at.z, 0.008f);                                             // it stays behind
    for (int i = 0; i < 90; ++i) d.step(1.0f / 60, {});
    EXPECT_NEAR(d.at.z, 0, 1e-3f);
    for (int i = 0; i < 90; ++i) { d.step(1.0f / 20, {90, 0, 90}); EXPECT_LE(std::fabs(d.at.x), 0.0551f); }
}
