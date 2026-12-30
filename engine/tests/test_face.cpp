// damned_waters/engine/tests/test_face.cpp
// Purpose: his face (dw/face.hpp): it is never blank and never still, aiming reads as focus and looking about as wonder, fear
// comes before all of it, blinks shut his eyes and pass, his eyes get there before his head, and nothing ever jumps or runs over.
#include <gtest/gtest.h>

#include <algorithm>
#include <cmath>
#include <set>

#include "dw/face.hpp"

using namespace dw::face;

namespace {
constexpr float DT = 1.0f / 60;
void run(Face& f, const Cue& c, float seconds) { for (float t = 0; t < seconds; t += DT) f.update(DT, c); }
float brows_down(const Face& f) { return f.weights()[BROW_DOWN_L] + f.weights()[BROW_DOWN_R]; }
float brows_up(const Face& f) { return f.weights()[BROW_IN_UP_L] + f.weights()[BROW_UP_L] + f.weights()[BROW_IN_UP_R] + f.weights()[BROW_UP_R]; }
}  // namespace

TEST(Face, IsNeverBlankAndNeverStill) {
    Face f;
    Cue c;
    run(f, c, 2);
    float still = 0, most = 0;
    Weights was = f.weights();
    std::set<int> minds;
    for (int i = 0; i < 60 * 60; ++i) {
        f.update(DT, c);
        float sum = 0, moved = 0;
        for (size_t m = 0; m < MOVES; ++m) sum += f.weights()[m], moved += std::fabs(f.weights()[m] - was[m]);
        ASSERT_GT(sum, 0.3f);                       // something is always going on in it
        still = moved < 1e-4f ? still + DT : 0;
        most = std::max(most, still);
        was = f.weights();
        for (Mood m : {WONDER, DOUBT, INTENT}) if (f.feels(m) > 0.4f) minds.insert(m);
    }
    EXPECT_LT(most, 0.2f);
    EXPECT_EQ(minds.size(), 3u);                    // in a minute of looking round he wonders, doubts and looks closer
}

TEST(Face, AimingIsFocusAndLookingAboutIsNot) {
    Face f;
    Cue c;
    run(f, c, 3);
    c.aiming = c.sees = c.keen = true;
    run(f, c, 0.35f);                               // quick: it's there as the gun comes up
    EXPECT_GT(f.feels(FOCUS), 0.85f);
    EXPECT_GT(brows_down(f), 1.1f);
    EXPECT_GT(f.weights()[LIPS_PRESS], 0.8f);       // and his jaw is set
    EXPECT_GT(f.weights()[SQUINT_L], f.weights()[SQUINT_R] + 0.2f);     // the eye that isn't on the sights
    EXPECT_NEAR(f.head().yaw, 0, 0.1f);             // his head stays where the pose put it, behind them
    c = {};
    run(f, c, 3);
    EXPECT_LT(f.feels(FOCUS), 0.05f);
}

TEST(Face, HisMouthTellsEveryFeelingToo) {
    auto of_mouth = [](size_t m) { return m >= MOUTH_OPEN && m <= PUCKER; };
    for (int a = 0; a < MOODS; ++a) {
        float shift = 0;
        for (size_t m = 0; m < MOVES; ++m) if (of_mouth(m)) shift += std::fabs(look_of(Mood(a))[m] - at_rest()[m]);
        EXPECT_GT(shift, 0.6f) << MOOD_NAME[a];                            // not only the eyes
        for (int b = 0; b < a; ++b) {
            float apart = 0;
            for (size_t m = 0; m < MOVES; ++m) if (of_mouth(m)) apart += std::fabs(look_of(Mood(a))[m] - look_of(Mood(b))[m]);
            EXPECT_GT(apart, 0.25f) << MOOD_NAME[a] << " and " << MOOD_NAME[b];      // and no two alike
        }
    }
}

TEST(Face, HisMouthIsNeverStillForLong) {
    Face f;
    Cue c;
    run(f, c, 2);
    float quiet = 0, longest = 0;
    int reads = 0;
    Weights was = f.weights();
    for (int i = 0; i < 90 * 60; ++i) {
        c.reading = i > 60 * 60;
        f.update(DT, c);
        float moved = 0;
        for (size_t m = MOUTH_OPEN; m <= PUCKER; ++m) moved += std::fabs(f.weights()[m] - was[m]);
        for (size_t m = 0; m < MOVES; ++m) ASSERT_LT(std::fabs(f.weights()[m] - was[m]), 0.6f);      // (nothing jumps)
        if (c.reading && moved > 0.02f) ++reads;
        quiet = moved < 0.004f ? quiet + DT : 0;
        longest = std::max(longest, quiet);
        was = f.weights();
    }
    EXPECT_LT(longest, 3.5f);                       // s
    EXPECT_GT(reads, 200);                          // he follows the words with his lips
}

