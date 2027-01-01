// damned_waters/engine/src/game_combat.cpp
// Purpose: the fight, wherever it happens in the house.
//  * The survivor's verbs, read as actions (input.hpp): move (analog, with a little weight), aim
//    (locks on; the right stick or the mouse moves the aim over the body: head, arms, legs; a flick
//    or the wheel switches target), fire, reload, switch guns, dodge, quick turn, and the kick:
//    a counter in the last moment of a lunge, or a Drowned staggered or overbalanced kicked down.
//    A dodge in the last moment of a lunge is perfect: it overbalances, the next shot does double.
//  * The Drowned: senses, the brain's events, the lunge, crawling on after losing a leg.
//  * What a shot does: wounds that stay, limbs that come off, heads that burst, blood on the floor.
//  * Through the house: they see him only with nothing in between, follow him by the doorways,
//    beat on a shut door and shove it open (game_house.cpp has the doors and the routes).
// The rules themselves (damage, magazines, when a limb comes off, the brain) are pure and
// unit-tested in combat.hpp and core.hpp; this file is the referee that applies them to the bodies
// in the room and makes the noise.
#include <algorithm>
#include <array>
#include <cmath>

#include "cast_guns.hpp"
#include "dw/death.hpp"
#include "game.hpp"

namespace dw {
namespace {
using namespace verbs;
constexpr float SIGHT = 9.0f;                              // how far a Drowned sees (m)
constexpr float VIEW_HALF = 60.0f * kPi / 180.0f;          // ... and how wide (half angle)
constexpr float STRIKE_HALF = 55.0f * kPi / 180.0f;        // a lunge only lands in front of it
constexpr float PLAYER_R = 0.28f, ENEMY_R = 0.32f;         // bodies on the floor plane (m)
constexpr float LOCK_HALF = 15.0f * kPi / 180.0f;          // auto-aim holds while the gun faces this close to the target

float ease_out(float t) { return 1.0f - (1.0f - t) * (1.0f - t); }
Vector3 flat_forward(float yaw) { const V2 f = forward_from_yaw(yaw); return {f.x, 0, f.z}; }
P3 p3(Vector3 v) { return {v.x, v.y, v.z}; }

// What the body shows for what the mind is doing.
Pose pose_for(const Enemy& e) {
    const EnemyBrain& b = e.brain;
    if (b.state == EState::Dead) return Pose::Dead;
    if (e.thrown >= 0 && b.state == EState::Stagger) return Pose::Grapple;
    if (e.crawling) {
        if (b.state == EState::Attack) return b.t >= b.windup ? Pose::CrawlStrike : Pose::CrawlWindup;
        return Pose::Crawl;
    }
    switch (b.state) {
        case EState::Pursuit:
        case EState::Retreat: return Pose::Shamble;
        case EState::Idle: return e.a.speed > 0.05f ? Pose::Shamble : Pose::Idle;   // shuffling about on its own
        case EState::Attack: return Pose::Grapple;      // (dw/grab.hpp, dw/holds.hpp: the lunge, the dive, the reach, the swing)
        case EState::Recovery: return b.t < (e.takes_hold || e.breed == 0 ? 0.25f : 0.45f) ? Pose::Grapple : Pose::Idle;      // (its hands closed on nothing)
        case EState::Stagger: return e.stumble > 0 ? Pose::Strike : Pose::Stagger;   // overbalanced: carried on by its lunge
        case EState::Floored: return Pose::Floored;
        default: return Pose::Idle;
    }
}

// How much a lunge takes out of him: less from a crawler; a Drowned with no hands and no jaw left
// can only shove.
constexpr int AT_ONCE = 2;                                 // how many of them lunge at him at a time: the rest wait their turn
float strike_damage(const Enemy& e) {
    if (e.damage.hands() == 0 && e.damage.off[R_JAW]) return 5.0f;
    return e.bite;
}
}  // namespace

// ── Setting up ──────────────────────────────────────────────────────────────────

// A new game: the M92FS and two magazines' worth, at the start of the first room; nothing taken,
// nothing read, every door shut.
void Game::reset_fight() {
    if (pmode_ == PMode::Dead) {   // a retry: the survivor gets up clean
        hero_.unload();
        hero_ = Character::make(Kind::Survivor);
    }
    fx_.clear();
    pool_corpses();   // (the dead in the streets still lie in theirs)
    health_ = 100;
    inv_ = {};
    inv_.add(I_HANDGUN, 1);
    inv_.add(I_HANDGUN_AMMO, 30);   // (the 870 lies in the parlour, to be found)
    guns_[0] = {Weapon::Pistol, weapon_spec(Weapon::Pistol).mag};
    guns_[1] = {Weapon::Shotgun, weapon_spec(Weapon::Shotgun).mag};   // 6 in the tube, 1 in the chamber
    gun_ = 0;
    stowed_ = load_next_ = false;
    hero_.set_weapon(0);
    hero_.limp = 0;
    reset_world();
    shut_doors();
    beat_ = {};
    peek_ = -1;
    wake_t_ = -1;
    checkpoint_.set = false;
    room_ = room_index(start_room_);
    const RoomSpec& first = rooms_[size_t(room_)];
    const Spawn& sp = first.spawns.count("start") ? first.spawns.at("start") : first.spawns.begin()->second;
    player_ = {sp.pos.x, sp.pos.z, sp.yaw};
    set_pmode(PMode::Normal);
    invuln_ = dodge_cd_ = aim_pitch_ = aim_snap_ = dead_t_ = step_accum_ = 0;
    death_sel_ = 0;
    grab_.end(), grab_foe_ = -1, grab_rest_ = 0;
    focus_t_ = slowmo_t_ = 0;
    time_scale_ = 1;
    dodge_dir_ = knock_ = {};
    mover_ = {};
    creeping_ = false;
    aim_look_ = {};
    flick_ = {};
    aim_target_ = kick_target_ = -1;
    pump_t_ = slide_t_ = -1;
    hero_.pump = hero_.slide = 0;
    hero_.reloading = {};
    slide_locked_ = false;
    shell_from_grip_ = true;
    frame_ = {};
    build_storey(first.floor);
    enter_room(room_);
}

// ── Small helpers ──────────────────────────────────────────────────────────────

bool Game::aim_held() const { return in_.held(ACT_AIM); }
bool Game::fire_pressed() const { return in_.hit(ACT_FIRE); }

Vector3 Game::ear_right() const {
    Vector3 f = Vector3Subtract(cam_.target, cam_.position);
    f.y = 0;
    f = Vector3Normalize(f);
    return {-f.z, 0, f.x};
}

// A sound carries its full radius through open air and doorways, half of it through a wall or a
// shut door. The ones still under the water hear too (a shot near them brings them up).
void Game::noise(float x, float z, float radius) {
    for (auto& e : enemies_) {
        if (!e.active && !e.submerged) continue;
        const float d = std::hypot(e.a.x - x, e.a.z - z);
        if (d <= radius && (d <= radius * 0.5f || sight_clear(x, z, e.a.x, e.a.z))) e.heard = true;
    }
}

// How far a shot flies before it meets the floor, the ceiling, a wall or a shut door (through an
// open doorway it flies on into the next room).
float Game::wall_hit(Vector3 o, Vector3 d, float range) const {
    float t = range;
    if (d.y > 1e-6f) t = std::min(t, (spec_.height - o.y) / d.y);
    else if (d.y < -1e-6f) t = std::min(t, (0.0f - o.y) / d.y);
    const float bx = o.x + d.x * t, bz = o.z + d.z * t;
    const float f = std::min(house::first_cross(sight_, o.x, o.z, bx, bz), house::first_cross(shut_, o.x, o.z, bx, bz));
    if (f < 1.0f) t *= f;
    return std::max(t, 0.0f);
}

// ── The survivor ───────────────────────────────────────────────────────────────

void Game::update_player(float dt) {
    for (int k = 0; k < 2; ++k) {   // the 870 takes its shells one at a time, out of the case
        const bool was_empty = guns_[k].mag == 0;
        for (int in = guns_[k].tick(dt); in > 0; --in) load_shell(was_empty && guns_[k].mag == 1);
    }
    reload_hands();
    invuln_ = std::max(0.0f, invuln_ - dt);
    dodge_cd_ = std::max(0.0f, dodge_cd_ - dt);
    focus_t_ = std::max(0.0f, focus_t_ - dt);
    pmode_t_ += dt;
    Actor& p = player_;
    p.speed = 0;
    // How hurt he is shows only in how he moves: the limp eases in, there's no health bar.
    const Condition cond = condition(health_);
    hero_.limp += (limp_of(cond) - hero_.limp) * smoothing(3.0f, dt);
    if (IsKeyPressed(KEY_T)) { settings_.tank = !settings_.tank; save_settings(); }   // classic tank controls (keyboard)
    const Vector2 in = in_.move;
    // How hard he's pushed (sneak, walk, run; controls.hpp) and the stick back + the right face
    // button, read every frame whatever he's doing so a toggled run or the turn's grace never goes stale.
    gait_ = gaits_.update(settings_.tank && !in_.move_keys ? std::fabs(in.y) : std::min(1.0f, Vector2Length(in)), in_.move_keys,
                          settings_.run, in_.hit(ACT_RUN) && !in_.move_keys, in_.held(ACT_RUN), in_.held(ACT_RUN_HOLD));
    const Vector3 cam_f = Vector3Subtract(cam_.target, cam_.position);
    frame_fwd_ = frame_.update(dt, in, gait_ != Gait::Still, {cam_f.x, cam_f.z});   // (a cut doesn't turn a held stick round)
    const V2 ahead = forward_from_yaw(p.yaw);
    const bool chord_on = settings_.back_turn && back_turn_shares_dodge(settings_.scheme) && pmode_ == PMode::Normal;
    const int chord = back_turn_.update(dt, settings_.tank ? in : stick_in_his_frame(in, frame_fwd_, {ahead.x, ahead.z}),
                                        chord_on && in_.hit(ACT_BACK_TURN), chord_on);
    work_actions(dt);
    if (pmode_ != PMode::Aim) aim_pitch_ -= aim_pitch_ * smoothing(10.0f, dt);
    if (in_.pad && in_.hit(ACT_SNEAK)) creeping_ = !creeping_;
    if (gait_ == Gait::Run) creeping_ = false;
    if (creeping_ && gait_ == Gait::Walk) gait_ = Gait::Sneak;
    hero_.stepping = {};
    if (pmode_ != PMode::Normal && pmode_ != PMode::Aim) {   // verbs stop the walk (aiming doesn't: aim())
        float yaw = p.yaw;
        mover_.step(dt, {}, yaw);
    }
    grab_rest_ = std::max(0.0f, grab_rest_ - dt);
    switch (pmode_) {
        case PMode::Grabbed: update_grabbed(dt); return;
        case PMode::Dead:
            dead_t_ += dt;
            p.pose = Pose::Dead;
            if (death::choosing(dead_t_)) {   // try again, or quit
                if (in_.nav_y || in_.nav_x) { death_sel_ ^= 1; sfx_.play("ui_move"); }
                if (in_.hit(ACT_CONFIRM)) {
                    sfx_.play("ui_confirm");
                    if (death_sel_ == 0) retry();   // back on the threshold of the room he last walked into
                    else quit_ = true;
                }
            }
            return;
        case PMode::QuickTurn: {   // 180 degrees in 0.3 s
            const float k = std::min(1.0f, pmode_t_ / QUICK_TURN_TIME);
            p.yaw = qt_from_ + kPi * ease_out(k);
            p.pose = Pose::Idle;
            if (k >= 1.0f) set_pmode(PMode::Normal);
            return;
        }
        case PMode::Dodge: {   // a push, then slowing as he lands (dw/moves.hpp)
            const float go = moves::dodge_travel(pmode_t_) - moves::dodge_travel(pmode_t_ - dt);
            p.x += dodge_dir_.x * go;
            p.z += dodge_dir_.z * go;
            collide(p.x, p.z, PLAYER_R);
            p.pose = Pose::Dodge;
            if (pmode_t_ >= DODGE_TIME) {
                mover_.stop();
                if (aim_held()) enter_aim();
                else set_pmode(PMode::Normal);
            }
            return;
        }
        case PMode::Kick: {
            p.pose = Pose::Kick;
            const V2 f = forward_from_yaw(p.yaw);              // the step he comes down on
            const float go = moves::kick_travel(pmode_t_) - moves::kick_travel(pmode_t_ - dt);
            p.x += f.x * go, p.z += f.z * go;
            collide(p.x, p.z, PLAYER_R);
            if (!kick_done_ && pmode_t_ >= KICK_AT) {
                kick_done_ = true;
                if (kick_target_ >= 0 && kick_target_ < int(enemies_.size())) {
                    Enemy& e = enemies_[size_t(kick_target_)];
                    const float dx = e.a.x - p.x, dz = e.a.z - p.z, d = std::max(std::hypot(dx, dz), 1e-3f);
                    if (!e.brain.dead() && d <= KICK_RANGE * 1.25f) {   // it may have stumbled back a little
                        ++stats_.kicks;
                        sfx_.play_at("kick_hit", e.body.joint(J_CHEST), kick_counter_ ? 1.25f : 1.0f);
                        say(e, snd::Cue::Hurt);
                        fx_.blood_spray(e.body.joint(J_CHEST), flat_forward(p.yaw), 4, 1.2f);
                        const float shove = kick_counter_ ? 5.5f : 4.0f;   // a counter throws it back
                        e.push_x = dx / d * shove;
                        e.push_z = dz / d * shove;
                        input_.rumble(0.9f, 0.4f, 0.15f);
                        if (e.brain.take_hit(KICK_DAMAGE, 2, !breed(e.breed).tough) == EHit::Died) kill_enemy(e);
                    }
                }
            }
            if (pmode_t_ >= KICK_TIME) set_pmode(PMode::Normal);
            return;
        }
        case PMode::Hurt: {   // knocked back, sliding to a stop
            p.x += knock_.x * dt;
            p.z += knock_.z * dt;
            const float v = Vector3Length(knock_);
            if (v > 1e-4f) knock_ = Vector3Scale(knock_, std::max(0.0f, v - 8.0f * dt) / v);
            collide(p.x, p.z, PLAYER_R);
            p.pose = Pose::Hurt;
            if (pmode_t_ >= HURT_TIME) set_pmode(PMode::Normal);
            return;
        }
        case PMode::Aim:
            aim(dt);
            return;
        case PMode::Normal:
            break;
    }
    if (chord == BackTurnChord::DODGE && dodge_cd_ <= 0) { start_dodge(in_.move); return; }   // the button alone, after its grace
    if (common_actions()) return;
    if (aim_held()) { enter_aim(); return; }
    const bool run_tap = IsKeyPressed(KEY_LEFT_SHIFT) || IsKeyPressed(KEY_RIGHT_SHIFT);
    // The layout's quick turn, stick back + the right face button (an option), or back + run on
    // tank controls with the keys (RE3).
    if (chord == BackTurnChord::TURN || in_.hit(ACT_QUICK_TURN) || (settings_.tank && in.y < -0.5f && run_tap)) {
        qt_from_ = p.yaw;
        set_pmode(PMode::QuickTurn);
        return;
    }
    if (in_.hit(ACT_KICK) && try_kick()) return;
    if (in_.hit(ACT_INTERACT) && interact()) { mover_.stop(); return; }   // nothing to kick: whatever he's facing
    if (guns_[gun_].is_reloading()) {   // he walks on, slower, his hands going through it; a run stops the 870's shells, and waits for the magazine
        if (gait_ == Gait::Run && guns_[gun_].spec().single_load) guns_[gun_].stop_loading();
        else {
            if (gait_ == Gait::Run) gait_ = Gait::Walk;
            move_player(dt, in, limp_speed(cond) * 0.72f);
            const V2 f = forward_from_yaw(p.yaw);
            hero_.stepping = {-f.z * mover_.v.x + f.x * mover_.v.z, f.x * mover_.v.x + f.z * mover_.v.z};
            p.pose = Pose::Reload;
            return;
        }
    }
    move_player(dt, in, limp_speed(cond));
}

// Walking and running. How hard he's pushed picks the gait (update_player: a light touch sneaks, half walks, all the way runs, or
// the run option's button); how he gets there is his weight's business (dw/handling.hpp): he answers at once, gathers speed,
// bends round corners at a run, plants a foot to turn about.
void Game::move_player(float dt, Vector2 in, float speed_scale) {
    Actor& p = player_;
    handling::Ask ask{forward_from_yaw(p.yaw), 0};
    if (settings_.tank) {   // classic: left/right turn him, forward/back move him (backing up is slower)
        p.yaw -= in.x * 2.6f * dt;
        const V2 f = forward_from_yaw(p.yaw);
        const float speed = gait_speed(gait_) * speed_scale, back = -0.6f * std::min(speed, WALK_SPEED * speed_scale);
        const float want = in.y > 0.02f ? speed : in.y < -0.02f ? back : 0.0f, now = mover_.v.x * f.x + mover_.v.z * f.z;
        const float to = now + std::clamp(want - now, -handling::BRAKE * dt, (want < 0 ? handling::BRAKE : handling::PUSH) * dt);
        const V2 was = mover_.v;
        mover_.v = {f.x * to, f.z * to};
        mover_.show(dt, was, p.yaw + in.x * 2.6f * dt, p.yaw, false);
    } else {
        if (gait_ != Gait::Still) {   // by the camera he set off on while the stick stays pushed (update_player)
            const Vector2 w = stick_world(in, frame_fwd_);
            const float wl = std::hypot(w.x, w.y);
            if (wl > 1e-5f) ask = {{w.x / wl, w.y / wl}, gait_speed(gait_) * speed_scale};
        }
        mover_.step(dt, ask, p.yaw);
    }
    walk_him(dt);
    p.pose = p.speed > 2.6f ? Pose::Run : p.speed > 0.1f ? Pose::Walk : Pose::Idle;
}

// Moves him as far as his weight carries him and the walls let him, and makes his footsteps heard.
void Game::walk_him(float dt) {
    Actor& p = player_;
    const float ox = p.x, oz = p.z, meant = mover_.speed() * dt;
    p.x += mover_.v.x * dt;
    p.z += mover_.v.z * dt;
    collide(p.x, p.z, PLAYER_R);
    const float moved = std::hypot(p.x - ox, p.z - oz);
    if (dt > 0 && moved < meant * 0.5f) mover_.v = {mover_.v.x * 0.5f, mover_.v.z * 0.5f};   // ran into a wall: lose the momentum
    p.speed = dt > 0 ? moved / dt : 0.0f;
    // Footsteps, as the Drowned hear them: one a stride (a sneak only at arm's length; a run across
    // the hall). What the player hears is on the feet themselves (foley, game_sound.cpp).
    const Footfall ff = footfall(gait_);
    step_accum_ += moved;
    if (p.speed > 0.1f && step_accum_ >= ff.stride) {
        step_accum_ = 0;
        noise(p.x, p.z, ff.radius);
    }
}

// Dodge, reload and the weapon buttons work walking or aiming. True if a dodge took over.
bool Game::common_actions() {
    // Where stick back + the right face button turns him (an option), update_player's chord settles
    // what that button's press means, so it doesn't dodge here at once.
    const bool chord_press = pmode_ == PMode::Normal && settings_.back_turn && back_turn_shares_dodge(settings_.scheme) && in_.hit(ACT_BACK_TURN);
    if (in_.hit(ACT_DODGE) && !chord_press && dodge_cd_ <= 0) {
        start_dodge(in_.move);
        return true;
    }
    if (in_.hit(ACT_RELOAD) || (load_next_ && !hero_.changing())) reload();
    if (in_.hit(ACT_WEAPON_NEXT)) switch_gun(stowed_ ? gun_ : 1 - gun_);
    for (const auto& [act, g] : {std::pair{ACT_WEAPON_1, 0}, std::pair{ACT_WEAPON_2, 1}})
        if (in_.hit(act)) g == gun_ && !stowed_ ? put_away() : switch_gun(g);     // (the one he's holding: away with it)
    return false;
}

void Game::start_dodge(Vector2 in) {
    const Vector3 f = flat_forward(player_.yaw), right{-f.z, 0, f.x};
    Vector3 d{};
    if (settings_.tank || (pmode_ == PMode::Aim && !in_.pad)) {   // relative to him: sideways, or forward past it
        d = Vector3Add(Vector3Scale(right, in.x), Vector3Scale(f, std::max(in.y, 0.0f)));
    } else {                               // relative to the camera, like walking (and aiming with a pad)
        const Vector2 w = stick_world(in, frame_fwd_);
        d = {w.x, 0, w.y};
    }
    if (Vector3LengthSqr(d) < 0.04f) d = Vector3Negate(f);   // no direction: hop back
    dodge_dir_ = Vector3Normalize(d);
    dodge_cd_ = DODGE_TIME + DODGE_COOLDOWN;
    hero_.way = {Vector3DotProduct(dodge_dir_, right), Vector3DotProduct(dodge_dir_, f)};
    set_pmode(PMode::Dodge);
    ++stats_.dodges;
    sfx_.play("dodge");
}

// Cross (or E) does what's in front of him. A Drowned in the last moment of its lunge: a counter,
// it's thrown back and floored. One staggered or overbalanced: kicked down. One still winding up:
// the kick whiffs and he eats the bite (that's the risk). Nothing there: nothing happens.
bool Game::try_kick() {
    const V2 f = forward_from_yaw(player_.yaw);
    int best = -1, best_rank = 0;
    float best_d = 1e9f;
    for (size_t i = 0; i < enemies_.size(); ++i) {
        const Enemy& e = enemies_[i];
        if (!e.active || e.brain.dead() || e.rise >= 0) continue;
        const float dx = e.a.x - player_.x, dz = e.a.z - player_.z, d = std::hypot(dx, dz);
        if (d > KICK_RANGE || (d > 1e-3f && (dx * f.x + dz * f.z) / d < std::cos(70.0f * kPi / 180.0f))) continue;
        const int rank = counterable(e.brain) ? 3 : e.brain.kickable() ? 2 : e.brain.state == EState::Attack ? 1 : 0;
        if (rank > best_rank || (rank == best_rank && rank > 0 && d < best_d)) { best = int(i); best_rank = rank; best_d = d; }
    }
    if (best < 0) return false;
    Enemy& e = enemies_[size_t(best)];
    kick_counter_ = best_rank == 3;
    if (kick_counter_) {   // cut its lunge short: it's the one staggering now
        e.brain.go(EState::Stagger);
        e.brain.immune = 0;
        ++stats_.counters;
        sfx_.play("perfect_dodge", 0.9f);
        input_.rumble(0.3f, 0.9f, 0.1f);
    }
    kick_target_ = best_rank >= 2 ? best : -1;   // a whiff hits nothing
    kick_done_ = false;
    player_.yaw = yaw_towards(player_.x, player_.z, e.a.x, e.a.z);
    set_pmode(PMode::Kick);
    player_.pose = Pose::Kick;
    sfx_.play("kick");   // the leg going; what it meets is heard when it meets it
    return true;
}

// A dodge in the last moment of its lunge: it bites the air and stumbles on past, wide open,
// and his next shot does double. (Slow motion too, if the option is on.)
void Game::perfect_dodge_on(Enemy& e) {
    e.brain.overbalance(OVERBALANCE_TIME);
    e.stumble = 0.45f;
    const V2 f = forward_from_yaw(e.a.yaw);
    e.push_x += f.x * 1.8f;
    e.push_z += f.z * 1.8f;
    focus_t_ = FOCUS_TIME;
    ++stats_.perfect_dodges;
    sfx_.play("perfect_dodge");
    input_.rumble(0.2f, 0.8f, 0.12f);
    if (settings_.slowmo) slowmo_t_ = 0.6f;
}

int Game::kickable() const {
    const V2 f = forward_from_yaw(player_.yaw);
    for (size_t i = 0; i < enemies_.size(); ++i) {
        const Enemy& e = enemies_[i];
        if (!e.active || !e.brain.kickable()) continue;
        const float dx = e.a.x - player_.x, dz = e.a.z - player_.z, d = std::hypot(dx, dz);
        if (d <= KICK_RANGE && (d < 1e-3f || (dx * f.x + dz * f.z) / d > std::cos(60.0f * kPi / 180.0f))) return int(i);
    }
    return -1;
}

void Game::hurt_player(float dmg, float from_x, float from_z) {
    if (pmode_ == PMode::Dead || pmode_ == PMode::Grabbed) return;       // (one thing at a time: what has hold of him does its own harm)
    if (pmode_ == PMode::Dodge && pmode_t_ <= DODGE_IFRAMES) return;   // dodged it
    if (invuln_ > 0) return;
    health_ = std::max(0.0f, health_ - dmg);
    stats_.damage_taken += dmg;
    sfx_.play_at("drowned_bite", hero_.joint(J_NECK));
    Vector3 away{player_.x - from_x, 0, player_.z - from_z};
    away = Vector3LengthSqr(away) > 1e-8f ? Vector3Normalize(away) : Vector3Negate(flat_forward(player_.yaw));
    fx_.blood_spray(Vector3Lerp(hero_.joint(J_NECK), hero_.joint(J_SHO_L), 0.5f), away, 8, 1.4f);   // the bite
    if (health_ <= 0) {
        ++stats_.deaths;
        set_pmode(PMode::Dead);
        his_voice("player_death");
        dead_t_ = 0;
        return;
    }
    his_voice("player_hurt");
    set_pmode(PMode::Hurt);
    invuln_ = HURT_INVULN;
    knock_ = Vector3Scale(away, 2.5f);
}

// ── Aiming and shooting ─────────────────────────────────────────────────────────

void Game::enter_aim() {
    set_pmode(PMode::Aim);
    if (stowed_) switch_gun(gun_);
    std::array<AimCandidate, MAX_ENEMIES> c{};
    const int n = int(std::min(enemies_.size(), size_t(MAX_ENEMIES)));
    for (int i = 0; i < n; ++i) {
        const Enemy& e = enemies_[size_t(i)];
        c[size_t(i)] = {e.a.x, e.a.z, e.active && !e.brain.dead() && e.rise < 0 && sight_clear(player_.x, player_.z, e.a.x, e.a.z)};
    }
    aim_target_ = pick_target(player_.x, player_.z, player_.yaw, c.data(), n);
    if (aim_gas_ = bottle_worth_it(); aim_gas_ >= 0) aim_target_ = -1;
    aim_snap_ = 0.2f;
    aim_look_ = {};   // every lock starts on the chest
    flick_ = {};
}

// A flick of the right stick (or the mouse wheel): the next Drowned that way across the screen.
void Game::switch_target(int dir) {
    if (aim_gas_ >= 0) { aim_gas_ = -1; gas_wait_ = 3; enter_aim(); return; }   // (not the bottle, then)
    if (aim_target_ < 0) { enter_aim(); return; }
    const Vector3 right = ear_right();
    const Enemy& cur = enemies_[size_t(aim_target_)];
    const float cx = cur.a.x * right.x + cur.a.z * right.z;
    int best = -1;
    float best_dx = 1e9f;
    for (size_t i = 0; i < enemies_.size(); ++i) {
        const Enemy& e = enemies_[i];
        if (int(i) == aim_target_ || !e.active || e.brain.dead() || e.rise >= 0) continue;
        if (!sight_clear(player_.x, player_.z, e.a.x, e.a.z)) continue;
        if (std::hypot(e.a.x - player_.x, e.a.z - player_.z) > AIM_RANGE) continue;
        const float dx = (e.a.x * right.x + e.a.z * right.z - cx) * float(dir);
        if (dx > 0.05f && dx < best_dx) { best_dx = dx; best = int(i); }
    }
    if (best < 0) return;
    aim_target_ = best;
    aim_snap_ = 0.2f;
    sfx_.play("aim_tick");   // a small click as it moves over
}

// Where the gun points on the target: the right stick (or the mouse, or W/S) is a cursor over its
// body (controls.hpp: body_aim). Centred: the chest. Up: the head. Sideways: the forearm of the
// arm on that side of the screen. Down: the shin of the leg on that side. A part already shot off
// passes the aim to what's left (the upper arm, the thigh, the other limb).
Vector3 Game::aim_point(const Enemy& e) const {
    const Character& b = e.body;
    const Vector3 torso = Vector3Lerp(b.joint(J_PELVIS), b.joint(J_CHEST), 0.6f);
    const BodyAim a = body_aim(aim_look_);
    if (a.at == AimAt::Torso || a.k <= 0) return torso;
    const Vector3 right = ear_right();
    // Of a pair of joints, the one on the wanted side of the screen: 0 = the body's left, 1 = its right.
    auto side = [&](int jl, int jr, bool want_left) {
        const bool l_on_left = Vector3DotProduct(b.joint(jl), right) < Vector3DotProduct(b.joint(jr), right);
        return want_left == l_on_left ? 0 : 1;
    };
    Vector3 to = torso;
    if (a.at == AimAt::Head) {
        to = b.severed(R_HEAD) ? b.joint(J_NECK) : b.head_point();
    } else if (a.at == AimAt::ArmLeft || a.at == AimAt::ArmRight) {
        int s = side(J_SHO_L, J_SHO_R, a.at == AimAt::ArmLeft);
        if (b.severed(s ? R_UARM_R : R_UARM_L)) s = 1 - s;
        const int sho = s ? J_SHO_R : J_SHO_L, elb = s ? J_ELB_R : J_ELB_L, wri = s ? J_WRI_R : J_WRI_L;
        if (b.severed(s ? R_UARM_R : R_UARM_L)) to = torso;                                     // no arms left
        else if (b.severed(s ? R_FARM_R : R_FARM_L)) to = Vector3Lerp(b.joint(sho), b.joint(elb), 0.6f);   // the upper arm
        else to = Vector3Lerp(b.joint(elb), b.joint(wri), 0.3f);                                // the forearm
    } else {
        int s = side(J_HIP_L, J_HIP_R, a.at == AimAt::LegLeft);
        if (b.severed(s ? R_THIGH_R : R_THIGH_L)) s = 1 - s;
        const int hip = s ? J_HIP_R : J_HIP_L, kne = s ? J_KNE_R : J_KNE_L, ank = s ? J_ANK_R : J_ANK_L;
        if (b.severed(s ? R_THIGH_R : R_THIGH_L)) to = torso;                                   // no legs left
        else if (b.severed(s ? R_SHIN_R : R_SHIN_L)) to = Vector3Lerp(b.joint(hip), b.joint(kne), 0.6f);   // the thigh
        else to = Vector3Lerp(b.joint(kne), b.joint(ank), 0.4f);                                // the shin, below the knee
    }
    return Vector3Lerp(torso, to, a.k);
}

// The way a shot flies. Locked on and facing the target, it goes to the aim point (the gun's
// few degrees of wobble in the pose don't matter, as in the classic games); otherwise straight
// along his facing at the aim pitch.
// The way he faces to put the GUN on it, not his chest: the gun sits right of his middle, so he
// turns a touch left of the target, more the closer it is (as a shooter does).
float Game::aim_yaw(Vector3 ap) const {
    const Actor& p = player_;
    const Vector3 mz = hero_.muzzle();
    const float right_x = std::cos(p.yaw), right_z = -std::sin(p.yaw);
    const float off = std::clamp((mz.x - p.x) * right_x + (mz.z - p.z) * right_z, -0.3f, 0.3f);
    const float dist = std::max(std::hypot(ap.x - p.x, ap.z - p.z), 0.4f);
    return yaw_towards(p.x, p.z, ap.x, ap.z) + std::asin(std::clamp(off / dist, -0.6f, 0.6f));
}

// Is the gun on the locked Drowned (he faces it, give or take LOCK_HALF)? Judged by where he faces,
// not by the barrel in his animated hands, which lags a frame or two behind and climbs with recoil.
bool Game::on_target() const {
    if (aim_gas_ >= 0) return std::fabs(wrap_pi(aim_yaw(bottle_mark(aim_gas_)) - player_.yaw)) < LOCK_HALF;
    if (aim_target_ < 0 || aim_target_ >= int(enemies_.size())) return false;
    const Enemy& t = enemies_[size_t(aim_target_)];
    return t.active && std::fabs(wrap_pi(aim_yaw(aim_point(t)) - player_.yaw)) < LOCK_HALF;
}

Vector3 Game::shot_dir() const {
    const Vector3 mz = hero_.muzzle();
    if (on_target()) {
        const Vector3 to = Vector3Subtract(aim_gas_ >= 0 ? bottle_mark(aim_gas_) : aim_point(enemies_[size_t(aim_target_)]), mz);
        if (Vector3LengthSqr(to) > 1e-4f) return Vector3Normalize(to);
    }
    const V2 f = forward_from_yaw(player_.yaw);
    return {f.x * std::cos(aim_pitch_), std::sin(aim_pitch_), f.z * std::cos(aim_pitch_)};
}

void Game::aim(float dt) {
    constexpr float NEXT = 0.28f;   // s after one goes down that the gun finds the next
    Actor& p = player_;
    if (!aim_held()) { set_pmode(PMode::Normal); return; }
    if (common_actions()) return;   // dodging out of the aim
    p.pose = guns_[gun_].is_reloading() ? Pose::Reload : Pose::Aim;
    // The target went down: after a beat, the next one (if any).
    if (aim_target_ >= 0) {
        const Enemy& t = enemies_[size_t(aim_target_)];
        if (t.brain.dead() && t.dead_t > NEXT) enter_aim();
    }
    // The aim cursor over the body. A stick glides to where it's held (let go: back to the chest);
    // the mouse drags it; W/S hold it on the head or the legs.
    if (in_.pad) {
        aim_look_ = approach(aim_look_, in_.look, 8.0f * dt);
        if (const int flick = flick_.update(in_.look, dt)) switch_target(flick);
    } else {
        aim_look_.x = std::clamp(aim_look_.x + in_.mouse.x * 0.006f, -1.0f, 1.0f);
        aim_look_.y = std::clamp(aim_look_.y - in_.mouse.y * 0.006f, -1.0f, 1.0f);
        if (settings_.tank && std::fabs(in_.move.y) > 0.1f) aim_look_ = {0, in_.move.y > 0 ? 1.0f : -1.0f};
        if (in_.wheel != 0) switch_target(in_.wheel < 0 ? 1 : -1);
    }
    // Nothing locked (none in sight when the gun came up, or the last one fell): the next that comes
    // into sight is taken, so a Drowned walking in from the side is aimed at without a flick.
    if (aim_gas_ >= 0 && bottles_[size_t(aim_gas_)].gone) aim_gas_ = -1;
    if (aim_gas_ < 0 && (aim_target_ < 0 || (enemies_[size_t(aim_target_)].brain.dead() && enemies_[size_t(aim_target_)].dead_t > NEXT))) {
        const int before = aim_target_;
        enter_aim();
        if (aim_target_ == before) aim_snap_ = 0;   // (the same: no new snap)
    }
    const Enemy* t = aim_target_ >= 0 ? &enemies_[size_t(aim_target_)] : nullptr;
    // The left stick walks him, any way, his eyes and the gun staying where they are; with nothing to lock on to, the right stick
    // (or the mouse) turns him. On tank controls the left one turns him, as it always did.
    float turn = 0;
    const bool marked = t || aim_gas_ >= 0;
    if (settings_.tank) turn = in_.pad || !marked ? in_.move.x : (std::fabs(in_.move.x) > 0.1f ? in_.move.x : 0.0f);
    else if (!marked) turn = in_.pad ? in_.look.x : std::clamp(in_.mouse.x * 0.09f, -3.0f, 3.0f);
    if (!settings_.tank) {
        handling::Ask ask;
        const Vector2 w = stick_world(in_.move, frame_fwd_);
        const float wl = std::hypot(w.x, w.y);
        if (gait_ != Gait::Still && wl > 1e-5f) ask = {{w.x / wl, w.y / wl}, (gait_ == Gait::Sneak ? SNEAK_SPEED : WALK_SPEED) * limp_speed(condition(health_))};
        mover_.step_aiming(dt, ask, p.yaw);
        if (gait_ == Gait::Run) gait_ = Gait::Walk;
        walk_him(dt);
        const V2 f = forward_from_yaw(p.yaw);
        hero_.stepping = {-f.z * mover_.v.x + f.x * mover_.v.z, f.x * mover_.v.x + f.z * mover_.v.z};
    }
    const Vector3 ap = aim_gas_ >= 0 ? bottle_mark(aim_gas_) : t ? aim_point(*t) : Vector3{}, mz = hero_.muzzle();
    if (marked && std::fabs(turn) < 0.2f) {   // turn onto it fast, then follow it round (the left stick or A/D takes over)
        const float want = aim_yaw(ap);
        const float off = std::fabs(wrap_pi(want - p.yaw));
        p.yaw = step_yaw(p.yaw, want, (off > LOCK_HALF * 0.5f ? 14.0f : 6.0f) * dt);
    } else {
        p.yaw -= turn * AIM_TURN * dt;
    }
    aim_snap_ -= dt;
    float pitch = aim_look_.y * 0.4f;
    if (marked) pitch = std::atan2(ap.y - mz.y, std::max(std::hypot(ap.x - mz.x, ap.z - mz.z), 0.3f));   // from the muzzle
    aim_pitch_ += (std::clamp(pitch, -0.8f, 0.55f) - aim_pitch_) * smoothing(12.0f, dt);
    // A trigger pulled while he's still turning onto it goes off the moment the gun is on it (half a
    // second at most), not into the wall beside it: an aimed shot at a Drowned he can see hits it.
    if (fire_pressed()) fire_wait_ = 0.5f;
    if (fire_wait_ > 0) {
        fire_wait_ -= dt;
        if (!marked || on_target() || fire_wait_ <= 0) { fire_wait_ = 0; fire(); }
    }
    if (in_.hit(ACT_KICK)) try_kick();   // a counter, or a kick at one that's down on its luck
}

void Game::fire() {
    Firearm& g = guns_[gun_];
    const WeaponSpec& s = g.spec();
    if ((g.is_reloading() && !g.spec().single_load) || g.cooldown > 0) return;
    if (g.mag <= 0) {   // empty: reload if there's anything to load, else the click
        if (g.is_reloading()) return;   // the first shell is on its way
        if (inv_.count_of(s.ammo) > 0) reload();
        else { sfx_.play(gun_ == 0 ? "pistol_dry" : "shotgun_dry"); g.cooldown = 0.3f; trigger_down_ = true; }
        return;
    }
    if (!g.fire()) return;
    ++stats_.shots;
    const bool shotgun = s.pellets > 1;
    if (shotgun) { pump_t_ = 0; pump_eject_ = true; }   // and then he pumps the next one in
    else slide_t_ = 0;           // the slide flies back, throws the brass, and runs home (or locks open: empty)
    const Vector3 mz = hero_.muzzle(), aim = shot_dir();
    const float focus = focus_t_ > 0 ? FOCUS_MULT : 1.0f;   // the shot after a perfect dodge
    focus_t_ = 0;
    sfx_.play(shotgun ? "shotgun_fire" : "pistol_fire");   // (the sear on this very frame, the bang a hammer's fall after)
    trigger_down_ = true;
    fx_.flash(mz, hero_.barrel_dir(), shotgun);
    hero_.recoil(shotgun ? 0.8f : 0.4f);   // the muzzle climbs about 20 degrees for the shotgun, 10 for the pistol
    noise(player_.x, player_.z, s.noise);

    // Every body in the room can be hit, the dead too: a corpse can still be shot apart.
    std::array<HitVolume, (MAX_ENEMIES + 1) * 12> vols;   // (filled as far as it's used)
    int nv = 0;
    for (size_t i = 0; i < enemies_.size(); ++i)
        if (enemies_[i].active) nv += enemies_[i].body.hit_volumes(int(i), vols.data() + nv, int(vols.size()) - nv);
    for (size_t k = 0; k < bottles_.size() && nv < int(vols.size()); ++k)   // (and the gas bottles: a hand wide of one is near enough)
        if (const Vector3 b = bottles_[k].at; !bottles_[k].gone) vols[size_t(nv++)] = {MAX_ENEMIES + int(k), R_BODY, {b.x, 0.15f, b.z}, {b.x, 1.15f, b.z}, 0.24f};
    // One blast is one hit reaction: pellets are added up per Drowned, then applied together.
    struct Tally { float dmg[R_COUNT]{}; float life = 0; int pellets = 0, head_pellets = 0, wounds = 0; bool crit = false; Vector3 at{}; };
    std::array<Tally, MAX_ENEMIES> tally{};
    int wide = 0;
    const Vector3 up{0, 1, 0}, side = Vector3Normalize(Vector3CrossProduct(aim, up));
    const float spread = s.spread_deg * DEG2RAD;
    const Vector3 ro = Vector3Subtract(mz, Vector3Scale(aim, 0.4f));   // from just behind the muzzle: a barrel pressed into a body still hits it
    for (int k = 0; k < s.pellets; ++k) {
        Vector3 d = aim;
        if (spread > 0) {
            d = Vector3RotateByAxisAngle(d, up, (frand() * 2 - 1) * spread);
            d = Vector3RotateByAxisAngle(d, side, (frand() * 2 - 1) * spread * 0.6f);
        }
        const RayHit h = first_hit(p3(ro), p3(d), wall_hit(ro, d, s.range + 0.4f), vols.data(), nv);
        if (h.owner < 0) {
            if (++wide <= 2) missed(ro, d, s.range + 0.4f);   // (a pattern's worth of plaster is two or three, not eight)
            continue;
        }
        if (h.owner >= MAX_ENEMIES) { blow_up(h.owner - MAX_ENEMIES); continue; }
        Enemy& e = enemies_[size_t(h.owner)];
        Tally& t = tally[size_t(h.owner)];
        Vector3 at = Vector3Add(ro, Vector3Scale(d, h.t)), n = Vector3Negate(d);
        int j = -1;
        // Where it really went in (the capsule is only a stand-in for the body): a wound that stays.
        // A handful per blast is plenty to read, and each one costs a search of the skin.
        if (t.wounds < 4 && e.body.surface_hit(h.region, ro, d, at, n, j)) {
            e.body.add_wound(j, at, n, shotgun ? 0.012f : 0.017f);
            ++t.wounds;
        }
        bool crit = false;
        const float dmg = g.damage_for(h.region == R_HEAD, frand(), Vector3Distance(mz, at), &crit) * focus;
        t.dmg[h.region] += dmg;
        t.life += dmg * BodyDamage::LIFE[h.region];
        t.crit = t.crit || crit;
        t.head_pellets += (h.region == R_HEAD || h.region == R_JAW) ? 1 : 0;
        if (t.pellets++ == 0 || h.region == R_HEAD) t.at = at;
        fx_.blood_spray(at, d, shotgun ? 3 : 7, 2.6f);   // out the back
        fx_.blood_spray(at, n, shotgun ? 2 : 4, 1.1f);   // and back at him
    }
    for (size_t i = 0; i < enemies_.size() && i < MAX_ENEMIES; ++i) {
        const Tally& t = tally[i];
        if (t.pellets == 0) continue;
        ++stats_.hits;
        Enemy& e = enemies_[i];
        const bool was_dead = e.brain.dead();
        const Breed& kind = breed(e.breed);
        const bool last = !was_dead && e.brain.hp <= t.life;   // (this does for it)
        impact(t.at, was_dead ? "hit_dead" : t.pellets >= 4 ? "hit_buck" : t.head_pellets > 0 ? "hit_head" : "hit_flesh");
        // What comes off. A crit bursts the head, and so does a face full of shot.
        const bool burst = (t.crit || (shotgun && t.head_pellets >= 4)) && (!kind.tough || was_dead || last);
        for (int r = 0; r < R_COUNT; ++r) {
            if (t.dmg[r] <= 0) continue;
            if (kind.tough && !was_dead && !last && (r == R_HEAD || r == R_JAW || e.breed == 3)) continue;   // (the Prince stays whole till the end)
            const int off = e.damage.hit(r, t.dmg[r] * limb_share(kind), burst && (r == R_HEAD || r == R_JAW));
            if (off >= 0) cut_off(e, off, aim);
        }
        if (was_dead) continue;   // a corpse only comes apart
        const float dx = e.a.x - player_.x, dz = e.a.z - player_.z, dl = std::max(std::hypot(dx, dz), 1e-3f);
        if (e.damage.head_gone()) {
            kill_enemy(e);
            e.push_x = dx / dl * 1.5f;
            e.push_z = dz / dl * 1.5f;
            continue;
        }
        const bool knock = s.knockdown_hits > 0 && t.pellets >= s.knockdown_hits && !kind.tough;
        if (kind.tough) e.brain.immune = std::max(e.brain.immune, 0.1f);   // (it doesn't so much as blink)
        const EHit hit = e.brain.take_hit(t.life, kind.tough ? 1 : s.stagger_power, knock);
        // Every round jolts it back; two or three in quick succession drive it back a step, reeling
        // (Impact, core.hpp): a pistol round 1 (at the head 1.4), each pellet 0.35.
        const float force = shotgun ? 0.35f * float(t.pellets) : (t.head_pellets > 0 ? 1.4f : 1.0f);
        const bool driven = hit != EHit::Died && hit != EHit::Floored && e.impact.hit(kind.tough ? force * 0.3f : force);
        float push = 0.9f;   // every hit: the round's shove
        if (hit == EHit::Died) { if (shotgun && dl < 4) stop_t_ = 0.05f; kill_enemy(e); push = shotgun ? 2.5f : 1.2f; }
        else if (hit == EHit::Floored) push = 3.0f;
        else if (driven) {
            e.brain.knock_back(1.0f);
            push = (shotgun ? 4.0f : 3.4f) * (kind.tough ? 0.5f : 1.0f);   // about a metre back
        } else if (hit == EHit::Staggered) push = 1.4f;
        say(e, snd::Cue::Hurt);
        int worst = R_BODY;                // where most of it went in: that part goes first
        for (int r = 0; r < R_COUNT; ++r) if (t.dmg[r] > t.dmg[worst]) worst = r;
        e.body.struck(worst, aim, (driven ? 1.7f : shotgun ? 1.5f : 1.0f) * (kind.tough ? 0.45f : 1.0f));
        e.push_x = dx / dl * push;
        e.push_z = dz / dl * push;
        if (!e.brain.dead() && !e.crawling && e.damage.lost_leg()) become_crawler(e);
    }
}

// A part of it comes away: the piece falls and rolls, the stump bleeds. A head bursts instead.
void Game::cut_off(Enemy& e, int region, Vector3 dir) {
    const Vector3 head = e.body.head_point();
    MeshData piece;
    Vector3 centre{};
    e.body.sever(region, piece, centre);
    if (region == R_HEAD) {   // full of canal water: it bursts like a dropped melon
        ++stats_.heads;
        fx_.blood_burst(head, 70);
        fx_.chips(head, 14);
        fx_.blood_spray(head, dir, 24, 3.2f);
        impact(head, "head_burst");
        return;
    }
    ++stats_.limbs;
    fx_.gib(piece, centre, Vector3Add(Vector3Scale(dir, 1.4f), {0, 0.6f, 0}));
    fx_.blood_spray(centre, dir, 16, 2.0f);
    impact(centre, "limb_off");
}

void Game::reload() {
    if (stowed_) switch_gun(gun_);
    load_next_ = hero_.changing();       // (once it's in his hands: common_actions)
    if (load_next_) return;
    Firearm& g = guns_[gun_];
    const WeaponSpec& s = g.spec();
    const bool was_reloading = g.is_reloading();
    const int taken = g.reload(inv_.count_of(s.ammo));
    if (s.single_load) {   // the 870's shells go in one at a time: see load_shell
        if (!was_reloading && g.is_reloading()) shell_from_grip_ = true;   // the first comes off the fore-end
        return;
    }
    if (taken <= 0) return;
    inv_.remove(s.ammo, taken);
    // The hands change the magazine (reload_hands); a slide locked open stays back until the support
    // thumb drops the slide stop, once the fresh magazine is home.
    slide_locked_ = slide_t_ >= 0 && hero_.slide > 0.5f;
    slide_t_ = -1;
}

// The 870: a shell pushed up into the tube, out of the case (it clicked home as the hand pushed it:
// reload_hands). Into an empty gun the hand racked it into the chamber too, and starts the next
// shell from the fore-end.
void Game::load_shell(bool first_into_empty) {
    inv_.remove(I_SHELLS, 1);
    shell_from_grip_ = first_into_empty;
}

// The hands through a reload, as the gun's timing has it (Character::reloading, reload.hpp's steps),
// and what happens on the way: the empty magazine falls and clatters on the floor, the fresh one
// clicks home, the slide runs forward; each shell clicks past the latch; an empty 870 is racked.
void Game::reload_hands() {
    const Firearm& g = guns_[gun_];
    const WeaponSpec& s = g.spec();
    Character::Reloading& r = hero_.reloading;
    const Character::Reloading was = r;
    r.on = g.is_reloading();
    if (!r.on) return;
    if (!s.single_load) {
        r.kind = reload::Kind::Magazine;
        r.t = 1.0f - g.reloading / s.reload_time;
    } else {   // this shell (an empty gun's first takes longer: it's racked into the chamber too)
        const bool rack = g.mag == 0;
        r.kind = rack ? reload::Kind::ShellRack : reload::Kind::Shell;
        r.t = 1.0f - g.reloading / (s.reload_time + (rack ? s.rack_time : 0.0f));
        r.from_grip = shell_from_grip_;
    }
    r.t = std::clamp(r.t, 0.0f, 1.0f);
    const bool same = was.on && was.kind == r.kind && r.t >= was.t;
    auto passed = [&](float at) { return same && was.t < at && r.t >= at; };
    if (r.kind == reload::Kind::Magazine) {
        if (passed(reload::MAG_DROP)) {   // the strong thumb on the release: the empty one drops out of the grip
            const Matrix f = hero_.load_frame();
            const Vector3 out = Vector3Normalize(Vector3Subtract(Vector3Transform(Vector3Transform(cast::m92fs_well_out(), Character::pistol_hold()), f),
                                                                 Vector3Transform(Vector3Transform({0, 0, 0}, Character::pistol_hold()), f)));
            fx_.magazine(f, Vector3Scale(out, 1.1f));
            sfx_.play("mag_out");
        }
        if (passed(reload::MAG_HOME)) sfx_.play("mag_in");
        if (passed(reload::SLIDE_HOME) && slide_locked_) {
            slide_locked_ = false;
            hero_.slide = 0;
            sfx_.play("slide_release");
        }
        return;
    }
    const float u0 = reload::shell_time(was.kind, was.t), u1 = reload::shell_time(r.kind, r.t);
    if (same && u0 < reload::SHELL_LET_GO && u1 >= reload::SHELL_LET_GO) sfx_.play("shell_push");
    if (same && u0 < reload::SHELL_HOME && u1 >= reload::SHELL_HOME) sfx_.play("shell_insert");
    if (r.kind == reload::Kind::ShellRack) {   // the hand racks the fore-end: back, a beat, home
        if (passed(reload::RACK_BACK0) || passed(reload::RACK_HOME0)) sfx_.play("pump_slide");
        if (passed(reload::RACK_BACK1)) sfx_.play("pump_back");
        if (passed(reload::RACK_HOME1)) sfx_.play("pump_home");
        hero_.pump = reload::pump(r.kind, r.t);
    }
}

// The actions that work between shots. The 870: a beat after the shot he racks the fore-end back
// (the spent hull flies out to the right) and forward again. The M92FS: the slide slams back and
// runs home in a blink, throwing the brass; after the last round it stays locked back.
void Game::work_actions(float dt) {
    const Vector3 right{std::cos(player_.yaw), 0, -std::sin(player_.yaw)};
    if (pump_t_ >= 0) {
        const float t0 = pump_t_;
        pump_t_ += dt;
        constexpr float BACK = 0.25f, HOME = 0.52f;
        if (t0 < BACK && pump_t_ >= BACK) {
            sfx_.play("pump_slide");
            if (pump_eject_) fx_.casing(hero_.ejection_port(), right, true);
        }
        if (t0 < BACK + 0.12f && pump_t_ >= BACK + 0.12f) sfx_.play("pump_back");   // (each blow on the frame the fore-end stops)
        if (t0 < HOME - 0.12f && pump_t_ >= HOME - 0.12f) sfx_.play("pump_slide");
        if (t0 < HOME && pump_t_ >= HOME) sfx_.play("pump_home");
        const float k = pump_t_ < BACK ? 0.0f : pump_t_ < BACK + 0.12f ? (pump_t_ - BACK) / 0.12f
                      : pump_t_ < HOME - 0.12f ? 1.0f : std::max(0.0f, (HOME - pump_t_) / 0.12f);
        hero_.pump = k;
        if (pump_t_ >= HOME) { pump_t_ = -1; hero_.pump = 0; }
    }
    if (slide_t_ >= 0) {
        const float t0 = slide_t_;
        slide_t_ += dt;
        if (t0 == 0.0f) fx_.casing(hero_.ejection_port(), right, false);
        const bool locked = guns_[0].mag == 0;   // slide lock: empty, it stays back
        hero_.slide = slide_t_ < 0.03f ? 1.0f : locked ? 1.0f : std::max(0.0f, 1.0f - (slide_t_ - 0.03f) / 0.05f);
        if (!locked && slide_t_ > 0.08f) { slide_t_ = -1; hero_.slide = 0; }
    }
}

void Game::switch_gun(int g) {
    if ((g == gun_ && !stowed_) || g < 0 || g > 1) return;
    Firearm& now = guns_[gun_];
    if (now.is_reloading() && !now.spec().single_load) return;   // not halfway through a magazine change
    if (!inv_.has(weapon_spec(guns_[g].id).item)) return;
    now.stop_loading();
    gun_ = g;
    stowed_ = false;
    hero_.change_weapon(g);
    guns_[g].cooldown = std::max(guns_[g].cooldown, 0.85f * hero_.change_takes());      // (not before it's out)
    sfx_.play("weapon_switch");
}

// Nothing in his hands. Raising a gun, loading it or picking one takes it out again.
void Game::put_away() {
    Firearm& now = guns_[gun_];
    if (stowed_ || pmode_ == PMode::Aim || (now.is_reloading() && !now.spec().single_load)) return;
    now.stop_loading();
    stowed_ = true;
    hero_.change_weapon(-1);
    sfx_.play("weapon_switch");
}

// ── The Drowned ─────────────────────────────────────────────────────────────────

void Game::kill_enemy(Enemy& e) {
    world_.dead.insert(e.key);   // it stays dead, whichever room he comes back to
    e.brain.kill();
    e.dead_t = 0;
    ++stats_.kills;
    say(e, snd::Cue::Death);
    leave_something(e);
}

// A leg came off: it goes down, and then it drags itself on after you. Slower, shorter reach,
// and it can't be staggered off its feet any more.
void Game::become_crawler(Enemy& e) {
    e.crawling = true;
    e.speed = 0.38f;
    e.turn = 1.6f;
    e.reach = 1.3f;
    e.bite = 12;
    e.brain.attack_range = 0.9f;
    e.brain.windup = 0.7f;
    e.brain.floor_time = 1.3f;
    e.brain.go(EState::Floored);
    say(e, snd::Cue::Hurt);
}

// A shuffle from (x, z) to (px, pz) in room `room` keeps out of its doorways and away from its doors.
bool Game::wander_clear_of_doors(int room, float x, float z, float px, float pz) const {
    for (const auto& d : doorways_)
        if ((d.a == room || d.b == room) && !Wander::clear_of(x, z, px, pz, d.mid_x(), d.mid_z())) return false;
    for (const auto& it : rooms_[size_t(room)].interactables)
        if (it.kind == "door" && !Wander::clear_of(x, z, px, pz, it.pos.x, it.pos.z)) return false;
    return true;
}

void Game::update_enemies(float dt) {
    const bool player_alive = pmode_ != PMode::Dead;
    int lunging = 0;
    for (const auto& e : enemies_) lunging += e.active && e.brain.state == EState::Attack;
    if (pmode_ == PMode::Grabbed) lunging = AT_ONCE;      // (one has him: the others close in round them, and wait)
    for (auto& e : enemies_) {
        if (grab_foe_ >= 0 && &e == &enemies_[size_t(grab_foe_)] && !e.brain.dead()) { e.heard = false; continue; }      // (update_grabbed() moves it)
        if (e.thrown >= 0 && ((e.thrown += dt) > (e.thrown_by == grab::Counter::Headbutt ? grab::DAZED : grab::REELS) || e.brain.state != EState::Stagger)) e.thrown = -1;
        if (e.submerged) { update_emerging(e, dt); e.heard = false; continue; }   // under the water, waiting
        if (!e.active) continue;
        Actor& a = e.a;
        if (const int r = house::room_at(rooms_, storey_, a.x, a.z, e.room); r >= 0) e.room = r;
        if (e.rise >= 0) {   // coming up out of the water: nothing else yet
            update_emerging(e, dt);
            a.pose = Pose::Idle;
            a.speed = 0;
            e.heard = false;
            continue;
        }
        if (e.lying) {   // one of the dead on the floor, till he comes near
            update_lying(e);
            if (e.lying) {
                a.pose = Pose::Floored;
                a.speed = 0;
                e.heard = false;
                continue;
            }
        }
        e.impact.tick(dt);
        // Momentum from hits and kicks, sliding out.
        a.x += e.push_x * dt;
        a.z += e.push_z * dt;
        const float pl = std::hypot(e.push_x, e.push_z);
        if (pl > 1e-4f) {
            const float k = std::max(0.0f, pl - 6.0f * dt) / pl;
            e.push_x *= k;
            e.push_z *= k;
        }
        if (e.brain.dead()) {
            e.dead_t += dt;
            a.pose = Pose::Dead;
            a.speed = 0;
            if (!e.pooled && e.dead_t > 0.9f) {   // it has hit the floor: the blood spreads out under it
                e.pooled = true;
                const Vector3 chest = e.body.joint(J_CHEST), neck = e.body.joint(J_NECK);
                fx_.pool({chest.x, 0.0f, chest.z}, 0.55f);
                if (e.damage.head_gone()) fx_.pool({neck.x, 0.0f, neck.z}, 0.35f);
            }
            collide(a.x, a.z, ENEMY_R);
            continue;
        }
        const float dx = player_.x - a.x, dz = player_.z - a.z, dist = std::hypot(dx, dz);
        const V2 f = forward_from_yaw(a.yaw);
        const float ang = std::acos(std::clamp((f.x * dx + f.z * dz) / std::max(dist, 1e-4f), -1.0f, 1.0f));
        // It sees him only with nothing between them (a wall, a shut door); a noise keeps it on his
        // trail for a moment, so it follows him through the house rather than forgetting him at a wall.
        const bool clear = sight_clear(a.x, a.z, player_.x, player_.z);
        const bool sees = player_alive && clear && dist < SIGHT && (ang < VIEW_HALF || dist < 1.5f);
        e.heard_t = e.heard ? 2.5f : std::max(0.0f, e.heard_t - dt);
        const bool on_trail = sees || (e.hunts && player_alive) || (e.heard_t > 0 && e.brain.state == EState::Pursuit);
        const bool turn_taken = e.brain.state == EState::Pursuit && (lunging >= AT_ONCE || (grabs(e) && grab_rest_ > 0.8f));   // (it crowds him, and waits)
        const EEvent ev = e.brain.update(dt, on_trail, e.heard && player_alive, player_alive && clear && !turn_taken ? dist : 99.0f);
        lunging += ev == EEvent::Windup;
        e.heard = false;
        e.stumble = std::max(0.0f, e.stumble - dt);
        switch (ev) {
            case EEvent::Alerted: say(e, snd::Cue::Alert); break;
            case EEvent::Windup: say(e, snd::Cue::Windup); e.takes_hold = will_hold(e); break;
            case EEvent::Strike:
                say(e, snd::Cue::Attack);
                if (player_alive && pmode_ == PMode::Dodge && perfect_dodge(pmode_t_) && dist <= e.reach + 1.2f)
                    perfect_dodge_on(e);   // it bites the air
                else if (grabs(e)) {
                    if (player_alive && clear && dist <= grab::reaches(grab::hold_of(e.breed, e.crawling)) && ang <= STRIKE_HALF) grab_him(int(&e - enemies_.data()));
                } else if (player_alive && clear && dist <= e.reach && ang <= STRIKE_HALF)
                    hurt_player(strike_damage(e), a.x, a.z);
                break;
            default: break;
        }
        const float want = yaw_towards(a.x, a.z, player_.x, player_.z);
        float v = 0;
        switch (e.brain.state) {
            case EState::Pursuit: {   // after him: through the doorways if he's in another room
                float tx, tz;
                steer_target(e, tx, tz);
                const bool stands = (!player_alive && dist < 0.9f) || dist < 1.3f || (turn_taken && dist < 2.5f) || e.bang_t > 0;
                const float go = wrap_pi(yaw_towards(a.x, a.z, tx, tz) + e.wedge.turn(dt, a.x, a.z, stands ? 0.0f : e.speed * dt));
                a.yaw = step_yaw(a.yaw, go, e.turn * dt);
                v = e.speed * std::clamp(std::cos(wrap_pi(go - a.yaw)), 0.2f, 1.0f);   // turning slows it
                if (!player_alive && dist < 0.9f) v = 0;   // it stands over him
                if (turn_taken && dist < 1.3f) v = 0;
                push_on_doors(e, dt);
                if (e.bang_t > 0) v = 0;                    // beating on a shut door
                break;
            }
            case EState::Attack: {
                const bool striking = e.brain.t >= e.brain.windup;
                if (!striking) a.yaw = step_yaw(a.yaw, want, e.turn * 0.6f * dt);
                v = striking ? (e.crawling ? 1.6f : 2.2f) : 0.0f;   // the lunge
                if (grabs(e) && !e.crawling) {   // it falls forward onto him: still, then all at once, so that its hands are there as it lands
                    const float left = e.brain.windup - e.brain.t;
                    v = striking ? 0.9f * std::max(0.0f, 1 + left / 0.25f) : e.brain.t < 0.42f * e.brain.windup ? 0.0f : std::clamp((dist - (e.breed >= 2 ? 0.80f : 0.62f)) / std::max(left, 0.08f), 0.0f, e.breed == 1 ? 4.5f : 2.6f);
                }
                break;
            }
            case EState::Stagger: v = e.crawling ? 0.0f : -0.9f; break;
            case EState::Alert: a.yaw = step_yaw(a.yaw, want, e.turn * 0.5f * dt); break;
            case EState::Idle: {   // on its own: some shuffle about where they were left, the rest stand
                if (!e.wanders || e.crawling) break;
                bool needs = false;
                const float moved = std::hypot(a.x - e.last_x, a.z - e.last_z);
                if (e.wander.update(dt, a.x, a.z, moved, needs)) {
                    const float go = yaw_towards(a.x, a.z, e.wander.to_x, e.wander.to_z);
                    a.yaw = step_yaw(a.yaw, go, e.turn * 0.4f * dt);
                    v = Wander::SPEED * std::clamp(std::cos(wrap_pi(go - a.yaw)), 0.0f, 1.0f);
                } else if (needs) {   // somewhere it can walk to: in its room, nothing in the way
                    float px, pz;
                    e.wander.propose(a.x, a.z, px, pz);
                    const bool ok = e.room >= 0 && house::room_at(rooms_, storey_, px, pz, e.room) == e.room &&
                                    house::first_cross(statics_, a.x, a.z, px, pz) >= 1.0f && house::first_cross(sight_, a.x, a.z, px, pz) >= 1.0f &&
                                    wander_clear_of_doors(e.room, a.x, a.z, px, pz);
                    if (ok) e.wander.go_to(px, pz);
                    else e.wander.rest();
                }
                break;
            }
            default: break;
        }
        e.last_x = a.x;
        e.last_z = a.z;
        {   // what it wants shows: nothing; then it goes still, and its head comes round; then, close, the arms
            const EState st = e.brain.state;
            e.body.prey.hunger = !player_alive ? 0.25f : st == EState::Idle ? 0.0f : st == EState::Alert ? 0.45f : st == EState::Attack ? 1.0f : std::clamp(0.45f + 0.55f * (3.2f - dist) / 1.7f, 0.45f, 1.0f);
            e.body.prey.yaw = wrap_pi(want - a.yaw);
            e.body.prey.still = st == EState::Alert;
        }
        if (v > 0 && e.brain.state != EState::Attack) v *= e.body.heave();
        const V2 fw = forward_from_yaw(a.yaw);
        a.x += fw.x * v * dt;
        a.z += fw.z * v * dt;
        a.speed = std::fabs(v);
        a.pose = pose_for(e);
        collide(a.x, a.z, ENEMY_R);
        if ((e.gurgle -= dt) <= 0) {
            e.gurgle = 4.0f + 5.0f * frand();
            say(e, snd::Cue::Idle);
        }
    }
    // Bodies don't overlap: the ones on their feet shove the survivor and each other apart.
    auto solid = [&](const Enemy& e) { return !(grab_foe_ >= 0 && &e == &enemies_[size_t(grab_foe_)]) && e.active && !e.brain.dead() && e.brain.state != EState::Floored; };
    for (auto& e : enemies_) {
        if (!solid(e) || !player_alive) continue;
        const float r = e.crawling ? 0.5f : 0.6f;
        const float dx = player_.x - e.a.x, dz = player_.z - e.a.z, d = std::hypot(dx, dz);
        if (d < r && d > 1e-4f) {
            player_.x += dx / d * (r - d);
            player_.z += dz / d * (r - d);
        }
    }
    collide(player_.x, player_.z, PLAYER_R);
    if (pmode_ == PMode::Grabbed && grab_foe_ >= 0)      // the others make room round the two of them, and stand there wanting him
        for (auto& e : enemies_) {
            if (!solid(e)) continue;
            const Actor& it = enemies_[size_t(grab_foe_)].a;
            for (const auto& [x, z, r] : {std::array{player_.x, player_.z, 1.0f}, std::array{it.x, it.z, 0.85f}}) {
                const float dx = e.a.x - x, dz = e.a.z - z, d = std::hypot(dx, dz);
                if (d >= r || d < 1e-4f) continue;
                const float k = std::min(r - d, 1.4f * dt) / d;
                e.a.x += dx * k, e.a.z += dz * k;
            }
            collide(e.a.x, e.a.z, ENEMY_R);
        }
    for (size_t i = 0; i < enemies_.size(); ++i)
        for (size_t j = i + 1; j < enemies_.size(); ++j) {
            Enemy &a = enemies_[i], &b = enemies_[j];
            if (!solid(a) || !solid(b)) continue;
            const float dx = b.a.x - a.a.x, dz = b.a.z - a.a.z, d = std::hypot(dx, dz), r = 0.62f;
            if (d >= r || d < 1e-4f) continue;
            const float k = (r - d) / d * 0.5f;
            a.a.x -= dx * k; a.a.z -= dz * k;
            b.a.x += dx * k; b.a.z += dz * k;
        }
}

}  // namespace dw
