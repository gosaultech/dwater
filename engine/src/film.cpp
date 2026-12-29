// damned_waters/engine/src/film.cpp
// Purpose: see film.hpp: reading a filmed fire's sheet, and where an ember is at a moment.
#include "dw/film.hpp"

#include <nlohmann/json.hpp>

namespace dw::film {

Reel parse(const std::string& text) {
    Reel r;
    const auto j = nlohmann::json::parse(text, nullptr, false);
    if (!j.is_object()) return r;
    const auto rect = j.value("rect", std::vector<float>{});
    if (rect.size() != 4 || rect[2] <= rect[0] || rect[3] <= rect[1]) return r;
    std::copy(rect.begin(), rect.end(), r.rect);
    r.cols = j.value("cols", 0), r.rows = j.value("rows", 0), r.frames = j.value("frames", 0);
    r.fps = j.value("fps", 24.0f);
    r.bright = j.value("bright", std::vector<float>{});
    return r;
}

Ember ember(int i, float t, int seed, float half_long, float half_wide, Vector2 wind) {
    const float id = float(i) * 3.17f + float(seed) * 17.0f;
    const float life = 1.6f + 4.2f * hash(id) * hash(id + 0.3f), clock = t / life + hash(id + 0.7f);
    const float lap = std::floor(clock), age = (clock - lap) * life, k = id + lap * 5.71f;       // (each time round, another ember)
    // Thrown up fast by the flames, then carried: it slows to what the hot air lifts it at, and the wind has it more and more.
    const float up0 = 3.2f + 4.0f * hash(k + 1), up1 = 0.9f + 1.2f * hash(k + 2), tau = 0.7f + 0.5f * hash(k + 3);
    const float w1 = 2.0f + 2.6f * hash(k + 4), w2 = 5.0f + 4.0f * hash(k + 5), ph = 6.2832f * hash(k + 6), sway = 0.10f + 0.34f * hash(k + 7);
    auto where = [&](float a) {
        const float rise = up1 * a + (up0 - up1) * tau * (1 - std::exp(-a / tau)), gust = 1 - std::exp(-a / 1.1f), blown = a - 1.1f * gust;
        const float grown = std::min(a, 2.5f);
        return Vector3{(hash(k + 8) * 2 - 1) * half_long + wind.x * blown * 1.9f + sway * grown * std::sin(w1 * a + ph) + 0.05f * std::sin(w2 * a + ph * 2),
                       0.5f + rise + 0.12f * grown * std::sin(w2 * 0.7f * a + ph * 3),
                       (hash(k + 9) * 2 - 1) * half_wide + wind.y * blown * 1.9f + sway * grown * std::cos(w1 * 0.8f * a + ph * 1.7f)};
    };
    Ember e;
    e.p = where(age);
    constexpr float DT = 0.02f;
    const Vector3 n = where(age + DT);
    e.v = {(n.x - e.p.x) / DT, (n.y - e.p.y) / DT, (n.z - e.p.z) / DT};
    const float left = 1 - age / life;
    e.heat = std::clamp(std::pow(left, 0.8f) * (0.82f + 0.18f * std::sin(w2 * 2.3f * age + ph)) * std::min(1.0f, age / 0.08f), 0.0f, 1.0f);
    if (e.p.y > EMBER_TOP) e.heat = 0;
    return e;
}

}  // namespace dw::film
