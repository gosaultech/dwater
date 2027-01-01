// damned_waters/engine/tests/test_holds.cpp
// Purpose: how each kind of Drowned takes hold of him (dw/holds.hpp).
#include <gtest/gtest.h>

#include "dw/holds.hpp"

using namespace dw;
using namespace dw::grab;

namespace {
constexpr float DT = 1 / 60.0f;
struct Told { int bites = 0, hurls = 0, shoves = 0, over = 0; float highest = 0, ends = 0; };
Told play(Hold h, bool taps, float high = 0.35f) {
    Grab g;
    g.begin(2, answer(h, 0, 0), h, lifts(h) ? high : 0);
    Told o;
    for (int f = 0; f < 600 && g.on(); ++f) {
        const Event e = g.update(DT, taps && f % 15 == 0);
        o.bites += e == Event::Bite, o.hurls += e == Event::Hurl, o.shoves += e == Event::Shove, o.over += e == Event::Over;
        o.highest = std::max(o.highest, air(g));
        o.ends = float(f) * DT;
    }
    return o;
}
}  // namespace

TEST(Holds, EachKindHasItsOwn) {
    EXPECT_EQ(hold_of(0, false), Hold::Coat);
    EXPECT_EQ(hold_of(1, false), Hold::Tackle);
    EXPECT_EQ(hold_of(2, false), Hold::Lift);
    EXPECT_EQ(hold_of(3, false), Hold::Hurl);
    for (int k = 0; k < 4; ++k) EXPECT_EQ(hold_of(k, true), Hold::Ankle);
}

TEST(Holds, TappingFreesHimFromEveryOne) {
    for (const Hold h : {Hold::Coat, Hold::Tackle, Hold::Lift, Hold::Hurl, Hold::Ankle}) {
        const Told o = play(h, true);
        EXPECT_EQ(o.shoves, 1) << int(h);
        EXPECT_EQ(o.bites + o.hurls, 0) << int(h);
        EXPECT_EQ(o.over, 1) << int(h);
    }
}

TEST(Holds, TooSlowAndItBitesButThePrinceThrowsHim) {
    for (const Hold h : {Hold::Tackle, Hold::Lift, Hold::Ankle}) {
        const Told o = play(h, false);
        EXPECT_EQ(o.bites, 1);
        EXPECT_EQ(o.hurls, 0);
        EXPECT_EQ(o.over, 1);
    }
    const Told o = play(Hold::Hurl, false);
    EXPECT_EQ(o.hurls, 1);
    EXPECT_EQ(o.bites + o.shoves, 0);
    EXPECT_EQ(o.over, 1);
    EXPECT_LT(o.ends, 6);
}

TEST(Holds, HisAnswersFitAndChange) {
    for (const Hold h : {Hold::Coat, Hold::Tackle, Hold::Lift, Hold::Hurl, Hold::Ankle}) {
        int last = 0;
        for (int k = 0; k < 40; ++k) {
            const Counter c = answer(h, last, float(k % 10) / 10);
            EXPECT_TRUE(answers(h, c));
            if (h != Hold::Ankle) { EXPECT_NE(int(c), last); }
            last = int(c);
        }
    }
}

TEST(Holds, OnlyTheBigOnesTakeHimOffTheFloorAndHeComesDownAgain) {
    EXPECT_EQ(play(Hold::Coat, false).highest, 0);
    EXPECT_EQ(play(Hold::Tackle, false).highest, 0);
    EXPECT_NEAR(play(Hold::Lift, false).highest, 0.35f, 0.04f);
    EXPECT_GT(play(Hold::Hurl, false).highest, 0.45f);
    for (const Hold h : {Hold::Lift, Hold::Hurl})
        for (const bool taps : {true, false}) {
            Grab g;
            g.begin(2, Counter::Kick, h, 0.5f);
            float was = 0;
            for (int f = 0; f < 600; ++f) {
                g.update(DT, taps && f % 15 == 0);
                if (!g.on()) break;
                EXPECT_LT(std::fabs(air(g) - was), 0.10f) << f;      // (never a jump)
                was = air(g);
            }
            EXPECT_LT(was, 0.02f);
        }
}

TEST(Holds, HeIsOnHisFeetWhenTheThrowSaysSo) {
    for (const float high : {0.2f, 0.35f, 0.56f}) {
        const float t = lands_after(high);
        EXPECT_NEAR(high + 0.15f + 1.7f * t - 4.9f * t * t, 0, 1e-3f);
        EXPECT_LT(HURL_AT + t, HURLED - 0.6f);
    }
}

TEST(Holds, NothingJumps) {
    for (const Hold h : {Hold::Tackle, Hold::Lift, Hold::Hurl, Hold::Ankle})
        for (const bool taps : {true, false}) {
            Grab g;
            g.begin(2, answer(h, 0, 0), h, lifts(h) ? 0.4f : 0);
            Shape a = holds_him(g, 1), b = held_by(g, 1);
            for (int f = 0; f < 600; ++f) {
                const Phase was = g.phase;
                g.update(DT, taps && f % 15 == 0);
                if (!g.on()) break;
                const Shape c = holds_him(g, 1), d = held_by(g, 1);
                if (was == g.phase && !(g.hurled() && g.t < HURL_AT + 2 * DT)) {      // (from one phase into the next the body itself runs on: dw/flow.hpp)
                    EXPECT_LT(Vector3Distance(a.body.spine, c.body.spine), 0.30f) << int(h) << " " << f;
                    EXPECT_LT(Vector3Distance(b.body.spine, d.body.spine), 0.30f) << int(h) << " " << f;
                }
                a = c, b = d;
            }
        }
}

TEST(Snug, ComesNearerUntilItsHandsAreThere) {
    Snug k;
    for (int f = 0; f < 120; ++f) {
        const float off = std::max(0.0f, 0.12f - k.nearer);
        k.update(Hold::Lift, {off, off}, {false, false}, -1, DT);
    }
    EXPECT_NEAR(k.nearer, 0.12f, 0.01f);
}
