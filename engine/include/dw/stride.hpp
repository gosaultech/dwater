// damned_waters/engine/include/dw/stride.hpp
// Purpose: what the upper half of him does while he stands, sneaks, walks, runs and aims. His legs, hips and spine are motion capture
// (dw/mocap.hpp); above that he used to be held still round his gun, and a man who runs with a frozen chest looks like a toy pushed along.
// So, whatever he holds:
//  - his shoulders turn against his hips, his chest dips and tips as each foot takes his weight, and his head undoes most of it;
//  - his shoulders themselves ride up and down, and forward and back, with the stride and with his breath (harder after a run);
//  - a gun in both hands has weight: it swings across him with his shoulders, drops a moment after he lands, and drags behind when he
//    sets off, brakes or turns. Both hands stay on it, always: the elbows follow the gun, which is where the life in his arms comes from;
//  - with empty hands his arms swing free, each with the other side's leg.
// All of it reads the phase that drives his feet, so it can't fall out of step. Added on top of the pose, after its easing (an eased swing
// is a late and a small one). Pure, unit-tested (tests/test_stride.cpp).
//
// ELI5: a full mug of tea. Walk with it and your hands never let go, but your elbows, shoulders and chest are busy the whole time.
#ifndef DW_STRIDE_HPP
#define DW_STRIDE_HPP
#include <raylib.h>

#include <algorithm>
#include <cmath>

