// damned_waters/engine/src/game_light.cpp
// Purpose: the characters lit by the room they stand in, not by a guess at it ("lighting": "physical").
// Three things the set builder measures (tools/blender/render_rooms.py) and one it shares:
//   * its lamps, at their true strength and place, falling off with the square of the distance;
//   * <shot>_probe.png, a small picture of all round the shot: bounce light and reflections;
//   * lights.png, for the first four lamps, how much of each reaches every spot of the room at four
//     heights, so the shadows of the window bars sweep over him as he walks through a beam;
//   * <shot>_mist.png, what hangs in the air before the painting, laid over them by how far off they are;
//   * the film curve (AgX) and the exposure the painting was taken at (the shader, CHAR_FS).
// Rooms without it keep the old hand-set lights.
//
// ELI5: a film crew lights the actor with the same lamps as the set. We used to shine our own torch at
// him and hope it matched.
#include <cmath>

#include "game.hpp"
#include "rlgl.h"

namespace dw {
namespace {
constexpr float PER_WATT = 1.0f / (4.0f * PI * PI);   // a lamp's watts -> what white paper sends back a metre off, facing it
}

void Game::init_light() {
    l_physical_ = GetShaderLocation(char_, "u_physical");
    l_probeGain_ = GetShaderLocation(char_, "u_probeGain");
    l_gridBox_ = GetShaderLocation(char_, "u_gridBox");
    l_gridOn_ = GetShaderLocation(char_, "u_gridOn");
    // Maps 3 to 5 are a baked part's own (Character::draw sets them), 6 the probe, 10 the light grid.
    char_.locs[SHADER_LOC_MAP_DIFFUSE + 3] = GetShaderLocation(char_, "u_tColor");
    char_.locs[SHADER_LOC_MAP_DIFFUSE + 4] = GetShaderLocation(char_, "u_tFacing");
    char_.locs[SHADER_LOC_MAP_DIFFUSE + 5] = GetShaderLocation(char_, "u_tSurface");
    char_.locs[SHADER_LOC_MAP_DIFFUSE + 6] = GetShaderLocation(char_, "u_probe");
    const int unit = GRID_UNIT, mist = MIST_UNIT;
    SetShaderValue(char_, GetShaderLocation(char_, "u_grid"), &unit, SHADER_UNIFORM_INT);
    l_mistVP_ = GetShaderLocation(char_, "u_mistVP");
    l_mistReach_ = GetShaderLocation(char_, "u_mistReach");
    l_mistOn_ = GetShaderLocation(char_, "u_mistOn");
    SetShaderValue(char_, GetShaderLocation(char_, "u_mist"), &mist, SHADER_UNIFORM_INT);
}

void Game::unload_light() {
    for (auto& [k, t] : light_maps_) if (t.id) UnloadTexture(t);
    light_maps_.clear();
}

// A light map by its file ("voorkamer/a_probe"), loaded the first time it's asked for (they're tiny).
Texture2D Game::light_map(const std::string& name, bool mips) {
    const auto it = light_maps_.find(name);
    if (it != light_maps_.end()) return it->second;
    Texture2D t{};
    const std::string path = repo_root() + "/game/assets/rooms/" + name + ".png";
    if (FileExists(path.c_str())) {
        t = LoadTexture(path.c_str());
        if (mips) GenTextureMipmaps(&t);
        SetTextureFilter(t, mips ? TEXTURE_FILTER_TRILINEAR : TEXTURE_FILTER_BILINEAR);
        SetTextureWrap(t, mips ? TEXTURE_WRAP_REPEAT : TEXTURE_WRAP_CLAMP);
    }
    light_maps_[name] = t;
    return t;
}

// This room's and shot's light, for the character shader. Returns whether the room has it.
bool Game::use_real_light() {
    Texture2D probe{};
    if (spec_.physical) probe = light_map(spec_.id + "/" + shot_ + "_probe", true);
    const int on = probe.id != 0;
    SetShaderValue(char_, l_physical_, &on, SHADER_UNIFORM_INT);
    char_mat_.maps[6].texture = probe;
    misty_ = false;
    if (!on) return false;
    const float gain = std::exp2(spec_.exposure);
    SetShaderValue(char_, l_probeGain_, &gain, SHADER_UNIFORM_FLOAT);
    const Texture2D grid = light_map(spec_.id + "/lights", false);
    const int grid_on = grid.id != 0;
    SetShaderValue(char_, l_gridOn_, &grid_on, SHADER_UNIFORM_INT);
    if (grid_on) {
        const float box[4] = {spec_.bounds.x0, spec_.bounds.z0, spec_.bounds.x1, spec_.bounds.z1};
        SetShaderValue(char_, l_gridBox_, box, SHADER_UNIFORM_VEC4);
        rlActiveTextureSlot(GRID_UNIT);
        rlEnableTexture(grid.id);
        rlActiveTextureSlot(0);
    }
    const Texture2D mist = light_map(spec_.id + "/" + shot_ + "_mist", false);
    const int mist_on = mist.id != 0;
    misty_ = mist_on != 0;
    SetShaderValue(char_, l_mistOn_, &mist_on, SHADER_UNIFORM_INT);
    if (mist_on) {   // (the whole plate's own view: where on it each point of them lies)
        const Matrix vp = MatrixMultiply(MatrixLookAt(cam_.position, cam_.target, cam_.up), MatrixPerspective(cam_.fovy * DEG2RAD, 16.0 / 9.0, 0.05, 200.0));
        SetShaderValueMatrix(char_, l_mistVP_, vp);
        SetShaderValue(char_, l_mistReach_, &spec_.reach, SHADER_UNIFORM_FLOAT);
        rlActiveTextureSlot(MIST_UNIT);
        rlEnableTexture(mist.id);
        rlActiveTextureSlot(0);
    }
    return true;
}

// The painter's lamp as the shader wants it: where it is, what a white card would send back at a
// metre, which way it points.
void Game::real_lamp(const Light& L, float flick, Vector4& pos, Vector4& col, Vector4& dir) const {
    const float gain = std::exp2(spec_.exposure) * flick;
    float k = L.watts * PER_WATT * gain;
    int type = 4;
    if (L.kind == "sun") { type = 6; k = L.watts / PI * gain; }                 // (a sun's strength is already per square metre)
    else if (L.kind == "spot") type = 5;
    else if (L.kind == "area") { type = 7; k *= 4.0f; }                         // (all of it out of one face)
    pos = {L.true_pos.x, L.true_pos.y, L.true_pos.z, 60.0f};
    col = {L.color.x * k, L.color.y * k, L.color.z * k, float(type)};
    const Vector3 d = type == 6 ? Vector3Normalize({-L.dir_from.x, -L.dir_from.y, -L.dir_from.z})
                                : Vector3Normalize({L.look_at.x - L.true_pos.x, L.look_at.y - L.true_pos.y, L.look_at.z - L.true_pos.z});
    dir = {d.x, d.y, d.z, type == 5 ? std::cos(L.spot_angle * 0.5f * DEG2RAD) : 0.0f};
}

}  // namespace dw
