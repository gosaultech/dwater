// damned_waters/engine/tests/test_sound.cpp
// Purpose: GoogleTest suite for the sound logic (dw/sound.hpp): takes never twice running, the table of
// events against the recordings on disk, what kind of space and floor a room is, feet landing where the
// motion capture plants them, falls, breath, and which of a Drowned's noises may cut off which.
#include <gtest/gtest.h>

#include <set>

#include "dw/controls.hpp"
#include "dw/mocap.hpp"
#include "dw/reload.hpp"
#include "dw/room_spec.hpp"
#include "dw/sound.hpp"

using namespace dw;
using namespace dw::snd;

namespace {
const std::string AUDIO = std::string(DW_REPO_ROOT) + "/game/assets/audio";
uint32_t next(uint32_t& r) { r ^= r << 13; r ^= r >> 17; r ^= r << 5; return r; }

// Where an ankle is in a loop at `phase` as he walks along z: x along the way he goes, y up (m).
Vector2 ankle(const mocap::Pace& p, float phase, bool right) {
    const mocap::Frame f = mocap::at(p, phase, 0, 0);
    const float thigh = p.a->leg * 0.51f, shin = p.a->leg * 0.49f;
    const float hip = f.ang[right ? mocap::HIP_R : mocap::HIP_L].x + f.ang[mocap::PELVIS].x, knee = f.ang[right ? mocap::KNE_R : mocap::KNE_L].x;
    return {phase * p.stride - f.off.z + thigh * std::sin(hip) + shin * std::sin(hip + knee), f.off.y - thigh * std::cos(hip) - shin * std::cos(hip + knee)};
}
// Plays a loop for eight seconds and counts the steps heard, and how far off the foot's own moment each was.
struct Walked { int steps[2] = {0, 0}; float strides = 0, worst = 0; };
Walked walk(const mocap::Pace& p, float speed, float down_l, float down_r, float fps) {
    Foot foot[2];
    Walked w;
    float phase = 0.25f;
    const float dt = 1.0f / fps;
    for (float t = 0; t < 8; t += dt) {
        phase += dt * speed / p.stride;
        for (int k = 0; k < 2; ++k) {
            const Vector2 a = ankle(p, phase, k == 1);
            if (!foot[k].update(0, a.y, a.x, dt) || t < 1) continue;
            ++w.steps[k];
            const float off = phase - (k ? down_r : down_l);
            w.worst = std::max(w.worst, std::fabs(off - std::round(off)));
        }
        if (t >= 1) w.strides += dt * speed / p.stride;
    }
    return w;
}
}  // namespace

TEST(Sound, NeverTheSameTakeTwiceRunning) {
    uint32_t r = 99;
    for (int n = 1; n <= 8; ++n) {
        Picker p;
        std::set<int> seen;
        int last = -1, before = -1;
        for (int i = 0; i < 400; ++i) {
            const int k = p.next(n, next(r));
            ASSERT_GE(k, 0);
            ASSERT_LT(k, n);
            if (n > 1) ASSERT_NE(k, last) << n;
            if (n >= 4) ASSERT_NE(k, before) << n;
            before = last;
            last = k;
            seen.insert(k);
        }
        EXPECT_EQ(int(seen.size()), n);   // and all of them turn up
    }
}

TEST(Sound, EveryRecordingTheTableAsksForIsThere) {
    Bank b;
    EXPECT_GT(b.load(AUDIO), 300);
    EXPECT_EQ(b.missing(), "");
    EXPECT_LT(b.bytes(), 80u * 1024 * 1024);
    for (const char* a : {"amb_house", "amb_cellar", "amb_street_rain", "title_drone"}) EXPECT_TRUE(b.has(a)) << a;
    EXPECT_FALSE(b.has("gunshot"));        // (the Godot prototype's: left on the disk)
    for (const char* f : FLOOR_NAME) {     // six takes at least of every step he takes most
        EXPECT_GE(b.takes(std::string("step_") + f + "_walk"), 6);
        EXPECT_GE(b.takes(std::string("step_") + f + "_run"), 6);
    }
}

TEST(Sound, EveryRoomsAmbienceIsThere) {
    Bank b;
    b.load(AUDIO);
    for (const char* id : {"gang", "voorkamer", "kelder", "herengracht", "dam", "nieuwe_kerk"}) {
        const RoomSpec r = RoomSpec::load(std::string(DW_REPO_ROOT) + "/game/data/rooms/" + id + ".json");
        EXPECT_TRUE(b.has(r.ambience)) << id << " " << r.ambience;
    }
}

