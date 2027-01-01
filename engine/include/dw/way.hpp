// damned_waters/engine/include/dw/way.hpp
// Purpose: the way round things. The floor of a storey as squares of 25 cm, and how many steps each is from a spot (his, for the
// Drowned hunting him; the next door, for the test that plays the route by itself), so whoever follows the numbers down
// walks round a bus instead of into it. Pure and unit-tested (tests/test_way.cpp); the arrays are kept, so asking again
// allocates nothing.
//
// ELI5: drop a stone in a pond and number the ripples. Wherever you stand, the lower number next to you is the way to the stone.
#ifndef DW_WAY_HPP
#define DW_WAY_HPP
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

#include "dw/core.hpp"

namespace dw {

class Way {
public:
    static constexpr float CELL = 0.25f;   // m
    static constexpr int FAR = 1 << 29;

    // The floor: open inside `floors` (the rooms), shut where a body of radius `r` can't stand.
    void lay(const std::vector<Rect2>& floors, const std::vector<Obb2>& solid, float r) {
        Rect2 all{1e9f, 1e9f, -1e9f, -1e9f};
        for (const Rect2& f : floors) all = {std::min(all.x0, f.x0), std::min(all.z0, f.z0), std::max(all.x1, f.x1), std::max(all.z1, f.z1)};
        if (floors.empty()) all = {0, 0, 0, 0};
        x0_ = all.x0 - 1, z0_ = all.z0 - 1;
        w_ = int((all.x1 - all.x0 + 2) / CELL) + 1, h_ = int((all.z1 - all.z0 + 2) / CELL) + 1;
        open_.assign(size_t(w_) * size_t(h_), 0);
        far_.assign(open_.size(), 0);
        mark_.assign(open_.size(), 0);
        now_ = 0;
        constexpr float SILL = 0.2f;   // (a doorway's line lies between two rooms' floors)
        for (const Rect2& f : floors) each(f.x0 - SILL, f.z0 - SILL, f.x1 + SILL, f.z1 + SILL, [&](int i, float, float) { open_[size_t(i)] = 1; });
        for (const Obb2& b : solid) {
            const float c = std::fabs(std::cos(b.yaw)), s = std::fabs(std::sin(b.yaw));
            const float ex = b.hx * c + b.hz * s + r, ez = b.hx * s + b.hz * c + r;
            each(b.cx - ex, b.cz - ez, b.cx + ex, b.cz + ez, [&](int i, float x, float z) { if (resolve_circle_obb(x, z, r, b)) open_[size_t(i)] = 0; });
        }
    }
    // Number the floor outward from (x, z), as far as `reach` metres' walk. False: that spot isn't on the floor.
    bool from(float x, float z, float reach = 1e6f) {
        if (w_ == 0) return false;
        if (++now_ == 0) { std::fill(mark_.begin(), mark_.end(), 0u); now_ = 1; }
        queue_.clear();
        const int at = nearest(x, z);
        if (at < 0) return false;
        const int most = int(std::min(reach / CELL, 1e6f));
        put(at, 0);
        for (size_t k = 0; k < queue_.size(); ++k) {
            const int i = queue_[k], d = far_[size_t(i)];
            if (d >= most) break;
            for (const auto& [dx, dz] : AROUND) {
                const int j = i + dx + dz * w_;
                if (!open_[size_t(j)] || mark_[size_t(j)] == now_) continue;
                put(j, d + 1);
            }
        }
        return true;
    }
    bool open(float x, float z) const { const int i = cell(x, z); return i >= 0 && open_[size_t(i)]; }
    // Steps of CELL from (x, z) to the spot; FAR: no way, or past the reach.
    int steps(float x, float z) const {
        const int i = nearest(x, z);
        return i < 0 || mark_[size_t(i)] != now_ ? FAR : far_[size_t(i)];
    }
    // The point to walk straight at from (x, z): as far along the way as nothing stands between. False: no way.
    bool next(float x, float z, float& tx, float& tz, int look = 24) const {
        int i = nearest(x, z);
        if (i < 0 || mark_[size_t(i)] != now_) return false;
        float gx, gz;
        centre(i, gx, gz);
        for (int k = 0; k < look && far_[size_t(i)] > 0; ++k) {
            i = down(i);
            float cx, cz;
            centre(i, cx, cz);
            if (k > 0 && !clear(x, z, cx, cz)) break;
            gx = cx, gz = cz;
        }
        tx = gx, tz = gz;
        return true;
    }
    // Nothing between two points for a body to walk into.
    bool clear(float ax, float az, float bx, float bz) const {
        const float d = std::hypot(bx - ax, bz - az);
        const int n = int(d / (CELL * 0.5f)) + 1;
        for (int k = 1; k <= n; ++k) {
            const float t = float(k) / float(n);
            if (!open(ax + (bx - ax) * t, az + (bz - az) * t)) return false;
        }
        return true;
    }
    // (x, z) moved to the nearest spot a body can stand on, if it isn't one. False: none within a stride.
    bool stand(float& x, float& z) const {
        const int i = nearest(x, z);
        if (i >= 0 && !open(x, z)) centre(i, x, z);
        return i >= 0;
    }
    int width() const { return w_; }
    int height() const { return h_; }
    size_t reached() const { return queue_.size(); }                                       // how many squares the last from() numbered
    void spot(size_t k, float& x, float& z, int& steps) const { centre(queue_[k], x, z); steps = far_[size_t(queue_[k])]; }   // the k-th of them, nearest first

private:
    static constexpr struct { int dx, dz; } AROUND[4] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
    template <class F> void each(float ax, float az, float bx, float bz, F f) {
        const int i0 = std::max(1, int(std::floor((ax - x0_) / CELL))), i1 = std::min(w_ - 2, int(std::floor((bx - x0_) / CELL)));
        const int k0 = std::max(1, int(std::floor((az - z0_) / CELL))), k1 = std::min(h_ - 2, int(std::floor((bz - z0_) / CELL)));
        for (int k = k0; k <= k1; ++k)
            for (int i = i0; i <= i1; ++i) {
                float x, z;
                centre(i + k * w_, x, z);
                if (x >= ax && x <= bx && z >= az && z <= bz) f(i + k * w_, x, z);
            }
    }
    int cell(float x, float z) const {
        const int i = int(std::floor((x - x0_) / CELL)), k = int(std::floor((z - z0_) / CELL));
        return i < 1 || k < 1 || i >= w_ - 1 || k >= h_ - 1 ? -1 : i + k * w_;
    }
    void centre(int i, float& x, float& z) const { x = x0_ + (float(i % w_) + 0.5f) * CELL; z = z0_ + (float(i / w_) + 0.5f) * CELL; }
    void put(int i, int d) { mark_[size_t(i)] = now_; far_[size_t(i)] = d; queue_.push_back(i); }
    // The open square he's on, or the nearest within a stride (pressed against a wall, he's on a shut one).
    int nearest(float x, float z) const {
        const int i = cell(x, z);
        if (i < 0) return -1;
        if (open_[size_t(i)]) return i;
        int best = -1;
        float bd = 1e9f;
        for (int dz = -3; dz <= 3; ++dz)
            for (int dx = -3; dx <= 3; ++dx) {
                const int cx = i % w_ + dx, cz = i / w_ + dz;
                if (cx < 1 || cz < 1 || cx >= w_ - 1 || cz >= h_ - 1 || !open_[size_t(cx + cz * w_)]) continue;
                float px, pz;
                centre(cx + cz * w_, px, pz);
                const float d = std::hypot(px - x, pz - z);
                if (d < bd) bd = d, best = cx + cz * w_;
            }
        return best;
    }
    int down(int i) const {
        int best = i;
        for (const auto& [dx, dz] : AROUND) {
            const int j = i + dx + dz * w_;
            if (mark_[size_t(j)] == now_ && far_[size_t(j)] < far_[size_t(best)]) best = j;
        }
        // Cut the corner where both squares beside it are open.
        for (const int dx : {-1, 1})
            for (const int dz : {-1, 1}) {
                const int j = i + dx + dz * w_;
                if (mark_[size_t(j)] == now_ && far_[size_t(j)] + 1 < far_[size_t(i)] && open_[size_t(i + dx)] && open_[size_t(i + dz * w_)]) return j;
            }
        return best;
    }
    float x0_ = 0, z0_ = 0;
    int w_ = 0, h_ = 0;
    std::vector<uint8_t> open_;
    std::vector<int> far_, queue_;
    std::vector<uint32_t> mark_;
    uint32_t now_ = 0;
};

// Somebody who walks and gets nowhere: shoved in behind a bollard, say, where the squares above don't know of him. After a second of
// it he turns off to a side for a moment, then to the other, then back the way he came, until he's out.
//
// ELI5: a clockwork toy against a skirting board; give it a quarter turn and let go.
struct Wedge {
    static constexpr float SPELL = 1.0f, AWAY = 0.9f;      // s: how long he's watched, and how long he turns off
    float t = 0, asked = 0, x = 0, z = 0, away = 0;
    int tries = 0;

    // Every frame he walks: where he is, and how far he meant to go in it (m). Returns how far to turn from where he wants to go (rad).
    float turn(float dt, float at_x, float at_z, float meant) {
        if (t <= 0) x = at_x, z = at_z;
        t += dt, asked += meant;
        if (away > 0) {
            away -= dt;
            if (away <= 0) t = asked = 0;
            constexpr float TO[4] = {1.75f, -1.75f, 3.14f, 2.5f};
            return TO[(tries - 1) % 4];
        }
        if (t >= SPELL) {
            const bool stuck = asked > 0.3f && std::hypot(at_x - x, at_z - z) < 0.2f * asked;
            if (stuck) ++tries, away = AWAY;
            else tries = 0;
            t = asked = 0;
        }
        return 0;
    }
};

}  // namespace dw
#endif
