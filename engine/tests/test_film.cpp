// damned_waters/engine/tests/test_film.cpp
// Purpose: the filmed fire (dw/film.hpp): its sheet is read or refused, it runs smoothly and skips only behind a fade, it
// doesn't go round and round, its light follows its frames, and its embers rise, drift, cool and stay where they may be.
#include <gtest/gtest.h>

#include <set>

#include "dw/film.hpp"

using namespace dw::film;

namespace {
Reel reel() {
    Reel r = parse(R"({"flame": {"rect": [0.1, 0.4, 0.6, 0.9], "cols": 8, "rows": 8}, "smoke": {"rect": [0, 0, 0.7, 0.9], "cols": 10, "rows": 7}, "frames": 64, "fps": 24})");
    for (int i = 0; i < 64; ++i) r.bright.push_back(0.1f + 0.02f * std::sin(float(i) / 64 * 6.2832f));
    return r;
}
}  // namespace

TEST(Film, ReadsItsSheetAndRefusesAnythingElse) {
    EXPECT_TRUE(reel().ok());
    EXPECT_FLOAT_EQ(reel().flame.rect[2], 0.6f);
    EXPECT_EQ(reel().smoke.cols, 10);
    EXPECT_FALSE(parse("").ok());
    EXPECT_FALSE(parse("[1, 2]").ok());
    EXPECT_FALSE(parse(R"({"flame": {"rect": [0, 0, 1, 1], "cols": 8, "rows": 8}, "frames": 64})").ok());   // no smoke
    EXPECT_FALSE(parse(R"({"flame": {"rect": [0, 0, 1, 1], "cols": 2, "rows": 2}, "smoke": {"rect": [0, 0, 1, 1], "cols": 8, "rows": 8}, "frames": 64})").ok());   // more frames than it has room for
}

TEST(Film, RunsSmoothlyAndSkipsOnlyBehindAFade) {
    const Reel r = reel();
    float before = brightness(r, 0, 3);
    std::set<int> starts;
    for (int i = 1; i < 60 * 60; ++i) {
        const float t = float(i) / 60;
        const Shown s = shown(r, t, 3);
        for (const Pair& p : {s.now, s.next}) {
            ASSERT_GE(p.a, 0);
            ASSERT_LT(p.a, 64);
            ASSERT_EQ(p.b, (p.a + 1) % 64);
            ASSERT_GE(p.k, 0);
            ASSERT_LE(p.k, 1);
        }
        const float b = brightness(r, t, 3);
        ASSERT_LT(std::fabs(b - before), 0.05f) << t;      // never a jump on the screen
        before = b;
        const Shown a = shown(r, std::floor(t / HOP) * HOP + 0.01f, 3);
        starts.insert(a.now.a);
    }
    EXPECT_GT(starts.size(), 7u);   // a minute of it starts from many places
}

TEST(Film, ItsLightIsRoundItsAverage) {
    const Reel r = reel();
    float sum = 0;
    for (int i = 0; i < 6000; ++i) sum += brightness(r, float(i) * 0.031f, 1) / 6000;
    EXPECT_NEAR(sum, 1.0f, 0.03f);
    EXPECT_FLOAT_EQ(brightness(Reel{}, 1, 1), 1.0f);        // no sheet yet: as painted
}

TEST(Film, EmbersRiseDriftAndGoOut) {
    float high = 0, east = 0;
    int lit = 0, n = 0;
    for (int i = 0; i < EMBERS; ++i)
        for (int f = 0; f < 200; ++f) {
            const Ember e = ember(i, float(f) * 0.137f, 5, 5.5f, 1.2f, {0.7f, 0.2f});
            ASSERT_GE(e.heat, 0);
            ASSERT_LE(e.heat, 1);
            ASSERT_GT(e.p.y, 0.2f);
            ASSERT_LT(std::fabs(e.p.x), 5.5f + 14.0f);
            ASSERT_LT(std::fabs(e.p.z), 1.2f + 8.0f);
            if (e.heat > 0.05f) { ++lit; high = std::max(high, e.p.y); }
            east += e.p.x, ++n;
        }
    EXPECT_GT(lit, n / 2);
    EXPECT_GT(high, 7.0f);
    EXPECT_LT(high, EMBER_TOP + 0.01f);
    EXPECT_GT(east / float(n), 0.3f);       // down the wind, on the whole
    const Ember a = ember(7, 1.0f, 5, 5.5f, 1.2f, {0.7f, 0.2f}), b = ember(7, 1.0f + 1.0f / 60, 5, 5.5f, 1.2f, {0.7f, 0.2f});
    EXPECT_LT(std::hypot(a.p.x - b.p.x, a.p.y - b.p.y), 0.3f);
}
