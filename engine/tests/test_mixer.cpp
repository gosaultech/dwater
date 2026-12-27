// damned_waters/engine/tests/test_mixer.cpp
// Purpose: GoogleTest suite for the mixing desk (dw/mixer.hpp), with no sound card: distance and
// direction, who gives way at the voice limit, a voice starting on its very sample, one voice per
// throat, ducking, the reverb dying away as the space says, and nothing ever over the ceiling.
#include <gtest/gtest.h>

#include <memory>

#include "dw/mixer.hpp"

using namespace dw::mix;

namespace {
Clip tone(float hz, float sec, float level, int channels = 1) {
    Clip c;
    c.channels = channels;
    c.rate = 44100;
    for (int i = 0; i < int(sec * 44100); ++i)
        for (int ch = 0; ch < channels; ++ch) c.pcm.push_back(int16_t(level * 32767 * std::sin(6.2831853f * hz * float(i) / 44100)));
    return c;
}
Clip block(float sec, float level) {   // (a flat step: its first sample is its level)
    Clip c;
    c.pcm.assign(size_t(sec * 44100), int16_t(level * 32767));
    return c;
}
std::vector<float> run(Mixer& m, float sec, int ask = 240) {
    std::vector<float> out(size_t(sec * RATE) * 2);
    for (size_t at = 0; at < out.size(); at += size_t(ask) * 2) m.mix(out.data() + at, int(std::min(size_t(ask), (out.size() - at) / 2)));
    return out;
}
float rms(const std::vector<float>& x, float from, float to, int ch = -1) {
    double s = 0;
    int n = 0;
    for (size_t i = size_t(from * RATE); i < size_t(to * RATE); ++i)
        for (int c = 0; c < 2; ++c)
            if (ch < 0 || c == ch) { s += double(x[i * 2 + size_t(c)]) * x[i * 2 + size_t(c)]; ++n; }
    return float(std::sqrt(s / std::max(n, 1)));
}
Play of(const Clip& c, float gain = 1) {
    Play p;
    p.clip = &c;
    p.gain = gain;
    p.send = 0;
    return p;
}
constexpr float LATE = 63;   // frames: the limiter looks this far ahead
}  // namespace

TEST(Mixer, FurtherOffIsQuieterDullerAndMoreOfItIsTheRoom) {
    const Vec ear{0, 1.6f, 0}, right{1, 0, 0};
    float last = 2, last_cut = 1e9f, last_ratio = 0;
    for (float d : {1.0f, 2.0f, 4.0f, 8.0f, 16.0f}) {
        const Heard h = heard({0, 1.6f, -d}, ear, right, 0);
        const float level = std::hypot(h.left, h.right);
        EXPECT_LE(level, last) << d;
        EXPECT_LE(h.cutoff, last_cut) << d;
        EXPECT_GE(h.send / level, last_ratio) << d;
        last = level;
        last_cut = h.cutoff;
        last_ratio = h.send / level;
    }
    EXPECT_NEAR(std::hypot(heard({0, 1.6f, -1}, ear, right, 0).left, heard({0, 1.6f, -1}, ear, right, 0).right), 1.0f, 1e-3f);   // close by: as recorded
    EXPECT_GT(last, 0.05f);   // the far end of a street, and still there
}

TEST(Mixer, ASoundSitsWhereItIs) {
    const Vec ear{0, 1.6f, 0}, right{1, 0, 0};
    const Heard r = heard({4, 1.6f, 0}, ear, right, 0), l = heard({-4, 1.6f, 0}, ear, right, 0), ahead = heard({0, 1.6f, -4}, ear, right, 0);
    EXPECT_GT(r.right, r.left * 2);
    EXPECT_NEAR(r.right, l.left, 1e-5f);
    EXPECT_NEAR(ahead.left, ahead.right, 1e-5f);
    EXPECT_GT(r.left, 0.1f * r.right);                                     // never in one ear only
    EXPECT_NEAR(std::hypot(r.left, r.right), std::hypot(ahead.left, ahead.right), 1e-4f);   // the same power wherever it sits
    const Heard on_him = heard({0.05f, 1.6f, 0}, ear, right, 0);
    EXPECT_NEAR(on_him.left, on_him.right, 0.15f);                         // right on top of him: in the middle, no jumping about
}

