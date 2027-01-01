// damned_waters/engine/src/game.cpp
// Purpose: see game.hpp. The fight itself is in game_combat.cpp. Render order per frame:
//   1. plate: painted background, writing its painted DEPTH into the z-buffer (relit by any
//      muzzle flash)
//   2. characters and the fight's debris: real-time, depth-tested against the painting
//   3. blob shadows, then post (grain + vignette) to the window, and the death screen
#include "game.hpp"
#include "gear.hpp"

#include <rlgl.h>
#include <algorithm>
#include <cmath>
#include <numeric>
#include <sstream>
#include <vector>
#include <cstdio>
#include <cstdlib>
#include <cstring>

#include "cast_guns.hpp"
#include "cast_items.hpp"
#include "dw/shaders.hpp"

namespace dw {
namespace {
constexpr float LIGHT_SCALE = 2.4f;   // RoomSpec godot_energy -> this shader's units
constexpr float FILL = 2.0f;          // the fill on the characters where no lamp reaches him (this shader's units)
constexpr float FILL_LIT = 0.5f;      // ... none once the room's lights on him add up to this
// The muzzle flash as a light: warm white, bright for a frame or three, reaching a few metres.
constexpr float FLASH_RANGE = 6.0f;
const Vector3 FLASH_COLOR{2.6f, 1.9f, 1.1f};
// The flashlight: a warm-white LED spot, about 42 degrees across, good for a hall's length.
constexpr float LAMP_RANGE = 9.0f, LAMP_HALF = 21.0f * DEG2RAD;
const Vector3 LAMP_COLOR{2.5f, 2.35f, 2.1f};
}  // namespace

bool Game::init(const std::string& room_id) {
    const std::string root = repo_root();
    if (!load_house(room_id)) return false;
    spec_ = rooms_[size_t(room_)];
    plates_.start(root + "/game/assets/rooms");
    if (spec_.shots.empty() || !plates_.need(spec_.id, {spec_.shots.front().id})) { TraceLog(LOG_ERROR, "missing plates for %s", spec_.id.c_str()); return false; }
    plate_ = LoadShaderFromMemory(nullptr, shaders::PLATE_FS);
    l_depth_ = GetShaderLocation(plate_, "u_depth");
    l_near_ = GetShaderLocation(plate_, "u_near");
    l_far_ = GetShaderLocation(plate_, "u_far");
    l_dmax_ = GetShaderLocation(plate_, "u_depthMax");
    char_ = LoadShaderFromMemory(shaders::CHAR_VS, shaders::CHAR_FS);
    char_.locs[SHADER_LOC_MATRIX_MODEL] = GetShaderLocation(char_, "matModel");
    char_.locs[SHADER_LOC_MATRIX_NORMAL] = GetShaderLocation(char_, "matNormal");
    l_cam_ = GetShaderLocation(char_, "u_camPos");
    l_count_ = GetShaderLocation(char_, "u_lightCount");
    l_pos_ = GetShaderLocation(char_, "u_lightPos");
    l_col_ = GetShaderLocation(char_, "u_lightCol");
    l_dir_ = GetShaderLocation(char_, "u_lightDir");
    l_top_ = GetShaderLocation(char_, "u_ambTop");
    l_bot_ = GetShaderLocation(char_, "u_ambBottom");
    l_rim_ = GetShaderLocation(char_, "u_rim");
    l_env_top_ = GetShaderLocation(char_, "u_envTop");
    l_env_bot_ = GetShaderLocation(char_, "u_envBottom");
    l_softbox_ = GetShaderLocation(char_, "u_softbox");
    l_fog_ = GetShaderLocation(char_, "u_fog");
    l_fogr_ = GetShaderLocation(char_, "u_fogRange");
    char_mat_ = LoadMaterialDefault();
    char_mat_.shader = char_;
    // The detail maps (dw/detail.hpp): loaded once, each on its own texture unit for good.
    float tiles[detail::COUNT];
    for (int i = 0; i < detail::COUNT; ++i) {
        Image img = LoadImage((root + "/engine/assets/detail/" + detail::MAPS[i].name + ".png").c_str());
        if (!img.data) img = GenImageColor(1, 1, Color{128, 128, 128, 128});   // missing: flat, the material's own colour
        detail_[i] = LoadTextureFromImage(img);
        UnloadImage(img);
        GenTextureMipmaps(&detail_[i]);
        SetTextureFilter(detail_[i], TEXTURE_FILTER_ANISOTROPIC_8X);
        SetTextureWrap(detail_[i], TEXTURE_WRAP_REPEAT);
        const int unit = detail::FIRST_UNIT + i;
        SetShaderValue(char_, GetShaderLocation(char_, detail::MAPS[i].uniform), &unit, SHADER_UNIFORM_INT);
        tiles[i] = detail::MAPS[i].tile;
    }
    SetShaderValueV(char_, GetShaderLocation(char_, "u_dTile"), tiles, SHADER_UNIFORM_FLOAT, detail::COUNT);
    bind_detail();
    blob_ = LoadShaderFromMemory(nullptr, shaders::BLOB_FS);
    l_blob_ = GetShaderLocation(blob_, "u_strength");
    blob_mat_ = LoadMaterialDefault();
    blob_mat_.shader = blob_;
    blob_mesh_ = GenMeshPlane(1, 1, 1, 1);
    rain_sh_ = LoadShaderFromMemory(nullptr, shaders::RAIN_FS);
    l_rTime_ = GetShaderLocation(rain_sh_, "u_time");
    l_rDist_ = GetShaderLocation(rain_sh_, "u_dist");
    l_rSeed_ = GetShaderLocation(rain_sh_, "u_seed");
    l_rPlate_ = GetShaderLocation(rain_sh_, "u_plate");
    l_rScreen_ = GetShaderLocation(rain_sh_, "u_screen");
    splash_sh_ = LoadShaderFromMemory(nullptr, shaders::SPLASH_FS);
    l_sTime_ = GetShaderLocation(splash_sh_, "u_time");
    l_sCam_ = GetShaderLocation(splash_sh_, "u_cam");
    l_sPlate_ = GetShaderLocation(splash_sh_, "u_plate");
    l_sScreen_ = GetShaderLocation(splash_sh_, "u_screen");
    l_rWin_ = GetShaderLocation(rain_sh_, "u_win");
    l_sWin_ = GetShaderLocation(splash_sh_, "u_win");
    l_sFwd_ = GetShaderLocation(splash_sh_, "u_fwd");
    l_sDepth_ = GetShaderLocation(splash_sh_, "u_depth");
    l_sDmax_ = GetShaderLocation(splash_sh_, "u_depthMax");
    l_fill_ = GetShaderLocation(char_, "u_fill");
    l_lay_ = GetShaderLocation(char_, "u_lay");
    SetShaderValueMatrix(char_, l_lay_, MatrixIdentity());
    l_wet_ = GetShaderLocation(char_, "u_wet");
    init_fx();
    post_ = LoadShaderFromMemory(nullptr, shaders::POST_FS);
    l_time_ = GetShaderLocation(post_, "u_time");
    l_res_ = GetShaderLocation(post_, "u_res");
    l_dynPos_ = GetShaderLocation(plate_, "u_dynPos");
    l_dynCol_ = GetShaderLocation(plate_, "u_dynCol");
    l_dynDir_ = GetShaderLocation(plate_, "u_dynDir");
    if (const char* k = std::getenv("DW_SCALE")) {
        const float s = std::clamp(float(std::atof(k)), 0.5f, 3.0f);
        RW = int(float(W) * s);
        RH = int(float(H) * s);
    }
    rt_ = LoadRenderTexture(RW, RH);
    scene_ = LoadRenderTexture(RW, RH);
    SetTextureFilter(rt_.texture, TEXTURE_FILTER_BILINEAR);
    l_rScene_ = GetShaderLocation(rain_sh_, "u_scene");
    init_shadows();
    init_mirror();
    init_people();
    init_light();
    rlSetClipPlanes(0.05, rlGetCullDistanceFar());   // (raylib's own, 0.01, leaves too little to tell one layer from the next across a square)
    near_ = float(rlGetCullDistanceNear());
    far_ = float(rlGetCullDistanceFar());
    sfx_.init(root + "/game/assets/audio");   // quietly does nothing without an audio device
    fx_.init();
    {   // the pistol's magazine as he holds the gun, to drop when he reloads
        Matrix turn = Character::pistol_hold();
        turn.m12 = turn.m13 = turn.m14 = 0;
        fx_.set_magazine(cast::m92fs(Character::pistol_hold()).load, Vector3Transform(cast::m92fs_well_out(), turn), Vector3Transform({1, 0, 0}, turn));
    }
    settings_ = settings_path.empty() ? Settings{} : Settings::load(settings_path);
    input_.scheme = settings_.scheme;
    hero_ = Character::make(Kind::Survivor);
    init_status();
    reset_fight();   // builds the storey and walks him into the first room
    animate(0.0f);
    return true;
}

void Game::shutdown() {
    unload_status();
    plates_.stop();
    for (Mesh& m : pane_meshes_)
        if (m.vertexCount > 0) UnloadMesh(m);
    pane_meshes_.clear();
    for (Mesh& m : leaf_meshes_)
        if (m.vertexCount) UnloadMesh(m);
    leaf_meshes_.clear();
    hero_.unload();
    for (auto& e : enemies_) e.body.unload();
    enemies_.clear();
    fx_.shutdown();
    sfx_.shutdown();
    UnloadMesh(blob_mesh_);
    for (auto& t : detail_) UnloadTexture(t);
    UnloadShader(plate_); UnloadShader(char_); UnloadShader(blob_); UnloadShader(post_); UnloadShader(rain_sh_); UnloadShader(splash_sh_);
    UnloadRenderTexture(rt_);
    UnloadRenderTexture(scene_);
    unload_mirror();
    unload_people();
    unload_light();
    for (auto& sm : shadows_) {
        rlUnloadTexture(sm.rt.depth.id);
        rlUnloadTexture(sm.rt.texture.id);
        rlUnloadFramebuffer(sm.rt.id);
    }
}

void Game::init_shadows() {
    for (auto& sm : shadows_) {
        RenderTexture2D& t = sm.rt;
        t.id = rlLoadFramebuffer();
        t.texture.id = rlLoadTexture(nullptr, SHADOW_RES, SHADOW_RES, PIXELFORMAT_UNCOMPRESSED_R8G8B8A8, 1);   // unused; some drivers want one
        t.texture.width = t.texture.height = SHADOW_RES;
        t.texture.format = PIXELFORMAT_UNCOMPRESSED_R8G8B8A8;
        t.texture.mipmaps = 1;
        t.depth.id = rlLoadTextureDepth(SHADOW_RES, SHADOW_RES, false);   // a texture, so shaders can read it
        t.depth.width = t.depth.height = SHADOW_RES;
        t.depth.format = 19;
        t.depth.mipmaps = 1;
        rlEnableFramebuffer(t.id);
        rlFramebufferAttach(t.id, t.texture.id, RL_ATTACHMENT_COLOR_CHANNEL0, RL_ATTACHMENT_TEXTURE2D, 0);
        rlFramebufferAttach(t.id, t.depth.id, RL_ATTACHMENT_DEPTH, RL_ATTACHMENT_TEXTURE2D, 0);
        if (!rlFramebufferComplete(t.id)) TraceLog(LOG_WARNING, "shadows: framebuffer incomplete");
        rlDisableFramebuffer();
    }
    l_depthOnly_ = GetShaderLocation(char_, "u_depthOnly");
    l_shLight_ = GetShaderLocation(char_, "u_shadowLight");
    l_pInvView_ = GetShaderLocation(plate_, "u_invView");
    l_pTan_ = GetShaderLocation(plate_, "u_tanHalf");
    l_pSh0_ = GetShaderLocation(plate_, "u_shadow0");
    l_pSh1_ = GetShaderLocation(plate_, "u_shadow1");
    l_pShL_ = GetShaderLocation(plate_, "u_shadowL");
    l_pDynSh_ = GetShaderLocation(plate_, "u_dynShadow");
    for (int k = 0; k < 2; ++k) {
        l_shVP_[k] = GetShaderLocation(char_, TextFormat("u_shadowVP[%d]", k));
        l_pShVP_[k] = GetShaderLocation(plate_, TextFormat("u_shadowVP[%d]", k));
    }
    bind_shadows();
}

void Game::set_lights(const Vector4* pos, const Vector4* col, const Vector4* dir, int n) {
    light_n_ = n;
    for (int i = 0; i < 8; ++i) { light_pos_[i] = pos[i]; light_col_[i] = col[i]; light_dir_[i] = dir[i]; }
    SetShaderValue(char_, l_count_, &n, SHADER_UNIFORM_INT);
    SetShaderValueV(char_, l_pos_, pos, SHADER_UNIFORM_VEC4, 8);
    SetShaderValueV(char_, l_col_, col, SHADER_UNIFORM_VEC4, 8);
    SetShaderValueV(char_, l_dir_, dir, SHADER_UNIFORM_VEC4, 8);
}

// Draw the casters' depth as one light sees them, into shadow map k.
void Game::shadow_pass(int k, const Camera3D& from, double near_d, double far_d, const std::vector<const Character*>& casters) {
    const double keep_near = rlGetCullDistanceNear(), keep_far = rlGetCullDistanceFar();
    rlSetClipPlanes(near_d, far_d);   // tight: precise depth
    const unsigned t1 = char_mat_.maps[MATERIAL_MAP_METALNESS].texture.id, t2 = char_mat_.maps[MATERIAL_MAP_NORMAL].texture.id;
    char_mat_.maps[MATERIAL_MAP_METALNESS].texture.id = 0;   // never sample a map while drawing into it
    char_mat_.maps[MATERIAL_MAP_NORMAL].texture.id = 0;
    BeginTextureMode(shadows_[k].rt);
    ClearBackground(WHITE);
    BeginMode3D(from);
    shadows_[k].vp = MatrixMultiply(rlGetMatrixModelview(), rlGetMatrixProjection());
    const int one = 1, zero = 0;
    SetShaderValue(char_, l_depthOnly_, &one, SHADER_UNIFORM_INT);
    rlDisableBackfaceCulling();
    for (const Character* ch : casters) ch->draw(char_mat_, true);
    rlEnableBackfaceCulling();
    SetShaderValue(char_, l_depthOnly_, &zero, SHADER_UNIFORM_INT);
    EndMode3D();
    EndTextureMode();
    char_mat_.maps[MATERIAL_MAP_METALNESS].texture.id = t1;
    char_mat_.maps[MATERIAL_MAP_NORMAL].texture.id = t2;
    rlSetClipPlanes(keep_near, keep_far);
}

namespace {
// A perspective view from `lp` that frames every point within `r` of `c`; false if it can't
// (the light is among them, or so close it would need a fisheye).
bool frame_from(Vector3 lp, Vector3 c, float r, Camera3D& lc, double& near_d, double& far_d) {
    const float dist = Vector3Distance(lp, c);
    if (dist < 0.5f) return false;
    lc = {};
    lc.position = lp;
    lc.target = c;
    lc.up = std::fabs(Vector3Normalize(Vector3Subtract(c, lp)).y) > 0.95f ? Vector3{0, 0, 1} : Vector3{0, 1, 0};
    lc.fovy = 2.0f * std::atan(r / dist) * RAD2DEG * 1.05f;
    lc.projection = CAMERA_PERSPECTIVE;
    near_d = std::max(0.05, double(dist - r - 0.3f));
    far_d = double(dist + r + 0.5f);
    return lc.fovy <= 165.0f;   // a hanging lamp right overhead would need a wider view than that
}
}  // namespace

void Game::render_shadows(const std::vector<const Character*>& casters, const std::vector<const Character*>& gun_lit) {
    for (auto& sm : shadows_) sm.light = sm.dyn = -1;
    if (light_n_ == 0) return;
    int used = 0;
    // The flash, then the flashlight: only a shadow map can hold back the light they add to the
    // painting, where a Drowned stands in the way.
    for (int slot = 0; slot < 2 && !gun_lit.empty(); ++slot) {
        const int li = slot == 0 ? flash_light_ : lamp_light_;
        if (li < 0) continue;
        const Vector4 p = light_pos_[li];
        const Vector3 lp{p.x, p.y, p.z};
        Camera3D lc{};
        double nd = 0.08, fd = p.w;
        if (slot == 1) {   // the flashlight: exactly its cone
            const Vector4 d = light_dir_[li];
            lc.position = lp;
            lc.target = Vector3Add(lp, {d.x, d.y, d.z});
            lc.up = std::fabs(d.y) > 0.95f ? Vector3{0, 0, 1} : Vector3{0, 1, 0};
            lc.fovy = 2.0f * std::acos(std::clamp(d.w, 0.0f, 1.0f)) * RAD2DEG * 1.1f;
            lc.projection = CAMERA_PERSPECTIVE;
        } else {           // the flash: framing the Drowned within its reach
            Vector3 c{};
            int n = 0;
            for (const Character* ch : gun_lit)
                if (Vector3Distance(ch->joint(J_PELVIS), lp) < p.w) { c = Vector3Add(c, ch->joint(J_PELVIS)); ++n; }
            if (n == 0) continue;
            c = Vector3Scale(c, 1.0f / float(n));
            float r = 0;
            for (const Character* ch : gun_lit)
                if (Vector3Distance(ch->joint(J_PELVIS), lp) < p.w) r = std::max(r, Vector3Distance(ch->joint(J_PELVIS), c));
            if (!frame_from(lp, c, r + 1.15f, lc, nd, fd)) continue;
        }
        shadow_pass(used, lc, nd, fd, gun_lit);
        shadows_[used].light = li;
        shadows_[used].dyn = slot;
        ++used;
    }
    if (used >= 2 || casters.empty()) return;
    // The room's lamps: the brightest on the characters, framing all of them.
    Vector3 c{};
    for (const Character* ch : casters) c = Vector3Add(c, ch->joint(J_PELVIS));
    c = Vector3Scale(c, 1.0f / float(casters.size()));
    float r = 0;
    for (const Character* ch : casters) r = std::max(r, Vector3Distance(ch->joint(J_PELVIS), c));
    r += 1.15f;   // a character reaches about a metre from its hips (hair, raised arms)
    struct Pick { int i; float e; };
    Pick picks[8];
    int np = 0;
    for (int i = 0; i < static_lights_; ++i) {
        const Vector4 p = light_pos_[i], col = light_col_[i];
        const int kind = int(col.w + 0.5f);
        if (kind == 2 || kind == 6 || kind == 7) continue;          // suns, soft panels: none
        const float dist = Vector3Distance({p.x, p.y, p.z}, c);
        const float x = std::clamp(1.0f - std::pow(dist / std::max(p.w, 1e-3f), 4.0f), 0.0f, 1.0f);
        const float e = (col.x + col.y + col.z) * (kind >= 4 ? 1.0f / (dist * dist + 0.02f) : x * x / (1.0f + dist * dist * 0.35f));
        if (e > 0.02f && np < 8) picks[np++] = {i, e};
    }
    for (int k = 0; k < std::min(np, 2); ++k)   // the brightest two to the front (all we need)
        for (int m = k + 1; m < np; ++m)
            if (picks[m].e > picks[k].e) std::swap(picks[k], picks[m]);
    for (int k = 0; k < np && used < 2; ++k) {
        const Vector4 p = light_pos_[picks[k].i];
        Camera3D lc{};
        double nd = 0, fd = 0;
        if (!frame_from({p.x, p.y, p.z}, c, r, lc, nd, fd)) continue;
        shadow_pass(used, lc, nd, fd, casters);
        shadows_[used].light = picks[k].i;
        ++used;
    }
}

void Game::bind_detail() {
    for (int i = 0; i < detail::COUNT; ++i) {
        rlActiveTextureSlot(detail::FIRST_UNIT + i);
        rlEnableTexture(detail_[i].id);
    }
    rlActiveTextureSlot(0);
}

void Game::bind_shadows() {
    bind_detail();   // (cheap, and safe against anything that used those units since)
    int which[2], dyn_map[2] = {-1, -1};
    Vector4 pl[2];
    for (int k = 0; k < 2; ++k) {
        const ShadowMap& sm = shadows_[k];
        which[k] = sm.light;
        const Vector4 p = sm.light >= 0 ? light_pos_[sm.light] : Vector4{0, 0, 0, 0};
        // A room lamp's shadow darkens the painting (the lamp is painted in); the flash's and the
        // flashlight's hold back the light they add instead.
        float hard = 1.0f;
        for (size_t i = 0; i < std::min(spec_.lights.size(), std::size(light_slot_)); ++i)
            if (light_slot_[i] == sm.light && sm.light >= 0) hard = spec_.lights[i].shadow;
        pl[k] = {p.x, p.y, p.z, sm.light >= 0 && sm.dyn < 0 ? hard : 0.0f};
        if (sm.dyn >= 0) dyn_map[sm.dyn] = k;
        SetShaderValueMatrix(char_, l_shVP_[k], sm.vp);
        SetShaderValueMatrix(plate_, l_pShVP_[k], sm.vp);
    }
    SetShaderValueV(char_, l_shLight_, which, SHADER_UNIFORM_INT, 2);
    SetShaderValueV(plate_, l_pShL_, pl, SHADER_UNIFORM_VEC4, 2);
    SetShaderValueV(plate_, l_pDynSh_, dyn_map, SHADER_UNIFORM_INT, 2);
    char_mat_.maps[MATERIAL_MAP_METALNESS].texture = shadows_[0].rt.depth;   // the shader's texture1
    char_mat_.maps[MATERIAL_MAP_NORMAL].texture = shadows_[1].rt.depth;      // the shader's texture2
}

void Game::cut_to(const std::string& id) {
    plates_.need(spec_.id, {id});   // (streamed in ahead of him; if he outran it, a hitch rather than no picture)
    for (const auto& s : spec_.shots)
        if (s.id == id) {
            shot_ = id;
            cam_.position = {s.pos.x, s.pos.y, s.pos.z};
            cam_.target = {s.look_at.x, s.look_at.y, s.look_at.z};
            cam_.up = {0, 1, 0};
            cam_.fovy = s.fov;   // vertical FOV, exactly as Blender rendered it
            cam_.projection = CAMERA_PERSPECTIVE;
            view_cut_ = true;
        }
}

void Game::upload_lights() {
    Vector4 pos[8]{}, col[8]{}, dir[8]{};
    int n = 0;
    const bool real = use_real_light();
    // Eight lamps fit the shader. A room lit for real keeps two places for the flash and the torch; its first
    // four lamps have their shadows measured (reaching(), CHAR_FS) and stay put (lamps_on).
    size_t order[MAX_LAMPS];
    size_t lamps = std::min<size_t>(spec_.lights.size(), 8);
    std::iota(order, order + lamps, size_t{0});
    if (real) lamps = lamps_on(spec_.lights, {player_.x, 1.0f, player_.z}, shot_, 6, order);
    for (size_t i = 0; i < std::size(light_slot_); ++i) light_slot_[i] = -1;
    for (size_t k = 0; k < lamps; ++k, ++n) {
        const size_t i = order[k];
        light_slot_[i] = n;
        const Light& L = spec_.lights[i];
        float flick = L.flicker ? 0.88f + 0.08f * std::sin(time_ * 13.0f + i) + 0.04f * std::sin(time_ * 31.0f + i * 2) : 1.0f;
        if (real) { real_lamp(L, flick, pos[n], col[n], dir[n]); continue; }
        float e = L.energy * LIGHT_SCALE * flick;
        int type = L.kind == "sun" ? 2 : (L.kind == "spot" || L.kind == "area") ? 1 : 0;
        pos[n] = {L.pos.x, L.pos.y, L.pos.z, L.range};
        col[n] = {L.color.x * e, L.color.y * e, L.color.z * e, float(type)};
        if (type == 2) {
            Vector3 d = Vector3Normalize({-L.dir_from.x, -L.dir_from.y, -L.dir_from.z});
            dir[n] = {d.x, d.y, d.z, 0};
        } else if (type == 1) {
            Vector3 d = Vector3Normalize({L.look_at.x - L.pos.x, L.look_at.y - L.pos.y, L.look_at.z - L.pos.z});
            float half = (L.kind == "area" ? 120.0f : L.spot_angle) * 0.5f * DEG2RAD;
            dir[n] = {d.x, d.y, d.z, std::cos(half)};
        }
    }
    static_lights_ = n;
    flash_light_ = lamp_light_ = -1;
    // The muzzle flash: one more light on the characters, and a light the painted room never saw
    // (the plate shader relights the painting with it, from the painted depth).
    Vector4 dpos[2]{}, dcol[2]{}, ddir[2]{};
    const float fp = fx_.flash_power();
    if (fp > 0) {
        const Vector3 at = fx_.flash_pos();
        const Vector3 c = Vector3Scale(FLASH_COLOR, fp / 4.0f);
        dpos[0] = {at.x, at.y, at.z, FLASH_RANGE};
        dcol[0] = {c.x, c.y, c.z, 0};
        if (n < 8) { pos[n] = dpos[0]; col[n] = dcol[0]; flash_light_ = n++; }
    }
    Vector3 fire{};
    if (const Vector4 b = blast_light(fire); b.w > 0) {   // (a fireball outshines any muzzle)
        dpos[0] = b;
        dcol[0] = {fire.x, fire.y, fire.z, 0};
        if (flash_light_ < 0 && n < 8) flash_light_ = n++;
        if (flash_light_ >= 0) pos[flash_light_] = dpos[0], col[flash_light_] = dcol[0];
    }
    if (flashlight && hero_.has_lamp()) {
        const Vector3 at = hero_.lamp(), d = hero_.lamp_dir();
        dpos[1] = {at.x, at.y, at.z, LAMP_RANGE};
        dcol[1] = {LAMP_COLOR.x, LAMP_COLOR.y, LAMP_COLOR.z, 1};   // w: a spot
        ddir[1] = {d.x, d.y, d.z, std::cos(LAMP_HALF)};
        if (n < 8) { pos[n] = dpos[1]; col[n] = {LAMP_COLOR.x, LAMP_COLOR.y, LAMP_COLOR.z, 1}; dir[n] = ddir[1]; lamp_light_ = n++; }
    }
    SetShaderValueV(plate_, l_dynPos_, dpos, SHADER_UNIFORM_VEC4, 2);
    SetShaderValueV(plate_, l_dynCol_, dcol, SHADER_UNIFORM_VEC4, 2);
    SetShaderValueV(plate_, l_dynDir_, ddir, SHADER_UNIFORM_VEC4, 2);
    set_lights(pos, col, dir, n);
    const float top[3] = {0.03f, 0.034f, 0.046f}, bot[3] = {0.011f, 0.009f, 0.007f}, rim[3] = {0.1f, 0.12f, 0.16f};
    const float fog[3] = {0.006f, 0.007f, 0.009f}, fogr[2] = {5.0f, 16.0f};
    const float env_top[3] = {0.07f, 0.075f, 0.09f}, env_bot[3] = {0.02f, 0.017f, 0.014f};   // a dark hall to mirror
    const float no_softbox = 0;
    SetShaderValue(char_, l_softbox_, &no_softbox, SHADER_UNIFORM_FLOAT);
    SetShaderValue(char_, l_top_, top, SHADER_UNIFORM_VEC3);
    SetShaderValue(char_, l_bot_, bot, SHADER_UNIFORM_VEC3);
    SetShaderValue(char_, l_rim_, rim, SHADER_UNIFORM_VEC3);
    SetShaderValue(char_, l_env_top_, env_top, SHADER_UNIFORM_VEC3);
    SetShaderValue(char_, l_env_bot_, env_bot, SHADER_UNIFORM_VEC3);
    SetShaderValue(char_, l_fog_, fog, SHADER_UNIFORM_VEC3);
    SetShaderValue(char_, l_fogr_, fogr, SHADER_UNIFORM_VEC2);
    // The fill: a soft light from the camera's side on the characters, as much as the room's own
    // lights leave him in the dark (none where a lamp is on him), so he never goes black on the picture.
    float lit = 0;
    const Vector3 chest{player_.x, 1.3f, player_.z};
    for (int i = 0; i < static_lights_; ++i) {
        const float lum = 0.2126f * col[i].x + 0.7152f * col[i].y + 0.0722f * col[i].z;
        if (col[i].w > 1.5f) { lit += lum; continue; }   // (the sun, or the moon: everywhere)
        const Vector3 d{pos[i].x - chest.x, pos[i].y - chest.y, pos[i].z - chest.z};
        const float dist = std::sqrt(d.x * d.x + d.y * d.y + d.z * d.z);
        const float x = std::clamp(1.0f - std::pow(dist / std::max(pos[i].w, 1e-3f), 4.0f), 0.0f, 1.0f);
        float att = x * x / (1.0f + dist * dist * 0.35f);
        if (col[i].w > 0.5f && dist > 1e-3f) {   // a spot: only inside its cone
            const float c = -(d.x * dir[i].x + d.y * dir[i].y + d.z * dir[i].z) / dist, e0 = dir[i].w, e1 = e0 + (1.0f - e0) * 0.3f;
            const float k = std::clamp((c - e0) / std::max(e1 - e0, 1e-4f), 0.0f, 1.0f);
            att *= k * k * (3 - 2 * k);
        }
        lit += lum * att;
    }
    const float k = std::clamp(lit / FILL_LIT, 0.0f, 1.0f), f = FILL * (1.0f - k * k * (3 - 2 * k));
    const float fk = real ? f * 0.3f * std::exp2(spec_.exposure) : f;   // (the probe has the room's own bounce in it: only a breath more, so he never goes quite black)
    const float fill[3] = {0.82f * fk, 0.9f * fk, 1.0f * fk};
    SetShaderValue(char_, l_fill_, fill, SHADER_UNIFORM_VEC3);
    const float wet = spec_.rain ? 1.0f : 0.0f;   // out in the rain, whatever faces the sky is wet (CHAR_FS)
    SetShaderValue(char_, l_wet_, &wet, SHADER_UNIFORM_FLOAT);
}

void Game::collide(float& x, float& z, float r) const {
    for (int it = 0; it < 3; ++it)
        for (const auto& b : solid_) {
            const float far = b.hx + b.hz + r;   // (a street has thousands: most are nowhere near)
            if (std::fabs(x - b.cx) < far && std::fabs(z - b.cz) < far) resolve_circle_obb(x, z, r, b);
        }
}

void Game::animate(float dt) {
    hero_.place({player_.x, pmode_ == PMode::Grabbed ? grab::air(grab_) : 0.0f, player_.z}, player_.yaw);
    hero_.weight = mover_.body;
    hero_.express(dt, face_cue());
    shape_grab(nullptr, dt);
    hero_.animate(player_.pose, player_.speed, dt, aim_pitch_);
    fx_.follow_flash(hero_.muzzle(), hero_.barrel_dir());   // the flame stays on the barrel as it kicks
    for (auto& e : enemies_) {
        if (!e.active) continue;
        // Rising out of the water: it comes up from under the floor (the painted water hides it).
        const float k = e.rise >= 0 ? 1.0f - (1.0f - e.rise) * (1.0f - e.rise) : 1.0f;
        e.body.place({e.a.x, -1.75f * (1.0f - k), e.a.z}, e.a.yaw);
        if (e.brain.dead() && e.dead_t > 6) continue;   // (it lies where it lies: nothing of it moves any more)
        // Nobody sees the ones out of the picture: they move on in bigger steps, 15 a second, and cost a quarter.
        e.owed += dt;
        if (e.owed < 1.0f / 15 && !e.brain.dead() && !in_frame(e.a.x, e.a.z)) continue;
        if (e.a.pose == Pose::Grapple || e.crawling) shape_grab(&e, e.owed);
        e.body.animate(e.a.pose, e.a.speed, e.owed);
        e.owed = 0;
    }
}

// The way across the floor (x, z) the stick or the keys push him now; its length is how hard.
Vector2 Game::push_way() const {
    if (!settings_.tank) return stick_world(in_.move, frame_fwd_);
    const V2 f = forward_from_yaw(player_.yaw);
    const float k = std::max(0.0f, in_.move.y);
    return {f.x * k, f.z * k};
}

void Game::update(float dt) {
    plates_.pump(2);   // the rooms next door, a couple of plates a frame
    input_.scheme = settings_.scheme;
    in_ = input_.poll();
    in_.move = {in_.move.x + staged_in_.x, in_.move.y + staged_in_.y};   // (capture setups hold the stick from code)
    in_.down[ACT_AIM] = in_.down[ACT_AIM] || staged_aim_;
    in_.down[ACT_INTERACT] = in_.down[ACT_INTERACT] || staged_hold_;
    in_.down[ACT_RUN] = in_.down[ACT_RUN] || staged_run_;
    if (staged_sneak_) in_.move = Vector2Scale(in_.move, 0.25f);
    if (staged_hit_ >= 0) { in_.pressed[staged_hit_] = in_.down[staged_hit_] = true; staged_hit_ = -1; }
    time_ += dt;
    banner_t_ -= dt;
    if (IsKeyPressed(KEY_F3)) debug = !debug;
    if (title_) { update_title(dt); return; }   // the title screen: nothing moves under it
    // A line of text being read (something looked at, a locked door): time stands still.
    if (!text_queue_.empty()) {
        ui_t_ += dt;
        text_t_ += dt;
        if (in_.hit(ACT_CONFIRM) || in_.hit(ACT_BACK)) {
            if (size_t(text_t_ * 55.0f) < text_queue_.front().size()) {
                text_t_ = 1e3f;   // the rest at once
            } else {
                text_queue_.erase(text_queue_.begin());
                text_t_ = 0;
                sfx_.play("ui_move", 0.8f);
            }
        }
        return;
    }
    // The case open (or something found): time stands still.
    if (status_.is_open()) {
        update_status(dt);
        return;
    }
    if (in_.hit(ACT_PAUSE) && pmode_ != PMode::Dead) {
        paused_ = !paused_;
        menu_sel_ = 0;
        sfx_.play("ui_confirm");
    } else if (paused_) {
        update_menu();
    }
    if (paused_) return;   // time stands still
    if (end_t_ >= 0) {   // the end: nothing moves now; once its last line is up, a press goes to the title
        end_t_ += dt;
        if (death::end_over(end_t_) && in_.hit(ACT_CONFIRM)) { sfx_.play("ui_confirm"); open_title(); }
        return;
    }
    if (beat_.busy()) {   // between storeys: the dark, his steps on the stairs, the other floor
        const float before = beat_.t;
        const Beat::Phase ph = beat_.phase;
        if (beat_.update(dt) == Beat::Event::Swap) finish_beat();
        else if (beat_.phase != Beat::Phase::Out && Vector2Length(in_.move) < 0.2f) frame_ = {};   // let go in the dark: the new camera's way
        if (ph == Beat::Phase::Hold && std::floor(before / 0.26f) != std::floor(beat_.t / 0.26f))
            stair_step();
        update_view(dt);   // (on the new shot as the picture comes up)
        return;
    }
    if (in_.hit(ACT_STATUS) && pmode_ != PMode::Dead && pmode_ != PMode::Grabbed) {   // the case
        status_.open(status::Tab::Items);
        for (size_t i = 0; i < storeys_.size(); ++i)   // the map opens on the floor he's on
            if (storeys_[i] == worldmap::page(spec_.floor)) status_.show_floor(int(i));
        sfx_.play("case_open");
        return;
    }
    if (in_.hit(ACT_FLASHLIGHT)) { flashlight = !flashlight; sfx_.play("flashlight"); }   // its switch clicks
    // The slow-motion beat after a perfect dodge (an option): the world slows, then catches up.
    slowmo_t_ = std::max(0.0f, slowmo_t_ - dt);
    beat_t_ = std::max(0.0f, beat_t_ - dt);
    stop_t_ = std::max(0.0f, stop_t_ - dt);
    const float slow = std::max(slowmo_t_, beat_t_);
    time_scale_ = stop_t_ > 0 ? 0.05f : slow > 0.2f ? 0.3f : slow > 0 ? 1.0f - 0.7f * slow / 0.2f : 1.0f;
    const float g = dt * time_scale_;
    sfx_.listen(ear(), ear_right());
    // This storey's solids: walls, props and the door leaves where they hang now.
    solid_.assign(statics_.begin(), statics_.end());
    shut_.clear();
    for (size_t i = 0; i < leaves_.size(); ++i) {
        if (rooms_[size_t(doorways_[i].a)].floor != storey_ || doorways_[i].passage) continue;
        solid_.push_back(leaves_[i].collider());
        if (!leaves_[i].passable() && !doorways_[i].grate && !doorways_[i].glass) shut_.push_back(leaves_[i].collider());   // (bars, glass: seen through)
    }
    for (const Bottle& b : bottles_)
        if (!b.gone) solid_.push_back({b.at.x, b.at.z, 0.14f, 0.14f, 0});
    update_player(g);
    update_doors(g, push_way(), std::min(1.0f, Vector2Length(in_.move)));
    if (wake_t_ >= 0 && (wake_t_ -= g) < 0) wake(wake_flag_);
    mind_the_way(g);
    update_enemies(g);
    update_fights(g);
    fx_.update(g);
    update_fx(g);   // (the street's fires, sparks and beacons: they pause with the game)
    landings();     // what falls to the floor is heard where it falls
    // Through a doorway into the next room: no loading, just a cut to its camera. Once he's a step
    // (STAY) past the line, not on it: a foot either side of a doorway's line or a zone's edge never
    // cuts the picture to and fro (each cut turns the screen's directions round).
    constexpr float STAY = 0.35f;
    if (const int r = house::room_at(rooms_, storey_, player_.x, player_.z, room_, STAY); r >= 0 && r != room_) enter_room(r);
    if (peek_ < 0) {
        std::string next = select_shot(spec_.zones(), shot_, player_.x, player_.z, STAY);
        if (next != shot_) cut_to(next);
    }
    if (std::hypot(player_.x - stream_at_.x, player_.z - stream_at_.y) > streaming::RESTREAM) stream_plates();
    animate(g);
    foley(g);          // feet, falls and voices, from the bodies as they are this frame
    upload_lights();   // after the pose: the flash light sits where the muzzle is now
    update_view(dt);   // (the camera operator keeps real time, through a slow-motion beat too)
}

// ── The title screen ────────────────────────────────────────────────────────────
void Game::open_title() {
    title_ = true;
    title_t_ = 0;
    leave_t_ = -1;
    title_sel_ = title::NEW_GAME;
    paused_ = false;
    sfx_.quiet(0.5f);
    ambience_ = "title_drone";   // (so the first room's own sound comes back as he steps into it)
    sfx_.ambience(ambience_);
}

void Game::update_title(float dt) {
    title_t_ += dt;
    if (leave_t_ >= 0) {   // New Game: the dark comes down, then he's in the house, fresh
        if (title::gone(leave_t_ += dt)) {
            title_ = false;
            end_t_ = -1;
            reset_fight();
            hero_.settle();   // (as he was posed at the route's end: not for a frame here)
            animate(0.0f);
        }
        return;
    }
    if (!title::choosing(title_t_)) return;
    if (in_.nav_y) { title_sel_ = title::next(title_sel_, in_.nav_y); sfx_.play("ui_move"); }
    if (in_.hit(ACT_CONFIRM)) {
        sfx_.play("ui_confirm");
        if (title_sel_ == title::NEW_GAME) leave_t_ = 0;
        else quit_ = true;
    }
}

// ── The pause menu ──────────────────────────────────────────────────────────────
namespace {
// resume, controller layout, run, quick turn on back + Circle, slow motion, movement, breaking free, quit
constexpr int MENU_ITEMS = 8;
}

void Game::update_menu() {
    // Closing the menu takes this frame's presses with it: the button that resumed (Cross, Circle)
    // mustn't also kick, dodge or turn him as play picks up again on this same frame.
    auto resume = [this] { paused_ = false; std::fill(std::begin(in_.pressed), std::end(in_.pressed), false); };
    if (in_.hit(ACT_BACK)) { resume(); return; }
    if (in_.nav_y) { menu_sel_ = (menu_sel_ - in_.nav_y + MENU_ITEMS) % MENU_ITEMS; sfx_.play("ui_move"); }
    const int change = in_.nav_x != 0 ? in_.nav_x : in_.hit(ACT_CONFIRM) ? 1 : 0;
    switch (menu_sel_) {
        case 0: if (in_.hit(ACT_CONFIRM)) resume(); return;
        case 1:
            if (!change) return;
            settings_.scheme = Scheme((int(settings_.scheme) + change + int(Scheme::Count)) % int(Scheme::Count));
            input_.scheme = settings_.scheme;
            break;
        case 2:
            if (!change) return;
            settings_.run = RunMode((int(settings_.run) + change + int(RunMode::Count)) % int(RunMode::Count));
            break;
        case 3: if (!change) return; settings_.back_turn = !settings_.back_turn; break;
        case 4: if (!change) return; settings_.slowmo = !settings_.slowmo; break;
        case 5: if (!change) return; settings_.tank = !settings_.tank; break;
        case 6: if (!change) return; settings_.hold_free = !settings_.hold_free; break;
        default: if (in_.hit(ACT_CONFIRM)) quit_ = true; return;
    }
    save_settings();
    sfx_.play("ui_confirm");
}

void Game::draw_menu() const {
    const int sw = GetScreenWidth(), sh = GetScreenHeight(), fs = std::max(14, sh / 26), x = sw / 2 - fs * 11, y0 = sh * 33 / 200;
    const int step = fs * 3 / 2, hs = std::max(12, fs * 3 / 4);
    DrawRectangle(0, 0, sw, sh, Color{0, 0, 0, 175});
    DrawText("PAUSED", x, y0 - fs * 3, fs * 2, Color{200, 190, 170, 255});
    const Scheme s = settings_.scheme;
    const char* circle = pad_button_name(pad_button(s, ACT_BACK_TURN));
    const std::string run_button = pad_button_name(pad_button(s, ACT_RUN_HOLD));
    const std::string run = settings_.run == RunMode::HoldButton ? "Hold " + run_button : run_mode_name(settings_.run);
    const std::string items[MENU_ITEMS] = {
        "Resume",
        std::string("Controller layout:  < ") + scheme_name(s) + " >",
        "Run:  < " + run + " >",
        std::string("Quick turn on stick back + ") + circle + ":  < " + (settings_.back_turn ? "On" : "Off") + " >",
        std::string("Slow motion on a perfect dodge:  < ") + (settings_.slowmo ? "On" : "Off") + " >",
        std::string("Movement:  < ") + (settings_.tank ? "Tank (classic)" : "Modern") + " >",
        std::string("Break free of a grab:  < ") + (settings_.hold_free ? "Hold the button" : "Tap the button") + " >",
        "Quit"};
    for (int i = 0; i < MENU_ITEMS; ++i) {
        const bool sel = i == menu_sel_;
        DrawText(items[i].c_str(), x, y0 + i * step, fs, sel ? Color{235, 225, 200, 255} : Color{130, 122, 112, 255});
        if (sel) DrawText(">", x - fs, y0 + i * step, fs, Color{170, 20, 16, 255});
    }
    // What the highlighted option means, in a line (by default, how he moves under the run option).
    std::string what;
    if (menu_sel_ == 3)
        what = !back_turn_shares_dodge(s) ? std::string("In this layout ") + circle + " turns him on its own; this matters in Type B and C, where it dodges."
               : std::string("Stick back (behind him) and ") + circle + ": he turns round. " + circle + " alone, or with the stick any other way, dodges.";
    else if (menu_sel_ == 6)
        what = std::string("When one of them has hold of him: ") + (settings_.hold_free ? "hold " : "tap ") + pad_button_name(pad_button(s, ACT_INTERACT)) + " (E) until he's loose.";
    else if (settings_.run == RunMode::Analog)
        what = "Left stick: a light touch sneaks (he barely makes a sound), half way walks, all the way runs.";
    else
        what = "Left stick: a light touch sneaks, further walks; " +
               (settings_.run == RunMode::StickHold     ? std::string("hold L3 in to run.")
                : settings_.run == RunMode::StickToggle ? std::string("click L3 to run, until the stick comes back.")
                                                        : "hold " + run_button + " to run (it fires only when aiming).");
    int y = y0 + MENU_ITEMS * step + fs / 4;
    auto line = [&](const char* t, Color c) {   // kept on screen, however long
        DrawText(t, std::max(fs / 2, std::min(x, sw - MeasureText(t, hs) - fs / 2)), y, hs, c);
    };
    line(what.c_str(), Color{170, 160, 140, 235});
    y += hs + fs / 2;
    // The chosen layout at a glance.
    const int acts[] = {ACT_AIM, ACT_FIRE, ACT_DODGE, ACT_KICK, ACT_QUICK_TURN, ACT_RELOAD, ACT_STATUS, ACT_FLASHLIGHT, ACT_WEAPON_1, ACT_WEAPON_2,
                        ACT_RUN};
    const std::string turn = std::string(pad_button_name(pad_button(s, ACT_QUICK_TURN))) +
                             (settings_.back_turn && back_turn_shares_dodge(s) ? std::string(", back + ") + circle : "");
    const std::string run_with = settings_.run == RunMode::Analog ? "push all the way"
                                 : settings_.run == RunMode::HoldButton ? run_button
                                                                        : "L3";
    const size_t n = sizeof(acts) / sizeof(acts[0]);
    int label_w = 0;   // the buttons in a column of their own, past the longest name
    for (int a : acts) label_w = std::max(label_w, MeasureText(act_name(a), hs));
    label_w += hs;
    for (size_t i = 0; i < n; ++i) {
        const int col = int(i % 2), row = int(i / 2), cx = x + col * (label_w + fs * 10), cy = y + row * (hs + 6);
        const char* b = acts[i] == ACT_QUICK_TURN ? turn.c_str() : acts[i] == ACT_RUN ? run_with.c_str() : pad_button_name(pad_button(s, acts[i]));
        DrawText(act_name(acts[i]), cx, cy, hs, Color{150, 142, 130, 230});
        DrawText(b, cx + label_w, cy, hs, Color{150, 142, 130, 230});
    }
    y += int((n + 1) / 2) * (hs + 6) + fs / 2;
    line("Aim: the right stick moves the aim over the body (head, arms, legs); flick it to switch target.", Color{120, 114, 104, 220});
    y += hs + 6;
    line("The button of the gun in his hands puts it away; aiming takes it out again.", Color{120, 114, 104, 220});
}

// The capture setups (--capture): the first four are posed (no AI); the rest play the fight out,
// with the aim held and the trigger pulled from here, and stop on the frame worth looking at.
std::string Game::stage(int i) {
    constexpr float DT = 1.0f / 60;
    establish_ = std::getenv("DW_CAPTURE_ESTABLISH") != nullptr;   // (the settled view, unless asked)
    auto run = [&](float seconds) { for (float t = 0; t < seconds; t += DT) update(DT); };
    auto join = [&](size_t k, float x, float z, float yaw, EState st) -> Enemy& {
        Enemy& e = enemies_[std::min(k, enemies_.size() - 1)];
        e.active = true;
        e.a = {x, z, yaw};
        e.brain.go(st);
        return e;
    };
    // The stick pushed toward a direction on the ground (the stick is camera-relative, as the player's is).
    auto stick_toward = [&](float wx, float wz, float tilt) {
        Vector3 f = Vector3Subtract(cam_.target, cam_.position);
        f.y = 0;
        f = Vector3Normalize(f);
        const float l = std::hypot(wx, wz);
        return Vector2{(wx * -f.z + wz * f.x) / l * tilt, (wx * f.x + wz * f.z) / l * tilt};
    };
    // Put him somewhere in a room (lx, lz: from the room's own corner), its storey built round him.
    auto at = [&](const char* room, float lx, float lz, float yaw) {
        beat_room_ = room;
        beat_spawn_ = "";
        finish_beat();
        const RoomSpec& r = rooms_[size_t(room_)];
        player_ = {r.bounds.x0 + lx, r.bounds.z0 + lz, yaw};
        enter_room(room_);
        cut_to(select_shot(spec_.zones(), "", player_.x, player_.z));
    };
    peace_ = true;   // (each setup is posed)
    reset_fight();
    inv_.add(I_SHOTGUN, 1);   // (the setups were made with both guns in the case)
    inv_.add(I_SHELLS, 4);
    paused_ = false;
    end_t_ = -1;
    title_ = false;
    banner_t_ = 0;   // no room title over the stills
    staged_aim_ = false;
    staged_in_ = {};
    for (auto& e : enemies_) e.active = false;
    if (enemies_.empty()) return "no_enemies";
    std::string name;
    if (i < 4) {
        struct S { float px, pz, pyaw; Pose ppose; float pspeed, ex, ez, eyaw; Pose epose; float espeed; const char* name; };
        static const S setups[] = {
            {1.0f, 7.2f, kPi, Pose::Aim, 0, 1.1f, 8.85f, 0.0f, Pose::Windup, 0, "front_door_windup"},
            {0.62f, 2.45f, kPi, Pose::Idle, 0, 0.55f, 1.0f, kPi, Pose::Shamble, 0.6f, "cellar_door_behind_you"},
            {0.75f, 4.6f, 0.0f, Pose::Walk, 1.9f, 0.6f, 2.0f, kPi, Pose::Shamble, 0.7f, "hall_approach"},
            {1.35f, 0.45f, kPi, Pose::Idle, 0, 0.6f, 2.2f, kPi, Pose::Idle, 0, "drowned_portrait"},
        };
        const S& s = setups[i];
        player_ = {s.px, s.pz, s.pyaw, s.pspeed, s.ppose};
        Enemy& e = join(0, s.ex, s.ez, s.eyaw, EState::Idle);
        e.a.speed = s.espeed;
        e.a.pose = s.epose;
        cut_to(select_shot(spec_.zones(), "", player_.x, player_.z));
        for (int f = 0; f < 90; ++f) { time_ += DT; animate(DT); }
        upload_lights();
        return s.name;
    }
    switch (i) {
        case 4: {   // the M92FS: the flash lights him, the Drowned and the hall for a frame
            join(0, 0.75f, 3.1f, kPi, EState::Pursuit);
            player_ = {1.05f, 5.55f, 0.0f};
            staged_aim_ = true;
            run(0.6f);
            fire();
            run(DT);
            name = "pistol_flash";
            break;
        }
        case 5: {   // the Remington 870 at two metres
            join(1, 1.1f, 9.1f, 0.0f, EState::Pursuit);
            switch_gun(1);
            player_ = {0.9f, 7.0f, kPi};
            staged_aim_ = true;
            run(0.6f);
            fire();
            run(DT);
            name = "shotgun_blast";
            break;
        }
        case 6: {   // S aims at the legs: three or four rounds and a shin comes off; it crawls on
            Enemy& z = join(0, 0.7f, 0.45f, kPi, EState::Pursuit);
            player_ = {1.0f, 2.5f, 0.0f};
            staged_aim_ = true;
            staged_in_ = {0, -1};
            run(0.5f);
            for (int k = 0; k < 5 && !z.crawling; ++k) { fire(); run(0.5f); }
            if (const int off = z.damage.hit(R_FARM_R, 9.0f); off >= 0) cut_off(z, off, shot_dir());   // and a stray round took a hand
            staged_in_ = {};
            run(2.5f);
            name = "legs_off_crawler";
            break;
        }
        case 7: {   // W aims at the head: a crit bursts it (forced here; the dice decide in play)
            Enemy& s = join(2, 0.75f, 0.5f, kPi, EState::Pursuit);
            player_ = {0.95f, 2.45f, 0.0f};
            staged_aim_ = true;
            staged_in_ = {0, 1};
            run(0.7f);
            fire();
            if (!s.damage.head_gone()) {
                s.damage.hit(R_HEAD, 0, true);
                cut_off(s, R_HEAD, shot_dir());
                kill_enemy(s);
            }
            run(0.22f);
            name = "head_burst";
            break;
        }
        case 8: {   // the first one headless by the door; the key's bang, and two more come in
            Enemy& z = join(0, 0.45f, 8.0f, 0.4f, EState::Pursuit);
            z.damage.hit(R_HEAD, 0, true);
            cut_off(z, R_HEAD, {0, 0, 1});
            kill_enemy(z);
            player_ = {1.1f, 6.95f, kPi};
            run(1.2f);
            set_flag("heard_thud");   // the cellar key taken in the parlour: the bang at the front door
            wake_t_ = DT;             // (skip the wait: straight in)
            run(0.6f);
            staged_aim_ = true;
            run(0.4f);
            name = "second_wave";
            break;
        }
        case 10: {   // a perfect dodge: dodged as the bite comes, it lunges into nothing and stumbles on past
            Enemy& e = join(0, 1.0f, 8.15f, 0.0f, EState::Attack);
            e.brain.t = e.brain.windup - 0.12f;   // about to bite
            player_ = {1.0f, 7.05f, kPi};
            run(DT);
            start_dodge({-1.0f, 0.0f});
            run(0.2f);
            TraceLog(LOG_INFO, "STAGE perfect dodge: state %d stumble %.2f focus %.2f hp %.0f", int(e.brain.state), e.stumble, focus_t_, health_);
            run(0.15f);
            name = "perfect_dodge";
            break;
        }
        case 11: {   // a counter kick in the last moment of the lunge: thrown back and floored
            Enemy& e = join(1, 1.0f, 8.2f, 0.0f, EState::Attack);
            e.brain.t = e.brain.windup - 0.15f;
            player_ = {1.0f, 7.0f, kPi};
            run(DT);
            const bool took = try_kick();
            run(0.35f);
            TraceLog(LOG_INFO, "STAGE counter: took %d counter %d state %d hp %.0f", int(took), int(kick_counter_), int(e.brain.state), health_);
            name = "counter_kick";
            break;
        }
        case 12: {   // the pause menu: the options
            join(0, 0.75f, 3.1f, kPi, EState::Idle);
            player_ = {1.05f, 5.55f, 0.0f};
            run(0.3f);
            paused_ = true;
            menu_sel_ = 1;
            name = "pause_menu";
            break;
        }
        case 13: {   // the M92FS run dry and reloaded: the empty magazine on the floor, the fresh one going up into the grip
            player_ = {1.0f, 5.2f, kPi};
            guns_[0].mag = 1;
            staged_aim_ = true;
            run(0.4f);
            fire();   // the last round: the slide locks open
            run(0.5f);
            reload();
            run(weapon_spec(Weapon::Pistol).reload_time * 0.56f);
            name = "pistol_reload";
            break;
        }
        case 14: {   // the 870 empty: the first shell on its way up into the loading port
            switch_gun(1);
            guns_[1].mag = 0;
            player_ = {1.0f, 5.2f, kPi};
            run(0.4f);
            reload();
            const WeaponSpec& s = weapon_spec(Weapon::Shotgun);
            run((s.reload_time + s.rack_time) * 0.4f);
            name = "shotgun_reload";
            break;
        }
        case 15: case 16: case 17: case 18: case 19: case 20: case 21: case 22: case 23: case 24: case 25: {
            // The status screen and the room's things, driven through the screen's own rules as a
            // player's thumbs would (status.hpp), then left open on the frame.
            auto press = [&](status::Pad p) {
                const status::Command c = status_.update(p, inv_, stowed_ ? -1 : gun_, int(notes_.size()), int(storeys_.size()));
                if (c.kind != status::Command::None) apply(c);
            };
            auto nav = [](int dx, int dy) { status::Pad p; p.dx = dx; p.dy = dy; return p; };
            status::Pad ok, combine, examine, tab;
            ok.confirm = true;
            combine.combine = true;
            examine.examine = true;
            tab.tab = 1;
            auto marit = [&] {   // the parlour's note, as if he'd found it
                const RoomSpec v = RoomSpec::load(repo_root() + "/game/data/rooms/voorkamer.json");
                for (const auto& it : v.interactables)
                    if (it.kind == "note") { notes_.push_back({"voorkamer/" + it.id, it.title, it.text}); world_.notes.push_back("voorkamer/" + it.id); }
            };
            player_ = {1.05f, 6.4f, 0.0f};
            run(0.3f);
            guns_[0].mag = 9;
            if (i == 15) {
                status_.open();
                name = "status_items";
            } else if (i == 16) {
                health_ = 45;
                hero_.limp = limp_of(condition(health_));
                status_.open();
                press(nav(1, 0));
                press(ok);
                name = "status_actions";
            } else if (i == 17) {
                status_.open();
                press(nav(1, 0));
                press(nav(1, 0));
                press(combine);
                press(nav(-1, 0));
                press(nav(-1, 0));
                name = "status_combine";
            } else if (i == 18) {
                health_ = 18;
                hero_.limp = limp_of(condition(health_));
                status_.open();
                press(nav(1, 0));
                press(examine);
                name = "status_examine";
            } else if (i == 19) {
                marit();
                status_.open();
                press(tab);
                name = "status_files";
            } else if (i == 20) {
                marit();
                status_.open();
                press(tab);
                press(ok);
                name = "status_read";
            } else if (i == 21) {
                world_.dropped.push_back({spec_.id, I_MED_S, 1, 1.0f, 3.0f});
                refresh_loot();
                status_.open();
                press(tab);
                press(tab);
                name = "status_map";
            } else if (i == 22 || i == 23 || i == 24) {
                player_ = {1.6f, 6.4f, 0.0f};   // in front of the shells on the hall floor
                for (const auto& it : spec_.interactables)
                    if (it.id == "shells_gang") player_ = {it.pos.x - 0.1f, it.pos.z - 0.6f, yaw_towards(it.pos.x - 0.1f, it.pos.z - 0.6f, it.pos.x, it.pos.z)};
                run(0.5f);   // (settled where he stands)
                inv_.remove(I_SHELLS, 4);
                if (i > 22)
                    for (int k = 0; k < 8; ++k) inv_.add(k % 3 ? I_MED_S : I_MED_M, 1);   // a case with no room left
                const bool found = interact();
                TraceLog(LOG_INFO, "STAGE pickup: found %d", int(found));
                if (i > 22) press(ok);   // Take: no room
                if (i > 23) press(ok);   // Make room
                name = i == 22 ? "pickup_prompt" : i == 23 ? "pickup_no_room" : "pickup_make_room";
            } else {
                for (const auto& it : spec_.interactables)
                    if (it.id == "clock") player_ = {it.pos.x - 0.3f, it.pos.z - 0.7f, yaw_towards(it.pos.x - 0.3f, it.pos.z - 0.7f, it.pos.x, it.pos.z)};
                run(0.5f);
                const bool found = interact();
                text_t_ = 30;   // typed out
                TraceLog(LOG_INFO, "STAGE examine: found %d", int(found));
                name = "examine_text";
            }
            animate(DT);
            break;
        }
        case 27: case 28: case 29: case 30: case 31: case 32: {
            // The house: the parlour door (leaning on it and the view through the crack; pushed
            // open; through it into the parlour), a Drowned beating the shut door open behind him,
            // the cellar door open on the stairs down, and the cellar's Drowned rising out of the water.
            auto stick_toward = [&](float wx, float wz, float tilt) {   // the stick that walks him that way on this camera
                Vector3 f = Vector3Subtract(cam_.target, cam_.position);
                f.y = 0;
                f = Vector3Normalize(f);
                const float l = std::hypot(wx, wz);
                return Vector2{(wx * -f.z + wz * f.x) / l * tilt, (wx * f.x + wz * f.z) / l * tilt};
            };
            const int door = doorway_of(room_index("gang"), "door_voorkamer");
            const float dz = door >= 0 ? doorways_[size_t(door)].mid_z() : 8.17f;
            if (i == 27 || i == 28 || i == 29) {
                player_ = {0.62f, dz, kPi / 2};   // at the parlour door, facing it (west)
                cut_to(select_shot(spec_.zones(), "", player_.x, player_.z));
                if (i == 27) {
                    staged_in_ = stick_toward(-1, 0, 0.25f);   // a sneak leans on it; a walk would open it
                    run(1.6f);
                    name = "door_lean_peek";
                } else {
                    interact();   // Cross: it swings away from him
                    run(0.7f);
                    if (i == 29) {
                        staged_in_ = stick_toward(-1, 0, 0.5f);
                        run(1.6f);
                        staged_in_ = stick_toward(-0.5f, 0.6f, 0.5f);
                        run(0.8f);
                    }
                    name = i == 28 ? "door_pushed_open" : "through_to_the_parlour";
                }
            } else if (i == 30) {   // in the parlour, the door shut; one comes after him from the hall
                player_ = {-1.0f, dz - 0.75f, -kPi / 2};   // in the nook by the door (the parlour's door shot)
                build_storey(storey_);
                enter_room(room_index("voorkamer"));
                Enemy& e = join(0, 1.0f, dz - 0.5f, kPi / 2, EState::Pursuit);
                e.room = room_index("gang");
                e.heard_t = 6.0f;
                run(2.4f);
                name = "drowned_shoves_the_door";
            } else if (i == 31) {   // the cellar door, unlocked and pushed open: the stairs down
                inv_.add(I_CELLAR_KEY, 1);
                player_ = {0.6f, 0.75f, 0.0f};
                cut_to(select_shot(spec_.zones(), "", player_.x, player_.z));
                interact();
                text_queue_.clear();
                interact();
                run(0.9f);
                player_ = {0.95f, 1.6f, kPi * 0.9f};
                run(0.1f);
                name = "cellar_door_stairs";
            } else {                // down in the cellar: two of them come up out of the water
                beat_room_ = "kelder";
                beat_spawn_ = "from_souterrain";
                finish_beat();
                const RoomSpec& k = rooms_[size_t(room_)];
                player_ = {k.bounds.x0 + 2.2f, k.bounds.z0 + 3.4f, kPi};   // facing the water gate
                run(1.1f);
                name = "kelder_rising";
            }
            TraceLog(LOG_INFO, "STAGE %s: at %.2f %.2f in %s shot %s peek %d door %.2f", name.c_str(), player_.x, player_.z,
                     spec_.id.c_str(), shot_.c_str(), peek_, door >= 0 ? leaves_[size_t(door)].angle : -9.0f);
            for (const auto& e : enemies_)
                TraceLog(LOG_INFO, "STAGE   %s at %.2f %.2f room %d active %d rise %.2f under %d state %d bang %.2f", e.id.c_str(), e.a.x,
                         e.a.z, e.room, int(e.active), e.rise, int(e.submerged), int(e.brain.state), e.bang_t);
            staged_in_ = {};
            break;
        }
        case 33: case 34: case 35: case 36: {
            // The new rooms: the library door (the view through the crack; through it into the
            // library), the stairs down into the souterrain, and the souterrain's door to the
            // flooded kelder leant ajar.
            int door = -1;
            if (i == 33 || i == 34) {
                door = doorway_of(room_index("gang"), "door_library");
                const float dz = door >= 0 ? doorways_[size_t(door)].mid_z() : 1.2f;
                player_ = {0.62f, dz, kPi / 2};   // at the library door, facing it (west)
                cut_to(select_shot(spec_.zones(), "", player_.x, player_.z));
                if (i == 33) {
                    staged_in_ = stick_toward(-1, 0, 0.25f);
                    run(1.6f);
                    name = "library_door_peek";
                } else {
                    interact();
                    run(0.7f);
                    staged_in_ = stick_toward(-1, 0, 0.5f);
                    run(2.2f);
                    name = "into_the_library";
                }
            } else {
                beat_room_ = "souterrain";
                beat_spawn_ = "from_gang";
                finish_beat();
                if (i == 35) {
                    run(0.6f);
                    name = "down_to_the_souterrain";
                } else {
                    door = doorway_of(room_, "door_kelder");
                    const float dx = door >= 0 ? doorways_[size_t(door)].mid_x() : -2.1f;
                    const float dz = door >= 0 ? doorways_[size_t(door)].mid_z() : 2.0f;
                    player_ = {dx, dz - 0.62f, kPi};   // at the kelder door, facing it (south)
                    enter_room(room_);
                    cut_to(select_shot(spec_.zones(), "", player_.x, player_.z));
                    staged_in_ = stick_toward(0, 1, 0.25f);
                    run(1.6f);
                    name = "kelder_door_peek";
                }
            }
            TraceLog(LOG_INFO, "STAGE %s: at %.2f %.2f in %s shot %s peek %d door %.2f", name.c_str(), player_.x, player_.z,
                     spec_.id.c_str(), shot_.c_str(), peek_, door >= 0 ? leaves_[size_t(door)].angle : -9.0f);
            staged_in_ = {};
            break;
        }
        case 37: case 38: case 39: {
            // Out by the water: the kelder's iron gate pushed open on the tunnel, up the steps onto
            // the Herengracht, and along the quay to the bridge.
            if (i == 37) {
                beat_room_ = "kelder";
                beat_spawn_ = "from_waterpoort";
                finish_beat();
                const int door = doorway_of(room_, "water_gate");
                const float dx = door >= 0 ? doorways_[size_t(door)].mid_x() : -2.1f;
                const float dz = door >= 0 ? doorways_[size_t(door)].mid_z() : 10.65f;
                player_ = {dx, dz - 0.7f, kPi};   // at the gate, facing it (south)
                interact();   // it swings away from him, out over the tunnel's water
                run(1.0f);
                player_ = {dx + 0.3f, dz - 4.3f, kPi};   // then back up the cellar, where its shot looks at the gate
                enter_room(room_);
                cut_to(select_shot(spec_.zones(), "", player_.x, player_.z));
                run(0.4f);
                name = "through_the_water_gate";
            } else {
                beat_room_ = "herengracht";
                beat_spawn_ = "from_waterpoort";
                finish_beat();
                if (i == 39) {
                    const RoomSpec& h = rooms_[size_t(room_)];
                    player_ = {h.bounds.x0 + 36.0f, h.bounds.z0 + 4.6f, -kPi / 2};   // walking east, toward the bridge
                    enter_room(room_);
                }
                run(0.8f);
                name = i == 38 ? "up_on_the_quay" : "to_the_bridge";
            }
            TraceLog(LOG_INFO, "STAGE %s: at %.2f %.2f in %s shot %s", name.c_str(), player_.x, player_.z, spec_.id.c_str(), shot_.c_str());
            break;
        }
        case 40: case 41: case 42: case 43: case 44: {
            // The city: east past the bridge into Thorbeckeplein, down the terraces, across onto
            // Rembrandtplein (one street running into the next, no beat), the tram, the statue.
            if (i == 40) {
                beat_room_ = "herengracht";
                beat_spawn_ = "from_thorbeckeplein";
                finish_beat();
                player_.yaw = -kPi / 2;   // at the end of the street, facing on east
                interact();               // a way through to the other storey: the beat, then Thorbeckeplein
                run(2.0f);
                name = "into_thorbeckeplein";
            } else if (i == 41) {
                at("thorbeckeplein", 8.0f, 42.0f, 0.0f);   // under the trees by the terraces, walking north
                staged_in_ = stick_toward(0, -1, 0.5f);
                run(0.8f);
                name = "the_terraces";
            } else if (i == 42) {
                at("thorbeckeplein", 9.0f, 4.0f, 0.0f);   // at the top of the street, past the kiosk
                staged_in_ = stick_toward(0, -1, 0.5f);
                run(6.0f);   // over the line between the two: no door, no beat
                name = "onto_rembrandtplein";
            } else if (i == 43) {
                at("rembrandtplein", 16.5f, 11.5f, -kPi / 2);   // short of the stop, the tram ahead
                run(0.6f);
                name = "the_tram";
            } else {
                at("rembrandtplein", 30.0f, 34.5f, 0.0f);   // on the park's path, the statue ahead
                run(0.6f);
                name = "the_statue";
            }
            TraceLog(LOG_INFO, "STAGE %s: at %.2f %.2f in %s shot %s", name.c_str(), player_.x, player_.z, spec_.id.c_str(), shot_.c_str());
            break;
        }
        case 45: case 46: case 47: case 48: case 49: case 50: case 51: case 52: {
            // The Munt: west out of Rembrandtplein into Reguliersbreestraat (the next district: a
            // beat), the picture palace, the apotheek's glass door pushed open and the shop inside,
            // the cinema's lobby, the Munttoren, the flower market and inside a stall.
            if (i == 45) {
                at("rembrandtplein", 2.6f, 5.0f, kPi / 2);   // at the street's mouth, facing west
                staged_in_ = stick_toward(-1, 0, 0.5f);
                run(3.4f);   // through it, the dark, out in Reguliersbreestraat
                name = "into_reguliersbreestraat";
            } else if (i == 46) {
                at("reguliersbreestraat", 31.0f, 6.0f, 2.4f);   // the cinema across the street
                run(0.6f);
                name = "the_picture_palace";
            } else if (i == 47) {
                const int door = doorway_of(room_index("reguliersbreestraat"), "door_apotheek");
                at("reguliersbreestraat", 22.0f, 1.3f, 0.0f);   // at the apotheek's glass door, facing it (north)
                if (door >= 0) player_.x = doorways_[size_t(door)].mid_x();
                interact();   // pushed: the glass door swings wide, away from him
                run(0.7f);
                staged_in_ = stick_toward(0, -1, 0.5f);
                run(2.2f);   // and he walks in
                name = "into_the_apotheek";
            } else if (i == 48) {
                at("apotheek", 5.4f, 4.2f, 0.0f);   // in the aisle, the counter ahead
                run(0.6f);
                name = "the_dispensary";
            } else if (i == 49) {
                at("bioscoop", 7.2f, 2.2f, kPi);   // just in from the street, the lobby ahead
                run(0.6f);
                name = "the_lobby";
            } else if (i == 50) {
                at("muntplein", 34.0f, 18.0f, kPi / 2);   // facing west, the tower ahead
                run(0.6f);
                name = "the_munttoren";
            } else if (i == 51) {
                at("bloemenmarkt", 36.0f, 5.0f, kPi / 2);   // along the stalls, walking west
                staged_in_ = stick_toward(-1, 0, 0.4f);
                run(0.8f);
                name = "the_flower_market";
            } else {
                at("bloemenkraam", 3.0f, 3.2f, 0.0f);   // inside stall four, among the buckets
                run(0.6f);
                name = "inside_the_stall";
            }
            TraceLog(LOG_INFO, "STAGE %s: at %.2f %.2f in %s shot %s", name.c_str(), player_.x, player_.z, spec_.id.c_str(), shot_.c_str());
            break;
        }
        case 53: case 54: case 55: case 56: case 57: case 58: case 59: case 60: {
            // Rokin: through the gap in the barriers off Muntplein (the next district: a beat), the
            // tour boats, into the hotel, the queen on her horse, the aid post, the police post's
            // armoury, the flooded metro, the checkpoint at the Dam.
            if (i == 53) {
                at("muntplein", 31.0f, 3.2f, 0.0f);   // at the knocked-down barrier, facing north
                staged_in_ = stick_toward(0, -1, 0.5f);
                run(3.6f);
                name = "onto_rokin";
            } else if (i == 54) {
                at("rokin_zuid", 4.5f, 31.0f, 0.4f);   // on the quay, the boats ahead
                run(0.6f);
                name = "the_tour_boats";
            } else if (i == 55) {
                const int door = doorway_of(room_index("rokin_zuid"), "door_hotel");
                at("rokin_zuid", 24.8f, 27.2f, -kPi / 2);   // at the hotel's glass door, facing it (east)
                if (door >= 0) player_.z = doorways_[size_t(door)].mid_z();
                interact();
                run(0.7f);
                staged_in_ = stick_toward(1, 0, 0.5f);
                run(2.2f);
                name = "into_the_hotel";
            } else if (i == 56) {
                at("rokin_noord", 8.0f, 47.5f, 0.6f);   // the queen at the head of the basin
                run(0.6f);
                name = "wilhelmina";
            } else if (i == 57) {
                at("rokin_noord", 13.5f, 33.5f, -1.2f);   // by the tent
                run(0.6f);
                name = "the_aid_post";
            } else if (i == 58) {
                at("politiepost", 7.4f, 6.6f, -2.2f);   // behind the counter, the cage ahead
                run(0.6f);
                name = "the_armoury";
            } else if (i == 59) {
                at("metro_rokin", 4.8f, 3.4f, -kPi / 2);   // at the gates, the escalators beyond
                run(0.6f);
                name = "the_flooded_metro";
            } else {
                at("rokin_noord", 12.0f, 10.0f, 0.0f);   // the checkpoint ahead, the Dam beyond
                run(0.6f);
                name = "the_checkpoint";
            }
            TraceLog(LOG_INFO, "STAGE %s: at %.2f %.2f in %s shot %s", name.c_str(), player_.x, player_.z, spec_.id.c_str(), shot_.c_str());
            break;
        }
        case 61: case 62: case 63: case 64: case 65: case 66: case 67: case 68: {
            // The Dam: through the checkpoint off Rokin (the next district: a beat), the funfair, the
            // evacuation point, the church's door pushed open and the shelter inside, the department
            // store and its security office, the monument.
            if (i == 61) {
                at("rokin_noord", 12.6f, 5.0f, 0.0f);   // in the gap in the barriers, facing north
                staged_in_ = stick_toward(0, -1, 0.5f);
                run(6.0f);                               // (through the beat and out on the Dam)
                name = "onto_the_dam";
            } else if (i == 62) {
                at("dam", 47.5f, 46.0f, 0.9f);   // by the carousel, the wheel ahead beyond the cordon
                run(0.6f);
                name = "the_funfair";
            } else if (i == 63) {
                at("dam", 68.0f, 44.0f, -1.3f);   // at the queue for the buses
                run(0.6f);
                name = "the_evacuation_point";
            } else if (i == 64) {
                const int door = doorway_of(room_index("dam"), "door_kerk");
                at("dam", 16.0f, 1.3f, 0.0f);   // at the church's door, facing it (north)
                if (door >= 0) player_.x = doorways_[size_t(door)].mid_x();
                interact();
                run(0.7f);
                staged_in_ = stick_toward(0, -1, 0.5f);
                run(2.2f);
                name = "into_the_church";
            } else if (i == 65) {
                at("nieuwe_kerk", 10.0f, 22.0f, 0.0f);   // down the middle of the beds, the organ ahead
                run(0.6f);
                name = "the_shelter";
            } else if (i == 66) {
                at("warenhuis", 9.0f, 15.0f, 0.4f);
                run(0.6f);
                name = "the_department_store";
            } else if (i == 67) {
                at("beveiliging", 2.4f, 4.6f, -2.5f);   // the cabinet ahead
                run(0.6f);
                name = "the_security_office";
            } else {
                at("dam", 64.0f, 30.0f, -1.6f);   // the monument ahead (east)
                run(0.6f);
                name = "the_monument";
            }
            TraceLog(LOG_INFO, "STAGE %s: at %.2f %.2f in %s shot %s", name.c_str(), player_.x, player_.z, spec_.id.c_str(), shot_.c_str());
            break;
        }
        case 69: case 70: case 71: case 72: case 73: case 74: case 75: {
            // The Kalverstraat: in from Muntplein by the lane (the next district: a beat), the shopping
            // street under its garlands, the gun shop's glass door pushed open and the shop inside, the
            // chemist's, the looted jeweller's, and out at the top onto the Dam.
            if (i == 69) {
                at("muntplein", 2.4f, 2.0f, kPi / 2);   // at the lane's mouth, facing west
                staged_in_ = stick_toward(-1, 0, 0.5f);
                run(3.4f);
                name = "into_the_kalverstraat";
            } else if (i == 70) {
                at("kalverstraat", 4.0f, 70.0f, 0.0f);   // walking north under the garlands
                staged_in_ = stick_toward(0, -1, 0.4f);
                run(0.8f);
                name = "the_shopping_street";
            } else if (i == 71) {
                const int door = doorway_of(room_index("kalverstraat"), "door_wapenhandel");
                at("kalverstraat", 1.2f, 67.0f, kPi / 2);   // at the gun shop's glass door, facing it (west)
                if (door >= 0) player_.z = doorways_[size_t(door)].mid_z();
                interact();
                run(0.7f);
                staged_in_ = stick_toward(-1, 0, 0.5f);
                run(2.0f);
                name = "into_the_gun_shop";
            } else if (i == 72) {
                at("wapenhandel", 4.4f, 3.4f, kPi / 2);   // at the glass counter, the rack behind it
                run(0.6f);
                name = "the_gun_shop";
            } else if (i == 73) {
                at("drogist", 6.6f, 4.6f, kPi / 2);
                run(0.6f);
                name = "the_chemist";
            } else if (i == 74) {
                at("juwelier", 2.6f, 4.2f, -kPi / 2);   // among the smashed cases
                run(0.6f);
                name = "the_jeweller";
            } else {
                at("kalverstraat_noord", 18.0f, 4.0f, 0.0f);   // at the top of the street, the Dam ahead
                staged_in_ = stick_toward(0, -1, 0.5f);
                run(3.6f);
                name = "out_onto_the_dam";
            }
            TraceLog(LOG_INFO, "STAGE %s: at %.2f %.2f in %s shot %s", name.c_str(), player_.x, player_.z, spec_.id.c_str(), shot_.c_str());
            break;
        }
        case 76: case 77: case 78: case 79: case 80: case 81: case 82: case 83: case 84: case 85: case 86: case 87: {
            // Damrak: the guards' pass off the desk, the store's staff door opened with it (the next
            // district: a beat, behind the army's barriers), the Beurs's gate and the mortuary inside,
            // one of the dead getting up, the exchange, the souvenir shop and its stockroom, the basin
            // and the leaning houses, aboard the tour boat, the hotel's bar, and the station ahead.
            if (i == 76) {
                at("beveiliging", 2.0f, 1.75f, 0.0f);   // at the desk, facing it (north)
                interact();
                run(0.6f);
                name = "the_staff_pass";
            } else if (i == 77) {
                inv_.add(I_STAFF_PASS, 1);
                at("warenhuis", 22.1f, 2.0f, -kPi / 2);   // at the staff door, facing it (east)
                interact();                                // the card reader: green
                text_queue_.clear();
                interact();                                // the door swings open
                staged_in_ = stick_toward(1, 0, 0.7f);     // and through it
                run(3.0f);
                name = "onto_the_damrak";
            } else if (i == 78) {
                at("damrak_zuid", 16.6f, 53.5f, -kPi / 2);   // before the Beurs's gate, facing it (east)
                staged_in_ = stick_toward(1, 0, 0.7f);
                run(4.2f);
                name = "into_the_beurs";
            } else if (i == 79) {
                at("beurs_zaal", 11.0f, 30.0f, 0.0f);   // down the middle between the rows, facing north
                run(0.6f);
                name = "the_mortuary";
            } else if (i == 80) {
                at("beurs_zaal", 7.4f, 19.6f, 0.0f);   // between the bags, the open one ahead: it wakes, and gets up
                run(2.8f);
                name = "the_dead_rise";
            } else if (i == 81) {
                at("wisselkantoor", 5.0f, 3.0f, kPi / 2);   // before the cashiers' glass
                run(0.6f);
                name = "the_exchange";
            } else if (i == 82) {
                at("souvenirwinkel", 6.0f, 3.2f, kPi / 2);
                run(0.6f);
                name = "the_souvenir_shop";
            } else if (i == 83) {
                at("magazijn", 2.2f, 3.0f, kPi / 2);
                run(0.6f);
                name = "the_stockroom";
            } else if (i == 84) {
                at("damrak_noord", 15.0f, 44.0f, -kPi / 2);   // on the quay, facing the water
                run(0.6f);
                name = "the_basin";
            } else if (i == 85) {
                at("rondvaartboot", 4.3f, 8.0f, kPi);   // down the boat's gangway between the seats, facing the bow
                run(0.6f);
                name = "aboard";
            } else if (i == 86) {
                at("hotel_bar", 8.5f, 4.5f, kPi / 4);   // the bar ahead
                run(0.6f);
                name = "the_hotel_bar";
            } else {
                at("damrak_noord", 10.0f, 9.0f, 0.0f);   // the barriers at the top, the station beyond
                run(0.6f);
                name = "the_station_ahead";
            }
            TraceLog(LOG_INFO, "STAGE %s: at %.2f %.2f in %s shot %s", name.c_str(), player_.x, player_.z, spec_.id.c_str(), shot_.c_str());
            break;
        }
        case 88: case 89: case 90: case 91: case 92: case 93: case 94: case 95: {
            // Centraal: through the barriers' gap to the square, the army's checkpoint, in at the station's
            // middle arch, the hall, down the escalators to line 52, the last train, aboard it, and the end.
            if (i == 88) {
                at("damrak_noord", 10.0f, 4.0f, 0.0f);   // before the gap, facing north
                staged_in_ = stick_toward(0, -1, 0.6f);
                run(5.5f);
                name = "onto_the_stationsplein";
            } else if (i == 89) {
                at("stationsplein", 38.0f, 12.0f, 0.0f);
                run(0.6f);
                name = "the_station_checkpoint";
            } else if (i == 90) {
                at("stationsplein", 35.0f, 4.0f, 0.0f);   // at the arch, and in through it
                staged_in_ = stick_toward(0, -1, 0.6f);
                run(4.0f);
                name = "into_centraal";
            } else if (i == 91) {
                at("centraal_hal", 12.0f, 20.0f, 0.0f);
                run(0.6f);
                name = "the_hall";
            } else if (i == 92) {
                at("centraal_hal", 12.0f, 3.0f, 0.0f);   // to the escalators, and down
                staged_in_ = stick_toward(0, -1, 0.6f);
                run(5.0f);
                name = "down_to_line_52";
            } else if (i == 93) {
                at("metro_centraal", 8.0f, 34.0f, kPi / 2);   // facing the train
                run(0.6f);
                name = "the_last_train";
            } else if (i == 94) {
                at("metro_centraal", 4.3f, 29.21f, kPi / 2);   // at its middle door
                interact();
                run(2.5f);
                name = "noord";
            } else {
                at("station_noord", 9.0f, 4.4f, 0.0f);   // at the gates
                interact();
                text_queue_.clear();
                run(7.0f);
                name = "the_end";
            }
            TraceLog(LOG_INFO, "STAGE %s: at %.2f %.2f in %s shot %s", name.c_str(), player_.x, player_.z, spec_.id.c_str(), shot_.c_str());
            break;
        }
        case 96: {   // the title screen, its choice up
            open_title();
            title_t_ = title::MENU_TO + 1.0f;
            name = "title_screen";
            break;
        }
        default: {   // bitten once too often: the words coming up (26), and all of it, the choice there (14)
            join(1, 1.0f, 8.3f, 0.0f, EState::Pursuit);
            player_ = {1.0f, 7.4f, kPi};
            health_ = 15;
            hurt_player(20, 1.0f, 8.3f);
            run(i == 26 ? 2.4f : 6.0f);
            name = i == 26 ? "you_died_falling" : "you_died";
            break;
        }
    }
    staged_aim_ = false;
    staged_in_ = {};
    return name;
}

void Game::pose_still(float x, float z, float yaw_deg, const std::string& shot) {
    constexpr float DT = 1.0f / 60;
    for (auto& e : enemies_) e.active = false;
    banner_t_ = 0;
    paused_ = false;
    player_ = {x, z, yaw_deg * DEG2RAD};
    cut_to(shot.empty() ? select_shot(spec_.zones(), "", x, z) : shot);
    for (int f = 0; f < 90; ++f) { time_ += DT; animate(DT); }
    plates_.wait_film(spec_.id, shot_);
    film_on_ = 1;
    upload_lights();
    establish_ = view_establish_ = false;   // (a still: the settled view)
    update_view(0);
}

void Game::cast_still(const std::string& cast) {
    constexpr float DT = 1.0f / 60;
    size_t next = 0;
    std::stringstream list(cast);
    for (std::string who; std::getline(list, who, ';');) {
        if (who == "aim") { player_.pose = Pose::Aim; continue; }
        float x = 0, z = 0, yaw = 0;
        int variant = 0, pose = int(Pose::Shamble);
        if (std::sscanf(who.c_str(), "drowned:%f,%f,%f,%d,%d", &x, &z, &yaw, &variant, &pose) < 3 || next >= enemies_.size()) {
            TraceLog(LOG_ERROR, "still: nobody for '%s'", who.c_str());
            continue;
        }
        Enemy& e = enemies_[next++];
        if (e.variant != variant) {
            e.body.unload();
            e.variant = variant;
            e.body = Character::make(Kind::Drowned, variant);
        }
        e.active = true;
        e.submerged = e.lying = false;
        e.a = {x, z, yaw * DEG2RAD};
        e.a.pose = Pose(pose);
        e.a.speed = 0.6f;
    }
    for (int f = 0; f < 90; ++f) { time_ += DT; animate(DT); }
    upload_lights();
    update_view(0);
}

std::string Game::where() const {
    return spec_.id + " shot " + shot_ + " at " + std::to_string(player_.x) + "," + std::to_string(player_.z) + " heading " +
           std::to_string(int(std::lround(player_.yaw * RAD2DEG)));
}

// For play_keys.py: the game's seconds go before it; room shot x z yaw, the camera's way on the
// floor, and the nearest door's angle (radians) with how far off it is.
std::string Game::trace_line() const {
    const Vector3 f = Vector3Subtract(cam_.target, cam_.position);
    float near = 1e9f, angle = 0;
    for (size_t i = 0; i < leaves_.size(); ++i) {
        const auto& d = doorways_[i];
        if (!d.live || d.passage || rooms_[size_t(d.a)].floor != storey_) continue;
        const float m = std::hypot(d.mid_x() - player_.x, d.mid_z() - player_.z);
        if (m < near) { near = m; angle = leaves_[i].angle; }
    }
    return TextFormat("%s %s%s %.3f %.3f %.0f %.3f %.3f %.2f %.2f %d", spec_.id.c_str(), shot_.c_str(), peek_ >= 0 ? "+peek" : "", player_.x, player_.z,
                      player_.yaw * RAD2DEG, f.x, f.z, angle, near, int(!text_queue_.empty() || status_.is_open()));
}

void Game::upload_studio_lights(Vector3 at, float turn) {
    // Neutral three-point rig for judging a model: warm key front-left, cold fill, cold rim behind.
    Vector4 pos[8] = {{-1.3f, 2.7f, -1.7f, 8.0f}, {1.6f, 1.2f, -1.3f, 8.0f}, {0.4f, 2.5f, 1.9f, 8.0f}};
    for (int i = 0; i < 3; ++i) {
        const Vector3 p = Vector3Add(Vector3Transform({pos[i].x, pos[i].y, pos[i].z}, MatrixRotateY(turn)), at);
        pos[i].x = p.x, pos[i].y = p.y, pos[i].z = p.z;
    }
    const Vector4 col[8] = {{1.0f * 3.9f, 0.78f * 3.9f, 0.55f * 3.9f, 0}, {0.9f, 1.0f, 1.3f, 0}, {0.6f * 3.2f, 0.7f * 3.2f, 1.0f * 3.2f, 0}};
    const Vector4 dir[8] = {};
    set_lights(pos, col, dir, 3);
    static_lights_ = 3;
    flash_light_ = lamp_light_ = -1;
    const float top[3] = {0.05f, 0.055f, 0.07f}, bot[3] = {0.02f, 0.018f, 0.015f}, rim[3] = {0.1f, 0.12f, 0.16f};
    const float fog[3] = {0, 0, 0}, fogr[2] = {50.0f, 60.0f};
    const float env_top[3] = {0.12f, 0.13f, 0.15f}, env_bot[3] = {0.035f, 0.032f, 0.03f};
    const float no_fill[3] = {0, 0, 0};   // (the studio's own lights: no fill)
    SetShaderValue(char_, l_fill_, no_fill, SHADER_UNIFORM_VEC3);
    const float no_softbox = 0;
    SetShaderValue(char_, l_softbox_, &no_softbox, SHADER_UNIFORM_FLOAT);
    SetShaderValue(char_, l_top_, top, SHADER_UNIFORM_VEC3);
    SetShaderValue(char_, l_bot_, bot, SHADER_UNIFORM_VEC3);
    SetShaderValue(char_, l_rim_, rim, SHADER_UNIFORM_VEC3);
    SetShaderValue(char_, l_env_top_, env_top, SHADER_UNIFORM_VEC3);
    SetShaderValue(char_, l_env_bot_, env_bot, SHADER_UNIFORM_VEC3);
    SetShaderValue(char_, l_fog_, fog, SHADER_UNIFORM_VEC3);
    SetShaderValue(char_, l_fogr_, fogr, SHADER_UNIFORM_VEC2);
}

void Game::model_sheet(const std::string& dir, const std::string& only) {
    struct View { const char* name; float orbit_deg, elev_deg, dist, target_y, fovy; bool head; };
    static const View views[] = {
        {"front", 0, 8, 2.9f, 1.0f, 40, false},       {"three_quarter", 38, 10, 2.9f, 1.0f, 40, false},
        {"side", 90, 6, 2.9f, 1.0f, 40, false},       {"back", 180, 10, 2.9f, 1.0f, 40, false},
        {"head_front", 0, 4, 0.62f, 0, 30, true},     {"head_three_quarter", 38, 8, 0.62f, 0, 30, true},
        {"head_side", 82, 4, 0.62f, 0, 30, true},     {"head_game_angle", 15, 40, 0.8f, 0, 30, true},
        {"torso_front", 0, 5, 1.25f, 1.2f, 40, false}, {"torso_three_quarter", 38, 8, 1.25f, 1.2f, 40, false},
        {"torso_back", 180, 8, 1.25f, 1.2f, 40, false}, {"legs_and_hands", 25, 12, 1.4f, 0.55f, 40, false},
    };
    constexpr int kViews = int(sizeof(views) / sizeof(views[0])), kRows = kViews / 4;
    struct Subject { const char* name; Kind kind; int variant; Pose pose; };
    static const Subject subjects[] = {{"office_worker", Kind::Drowned, 0, Pose::Idle}, {"woman_dress", Kind::Drowned, 1, Pose::Idle},
                                       {"pieter", Kind::Drowned, 2, Pose::Idle}, {"drowned_windup", Kind::Drowned, 0, Pose::Windup},
                                       {"drowned_shamble", Kind::Drowned, 2, Pose::Shamble}, {"survivor", Kind::Survivor, 0, Pose::Idle}};
    upload_studio_lights();
    for (const auto& sub : subjects) {
        if (!only.empty() && ("," + only + ",").find("," + std::string(sub.name) + ",") == std::string::npos) continue;
        Character c = Character::make(sub.kind, sub.variant);
        c.place({0, 0, 0}, 0);
        for (int f = 0; f < 150; ++f) c.animate(sub.pose, sub.pose == Pose::Shamble ? 0.7f : 0.0f, 1.0f / 60);
        render_shadows({&c});
        bind_shadows();
        Image sheet = GenImageColor(4 * 400, kRows * 560, Color{10, 10, 12, 255});
        for (int v = 0; v < kViews; ++v) {
            const View& w = views[v];
            // Bodies orbit the feet; heads orbit the skull, starting from wherever the face points.
            Vector3 at{0, w.target_y, 0};
            float a = w.orbit_deg * DEG2RAD, e = w.elev_deg * DEG2RAD;
            if (w.head) {
                at = Vector3Add(c.head_point(), {0, -0.04f, 0});   // the face, mouth and all, not just the skull
                Vector3 f = c.face_dir();
                a += std::atan2(f.x, -f.z);
            }
            Camera3D cam{};
            cam.position = {at.x + w.dist * std::sin(a) * std::cos(e), at.y + w.dist * std::sin(e), at.z - w.dist * std::cos(a) * std::cos(e)};
            cam.target = at;
            cam.up = {0, 1, 0};
            cam.fovy = w.fovy;
            cam.projection = CAMERA_PERSPECTIVE;
            BeginTextureMode(rt_);
            ClearBackground(Color{16, 16, 19, 255});
            BeginMode3D(cam);
            SetShaderValue(char_, l_cam_, &cam.position, SHADER_UNIFORM_VEC3);
            rlDisableBackfaceCulling();
            c.draw(char_mat_);
            rlEnableBackfaceCulling();
            EndMode3D();
            EndTextureMode();
            Image img = LoadImageFromTexture(rt_.texture);
            ImageFlipVertical(&img);
            // Crop a portrait strip from the middle of the frame (full height for bodies).
            const Rectangle src{(float(W) / 2 - 257) * float(RW) / float(W), 0, 514 * float(RW) / float(W), float(RH)};
            ImageCrop(&img, src);
            ImageResize(&img, 400, 560);
            ImageDraw(&sheet, img, {0, 0, 400, 560}, {float(v % 4) * 400, float(v / 4) * 560, 400, 560}, WHITE);
            ImageDrawText(&sheet, w.name, (v % 4) * 400 + 10, (v / 4) * 560 + 8, 18, Color{170, 160, 140, 255});
            UnloadImage(img);
        }
        ExportImage(sheet, (dir + "/sheet_" + sub.name + ".png").c_str());
        UnloadImage(sheet);
        c.unload();
        TraceLog(LOG_INFO, "sheet %s", sub.name);
    }
    upload_lights();
}

// His routine (motion_check.cpp) filmed in the studio, from ahead and from the side, over a floor of half-metre squares: raw 1280 x 720 RGB
// frames, 30 a second (into a pipe: tools/dev/film_him.sh).
bool Game::studio_film(const std::string& path) {
    std::FILE* f = std::fopen(path.c_str(), "wb");
    if (!f) return false;
    Character c = Character::make(Kind::Survivor, 0);
    constexpr int W = 640, H = 720;
    std::vector<unsigned char> frame(size_t(W * 2 * H * 3));
    float turn = 0, was = 0;
    int n = 0;
    c.perform(1.0f / 60, [&](const char* beat, float) {
        face::Cue cue;
        cue.effort = std::string(beat).find("run") == 0 ? 0.75f : 0.5f * c.spent();
        cue.aiming = std::string(beat) == "aim";
        c.express(1.0f / 60, cue);
        const Vector3 at{c.joint(J_PELVIS).x, 0.95f, c.joint(J_PELVIS).z}, d = c.chest_dir();
        was += std::remainder(std::atan2(-d.x, -d.z) - was, 2 * kPi);
        turn += (was - turn) * 0.035f;                                     // (the camera comes round after him)
        if (n++ % 2) return;
        upload_studio_lights({at.x, 0, at.z}, turn);
        render_shadows({&c});
        bind_shadows();
        for (int v = 0; v < 2; ++v) {
            const float a = (v ? 82.0f : 18.0f) * DEG2RAD - turn, e = 5 * DEG2RAD, dist = 4.6f;
            Camera3D cam{{at.x + dist * std::sin(a) * std::cos(e), at.y + dist * std::sin(e), at.z - dist * std::cos(a) * std::cos(e)}, at, {0, 1, 0}, 30, CAMERA_PERSPECTIVE};
            BeginTextureMode(rt_);
            ClearBackground(Color{16, 16, 19, 255});
            BeginMode3D(cam);
            const float x0 = std::floor(at.x), z0 = std::floor(at.z);
            for (int i = -14; i <= 14; ++i) {
                const Color k = i % 2 ? Color{70, 70, 82, 255} : Color{118, 118, 134, 255};
                DrawLine3D({x0 + float(i) * 0.5f, 0, z0 - 7}, {x0 + float(i) * 0.5f, 0, z0 + 7}, k);
                DrawLine3D({x0 - 7, 0, z0 + float(i) * 0.5f}, {x0 + 7, 0, z0 + float(i) * 0.5f}, k);
            }
            rlDrawRenderBatchActive();
            SetShaderValue(char_, l_cam_, &cam.position, SHADER_UNIFORM_VEC3);
            rlDisableBackfaceCulling();
            c.draw(char_mat_);
            rlEnableBackfaceCulling();
            EndMode3D();
            if (!v) DrawText(beat, RW * 5 / 18, RH / 30, RH / 26, Color{200, 190, 160, 255});
            EndTextureMode();
            Image img = LoadImageFromTexture(rt_.texture);
            ImageFlipVertical(&img);
            const float cut = float(RH) * float(W) / float(H);
            ImageCrop(&img, {(float(RW) - cut) / 2, 0, cut, float(RH)});
            ImageResize(&img, W, H);
            const auto* px = static_cast<const unsigned char*>(img.data);
            for (int y = 0; y < H; ++y)
                for (int x = 0; x < W; ++x)
                    for (int k = 0; k < 3; ++k) frame[size_t((y * W * 2 + v * W + x) * 3 + k)] = px[(y * W + x) * 4 + k];
            UnloadImage(img);
        }
        std::fwrite(frame.data(), 1, frame.size(), f);
    });
    c.unload();
    return std::fclose(f) == 0;
}

bool Game::studio_view(const std::string& spec, const std::string& png) {
    char who[160] = {};
    float orbit = 0, elev = 0, dist = 1, tx = 0, ty = 1, fovy = 30;
    if (std::sscanf(spec.c_str(), "%159[^,],%f,%f,%f,%f,%f,%f", who, &orbit, &elev, &dist, &tx, &ty, &fovy) != 7) return false;
    // who = survivor | drowned[N] (N: the citizen), optionally @head / @chest / @pelvis / @hand / @lhand to orbit that
    // joint instead (the target is then offset from it by target_x, target_y; @head orbits from the face),
    // then any of /pose=aim /gun=1 /limp=1 /cut=3+8 (regions cut off first; anatomy.hpp) /pitch=20
    // (aiming 20 degrees up; negative is down) /grip=0..5 (one hand on its gun, or holding a magazine or
    // a shell: Character::grip_view) /reload=0.4 (that far through a reload; the 870's: one shell, /rack
    // into an empty gun, /port starting from the loading port; /live plays it there in real time).
    std::string w = who, at_joint, opts;
    if (const auto k = w.find('/'); k != std::string::npos) { opts = w.substr(k); w.resize(k); }
    if (const auto k = w.find('@'); k != std::string::npos) { at_joint = w.substr(k + 1); w.resize(k); }
    if (w == "m92fs" || w == "r870" || w.rfind("item", 0) == 0) return gun_view(w, opts, orbit, elev, dist, tx, ty, fovy, png);
    const bool survivor = w == "survivor";
    const int variant = !survivor && w.size() > 7 ? std::atoi(w.c_str() + 7) : 0;
    upload_studio_lights();
    Character c = Character::make(survivor ? Kind::Survivor : Kind::Drowned, variant);
    c.place({0, 0, 0}, 0);
    Pose pose = Pose::Idle;
    int swap_to = -2;
    float swap_at = 0.5f, at_t = -1;
    float speed_opt = -1, extra_t = 0;
    std::vector<int> cuts;
    float pitch = 0;
    face::Cue cue;
    bool live = false;   // /live: a reload played up to its moment as the game plays it, not posed and settled there
    for (size_t i = 0; i < opts.size();) {
        const size_t j = std::min(opts.find('/', i + 1), opts.size());
        const std::string o = opts.substr(i + 1, j - i - 1), key = o.substr(0, o.find('=')), val = o.substr(o.find('=') + 1);
        static const std::map<std::string, Pose> poses = {
            {"idle", Pose::Idle}, {"walk", Pose::Walk}, {"run", Pose::Run}, {"aim", Pose::Aim}, {"hurt", Pose::Hurt},
            {"dead", Pose::Dead}, {"dodge", Pose::Dodge}, {"kick", Pose::Kick}, {"reload", Pose::Reload},
            {"shamble", Pose::Shamble}, {"windup", Pose::Windup}, {"strike", Pose::Strike}, {"stagger", Pose::Stagger},
            {"floored", Pose::Floored}, {"crawl", Pose::Crawl}};
        if (key == "pose" && poses.count(val)) pose = poses.at(val);
        if (key == "gun") c.set_weapon(std::atoi(val.c_str()));
        if (key == "at") at_t = std::stof(val);              // that far (s) into a kick, a dodge or a blow, from standing
        if (key == "way") std::sscanf(val.c_str(), "%f:%f", &c.way.x, &c.way.y);   // a dodge: to his right, ahead
        if (key == "swap") std::sscanf(val.c_str(), "%d:%f", &swap_to, &swap_at);
        if (key == "limp") c.limp = float(std::atof(val.c_str()));
        if (key == "pitch") pitch = float(std::atof(val.c_str())) * DEG2RAD;
        if (key == "grip") {   // one hand on its gun, the arms at rest (Character::grip_view)
            c.grip_view = std::atoi(val.c_str());
            c.set_weapon(c.grip_view == 1 || c.grip_view == 2 || c.grip_view == 5 ? 1 : 0);
        }
        if (key == "cut")
            for (size_t a = 0; a < val.size();) { cuts.push_back(std::atoi(val.c_str() + a)); a = std::min(val.find('+', a), val.size()) + 1; }
        if (key == "reload") {   // a reload, this far through (the pose is Reload): /reload=0.4, and for the 870 /rack /port
            pose = Pose::Reload;
            c.reloading.on = true;
            c.reloading.t = float(std::atof(val.c_str()));
        }
        if (key == "rack") c.reloading.kind = reload::Kind::ShellRack;
        if (key == "port") c.reloading.from_grip = false;
        if (key == "live") live = true;
        if (key == "face")                                // a feeling, held at its full: /face=focus (dw/face.hpp)
            for (int f = 0; f < face::MOODS; ++f) if (val == face::MOOD_NAME[f]) { c.face.hold(true); c.face.feel(face::Mood(f), 1.0f); }
        if (key == "calm") c.face.hold(true);             // his quiet face, no feeling and no habit
        if (key == "move")                                // single strings of his face, on top: /move=smile:1+mouth_open:0.5
            for (size_t a = 0; a < val.size();) {
                const size_t e = std::min(val.find('+', a), val.size()), k = val.find(':', a);
                for (int m = 0; m < face::MOVES; ++m) if (k < e && val.substr(a, k - a) == face::MOVE_NAME[m]) c.face.pull(face::Move(m), float(std::atof(val.c_str() + k + 1)));
                a = e + 1;
            }
        if (key == "right") c.stepping.x = std::stof(val);           // walking with the gun up: m/s to his right, ahead
        if (key == "ahead") c.stepping.y = std::stof(val);
        if (key == "lean") c.weight.roll = std::stof(val);           // his weight, as dw/handling.hpp gives it
        if (key == "drive") c.weight.pitch = std::stof(val);
        if (key == "lead") c.weight.lead = std::stof(val);
        if (key == "sink") c.weight.sink = std::stof(val);
        if (key == "blink") c.face.hold(true), c.face.feel(face::DEAD, 2.2f);     // (his lids right down)
        if (key == "look") cue.sees = cue.keen = true, cue.at.yaw = float(std::atof(val.c_str())) * DEG2RAD;      // looking that way (degrees, + his left)
        if (key == "speed") speed_opt = std::stof(val);   // m/s (walk, run: the stride the motion capture takes at it)
        if (key == "t") extra_t = std::stof(val);         // s more of it (a filmstrip: a frame of the stride each)
        i = j;
    }
    if (pose == Pose::Run) cue.effort = 1;
    const float speed = speed_opt >= 0 ? speed_opt : pose == Pose::Walk || pose == Pose::Shamble ? 0.8f : 0.0f;
    if (c.reloading.on && c.weapon() == 1 && c.reloading.kind == reload::Kind::Magazine) c.reloading.kind = reload::Kind::Shell;
    if (live && c.reloading.on) {   // played as the game plays it: from the aim, the reload running in real time up to t
        const float until = c.reloading.t;
        const float secs = c.weapon() == 0 ? 1.4f : c.reloading.kind == reload::Kind::ShellRack ? 0.9f : 0.5f;
        Character::Reloading r = c.reloading;
        c.reloading.on = false;
        for (int f = 0; f < 90; ++f) c.animate(Pose::Aim, 0, 1.0f / 60, pitch);
        for (float t = 0; t < until; t += 1.0f / 60 / secs) {
            r.t = std::min(t, until);
            c.reloading = r;
            c.pump = reload::pump(r.kind, r.t);
            c.animate(Pose::Reload, 0, 1.0f / 60, pitch);
        }
        r.t = until;
        c.reloading = r;
    } else {
        for (int f = 0; f < 90; ++f) c.animate(pose, speed, 1.0f / 60, pitch);
    }
    for (int r : cuts) { MeshData piece; Vector3 centre; c.sever(r, piece, centre); }
    if (survivor) {   // how true the barrel lies to where he faces (the shots fly along his facing)
        const Vector3 b = c.barrel_dir();
        TraceLog(LOG_INFO, "VIEW barrel dir %.2f %.2f %.2f  muzzle %.2f %.2f %.2f", b.x, b.y, b.z, c.muzzle().x, c.muzzle().y, c.muzzle().z);
    }
    if (!live) for (int f = 0; f < 60 + int(extra_t * 60); ++f) c.animate(pose, speed, 1.0f / 60, pitch);
    if (at_t >= 0) {
        for (int f = 0; f < 90; ++f) c.animate(Pose::Idle, 0, 1.0f / 60, 0);
        for (float t = 0; t <= at_t + 1e-4f; t += 1.0f / 60) {
            const float go = pose == Pose::Kick ? moves::kick_travel(t) : pose == Pose::Dodge ? moves::dodge_travel(t) : 0.0f;
            const Vector2 way = pose == Pose::Kick ? Vector2{0, 1} : c.way;
            const bool on = t < (pose == Pose::Kick ? verbs::KICK_TIME : pose == Pose::Dodge ? verbs::DODGE_TIME : verbs::HURT_TIME);      // (and then he stands)
            c.place({way.x * go, 0, -way.y * go}, 0);
            c.animate(on ? pose : Pose::Idle, 0, 1.0f / 60, 0);
        }
    }
    if (swap_to > -2) {   // /swap=gun:how far: putting what he holds away, taking up another
        c.change_weapon(swap_to);
        while (c.changed() < swap_at && c.changing()) c.animate(pose, speed, 1.0f / 120, pitch);
    }
    else c.animate(pose, speed, 1.0f / 60, pitch);
    if (c.has_face() && swap_to < -1 && at_t < 0) for (int f = 0; f < 90; ++f) { c.express(1.0f / 60, cue); c.animate(pose, speed, 1.0f / 60, pitch); }
    render_shadows({&c});
    bind_shadows();
    float a = orbit * DEG2RAD;
    const float e = elev * DEG2RAD;
    Vector3 at{tx, ty, 0};
    if (at_t >= 0) at = Vector3Add(at, {c.joint(J_PELVIS).x, 0, c.joint(J_PELVIS).z});      // (going along with him)
    if (!at_joint.empty()) {
        const Vector3 j = at_joint == "head" ? c.head_point() : at_joint == "hand" ? c.joint(J_WRI_R)
                        : at_joint == "lhand" ? c.joint(J_WRI_L) : c.joint(at_joint == "chest" ? J_CHEST : J_PELVIS);
        at = {j.x + tx, j.y + ty, j.z};
        if (at_joint == "head") { const Vector3 f = c.face_dir(); a += std::atan2(f.x, -f.z); }
    }
    Camera3D cam{};
    cam.position = {at.x + dist * std::sin(a) * std::cos(e), at.y + dist * std::sin(e), at.z - dist * std::cos(a) * std::cos(e)};
    cam.target = at;
    cam.up = {0, 1, 0};
    if (at_joint == "face") {   // square to the face however the head hangs: the orbit turns in the head's own frame
        const Vector3 up = c.head_up(), f = c.face_dir(), right = Vector3CrossProduct(up, f);
        at = Vector3Add(Vector3Add(c.head_point(), Vector3Scale(right, tx)), Vector3Scale(up, ty));
        const float oa = orbit * DEG2RAD;
        const Vector3 dir = Vector3Add(Vector3Add(Vector3Scale(f, std::cos(oa) * std::cos(e)), Vector3Scale(right, std::sin(oa) * std::cos(e))),
                                       Vector3Scale(up, std::sin(e)));
        cam.position = Vector3Add(at, Vector3Scale(dir, dist));
        cam.target = at;
        cam.up = up;
    }
    if (c.grip_view >= 0) {   // a grip: orbit the gun in its own frame (orbit 90 = its right side, 0 = muzzle-on)
        const Matrix G = c.grip_view_frame();
        const Vector3 centre = c.grip_view == 0 || c.grip_view == 3 ? cast::m92fs_at(40 + tx * 1000, -55 + ty * 1000)
                             : c.grip_view == 1                     ? cast::r870_at(-15 + tx * 1000, -45 + ty * 1000)
                             : c.grip_view == 4                     ? cast::m92fs_at(25 + tx * 1000, -85 + ty * 1000)
                             : c.grip_view == 5                     ? cast::r870_at(165 + tx * 1000, -35 + ty * 1000)
                                                                    : cast::r870_at(335 + tx * 1000, -35 + ty * 1000);
        const Vector3 dir{std::sin(a) * std::cos(e), -std::cos(a) * std::cos(e), -std::sin(e)};   // (u, v, w) -> gun space
        cam.position = Vector3Transform(Vector3Add(centre, Vector3Scale(dir, dist)), G);
        cam.target = Vector3Transform(centre, G);
        cam.up = Vector3Subtract(Vector3Transform({0, 0, -1}, G), Vector3Transform({0, 0, 0}, G));
    }
    cam.fovy = fovy;
    cam.projection = CAMERA_PERSPECTIVE;
    BeginTextureMode(rt_);
    ClearBackground(Color{16, 16, 19, 255});
    BeginMode3D(cam);
    SetShaderValue(char_, l_cam_, &cam.position, SHADER_UNIFORM_VEC3);
    rlDisableBackfaceCulling();
    c.draw(char_mat_);
    rlEnableBackfaceCulling();
    if (std::getenv("DW_CLASH")) {   // (tuning) mark every arm point that's gone into the body (Character::clearance)
        std::vector<Vector3> clashes;
        const Character::Clearance cl = c.clearance(&clashes);
        rlDisableDepthTest();
        for (const Vector3& p : clashes) DrawSphere(p, 0.004f, RED);
        rlEnableDepthTest();
        TraceLog(LOG_INFO, "VIEW wrist bend (elbow-wrist vs wrist-knuckle) L %.0f R %.0f", c.wrist_bend(false) * RAD2DEG, c.wrist_bend(true) * RAD2DEG);
        TraceLog(LOG_INFO, "VIEW clearance (mm) larm %.0f rarm %.0f gun %.0f hands %.0f lhand-gun %.0f", cl.larm.depth * 1000, cl.rarm.depth * 1000,
                 cl.gun.depth * 1000, cl.hands.depth * 1000, cl.lhand_gun.depth * 1000);
    }
    EndMode3D();
    EndTextureMode();
    Image img = LoadImageFromTexture(rt_.texture);
    ImageFlipVertical(&img);
    const bool ok = ExportImage(img, png.c_str());
    UnloadImage(img);
    c.unload();
    upload_lights();
    return ok;
}

// A gun on its own, turned side-on (muzzle to the right, its right side facing the camera at
// orbit 0), lit like a catalogue photo so it can be held up against the real thing. opts:
//   /slide=0..1   the slide or fore-end worked back
//   /roll=deg     the picture turned (muzzle up), to match a reference photo's angle
//   /bg=dark      a black backdrop instead of the studio's pale grey
//   /obj=stem     also write the meshes to stem_fixed.obj and stem_moving.obj
//   /synthetic    the 870 in black synthetic rather than walnut
bool Game::gun_view(const std::string& who, const std::string& opts, float orbit, float elev, float dist, float tx, float ty,
                    float fovy, const std::string& png) {
    auto opt = [&](const char* key, float fallback) {
        const auto k = opts.find(key);
        return k == std::string::npos ? fallback : float(std::atof(opts.c_str() + k + std::strlen(key)));
    };
    const float back = opt("/slide=", 0), roll = opt("/roll=", 0);
    const bool dark = opts.find("/bg=dark") != std::string::npos;
    // A product shot: a big soft key above and in front, a fill from the other side, a light
    // behind to trace the edges, and pale surroundings for the steel to mirror.
    const Vector4 pos[8] = {{-0.5f, 1.3f, 1.1f, 9.0f}, {1.3f, 0.2f, 0.9f, 9.0f}, {0.2f, 1.6f, -0.4f, 9.0f}, {-0.6f, 0.4f, -1.3f, 9.0f}};
    const Vector4 col[8] = {{2.3f, 2.27f, 2.22f, 0}, {0.6f, 0.62f, 0.65f, 0}, {1.2f, 1.2f, 1.22f, 0}, {1.0f, 1.02f, 1.05f, 0}};
    const Vector4 dir[8] = {};
    set_lights(pos, col, dir, 4);
    static_lights_ = 4;
    flash_light_ = lamp_light_ = -1;
    const float top[3] = {0.2f, 0.2f, 0.21f}, bot[3] = {0.09f, 0.09f, 0.09f}, rim[3] = {0.2f, 0.2f, 0.21f};
    const float env_top[3] = {1.1f, 1.1f, 1.13f}, env_bot[3] = {0.05f, 0.05f, 0.055f};
    const float fog[3] = {0, 0, 0}, fogr[2] = {50.0f, 60.0f}, softbox = 0.35f;
    const float no_fill[3] = {0, 0, 0};   // (the studio's own lights: no fill)
    SetShaderValue(char_, l_fill_, no_fill, SHADER_UNIFORM_VEC3);
    SetShaderValue(char_, l_softbox_, &softbox, SHADER_UNIFORM_FLOAT);
    SetShaderValue(char_, l_top_, top, SHADER_UNIFORM_VEC3);
    SetShaderValue(char_, l_bot_, bot, SHADER_UNIFORM_VEC3);
    SetShaderValue(char_, l_rim_, rim, SHADER_UNIFORM_VEC3);
    SetShaderValue(char_, l_env_top_, env_top, SHADER_UNIFORM_VEC3);
    SetShaderValue(char_, l_env_bot_, env_bot, SHADER_UNIFORM_VEC3);
    SetShaderValue(char_, l_fog_, fog, SHADER_UNIFORM_VEC3);
    SetShaderValue(char_, l_fogr_, fogr, SHADER_UNIFORM_VEC2);
    for (auto& sm : shadows_) sm.light = sm.dyn = -1;   // no characters: no shadow maps
    bind_shadows();
    const cast::Stock furniture = opts.find("/synthetic") != std::string::npos ? cast::Stock::Synthetic : cast::Stock::Walnut;
    const bool item = who.rfind("item", 0) == 0;   // "item5": a thing from the case (an Item id), as it stands
    cast::GunParts gp = item ? cast::GunParts{} : who == "m92fs" ? cast::m92fs() : cast::r870(MatrixIdentity(), furniture);   // (straight, not as held)
    if (item) {
        const cast::ItemModel im = cast::item_model(std::atoi(who.c_str() + 4));
        gp.fixed = im.mesh;
        gp.centre = im.centre;
        for (size_t k = 0; k < 3; ++k) char_mat_.maps[3 + k].texture = im.maps[k];
        SetShaderValueMatrix(char_, l_lay_, im.lay);
    } else if (opts.find("/plain") == std::string::npos) {   // (/plain: the measured drawing, not the sculpted one)
        bool made = false;
        const char* name = who == "m92fs" ? "pistol" : "shotgun";
        gp = gear::dressed(std::move(gp), name, MatrixIdentity(), made);
        const gear::Maps gm = made ? gear::maps(name) : gear::Maps{};
        for (size_t k = 0; k < 3 && made; ++k) char_mat_.maps[3 + k].texture = gm[k];
    }
    Mesh fixed = upload(gp.fixed), moving = upload(gp.moving);
    if (const auto k = opts.find("/obj="); k != std::string::npos) {   // the meshes as OBJ files (wrist space), for matching photos
        const std::string stem = opts.substr(k + 5, opts.find('/', k + 1) - (k + 5));
        // (raylib's ExportMesh keeps two decimals: a centimetre, far too coarse for a pistol)
        auto write = [](const MeshData& d, const std::string& path) {
            if (FILE* f = std::fopen(path.c_str(), "w")) {
                for (size_t i = 0; i < d.count(); ++i) std::fprintf(f, "v %.6f %.6f %.6f\n", d.pos[i * 3], d.pos[i * 3 + 1], d.pos[i * 3 + 2]);
                for (size_t t = 0; t + 2 < d.count(); t += 3) std::fprintf(f, "f %zu %zu %zu\n", t + 1, t + 2, t + 3);
                std::fclose(f);
            }
        };
        write(gp.fixed, stem + "_fixed.obj");
        write(gp.moving, stem + "_moving.obj");
    }
    Matrix lay = MatrixIdentity();   // wrist space -> side-on: -y to +x (the muzzle right), -z up, +x toward the camera
    lay.m0 = 0; lay.m4 = -1; lay.m8 = 0;
    lay.m1 = 0; lay.m5 = 0; lay.m9 = -1;
    lay.m2 = 1; lay.m6 = 0; lay.m10 = 0;
    const Matrix M = MatrixMultiply(MatrixTranslate(-gp.centre.x, -gp.centre.y, -gp.centre.z), item ? MatrixIdentity() : lay);
    const Matrix Mm = MatrixMultiply(MatrixTranslate(gp.travel.x * back, gp.travel.y * back, gp.travel.z * back), M);
    const float a = orbit * DEG2RAD, e = elev * DEG2RAD;
    Camera3D cam{};
    cam.target = {tx, ty, 0};
    cam.position = {tx + dist * std::sin(a) * std::cos(e), ty + dist * std::sin(e), dist * std::cos(a) * std::cos(e)};
    cam.up = Vector3RotateByAxisAngle({0, 1, 0}, Vector3Normalize(Vector3Subtract(cam.target, cam.position)), roll * DEG2RAD);
    cam.fovy = fovy;
    cam.projection = CAMERA_PERSPECTIVE;
    constexpr int SS = 3;   // drawn at three times the size and shrunk: smooth edges on the machined parts
    RenderTexture2D big = LoadRenderTexture(W * SS, H * SS);
    BeginTextureMode(big);
    ClearBackground(dark ? Color{8, 8, 9, 255} : Color{226, 226, 228, 255});
    BeginMode3D(cam);
    SetShaderValue(char_, l_cam_, &cam.position, SHADER_UNIFORM_VEC3);
    rlDisableBackfaceCulling();
    DrawMesh(fixed, char_mat_, M);
    DrawMesh(moving, char_mat_, Mm);
    rlEnableBackfaceCulling();
    EndMode3D();
    EndTextureMode();
    Image img = LoadImageFromTexture(big.texture);
    ImageFlipVertical(&img);
    ImageResize(&img, W, H);
    const bool ok = ExportImage(img, png.c_str());
    UnloadImage(img);
    UnloadRenderTexture(big);
    UnloadMesh(fixed);
    UnloadMesh(moving);
    TraceLog(LOG_INFO, "VIEW %s: %d + %d triangles", who.c_str(), int(gp.fixed.count() / 3), int(gp.moving.count() / 3));
    upload_lights();
    return ok;
}

// The room's 3D through the same window as the painting: the camera's frustum, cropped to it.
void Game::crop_frustum() const {
    const framing::Frustum fr = framing::frustum(lens(), win_);
    const double n = rlGetCullDistanceNear();
    rlDrawRenderBatchActive();
    rlMatrixMode(RL_PROJECTION);
    rlLoadIdentity();
    rlFrustum(fr.l * n, fr.r * n, fr.b * n, fr.t * n, n, rlGetCullDistanceFar());
    rlMatrixMode(RL_MODELVIEW);
}

void Game::render() {
    const PlateStore::Pair* cur = current_plate();
    if (title_ || !cur) {   // the title screen's black (or, never expected, his room's plate not loaded)
        BeginTextureMode(rt_);
        ClearBackground(BLACK);
        EndTextureMode();
        return;
    }
    const auto& plate = *cur;
    casters_.clear();   // (reused: no allocation per frame)
    gun_lit_.clear();
    casters_.push_back(&hero_);
    // A lamp's shadow is framed on the characters near him (the ones the shot is about): on a city
    // square the Drowned can stand a hundred metres apart, and one shadow map stretched over all of
    // them is too coarse to hold any of them, and picks a lamp out in the middle of nowhere.
    constexpr float SHADOW_REACH = 14.0f;
    for (const auto& e : enemies_) {
        if (!e.active) continue;
        gun_lit_.push_back(&e.body);
        if (std::hypot(e.a.x - player_.x, e.a.z - player_.z) < SHADOW_REACH) casters_.push_back(&e.body);
    }
    render_shadows(casters_, gun_lit_);
    bind_shadows();
    render_mirror();
    draw_canvas(plate);
    SetShaderValueMatrix(plate_, l_pInvView_, MatrixInvert(MatrixLookAt(cam_.position, cam_.target, cam_.up)));
    const float th = std::tan(cam_.fovy * 0.5f * DEG2RAD), tan_half[2] = {th * float(W) / float(H), th};
    SetShaderValue(plate_, l_pTan_, tan_half, SHADER_UNIFORM_VEC2);
    BeginTextureMode(rt_);
    ClearBackground(BLACK);
    rlEnableDepthTest();
    rlEnableDepthMask();
    BeginShaderMode(plate_);
    SetShaderValueTexture(plate_, l_depth_, plate.second);
    SetShaderValueTexture(plate_, l_pSh0_, shadows_[0].rt.depth);
    SetShaderValueTexture(plate_, l_pSh1_, shadows_[1].rt.depth);
    const float dmax = spec_.reach;
    SetShaderValue(plate_, l_near_, &near_, SHADER_UNIFORM_FLOAT);
    SetShaderValue(plate_, l_far_, &far_, SHADER_UNIFORM_FLOAT);
    SetShaderValue(plate_, l_dmax_, &dmax, SHADER_UNIFORM_FLOAT);
    fx_plate();
    const float pw = float(plate.first.width), ph = float(plate.first.height);
    DrawTexturePro(plate.first, {win_.x0() * pw, win_.y0() * ph, win_.h * pw, win_.h * ph}, {0, 0, float(RW), float(RH)}, {0, 0}, 0, WHITE);
    EndShaderMode();
    draw_mirror(plate, {win_.x0() * pw, win_.y0() * ph, win_.h * pw, win_.h * ph}, {0, 0, float(RW), float(RH)});
    BeginMode3D(cam_);
    crop_frustum();
    SetShaderValue(char_, l_cam_, &cam_.position, SHADER_UNIFORM_VEC3);
    rlDisableBackfaceCulling();
    fx_.eye = cam_.position;
    fx_.draw_stains(char_mat_);   // blood on the floor: before anybody, so it never laps over who lies in it
    if (!crowd_.fits) {
        if (white_) people_white(true);
        for (const Character* c : bodies_) c->draw(char_mat_);
        if (white_) people_white(false);
    }
    fx_.draw(char_mat_);   // blood in the air, brass, what came off
    draw_bottles();
    draw_loot();           // what's lying about to be picked up
    draw_leaves();         // the doors, where they hang now
    rlEnableBackfaceCulling();
    EndMode3D();
    lay_people();          // over all that, so their soft edges mix with what is really behind them
    BeginMode3D(cam_);
    crop_frustum();
    rlDisableDepthMask();
    BeginBlendMode(BLEND_ADDITIVE);   // the flash glows over whatever is behind it
    fx_.draw_flash(char_mat_);
    draw_panes();   // shop doors' glass: only what it reflects is added; the lit shop shows through
    EndBlendMode();
    BeginBlendMode(BLEND_ALPHA);
    const float strength = 0.35f;   // contact darkening under the feet; the lights cast the real shadows
    SetShaderValue(blob_, l_blob_, &strength, SHADER_UNIFORM_FLOAT);
    auto blob = [&](const Character& c, const Actor& a) {   // under the feet, or under the whole body when it's down
        const bool down = a.pose == Pose::Dead || a.pose == Pose::Floored || a.pose == Pose::Crawl ||
                          a.pose == Pose::CrawlWindup || a.pose == Pose::CrawlStrike;
        const Vector3 at = down ? Vector3Lerp(c.joint(J_PELVIS), c.joint(J_CHEST), 0.5f) : Vector3{a.x, 0, a.z};
        const float sz = down ? 1.25f : 0.85f;
        DrawMesh(blob_mesh_, blob_mat_, MatrixMultiply(MatrixScale(sz, 1, sz), MatrixTranslate(at.x, 0.012f, at.z)));
    };
    if (peek_ < 0) blob(hero_, player_);
    for (const auto& e : enemies_)
        if (e.active) blob(e.body, e.a);
    draw_fx();
    draw_blasts();
    if (spec_.rain) draw_rain();
    EndBlendMode();
    rlEnableDepthMask();
    EndMode3D();
    EndTextureMode();
    status_drawn_ = false;
    if (status_.is_open()) render_status();
}

// Sheets of falling streaks across the whole shot, from the lens to the far end of the street
// (dw/rain.hpp), each behind whatever the painting or a character puts in front of it: depth-tested,
// not written.
void Game::draw_rain() const {
    const PlateStore::Pair* plate = current_plate();
    if (!plate) return;
    const auto sheets = rain::sheets({cam_.position.x, cam_.position.y, cam_.position.z}, {cam_.target.x, cam_.target.y, cam_.target.z},
                                     cam_.fovy, float(W) / float(H));
    const float t = time_, screen[2] = {float(RW), float(RH)}, win[4] = {win_.x0(), win_.y0(), win_.h, win_.h};
    rlDrawRenderBatchActive();
    rlDisableBackfaceCulling();
    {   // where it lands: the room's floor, a hair above the pavement (the painting hides it under anything nearer)
        const Rect2& b = spec_.bounds;
        const float y = 0.065f, cam[3] = {cam_.position.x, cam_.position.y, cam_.position.z};
        BeginShaderMode(splash_sh_);
        SetShaderValue(splash_sh_, l_sTime_, &t, SHADER_UNIFORM_FLOAT);
        SetShaderValue(splash_sh_, l_sCam_, cam, SHADER_UNIFORM_VEC3);
        SetShaderValue(splash_sh_, l_sScreen_, screen, SHADER_UNIFORM_VEC2);
        SetShaderValue(splash_sh_, l_sWin_, win, SHADER_UNIFORM_VEC4);
        const Vector3 fw = Vector3Normalize(Vector3Subtract(cam_.target, cam_.position));
        SetShaderValue(splash_sh_, l_sFwd_, &fw, SHADER_UNIFORM_VEC3);
        SetShaderValue(splash_sh_, l_sDmax_, &spec_.reach, SHADER_UNIFORM_FLOAT);
        SetShaderValueTexture(splash_sh_, l_sPlate_, plate->first);
        SetShaderValueTexture(splash_sh_, l_sDepth_, plate->second);
        rlBegin(RL_QUADS);
        rlColor4ub(255, 255, 255, 255);
        rlTexCoord2f(b.x0, b.z0); rlVertex3f(b.x0, y, b.z0);
        rlTexCoord2f(b.x0, b.z1); rlVertex3f(b.x0, y, b.z1);
        rlTexCoord2f(b.x1, b.z1); rlVertex3f(b.x1, y, b.z1);
        rlTexCoord2f(b.x1, b.z0); rlVertex3f(b.x1, y, b.z0);
        rlEnd();
        rlDrawRenderBatchActive();
        EndShaderMode();
    }
    // The frame as it stands (painting and people): each drop is lit by whatever is behind it. Lit
    // by the painting alone, rain in front of him glowed with the street behind him, a crawl of
    // bright streaks over his dark coat (the play-test's "covered in static").
    rlDrawRenderBatchActive();
    rlBindFramebuffer(RL_READ_FRAMEBUFFER, rt_.id);
    rlBindFramebuffer(RL_DRAW_FRAMEBUFFER, scene_.id);
    rlBlitFramebuffer(0, 0, RW, RH, 0, 0, RW, RH, 0x00004000);   // (GL_COLOR_BUFFER_BIT)
    rlBindFramebuffer(RL_READ_FRAMEBUFFER, rt_.id);
    rlBindFramebuffer(RL_DRAW_FRAMEBUFFER, rt_.id);
    BeginShaderMode(rain_sh_);
    SetShaderValue(rain_sh_, l_rTime_, &t, SHADER_UNIFORM_FLOAT);
    SetShaderValue(rain_sh_, l_rScreen_, screen, SHADER_UNIFORM_VEC2);
    SetShaderValue(rain_sh_, l_rWin_, win, SHADER_UNIFORM_VEC4);
    for (int i = 0; i < rain::SHEETS; ++i) {
        const rain::Sheet& s = sheets[size_t(i)];
        const float seed = 1.0f + float(i) * 7.31f;
        SetShaderValue(rain_sh_, l_rDist_, &s.dist, SHADER_UNIFORM_FLOAT);
        SetShaderValue(rain_sh_, l_rSeed_, &seed, SHADER_UNIFORM_FLOAT);
        SetShaderValueTexture(rain_sh_, l_rPlate_, plate->first);
        SetShaderValueTexture(rain_sh_, l_rScene_, scene_.texture);
        const float uv[4][2] = {{s.u0, s.v0}, {s.u1, s.v0}, {s.u1, s.v1}, {s.u0, s.v1}};
        rlBegin(RL_QUADS);
        rlColor4ub(255, 255, 255, 255);
        for (int k = 0; k < 4; ++k) {
            rlTexCoord2f(uv[k][0], uv[k][1]);
            rlVertex3f(s.c[k].x, s.c[k].y, s.c[k].z);
        }
        rlEnd();
        rlDrawRenderBatchActive();   // (each sheet its own uniforms)
    }
    EndShaderMode();
    rlEnableBackfaceCulling();
}

void Game::present() const {
    ClearBackground(BLACK);
    const float t = time_, res[2] = {float(W), float(H)};
    SetShaderValue(post_, l_time_, &t, SHADER_UNIFORM_FLOAT);
    SetShaderValue(post_, l_res_, res, SHADER_UNIFORM_VEC2);
    BeginShaderMode(post_);
    const framing::Fit on = framing::fit(float(GetScreenWidth()), float(GetScreenHeight()), focus_);
    DrawTexturePro(rt_.texture, {on.from.x * float(RW), 0, on.from.width * float(RW), -float(RH)}, on.onto, {0, 0}, 0, WHITE);
    EndShaderMode();
    if (title_) { draw_title(); return; }
    if (status_.is_open() && status_drawn_) {   // the case, over everything
        const float sw = float(GetScreenWidth()), sh = float(GetScreenHeight()), uw = std::min(sw, sh * float(W) / float(H)), uh = uw * float(H) / float(W);
        DrawTexturePro(ui_rt_.texture, {0, 0, float(W), -float(H)}, {(sw - uw) / 2, (sh - uh) / 2, uw, uh}, {0, 0}, 0, WHITE);
        return;
    }
    if (peek_ >= 0) {   // through the crack: the rest of the frame is the dark of the door
        const float sw = float(GetScreenWidth()), sh = float(GetScreenHeight());
        DrawRectangleGradientH(0, 0, int(sw * 0.3f), int(sh), Color{0, 0, 0, 235}, Color{0, 0, 0, 0});
        DrawRectangleGradientH(int(sw * 0.7f), 0, int(sw * 0.3f) + 1, int(sh), Color{0, 0, 0, 0}, Color{0, 0, 0, 235});
    }
    draw_glints();
    draw_taken();
    draw_struggle();
    draw_text_box();
    if (banner_t_ > 0) {
        unsigned char a = static_cast<unsigned char>(std::min(1.0f, banner_t_) * 210);
        DrawText(spec_.display_name.c_str(), 40, 34, 26, Color{210, 200, 180, a});
    }
    // No HUD: how hurt he is shows in his limp; ammo and health live on the status screen.
    // Only death gets words on the screen, as in the classic games.
    if (beat_.busy()) DrawRectangle(0, 0, GetScreenWidth(), GetScreenHeight(), Color{0, 0, 0, static_cast<unsigned char>(255 * beat_.black())});
    if (pmode_ == PMode::Dead) draw_death();
    if (end_t_ > 0) draw_end();
    if (paused_) draw_menu();
    if (debug) {
        std::string es;
        for (const auto& e : enemies_)
            if (e.active) es += TextFormat("  %s:%d%s", e.id.c_str(), int(e.brain.state), e.crawling ? "c" : "");
        DrawText(TextFormat("%d fps  shot %s  pos %.2f %.2f  %s  hp %.0f  mag %d/%d%s", GetFPS(), shot_.c_str(), player_.x, player_.z,
                            settings_.tank ? "TANK" : "MODERN", health_, guns_[gun_].mag, inv_.count_of(guns_[gun_].spec().ammo), es.c_str()),
                 10, 10, 18, YELLOW);
    }
}

}  // namespace dw
