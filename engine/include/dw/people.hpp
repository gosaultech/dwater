// damned_waters/engine/include/dw/people.hpp
// Purpose: how the people in the picture get smooth edges. The painting behind them was averaged from many samples a
// pixel; a body drawn once a pixel stands out against it, jagged and speckled, the more so the further off it is (a
// whole face in ten pixels). So each body is drawn into a side canvas at up to MAX_FOLD times the size, then averaged
// down over the painting (game_people.cpp). Far away it covers few pixels, so it can afford the most samples, exactly
// where it needs them. Here: the box round a body on the screen, which boxes belong together, how many times larger
// each is drawn, where it goes on the canvas, and when a slow machine should ask for less. Pure, unit-tested
// (tests/test_people.cpp), no allocation.
//
// ELI5: sketch each person large on scrap paper, then shrink the drawing onto the painting. Small figures get the most
// careful sketch; a close-up fills the paper as it is.
#pragma once
#include <raylib.h>

#include <array>

#include "dw/framing.hpp"

namespace dw::people {

constexpr int MAX_FOLD = 4;                        // samples across a pixel, at most (4: sixteen a pixel)
constexpr int CANVAS_W = 3840, CANVAS_H = 2560;    // the side canvas
constexpr int MOST = 32;                           // bodies in one picture

// A box of the picture, in its pixels, y down, and how far off what's in it stands (m). Empty when x1 <= x0.
struct Box {
    int x0 = 0, y0 = 0, x1 = 0, y1 = 0;
    float z0 = 0, z1 = 0;
    int w() const { return x1 - x0; }
    int h() const { return y1 - y0; }
    bool empty() const { return x1 <= x0 || y1 <= y0; }
    bool meets(const Box& o) const { return x0 < o.x1 && o.x0 < x1 && y0 < o.y1 && o.y0 < y1; }
    void take(const Box& o);
};

// The box round a set of points (a body's joints), each with `pad` metres of flesh, cloth or gun about it, on a
// picture of rw x rh pixels. Empty when all of it is off the picture; the whole picture when a part is at the lens.
class Rounding {
public:
    Rounding(const framing::Lens& lens, const framing::Window& w, int rw, int rh) : lens_(lens), w_(w), rw_(rw), rh_(rh) {}
    void add(Vector3 p, float pad);
    Box box() const;

private:
    framing::Lens lens_;
    framing::Window w_;
    int rw_, rh_;
    float x0_ = 1e9f, y0_ = 1e9f, x1_ = -1e9f, y1_ = -1e9f, z0_ = 1e9f, z1_ = 0;
    bool near_ = false, any_ = false;
};

// Bodies whose boxes touch are drawn together (they may be in each other's arms), as one tile of the canvas.
struct Tile {
    Box at;              // on the picture
    int fold = 1;        // how many times larger it is drawn
    int cx = 0, cy = 0;  // its corner on the canvas (y down)
    unsigned who = 0;    // bit i: the i-th box given
};
struct Plan {
    std::array<Tile, MOST> tiles{};
    int n = 0;
    bool fits = true;    // false: not even at their own size (never expected); draw them straight into the picture
};
Plan plan(const Box* boxes, int n, int max_fold = MAX_FOLD, int cw = CANVAS_W, int ch = CANVAS_H);

// The part of the window's frustum one tile covers.
framing::Frustum part(const framing::Frustum& f, const Box& b, int rw, int rh);

// The depth range a tile is drawn with: tight round its bodies, so that two layers of cloth a millimetre apart stay in
// their order however far off he is (with the room's own range, his jumper came through his coat across a square).
struct Range { float n, f; };
Range range(const Box& b, float room_near);

// Watches the frame time while he plays: if the machine keeps missing its frames, ask for fewer samples, and stay there.
class Governor {
public:
    explicit Governor(int fold = MAX_FOLD) : fold_(fold) {}
    void frame(float dt);
    int fold() const { return fold_; }

private:
    int fold_, seen_ = 0, slow_ = 0;
};

}  // namespace dw::people
