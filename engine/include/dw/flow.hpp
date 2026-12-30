// damned_waters/engine/include/dw/flow.hpp
// Purpose: one movement running on into the next. The game asks for a pose every frame; most of the time it moves smoothly and he should
// follow it exactly. But when what is asked for jumps (from running to aiming, from a kick to a walk), he can't: he has a speed of his own.
// So a jump is caught: the difference, and the speed he had, are kept as an offset, and the offset dies away like a well-damped spring.
// (Known in the trade as inertialisation.) Easing toward the pose instead, as this game did, starts every change with a jerk and makes
// everything that moves lag and shrink.
// Pure, unit-tested (tests/test_flow.cpp).
//
// ELI5: changing trains by jumping across while both are moving. You land with the speed you had, and take a step or two to lose it.
#ifndef DW_FLOW_HPP
#define DW_FLOW_HPP
#include <raylib.h>
#include <raymath.h>

#include <algorithm>
#include <cmath>

namespace dw::flow {

// x, moving at v, let out to rest over about `half` seconds a halving: no overshoot, no jerk.
inline void settle(Vector3& x, Vector3& v, float half, float dt) {
    const float y = 1.3862944f / std::max(half, 1e-4f), e = std::exp(-y * dt);
    const Vector3 j = Vector3Add(v, Vector3Scale(x, y));
    x = Vector3Scale(Vector3Add(x, Vector3Scale(j, dt)), e);
    v = Vector3Scale(Vector3Subtract(v, Vector3Scale(j, y * dt)), e);
}

// A turn as an axis times an angle, the short way round, and back.
inline Vector3 to_vec(Quaternion q) {
    if (q.w < 0) q = {-q.x, -q.y, -q.z, -q.w};
    const float s = std::sqrt(q.x * q.x + q.y * q.y + q.z * q.z);
    const float k = s < 1e-6f ? 2.0f : 2 * std::atan2(s, q.w) / s;
    return {q.x * k, q.y * k, q.z * k};
}
inline Quaternion to_quat(Vector3 v) {
    const float a = Vector3Length(v);
    const float k = a < 1e-6f ? 0.5f : std::sin(a / 2) / a;
    return {v.x * k, v.y * k, v.z * k, std::cos(a / 2)};
}

// A place that is asked for, and the place he gives.
struct Place {
    Vector3 want{}, speed{}, off{}, off_v{};
    bool started = false, fresh = false;       // fresh: a jump a moment ago, so how fast what's asked moves now isn't known yet
    // `jump`: how far (m) what's asked may stray from where it was heading in one frame before it counts as another movement.
    Vector3 step(Vector3 to, float dt, float half, float jump = 0.02f) {
        if (!started || dt <= 0) {
            if (!started) want = to, started = fresh = true, speed = off = off_v = {};
            else off = Vector3Add(off, Vector3Subtract(want, to)), want = to;       // (no time has passed: no leaping either)
            return Vector3Add(to, off);
        }
        const Vector3 d = Vector3Subtract(to, want), due = Vector3Scale(speed, dt);
        if (fresh && Vector3Length(d) < 14 * dt) {      // the first frame after a jump tells how fast the new movement goes
            const Vector3 v = Vector3Scale(d, 1 / dt);
            if (Vector3LengthSqr(off) + Vector3LengthSqr(off_v) > 1e-12f) off_v = Vector3Subtract(off_v, v);
            speed = v, fresh = false;
        } else if (Vector3Distance(d, due) > jump + 0.6f * Vector3Length(due)) {
            off = Vector3Subtract(Vector3Add(off, Vector3Add(want, due)), to);
            off_v = Vector3Add(off_v, speed);
            speed = {}, fresh = true;
        } else {
            speed = Vector3Scale(d, 1 / dt);
        }
        want = to;
        settle(off, off_v, half, dt);
        return Vector3Add(to, off);
    }
    void reset() { started = false; }
    // Come down on something: from here on it goes as that does (`with`, m/s), and only `slack` of its own speed is left to run out.
    void land(Vector3 on, Vector3 with, float slack) {
        off_v = Vector3Scale(Vector3Subtract(Vector3Add(speed, off_v), with), slack);
        want = on, speed = with, off = {}, started = true, fresh = false;
    }
};

// The same for a joint's turn.
struct Turn {
    Quaternion want{0, 0, 0, 1};
    Vector3 speed{}, off{}, off_v{};           // (off: turned on top of what's asked)
    bool started = false, fresh = false;
    Quaternion step(Quaternion to, float dt, float half, float jump = 0.05f) {
        auto over = [](Vector3 a, Quaternion b) { return QuaternionNormalize(QuaternionMultiply(to_quat(a), b)); };
        if (!started) { want = to, started = fresh = true, speed = off = off_v = {}; return to; }
        const Quaternion back = QuaternionInvert(to);
        if (dt <= 0) { off = to_vec(QuaternionMultiply(over(off, want), back)), want = to; return over(off, to); }
        const Vector3 d = to_vec(QuaternionMultiply(to, QuaternionInvert(want))), due = Vector3Scale(speed, dt);
        if (fresh && Vector3Length(d) < 30 * dt) {
            const Vector3 v = Vector3Scale(d, 1 / dt);
            if (Vector3LengthSqr(off) + Vector3LengthSqr(off_v) > 1e-10f) off_v = Vector3Subtract(off_v, v);
            speed = v, fresh = false;
        } else if (Vector3Distance(d, due) > jump + 0.6f * Vector3Length(due)) {
            off = to_vec(QuaternionMultiply(over(off, over(due, want)), back));
            off_v = Vector3Add(off_v, speed);
            speed = {}, fresh = true;
        } else {
            speed = Vector3Scale(d, 1 / dt);
        }
        want = to;
        settle(off, off_v, half, dt);
        return over(off, to);
    }
    void reset() { started = false; }
};

// The screen shows a picture every `1 / hz` s, but a clock read between two of them wanders by a millisecond or two, and movement worked
// out from that trembles. A frame that took about a whole number of the screen's took exactly that.
inline float steady(float dt, float hz) {
    if (hz < 30 || dt <= 0) return dt;
    const float n = std::round(dt * hz);
    return n >= 1 && std::fabs(dt * hz - n) < 0.25f ? n / hz : dt;
}

}  // namespace dw::flow
#endif
