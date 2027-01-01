// damned_waters/engine/src/face.cpp
// Purpose: see face.hpp: which strings each feeling pulls, how fast, and where he looks.
#include "dw/face.hpp"

#include <algorithm>
#include <cmath>

namespace dw::face {
namespace {
struct Pull { Move m; float k; };
template <size_t N>
Weights of(const Pull (&p)[N]) {
    Weights w{};
    for (const Pull& q : p) w[size_t(q.m)] = q.k;
    return w;
}
float ease(float v, float to, float dt, float seconds) { return v + (to - v) * (1 - std::exp(-dt / std::max(seconds, 1e-3f))); }
// How long each feeling takes to come on and to wear off (s).
constexpr float COMES[MOODS] = {0.5f, 0.04f, 0.10f, 0.13f, 0.30f, 0.35f, 0.25f, 0.8f, 0.45f, 0.45f, 0.45f};
constexpr float GOES[MOODS] = {0.5f, 0.55f, 0.9f, 0.40f, 0.60f, 0.45f, 1.30f, 1.5f, 0.55f, 0.55f, 0.55f};
}  // namespace

const Weights& at_rest() {
    static const Weights w = of({{BROW_DOWN_L, .06f}, {BROW_DOWN_R, .10f}, {SQUINT_L, .04f}, {SQUINT_R, .07f}, {LIPS_PRESS, .03f}, {SMILE_R, .06f}, {SMILE_L, .02f}, {NOSTRILS, .08f}});
    return w;
}

// A feeling is told by the mouth as much as by the eyes; and no two corners of a mouth do quite the same.
const Weights& look_of(Mood m) {
    static const std::array<Weights, MOODS> T = {
        of({{LID_SHUT_L, .45f}, {LID_SHUT_R, .55f}, {LIPS_PART, .8f}, {MOUTH_OPEN, .16f}, {FROWN_L, .3f}, {FROWN_R, .4f}}),                                                                   // dead
        of({{BROW_DOWN_L, .85f}, {BROW_DOWN_R, .95f}, {LID_SHUT_L, .95f}, {LID_SHUT_R, 1.f}, {NOSE_WRINKLE, .7f}, {MOUTH_OPEN, .16f}, {LIPS_PART, .6f}, {SNARL_L, .35f}, {SNARL_R, .55f}, {GRIMACE, 1.f}, {ASIDE, .2f}, {NECK_TENSE, .8f}}),
        of({{BROW_IN_UP_L, 1.f}, {BROW_IN_UP_R, .9f}, {BROW_UP_L, .35f}, {BROW_UP_R, .3f}, {LID_WIDE_L, .75f}, {LID_WIDE_R, .75f}, {NOSTRILS, .8f}, {MOUTH_OPEN, .22f}, {LIPS_PART, .7f}, {GRIMACE, .7f}, {FROWN_L, .35f}, {FROWN_R, .25f}, {NECK_TENSE, .9f}}),
        of({{BROW_DOWN_L, .70f}, {BROW_DOWN_R, .55f}, {SQUINT_L, .85f}, {SQUINT_R, .35f}, {NOSE_WRINKLE, .12f}, {NOSTRILS, .4f}, {LIPS_PRESS, .95f}, {GRIMACE, .35f}, {FROWN_L, .50f}, {FROWN_R, .30f}, {NECK_TENSE, .3f}}),   // (the left eye narrows: the right one is on the sights)
        of({{BROW_DOWN_L, .75f}, {BROW_DOWN_R, .8f}, {SQUINT_L, .35f}, {SQUINT_R, .35f}, {NOSTRILS, .7f}, {MOUTH_OPEN, .13f}, {LIPS_PART, .6f}, {GRIMACE, .12f}, {FROWN_L, .22f}, {FROWN_R, .28f}, {PUCKER, .10f}, {NECK_TENSE, .45f}}),
        of({{BROW_DOWN_L, .3f}, {BROW_DOWN_R, .25f}, {BROW_IN_UP_L, .2f}, {BROW_IN_UP_R, .2f}, {SQUINT_L, .35f}, {SQUINT_R, .35f}, {PUCKER, .35f}, {LIPS_PART, .3f}}),
        of({{BROW_DOWN_L, .3f}, {BROW_DOWN_R, .25f}, {BROW_IN_UP_L, .55f}, {BROW_IN_UP_R, .5f}, {LID_WIDE_L, .65f}, {LID_WIDE_R, .65f}, {NOSTRILS, .45f}, {LIPS_PART, .55f}, {MOUTH_OPEN, .07f}, {GRIMACE, .4f}, {FROWN_L, .3f}, {FROWN_R, .2f}, {NECK_TENSE, .35f}}),
        of({{BROW_IN_UP_L, .65f}, {BROW_IN_UP_R, .55f}, {BROW_DOWN_L, .15f}, {BROW_DOWN_R, .2f}, {LID_SHUT_L, .16f}, {LID_SHUT_R, .2f}, {MOUTH_OPEN, .12f}, {LIPS_PART, .6f}, {GRIMACE, .2f}, {FROWN_L, .55f}, {FROWN_R, .7f}, {NOSTRILS, .4f}}),
        of({{BROW_IN_UP_L, .45f}, {BROW_IN_UP_R, .35f}, {BROW_UP_L, .6f}, {BROW_UP_R, .4f}, {LID_WIDE_L, .28f}, {LID_WIDE_R, .28f}, {LIPS_PART, .6f}, {MOUTH_OPEN, .07f}, {SMILE_L, .10f}, {SMILE_R, .22f}}),
        of({{BROW_DOWN_L, .35f}, {BROW_UP_R, .8f}, {SQUINT_L, .45f}, {LIPS_PRESS, .55f}, {SMILE_R, .62f}, {FROWN_L, .45f}, {ASIDE, .7f}}),
        of({{BROW_DOWN_L, .4f}, {BROW_DOWN_R, .35f}, {BROW_IN_UP_L, .15f}, {SQUINT_L, .4f}, {SQUINT_R, .4f}, {PUCKER, .12f}, {LIPS_PRESS, .5f}, {FROWN_R, .3f}, {ASIDE, .3f}, {NOSTRILS, .15f}}),
    };
    return T[size_t(m)];
}

// Between feelings a mouth purses, swallows, bites its lip, lets out a breath, pulls at one corner; reading, it follows the words.
void Face::mouth(float dt, const Cue& c, Weights& w) {
    next_habit_ -= dt;
    if (habit_ == NONE && next_habit_ <= 0 && !held_ && !c.dead) {
        const float r = rnd();
        habit_ = c.reading ? SPEAK : c.aiming ? (r < 0.6f ? PURSE : SWALLOW) : r < 0.26f ? CORNER : r < 0.48f ? SIGH : r < 0.68f ? PURSE : r < 0.84f ? BITE : SWALLOW;
        habit_t_ = 0, side_ = rnd() < 0.5f ? 1.0f : 0.0f;
        habit_for_ = habit_ == SIGH ? between(1.0f, 1.6f) : habit_ == SWALLOW ? 0.7f : habit_ == SPEAK ? between(1.2f, 2.6f) : between(0.6f, 1.5f);
    }
    if (habit_ == NONE) return;
    habit_t_ += dt;
    const float u = habit_t_ / habit_for_, rise = std::min(1.0f, std::min(habit_t_, habit_for_ - habit_t_) / 0.18f), k = std::max(0.0f, rise * rise * (3 - 2 * rise)) * (1 - mood_[PAIN]) * (1 - 0.7f * mood_[FEAR]);
    switch (habit_) {
        case PURSE: w[LIPS_PRESS] += 0.55f * k, w[PUCKER] += 0.14f * k; break;
        case SIGH: w[LIPS_PART] += 0.65f * k, w[MOUTH_OPEN] += 0.07f * k, w[NOSTRILS] += 0.25f * k; break;
        case SWALLOW: w[LIPS_PRESS] += 0.7f * k, w[NECK_TENSE] += 0.6f * k, w[FROWN_L] += 0.2f * k, w[FROWN_R] += 0.2f * k; break;
        case CORNER: w[SMILE_L] += 0.42f * k * (1 - side_), w[SMILE_R] += 0.42f * k * side_, w[LIPS_PRESS] += 0.25f * k; break;
        case BITE: w[LIPS_PRESS] += 0.9f * k, w[FROWN_L] += 0.35f * k * side_, w[FROWN_R] += 0.35f * k * (1 - side_), w[ASIDE] += 0.4f * k; break;
        case SPEAK: {   // (under his breath)
            const float s = 0.5f + 0.5f * std::sin(habit_t_ * 17.0f) * std::sin(habit_t_ * 6.1f + 1);
            w[LIPS_PART] += 0.5f * s * k, w[MOUTH_OPEN] += 0.055f * s * k, w[PUCKER] += 0.35f * (1 - s) * k;
            break;
        }
        default: break;
    }
    if (u >= 1) habit_ = NONE, next_habit_ = c.reading ? between(0.2f, 0.8f) : c.aiming ? between(2.0f, 5.0f) : between(0.7f, 2.8f);
}

float Face::rnd() {
    rng_ ^= rng_ << 13, rng_ ^= rng_ >> 17, rng_ ^= rng_ << 5;
    return float(rng_ >> 8) / 16777216.0f;
}

void Face::update(float dt, const Cue& c) {
    // What he feels.
    if (!held_) {
        if (c.struck) wince_ = 0.7f;
        if (c.fired) squeeze_ = 1.0f;                                          // the shot: his eyes shut on it, whatever he means to do
        if (c.danger > 0.75f || c.grabbed) scared_ = 1.2f;
        wince_ = std::max(0.0f, wince_ - dt), scared_ = std::max(0.0f, scared_ - dt);
        next_mind_ -= dt;
        if (next_mind_ <= 0) {                                                  // as he goes about: he wonders, he doubts, he looks closer
            const float r = rnd();
            mind_ = r < 0.45f ? WONDER : r < 0.65f ? DOUBT : INTENT;
            mind_k_ = between(0.55f, 1.0f), next_mind_ = between(2.4f, 5.5f);
        }
        std::array<float, MOODS> to{};
        const bool busy = c.aiming || c.reloading;
        const float calm = (1 - std::min(1.0f, c.danger * 1.6f)) * (1 - 0.8f * c.effort);
        to[DEAD] = c.dead ? 1.0f : 0.0f;
        to[PAIN] = wince_ > 0 ? 1.0f : 0.0f;
        to[FEAR] = (c.grabbed ? 1.0f : scared_ > 0 ? (busy ? 0.35f : 0.8f) : 0.0f) * (1 - std::clamp(c.fight, 0.0f, 1.0f));
        to[FOCUS] = c.aiming ? 1.0f : c.reloading ? 0.7f : 0.0f;
        to[STRAIN] = c.effort;
        to[READ] = c.reading ? 1.0f : 0.0f;
        to[WARY] = busy ? 0.0f : std::min(1.0f, c.danger * 1.7f);
        to[WORN] = c.hurt * 0.9f;
        if (!busy && !c.reading) to[size_t(mind_)] = calm * mind_k_;
        for (size_t i = 0; i < MOODS; ++i) mood_[i] = ease(mood_[i], to[i], dt, to[i] > mood_[i] ? COMES[i] : GOES[i]);
    }
    // The strongest has first say; the rest share what it leaves, and last of all his own quiet face.
    Weights w{};
    float left = 1;
    for (size_t i = 0; i < MOODS; ++i) {
        const float k = mood_[i] * left;
        for (size_t m = 0; m < MOVES; ++m) w[m] += look_of(Mood(i))[m] * k;
        left -= k;
    }
    for (size_t m = 0; m < MOVES; ++m) w[m] += at_rest()[m] * left;
    const float dead = mood_[DEAD];

    // Nothing in a living face keeps still: each part of it wanders a little about where it is.
    next_drift_ -= dt;
    if (next_drift_ <= 0) {
        next_drift_ = between(0.5f, 1.6f);
        for (int m : {BROW_DOWN_L, BROW_DOWN_R, BROW_IN_UP_L, BROW_IN_UP_R, BROW_UP_L, BROW_UP_R, SQUINT_L, SQUINT_R, LIPS_PRESS, LIPS_PART, FROWN_L, FROWN_R, SMILE_L, SMILE_R}) drift_to_[size_t(m)] = between(-0.07f, 0.12f);
    }
    for (size_t m = 0; m < MOVES; ++m) {
        drift_[m] = ease(drift_[m], drift_to_[m], dt, 0.35f);
        w[m] += drift_[m] * (1 - dead);
    }

    // Breath: slow and through the nose, or fast and through the mouth.
    const float work = std::max({c.effort, 0.75f * mood_[FEAR], 0.55f * mood_[WORN], 0.35f * mood_[WARY]});
    breath_ += dt * (0.24f + 0.55f * work);
    breath_ -= std::floor(breath_);
    const float in = 0.5f - 0.5f * std::cos(breath_ * 6.2831853f);
    w[NOSTRILS] += (0.10f + 0.35f * work) * in * (1 - dead);
    w[MOUTH_OPEN] += 0.11f * work * in * (1 - dead);
    w[LIPS_PART] += 0.25f * work * in * (1 - dead);
    mouth(dt, c, w);
    w[MOUTH_OPEN] += 0.55f * c.cry, w[LIPS_PART] += 0.5f * c.cry, w[NECK_TENSE] += 0.6f * c.cry;
    w[NECK_TENSE] += 0.25f * work * in * (1 - dead);

    // Where he looks. What matters to him, or what might: his eyes hop from one thing to the next, and his head comes after.
    next_glance_ -= dt;
    const bool ahead = c.effort > 0.6f;
    if (next_glance_ <= 0) {
        next_glance_ = ahead ? between(0.8f, 1.8f) : c.keen ? between(0.35f, 1.1f) : between(0.7f, 2.6f);
        const float wide = c.keen ? 0.035f : ahead ? 0.10f : 0.62f * (1 - 0.5f * mood_[WORN]);
        const Look was = glance_;
        glance_ = {between(-wide, wide), between(-wide * 0.42f, wide * 0.30f)};
        if (c.sees && !c.keen && rnd() < 0.3f) glance_ = {between(-0.6f, 0.6f), between(-0.2f, 0.1f)};
        if (std::fabs(glance_.yaw - was.yaw) > 0.35f && rnd() < 0.5f && !c.keen) next_blink_ = std::min(next_blink_, 0.02f);       // (people blink as their eyes cross a room)
    }
    Look to = c.sees ? Look{c.at.yaw + glance_.yaw * (c.keen ? 1.0f : 0.25f), c.at.pitch + glance_.pitch * (c.keen ? 1.0f : 0.25f)} : glance_;
    if (c.aiming) to = c.keen ? to : Look{0, 0};
    if (ahead) to = {std::clamp(to.yaw, -0.35f, 0.35f), std::clamp(to.pitch, -0.2f, 0.2f)};
    to = {std::clamp(to.yaw, -1.15f, 1.15f), std::clamp(to.pitch, -0.6f, 0.45f)};
    if (c.dead) to = {0, -0.1f};
    // (Running he looks where he runs: his eyes may stray, his head stays square on his shoulders.)
    const float run = std::clamp((c.effort - 0.3f) / 0.4f, 0.0f, 1.0f), share = c.aiming || c.reloading ? 0.0f : 0.68f * (1 - 0.92f * run), turn = c.keen ? 0.16f : 0.30f;                                      // (aiming, the pose has put his head behind the sights)
    head_.yaw = ease(head_.yaw, to.yaw * share, dt, turn);
    head_.pitch = ease(head_.pitch, to.pitch * share, dt, turn);
    const Look e{std::clamp(to.yaw - head_.yaw, -0.62f, 0.62f), std::clamp(to.pitch - head_.pitch, -0.42f, 0.36f)};
    eyes_.yaw = ease(eyes_.yaw, e.yaw, dt, 0.028f);
    eyes_.pitch = ease(eyes_.pitch, e.pitch, dt, 0.028f);
    // The lids go with the eyes: down with a look down, up with a look up.
    const float down = std::clamp(-eyes_.pitch / 0.42f, 0.0f, 1.0f), up = std::clamp(eyes_.pitch / 0.36f, 0.0f, 1.0f);
    for (int s : {0, 1}) { w[size_t(LID_SHUT_L + s)] += 0.34f * down; w[size_t(LID_WIDE_L + s)] += 0.35f * up; }

    // Blinks: shut in a fifteenth of a second, open again in a seventh; seldom with the gun up, often when it's bad.
    next_blink_ -= dt;
    if (blink_ < 0 && next_blink_ <= 0 && dead < 0.5f && !held_) {
        blink_ = 0;
        if (again_ > 0) --again_;
        else if (rnd() < 0.14f) again_ = 1;
        next_blink_ = again_ > 0 ? 0.26f : c.aiming ? between(4.5f, 8.0f) : mood_[FEAR] > 0.4f ? between(0.7f, 2.2f) : between(1.8f, 5.0f);
    }
    float shut = 0;
    if (blink_ >= 0) {
        blink_ += dt;
        shut = blink_ < 0.065f ? blink_ / 0.065f : 1 - (blink_ - 0.065f) / 0.14f;
        if (shut <= 0) blink_ = -1, shut = 0;
    }
    squeeze_ = std::max(0.0f, squeeze_ - dt / 0.16f);
    const float jolt = squeeze_ * squeeze_;
    w[BROW_DOWN_L] += 0.3f * jolt, w[BROW_DOWN_R] += 0.3f * jolt, w[NOSE_WRINKLE] += 0.35f * jolt, w[GRIMACE] += 0.7f * jolt, w[LIPS_PART] += 0.5f * jolt, w[SNARL_L] += 0.3f * jolt, w[SNARL_R] += 0.45f * jolt;
    for (int s : {0, 1}) {
        float& lid = w[size_t(LID_SHUT_L + s)];
        lid = std::max({lid, shut, 0.7f * jolt});
        w[size_t(LID_WIDE_L + s)] *= 1 - std::min(1.0f, lid);              // (a lid can't be wide and shut)
        w[size_t(SQUINT_L + s)] *= 1 - 0.7f * std::min(1.0f, lid);
    }
    for (size_t m = 0; m < MOVES; ++m) w_[m] = std::clamp(w[m] + pulled_[m], 0.0f, m >= LID_WIDE_L ? 1.2f : 1.05f);
}

}  // namespace dw::face
