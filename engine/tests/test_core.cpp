// damned_waters/engine/tests/test_core.cpp
// Purpose: GoogleTest suite for the pure core and data (no window needed).
#include <gtest/gtest.h>

#include <filesystem>
#include <fstream>
#include <cmath>

#include "dw/core.hpp"
#include "dw/mesh_builder.hpp"
#include "dw/room_spec.hpp"

using namespace dw;

TEST(DepthCodec, MatchesPythonAndGodotVectors) {   // same table as tools/pipeline/tests
    const struct { float m; int hi, lo; } v[] = {{0.0f, 0, 0}, {5.0f, 40, 0}, {32.0f, 255, 255}, {1.2345f, 9, 224}};
    for (auto& x : v) { int hi, lo; depth::encode(x.m, hi, lo); EXPECT_EQ(hi, x.hi); EXPECT_EQ(lo, x.lo); }
    int hi, lo;
    depth::encode(7.77f, hi, lo);
    EXPECT_NEAR(depth::decode(hi, lo), 7.77f, 0.0005f);
    EXPECT_FLOAT_EQ(depth::within(20, 32), 1);                          // (within the painting's reach: where it is)
    EXPECT_LT(depth::within(45, 32) * 45, 32);                          // (past it: just inside, on the same line of sight)
    EXPECT_GT(depth::within(45, 32) * 45, 31.5f);
}

TEST(ShotSelector, HysteresisAndPriority) {
    std::vector<ShotZone> z = {{"a", {0, 0, 2, 5.7f}, 0}, {"b", {0, 5.3f, 2, 10}, 0}, {"close", {0, 0, 2, 1}, 5}};
    EXPECT_EQ(select_shot(z, "", 1, 8), "b");
    EXPECT_EQ(select_shot(z, "a", 1, 5.5f), "a");
    EXPECT_EQ(select_shot(z, "b", 1, 5.5f), "b");
    EXPECT_EQ(select_shot(z, "b", 1, 0.5f), "close");
    EXPECT_EQ(select_shot(z, "a", 50, 50), "a");
}

TEST(Collision, CirclePushedOutOfYawedBox) {
    Obb2 b{0, 0, 1, 0.5f, 0.6f};
    float x = 0.2f, z = 0.1f;
    ASSERT_TRUE(resolve_circle_obb(x, z, 0.3f, b));
    EXPECT_FALSE(resolve_circle_obb(x, z, 0.29f, b));
}

TEST(Movement, ForwardIsMinusZAtZeroYaw) {
    V2 f = forward_from_yaw(0);
    EXPECT_NEAR(f.x, 0, 1e-6);
    EXPECT_NEAR(f.z, -1, 1e-6);
    EXPECT_NEAR(step_yaw(3.0f, -3.0f, 0.1f), 3.1f, 1e-5);   // shortest way round
}

TEST(EnemyBrain, WindupIsReadableAndStrikesOnce) {
    EnemyBrain b;
    b.state = EState::Pursuit;
    EXPECT_EQ(b.update(1.0f / 60, true, false, 1.0f), EEvent::Windup);
    EXPECT_GE(b.windup, 0.5f);
    int strikes = 0;
    float t = 0;
    while (t < b.windup + b.strike_window + 0.1f) {
        if (b.update(1.0f / 60, true, false, 1.0f) == EEvent::Strike) { strikes++; EXPECT_GE(t, b.windup - 0.05f); }
        t += 1.0f / 60;
    }
    EXPECT_EQ(strikes, 1);
    EXPECT_EQ(b.state, EState::Recovery);
}

TEST(RoomSpec, GangLoadsAndSpawnsAreCovered) {
    RoomSpec r = RoomSpec::load(repo_root() + "/game/data/rooms/gang.json");
    ASSERT_TRUE(r.ok());
    EXPECT_EQ(r.shots.size(), 3u);
    EXPECT_GE(r.colliders.size(), 5u);
    for (auto& [id, s] : r.spawns) {
        bool covered = false;
        for (auto& sh : r.shots) covered |= sh.zone.has(s.pos.x, s.pos.z);
        EXPECT_TRUE(covered) << id;
    }
}

