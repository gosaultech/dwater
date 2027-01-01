// damned_waters/engine/src/game_shamble.cpp
// Purpose: --shambletest: a row of the Drowned with nobody else about, put through what they do on their feet (stand, notice, come on, get
// close, be shot in the head, an arm, the chest, a leg), and measured: a foot that is down stays down, nothing snaps, no head turns further
// than a neck goes, arms stay down till he is near, and no two of them are in step. DW_SHAMBLE_STRIP=<prefix> saves pictures of it.
// ELI5: a casting call for zombies: walk to the line, turn, take a hit. Anyone who moves like the one next to him is sent home.
#include <array>
#include <cmath>
#include <cstdlib>
#include <fstream>

#include "game.hpp"
#include "rlgl.h"

namespace dw {

int Game::shambletest(const std::string& report) {
    std::ofstream out(report);
    constexpr float DT = 1.0f / 60, APART = 1.05f;
    constexpr int N = 6;
    const char* strip = std::getenv("DW_SHAMBLE_STRIP");
    const int every = std::getenv("DW_SHAMBLE_EVERY") ? std::max(1, std::atoi(std::getenv("DW_SHAMBLE_EVERY"))) : 12;
    const float from = std::getenv("DW_SHAMBLE_FROM") ? float(std::atof(std::getenv("DW_SHAMBLE_FROM"))) : 0, turn = std::getenv("DW_SHAMBLE_ORBIT") ? float(std::atof(std::getenv("DW_SHAMBLE_ORBIT"))) * DEG2RAD : 0.5f;
    const float fast = std::getenv("DW_SHAMBLE_SPEED") ? float(std::atof(std::getenv("DW_SHAMBLE_SPEED"))) : 0.85f;
    std::array<Character, N> row;
    std::array<float, N> gone{}, slide{}, snap{}, neck{}, high{}, slid_at{}, snap_at{};
    std::array<int, N> snapped{};
    std::array<std::array<int, 2>, N> down{};
    std::array<std::array<Vector3, J_COUNT>, N> was{}, went{};
    for (int i = 0; i < N; ++i) row[size_t(i)] = Character::make(Kind::Drowned, i), row[size_t(i)].set_manner(unsigned(i) * 37 + 5);
    static constexpr int SHOT[N] = {R_HEAD, R_UARM_L, R_BODY, R_THIGH_R, R_FARM_R, R_JAW};
    int shot = 0, frames = 0, walked = 0, in_step = 0;
    // 0 to 2 s: it stands; 2 to 3: it has noticed; 3 to 7: it comes on; 7 to 9: he is near; at 9 each is hit; to 11.5.
    for (int f = 0; f < int(11.5f / DT); ++f) {
        const float t = float(f) * DT;
        std::array<float, N> swing{};
        for (int i = 0; i < N; ++i) {
            const size_t k = size_t(i);
            Character& c = row[k];
            const bool walks = t >= 3 && t < 9, reels = t >= 9 && t < 10;
            c.prey.hunger = t < 2 ? 0.0f : t < 3 ? 0.45f : t < 7 ? 0.45f : 1.0f;
            c.prey.yaw = t < 2 ? 0.0f : 0.5f * std::sin(0.5f * t);
            c.prey.still = t >= 2 && t < 3;
            const float v = walks ? fast * c.heave() : reels ? -1.4f * std::exp(-4 * (t - 9)) - 0.3f : 0.0f;
            gone[k] -= v * DT;
            if (f == int(9 / DT)) c.struck(SHOT[k], {0, 0, 1}, 1.4f);      // (they face -z: a round comes the other way)
            c.place({(float(i) - 0.5f * (N - 1)) * APART, 0, gone[k]}, 0);
            c.animate(reels ? Pose::Stagger : walks ? Pose::Shamble : Pose::Idle, std::fabs(v), DT);
            swing[k] = c.joint(J_ANK_L).z - c.joint(J_ANK_R).z;
            if (f > 30) {
                for (int s = 0; s < 2; ++s) {
                    const int a = s ? J_ANK_R : J_ANK_L;
                    down[k][size_t(s)] = c.foot_down(s) ? down[k][size_t(s)] + 1 : 0;
                    if (down[k][size_t(s)] > 4) {      // (the first frames it gives a little, as a foot does)
                        const float by = std::hypot(c.joint(a).x - was[k][size_t(a)].x, c.joint(a).z - was[k][size_t(a)].z) / DT;
                        if (by > slide[k] && std::fabs(t - 9.05f) > 0.07f) slide[k] = by, slid_at[k] = t;
                    }
                }
                for (int j : {J_PELVIS, J_CHEST, J_HEAD, J_ELB_L, J_ELB_R, J_WRI_L, J_WRI_R, J_KNE_L, J_KNE_R}) {      // how hard anything is jerked (m/s in one frame; an arm may be jerked twice as hard)
                    const Vector3 now = Vector3Scale(Vector3Subtract(c.joint(j), was[k][size_t(j)]), 1 / DT);
                    if (const float by = Vector3Distance(now, went[k][size_t(j)]) * (j == J_WRI_L || j == J_WRI_R || j == J_ELB_L || j == J_ELB_R ? 0.5f : 1.0f); std::fabs(t - 9.05f) > 0.11f && by > snap[k]) snap[k] = by, snapped[k] = j, snap_at[k] = t;
                    went[k][size_t(j)] = now;
                }
                neck[k] = std::max(neck[k], std::acos(std::clamp(Vector3DotProduct(c.face_dir(), c.chest_dir()), -1.0f, 1.0f)) * RAD2DEG);
                if (t < 6.9f) high[k] = std::max(high[k], std::max(c.joint(J_WRI_L).y, c.joint(J_WRI_R).y) - c.joint(J_CHEST).y);
            }
            for (int j = 0; j < J_COUNT; ++j) was[k][size_t(j)] = c.joint(j);
        }
        if (t > 4 && t < 9)
            for (int i = 0; i < N; ++i)
                for (int j = i + 1; j < N; ++j) ++walked, in_step += std::fabs(swing[size_t(i)] - swing[size_t(j)]) < 0.05f;
        ++frames;
        if (strip && t >= from && f % every == 0 && shot < 60) {
            std::vector<const Character*> all;
            for (auto& c : row) all.push_back(&c);
            render_shadows(all);
            bind_shadows();
            Camera3D cam{};
            const float mid = (gone[0] + gone[2] + gone[3] + gone[5]) / 4;
            cam.target = {0, 0.85f, mid}, cam.position = {6.4f * std::sin(turn), 1.5f, mid - 6.4f * std::cos(turn)}, cam.up = {0, 1, 0}, cam.fovy = 34, cam.projection = CAMERA_PERSPECTIVE;
            BeginTextureMode(rt_);
            ClearBackground(Color{46, 48, 54, 255});
            BeginMode3D(cam);
            SetShaderValue(char_, l_cam_, &cam.position, SHADER_UNIFORM_VEC3);
            rlDisableBackfaceCulling();
            for (auto& c : row) c.draw(char_mat_);
            rlEnableBackfaceCulling();
            EndMode3D();
            EndTextureMode();
            Image img = LoadImageFromTexture(rt_.texture);
            ImageFlipVertical(&img);
            ImageResize(&img, 960, 540);
            ExportImage(img, TextFormat("%s%03d.png", strip, shot++));
            UnloadImage(img);
        }
    }
    int fails = 0;
    for (int i = 0; i < N; ++i) {
        const size_t k = size_t(i);
        const bool ok = slide[k] < 0.35f && snap[k] < 1.8f && neck[k] < 95 && high[k] < 0.12f;
        fails += !ok;
        out << (ok ? "OK   " : "BAD  ") << TextFormat("drowned %d: a foot that is down slides %.2f m/s (at %.1f s), the worst jerk %.2f m/s in a frame (joint %d at %.1f s), its face %.0f degrees off its chest at most, hands %.2f m over its chest before he is near",
                                                       i, slide[k], slid_at[k], snap[k], snapped[k], snap_at[k], neck[k], high[k]) << "\n";
    }
    const float share = float(in_step) / float(std::max(walked, 1));
    fails += share > 0.25f;
    out << (share > 0.25f ? "BAD  " : "OK   ") << TextFormat("two of them are in step %.0f%% of the time", 100 * share) << "\n" << fails << " failed\n";
    for (auto& c : row) c.unload();
    return fails;
}

}  // namespace dw
