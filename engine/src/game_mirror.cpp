// damned_waters/engine/src/game_mirror.cpp
// Purpose: him and the Drowned in the standing water. Where the painting has water lying on a floor
// (the depth plate's blue channel says where, painted by the set builder's wet pass), the characters
// are drawn a second time upside down below its surface and laid over the painting, rippling, more of
// them the lower the camera looks (Fresnel). Only in rooms with water ("manor": {"water": level});
// the rest pay nothing. Half resolution: a reflection in dirty water is soft anyway.
//
// ELI5: a puddle shows you the lamp post upside down. The painter has already painted the lamp posts
// in his puddles; this adds the people, who weren't there when he painted.
#include <cmath>

#include "dw/shaders.hpp"
#include "game.hpp"
#include "rlgl.h"

namespace dw {

void Game::init_mirror() {
    mirror_sh_ = LoadShaderFromMemory(nullptr, shaders::MIRROR_FS);
    l_mMirror_ = GetShaderLocation(mirror_sh_, "u_mirror");
    l_mScreen_ = GetShaderLocation(mirror_sh_, "u_screen");
    l_mInv_ = GetShaderLocation(mirror_sh_, "u_invView");
    l_mTan_ = GetShaderLocation(mirror_sh_, "u_tanHalf");
    l_mMax_ = GetShaderLocation(mirror_sh_, "u_depthMax");
    l_mTime_ = GetShaderLocation(mirror_sh_, "u_time");
    l_mFeet_ = GetShaderLocation(mirror_sh_, "u_feet");
    mirror_ = LoadRenderTexture(W / 2, H / 2);
    SetTextureFilter(mirror_.texture, TEXTURE_FILTER_BILINEAR);
}

void Game::unload_mirror() {
    UnloadShader(mirror_sh_);
    UnloadRenderTexture(mirror_);
}

// The characters as the water sees them: the same camera and window, the world turned over about the
// water's surface. The view is turned, not the bodies, so the lamps still light them where they stand.
void Game::render_mirror() {
    if (spec_.film < -0.5f || peek_ >= 0) return;
    BeginTextureMode(mirror_);
    ClearBackground(BLANK);
    rlEnableDepthTest();
    rlEnableDepthMask();
    BeginMode3D(cam_);
    crop_frustum();
    const float y = spec_.film;
    const Matrix over = MatrixMultiply(MatrixScale(1, -1, 1), MatrixTranslate(0, 2 * y, 0));
    rlMultMatrixf(MatrixToFloat(over));
    const Vector3 below{cam_.position.x, 2 * y - cam_.position.y, cam_.position.z};
    SetShaderValue(char_, l_cam_, &below, SHADER_UNIFORM_VEC3);
    rlDisableBackfaceCulling();
    hero_.draw(char_mat_);
    for (const auto& e : enemies_)
        if (e.active) e.body.draw(char_mat_);
    rlEnableBackfaceCulling();
    EndMode3D();
    EndTextureMode();
}

// Laid over the painting before anything stands on it. `src`, `dst`: the window over the plate, as the
// plate itself was drawn.
void Game::draw_mirror(const PlateStore::Pair& plate, Rectangle src, Rectangle dst) {
    if (spec_.film < -0.5f || peek_ >= 0) return;
    const float screen[2] = {float(RW), float(RH)}, dmax = depth::MAX_M, t = time_;
    const float th = std::tan(cam_.fovy * 0.5f * DEG2RAD), tan_half[2] = {th * float(W) / float(H), th};
    Vector4 feet[4]{};   // who stands in it, and how fast they're wading: rings run out from them
    int n = 0;
    feet[n++] = {player_.x, player_.z, player_.speed, 1};
    for (const auto& e : enemies_)
        if (e.active && n < 4) feet[n++] = {e.a.x, e.a.z, e.a.speed, 1};
    rlDrawRenderBatchActive();
    rlDisableDepthTest();
    rlDisableDepthMask();
    BeginBlendMode(BLEND_ALPHA);
    BeginShaderMode(mirror_sh_);
    SetShaderValue(mirror_sh_, l_mScreen_, screen, SHADER_UNIFORM_VEC2);
    SetShaderValueMatrix(mirror_sh_, l_mInv_, MatrixInvert(MatrixLookAt(cam_.position, cam_.target, cam_.up)));
    SetShaderValue(mirror_sh_, l_mTan_, tan_half, SHADER_UNIFORM_VEC2);
    SetShaderValue(mirror_sh_, l_mMax_, &dmax, SHADER_UNIFORM_FLOAT);
    SetShaderValue(mirror_sh_, l_mTime_, &t, SHADER_UNIFORM_FLOAT);
    SetShaderValueV(mirror_sh_, l_mFeet_, feet, SHADER_UNIFORM_VEC4, 4);
    SetShaderValueTexture(mirror_sh_, l_mMirror_, mirror_.texture);
    DrawTexturePro(plate.second, src, dst, {0, 0}, 0, WHITE);
    EndShaderMode();
    EndBlendMode();
    rlEnableDepthTest();
    rlEnableDepthMask();
}

}  // namespace dw