TEST(Sweep, BentLimbIsContinuousAndFinite) {
    Sweep s(20, 10, Profile{{{0, 0.06f, 0.06f, 0}, {0.5f, 0.045f, 0.045f, 0}, {1, 0.04f, 0.04f, 0}}}, MAT_CLOTH, WHITE, 0.6f);
    s.build({{0, 1.4f, 0}, {0, 1.1f, -0.15f}, {0, 1.0f, -0.4f}}, {1, 0, 0});   // an elbow bent 70 degrees
    ASSERT_EQ(s.data.count(), size_t(19 * 10 * 6));
    for (float v : s.data.pos) ASSERT_TRUE(std::isfinite(v));
    for (float v : s.data.nrm) ASSERT_TRUE(std::isfinite(v));
}

TEST(ShotSelector, AStepBackAndForthAcrossAZoneLineNeverCutsToAndFro) {
    // Two zones meeting at x = 5. On the line, and a foot either side of it, the picture stays put;
    // a real step into the next zone cuts once.
    const std::vector<ShotZone> z = {{"a", {0, 0, 5, 5}, 0}, {"b", {5, 0, 10, 5}, 0}};
    std::string cur = "a";
    int cuts = 0;
    for (int f = 0; f < 200; ++f) {   // dithering 0.3 m either side of the line
        const float x = 5.0f + 0.3f * std::sin(float(f) * 0.7f);
        const std::string next = select_shot(z, cur, x, 2.5f, 0.35f);
        cuts += next != cur;
        cur = next;
    }
    EXPECT_EQ(cuts, 0);
    EXPECT_EQ(select_shot(z, "a", 5.5f, 2.5f, 0.35f), "b");   // a real step over: the cut
}

// ── The canal house's own room fields ("The Waterline", docs/art_direction.md) ──
TEST(RoomSpec, ReadsTheWaterlineItsLampsStandInsAndAComposedShot) {
    const std::filesystem::path f = std::filesystem::temp_directory_path() / "dw_waterline_room.json";
    std::ofstream(f) << R"({"id": "t", "display_name": "T", "bounds": {"min": [0, 0], "max": [4, 4]}, "height": 3,
        "flood": 0.6, "manor": {"water": 0.0025},
        "walls": {"east": {"openings": [{"kind": "door", "center": 2, "width": 0.9, "height": 2.4, "style": "manor"}]}},
        "lights": [{"kind": "spot", "pos": [1, 7, 20], "look_at": [2, 0, 2], "stand_in": [1.5, 4, 9], "shadow": 6, "color": [1, 1, 1], "godot_energy": 30, "range": 14},
                   {"kind": "point", "pos": [1, 2, 1], "color": [1, 1, 1]}],
        "shots": [{"id": "a", "pos": [0, 2, 0], "look_at": [2, 1, 2], "fov": 50, "zone": {"min": [0, 0], "max": [4, 4]}, "zoom": 1.0}],
        "spawns": {"s": {"pos": [2, 0, 2], "yaw": 0}}, "interactables": []})";
    const RoomSpec r = RoomSpec::load(f.string());
    std::filesystem::remove(f);
    ASSERT_TRUE(r.ok());
    EXPECT_FLOAT_EQ(r.flood, 0.6f);
    EXPECT_FLOAT_EQ(r.film, 0.0025f);
    ASSERT_EQ(r.lights.size(), 2u);
    EXPECT_FLOAT_EQ(r.lights[0].pos.z, 9.0f);      // the engine's lamp stands in for the painter's far one
    EXPECT_FLOAT_EQ(r.lights[0].shadow, 6.0f);
    EXPECT_FLOAT_EQ(r.lights[1].shadow, 1.0f);
    ASSERT_EQ(r.shots.size(), 1u);
    EXPECT_FLOAT_EQ(r.shots[0].zoom, 1.0f);
    ASSERT_EQ(r.openings.size(), 1u);
    EXPECT_EQ(r.openings[0].style, "manor");
}