TEST(Face, RunningHeLooksWhereHeRuns) {
    Face f;
    Cue c;
    c.sees = true;
    c.at = {0.9f, -0.3f};                           // something worth a look, well to his left
    run(f, c, 3);
    EXPECT_GT(f.head().yaw, 0.35f);                 // standing about, his head turns to it
    c.effort = 1;
    run(f, c, 1);
    float most = 0;
    for (int i = 0; i < 20 * 60; ++i) { f.update(DT, c); most = std::max(most, std::fabs(f.head().yaw)); }
    EXPECT_LT(most, 0.06f);                         // running, it's square on his shoulders; only his eyes go
}

TEST(Face, FearComesFirstAndWearsOffSlowly) {
    Face f;
    Cue c;
    c.aiming = c.grabbed = true;
    run(f, c, 0.6f);
    EXPECT_GT(f.feels(FEAR), 0.9f);
    EXPECT_GT(brows_up(f), brows_down(f));          // the gun is up, but it has hold of him
    EXPECT_GT(f.weights()[LID_WIDE_R], 0.7f);
    c = {};
    run(f, c, 0.5f);
    EXPECT_GT(f.feels(FEAR), 0.3f);
    run(f, c, 6);
    EXPECT_LT(f.feels(FEAR), 0.02f);
}

TEST(Face, ABlowShowsAtOnce) {
    Face f;
    Cue c;
    run(f, c, 2);
    c.struck = true;
    f.update(DT, c);
    c.struck = false;
    run(f, c, 0.12f);
    EXPECT_GT(f.feels(PAIN), 0.9f);
    EXPECT_GT(f.weights()[GRIMACE], 0.4f);
}

TEST(Face, BlinksShutBothEyesBrieflyAndNotOften) {
    Face f;
    Cue c;
    int blinks = 0;
    float shut_for = 0, longest = 0;
    bool was = false;
    for (int i = 0; i < 60 * 120; ++i) {
        f.update(DT, c);
        const bool shut = f.weights()[LID_SHUT_L] > 0.8f && f.weights()[LID_SHUT_R] > 0.8f;
        blinks += shut && !was;
        shut_for = shut ? shut_for + DT : 0;
        longest = std::max(longest, shut_for);
        was = shut;
    }
    EXPECT_GT(blinks, 20);                          // two minutes: people blink ten to thirty times in each
    EXPECT_LT(blinks, 90);
    EXPECT_LT(longest, 0.12f);
    Face g;
    c.fired = true;
    g.update(DT, c);
    EXPECT_GT(g.weights()[LID_SHUT_L], 0.4f);       // the shot
    c.fired = false;
    run(g, c, 0.3f);
    EXPECT_LT(g.weights()[NOSE_WRINKLE], 0.2f);
}

TEST(Face, HisEyesGetThereFirstAndHisHeadFollows) {
    Face f;
    Cue c;
    c.sees = c.keen = true;
    c.at = {0.8f, 0};
    run(f, c, 0.1f);
    EXPECT_GT(f.eyes().yaw, 0.4f);
    EXPECT_LT(f.head().yaw, 0.35f);
    run(f, c, 1.5f);
    EXPECT_GT(f.head().yaw, 0.45f);
    EXPECT_NEAR(f.head().yaw + f.eyes().yaw, 0.8f, 0.08f);    // together they are on it
    c.at = {3.0f, 0};                                          // right behind him: no further than a neck goes
    run(f, c, 2);
    EXPECT_LT(f.head().yaw + f.eyes().yaw, 1.5f);
    EXPECT_LT(f.head().yaw, 1.0f);
}

TEST(Face, NothingRunsOverOrJumps) {
    Face f;
    Cue c;
    Weights was{};
    f.update(DT, c);
    was = f.weights();
    for (int i = 0; i < 60 * 40; ++i) {
        const int beat = i / 90;
        c = {};
        c.aiming = beat % 3 == 0, c.grabbed = beat % 7 == 3, c.reloading = beat % 5 == 2, c.effort = beat % 4 == 1 ? 1.0f : 0.0f;
        c.danger = float(beat % 6) / 5, c.hurt = float(beat % 5) / 4, c.dead = beat % 11 == 10;
        f.update(DT, c);
        for (size_t m = 0; m < MOVES; ++m) {
            ASSERT_GE(f.weights()[m], 0.0f);
            ASSERT_LE(f.weights()[m], 1.2f);
            if (m != LID_SHUT_L && m != LID_SHUT_R && m != LID_WIDE_L && m != LID_WIDE_R && m != SQUINT_L && m != SQUINT_R)   // (lids are quick)
                ASSERT_LT(std::fabs(f.weights()[m] - was[m]), 0.35f) << MOVE_NAME[m];
        }
        was = f.weights();
    }
}
