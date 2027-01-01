// damned_waters/engine/src/game_sound.cpp
// Purpose: what the game does with sound each frame, read off the bodies themselves so it lands where
// the eye sees it: a boot's sound when the foot comes to rest, a body's when its chest meets the floor, a
// casing's when it bounces; the Drowned's voices (one throat each, muffled through walls and shut
// doors); his breath; the trigger's slack and its click coming back. The recipes and levels are in
// sound.cpp's table; the mixing in mixer.cpp.
//
// ELI5: a foley artist watching the picture, matching every step by hand.
#include "game.hpp"

#include <raymath.h>
#include <algorithm>
#include <cmath>

namespace dw {
namespace {
constexpr float TOGETHER = 0.07f;       // s: two feet landing closer than this are one landing
constexpr float THROUGH_A_WALL = 0.72f; // how muffled a Drowned is with a wall or a shut door in between
snd::How whose(int owner, float muffle, int who = 0) {
    snd::How h;
    h.owner = h.throat = owner;
    h.muffle = muffle;
    h.who = who;
    return h;
}
}  // namespace

// Its voice. One throat, so a noise it's making may be cut off by a more pressing one, never by a groan.
void Game::say(Enemy& e, snd::Cue cue) {
    static constexpr const char* EVENT[] = {"drowned_idle", "drowned_alert", "drowned_hurt", "drowned_attack", "drowned_windup", "drowned_death"};
    if (!e.throat.may(cue)) return;
    const int owner = int(&e - enemies_.data()) + 1;
    const float t = sfx_.play_at(EVENT[int(cue)], e.body.head_point(), e.crawling ? 0.85f : 1.0f, [&] { snd::How h = whose(owner, e.muffle, e.variant); h.cents = e.body.size > 1.01f ? -900.0f * (e.body.size - 1) * 2.4f : e.breed == 1 ? 260.0f : 0.0f; return h; }());
    e.throat.say(cue, t);
}

void Game::his_voice(const char* event) {
    snd::How h;
    h.throat = 1000;   // (his: no Drowned has it)
    sfx_.play(event, h);
    breath_.t = 0.8f;
}

// A round, a blast or a boot going into one of them: at the wound, on the frame of the blood.
void Game::impact(Vector3 at, const char* event) { sfx_.play_at(event, at); }

// A round that met no one: plaster, brick, the floor or the water, where it struck.
void Game::missed(Vector3 from, Vector3 dir, float range) {
    const float t = wall_hit(from, dir, range);
    if (t >= range - 0.01f) return;   // gone out into the night
    const Vector3 at = Vector3Add(from, Vector3Scale(dir, t));
    snd::How h;
    h.delay = t / 343.0f;
    const bool masonry = spec_.rain || spec_.floor < 0;
    sfx_.play_at(at.y < 0.05f ? "miss_floor" : masonry ? "miss_brick" : "miss_wall", at, 1.0f, h);
}

// What the fight drops: brass and hulls at every bounce, an empty magazine, a piece of someone.
void Game::landings() {
    for (Effects::Landing l; fx_.landed(l);) {
        const bool wet = sfx_.floor() == snd::Floor::Water;
        if (wet && l.bounce > 0) continue;   // it went under the first time
        const float k = std::clamp(l.speed / 4.5f, 0.12f, 1.0f);
        switch (l.what) {
            case Effects::Landing::Magazine: sfx_.play_at("mag_drop", l.at); break;
            case Effects::Landing::Brass: sfx_.play_at("brass", l.at, k); break;
            case Effects::Landing::Hull: sfx_.play_at("hull", l.at, k); break;
            case Effects::Landing::Piece: sfx_.play_at("gib_land", l.at, std::min(1.0f, k * 1.4f)); break;
        }
    }
}

void Game::stair_step() {
    snd::How h;
    h.floor = int(snd::Floor::Wood);
    h.volume = 0.8f;
    sfx_.play("step_walk", h);
}

// Every frame, after everyone's been posed.
void Game::foley(float dt) {
    if (dt <= 0) return;
    // ── His feet ──
    const bool dead = pmode_ == PMode::Dead;
    since_step_ += dt;
    for (int k = 0; k < 2; ++k) {
        const Vector3 a = hero_.joint(k ? J_ANK_R : J_ANK_L);
        if (!feet_[k].update(a.x, a.y, a.z, dt) || dead) continue;
        if (since_step_ < TOGETHER) continue;
        since_step_ = 0;
        const bool landing = pmode_ == PMode::Dodge, run = player_.speed > 2.6f || landing;
        const float ease = run ? 1.0f : std::clamp(0.35f + (player_.speed - SNEAK_SPEED) / (WALK_SPEED - SNEAK_SPEED) * 0.65f, 0.35f, 1.0f);   // a sneak is placed, not dropped
        sfx_.play(run ? "step_run" : "step_walk", ease);
        if (spec_.film >= 0 || spec_.rain) sfx_.play("step_film", run ? 1.4f : ease);
    }
    if (his_fall_.update(hero_.joint(J_CHEST).y, dead)) sfx_.play("player_fall");
    // ── His breath ──
    const float hurt = hero_.limp;
    const snd::Breath::Now br = dead ? snd::Breath::None
                                     : breath_.update(dt, player_.speed, RUN_SPEED, hurt, pmode_ != PMode::Normal);
    if (br != snd::Breath::None) {
        snd::How h;
        h.throat = 1000;
        h.volume = 0.25f + 0.95f * breath_.level(hurt);
        const bool in = br == snd::Breath::In;
        sfx_.play(hurt > 0.7f ? (in ? "breath_hurt_in" : "breath_hurt_out") : (in ? "breath_in" : "breath_out"), h);
    }
    // ── The gun in his hands ──
    if (pmode_ == PMode::Aim && !was_aiming_) sfx_.play("gun_up");
    was_aiming_ = pmode_ == PMode::Aim;
    // A pad's trigger: the slack comes out of it before it breaks; and on the way back it clicks. (A
    // mouse has only the click back.)
    const bool ready = was_aiming_ && !guns_[gun_].is_reloading() && guns_[gun_].cooldown <= 0;
    if (in_.trigger > 0.18f && !slack_out_ && ready) { slack_out_ = true; sfx_.play("trigger_slack"); }
    if (in_.trigger < 0.08f) slack_out_ = false;
    since_shot_ = trigger_down_ ? since_shot_ + dt : 0;
    if (trigger_down_ && !in_.held(ACT_FIRE) && since_shot_ > 0.13f) { trigger_down_ = false; sfx_.play("trigger_reset"); }   // (not while the shot still covers it)
    // ── The Drowned ──
    for (size_t i = 0; i < enemies_.size(); ++i) {
        Enemy& e = enemies_[i];
        if (!e.active || e.lying) { for (auto& f : e.feet) f.forget(); continue; }
        const int owner = int(i) + 1;
        e.throat.tick(dt);
        const bool between = !sight_clear(e.a.x, e.a.z, player_.x, player_.z);
        e.muffle += ((between ? THROUGH_A_WALL : 0.0f) - e.muffle) * smoothing(7.0f, dt);
        const Vector3 head = e.body.head_point(), chest = e.body.joint(J_CHEST);
        sfx_.move(owner, head, e.muffle);
        const bool down = e.brain.dead() || e.brain.state == EState::Floored;
        if (!e.crawling && e.rise < 0 && e.fall.update(chest.y, down)) sfx_.play_at("body_fall", {chest.x, 0.1f, chest.z}, 1.0f, whose(0, e.muffle, e.variant));
        if (down || e.rise >= 0) { for (auto& f : e.feet) f.forget(); continue; }
        if (e.crawling) {   // each arm reaches out, slaps down and hauls the rest of it along
            const V2 f = forward_from_yaw(e.a.yaw);
            for (int k = 0; k < 2; ++k) {
                const Vector3 w = e.body.joint(k ? J_WRI_R : J_WRI_L);
                if (e.reach_out[k].update((w.x - e.a.x) * f.x + (w.z - e.a.z) * f.z) && e.a.speed > 0.05f)
                    sfx_.play_at("drowned_crawl", w, 1.0f, whose(0, e.muffle, e.variant));
            }
            continue;
        }
        e.since_step += dt;
        for (int k = 0; k < 2; ++k) {
            const Vector3 a = e.body.joint(k ? J_ANK_R : J_ANK_L);
            if (!e.feet[k].update(a.x, a.y, a.z, dt) || e.a.speed < 0.05f || e.since_step < TOGETHER * 2) continue;
            e.since_step = 0;
            const snd::How h = whose(0, e.muffle, e.variant);
            sfx_.play_at("drowned_step", a, 0.75f + 0.25f * std::min(1.0f, e.a.speed), h);
            if (frand() < 0.7f) sfx_.play_at("drowned_move", chest, 1.0f, h);   // what lives in it shifts with every step
        }
    }
}

}  // namespace dw