TEST(Mixer, ThroughADoorOnlyTheLowEndComes) {
    const Vec ear{}, right{1, 0, 0};
    const Heard open = heard({0, 0, -3}, ear, right, 0), shut = heard({0, 0, -3}, ear, right, 0.75f);
    EXPECT_LT(shut.cutoff, 2500);
    EXPECT_GT(open.cutoff, 12000);
    EXPECT_LT(shut.left, open.left);
    EXPECT_GT(shut.left, open.left * 0.3f);
}

TEST(Mixer, TheLeastImportantGivesWayAndThenTheOneNearestItsEnd) {
    Standing v[4] = {{true, 5, 0.9f}, {true, 1, 0.2f}, {true, 1, 0.8f}, {true, 3, 0.99f}};
    EXPECT_EQ(gives_way(v, 4, 2), 2);
    EXPECT_EQ(gives_way(v, 4, 0), -1);   // a drip never pushes out a voice
    v[1].on = v[2].on = false;
    EXPECT_EQ(gives_way(v, 4, 5), 3);
    EXPECT_EQ(gives_way(v, 4, 2), -1);
}

TEST(Mixer, NeverMoreThanTheLimitAndAShotAlwaysGetsIn) {
    auto m = std::make_unique<Mixer>();
    const Clip drip = tone(900, 2, 0.005f), shot = tone(200, 1, 0.5f);
    for (int i = 0; i < 90; ++i) { Play p = of(drip); p.priority = 1; m->play(p); }
    run(*m, 0.05f);
    EXPECT_LE(m->playing(), VOICES);
    const float before = rms(run(*m, 0.1f), 0.02f, 0.1f);
    Play p = of(shot);
    p.priority = 5;
    m->play(p);
    EXPECT_GT(rms(run(*m, 0.1f), 0.02f, 0.1f), before * 1.2f);
    EXPECT_LE(m->playing(), VOICES + 1);
}

TEST(Mixer, ALayerStartsOnItsVerySample) {
    const Clip step = block(0.1f, 0.5f);
    for (int delay : {0, 1, 63, 64, 333, 1000}) {
        auto m = std::make_unique<Mixer>();
        Play p = of(step);
        p.delay = delay;
        m->play(p);
        const auto out = run(*m, 0.1f, 97);   // (whatever the card asks for at a time)
        size_t first = 0;
        while (first < out.size() / 2 && std::fabs(out[first * 2]) < 0.1f) ++first;
        EXPECT_NEAR(float(first), float(delay) + LATE, 1.0f) << delay;
    }
}

TEST(Mixer, OneThroatOneVoice) {
    auto m = std::make_unique<Mixer>();
    const Clip groan = tone(110, 3, 0.3f), roar = tone(170, 3, 0.3f);
    Play a = of(groan), b = of(roar);
    a.throat = b.throat = 7;
    m->play(a);
    run(*m, 0.2f);
    m->play(b);
    run(*m, 0.2f);
    EXPECT_EQ(m->playing(), 1);
    Play c = of(groan);
    c.throat = 8;                         // another's
    m->play(c);
    run(*m, 0.1f);
    EXPECT_EQ(m->playing(), 2);
}

TEST(Mixer, TheAmbienceDucksUnderAShotAndComesBack) {
    auto m = std::make_unique<Mixer>();
    const Clip rain = tone(400, 1, 0.2f);
    m->ambience(&rain, 1, 0.05f);
    run(*m, 0.5f);
    const float before = rms(run(*m, 0.2f), 0, 0.2f);
    m->duck(Bus::Ambience, 12, 0.1f, 0.4f);
    const auto out = run(*m, 2.0f);
    EXPECT_NEAR(rms(out, 0.02f, 0.09f), before * db(-12), before * 0.05f);
    EXPECT_GT(rms(out, 0.5f, 0.6f), rms(out, 0.15f, 0.25f));
    EXPECT_NEAR(rms(out, 1.8f, 2.0f), before, before * 0.05f);
}

