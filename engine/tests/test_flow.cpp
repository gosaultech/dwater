// damned_waters/engine/tests/test_flow.cpp
// Purpose: one movement running on into the next (dw/flow.hpp): what moves smoothly is followed exactly, a jump is taken up without a
// jerk and let out without overshooting, a foot stops where it lands, and the clock is as even as the screen.
#include <gtest/gtest.h>

#include "dw/flow.hpp"

using namespace dw::flow;
namespace {
constexpr float DT = 1.0f / 60;
Quaternion about_x(float a) { return QuaternionFromAxisAngle({1, 0, 0}, a); }
float angle(Quaternion q) { return to_vec(q).x; }
}  // namespace

TEST(Flow, FollowsASmoothMovementExactly) {
    Place p;
    Turn t;
    for (int i = 0; i < 200; ++i) {
        const float s = float(i) * DT, x = 0.3f * std::sin(9 * s);
        EXPECT_NEAR(p.step({x, 0, 0}, DT, 0.09f).x, x, 1e-5f);
        EXPECT_NEAR(angle(t.step(about_x(2 * x), DT, 0.09f)), 2 * x, 1e-3f);
    }
}

TEST(Flow, AJumpIsTakenUpWithoutAJerk) {
    Place p;
    Turn t;
    float was = 0, speed = 0, turned = 0;
    for (int i = 0; i < 60; ++i) was = p.step({1.5f * float(i) * DT, 0, 0}, DT, 0.09f).x, turned = angle(t.step(about_x(0), DT, 0.09f));
    speed = 1.5f;
    for (int i = 0; i < 60; ++i) {                     // and then he's asked to be still, a metre back
        const float x = p.step({0.475f, 0, 0}, DT, 0.09f).x, v = (x - was) / DT;
        EXPECT_LT(std::fabs(v - speed), 5.0f) << i;     // (a cut would be 60 m/s at once)
        was = x, speed = v;
        const float a = angle(t.step(about_x(1), DT, 0.09f));
        EXPECT_LT(a - turned, 0.12f) << i;
        EXPECT_GE(a, turned - 1e-3f);
        turned = a;
    }
    EXPECT_NEAR(was, 0.475f, 2e-3f);
    EXPECT_NEAR(turned, 1, 2e-3f);
}

TEST(Flow, ItLetsGoWithoutOvershooting) {
    Vector3 x{1, 0, 0}, v{};
    for (int i = 0; i < 100; ++i) { settle(x, v, 0.08f, DT); EXPECT_GE(x.x, 0); }
    EXPECT_LT(x.x, 1e-3f);
}

TEST(Flow, WhatLandsGoesWithTheGround) {
    Place p;
    for (int i = 0; i < 30; ++i) p.step({0, 0, -4 * float(i) * DT}, DT, 0.05f);
    const Vector3 ground{0, 0, 3.8f};                   // (the ground goes back under him)
    Vector3 at{0, 0, -4 * 29 * DT};
    p.land(at, ground, 0.2f);
    float slid = 0;
    for (int i = 0; i < 20; ++i) {
        at.z += ground.z * DT;
        slid = std::max(slid, std::fabs(p.step(at, DT, 0.02f).z - at.z));
    }
    EXPECT_LT(slid, 0.03f);
}

TEST(Flow, NoTimeNoMovement) {
    Place p;
    p.step({1, 0, 0}, DT, 0.05f);
    const float a = p.step({3, 0, 0}, 0, 0.05f).x;
    EXPECT_NEAR(a, 1, 1e-5f);
}

TEST(Flow, TheClockIsAsEvenAsTheScreen) {
    EXPECT_FLOAT_EQ(steady(0.0181f, 60), 1.0f / 60);
    EXPECT_FLOAT_EQ(steady(0.0325f, 60), 2.0f / 60);     // one missed
    EXPECT_FLOAT_EQ(steady(0.0066f, 144), 1.0f / 144);
    EXPECT_FLOAT_EQ(steady(0.0245f, 60), 0.0245f);       // neither: as it is
    EXPECT_FLOAT_EQ(steady(0, 60), 0);
}
