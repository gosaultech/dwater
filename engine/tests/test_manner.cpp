// damned_waters/engine/tests/test_manner.cpp
// Purpose: how the Drowned carry themselves (dw/manner.hpp): no two alike, as fast over a minute as they should be, arms that hang, and the
// part a round goes into goes with it.
#include <gtest/gtest.h>

#include "dw/manner.hpp"

using namespace dw;
using namespace dw::manner;
namespace { constexpr float DT = 1.0f / 60; }

TEST(Manner, NoTwoAlikeAndEachAlwaysTheSame) {
    for (unsigned a = 1; a < 30; ++a) {
        const Manner x = of(a, int(a % 3)), again = of(a, int(a % 3));
        EXPECT_EQ(x.start, again.start);
    EXPECT_EQ(x.hunch, again.hunch);
        EXPECT_GE(std::max(x.lifts[0], x.lifts[1]), 0.8f);      // (one arm at least is good for something)
        for (unsigned b = a + 1; b < 30; ++b) {
            const Manner y = of(b, int(b % 3));
            EXPECT_GT(std::fabs(x.start - y.start) + std::fabs(x.hunch - y.hunch) + std::fabs(x.head_side - y.head_side) + std::fabs(x.slow - y.slow), 0.02f);
        }
    }
}

TEST(Manner, GoingInHeavesGetsItAsFar) {
    for (unsigned s = 1; s < 8; ++s) {
        const Manner m = of(s, 0);
        float phase = 0, gone = 0, least = 9, most = 0;
        for (int f = 0; f < 60 * 120; ++f) {
            const float k = heave(m, phase);
            gone += k * DT, phase += 0.8f * k * DT, phase -= std::floor(phase);
            least = std::min(least, k), most = std::max(most, k);
        }
        EXPECT_NEAR(gone / 120, 1.0f, 0.02f);
        EXPECT_GT(most / least, 1.25f);
    }
}

TEST(Manner, InTheMirrorItIsTheOtherLeg) {
    const mocap::Frame f = mocap::sample(mocap::DRAG, 0.3f), m = mirrored(f), back = mirrored(m);
    EXPECT_EQ(m.ang[mocap::HIP_L].x, f.ang[mocap::HIP_R].x);
    EXPECT_EQ(m.ang[mocap::HIP_L].z, -f.ang[mocap::HIP_R].z);
    for (int k = 0; k < mocap::NJ; ++k) EXPECT_EQ(back.ang[k].y, f.ang[k].y);
}

TEST(Manner, TheRunnerRuns) {
    const Manner m = of(3, 0);
    EXPECT_EQ(pace(m, 2.3f, 1).b, &mocap::RUN);
    EXPECT_NE(pace(m, 0.85f, 1).b, &mocap::RUN);
}

TEST(Manner, ASpringIsTheSameAtAnyFrameRate) {
    Spring a, b;
    a.kick({5, 0, 0}), b.kick({5, 0, 0});
    for (int f = 0; f < 30; ++f) a.step(1.0f / 30, 2, 0.3f);
    for (int f = 0; f < 144; ++f) b.step(1.0f / 144, 2, 0.3f);
    EXPECT_NEAR(a.x.x, b.x.x, 0.02f);
    EXPECT_LT(std::fabs(a.x.x), 0.1f);
}

TEST(Manner, AnArmIsLeftBehindAndSwingsPast) {
    Hang h;
    Vector3 at{};
    float least = 0, most = 0;
    for (int f = 0; f < 60 * 8; ++f) {       // it stands, sets off along -z, and stops
        const float t = float(f) * DT, v = t > 1 && t < 3 ? 1.0f : 0.0f;
        at.z -= v * DT;
        h.step(at, 0, -1, DT);
        if (t < 2) least = std::min(least, h.a.x);
        if (t > 3) most = std::max(most, h.a.x);
    }
    EXPECT_LT(least, -0.15f);                // behind it as it goes
    EXPECT_GT(most, 0.15f);                  // ahead of it as it stops
    EXPECT_NEAR(h.a.x, 0, 0.05f);            // and then it hangs
    EXPECT_NEAR(h.a.y, 0, 0.01f);
}

TEST(Manner, ThePartThatIsHitGoesWithIt) {
    const Hit head = struck(R_HEAD, 1, 0, 1), chest = struck(R_BODY, 1, 0, 1), arm = struck(R_UARM_R, 1, 0, 1), leg = struck(R_THIGH_L, 1, 0, 1);
    EXPECT_GT(head.head.x, head.chest.x);
    EXPECT_GT(chest.chest.x, 0);
    EXPECT_LT(chest.head.x, 0);      // the chest goes, the head is left in front
    EXPECT_LT(arm.sho[1].x, 0);
    EXPECT_EQ(arm.sho[0].x, 0);       // that arm is flung back, the other isn't
    EXPECT_LT(arm.chest.y, 0);                                    // and turns it that way: its right
    EXPECT_GT(leg.knee[0], 3 * leg.knee[1]);
    EXPECT_LT(struck(R_HEAD, -1, 0, 1).head.x, 0);                // from behind: forward
}

TEST(Manner, FitsComeInHandfuls) {
    Fit f;
    Dice d(5);
    int jerks = 0, close = 0;
    float since = 9;
    for (int i = 0; i < 60 * 120; ++i) {
        since += DT;
        if (!f.step(DT, 0, d)) continue;
        ++jerks, close += since < 0.2f, since = 0;
    }
    EXPECT_GT(jerks, 30);
    EXPECT_LT(jerks, 160);
    EXPECT_GT(close, jerks / 3);
}
