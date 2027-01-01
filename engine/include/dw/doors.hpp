// damned_waters/engine/include/dw/doors.hpp
// Purpose: a door you open the way the modern Resident Evils let you: no loading screen, the
// leaf is a real thing in the room. Walk or run into it, or press at it, and it swings open away
// from you; sneak up against it and it eases ajar (lean on it to look through the crack); stand at
// an open door and press, and you shut it, with a bang the Drowned hear. A Drowned that reaches a shut door
// shoves it open. A double-acting leaf: it swings away from whoever pushes it.
// Pure: the leaf's swing, its collider, and what it says (a creak, a slam). Unit-tested
// (tests/test_doors.cpp).
//
// ELI5: a saloon door with a temper. Lean on it and it gives a little; shove it and it flies
// open; pull it to and it slams.
#ifndef DW_DOORS_HPP
#define DW_DOORS_HPP
#include <algorithm>
#include <cmath>

#include "dw/core.hpp"

namespace dw::doors {

constexpr float AJAR = 0.42f;        // rad (24 degrees): a crack you can see through
constexpr float OPEN = 1.62f;        // rad (93 degrees): wide open
constexpr float FOLDED = 2.8f;       // rad: pushed on past that, nearly flat against the wall
constexpr float PASSABLE = 1.2f;     // rad: open enough to walk through
constexpr float EASE_RATE = 0.55f;   // rad/s while he leans on it
constexpr float OPEN_TIME = 0.5f;    // s, a push
constexpr float CLOSE_TIME = 0.32f;  // s, pulled shut
constexpr float THICK = 0.05f;       // m
constexpr float SETTLED = 0.8f;      // s it has stood open before a press can shut it

enum class Event { None, Creak, Opened, Slam };

struct Leaf {
    float hx = 0, hz = 0;     // the hinge (house coordinates)
    float ux = 1, uz = 0;     // shut: the way from the hinge to the latch (unit)
    float nx = 0, nz = 1;     // the doorway's normal: + swings the latch that way
    float width = 0.9f;
    float angle = 0;          // + toward n, - against it
    float target = 0;
    float rate = 0;           // rad/s toward the target
    bool locked = false;      // a locked door doesn't move
    bool moving = false;
    bool closing = false;
    float lean = 0;           // still being leant on for this long (s): stop leaning and it stays put
    float stood_open = 0;     // s since it swung wide