TEST(Mixer, NothingEverClips) {
    auto m = std::make_unique<Mixer>();
    std::vector<Clip> loud;
    for (int i = 0; i < 12; ++i) loud.push_back(tone(60.0f + 170.0f * float(i), 0.8f, 0.95f, 1 + i % 2));
    for (int k = 0; k < 3; ++k)
        for (const Clip& c : loud) { Play p = of(c); p.send = 0.5f; p.bus = Bus(k); p.delay = k * 3000; m->play(p); }
    m->space(Space::Tunnel);
    const auto out = run(*m, 2.0f, 171);
    float peak = 0;
    for (float v : out) { ASSERT_TRUE(std::isfinite(v)); peak = std::max(peak, std::fabs(v)); }
    EXPECT_LE(peak, CEILING + 1e-6f);
    EXPECT_GT(peak, CEILING * 0.9f);
    EXPECT_LT(m->reduction(), 0.5f);   // (it had plenty to do)
}

TEST(Mixer, AQuietSoundGoesThroughUntouched) {
    auto m = std::make_unique<Mixer>();
    const Clip c = tone(440, 1, 0.25f);
    m->play(of(c));
    const auto out = run(*m, 0.5f);
    EXPECT_NEAR(rms(out, 0.1f, 0.4f), 0.25f / std::sqrt(2.0f) * 0.7071f, 0.002f);   // in the middle: each side 3 dB down
    EXPECT_FLOAT_EQ(m->reduction(), 1.0f);
}

TEST(Mixer, EverySpaceRingsAsLongAsItSaysAndThenStops) {
    for (int s = 0; s < SPACES; ++s) {
        auto m = std::make_unique<Mixer>();
        m->space(Space(s));
        run(*m, 0.3f);
        const Clip clap = tone(500, 0.02f, 0.5f);
        Play p = of(clap);
        p.send = 1;
        m->play(p);
        const auto out = run(*m, 6.0f);
        const float t60 = space_sound(Space(s)).t60_low, a = rms(out, 0.35f, 0.45f);
        const float b = rms(out, 0.35f + t60 * 0.5f, 0.45f + t60 * 0.5f);   // half its time later: 30 dB down, give or take
        EXPECT_GT(a, 1e-6f) << s;
        EXPECT_NEAR(20 * std::log10(b / a), -30, 9) << s;
        EXPECT_LT(rms(out, 5.8f, 6.0f), 1e-3f) << s;
    }
    EXPECT_GT(space_sound(Space::Vast).t60_low, space_sound(Space::Hall).t60_low);
    EXPECT_GT(space_sound(Space::Hall).t60_low, space_sound(Space::Small).t60_low);
}

TEST(Mixer, ASoundGoesWithWhoeverMakesIt) {
    auto m = std::make_unique<Mixer>();
    const Clip c = tone(300, 3, 0.3f);
    m->listen({0, 0, 0}, {1, 0, 0});
    Play p = of(c);
    p.placed = true;
    p.owner = 3;
    p.at = {-4, 0, 0};
    m->play(p);
    const auto a = run(*m, 0.3f);
    EXPECT_GT(rms(a, 0.1f, 0.3f, 0), 1.5f * rms(a, 0.1f, 0.3f, 1));
    m->move(3, {4, 0, 0}, 0);
    const auto b = run(*m, 0.3f);
    EXPECT_GT(rms(b, 0.1f, 0.3f, 1), 1.5f * rms(b, 0.1f, 0.3f, 0));
}

TEST(Mixer, ABadFileIsRefused) {
    Clip c;
    EXPECT_FALSE(load_wav("/nowhere/at_all.wav", c));
    EXPECT_FALSE(load_wav(__FILE__, c));
    EXPECT_EQ(c.frames(), 0);
}
