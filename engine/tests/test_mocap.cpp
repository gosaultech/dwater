// damned_waters/engine/tests/test_mocap.cpp
// Purpose: GoogleTest suite for the motion-captured gait (dw/mocap.hpp): every loop runs into itself
// without a jump, starts with the left foot down and the legs a half-step apart, the pace picks the
// loops either side of his speed and stretches the stride past them, standing still fades into the idle
// loop, with a gun up he steps the way he goes, and his empty arms swing with the other side's leg.
#include <gtest/gtest.h>

#include <cmath>

#include "dw/mocap.hpp"

using namespace dw::mocap;

namespace {
float worst_gap(const Frame& a, const Frame& b) {
    float w = 0;
    for (int k = 0; k < NJ; ++k)
        w = std::max({w, std::fabs(a.ang[k].x - b.ang[k].x), std::fabs(a.ang[k].y - b.ang[k].y), std::fabs(a.ang[k].z - b.ang[k].z)});
    return w;
}
const Clip* const ALL[] = {&SNEAK, &WALK, &RUN, &IDLE, &ASIDE, &ASIDE_L, &BACK, &LIMP};
}  // namespace

TEST(Mocap, EveryLoopRunsIntoItselfWithoutAJump) {
    for (const Clip* c : ALL) {
        const float step = 1.0f / float(c->rows);
        float worst_step = 0;
        for (int i = 0; i < c->rows; ++i) worst_step = std::max(worst_step, worst_gap(sample(*c, i * step), sample(*c, (i + 1) * step)));
        // The seam (last row into the first) is no bigger a step than the loop's biggest between rows.
        EXPECT_LE(worst_gap(sample(*c, 1.0f - step), sample(*c, 0.0f)), worst_step * 1.05f + 1e-4f) << c->name;
        EXPECT_LT(worst_step, 0.35f) << c->name;   // (no row is a jump: about 20 degrees at most)
    }
}

TEST(Mocap, ALoopStartsWithTheLeftFootDownAndTheLegsAHalfStepApart) {
    for (const Clip* c : {&SNEAK, &WALK, &RUN}) {
        // The left knee nearly straight on the ground at the start; well bent swinging through.
        float bent = 0;
        for (int i = 0; i < 16; ++i) bent = std::max(bent, std::fabs(sample(*c, i / 16.0f).ang[KNE_L].x));
        EXPECT_LT(std::fabs(sample(*c, 0).ang[KNE_L].x), 0.6f * bent) << c->name;
        // The right leg does what the left did half a loop before.
        float diff = 0;
        for (int i = 0; i < 16; ++i) {
            const float t = i / 16.0f;
            diff += std::fabs(sample(*c, t).ang[HIP_L].x - sample(*c, t + 0.5f).ang[HIP_R].x) / 16;
        }
        EXPECT_LT(diff, 0.12f) << c->name;
    }
}

TEST(Mocap, HisKneesBendForwardNotOut) {
    // The turn a hip gives the thigh about its own length, and how far a knee's pin leans off square: small, or he runs bow-legged.
    for (const Clip* c : {&SNEAK, &WALK, &RUN, &ASIDE, &ASIDE_L, &BACK, &LIMP})
        for (int i = 0; i < 64; ++i) {
            const Frame f = sample(*c, float(i) / 64);
            for (int k : {KNE_L, KNE_R}) {
                const Vector3 a = f.ang[k];                          // (Ry Rx Rz)(1, 0, 0), its share along x
                const float pin = std::cos(a.y) * std::cos(a.z) + std::sin(a.y) * std::sin(a.x) * std::sin(a.z);
                ASSERT_GT(pin, 0.99f) << c->name << " " << i;
            }
        }
}

TEST(Mocap, ThePaceIsTheLoopsEitherSideOfHisSpeed) {
    const float sneak = 0.8f, walk = 1.9f, run = 3.8f;
    Pace p = pace(walk, 1.0f, sneak, walk, run);
    EXPECT_EQ(p.b, &WALK);
    EXPECT_NEAR(p.w, 1.0f, 1e-6f);
    p = pace(1.3f, 1.0f, sneak, walk, run);
    EXPECT_EQ(p.a, &SNEAK);
    EXPECT_EQ(p.b, &WALK);
    EXPECT_GT(p.w, 0.0f);
    EXPECT_LT(p.w, 1.0f);
    p = pace(run, 1.0f, sneak, walk, run);
    EXPECT_EQ(p.b, &RUN);
    EXPECT_GT(p.stretch, 1.0f);   // faster than the captured run: a longer stride, a quicker step
    EXPECT_LT(p.stretch, 1.4f);
    EXPECT_GT(pace(run, 1.0f, sneak, walk, run).stride, pace(walk, 1.0f, sneak, walk, run).stride);
    EXPECT_NEAR(pace(walk, 0.5f, sneak, walk, run).stride, 0.5f * pace(walk, 1.0f, sneak, walk, run).stride, 0.5f);   // (a smaller man, a shorter stride)
}

