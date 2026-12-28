// damned_waters/engine/src/people.cpp
// Purpose: see people.hpp.
#include "dw/people.hpp"

#include <algorithm>
#include <cmath>

namespace dw::people {

void Box::take(const Box& o) {
    x0 = std::min(x0, o.x0), y0 = std::min(y0, o.y0);
    x1 = std::max(x1, o.x1), y1 = std::max(y1, o.y1);
    z0 = std::min(z0, o.z0), z1 = std::max(z1, o.z1);
}

void Rounding::add(Vector3 p, float pad) {
    const Vector3 q = lens_.project(p);
    if (q.z < -pad) return;                              // (behind the lens)
    any_ = true;
    z0_ = std::min(z0_, q.z - pad), z1_ = std::max(z1_, q.z + pad);
    if (q.z < pad + 0.15f) { near_ = true; return; }
    const Vector2 s = framing::to_screen(w_, {q.x, q.y});
    const float ry = pad / (2 * q.z * lens_.tan_v * w_.h), rx = ry / lens_.aspect;
    x0_ = std::min(x0_, s.x - rx), x1_ = std::max(x1_, s.x + rx);
    y0_ = std::min(y0_, s.y - ry), y1_ = std::max(y1_, s.y + ry);
}

Box Rounding::box() const {
    if (!any_) return {};
    if (near_) return {0, 0, rw_, rh_, z0_, z1_};
    const auto at = [](float v, int size, bool up) {
        const float q = std::clamp(v, 0.0f, 1.0f) * float(size);
        return int(up ? std::ceil(q) : std::floor(q));
    };
    return {at(x0_, rw_, false), at(y0_, rh_, false), at(x1_, rw_, true), at(y1_, rh_, true), z0_, z1_};
}

namespace {

// Shelves: tallest first, left to right, a new shelf when one is full. A pixel between them.
bool shelve(Plan& p, int cw, int ch) {
    std::array<int, MOST> order{};
    for (int i = 0; i < p.n; ++i) order[size_t(i)] = i;
    const auto tall = [&](int i) { return p.tiles[size_t(i)].at.h() * p.tiles[size_t(i)].fold; };
    std::sort(order.begin(), order.begin() + p.n, [&](int a, int b) { return tall(a) != tall(b) ? tall(a) > tall(b) : a < b; });
    int x = 0, y = 0, shelf = 0;
    for (int k = 0; k < p.n; ++k) {
        Tile& t = p.tiles[size_t(order[size_t(k)])];
        const int w = t.at.w() * t.fold, h = t.at.h() * t.fold;
        if (x + w > cw) x = 0, y += shelf + 1, shelf = 0;
        if (w > cw || y + h > ch) return false;
        t.cx = x, t.cy = y;
        x += w + 1;
        shelf = std::max(shelf, h);
    }
    return true;
}

}  // namespace

Plan plan(const Box* boxes, int n, int max_fold, int cw, int ch) {
    Plan p;
    for (int i = 0; i < std::min(n, MOST); ++i) {
        if (boxes[i].empty()) continue;
        Tile t;
        t.at = boxes[i];
        t.who = 1u << i;
        for (int k = 0; k < p.n;) {                       // take in every tile it touches (growing, it may touch more)
            if (!p.tiles[size_t(k)].at.meets(t.at)) { ++k; continue; }
            t.at.take(p.tiles[size_t(k)].at);
            t.who |= p.tiles[size_t(k)].who;
            p.tiles[size_t(k)] = p.tiles[size_t(--p.n)];
            k = 0;
        }
        p.tiles[size_t(p.n++)] = t;
    }
    for (int i = 0; i < p.n; ++i) p.tiles[size_t(i)].fold = std::max(1, max_fold);
    while (!shelve(p, cw, ch)) {                          // too much for the canvas: the largest gives up a step
        Tile* big = nullptr;
        const auto area = [](const Tile& t) { return double(t.at.w()) * t.at.h() * t.fold * t.fold; };
        for (int i = 0; i < p.n; ++i) {
            Tile& t = p.tiles[size_t(i)];
            if (t.fold > 1 && (!big || area(t) > area(*big))) big = &t;
        }
        if (!big) { p.fits = false; break; }
        --big->fold;
    }
    return p;
}

framing::Frustum part(const framing::Frustum& f, const Box& b, int rw, int rh) {
    const float dx = (f.r - f.l) / float(rw), dy = (f.t - f.b) / float(rh);
    return {f.l + dx * float(b.x0), f.l + dx * float(b.x1), f.t - dy * float(b.y1), f.t - dy * float(b.y0)};
}

Range range(const Box& b, float room_near) { return {std::max(room_near, b.z0 - 0.5f), std::max(b.z1 + 0.5f, room_near * 2)}; }

void Governor::frame(float dt) {
    if (dt > 0.25f) return;                               // (a load, not a slow frame)
    ++seen_;
    slow_ += dt > 1.0f / 50.0f;
    if (seen_ < 120) return;
    if (slow_ > 60 && fold_ > 1) --fold_;
    seen_ = slow_ = 0;
}

}  // namespace dw::people
