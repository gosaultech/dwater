// damned_waters/engine/tests/test_grab.cpp
// Purpose: the rules of a grab (dw/grab.hpp): tapping gets him free in time, doing nothing gets him bitten, and the two stay together.
#include <gtest/gtest.h>

#include "dw/grab.hpp"

using namespace dw;
using grab::Event;
using grab::Phase;

namespace {
struct Outcome { int bites = 0, shoves = 0; float over = -1; };
Outcome play(float every, int hands = 2, bool held = false, float dt = 1.0f / 60) {
    grab::Grab g;
    g.begin(hands);
    Outcome o;
    float next = 0;
    for (float t = 0; t < 10 && g.on(); t += dt) {
        const bool tap = every > 0 && t >= next;
        if (tap) next += every;
        const Event e = g.update(dt, tap, held);
        o.bites += e == Event::Bite, o.shoves += e == Event::Shove;
        if (e == Event::Over) o.over = t;
    }
    return o;
}
}  // namespace

TEST(Grab, SixTapsInTwoSecondsGetHimFree) {
    const Outcome o = play(2.0f / 6);
    EXPECT_EQ(o.bites, 0);
    EXPECT_EQ(o.shoves, 1);
    EXPECT_LT(o.over, grab::CLUTCH + grab::LIMIT + grab::FREE);
}

TEST(Grab, DoingNothingGetsHimBittenOnceAndThenLoose) {
    const Outcome o = play(0);
    EXPECT_EQ(o.bites, 1);
    EXPECT_EQ(o.shoves, 1);
    EXPECT_GT(o.over, 0);
}

TEST(Grab, LazyTapsAreNotEnough) { EXPECT_EQ(play(0.8f).bites, 1); }

TEST(Grab, HammeringIsNoShortcut) {      // the struggle is there to be seen: nobody is out of it in half a second
    EXPECT_EQ(play(0.1f).bites, 0);
    EXPECT_GT(play(0.1f).over, 1.2f + grab::FREE);
}

TEST(Grab, OneHandIsEasierToBreak) { EXPECT_LT(play(0.3f, 1).over, play(0.3f, 2).over); }

TEST(Grab, HoldingTheButtonWorksToo) { EXPECT_EQ(play(0, 2, true).bites, 0); }

TEST(Grab, TheSameAtAnyFrameRate) {
    for (float dt : {1.0f / 30, 1.0f / 60, 1.0f / 144}) {
        EXPECT_EQ(play(0.33f, 2, false, dt).bites, 0);
        EXPECT_NEAR(play(0, 2, false, dt).over, play(0).over, 0.08f);
    }
}

TEST(Grab, ATapDrivesItsMouthOffHim) {
    grab::Grab a, b;
    a.begin(2), b.begin(2);
    for (int f = 0; f < 90; ++f) a.update(1.0f / 60, false), b.update(1.0f / 60, f % 20 == 0);
    EXPECT_GT(a.lean, b.lean + 0.2f);
}

TEST(Grab, TheShapesNeverJump) {      // frame to frame within a phase (between phases dw/flow.hpp carries the speed over)
    grab::Grab g;
    g.begin(2);
    Phase was = Phase::None;
    grab::Shape h{}, v{};
    while (g.on()) {
        g.update(1.0f / 60, false);
        const grab::Shape h2 = grab::holder(g, 1), v2 = grab::victim(g, -1);
        if (g.phase == was) {
            EXPECT_LT(std::fabs(h2.body.spine.x - h.body.spine.x), 0.12f);
            EXPECT_LT(std::fabs(v2.body.spine.x - v.body.spine.x), 0.12f);
            EXPECT_LT(std::fabs(v2.body.hips.y - v.body.hips.y), 0.03f);
        }
        h = h2, v = v2, was = g.phase;
    }
}

TEST(Grab, TheLungeIsStillThenSudden) {
    const float lands = 0.85f;
    EXPECT_LT(grab::lunge(0.25f * lands, lands, 1).body.sho_l.x, 0.5f);      // arms hanging: no hands in the air to start with
    EXPECT_GT(grab::lunge(lands, lands, 1).body.sho_l.x, 1.5f);
    EXPECT_LT(grab::lunge(lands, lands, 1).body.sho_l.x, 2.3f);              // ... nor over its head at the end
}
