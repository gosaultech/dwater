// damned_waters/engine/include/dw/strand_tube.hpp
// Purpose: the shape of one rope of hair (a loc), from the handful of points its physics moves.
// Like stringing beads on a bent wire: the wire is a smooth curve through the simulated points,
// and each bead is a ring whose size says how thick the rope is there. Hand-rolled locs are not
// extruded pipe: they swell and thin along their length, wander a little off their line, start
// slimmer where the new growth leaves the scalp and end in a rounded tip.
// Pure maths (no OpenGL): Character::step_strands turns the rings into triangles every frame.
#ifndef DW_STRAND_TUBE_HPP
#define DW_STRAND_TUBE_HPP
#include <algorithm>
#include <raylib.h>
#include <raymath.h>

namespace dw::strand {

constexpr int CAP = 2;   // extra rings past the last point, rounding the end off

struct Shape {
    int n = 8;              // simulated points along the strand
    int sub = 1;            // rings drawn per simulated segment (2: a smooth curve, not a bent straw)
    float seg = 0.02f;      // metres between simulated points
    float radius = 0.005f;  // metres, the body of the rope
    float taper = 0.22f;    // how much thinner the end is than the body (0..1)
    float lump = 0.09f;     // how uneven the thickness is along it (0..1)
    float wave = 0.0f;      // metres the rope wanders off its smooth line
    float root = 1.0f;      // thickness where it leaves the scalp, relative to the body
    float phase = 0.0f;     // per strand, so no two swell in the same places
    float cuff = 0.0f;      // metres from the root to a metal cuff clasped round it (0: none)
};

struct Ring {
    Vector3 c;        // centre
    Vector3 x, y;     // the ring's plane (unit, perpendicular to the strand and each other)
    float r;          // radius (m)
    float along;      // metres from the root
};

// Has the head been put somewhere else since the last frame (a cut, a door), rather than moved there? No run
// or spin takes a hair's root this far in a frame, and hair dragged after a jump flies out like a flag.
constexpr float LEAP = 0.35f;   // metres
inline bool leapt(Vector3 was, Vector3 is) { return Vector3DistanceSqr(was, is) > LEAP * LEAP; }

// A strand's speed is how far it moved last step, so a step longer or shorter than the last (`h`, `was`, s) moves it more or less. Only a
// little more: after a step of no time at all, what the last one put right would come back as a speed of a hundred metres a second.
inline float pace(float h, float was) { return was > 0 ? std::clamp(h / was, 0.1f, 1.5f) : 1.0f; }

// Rings drawn for a strand of n points: the curve's, plus the cap's.
inline int rings(int n, int sub) { return (n - 1) * sub + 1 + CAP; }

// The rope's radius `along` metres from the root (before the cap rounds it off).
float radius_at(const Shape& s, float along);

// A cuff: four of the rope's rings gathered at its two ends, each end's pair one inside the other, so
// it stands off the rope with square shoulders. The first of them (its number), and where any ring sits
// along the rope once they have moved.
constexpr float CUFF_LEN = 0.0085f, CUFF_STANDS = 1.24f;
int cuff_ring(const Shape& s);                 // -1: none
float ring_along(const Shape& s, int m);       // metres from the root of ring m (before the cap)

// Fill out[rings(s.n, s.sub)] from the strand's points p[s.n]. `x_hint` starts the frame (any
// direction not along the strand); the frame is carried down the strand without twisting.
// Returns the tip: the point that closes the rounded end.
Vector3 build(const Vector3* p, const Shape& s, Vector3 x_hint, Ring* out);

}  // namespace dw::strand
#endif
