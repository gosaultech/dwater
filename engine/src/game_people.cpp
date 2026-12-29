// damned_waters/engine/src/game_people.cpp
// Purpose: the people in the picture, with edges as smooth as the painting's (dw/people.hpp). Each body (or each knot of
// bodies in each other's way) is drawn on a side canvas, several times its size, behind whatever the painting puts in
// front of it; then averaged down over the picture. DW_AA=1..4 sets the most samples across a pixel (4).
//
// ELI5: the actors are filmed close up on their own strip of film, then printed small onto the backdrop.
#include <raylib.h>
#include <rlgl.h>

#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <fstream>

#include "dw/core.hpp"
#include "dw/shaders.hpp"
#include "game.hpp"

namespace dw {

void Game::init_people() {
    if (const char* k = std::getenv("DW_AA")) aa_ = people::Governor(std::clamp(std::atoi(k), 1, people::MAX_FOLD));
    RenderTexture2D& t = canvas_;
    t.id = rlLoadFramebuffer();
    t.texture.id = rlLoadTexture(nullptr, people::CANVAS_W, people::CANVAS_H, PIXELFORMAT_UNCOMPRESSED_R8G8B8A8, 1);
    t.depth.id = rlLoadTextureDepth(people::CANVAS_W, people::CANVAS_H, false);   // (a texture: the averaging reads it)
    t.texture.width = t.depth.width = people::CANVAS_W;
    t.texture.height = t.depth.height = people::CANVAS_H;
    t.texture.format = PIXELFORMAT_UNCOMPRESSED_R8G8B8A8;
    t.depth.format = 19;
    t.texture.mipmaps = t.depth.mipmaps = 1;
    rlEnableFramebuffer(t.id);
    rlFramebufferAttach(t.id, t.texture.id, RL_ATTACHMENT_COLOR_CHANNEL0, RL_ATTACHMENT_TEXTURE2D, 0);
    rlFramebufferAttach(t.id, t.depth.id, RL_ATTACHMENT_DEPTH, RL_ATTACHMENT_TEXTURE2D, 0);
    if (!rlFramebufferComplete(t.id)) TraceLog(LOG_WARNING, "people: framebuffer incomplete");
    rlDisableFramebuffer();
    front_sh_ = LoadShaderFromMemory(nullptr, shaders::FRONT_FS);
    l_fNear_ = GetShaderLocation(front_sh_, "u_near");
    l_fFar_ = GetShaderLocation(front_sh_, "u_far");
    l_fMax_ = GetShaderLocation(front_sh_, "u_depthMax");
    l_fFold_ = GetShaderLocation(front_sh_, "u_fold");
    l_fFrom_ = GetShaderLocation(front_sh_, "u_from");
    l_fPixel_ = GetShaderLocation(front_sh_, "u_pixel");
    people_sh_ = LoadShaderFromMemory(nullptr, shaders::PEOPLE_FS);
    l_pDeep_ = GetShaderLocation(people_sh_, "u_deep");
    l_pFold_ = GetShaderLocation(people_sh_, "u_fold");
    l_pFrom_ = GetShaderLocation(people_sh_, "u_from");
    l_pAt_ = GetShaderLocation(people_sh_, "u_at");
    l_pRange_ = GetShaderLocation(people_sh_, "u_range");
    l_pRoom_ = GetShaderLocation(people_sh_, "u_room");
}

void Game::unload_people() {
    UnloadShader(front_sh_);
    UnloadShader(people_sh_);
    rlUnloadTexture(canvas_.depth.id);
    rlUnloadTexture(canvas_.texture.id);
    rlUnloadFramebuffer(canvas_.id);
}

// Who is in the picture, and where on the canvas each goes.
void Game::cast_people() {
    bodies_.clear();
    std::array<people::Box, people::MOST> boxes{};
    const framing::Lens lens_now = lens();
    const auto add = [&](const Character& c) {
        people::Rounding r(lens_now, win_, RW, RH);
        const float reach = c.kind == Kind::Survivor ? 0.85f : 0.55f;   // (a wrist: and the gun in its hand)
        for (int j = 0; j < J_COUNT; ++j) r.add(c.joint(j), j == J_WRI_L || j == J_WRI_R ? reach : 0.42f);
        const people::Box b = r.box();
        if (b.empty()) return;
        const size_t at = std::min(bodies_.size(), size_t(people::MOST - 1));   // (a crowd past counting shares the last)
        if (boxes[at].empty()) boxes[at] = b;
        else boxes[at].take(b);
        bodies_.push_back(&c);
    };
    if (peek_ < 0) add(hero_);   // (peeking, the camera is his eye at the crack)
    for (const auto& e : enemies_)
        if (e.active) add(e.body);
    constexpr float DEAD_SEEN = 30.0f;   // m: past it one lying down is a few pixels, and too dark for the mist the painting has there
    for (const auto& c : corpses_)       // the dead in the streets, the ones near enough to be seen
        if (std::hypot(c.at.x - cam_.position.x, c.at.z - cam_.position.z) < DEAD_SEEN) add(c.body);
    crowd_ = people::plan(boxes.data(), int(std::min(bodies_.size(), boxes.size())), aa_.fold());
}

// Onto the canvas: first what the painting puts in front (its depth alone), then the bodies.
void Game::draw_canvas(const PlateStore::Pair& plate) {
    cast_people();
    if (straight_) crowd_.fits = false;
    if (crowd_.n == 0 || !crowd_.fits) return;
    const framing::Frustum whole = framing::frustum(lens(), win_);
    const float dmax = spec_.reach, pw = float(plate.second.width), ph = float(plate.second.height);
    const float pixel[2] = {win_.h / float(RW), win_.h / float(RH)};
    SetShaderValue(char_, l_cam_, &cam_.position, SHADER_UNIFORM_VEC3);
    if (white_) people_white(true);
    BeginTextureMode(canvas_);
    int used = 0;
    for (int i = 0; i < crowd_.n; ++i) used = std::max(used, crowd_.tiles[size_t(i)].cy + crowd_.tiles[size_t(i)].at.h() * crowd_.tiles[size_t(i)].fold);
    BeginScissorMode(0, 0, people::CANVAS_W, used);   // (only what's used of it)
    ClearBackground(BLANK);
    EndScissorMode();
    for (int i = 0; i < crowd_.n; ++i) {
        const people::Tile& t = crowd_.tiles[size_t(i)];
        const int w = t.at.w() * t.fold, h = t.at.h() * t.fold, from[2] = {t.cx, people::CANVAS_H - t.cy - h};   // (GL counts up)
        const people::Range z = people::range(t.at, near_);
        rlDrawRenderBatchActive();
        rlEnableDepthTest();   // (each time: raylib turns it off at the end of the last tile's 3D)
        rlEnableDepthMask();
        rlViewport(from[0], from[1], w, h);
        rlColorMask(false, false, false, false);
        BeginShaderMode(front_sh_);
        SetShaderValue(front_sh_, l_fNear_, &z.n, SHADER_UNIFORM_FLOAT);
        SetShaderValue(front_sh_, l_fFar_, &z.f, SHADER_UNIFORM_FLOAT);
        SetShaderValue(front_sh_, l_fMax_, &dmax, SHADER_UNIFORM_FLOAT);
        SetShaderValue(front_sh_, l_fFold_, &t.fold, SHADER_UNIFORM_INT);
        SetShaderValue(front_sh_, l_fFrom_, from, SHADER_UNIFORM_IVEC2);
        SetShaderValue(front_sh_, l_fPixel_, pixel, SHADER_UNIFORM_VEC2);
        const Rectangle src{(win_.x0() + pixel[0] * float(t.at.x0)) * pw, (win_.y0() + pixel[1] * float(t.at.y0)) * ph,
                            pixel[0] * float(t.at.w()) * pw, pixel[1] * float(t.at.h()) * ph};
        DrawTexturePro(plate.second, src, {0, 0, float(people::CANVAS_W), float(people::CANVAS_H)}, {0, 0}, 0, WHITE);
        EndShaderMode();
        rlDrawRenderBatchActive();
        rlColorMask(true, true, true, true);
        BeginMode3D(cam_);
        const framing::Frustum f = people::part(whole, t.at, RW, RH);
        rlDrawRenderBatchActive();
        rlMatrixMode(RL_PROJECTION);
        rlLoadIdentity();
        rlFrustum(double(f.l) * z.n, double(f.r) * z.n, double(f.b) * z.n, double(f.t) * z.n, z.n, z.f);
        rlMatrixMode(RL_MODELVIEW);
        rlDisableBackfaceCulling();
        for (size_t k = 0; k < bodies_.size(); ++k)
            if (t.who >> std::min(k, size_t(people::MOST - 1)) & 1u) bodies_[k]->draw(char_mat_);
        rlEnableBackfaceCulling();
        EndMode3D();
    }
    EndTextureMode();
    if (white_) people_white(false);
}

void Game::people_white(bool on) {
    const int k = on;
    rlDrawRenderBatchActive();
    SetShaderValue(char_, l_depthOnly_, &k, SHADER_UNIFORM_INT);
}

// Averaged down over the picture (in 2D, before the rest of the room's 3D).
void Game::lay_people() {
    if (crowd_.n == 0 || !crowd_.fits) return;
    rlDrawRenderBatchActive();
    rlEnableDepthTest();   // (behind an open door, and in front of what's drawn after)
    rlEnableDepthMask();
    BeginBlendMode(BLEND_ALPHA_PREMULTIPLY);
    BeginShaderMode(people_sh_);
    for (int i = 0; i < crowd_.n; ++i) {
        const people::Tile& t = crowd_.tiles[size_t(i)];
        const int from[2] = {t.cx, people::CANVAS_H - t.cy - t.at.h() * t.fold}, at[2] = {t.at.x0, RH - t.at.y1};
        SetShaderValue(people_sh_, l_pFold_, &t.fold, SHADER_UNIFORM_INT);
        SetShaderValue(people_sh_, l_pFrom_, from, SHADER_UNIFORM_IVEC2);
        SetShaderValue(people_sh_, l_pAt_, at, SHADER_UNIFORM_IVEC2);
        const people::Range z = people::range(t.at, near_);
        const float room[2] = {near_, far_};
        SetShaderValue(people_sh_, l_pRange_, &z, SHADER_UNIFORM_VEC2);
        SetShaderValue(people_sh_, l_pRoom_, room, SHADER_UNIFORM_VEC2);
        SetShaderValueTexture(people_sh_, l_pDeep_, canvas_.depth);
        DrawTexturePro(canvas_.texture, {0, 0, 1, 1}, {float(t.at.x0), float(t.at.y0), float(t.at.w()), float(t.at.h())}, {0, 0}, 0, WHITE);
        rlDrawRenderBatchActive();   // (each tile its own uniforms)
    }
    EndShaderMode();
    EndBlendMode();
}

// Every staged scene drawn twice, people straight into the picture and people by way of the canvas, both times as plain
// white shapes (in a dark room nobody would see the difference), and compared in blocks of 16 pixels (so smoother edges
// don't count): a block that differs is someone in front of a tree they should be
// behind, or missing, or cut off at the edge of their tile. A line a scene; returns how many scenes fail.
int Game::people_test(const std::string& path) {
    std::ofstream out(path);
    int fails = 0, n = 0;
    constexpr int B = 16;
    const auto shoot = [&](std::vector<float>& to) {
        render();
        Image img = LoadImageFromTexture(rt_.texture);
        const auto* px = static_cast<const unsigned char*>(img.data);
        const int bw = img.width / B, bh = img.height / B;
        to.assign(size_t(bw * bh * 3), 0.0f);
        for (int y = 0; y < bh * B; ++y)
            for (int x = 0; x < bw * B; ++x)
                for (int c = 0; c < 3; ++c) to[size_t((y / B * bw + x / B) * 3 + c)] += px[(y * img.width + x) * 4 + c] / float(B * B);
        UnloadImage(img);
        return bw;
    };
    std::vector<float> a, b;
    white_ = true;
    for (int i = 0; i < capture_count(); ++i) {
        const std::string name = stage(i);
        straight_ = true;
        shoot(a);
        straight_ = false;
        const int bw = shoot(b);
        int off = 0, at = 0;
        float worst = 0;
        for (size_t k = 0; k < a.size(); k += 3) {
            const float d = (std::fabs(a[k] - b[k]) + std::fabs(a[k + 1] - b[k + 1]) + std::fabs(a[k + 2] - b[k + 2])) / 3;
            off += d > 48.0f;
            if (d > worst) worst = d, at = int(k / 3);
        }
        const bool ok = off < 4;
        fails += !ok, ++n;
        if (const char* d = std::getenv("DW_DUMP"); d && name == d) {
            for (int k = 0; k < 2; ++k) {
                straight_ = k == 0;
                render();
                Image img = LoadImageFromTexture(rt_.texture);
                ImageFlipVertical(&img);
                ExportImage(img, TextFormat("%s.%d.png", path.c_str(), k));
                UnloadImage(img);
            }
            straight_ = false;
            return 0;
        }
        out << (ok ? "OK   " : "FAIL ") << name << ": " << bodies_.size() << " people in " << crowd_.n << " tiles, " << off << " blocks off, worst " << worst
            << " at " << at % bw * B << "," << RH - at / bw * B << "\n";
        out.flush();
    }
    white_ = false;
    out << n << " scenes, " << fails << " failed\n";
    return fails;
}

// The machine's own pace, while he plays (never in a test or a still).
void Game::pace(float dt) {
    const int was = aa_.fold();
    aa_.frame(dt);
    if (aa_.fold() != was) TraceLog(LOG_INFO, "people: %d samples across a pixel now (was %d): frames were late", aa_.fold(), was);
}

}  // namespace dw