TEST(Sound, TheTableMakesSense) {
    int n = 0;
    const Event* e = events(n);
    std::set<std::string> names;
    for (int i = 0; i < n; ++i) {
        EXPECT_TRUE(names.insert(e[i].name).second) << e[i].name << " twice";
        EXPECT_NE(e[i].layer[0].file, nullptr) << e[i].name;
        for (const Layer& l : e[i].layer) {
            if (!l.file) continue;
            EXPECT_GE(l.level, -30) << e[i].name;
            EXPECT_LE(l.level, 6) << e[i].name;
            EXPECT_GE(l.delay, 0) << e[i].name;
        }
    }
    // The trigger is heard on the frame it's pulled and the bang within a frame of it.
    for (const char* gun : {"pistol_fire", "shotgun_fire"})
        for (int i = 0; i < n; ++i)
            if (std::string(e[i].name) == gun) {
                EXPECT_EQ(e[i].layer[0].delay, 0);
                EXPECT_LE(e[i].layer[1].delay, 8);
                EXPECT_EQ(e[i].priority, 5);
                EXPECT_EQ(e[i].duck, Bus::Ambience);
            }
}

TEST(Sound, AnEventPlaysAndAnUnknownNameDoesnt) {
    Bank b;
    b.load(AUDIO);
    b.place(Space::Hall, Floor::Marble);
    EXPECT_GT(b.play("pistol_fire"), 1.0f);   // (its tail in the hall)
    EXPECT_EQ(b.play("no_such_thing"), 0.0f);
    std::vector<float> out(4800 * 2);
    b.mixer().mix(out.data(), 4800);
    float peak = 0;
    for (float v : out) peak = std::max(peak, std::fabs(v));
    EXPECT_GT(peak, 0.7f);
    EXPECT_LE(peak, mix::CEILING + 1e-6f);
    // It climbs until the bite: the tell is as long as the lunge takes to come.
    How h;
    for (h.who = 0; h.who < WHOS; ++h.who) EXPECT_NEAR(b.play("drowned_windup", h), 0.85f, 0.35f);
}

TEST(Sound, WhatKindOfPlaceItIs) {
    auto space = [](const char* id) {
        const RoomSpec r = RoomSpec::load(std::string(DW_REPO_ROOT) + "/game/data/rooms/" + id + ".json");
        return space_of(r.bounds.x1 - r.bounds.x0, r.bounds.z1 - r.bounds.z0, r.height, r.footsteps != "wood", r.floor < 0 || r.footsteps == "water", r.rain);
    };
    EXPECT_EQ(space("gang"), Space::Hall);
    EXPECT_EQ(space("voorkamer"), Space::Small);
    EXPECT_EQ(space("kelder"), Space::Tunnel);
    EXPECT_EQ(space("herengracht"), Space::Street);
    EXPECT_EQ(space("nieuwe_kerk"), Space::Vast);
    EXPECT_EQ(floor_of("marble", false), Floor::Marble);
    EXPECT_EQ(floor_of("marble", true), Floor::Cobble);   // (a street's "marble" is setts)
    EXPECT_EQ(floor_of("wood", true), Floor::Wood);       // (the tour boat's deck, in the rain)
    EXPECT_EQ(floor_of("water", false), Floor::Water);
}

TEST(Sound, AFootIsHeardWhereTheMotionCapturePlantsIt) {
    for (float fps : {30.0f, 60.0f, 144.0f})
        for (float speed : {SNEAK_SPEED, 1.3f, WALK_SPEED, 2.8f, RUN_SPEED}) {
            // The loops start with the left foot down, the right half a loop later (the heel a little before).
            const Walked w = walk(mocap::pace(speed, 1, SNEAK_SPEED, WALK_SPEED, RUN_SPEED), speed, 0.92f, 0.42f, fps);
            EXPECT_LT(w.worst, 0.09f) << speed << " m/s at " << fps;
            EXPECT_NEAR(float(w.steps[0]), w.strides, 1.1f) << speed;   // one a stride each: none missed, none doubled
            EXPECT_NEAR(float(w.steps[1]), w.strides, 1.1f) << speed;
        }
}

TEST(Sound, ADraggedFootIsHeardToo) {
    for (const mocap::Clip* c : {&mocap::DRAG, &mocap::DRUNK, &mocap::LURCH})
        for (float speed : {0.4f, 0.85f}) {
            const Walked w = walk(mocap::pace(*c, speed, 1), speed, 0, 0, 60);
            EXPECT_GE(float(w.steps[0] + w.steps[1]), w.strides * (speed > 0.5f ? 1.8f : 0.8f)) << c->name << " " << speed;
            EXPECT_LE(float(w.steps[0] + w.steps[1]), w.strides * 2 + 2.2f) << c->name << " " << speed;
        }
}