TEST(RoomSpec, AStreetsLampsLightHimAsThePainterLitThem) {
    // They used to have no wattage in a street lit for real: painted alight, and he stood black beneath them.
    const std::filesystem::path f = std::filesystem::temp_directory_path() / "dw_lamp_room.json";
    std::ofstream(f) << R"({"id": "t", "display_name": "T", "bounds": {"min": [0, 0], "max": [9, 9]}, "height": 6, "lighting": "physical",
        "walls": {}, "lights": [], "outdoor": {"lamps": [[4, 7]], "lamp_power": 150}, "shots": [],
        "spawns": {"s": {"pos": [2, 0, 2], "yaw": 0}}, "interactables": []})";
    const RoomSpec r = RoomSpec::load(f.string());
    std::filesystem::remove(f);
    ASSERT_EQ(r.lights.size(), 1u);
    EXPECT_FLOAT_EQ(r.lights[0].watts, 150.0f);
    EXPECT_FLOAT_EQ(r.lights[0].true_pos.x, 4.0f);
    EXPECT_GT(r.lights[0].true_pos.y, 3.0f);
    EXPECT_FLOAT_EQ(r.lights[0].true_pos.z, 7.0f);
}

TEST(RoomSpec, ALampPointingAwayLightsNobodyBehindIt) {   // (on Thorbeckeplein two of those took the places of the one lamp on him)
    Light near, far;
    near.kind = far.kind = "area";
    near.true_pos = {0, 4, 0}, near.look_at = {0, 1, 10}, near.watts = 1000;     // 4 m off, its back to him
    far.true_pos = {8, 4, -10}, far.look_at = {0, 1, -3}, far.watts = 700;       // twice as far, on him
    const V3 him{0, 1, -3};
    EXPECT_EQ(light_at(near, him), 0.0f);
    EXPECT_GT(light_at(far, him), 5.0f);
    Light spot = far;
    spot.kind = "spot", spot.spot_angle = 60;
    EXPECT_GT(light_at(spot, him), 0.0f);
    EXPECT_EQ(light_at(spot, {8, 1, 5}), 0.0f);                                  // out of its cone
    spot.kind = "point";
    EXPECT_GT(light_at(spot, {8, 1, 5}), 0.0f);                                  // a bare bulb shines every way
}
TEST(RoomSpec, EveryViewHasItsOwnLampOnHim) {   // (on the Rokin the station's lamps, all behind him, took the place of the one over the lens)
    std::vector<Light> lamps(9);
    for (size_t i = 0; i < lamps.size(); ++i) lamps[i].kind = "point", lamps[i].true_pos = {float(i), 2, 0}, lamps[i].watts = 100.0f * float(i + 1);
    lamps[5].watts = 1, lamps[5].shot = "d";
    lamps[8].shot = "h";                                                         // the brightest, but another view's
    size_t out[MAX_LAMPS];
    const V3 him{4, 1, 3};
    ASSERT_EQ(lamps_on(lamps, him, "d", 6, out), 6u);
    for (size_t i = 0; i < 4; ++i) EXPECT_EQ(out[i], i);                         // (their shadows are measured: they keep their places)
    EXPECT_EQ(out[4], 5u);
    EXPECT_EQ(out[5], 6u);                                                       // 700 W at 3.7 m beats 800 W at 4.4
    ASSERT_EQ(lamps_on(lamps, him, "a", 6, out), 6u);
    for (size_t i = 0; i < 6; ++i) EXPECT_TRUE(out[i] != 5u && out[i] != 8u) << i;
    lamps.resize(3);
    EXPECT_EQ(lamps_on(lamps, him, "a", 6, out), 3u);
}
TEST(RoomSpec, ADryRoomHasNoWaterToMirror) {
    const std::filesystem::path f = std::filesystem::temp_directory_path() / "dw_dry_room.json";   // (its own: every real room may flood)
    std::ofstream(f) << R"({"id": "t", "display_name": "T", "bounds": {"min": [0, 0], "max": [4, 4]}, "height": 3, "spawns": {},
        "shots": [{"id": "a", "pos": [2, 2, 2], "look_at": [2, 1, 0], "fov": 50, "zone": {"min": [0, 0], "max": [4, 4]}}]})";
    const RoomSpec r = RoomSpec::load(f.string());
    ASSERT_TRUE(r.errors.empty());
    ASSERT_EQ(r.shots.size(), 1u);
    EXPECT_LT(r.film, -0.5f);
    for (const auto& s : r.shots) EXPECT_FLOAT_EQ(s.zoom, 0.0f);   // framed by rule
}
