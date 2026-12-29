// damned_waters/engine/include/dw/fxlive.hpp
// Purpose: the life drawn over the painted streets (a room's "fx", written by the catastrophe pass,
// tools/citygen/catastrophe.py): how bright a fire burns from moment to moment, a beacon's flashes,
// a failing tube's flicker, and a snapped wire's sparks (each spark thrown up, falling, bouncing
// once or twice on the wet road, cooling from white to orange). The painting was rendered with each
// light at its average; the engine adds the difference (dw: game_fx.cpp). Pure, unit-tested
// (tests/test_fxlive.cpp).
//
// ELI5: the stagehands behind a painted backdrop: one waving a torch behind the cut-out flames, one
// working the blue lamp, one flicking a dodgy light switch, one striking sparks off a grinder.
#pragma once
#include <raylib.h>

#include <array>

namespace dw::fxlive {

// A fire's brightness now: around 1 (0.7..1.3), slow swells and quick licks, its own rhythm per seed.
float fire(float t, int seed);
// A beacon: 0 dark .. 1 lit; two quick flashes each turn, `rate` turns a second.
float strobe(float t, float rate, int seed);
// A photographer's flash that goes off by itself: 0 dark, 1 at the pop and gone in a quarter of a second, once in
// every `every` seconds (never twice at the same beat), a weaker pop just before it.
float flash(float t, float every, int seed);
// A tube that's failing: mostly on (1), buzzing, now and then out for a moment (near 0).
float flicker(float t, int seed);
// A great LED screen that's failing: a faint bar always rolling up it, and every few seconds a fit of a third of a second
// in which bands of it jump, white or black. `y` and `high` are shares of its height; `glow` -1 (black) .. 1 (white).
struct Band { float y = 0, high = 0, glow = 0; };
std::array<Band, 4> glitch(float t, int seed);
// ...and how much light it throws meanwhile: near 1, dipping during a fit.
float screen(float t, int seed);

// How far along the line to the eye a stain on the floor is drawn (0..1), the eye `above` metres over it: far enough to
// come up over a road that isn't quite flat, however low the lens. Never nearer than CLEAR over the floor it lies on.
// ELI5: a wet leaf stuck to the pavement still shows on top, even seen from a worm's height.
constexpr float STAIN_CLEAR = 0.05f;   // m: the road's own swell, and then some
constexpr float stain_lift(float above) {
    const float t = STAIN_CLEAR / (above > 0.1f ? above : 0.1f);
    return t < 0.015f ? 0.015f : t > 0.1f ? 0.1f : t;
}

struct Spark {
    Vector3 p{}, v{};
    float age = 0, life = 0;   // life 0: not in use
    float heat() const { return life > 0 ? 1.0f - age / life : 0.0f; }   // 1 white-hot .. 0 out
};

// A snapped wire arcing on the road: a burst of sparks every `every` seconds or so (and crackles in
// between), each thrown up and out, falling, bouncing on the floor at the wire's height.
class Sparks {
public:
    static constexpr int MAX = 96;
    void update(float dt, float t, Vector3 at, float every, int seed);
    const std::array<Spark, MAX>& all() const { return s_; }
    int alive() const;
    float flash() const { return flash_; }   // the arc's light now (0..1): bright at a burst, fading

private:
    void burst(Vector3 at, int n, float speed);
    float rnd();
    std::array<Spark, MAX> s_{};
    unsigned rng_ = 0;
    float next_ = -1, crackle_ = -1, flash_ = 0;
};

}  // namespace dw::fxlive