TEST(Mocap, StandingStillIsTheIdleLoop) {
    const Pace p = pace(0, 1.0f, 0.8f, 1.9f, 3.8f);
    const Frame f = at(p, 0.37f, 1.0f, 0.2f), idle = sample(IDLE, 0.2f);
    EXPECT_LT(worst_gap(f, idle), 1e-5f);
    EXPECT_GT(IDLE.time, 3.0f);   // (long enough that its sway doesn't read as a loop)
}

TEST(Mocap, WithAGunUpHeStepsTheWayHeGoes) {
    EXPECT_EQ(toward(0, 1, 1).a, &SNEAK);
    EXPECT_NEAR(toward(0, 1, 1).w, 0, 1e-5f);
    EXPECT_EQ(toward(1, 0.01f, 1).b, &ASIDE);
    EXPECT_NEAR(toward(1, 0.01f, 1).w, 1, 1e-2f);
    EXPECT_EQ(toward(-1, 0.01f, 1).b, &ASIDE_L);
    EXPECT_EQ(toward(0, -1, 1).b, &BACK);
    EXPECT_NEAR(toward(0, -1, 1).w, 1, 1e-5f);
    const Pace between = toward(-0.7f, 0.7f, 1);
    EXPECT_NEAR(between.w, 0.5f, 1e-3f);
    EXPECT_GT(between.stride, 0.4f);
    // To the side one leg reaches out and the other follows: it isn't a walk turned round.
    float out = 0, ahead = 0;
    for (int i = 0; i < 32; ++i) {
        const Frame f = at(toward(0.7f, 0, 1), float(i) / 32, 0, 0), g = at(toward(0.7f, 0, 1), float(i + 1) / 32, 0, 0);
        out += std::fabs(f.ang[HIP_R].z - g.ang[HIP_R].z) + std::fabs(f.ang[HIP_L].z - g.ang[HIP_L].z);
    }
    for (int i = 0; i < 32; ++i) {
        const Frame f = at(toward(0, 0.7f, 1), float(i) / 32, 0, 0), g = at(toward(0, 0.7f, 1), float(i + 1) / 32, 0, 0);
        ahead += std::fabs(f.ang[HIP_R].z - g.ang[HIP_R].z) + std::fabs(f.ang[HIP_L].z - g.ang[HIP_L].z);
    }
    EXPECT_GT(out, 2 * ahead);
}

TEST(Mocap, HisLeftIsHisRightInAMirror) {
    for (int i = 0; i < 16; ++i) {
        const Frame r = sample(ASIDE, float(i) / 16), l = sample(ASIDE_L, float(i) / 16 + 0.5f);
        EXPECT_NEAR(r.off.x, -l.off.x, 1e-3f);
        EXPECT_NEAR(r.ang[HIP_R].z, -l.ang[HIP_L].z, 2e-2f);
        EXPECT_NEAR(r.ang[KNE_L].x, l.ang[KNE_R].x, 2e-2f);
    }
}

TEST(Mocap, EmptyArmsSwingWithTheOtherLeg) {
    for (const float speed : {1.9f, 3.8f}) {
        const Pace p = pace(speed, 1, 0.8f, 1.9f, 3.8f);
        float arm = 0, leg = 0, with = 0, bent = 0;
        float mean_a = 0, mean_l = 0;
        for (int i = 0; i < 64; ++i) mean_a += arms(p, float(i) / 64, 0, 0).sho[1].x / 64, mean_l += at(p, float(i) / 64, 0, 0).ang[HIP_L].x / 64;
        for (int i = 0; i < 64; ++i) {
            const Arms a = arms(p, float(i) / 64, 0, 0), next = arms(p, float(i + 1) / 64, 0, 0), half = arms(p, float(i) / 64 + 0.5f, 0, 0);
            const float x = a.sho[1].x - mean_a, y = at(p, float(i) / 64, 0, 0).ang[HIP_L].x - mean_l;
            arm += x * x, leg += y * y, with += x * y, bent += a.elb[1] / 64;
            EXPECT_LT(std::fabs(next.sho[1].x - a.sho[1].x), 0.15f);
            EXPECT_NEAR(a.sho[1].x, half.sho[0].x, 1e-3f);                 // one arm does what the other did half a stride ago
        }
        EXPECT_GT(with / std::sqrt(arm * leg), 0.6f) << speed;
        EXPECT_GT(bent, speed > 3 ? 1.2f : 0.15f);
    }
}
