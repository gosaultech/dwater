// damned_waters/engine/include/dw/handling.hpp
// Purpose: his weight. What the stick asks for is never what he does at once: he has to push off, lean, brake and plant a foot
// to come round. But he answers on the very next frame, always: weight is in how he gets there, not in waiting for him to start.
// Here is how fast he gathers speed and loses it, how tightly he can turn at a pace, what a sharp about-turn costs, and how his
// body tells it (which way and how far he leans, how much his chest leads his feet into a turn, how deep he sinks into a plant).
// Pure, unit-tested (tests/test_handling.cpp); game_combat.cpp moves him by it, character.cpp leans him.
//
// ELI5: a loaded shopping trolley against an empty one. Both move the moment you push; only one of them you have to steer early.
#ifndef DW_HANDLING_HPP
#define DW_HANDLING_HPP
#include <algorithm>
#include <cmath>

#include "dw/core.hpp"

namespace dw::handling {

// Setting off and stopping (m/s2). He's walking in a fifth of a second and running in half of one; a run takes most of a stride
// and a half to stop, a walk stops under him.
constexpr float PUSH = 10.5f, PUSH_RUN = 7.2f, FULL = 0.09f;      // (FULL: s until he pushes with all he has; from the first frame he pushes with half)
constexpr float BRAKE = 13.5f, BRAKE_WALK = 15.0f;
constexpr float RUNNING = 2.4f;                                     // m/s: from here on he's running, not walking
// Turning (rad/s): on the spot, and flat out; and how quickly his turning itself builds up and dies.
constexpr float TURN_STILL = 13.0f, TURN_RUN = 6.6f, TURN_EASE = 0.045f;
// A sharp about-turn at a run: he plants a foot, brakes on it, comes round and drives off again.
constexpr float PLANT_ANGLE = 2.2f, PLANT_SPEED = 2.6f, PLANT_BRAKE = 21.0f, PLANT_TURN = 15.0f, PLANT_MOST = 0.5f;
// Walking with the gun up: slower, slowest backwards.
constexpr float AIM_AHEAD = 1.25f, AIM_ASIDE = 1.05f, AIM_BACK = 0.95f, AIM_PUSH = 7.5f;

struct Ask {
    V2 dir{0, -1};          // where the stick points, in the world (unit length)
    float speed = 0;        // how fast he's asked to go (0: let go)
};

struct Body {               // what his body shows of it (character.hpp takes it as it is)
    float roll = 0;         // rad: into a turn; + to his left
    float pitch = 0;        // rad: + forward, driving off; - back, braking
    float lead = 0;         // rad: his chest ahead of his hips, turning; + to his left
    float sink = 0;         // m: down into a plant, or into a hard stop
};

struct Mover {
    V2 v{0, 0};             // m/s
    float spin = 0;         // rad/s: how fast he's turning now
    float pushing = 0;      // s he has been driving off
    float plant = -1;       // s into an about-turn (-1: none)
    float plant_to = 0;
    Body body;

    float speed() const { return std::hypot(v.x, v.z); }
    void stop() { v = {0, 0}, spin = 0, pushing = 0, plant = -1; }

    // How fast he can turn at this pace.
    static float grip(float s) { return TURN_STILL + (TURN_RUN - TURN_STILL) * std::clamp(s / 3.8f, 0.0f, 1.0f); }

