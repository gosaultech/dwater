// damned_waters/engine/tests/test_way.cpp
// Purpose: the way round things (dw/way.hpp).
#include <gtest/gtest.h>

#include "dw/way.hpp"

using namespace dw;

namespace {
// Follow it from (x, z) in steps of 10 cm; how far he had to walk, or -1 if he never got there.
float walk(const Way& w, float x, float z, float tx, float tz, const std::vector<Obb2>& solid = {}) {
    float gone = 0;
    while (std::hypot(tx - x, tz - z) > 0.4f) {
        float nx, nz;
        if (!w.next(x, z, nx, nz) || gone > 200) return -1;
        const float d = std::max(std::hypot(nx - x, nz - z), 1e-4f), go = std::min(d, 0.1f);
        x += (nx - x) / d * go;
        z += (nz - z) / d * go;
        gone += 0.1f;
        for (const Obb2& b : solid) {
            float px = x, pz = z;
            if (resolve_circle_obb(px, pz, 0.2f, b)) return -1;   // (through something; a shaved corner, the walls push him off)
        }
    }
    return gone;
}
}  // namespace

TEST(Way, StraightAcrossAnEmptyFloor) {
    Way w;
    w.lay({{0, 0, 10, 10}}, {}, 0.3f);
    ASSERT_TRUE(w.from(9, 9));
    EXPECT_NEAR(walk(w, 1, 1, 9, 9), std::hypot(8, 8), 2.0f);
}

TEST(Way, RoundABus) {
    Way w;
    const std::vector<Obb2> bus{{5, 4, 0.5f, 4.0f, 0}};
    w.lay({{0, 0, 10, 10}}, bus, 0.3f);   // only its south end is open
    ASSERT_TRUE(w.from(9, 1));
    EXPECT_FALSE(w.clear(1, 1, 9, 1));
    EXPECT_GT(walk(w, 1, 1, 9, 1, bus), 16.0f);
}

TEST(Way, NoWayIsSaidSo) {
    Way w;
    w.lay({{0, 0, 10, 10}}, {{5, 5, 0.5f, 6.0f, 0}}, 0.3f);
    ASSERT_TRUE(w.from(9, 1));
    float x, z;
    EXPECT_FALSE(w.next(1, 1, x, z));
    EXPECT_EQ(w.steps(1, 1), Way::FAR);
    EXPECT_LT(w.steps(9, 8), Way::FAR);
}

TEST(Way, ThroughADoorwayIntoTheNextRoom) {
    Way w;   // two rooms 10 cm apart, a wall with a 90 cm hole between them
    w.lay({{0, 0, 5, 5}, {5.1f, 0, 10, 5}}, {{5.05f, 1.0f, 0.05f, 1.0f, 0}, {5.05f, 3.95f, 0.05f, 1.05f, 0}}, 0.28f);
    ASSERT_TRUE(w.from(9, 4));
    EXPECT_GT(walk(w, 1, 4, 9, 4), 8.0f);
}

TEST(Way, OnlyAsFarAsAsked) {
    Way w;
    w.lay({{0, 0, 40, 4}}, {}, 0.3f);
    ASSERT_TRUE(w.from(1, 2, 10));
    EXPECT_LT(w.steps(8, 2), Way::FAR);
    EXPECT_EQ(w.steps(30, 2), Way::FAR);
    ASSERT_TRUE(w.from(39, 2, 10));   // (and the last answer is forgotten)
    EXPECT_EQ(w.steps(8, 2), Way::FAR);
}

TEST(Way, PressedAgainstAWallHeIsStillOnTheFloor) {
    Way w;
    w.lay({{0, 0, 10, 10}}, {{5, 5, 1, 1, 0}}, 0.3f);
    ASSERT_TRUE(w.from(3.9f, 5));
    EXPECT_LT(w.steps(1, 5), Way::FAR);
    float x = 4.1f, z = 5;   // (what falls there is put where he can reach it)
    EXPECT_TRUE(w.stand(x, z));
    EXPECT_TRUE(w.open(x, z));
    x = 2, z = 2;
    EXPECT_TRUE(w.stand(x, z));
    EXPECT_EQ(x, 2);
}

// ── Stuck behind something ─────────────────────────────────────────────────────
TEST(Wedge, LeavesAWalkerBe) {
    Wedge w;
    float x = 0;
    for (int f = 0; f < 600; ++f) {
        const float v = 0.85f * (1 + 0.9f * std::sin(float(f) * 0.15f)) / 60;      // (in heaves, as they go)
        ASSERT_EQ(w.turn(1 / 60.0f, x, 0, v), 0.0f) << f;
        x += v;
    }
}

TEST(Wedge, LeavesSomebodyStandingBe) {
    Wedge w;
    for (int f = 0; f < 600; ++f) ASSERT_EQ(w.turn(1 / 60.0f, 3, 4, 0), 0.0f);
}

TEST(Wedge, TriesOneSideThenTheOtherThenBack) {
    Wedge w;
    std::vector<float> tried;
    float was = 0;
    for (int f = 0; f < 60 * 7; ++f) {
        const float by = w.turn(1 / 60.0f, 1, 1, 0.85f / 60);
        if (by != 0 && was == 0) tried.push_back(by);
        was = by;
    }
    ASSERT_GE(tried.size(), 3u);
    EXPECT_GT(tried[0], 1.0f);
    EXPECT_LT(tried[1], -1.0f);
    EXPECT_GT(std::fabs(tried[2]), 3.0f);
}
