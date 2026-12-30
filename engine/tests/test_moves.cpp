// damned_waters/engine/tests/test_moves.cpp
// Purpose: the kick, the dodge and the blow (dw/moves.hpp): the leg is out when the kick lands, a foot on the ground stays there, a dodge
// goes the way it's asked and as far as it did, and nothing leaps from one moment to the next.
#include <gtest/gtest.h>

#include "dw/moves.hpp"

using namespace dw;
using namespace dw::moves;
namespace {
float way_off(const Body& a, const Body& b) {
    float m = 0;
    for (int c = 0; c < WIDE; ++c) m = std::max(m, std::fabs(reinterpret_cast<const float*>(&a)[c] - reinterpret_cast<const float*>(&b)[c]));
    return m;
}
}  // namespace

TEST(Moves, TheKickIsOutWhenItLands) {
    const Body b = kick(verbs::KICK_AT);
    EXPECT_LT(b.foot_r.z, -1.0f);
    EXPECT_GT(b.foot_r.y, 0.8f);
    EXPECT_GT(b.toe_r, 1.0f);                                             // the sole first
    EXPECT_LT(b.hips.z, -0.1f);                                           // his weight behind it
    EXPECT_LT(kick(0.10f).foot_r.z, 0.0f);
    EXPECT_GT(kick(0.10f).foot_r.z, -0.35f);                               // the knee up first, not a swinging leg
}

TEST(Moves, HeStandsOnTheOtherLeg) {
    for (float t = 0; t < 0.42f; t += 0.01f) {
        const Body b = kick(t);
        EXPECT_NEAR(b.foot_l.x, 0, 1e-4f);
        EXPECT_NEAR(b.foot_l.z, 0, 1e-4f);
        if (t > 0.08f && t < 0.33f) { EXPECT_LT(b.hips.x, -0.03f) << t; }  // over it
    }
    const Body end = kick(verbs::KICK_TIME);
    EXPECT_LT(end.foot_r.y, 0.01f);
    EXPECT_NEAR(kick_travel(verbs::KICK_TIME), KICK_STEP, 1e-4f);
}

TEST(Moves, NothingLeaps) {
    constexpr float DT = 1.0f / 60;
    for (float t = 0; t < 0.7f; t += DT) {
        EXPECT_LT(way_off(kick(t), kick(t + DT)), 0.62f) << t;             // (the foot goes 9 m/s at its fastest, the ankle turns as fast)
        EXPECT_LT(way_off(blow(t), blow(t + DT)), 0.25f) << t;
        for (const Vector2 way : {Vector2{1, 0}, Vector2{-1, 0}, Vector2{0, -1}, Vector2{0, 1}, Vector2{0.7071f, -0.7071f}})
            EXPECT_LT(way_off(dodge(t, way), dodge(t + DT, way)), 0.30f) << t;
    }
}

TEST(Moves, ADodgeGoesAsFarAsItDid) {
    EXPECT_NEAR(dodge_travel(verbs::DODGE_TIME), 0.868f, 1e-3f);
    EXPECT_NEAR(dodge_travel(0), 0, 1e-6f);
    EXPECT_LT(dodge_travel(1.0f / 60), 0.035f);                           // pushed, not thrown (it was 0.1)
    EXPECT_GT(dodge_travel(verbs::DODGE_IFRAMES), 0.80f);                 // away by the time he can be bitten
}

TEST(Moves, TheNearFootLeadsAndTheFarOnePushes) {
    for (float side : {-1.0f, 1.0f}) {
        const Vector2 way{side, 0};
        auto near = [&](float t) { const Body b = dodge(t, way); return side > 0 ? b.foot_r : b.foot_l; };
        auto far = [&](float t) { const Body b = dodge(t, way); return side > 0 ? b.foot_l : b.foot_r; };
        EXPECT_NEAR(far(0.10f).x, 0, 1e-3f);                               // still pushing
        EXPECT_GT(near(0.12f).x * side, 0.3f);                            // already reaching
        EXPECT_NEAR(near(0.22f).x, near(0.42f).x, 1e-3f);                  // down, it stays
        EXPECT_NEAR(near(0.25f).y, 0, 1e-3f);
        EXPECT_LT(dodge(0.12f, way).chest.z * side, 0);                    // his chest into it
        EXPECT_LT(dodge(0.29f, way).hips.y, -0.15f);                       // low where he lands
    }
}

TEST(Moves, LeftIsRightInAMirror) {
    for (float t = 0; t < 0.42f; t += 0.03f) {
        const Body r = dodge(t, {1, 0}), l = dodge(t, {-1, 0});
        EXPECT_NEAR(r.hips.x, -l.hips.x, 1e-5f);
        EXPECT_NEAR(r.foot_r.x, -l.foot_l.x, 1e-5f);
        EXPECT_NEAR(r.foot_l.y, l.foot_r.y, 1e-5f);
        EXPECT_NEAR(r.pelvis.z, -l.pelvis.z, 1e-5f);
        EXPECT_NEAR(r.sho_r.z, -l.sho_l.z, 1e-5f);
    }
}