    // Walking and running: turns `yaw`, changes v. The game moves him by v and tells him what the walls left of it.
    void step(float dt, const Ask& a, float& yaw) {
        if (dt <= 0) return;
        const float s = speed();
        const V2 before = v;
        const float from = yaw;
        const bool asked = a.speed > 0.01f;
        const float to = asked ? std::atan2(-a.dir.x, -a.dir.z) : yaw, off = wrap_pi(to - yaw);
        if (plant < 0 && asked && s > PLANT_SPEED && std::fabs(off) > PLANT_ANGLE) plant = 0, plant_to = to;
        if (plant >= 0) {
            plant += dt;
            if (!asked || plant > PLANT_MOST) plant = -1;
            else {
                plant_to = to;
                brake(PLANT_BRAKE * dt);
                const float left = wrap_pi(plant_to - yaw);
                // He starts to come round as his weight goes over the foot, not before.
                const float want = std::clamp(plant / 0.10f, 0.0f, 1.0f) * PLANT_TURN;
                yaw = step_yaw(yaw, plant_to, want * dt);
                spin = (left > 0 ? 1.0f : -1.0f) * want;
                if (std::fabs(wrap_pi(plant_to - yaw)) < 0.35f) plant = -1, pushing = FULL * 0.5f;       // round: he drives off
                show(dt, before, from, yaw, true);
                return;
            }
        }
        // Come round to the stick, no tighter than his pace lets him.
        float want_spin = 0;
        if (asked) want_spin = std::clamp(off / std::max(dt, 0.02f), -grip(s), grip(s));
        spin += (want_spin - spin) * (1 - std::exp(-dt / TURN_EASE));
        if (asked && std::fabs(spin * dt) > std::fabs(off)) spin = off / dt;
        yaw = wrap_pi(yaw + spin * dt);
        if (!asked) {
            pushing = 0;
            brake((s > RUNNING ? BRAKE : BRAKE_WALK) * dt);
            show(dt, before, from, yaw, false);
            return;
        }
        // At a walk he steps where the stick points; the faster he goes, the more he goes where he faces, so a run bends round a corner.
        const V2 f = forward_from_yaw(yaw);
        const float carve = std::clamp((s - 0.9f) / 1.7f, 0.0f, 1.0f) * 0.88f;
        V2 d{a.dir.x + (f.x - a.dir.x) * carve, a.dir.z + (f.z - a.dir.z) * carve};
        const float l = std::hypot(d.x, d.z);
        if (l > 1e-4f) d = {d.x / l, d.z / l};
        else d = f;
        const float ease = 1 - 0.42f * std::clamp((std::fabs(off) - 0.35f) / 1.3f, 0.0f, 1.0f) * std::clamp((s - 1.0f) / 1.5f, 0.0f, 1.0f);      // (he shortens his stride to get round)
        const float goal = a.speed * ease;
        if (goal > s - 0.05f) {
            pushing += dt;
            const float all = 0.5f + 0.5f * std::clamp(pushing / FULL, 0.0f, 1.0f);
            const float gain = (s < 1.7f ? PUSH : PUSH_RUN) * all * dt;
            toward(d, std::min(goal, s + gain), (PUSH + 9.0f) * dt);
        } else {
            pushing = 0;
            toward(d, std::max(goal, s - BRAKE * 0.55f * dt), (PUSH + 9.0f) * dt);
        }
        show(dt, before, from, yaw, false);
    }

    // The gun up: he faces what he aims at and walks any way he's asked.
    void step_aiming(float dt, const Ask& a, float yaw) {
        if (dt <= 0) return;
        plant = -1, spin = 0;
        const V2 before = v, f = forward_from_yaw(yaw);
        V2 want{0, 0};
        if (a.speed > 0.01f) {
            const float along = a.dir.x * f.x + a.dir.z * f.z;
            const float s = AIM_ASIDE + (along > 0 ? (AIM_AHEAD - AIM_ASIDE) * along : (AIM_ASIDE - AIM_BACK) * along);
            want = {a.dir.x * std::min(s, a.speed), a.dir.z * std::min(s, a.speed)};
        }
        const float dx = want.x - v.x, dz = want.z - v.z, l = std::hypot(dx, dz), m = (a.speed > 0.01f ? AIM_PUSH : BRAKE_WALK) * dt;
        if (l <= m || l < 1e-6f) v = want;
        else v = {v.x + dx / l * m, v.z + dz / l * m};
        show(dt, before, yaw, yaw, false);
        body.pitch *= 0.5f, body.roll *= 0.5f;
    }

private:
    void brake(float by) {
        const float s = speed();
        if (s <= by) v = {0, 0};
        else v = {v.x * (s - by) / s, v.z * (s - by) / s};
    }
    // Go this way this fast, but swing the way he's carried round by no more than `by`.
    void toward(V2 d, float s, float by) {
        const V2 want{d.x * s, d.z * s};
        const float dx = want.x - v.x, dz = want.z - v.z, l = std::hypot(dx, dz);
        if (l <= by || l < 1e-6f) v = want;
        else v = {v.x + dx / l * by, v.z + dz / l * by};
    }
    // His body follows with springs of its own: a lean comes a little late and settles, it doesn't snap.
    struct Spring {
        float v = 0;
        void to(float& x, float want, float hz, float damp, float dt) {
            const float w = 6.2831853f * hz;
            for (float t = dt; t > 1e-6f; t -= 0.008f) {
                const float h = std::min(t, 0.008f);
                v += ((want - x) * w * w - 2 * damp * w * v) * h;
                x += v * h;
            }
        }
    } roll_, pitch_, lead_, sink_;

public:
    void show(float dt, V2 before, float from, float yaw, bool planting) {
        const V2 f = forward_from_yaw(yaw);
        const float s = speed(), turning = wrap_pi(yaw - from) / dt;
        const float gain = ((v.x - before.x) * f.x + (v.z - before.z) * f.z) / dt;
        roll_.to(body.roll, std::clamp(turning * s * 0.0145f, -0.20f, 0.20f), 2.6f, 0.62f, dt);
        pitch_.to(body.pitch, std::clamp(gain * (gain > 0 ? 0.0125f : 0.0105f), -0.17f, 0.13f), 2.4f, 0.60f, dt);
        lead_.to(body.lead, std::clamp(turning * 0.055f, -0.34f, 0.34f), 4.5f, 0.75f, dt);
        sink_.to(body.sink, planting ? 0.085f : std::clamp((-gain - 6.0f) * 0.006f, 0.0f, 0.045f), 3.2f, 0.62f, dt);
    }
};

}  // namespace dw::handling
#endif