    // Where the leaf points now (unit), and its latch end.
    V2 dir() const { const float c = std::cos(angle), s = std::sin(angle); return {ux * c + nx * s, uz * c + nz * s}; }
    V2 latch() const { const V2 d = dir(); return {hx + d.x * width, hz + d.z * width}; }
    bool shut() const { return std::fabs(angle) < 0.03f; }
    bool ajar() const { return std::fabs(angle) >= 0.15f && std::fabs(angle) <= AJAR + 0.06f; }
    bool passable() const { return std::fabs(angle) >= PASSABLE; }
    bool opening() const { return !closing && std::fabs(target) > AJAR + 0.01f && std::fabs(angle) < std::fabs(target) - 1e-3f; }
    // Would a press shut it? Only a door that has stood open a moment, and never while he's on his
    // way through it: a second press on the way in used to slam it in his face.
    bool press_shuts(bool heading_in) const { return passable() && !opening() && !heading_in && stood_open >= SETTLED; }
    // Which side of the doorway a point is on: +1 the side n points away from (room a), -1 the far side.
    int side_of(float x, float z) const {
        const float mx = hx + ux * width / 2, mz = hz + uz * width / 2;
        return (x - mx) * nx + (z - mz) * nz <= 0 ? 1 : -1;
    }
    // The leaf as a thin box on the floor plane (resolve_circle_obb's frame: local x along the leaf).
    Obb2 collider() const {
        const V2 d = dir();
        return {hx + d.x * width / 2, hz + d.z * width / 2, width / 2, THICK / 2, std::atan2(-d.z, d.x)};
    }
    // Pushed from `side` (+1: from room a's side, so it swings toward b): wide open.
    void push(int side) {
        if (locked) return;
        target = float(side) * OPEN;
        rate = OPEN / OPEN_TIME;
        closing = false;
    }
    // Leant on from `side` while the stick holds him against it (call it every frame he does): it
    // creeps toward ajar and stops there; let go and it stays where it got to. A door already
    // swinging open keeps swinging (leaning used to take a push back, and leave him stuck at the crack).
    void ease(int side, float dt) {
        if (locked || opening() || std::fabs(angle) >= AJAR || (angle != 0 && (angle > 0) != (side > 0))) return;
        target = float(side) * AJAR;
        rate = EASE_RATE;
        closing = false;
        lean = dt * 1.5f;
    }
    // Somebody at (x, z) walks (wx, wz: unit) into the flat of a leaf that stands open: it swings on ahead of him, whichever way he
    // pushes, so a door left open across a narrow hall never shuts it off. True: it gave.
    bool give_way(float x, float z, float wx, float wz, float dt) {
        if (locked || std::fabs(angle) < 0.06f || opening()) return false;
        const V2 d = dir();
        const float c = std::cos(angle), s = std::sin(angle), mx = nx * c - ux * s, mz = nz * c - uz * s;   // the way it swings as the angle grows
        const float along = (x - hx) * d.x + (z - hz) * d.z, off = (x - hx) * mx + (z - hz) * mz;
        if (along < 0.05f || along > width + 0.25f || std::fabs(off) > 0.42f) return false;
        const float on = off < 0 ? 1.0f : -1.0f;
        if ((wx * mx + wz * mz) * on < 0.2f) return false;
        const float was = angle, side = angle > 0 ? 1.0f : -1.0f;
        angle = side * std::clamp(side * (angle + on * dt * 1.8f / std::max(along, 0.4f)), 0.0f, FOLDED);
        target = angle;
        closing = moving = false;
        return angle != was;
    }
    void shut_it() {
        if (locked || shut()) return;
        target = 0;
        rate = OPEN / CLOSE_TIME;
        closing = true;
    }
    Event update(float dt) {
        stood_open = passable() && !closing ? stood_open + dt : 0.0f;
        if (rate == EASE_RATE && !closing) {   // leaning: it moves only while he leans
            if (lean <= 0) target = angle;
            lean -= dt;
        }
        const float gap = target - angle;
        if (std::fabs(gap) < 1e-4f) {
            const bool was = moving;
            moving = false;
            angle = target;
            if (was && closing && shut()) { closing = false; return Event::Slam; }
            if (was && std::fabs(angle) >= OPEN - 1e-3f) return Event::Opened;
            return Event::None;
        }
        // A swing eases out over the last few degrees, so it settles rather than stops dead; a lean
        // is a steady creep.
        const float k = rate == EASE_RATE ? 1.0f : std::clamp(std::fabs(gap) / 0.25f, 0.3f, 1.0f);
        const float step = std::min(std::fabs(gap), rate * k * dt);
        angle += gap > 0 ? step : -step;
        const bool started = !moving;
        moving = true;
        return started && !closing ? Event::Creak : Event::None;
    }
};

// A leaf hung in a doorway whose ends are (ax, az)-(bx, bz) with normal (nx, nz).
inline Leaf hang(float ax, float az, float bx, float bz, float nx, float nz, bool hinge_at_a) {
    Leaf l;
    const float w = std::hypot(bx - ax, bz - az);
    l.width = w;
    l.hx = hinge_at_a ? ax : bx;
    l.hz = hinge_at_a ? az : bz;
    l.ux = (hinge_at_a ? bx - ax : ax - bx) / w;
    l.uz = (hinge_at_a ? bz - az : az - bz) / w;
    l.nx = nx;
    l.nz = nz;
    return l;
}

}  // namespace dw::doors
#endif
