// damned_waters/engine/tests/test_loc_style.cpp
// Purpose: his hair (dw/loc_style.hpp), on the scalp he ships with: no scalp showing whichever way it's worn,
// nothing across his face or inside his head or shoulders, full locs that end between his jaw and his collar.
#include <gtest/gtest.h>

#include <algorithm>
#include <cmath>

#include "dw/character_file.hpp"
#include "dw/loc_style.hpp"
#include "dw/room_spec.hpp"

using namespace dw;

namespace {
const locs::Capsule SKULL{{0, 0.07f, -0.01f}, {0, 0.07f, 0.02f}, 0.08f};
const std::vector<locs::Capsule> BODY = {{{0, -0.1f, 0.036f}, {0, 0, 0.01f}, 0.058f}, {{-0.195f, -0.204f, 0.047f}, {0.195f, -0.204f, 0.047f}, 0.075f}};

std::vector<locs::Root> roots() {
    std::vector<locs::Root> out;
    const CharacterFile f = CharacterFile::load(repo_root() + "/engine/assets/characters/survivor.dwc");
    for (const auto& a : f.anchors)
        if (a.name.rfind("loc", 0) == 0) out.push_back({{a.pos[0], a.pos[1], a.pos[2]}, {a.dir[0], a.dir[1], a.dir[2]}});
    return out;
}
}  // namespace

TEST(LocStyle, NoScalpShows) {
    const auto r = roots();
    ASSERT_GT(r.size(), 150u);
    {
        const locs::Style s = locs::comb(r, SKULL, BODY);
        ASSERT_EQ(s.count(), r.size());
        ASSERT_EQ(s.rest.size(), r.size() * size_t(s.n));
        EXPECT_LT(locs::bare(s, r, SKULL), 0.04f);
    }
}

TEST(LocStyle, ItHangsClearOfHisFaceAndOutsideHisHead) {
    const auto r = roots();
    {
        const locs::Style s = locs::comb(r, SKULL, BODY);
        for (size_t i = 0; i < s.count(); ++i)
            for (int k = 1; k < s.n; ++k) {
                const Vector3 p = s.rest[i * size_t(s.n) + size_t(k)];
                ASSERT_TRUE(std::isfinite(p.x + p.y + p.z)) << i;
                EXPECT_FALSE(std::fabs(p.x) < 0.045f && p.z < -0.06f && p.y > -0.06f && p.y < 0.075f) << "across his face: loc " << i;
                const float zc = std::clamp(p.z, SKULL.a.z, SKULL.b.z);
                if (k == 1) continue;   // (still on its way out of the scalp, which at the brow lies inside the plain skull)
                EXPECT_GT(std::hypot(p.x, p.y - SKULL.a.y, p.z - zc), SKULL.r - 0.0045f) << "in his head: loc " << i << " point " << k;
            }
    }
}

TEST(LocStyle, TheyFallCloseToHisHeadAndGatherAtTheNeck) {
    // No bell: at his ears his hair is less than half as wide again as his skull, and at his neck narrower than at his ears.
    const locs::Style s = locs::comb(roots(), SKULL, BODY);
    auto wide = [&](float lo, float hi) {
        std::vector<float> x;
        for (const Vector3& p : s.rest) if (p.y > lo && p.y < hi) x.push_back(std::fabs(p.x));
        std::sort(x.begin(), x.end());
        return x.empty() ? 0.0f : x[x.size() * 97 / 100];
    };
    const float ears = wide(0.01f, 0.05f), neck = wide(-0.09f, -0.05f);
    EXPECT_LT(ears, SKULL.r * 1.45f);
    EXPECT_GT(ears, SKULL.r * 1.10f);
    EXPECT_LT(neck, ears * 0.97f);
}

TEST(LocStyle, AFewHangLooseBesideHisFace) {
    const locs::Style s = locs::comb(roots(), SKULL, BODY);
    int left = 0, right = 0;
    for (size_t i = 0; i < s.count(); ++i) {
        const Vector3 p = s.rest[(i + 1) * size_t(s.n) - 1];
        if (p.z < -0.045f) (p.x > 0 ? right : left) += 1;
    }
    EXPECT_GE(left, 1);
    EXPECT_GE(right, 1);
    EXPECT_LE(left + right, 12);
}

TEST(LocStyle, TheyAreFullAndEndBetweenJawAndCollar) {
    const auto r = roots();
    const locs::Style s = locs::comb(r, SKULL, BODY);
    int right = 0;
    for (size_t i = 0; i < s.count(); ++i) {
        EXPECT_GE(s.radius[i], 0.0044f);
        EXPECT_LE(s.radius[i], 0.0060f);
        const float tip = s.rest[(i + 1) * size_t(s.n) - 1].y;
        right += tip < 0.0f && tip > -0.16f;
        for (int k = 1; k < s.n; ++k)   // even steps: the physics holds each segment to one length
            EXPECT_NEAR(Vector3Distance(s.rest[i * size_t(s.n) + size_t(k)], s.rest[i * size_t(s.n) + size_t(k) - 1]), s.seg[i], s.seg[i] * 0.2f) << i;
    }
    EXPECT_GT(right, int(s.count()) * 9 / 10);
}
