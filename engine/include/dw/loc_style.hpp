// damned_waters/engine/include/dw/loc_style.hpp
// Purpose: how his locs are worn: where every one of them lies when he stands still. The physics
// (Character::step_strands) swings them round this.
// Each loc is rooted in its own section of scalp, leaves it full (new growth spreads to the section's
// edges), lies along the skull away from the parting, and is given its own place in the curtain that hangs
// round his head: the lowest-rooted closest to the neck, the ones from the crown over them, layer on layer, as a
// thick head of hair really hangs. Nothing shares a place, so nothing pokes through, and there is no
// direction to look from in which the scalp shows (bare() measures it; a test holds it).
// ELI5: thatching a roof. Start at the eaves, overlap every row, and no rain gets in.
// Pure maths, in the head joint's space: x to his right, y up, -z the way he faces.
#ifndef DW_LOC_STYLE_HPP
#define DW_LOC_STYLE_HPP
#include <raylib.h>
#include <raymath.h>

#include <vector>

namespace dw::locs {

struct Capsule { Vector3 a, b; float r; };      // something hair can't be inside: the skull, a shoulder, the pack
struct Root { Vector3 pos, dir; };               // where a loc leaves the scalp, and which way is out

struct Style {
    int n = 14;                                  // points per loc
    std::vector<Vector3> rest;                   // locs x n
    std::vector<float> seg, radius, stiff;
    std::vector<float> light;                    // locs x n: how much light reaches each point past the rest of his hair (0..1)
    std::vector<int> pinned;                     // how many of its points lie on the head and go where it goes
    std::vector<int> layer;                      // which layer of the curtain it hangs in (0: against his neck)
    size_t count() const { return seg.size(); }
};

// `skull`: fitted to the scalp. `body`: what the hair hangs over (neck, shoulders, back, pack), at rest.
Style comb(const std::vector<Root>& roots, const Capsule& skull, const std::vector<Capsule>& body);

// How much of the scalp shows (0..1): of the spots on it at and between the roots, how many have no loc
// lying over them.
float bare(const Style& s, const std::vector<Root>& roots, const Capsule& skull);

}  // namespace dw::locs
#endif
