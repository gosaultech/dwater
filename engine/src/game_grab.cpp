// damned_waters/engine/src/game_grab.cpp
// Purpose: a Drowned with its hands on him (dw/grab.hpp has the rules and the movements; this plays them on the two bodies):
//  * the lunge's hands going out for his coat, and closing on it;
//  * the struggle: the two of them staggering about, its weight on him, every tap of the button driving it off a little;
//  * the bite, or the shove that sends it reeling; the sounds, the pad's rumble, the button on the screen;
//  * --grabtest: both bodies played through a grab with nobody else about, and measured: the hands on the coat, the bodies out of each
//    other, the feet down, its mouth at his neck. (DW_GRAB_STRIP=<prefix> saves pictures of it.)
// ELI5: a fight director with two stunt people: he counts the beats, they each know their half, and he checks nobody really gets hurt.
#include <cmath>
#include <cstdlib>
#include <fstream>

#include "game.hpp"
#include "rlgl.h"

namespace dw {
namespace {
constexpr float HIS_R = 0.28f, ITS_R = 0.32f;
Vector3 flat(float yaw) { const V2 f = forward_from_yaw(yaw); return {f.x, 0, f.z}; }

// Its palms: on the front of his coat either side of his collar, the fingers up and closing on it.
void hands_on_him(Character& it, const Character& him, float w, float lean = 0) {
    const Vector3 out = him.chest_dir(), right = Vector3CrossProduct(out, {0, 1, 0});
    const float top = it.joint(J_SHO_L).y - him.joint(J_CHEST).y;      // (no higher than its own shoulders: the small ones hang on lower down)
    for (int side = 0; side < 2; ++side) {      // (they face each other: its left is on his right)
        const float s = side ? -1.0f : 1.0f;
        it.held.palm[side] = {him.coat_at((0.125f + 0.07f * std::clamp(lean, 0.0f, 1.0f)) * s, std::clamp(top - (side ? 0.02f : 0.07f), -0.10f, side ? 0.12f : 0.07f)), Vector3Add(Vector3Negate(out), Vector3Scale(right, -(0.25f + 0.9f * std::clamp(lean, 0.0f, 1.0f)) * s)),
                              Vector3Add(Vector3{0, 1, 0}, Vector3Scale(right, 0.55f * s)), w};
    }
}

// Its mouth after the side of his neck (or, for a small one, what it can reach below it): off by an arm's push while he holds it away.
// Where that is: the side of his neck, or as far up as it gets its mouth, where he is thicker.
Vector3 where_it_bites(const Character& it, const Character& him, float side) {
    const Vector3 f = it.chest_dir(), ahead = Vector3Normalize({f.x, 0, f.z}), right = Vector3CrossProduct(ahead, {0, 1, 0});
    Vector3 neck = Vector3Lerp(him.joint(J_NECK), him.head_point(), 0.35f);
    const float low = std::clamp(neck.y - (it.joint(J_NECK).y + 0.05f), 0.0f, 0.22f);
    neck.y -= low;
    return Vector3Add(Vector3Add(neck, Vector3Scale(right, -0.045f * side)), Vector3Scale(ahead, -0.082f - 0.54f * low));
}
void seek_neck(grab::Seek& k, const Character& it, const Character& him, const grab::Grab& g, float side, float dt) {
    const Vector3 f = it.chest_dir(), ahead = Vector3Normalize({f.x, 0, f.z}), right = Vector3CrossProduct(ahead, {0, 1, 0});
    const Vector3 m = it.mouth();
    const float off = g.phase == grab::Phase::Bitten ? 0.07f * (1 - grab::ease((g.t - 0.06f) / 0.14f)) : 0.05f + 0.15f * (1 - std::clamp(g.lean, 0.0f, 1.0f));
    const Vector3 to = Vector3Subtract(Vector3Add(where_it_bites(it, him, side), Vector3Scale(ahead, -off)), m);
    k.update(Vector3DotProduct(to, ahead), Vector3DotProduct(to, right), to.y, dt);
}

// His: the left flat under its collarbone, the right, with the pistol in it, a forearm across it.
void hands_on_it(Character& him, const Character& it, float w) {
    const Vector3 out = it.chest_dir(), right = Vector3CrossProduct(out, {0, 1, 0});
    him.held.palm[0] = {it.coat_at(0.07f, 0.11f), Vector3Negate(out), Vector3Add(Vector3{0, 1, 0}, Vector3Scale(right, 0.35f)), w};
    const Vector3 mine = him.chest_dir(), my_left = Vector3CrossProduct({0, 1, 0}, mine);
    him.held.palm[1] = {Vector3Add(it.coat_at(-0.13f, 0.02f), Vector3Scale(out, 0.055f)), Vector3Add(my_left, Vector3Scale(mine, 0.35f)),
                        Vector3Add(Vector3{0, 1, 0}, Vector3Scale(mine, 0.25f)), w};
}
}  // namespace

bool Game::grabs(const Enemy& e) const { return e.breed == 0 && !e.crawling && e.damage.hands() > 0; }

bool Game::grab_him(int i) {
    if (pmode_ == PMode::Grabbed || pmode_ == PMode::Dead || pmode_ == PMode::Kick || invuln_ > 0 || grab_rest_ > 0) return false;
    if (pmode_ == PMode::Dodge && pmode_t_ <= verbs::DODGE_IFRAMES) return false;
    Enemy& e = enemies_[size_t(i)];
    grab_.begin(e.damage.hands());
    grab_foe_ = i;
    seek_ = {};
    grab_side_ = (e.variant & 1) ? 1.0f : -1.0f;
    ++stats_.grabs;
    for (auto& o : enemies_)      // (whoever else was about to, doesn't: it waits its turn)
        if (&o != &e && o.active && o.brain.state == EState::Attack) o.brain.go(EState::Pursuit);
    set_pmode(PMode::Grabbed);
    mover_.stop();
    aim_target_ = -1;
    health_ = std::max(1.0f, health_ - grab::CATCH_DAMAGE);      // (being caught never kills him: the bite does)
    stats_.damage_taken += grab::CATCH_DAMAGE;
    sfx_.play_at("flesh_slap", hero_.joint(J_CHEST));
    his_voice("player_hurt");
    input_.rumble(0.8f, 0.5f, 0.18f);
    return true;
}

void Game::let_go() {
    grab_.end();
    grab_foe_ = -1;
    grab_rest_ = grab::REST;
    if (pmode_ == PMode::Grabbed) set_pmode(PMode::Normal);
}

void Game::update_grabbed(float dt) {
    Actor& p = player_;
    p.pose = Pose::Grapple;
    Enemy* e = grab_foe_ >= 0 && grab_foe_ < int(enemies_.size()) ? &enemies_[size_t(grab_foe_)] : nullptr;
    const bool alone = !e || !e->active || e->brain.dead();
    if (alone && grab_.phase != grab::Phase::Free) { let_go(); return; }      // (something else killed it)
    const bool tapped = in_.hit(ACT_INTERACT);
    const grab::Phase was = grab_.phase;
    const grab::Event ev = grab_.update(dt, tapped);
    if (tapped && grab_.struggling()) {
        input_.rumble(0.25f + 0.5f * grab_.lean, 0.35f, 0.08f);
        sfx_.play_at(frand() < 0.5f ? "flesh_slap" : "kick_swing", hero_.joint(J_CHEST), 0.55f);
    }
    if (grab_.struggling() && !alone && (e->gurgle -= dt) <= 0) e->gurgle = 0.9f + 0.6f * frand(), say(*e, snd::Cue::Attack);
    if (was != grab_.phase && grab_.phase == grab::Phase::Free) {
        sfx_.play("kick_swing");
        his_voice("player_hurt");
    }
    if (ev == grab::Event::Over) { let_go(); invuln_ = std::max(invuln_, 0.5f); return; }
    if (!e) return;
    // Which way it has him, turning slowly as they wrestle; its weight walks him backward, his pushes walk it back.
    Vector3 to{p.x - e->a.x, 0, p.z - e->a.z};
    const float d = std::hypot(to.x, to.z);
    to = d > 1e-3f ? Vector3Scale(to, 1 / d) : flat(e->a.yaw);
    if (ev == grab::Event::Shove) {
        ++stats_.escapes;
        e->brain.overbalance(grab::REELS);
        e->thrown = 0;
        e->push_x = to.x * -3.6f, e->push_z = to.z * -3.6f;
        sfx_.play_at("kick_hit", e->body.joint(J_CHEST), 1.1f);
        say(*e, snd::Cue::Hurt);
        input_.rumble(0.9f, 0.5f, 0.16f);
        grab_foe_ = -1;      // (from here it goes its own way)
        return;
    }
    if (alone) return;
    if (ev == grab::Event::Bite) {
        const float harm = e->damage.off[R_JAW] ? 6.0f : e->bite;
        health_ = std::max(0.0f, health_ - harm);
        stats_.damage_taken += harm;
        sfx_.play_at("drowned_bite", hero_.joint(J_NECK));
        fx_.blood_spray(Vector3Lerp(hero_.joint(J_NECK), hero_.joint(grab_side_ > 0 ? J_SHO_R : J_SHO_L), 0.4f), to, 10, 1.5f);
        input_.rumble(1, 0.8f, 0.25f);
        if (health_ <= 0) {
            ++stats_.deaths;
            e->brain.go(EState::Recovery);
            let_go();
            set_pmode(PMode::Dead);
            his_voice("player_death");
            dead_t_ = 0;
            return;
        }
        his_voice("player_hurt");
    }
    const float turn = grab_.struggling() ? 1.25f * std::sin(grab_.clock * 2.6f + 0.5f) * dt : 0.0f, c = std::cos(turn), s = std::sin(turn);
    to = {to.x * c + to.z * s, 0, -to.x * s + to.z * c};
    const float drift = grab_.struggling() ? 0.9f * (grab_.lean - 0.20f) - 0.75f * grab_.jolt + 0.30f * std::sin(grab_.clock * 4.3f) : 0.0f;
    p.x += to.x * drift * dt, p.z += to.z * drift * dt;
    collide(p.x, p.z, HIS_R);
    const float want = grab::gap(grab_, e->body.arm_length()), gap = want + (d - want) * std::exp(-dt * 15.0f);
    e->a.x = p.x - to.x * gap, e->a.z = p.z - to.z * gap;
    collide(e->a.x, e->a.z, ITS_R * 0.6f);
    const auto round = [&](float from, float goal) { return from + wrap_pi(goal - from) * (1 - std::exp(-dt * 13.0f)); };
    p.yaw = round(p.yaw, yaw_towards(p.x, p.z, e->a.x, e->a.z));
    e->a.yaw = round(e->a.yaw, yaw_towards(e->a.x, e->a.z, p.x, p.z));
    e->a.pose = Pose::Grapple, e->a.speed = 0;
}

void Game::shape_grab(Enemy* e) {
    if (!e) {       // him: before he is animated, so where it is a frame ago
        if (pmode_ != PMode::Grabbed) return;
        hero_.held.shape = grab::victim(grab_, grab_side_);
        if (grab_foe_ >= 0) hands_on_it(hero_, enemies_[size_t(grab_foe_)].body, hero_.held.shape.hands);
        else for (auto& h : hero_.held.palm) h.w = hero_.held.shape.hands;
        return;
    }
    Character& it = e->body;
    const float side = (e->variant & 1) ? 1.0f : -1.0f;
    if (grab_foe_ >= 0 && e == &enemies_[size_t(grab_foe_)]) {
        it.held.shape = grab::holder(grab_, side);
        if (grab_.phase != grab::Phase::Free) seek_neck(seek_, it, hero_, grab_, side, std::min(e->owed, 0.05f));
        seek_.on(it.held.shape.body);
        hands_on_him(it, hero_, it.held.shape.hands, grab_.lean);
    } else if (e->thrown >= 0) {
        it.held.shape = grab::thrown(e->thrown, side);
        for (auto& h : it.held.palm) h.w = 0;
    } else {        // on its way to him: in the last of it the hands are for his coat and nothing else
        const float lands = e->brain.windup, t = e->brain.state == EState::Recovery ? lands + e->brain.strike_window + e->brain.t : e->brain.t;
        it.held.shape = grab::lunge(t, lands, side);
        const float d = std::hypot(e->a.x - player_.x, e->a.z - player_.z);
        hands_on_him(it, hero_, t > lands + 0.02f ? 0 : grab::ease((t - 0.62f * lands) / (0.38f * lands)) * grab::ease((1.25f - d) / 0.3f));
    }
}

// The button, over the two of them: it jumps at every press, and the ring round it fills as he gets free.
void Game::draw_struggle() const {
    if (pmode_ != PMode::Grabbed || !grab_.struggling()) return;
    const float sw = float(GetScreenWidth()), sh = float(GetScreenHeight()), u = std::min(sw, sh) / 720.0f;
    const float beat = 1 + 0.10f * std::fabs(std::sin(grab_.clock * 9.0f)) - 0.14f * grab_.jolt, s = 46 * u * beat;
    const Vector2 c{sw / 2, sh * 0.88f};
    DrawRing(c, s * 0.78f, s * 0.94f, 0, 360, 48, Color{20, 18, 18, 170});
    DrawRing(c, s * 0.78f, s * 0.94f, -90, -90 + 360 * grab_.won, 48, Color{225, 215, 195, 240});
    draw_glyph(c.x - s / 2, c.y, 0, "E", s);
}

// ── Measured ──
int Game::grabtest(const std::string& report) {
    std::ofstream out(report);
    int fails = 0;
    const char* strip = std::getenv("DW_GRAB_STRIP");
    constexpr float DT = 1.0f / 60, LANDS = 0.85f;
    for (int gun = 0; gun < 2; ++gun)
        for (int variant = 0; variant < 3; ++variant)
            for (int wins = 1; wins >= 0; --wins) {
                if (strip && (gun != (std::getenv("DW_GRAB_GUN") ? 1 : 0) || variant != (std::getenv("DW_GRAB_WHO") ? std::atoi(std::getenv("DW_GRAB_WHO")) : 0) || wins != (std::getenv("DW_GRAB_LOSE") ? 0 : 1))) continue;
                Character him = Character::make(Kind::Survivor), it = Character::make(Kind::Drowned, variant);
                him.set_weapon(gun);
                const float side = (variant & 1) ? 1.0f : -1.0f;
                float x = 1.35f, thrown = -1, v = 0;       // (it comes along x, he stands at 0 facing it)
                him.place({0, 0, 0}, -kPi / 2), it.place({x, 0, 0}, kPi / 2);
                for (int f = 0; f < 60; ++f) him.animate(Pose::Idle, 0, DT), it.animate(Pose::Shamble, 0.5f, DT);
                grab::Grab g;
                grab::Seek seek;
                float off = 0, into = 0, slide = 0, mouth = 9, arms = 0;
                Vector3 was[4]{};
                int n = 0, shot = 0;
                float clock = 0;
                for (int f = 0; f < 420; ++f, clock += DT) {
                    const float t = clock;
                    bool lunging = !g.on() && thrown < 0 && t < LANDS;
                    if (!g.on() && thrown < 0 && t >= LANDS) g.begin(2);
                    if (lunging) { if (t > 0.42f * LANDS) x = std::max(0.60f, x - DT * std::clamp((x - 0.62f) / std::max(LANDS - t, 0.08f), 0.0f, 2.6f)); }
                    else if (g.on()) {
                        const grab::Event ev = g.update(DT, wins && f % 15 == 0);
                        if (ev == grab::Event::Shove) thrown = 0, v = 3.6f;
                        if (ev == grab::Event::Over) g.end();
                    }
                    if (thrown >= 0) x += (v + 0.9f * (thrown < grab::REELS)) * DT, v *= std::exp(-DT * 6.0f), thrown += DT;
                    else if (g.on()) x = grab::gap(g, it.arm_length()) + (x - grab::gap(g, it.arm_length())) * std::exp(-DT * 15.0f);
                    if (thrown > grab::REELS) break;
                    him.place({0, 0, 0}, -kPi / 2), it.place({x, 0, 0}, kPi / 2);
                    if (g.on()) {
                        him.held.shape = grab::victim(g, side);
                        if (thrown < 0) hands_on_it(him, it, him.held.shape.hands);
                        else for (auto& h : him.held.palm) h.w = him.held.shape.hands;
                    }
                    him.animate(g.on() ? Pose::Grapple : Pose::Idle, 0, DT);
                    if (thrown >= 0) { it.held.shape = grab::thrown(thrown, side); for (auto& h : it.held.palm) h.w = 0; }
                    else if (g.on()) {
                        it.held.shape = grab::holder(g, side);
                        if (g.phase != grab::Phase::Free) seek_neck(seek, it, him, g, side, DT);
                        seek.on(it.held.shape.body);
                        hands_on_him(it, him, it.held.shape.hands, g.lean);
                    }
                    else it.held.shape = grab::lunge(t, LANDS, side), hands_on_him(it, him, grab::ease((t - 0.62f * LANDS) / (0.38f * LANDS)) * grab::ease((1.25f - x) / 0.3f));
                    it.animate(Pose::Grapple, 0, DT);
                    if (g.struggling() && g.clock > 0.3f) {
                        ++n;
                        for (int s = 0; s < 2; ++s) off = std::max(off, Vector3Distance(it.palm_point(s), it.held.palm[s].at) - 0.016f);
                        if (gun == 0) arms = std::max(arms, Vector3Distance(him.palm_point(false), him.held.palm[0].at) - 0.016f);
                        for (int j : {J_SPINE, J_CHEST, J_NECK, J_HEAD}) into = std::max({into, him.body_depth(it.joint(j), 0.075f), it.body_depth(him.joint(j), 0.075f)});
                        const Vector3 feet[4] = {him.joint(J_ANK_L), him.joint(J_ANK_R), it.joint(J_ANK_L), it.joint(J_ANK_R)};
                        for (int k = 0; k < 4; ++k) {      // a foot on the ground that moves along it
                            if (n > 1 && feet[k].y < 0.105f && was[k].y < 0.105f) slide = std::max(slide, std::hypot(feet[k].x - was[k].x, feet[k].z - was[k].z) / DT);
                            was[k] = feet[k];
                        }
                    }
                    if (g.phase == grab::Phase::Bitten && g.t > grab::BITE_AT) mouth = std::min(mouth, Vector3Distance(it.mouth(), where_it_bites(it, him, side)));
                    if (strip && f % 9 == 0) {
                        render_shadows({&him, &it});
                        bind_shadows();
                        Camera3D cam{};
                        const float a = (std::getenv("DW_GRAB_ORBIT") ? float(std::atof(std::getenv("DW_GRAB_ORBIT"))) : 20.0f) * DEG2RAD;
                        cam.target = {0.45f, 0.98f, 0}, cam.position = {0.45f + 3.3f * std::sin(a), 1.35f, 3.3f * std::cos(a)}, cam.up = {0, 1, 0}, cam.fovy = 38, cam.projection = CAMERA_PERSPECTIVE;
                        BeginTextureMode(rt_);
                        ClearBackground(Color{46, 48, 54, 255});
                        BeginMode3D(cam);
                        SetShaderValue(char_, l_cam_, &cam.position, SHADER_UNIFORM_VEC3);
                        rlDisableBackfaceCulling();
                        him.draw(char_mat_), it.draw(char_mat_);
                        rlEnableBackfaceCulling();
                        EndMode3D();
                        EndTextureMode();
                        Image img = LoadImageFromTexture(rt_.texture);
                        ImageFlipVertical(&img);
                        ImageResize(&img, 640, 360);
                        ExportImage(img, TextFormat("%s%03d.png", strip, shot++));
                        UnloadImage(img);
                    }
                }
                const bool ok = off < 0.02f && into < 0.03f && slide < 2.6f && (wins || mouth < 0.06f);
                fails += !ok;
                out << (ok ? "OK   " : "BAD  ") << (gun ? "shotgun" : "pistol ") << " drowned" << variant << (wins ? " gets free" : " is bitten")
                    << TextFormat(": its hands off his coat %.0f mm, his hand off it %.0f, one into the other %.0f, feet sliding %.2f m/s", off * 1000, arms * 1000, into * 1000, slide)
                    << (wins ? "" : TextFormat(", its mouth %.0f mm from his neck", mouth * 1000)) << "\n";
                him.unload(), it.unload();
            }
    out << fails << " failed\n";
    return fails;
}

}  // namespace dw
