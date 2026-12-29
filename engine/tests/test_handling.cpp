// damned_waters/engine/tests/test_handling.cpp
// Purpose: how he handles (dw/handling.hpp): he answers on the first frame, he has weight all the same (time to a run, room to
// stop, a run that bends round corners, a price for turning about), his body shows it, and none of it depends on the frame rate.
#include <gtest/gtest.h>

#include <cmath>

#include "dw/controls.hpp"
#include "dw/handling.hpp"

using namespace dw;
using namespace dw::handling;

namespace {
constexpr float DT = 1.0f / 60;
struct Man {
    Mover m;
    float yaw = 0, x = 0, z = 0, t = 0, path = 0;
    void go(const Ask& a, float dt = DT) {
        m.step(dt, a, yaw);
        x += m.v.x * dt, z += m.v.z * dt, t += dt, path += m.speed() * dt;
    }
    void run(const Ask& a, float seconds, float dt = DT) { for (float s = 0; s < seconds - 1e-4f; s += dt) go(a, dt); }
};
const V2 NORTH{0, -1}, SOUTH{0, 1}, EAST{1, 0};
}  // namespace

TEST(Handling, HeAnswersOnTheVeryNextFrame) {
    Man a;
    a.go({NORTH, RUN_SPEED});
    EXPECT_GT(a.m.speed(), 0.06f);            // he's moving
    Man b;
    b.go({EAST, WALK_SPEED});
    EXPECT_LT(b.yaw, -0.02f);                 // and turning (east is to his right: yaw goes down)
}

TEST(Handling, ItTakesHimAMomentToRunAndRoomToStop) {
    Man a;
    float to_walk = 0, to_run = 0;
    for (int i = 0; i < 90; ++i) {
        a.go({NORTH, RUN_SPEED});
        if (!to_walk && a.m.speed() >= 0.95f * WALK_SPEED) to_walk = a.t;
        if (!to_run && a.m.speed() >= 0.95f * RUN_SPEED) to_run = a.t;
    }
    EXPECT_GT(to_walk, 0.12f);
    EXPECT_LT(to_walk, 0.30f);
    EXPECT_GT(to_run, 0.35f);
    EXPECT_LT(to_run, 0.62f);
    const float z = a.z, t = a.t;
    while (a.m.speed() > 0.02f) a.go({NORTH, 0});
    EXPECT_GT(z - a.z, 0.35f);                // most of a stride
    EXPECT_LT(z - a.z, 0.75f);
    EXPECT_LT(a.t - t, 0.4f);
    Man w;
    w.run({NORTH, WALK_SPEED}, 1);
    const float wz = w.z;
    w.run({NORTH, 0}, 0.5f);
    EXPECT_LT(wz - w.z, 0.16f);               // a walk stops under him
}

TEST(Handling, ARunBendsRoundACornerAndAWalkTurnsOnTheSpot) {
    Man r;
    r.run({NORTH, RUN_SPEED}, 1);
    const float x0 = r.x, z0 = r.z;
    r.run({EAST, RUN_SPEED}, 1);
    EXPECT_NEAR(r.yaw, -kPi / 2, 0.05f);      // round in the end
    EXPECT_GT(z0 - r.z, 0.45f);               // but carried on north meanwhile
    EXPECT_LT(z0 - r.z, 1.5f);                // no further than a man would
    EXPECT_GT(r.x - x0, 1.5f);
    Man w;
    w.run({NORTH, SNEAK_SPEED}, 1);
    const float wz = w.z;
    w.run({EAST, SNEAK_SPEED}, 0.5f);
    EXPECT_LT(wz - w.z, 0.12f);
}

TEST(Handling, TurningAboutAtARunCostsAPlantAndNoMoreThanThat) {
    Man r;
    r.run({NORTH, RUN_SPEED}, 1);
    const float z = r.z, t = r.t;
    float slowest = 9, deepest = 0, back = 0;
    for (int i = 0; i < 90; ++i) {
        r.go({SOUTH, RUN_SPEED});
        slowest = std::min(slowest, r.m.speed());
        deepest = std::max(deepest, r.m.body.sink);
        if (!back && r.m.v.z > 1.5f) back = r.t - t;
    }
    EXPECT_LT(slowest, 1.4f);                 // he does stop for it
    EXPECT_GT(deepest, 0.03f);                // and goes down on the leg
    EXPECT_GT(back, 0.25f);
    EXPECT_LT(back, 0.62f);                   // and is off the other way within a breath
    EXPECT_NEAR(std::fabs(r.yaw), kPi, 0.05f);
    EXPECT_GT(r.z, z);
    Man w;                                     // from a walk there's no plant: he just turns
    w.run({NORTH, WALK_SPEED}, 1);
    w.run({SOUTH, WALK_SPEED}, 0.35f);
    EXPECT_LT(w.m.plant, 0);
    EXPECT_GT(w.m.v.z, 0.8f);
}

TEST(Handling, HisBodyShowsIt) {
    Man r;
    r.run({NORTH, RUN_SPEED}, 0.2f);
    EXPECT_GT(r.m.body.pitch, 0.03f);         // forward, driving off
    r.run({NORTH, RUN_SPEED}, 1.5f);
    EXPECT_NEAR(r.m.body.pitch, 0, 0.02f);    // upright again at an even run
    r.run({NORTH, 0}, 0.2f);
    EXPECT_LT(r.m.body.pitch, -0.04f);        // back on his heels
    r.run({NORTH, 0}, 1.5f);
    EXPECT_NEAR(r.m.body.pitch, 0, 0.02f);
    Man c;
    c.run({NORTH, RUN_SPEED}, 1);
    c.run({V2{-1, 0}, RUN_SPEED}, 0.2f);      // to his left
    EXPECT_GT(c.m.body.roll, 0.04f);
    EXPECT_GT(c.m.body.lead, 0.08f);          // his chest gets there before his feet
}

TEST(Handling, WithTheGunUpHeWalksAnyWayAndFacesOne) {
    Mover m;
    for (int i = 0; i < 60; ++i) m.step_aiming(DT, {NORTH, RUN_SPEED}, 0);
    EXPECT_NEAR(-m.v.z, AIM_AHEAD, 0.02f);
    for (int i = 0; i < 60; ++i) m.step_aiming(DT, {EAST, RUN_SPEED}, 0);
    EXPECT_NEAR(m.v.x, AIM_ASIDE, 0.02f);
    for (int i = 0; i < 60; ++i) m.step_aiming(DT, {SOUTH, RUN_SPEED}, 0);
    EXPECT_NEAR(m.v.z, AIM_BACK, 0.02f);
    for (int i = 0; i < 20; ++i) m.step_aiming(DT, {SOUTH, 0}, 0);
    EXPECT_EQ(m.speed(), 0);
}

TEST(Handling, IsTheSameAtAnyFrameRate) {
    auto drive = [](float dt) {
        Man r;
        r.run({NORTH, RUN_SPEED}, 1, dt);
        r.run({EAST, RUN_SPEED}, 0.6f, dt);
        r.run({V2{-1, 0}, RUN_SPEED}, 1, dt);
        r.run({NORTH, 0}, 0.5f, dt);
        return r;
    };
    const Man a = drive(1.0f / 60), b = drive(1.0f / 144), c = drive(1.0f / 30);
    EXPECT_NEAR(a.x, b.x, 0.25f);
    EXPECT_NEAR(a.z, b.z, 0.25f);
    EXPECT_NEAR(a.x, c.x, 0.45f);
    EXPECT_NEAR(a.z, c.z, 0.45f);
}
