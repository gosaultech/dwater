// damned_waters/engine/include/dw/film.hpp
// Purpose: a filmed fire over the painting. tools/art/vuur.py filmed a simulated blaze from this very camera, a few seconds
// of it, joined end to end: two sheets of frames (<shot>_vlam.jpg its flames, <shot>_rook.jpg its smoke) and where in the view
// they belong (<shot>_vuur.json). Here:
// which frames to show now, so that it runs smooth at any frame rate and never repeats itself, how bright it is meanwhile
// (its light on the street breathes with the very flames on the screen), and the embers it throws up, each worked out from
// the time alone (nothing kept between frames). Pure, unit-tested (tests/test_film.cpp); drawn in src/game_film.cpp.
//
// ELI5: a zoetrope of real flames behind a hole in the backdrop, with somebody who now and then skips to another picture,
// fading as he goes, so you never catch it going round.
#ifndef DW_FILM_HPP
#define DW_FILM_HPP
#include <raylib.h>

#include <algorithm>
#include <cmath>
#include <string>
#include <vector>

namespace dw::film {

struct Sheet {
    int cols = 0, rows = 0;
    float rect[4]{};             // left, top, right, bottom: where on the painting (0..1)
};
struct Reel {
    Sheet flame, smoke;
    int frames = 0;
    float fps = 24;
    std::vector<float> bright;   // each frame's flame, over all of it
    bool ok() const {
        auto holds = [&](const Sheet& s) { return s.cols > 0 && s.rows > 0 && s.cols * s.rows >= frames && s.rect[2] > s.rect[0] && s.rect[3] > s.rect[1]; };
        return frames > 1 && holds(flame) && holds(smoke);
    }
};
Reel parse(const std::string& json);   // (what vuur.py wrote; !ok() if it isn't that)

struct Pair { int a = 0, b = 0; float k = 0; };           // between two frames of the sheet, k of the way
struct Shown { Pair now, next; float mix = 0; };          // and between two places in the reel, while it skips

constexpr float HOP = 5.3f, FADE = 0.6f;   // s: how long it runs on before it skips, and how long a skip takes

inline float hash(float x) { const float h = std::sin(x * 127.1f + 311.7f) * 43758.5453f; return h - std::floor(h); }

inline Pair at(const Reel& r, float frame) {
    const float n = float(r.frames), x = frame - std::floor(frame / n) * n, i = std::floor(x);
    const int a = std::min(int(i), r.frames - 1);
    return {a, (a + 1) % r.frames, x - i};
}
inline Shown shown(const Reel& r, float t, int seed) {
    const float leg = std::floor(t / HOP), in = t - leg * HOP;
    auto start = [&](float l) { return hash(l * 1.7f + float(seed)) * float(r.frames); };
    Shown s{at(r, start(leg) + t * r.fps), at(r, start(leg + 1) + t * r.fps), 0};
    const float f = std::clamp((in - (HOP - FADE)) / FADE, 0.0f, 1.0f);
    s.mix = f * f * (3 - 2 * f);
    return s;
}
// How bright the fire on the screen is now, 1 its average.
inline float brightness(const Reel& r, float t, int seed) {
    if (r.bright.size() != size_t(r.frames) || r.frames < 2) return 1.0f;
    float mean = 0;
    for (float b : r.bright) mean += b / float(r.frames);
    const Shown s = shown(r, t, seed);
    auto of = [&](const Pair& p) { return r.bright[size_t(p.a)] * (1 - p.k) + r.bright[size_t(p.b)] * p.k; };
    return mean > 0 ? (of(s.now) * (1 - s.mix) + of(s.next) * s.mix) / mean : 1.0f;
}

// An ember, in the fire's own frame: x along what burns, y up from its deck, z across it.
struct Ember { Vector3 p{}, v{}; float heat = 0; };       // heat: 1 just thrown up .. 0 out
constexpr int EMBERS = 260;
constexpr float EMBER_TOP = 24.0f;                         // m: none climbs further
Ember ember(int i, float t, int seed, float half_long, float half_wide, Vector2 wind);

}  // namespace dw::film
#endif
