// damned_waters/engine/tests/test_people.cpp
// Purpose: the side canvas the people are drawn on (dw/people.hpp): a body's box holds it, those far off get the most
// samples, those who touch are drawn together, nothing overlaps on the canvas, and only a machine that keeps missing
// its frames is asked for less.
#include <gtest/gtest.h>

#include "dw/people.hpp"

using namespace dw;
using namespace dw::people;

namespace {
constexpr int RW = 2560, RH = 1440;
const framing::Lens LENS = framing::Lens::from({0, 1.6f, 0}, {0, 1.6f, -10}, 45, 16.0f / 9.0f);

Box standing(float x, float z, framing::Window w = {}) {
    Rounding r(LENS, w, RW, RH);
    for (float y : {0.0f, 0.5f, 1.0f, 1.5f, 1.75f}) r.add({x, y, z}, 0.4f);
    return r.box();
}
}  // namespace

TEST(People, TheBoxHoldsTheBodyWithRoomForItsCoatAndHair) {
    const Box b = standing(1.0f, -8);
    for (Vector3 p : {Vector3{0.75f, 0, -8}, Vector3{1.25f, 1.9f, -8}, Vector3{1, 0.9f, -8}}) {
        const Vector3 q = LENS.project(p);
        EXPECT_GT(q.x * RW, float(b.x0));
        EXPECT_LT(q.x * RW, float(b.x1));
        EXPECT_GT(q.y * RH, float(b.y0));
        EXPECT_LT(q.y * RH, float(b.y1));
    }
    const Box zoomed = standing(1.0f, -8, {0.55f, 0.55f, 0.5f});
    EXPECT_NEAR(float(zoomed.w()), 2.0f * float(b.w()), 4.0f);   // (the window closes in: twice the size)
}

TEST(People, OffThePictureThereIsNothingToDrawAndAtTheLensItIsAllOfIt) {
    EXPECT_TRUE(standing(30, -8).empty());
    EXPECT_TRUE(standing(0, 6).empty());
    const Box b = standing(0, -0.3f);
    EXPECT_EQ(b.w(), RW);
    EXPECT_EQ(b.h(), RH);
}

TEST(People, FarOffHeGetsTheMostSamplesAndACloseUpFewer) {
    const Box far_off = standing(0, -16), close = standing(0, -1.6f);
    EXPECT_EQ(plan(&far_off, 1).tiles[0].fold, MAX_FOLD);
    const Plan p = plan(&close, 1);
    EXPECT_LT(p.tiles[0].fold, MAX_FOLD);
    EXPECT_GE(p.tiles[0].fold, 1);
    const Box whole{0, 0, RW, RH};
    EXPECT_EQ(plan(&whole, 1).tiles[0].fold, 1);
    EXPECT_TRUE(plan(&whole, 1).fits);
}

TEST(People, ThoseWhoTouchAreDrawnTogether) {
    const Box boxes[] = {{0, 0, 100, 300}, {500, 0, 600, 300}, {90, 100, 200, 400}, {}, {190, 0, 510, 50}};
    const Plan p = plan(boxes, 5);
    ASSERT_EQ(p.n, 1);                                   // (the last one joins the two groups)
    EXPECT_EQ(p.tiles[0].who, 0b10111u);
    EXPECT_EQ(p.tiles[0].at.x0, 0);
    EXPECT_EQ(p.tiles[0].at.x1, 600);
    EXPECT_EQ(p.tiles[0].at.y1, 400);
}

TEST(People, NothingOverlapsOnTheCanvas) {
    Box boxes[12];
    for (int i = 0; i < 12; ++i) boxes[i] = {i * 210, (i % 3) * 200, i * 210 + 120 + 6 * i, (i % 3) * 200 + 250 + 40 * i};
    const Plan p = plan(boxes, 12);
    EXPECT_TRUE(p.fits);
    EXPECT_EQ(p.n, 12);
    for (int i = 0; i < p.n; ++i) {
        const Tile& a = p.tiles[size_t(i)];
        const Box A{a.cx, a.cy, a.cx + a.at.w() * a.fold, a.cy + a.at.h() * a.fold};
        EXPECT_LE(A.x1, CANVAS_W);
        EXPECT_LE(A.y1, CANVAS_H);
        for (int k = i + 1; k < p.n; ++k) {
            const Tile& b = p.tiles[size_t(k)];
            EXPECT_FALSE(A.meets({b.cx, b.cy, b.cx + b.at.w() * b.fold, b.cy + b.at.h() * b.fold}));
        }
    }
}

TEST(People, ATileSeesItsOwnPartOfTheView) {
    const framing::Frustum f = framing::frustum(LENS, {}), q = part(f, {0, 0, RW / 2, RH / 2}, RW, RH);
    EXPECT_FLOAT_EQ(q.l, f.l);
    EXPECT_NEAR(q.r, 0, 1e-5f);
    EXPECT_FLOAT_EQ(q.t, f.t);
    EXPECT_NEAR(q.b, 0, 1e-5f);
}

TEST(People, FarOffTheDepthRangeClosesInOnHimSoHisCoatStaysOverHisJumper) {
    const auto step = [](Range r, float d) { return d * d * (r.f - r.n) / (r.f * r.n) / float(1 << 24); };   // m a 24-bit depth can tell apart
    for (float z : {2.0f, 8.0f, 16.0f, 35.0f}) {
        const Range r = range(standing(0, -z), 0.05f);
        EXPECT_LT(r.n, z - 0.4f);
        EXPECT_GT(r.f, z + 0.4f);
        EXPECT_LT(step(r, z), 1e-5f);
    }
    EXPECT_FLOAT_EQ(range(standing(0, -0.3f), 0.05f).n, 0.05f);     // (never nearer than the room's own)
}

TEST(People, OnlyAMachineThatKeepsMissingFramesIsAskedForLess) {
    Governor g;
    for (int i = 0; i < 1920; ++i) g.frame(i % 5 ? 1 / 60.0f : 1 / 30.0f);   // (a dropped frame now and then)
    EXPECT_EQ(g.fold(), MAX_FOLD);
    for (int i = 0; i < 240; ++i) g.frame(1 / 30.0f);
    EXPECT_EQ(g.fold(), MAX_FOLD - 2);
    for (int i = 0; i < 5000; ++i) g.frame(1 / 20.0f);
    EXPECT_EQ(g.fold(), 1);
}
