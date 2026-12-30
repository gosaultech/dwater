// damned_waters/engine/src/game_film.cpp
// Purpose: puts a filmed fire (dw/film.hpp; tools/art/vuur.py) back where it burns. The film was shot through this view's own
// lens, so a pixel of it belongs at the same pixel of the painting; what is needed is only how far off it is, for the railing,
// the hull and him to stand in front of it. So it is shown on an upright sheet along the boat, and its mirror image on the
// water before it. Then its embers (streaks, live), and its glow in the air.
//
// ELI5: a cinema screen cut to the shape of the scene: one stands on the boat, one floats on the canal.
#include <raylib.h>
#include <raymath.h>
#include <rlgl.h>

#include <cmath>

#include "dw/film.hpp"
#include "game.hpp"

namespace dw {

float Game::film_light(const Fx& f) const {
    const PlateStore::Film* m = plates_.film(spec_.id, shot_);
    return m ? 1.0f + (film::brightness(m->reel, time_, f.seed) - 1.0f) * film_on_ : 1.0f;
}

void Game::draw_film(const Fx& f) const {
    const Vector3 at{f.pos.x, f.pos.y, f.pos.z}, cp = cam_.position;
    const float a = f.yaw * DEG2RAD;
    const Vector3 along{std::cos(a), 0, -std::sin(a)};                // the length of what burns
    Vector3 side{std::sin(a), 0, std::cos(a)};                        // and across it, toward the lens
    if (Vector3DotProduct(Vector3Subtract(cp, at), side) < 0) side = Vector3Negate(side);
    const Vector3 across{std::sin(a), 0, std::cos(a)};
    const Vector3 fw = Vector3Normalize(Vector3Subtract(cam_.target, cp));
    if (const PlateStore::Film* m = plates_.film(spec_.id, shot_); m && film_on_ > 0) {
        const Matrix vp = MatrixMultiply(MatrixLookAt(cp, cam_.target, cam_.up), MatrixPerspective(cam_.fovy * DEG2RAD, 16.0 / 9.0, 0.05, 200.0));
        const film::Shown s = film::shown(m->reel, time_, f.seed);
        const film::Sheet &fl = m->reel.flame, &sm = m->reel.smoke;
        const float cells_f[2] = {float(fl.cols), float(fl.rows)}, cells_s[2] = {float(sm.cols), float(sm.rows)};
        const float now[3] = {float(s.now.a), float(s.now.b), s.now.k}, next[3] = {float(s.next.a), float(s.next.b), s.next.k};
        BeginBlendMode(BLEND_ALPHA_PREMULTIPLY);
        BeginShaderMode(vuur_sh_);
        SetShaderValueMatrix(vuur_sh_, l_vuur_[0], vp);
        SetShaderValue(vuur_sh_, l_vuur_[1], fl.rect, SHADER_UNIFORM_VEC4);
        SetShaderValue(vuur_sh_, l_vuur_[2], cells_f, SHADER_UNIFORM_VEC2);
        SetShaderValue(vuur_sh_, l_vuur_[3], sm.rect, SHADER_UNIFORM_VEC4);
        SetShaderValue(vuur_sh_, l_vuur_[4], cells_s, SHADER_UNIFORM_VEC2);
        SetShaderValueTexture(vuur_sh_, l_vuur_[5], m->smoke);
        SetShaderValue(vuur_sh_, l_vuur_[6], now, SHADER_UNIFORM_VEC3);
        SetShaderValue(vuur_sh_, l_vuur_[7], next, SHADER_UNIFORM_VEC3);
        SetShaderValue(vuur_sh_, l_vuur_[8], &s.mix, SHADER_UNIFORM_FLOAT);
        SetShaderValue(vuur_sh_, l_vuur_[9], &film_on_, SHADER_UNIFORM_FLOAT);
        auto quad = [](Vector3 p, Vector3 u, Vector3 v) {
            rlBegin(RL_QUADS);
            rlColor4ub(255, 255, 255, 255);
            for (const Vector3& q : {p, Vector3Add(p, u), Vector3Add(Vector3Add(p, u), v), Vector3Add(p, v)}) {
                rlTexCoord2f(0, 0);
                rlVertex3f(q.x, q.y, q.z);
            }
            rlEnd();
        };
        constexpr float LONG = 34.0f, HIGH = 32.0f;                   // (seen aslant, its smoke crosses the sheet far past its ends)
        const float y0 = std::max(f.water, at.y - 2.0f);
        const Vector3 end = Vector3Subtract({at.x, y0, at.z}, Vector3Scale(along, LONG));
        rlSetTexture(m->flame.id);
        quad(end, Vector3Scale(along, 2 * LONG), {0, HIGH, 0});
        if (f.water > -50) quad({end.x, f.water + 0.04f, end.z}, Vector3Scale(along, 2 * LONG), Vector3Scale(side, 60.0f));
        rlDrawRenderBatchActive();
        rlSetTexture(0);
        EndShaderMode();
        EndBlendMode();
    }
    // The embers: each a short soft streak along its flight, brightest at its head and down its middle, never thinner than the
    // picture can show (fainter instead).
    BeginBlendMode(BLEND_ADDITIVE);
    rlSetTexture(rlGetTextureIdDefault());
    rlBegin(RL_QUADS);
    const float px = 2 * std::tan(cam_.fovy * DEG2RAD / 2) * win_.h / float(H);      // how wide a pixel of the window is, a metre off
    auto out = [&](Vector3 q) { return Vector3Add(Vector3Add(at, Vector3Scale(along, q.x)), Vector3Add({0, q.y, 0}, Vector3Scale(across, q.z))); };
    for (int i = 0; i < film::EMBERS; ++i) {
        const film::Ember e = film::ember(i, time_, f.seed, f.size / 2, f.high / 2, {f.wind.x, f.wind.z});
        if (e.heat < 0.04f) continue;
        const Vector3 p = out(e.p), q = out(Vector3Subtract(e.p, Vector3Scale(e.v, 1.0f / 40)));      // (a fortieth of a second's flight: a film shutter's)
        const float off = Vector3DotProduct(Vector3Subtract(p, cp), fw);
        if (off < 0.5f) continue;
        const float big = film::hash(float(i) * 0.77f), real = 0.010f + 0.026f * big * big * big, wide = std::max(real, 1.15f * px * off);
        const float thin = std::min(1.0f, real / wide * 2.6f);
        Vector3 sideways = Vector3CrossProduct(Vector3Subtract(q, p), Vector3Subtract(cp, p));
        const float l = Vector3Length(sideways);
        if (l < 1e-6f) continue;
        sideways = Vector3Scale(sideways, wide / l);
        const float h = e.heat;
        const auto alpha = static_cast<unsigned char>(255 * std::min(1.0f, thin * (0.35f + h)));
        auto corner = [&](Vector3 v, unsigned char lit) {
            rlColor4ub(255, static_cast<unsigned char>(48 + 122 * h), static_cast<unsigned char>(10 + 50 * h * h), lit);
            rlTexCoord2f(0.5f, 0.5f);
            rlVertex3f(v.x, v.y, v.z);
        };
        const Vector3 nose = Vector3Add(p, Vector3Scale(Vector3Normalize(Vector3Subtract(p, q)), wide));
        for (const float w : {-1.0f, 1.0f}) {                     // its two halves, each from the bright middle out to nothing
            const Vector3 o = Vector3Scale(sideways, w);
            corner(p, alpha), corner(nose, 0), corner(Vector3Add(p, o), 0), corner(Vector3Add(p, o), 0);
            corner(p, alpha), corner(Vector3Add(p, o), 0), corner(Vector3Add(q, o), 0), corner(q, static_cast<unsigned char>(alpha / 4));
        }
    }
    rlEnd();
    rlDrawRenderBatchActive();
    rlSetTexture(0);
    EndBlendMode();
}

}  // namespace dw