namespace dw::stride {

constexpr float TAU = 6.2831853f;
// `phase` is of the loop his feet are at (0: he stands on the left one); the left leg is furthest forward here, the right half a loop on.
constexpr float LEFT_FORE = 0.70f;

struct Gait {                // how much of each it is (0..1; all 0: he stands)
    float sneak = 0, walk = 0, run = 0;
    // The same amounts for any speed (m/s).
    static Gait at(float speed, float sneak_speed, float walk_speed, float run_speed) {
        const float s = std::clamp(speed / sneak_speed, 0.0f, 1.0f), w = std::clamp((speed - sneak_speed) / (walk_speed - sneak_speed), 0.0f, 1.0f),
                    r = std::clamp((speed - walk_speed) / (run_speed - walk_speed), 0.0f, 1.0f);
        return {s - w, w - r, r};
    }
    float mix(float a, float b, float c) const { return a * sneak + b * walk + c * run; }
};

// What it adds. Angles (rad) in the rig's own sense: x + swings an arm forward, folds an elbow, bows a back backward; y + to his left;
// z + tips him to his left. Lifts (m; x to his right, y up, z behind him) move a shoulder itself.
struct Upper {
    Vector3 spine{}, chest{}, neck{}, head{};
    Vector3 lift_l{}, lift_r{};
    Vector3 gun_shift{}, gun_turn{};              // a gun in both hands, in his chest's frame: where to, and turned about its grip (pitch, yaw, roll)
};

// A breath, 0 out .. 1 in: in quicker than out, a rest at the bottom.
inline float breath(float t) {
    t -= std::floor(t);
    const float in = 0.42f;
    const float k = t < in ? t / in : std::max(0.0f, 1.0f - (t - in) / (0.93f - in));
    return k * k * (3 - 2 * k);
}

// `air`: where he is in a breath (loops). `spent`: how out of breath he is (0..1). `aiming`: 0..1, the gun up: what moves is held small.
inline Upper upper(float phase, const Gait& g, float air, float spent, float aiming) {
    Upper u;
    const float calm = 1 - 0.72f * aiming;
    const float cross = std::cos(TAU * (phase - LEFT_FORE)) * calm;                  // + the right shoulder forward (the left leg is)
    const float late = std::cos(TAU * (phase - LEFT_FORE - 0.045f)) * calm;          // the same for what hangs on the end of it
    const float land = std::cos(2 * TAU * (phase - 0.03f)) * calm;                   // twice a loop: + as a foot takes his weight
    const float after = std::cos(2 * TAU * (phase - 0.115f)) * calm;                 // a moment later
    const float over = std::cos(TAU * phase) * calm;                                 // + his weight on the left foot
    const float twist = g.mix(0.045f, 0.105f, 0.225f), dip = g.mix(0.008f, 0.020f, 0.055f), tip = g.mix(0.014f, 0.030f, 0.050f);
    const float in = breath(air) - 0.4f, deep = 0.35f + 0.65f * spent;
    u.spine = {-0.45f * dip * land, 0.40f * twist * cross, 0.45f * tip * over};
    u.chest = {-0.55f * dip * land + 0.030f * deep * in, 0.60f * twist * late, 0.55f * tip * over};
    u.neck = {0.45f * dip * land - 0.014f * deep * in, -0.50f * twist * late, -0.45f * tip * over};
    u.head = {0.40f * dip * land - 0.010f * deep * in, -0.42f * twist * late, -0.40f * tip * over};
    // Shoulders: up on a breath; down as he lands, the one over the standing foot most; forward and back past what his ribs turn.
    const float up = 0.0085f * deep * in * calm - g.mix(0.001f, 0.003f, 0.008f) * after, fore = g.mix(0.002f, 0.006f, 0.014f) * late, lean = g.mix(0.001f, 0.003f, 0.006f) * over;
    u.lift_r = {0, up + lean, -fore};
    u.lift_l = {0, up - lean, fore};
    // The gun: across him and back, once a loop, toward the side that is swinging back; down and up twice, a moment behind his feet.
    const float swing = g.mix(0.008f, 0.020f, 0.046f), drop = g.mix(0.003f, 0.009f, 0.024f);
    u.gun_shift = {-swing * late, -drop * after + 0.006f * deep * in * calm, 0.45f * drop * land};
    u.gun_turn = {-g.mix(0.010f, 0.030f, 0.085f) * after, g.mix(0.015f, 0.045f, 0.115f) * late, g.mix(0.010f, 0.040f, 0.100f) * late};
    return u;
}

// His arms with nothing in them: where they hang at this pace, and how they swing. Angles (rad): shoulder, elbow, wrist.
struct Arm { Vector3 sho{}, elb{}, wri{}; };
inline Arm free_arm(float phase, const Gait& g, bool right, float air, float spent) {
    const float side = right ? 1.0f : -1.0f, still = std::clamp(1 - g.sneak - g.walk - g.run, 0.0f, 1.0f);
    const float fore = std::cos(TAU * (phase - LEFT_FORE - 0.02f)) * side;            // + this arm forward
    const float fold = std::cos(TAU * (phase - LEFT_FORE - 0.075f)) * side;           // (the forearm trails the upper arm)
    const float land = std::cos(2 * TAU * (phase - 0.09f));
    const float reach = g.mix(0.10f, 0.36f, 0.58f), in = (breath(air) - 0.4f) * (0.35f + 0.65f * spent);
    Arm a;
    // Hanging: a little in front of him and off his hips; sneaking, held in and ready; running, elbows square and drawn back.
    const float hang = 0.05f * still + g.mix(0.16f, -0.02f, -0.30f), out = 0.10f * still + g.mix(0.17f, 0.11f, 0.17f), bent = 0.30f * still + g.mix(0.85f, 0.42f, 1.74f);
    a.sho = {hang + reach * (fore > 0 ? 1.0f : 0.86f) * fore, side * g.mix(0.03f, 0.08f, 0.16f) * fore + side * g.mix(0.10f, 0.06f, 0.10f), -side * (out + 0.02f * in + g.mix(0, 0.01f, 0.03f) * land)};
    a.elb = {bent + g.mix(0.05f, 0.17f, 0.24f) * fold - 0.03f * g.run * land, 0, 0};
    a.wri = {0.04f - g.mix(0.02f, 0.05f, 0.09f) * fold, 0, 0};
    return a;
}

// What a gun does that he carries as he sets off, brakes, turns: it lags, then comes with him, past it a little, and settles.
struct Drag {
    Vector3 at{}, v{};
    // `push`: how his chest is being thrown about, in its own frame (m/s2).
    void step(float dt, Vector3 push) {
        constexpr float W = 15.0f, D = 0.52f, GIVE = 0.62f, MOST = 0.055f;             // (a spring: rad/s, damping; how much of the push it feels; m)
        dt = std::min(dt, 1.0f / 30);
        auto one = [&](float& x, float& s, float a) {
            s += (-W * W * x - 2 * D * W * s - GIVE * std::clamp(a, -14.0f, 14.0f)) * dt;
            x = std::clamp(x + s * dt, -MOST, MOST);
        };
        one(at.x, v.x, push.x), one(at.y, v.y, push.y), one(at.z, v.z, push.z);
    }
};

}  // namespace dw::stride
#endif