TEST(Sound, StandingStillOrBeingPutSomewhereElseMakesNoStep) {
    Foot f;
    for (int i = 0; i < 600; ++i) EXPECT_FALSE(f.update(0.01f * std::sin(float(i) * 0.03f), 0.09f + 0.012f * std::sin(float(i) * 0.03f), 0, 1.0f / 60));
    for (int i = 0; i < 60; ++i) EXPECT_FALSE(f.update(500, 0.09f, 40, 1.0f / 60));   // another storey
}

TEST(Sound, ABodyFallsOnce) {
    Fall f;
    int n = 0;
    for (float y = 1.2f; y > 0.1f; y -= 0.03f) n += f.update(y, true);
    for (int i = 0; i < 100; ++i) n += f.update(0.15f + 0.1f * std::sin(float(i)), true);
    EXPECT_EQ(n, 1);
    for (float y = 0.2f; y < 1.2f; y += 0.03f) n += f.update(y, false);   // up again ...
    EXPECT_EQ(n, 1);
    for (float y = 1.2f; y > 0.1f; y -= 0.05f) n += f.update(y, true);    // ... and down again
    EXPECT_EQ(n, 2);
    Fall lying;                                                           // one that was on the floor all along
    for (int i = 0; i < 100; ++i) EXPECT_FALSE(lying.update(0.2f, true));
}

TEST(Sound, ACrawlersArmIsHeardAsItPulls) {
    Reach r;
    int n = 0;
    for (int i = 0; i < 600; ++i) {   // ten reaches
        const float phase = float(i) / 60.0f;
        if (r.update(0.5f + 0.2f * std::sin(6.2831853f * phase))) {
            ++n;
            EXPECT_NEAR(phase - std::floor(phase), 0.29f, 0.05f);   // just past the furthest
        }
    }
    EXPECT_EQ(n, 10);
}

TEST(Sound, RunningWindsHimAndStandingBringsItBack) {
    const float dt = 1.0f / 60;
    Breath b;
    auto breathe = [&](float sec, float speed, float hurt) {
        int n = 0;
        for (float t = 0; t < sec; t += dt) n += b.update(dt, speed, RUN_SPEED, hurt, false) != Breath::None;
        return n;
    };
    EXPECT_EQ(breathe(10, WALK_SPEED, 0), 0);        // a walk: nothing to hear
    breathe(12, RUN_SPEED, 0);
    const int winded = breathe(4, RUN_SPEED, 0);
    EXPECT_GE(winded, 4);
    EXPECT_GT(b.level(0), 0.7f);
    breathe(14, 0, 0);
    EXPECT_EQ(breathe(6, 0, 0), 0);                  // got it back
    EXPECT_GE(breathe(8, 0, 1), 3);                  // badly hurt: he never does
    EXPECT_EQ(b.update(dt, RUN_SPEED, RUN_SPEED, 1, true), Breath::None);   // aiming, he holds it
}

TEST(Sound, ABreathGoesInBeforeItComesOut) {
    Breath b;
    Breath::Now last = Breath::Out;
    for (int i = 0; i < 60 * 30; ++i) {
        const Breath::Now n = b.update(1.0f / 60, RUN_SPEED, RUN_SPEED, 0.5f, false);
        if (n == Breath::None) continue;
        EXPECT_NE(n, last);
        last = n;
    }
}

TEST(Sound, TheTellAlwaysSoundsAndNothingFollowsADeath) {
    Throat t;
    EXPECT_TRUE(t.may(Cue::Idle));
    t.say(Cue::Idle, 2);
    EXPECT_FALSE(t.may(Cue::Idle));
    EXPECT_TRUE(t.may(Cue::Alert));      // it has seen him: the groan stops
    t.say(Cue::Alert, 1.3f);
    EXPECT_FALSE(t.may(Cue::Idle));
    EXPECT_TRUE(t.may(Cue::Windup));
    t.say(Cue::Windup, 0.85f);
    EXPECT_FALSE(t.may(Cue::Idle));
    EXPECT_FALSE(t.may(Cue::Alert));
    EXPECT_TRUE(t.may(Cue::Attack));
    t.tick(0.5f);
    EXPECT_TRUE(t.may(Cue::Hurt));       // hit halfway through it: that's what's heard
    t.say(Cue::Hurt, 0.6f);
    EXPECT_FALSE(t.may(Cue::Hurt));      // not a stutter
    t.tick(0.25f);
    EXPECT_TRUE(t.may(Cue::Hurt));
    t.say(Cue::Death, 3);
    for (Cue c : {Cue::Idle, Cue::Alert, Cue::Hurt, Cue::Attack, Cue::Windup, Cue::Death}) EXPECT_FALSE(t.may(c));
}
