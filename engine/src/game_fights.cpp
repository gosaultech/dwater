// damned_waters/engine/src/game_fights.cpp
// Purpose: the action, applied to the room (the rules are in dw/fights.hpp): fights that come in waves, out of places the camera
// isn't showing; the runners, the giants and the Canal Prince; what the dead had on them, picked up by walking over it; gas
// bottles, which he aims at by himself when a crowd stands round one; and the way round things, so a hunt never ends against
// the side of a bus.
//
// ELI5: the stage manager. It knows who is waiting in the wings, sends them on when it's time, and sets off the fireworks.
#include <raylib.h>
#include <raymath.h>
#include <rlgl.h>

#include <algorithm>
#include <cmath>

#include "dw/fxlive.hpp"
#include "dw/shaders.hpp"
#include "game.hpp"

namespace dw {
namespace {
constexpr float HUNT = 45.0f;                            // m of walking: how far off somebody hunting him still finds the way
constexpr float COME_NEAR = 6.0f, COME_FAR = 19.0f;      // m of walking: how far from him a wave comes in
constexpr float TOO_LONG = 2.5f;                         // s: no place he can't see by then, so up through the water it is
constexpr float SPOILS = 0.95f;                          // m: walked over
constexpr float FIREBALL = 0.75f, SMOKE = 3.2f;          // s
constexpr float BURNS = 7.0f;                            // s: what's left burning on the floor
const Vector3 FIRE_COLOR{9.0f, 4.6f, 1.5f};

Mesh bottle() {   // a steel propane bottle, waist high: the collar round its valve, a worn band of bare steel, a danger diamond
    MeshData d;
    MeshBuilder b(d);
    const Color red{98, 20, 10, 255}, worn{84, 78, 72, 255}, brass{164, 128, 62, 255}, black{20, 20, 20, 255}, cream{150, 142, 122, 255};
    b.material(MAT_COTTON).color(red);
    b.tube({0, 0.07f, 0}, {0, 0.80f, 0}, 0.150f, 0.150f, 28);
    b.ellipsoid({0, 0.80f, 0}, {0.150f, 0.105f, 0.150f}, 28, 10);
    b.ellipsoid({0, 0.08f, 0}, {0.150f, 0.060f, 0.150f}, 28, 8);
    b.color(worn).tube({0, 0.0f, 0}, {0, 0.06f, 0}, 0.125f, 0.125f, 24);
    b.tube({0, 0.425f, 0}, {0, 0.445f, 0}, 0.1525f, 0.1525f, 28);
    b.material(MAT_METAL).color(brass).tube({0, 0.88f, 0}, {0, 0.985f, 0}, 0.018f, 0.015f, 10);
    b.color(worn).ellipsoid({0, 1.0f, 0}, {0.036f, 0.013f, 0.036f}, 14, 6);
    for (int k = 0; k < 9; ++k) {   // the collar: bars of a ring, open at the front
        const float a = 0.55f + float(k) * 0.65f;
        const Vector3 p{0.095f * std::sin(a), 0.86f, 0.095f * std::cos(a)}, q{0.095f * std::sin(a + 0.65f), 0.86f, 0.095f * std::cos(a + 0.65f)};
        b.material(MAT_COTTON).color(red).tube(p, {p.x, 1.03f, p.z}, 0.010f, 0.010f, 6);
        if (k < 8) b.tube({p.x, 1.03f, p.z}, {q.x, 1.03f, q.z}, 0.012f, 0.012f, 6);
    }
    for (int s = 0; s < 3; ++s) {   // the diamond, stencilled three times round
        const float a = float(s) * 2.094f;
        const Vector3 n{std::sin(a), 0, std::cos(a)}, r{std::cos(a), 0, -std::sin(a)};
        b.color(cream);
        for (int k = -3; k <= 3; ++k) {
            const float half = 0.052f * (1 - std::fabs(float(k)) / 3.6f), y = 0.625f + float(k) * 0.0145f;
            b.tube({n.x * 0.1475f - r.x * half, y, n.z * 0.1475f - r.z * half}, {n.x * 0.1475f + r.x * half, y, n.z * 0.1475f + r.z * half}, 0.0085f, 0.0085f, 6);
        }
        b.color(black).ellipsoid({n.x * 0.155f, 0.625f, n.z * 0.155f}, {0.017f, 0.022f, 0.017f}, 8, 6);
    }
    return upload(d);
}
}  // namespace

void Game::dress_enemy(Enemy& e, int k) {
    const Breed& b = breed(k);
    e.breed = k;
    e.speed = b.speed;
    e.turn = b.turn;
    e.reach = b.reach;
    e.bite = b.bite;
    e.brain.hp = b.hp;
    e.brain.attack_range = b.attack_range;
    e.brain.windup = b.windup;
    e.brain.recovery = b.recovery;
    e.brain.alert_time = b.alert_time;
    e.body.size = b.size;
    unsigned h = 2166136261u;                       // (its own way of going, the same every time he comes back)
    for (char c : e.key) h = (h ^ unsigned(static_cast<unsigned char>(c))) * 16777619u;
    e.body.set_manner(h + unsigned(e.variant) + 31u * unsigned(enemies_.size()));
}

void Game::build_fights(int storey) {
    if (bottle_mesh_.vertexCount == 0) bottle_mesh_ = bottle();
    fights_.clear();
    bottles_.clear();
    blasts_.clear();
    aim_gas_ = -1;
    way_known_ = false;
    way_t_ = 0;
    std::vector<Rect2> floors;
    for (size_t r = 0; r < rooms_.size(); ++r) {
        const RoomSpec& room = rooms_[r];
        if (room.floor != storey) continue;
        floors.push_back(room.bounds);
        for (size_t g = 0; g < room.gas.size(); ++g) {
            Bottle b{{room.gas[g].x, 0, room.gas[g].z}, room.id + "/gas" + std::to_string(g)};
            b.gone = world_.has_flag(b.key);
            bottles_.push_back(b);
        }
        for (const FightSpec& f : room.fights) {
            FightRun run{f, {}, room.id + "/fight/" + f.id, int(r)};
            if (world_.has_flag(run.key)) continue;   // (won)
            const int at = int(fights_.size());
            for (size_t w = 0; w < f.waves.size(); ++w)
                for (size_t k = 0; k < f.waves[w].who.size(); ++k) {
                    Enemy e;
                    e.id = f.id + std::to_string(w) + "_" + std::to_string(k);
                    e.key = run.key + "/" + e.id;
                    const int kind = breed_by_key(f.waves[w].who[k]);
                    if (kind < 0 || enemies_.size() >= size_t(MAX_ENEMIES) || world_.dead.count(e.key)) continue;
                    e.room = int(r);
                    e.variant = kind == 3 ? 2 : int(enemies_.size() * 2 % 3);   // (the Prince was Pieter's build: broad)
                    e.fight = at;
                    e.wave = int(w);
                    e.waiting = true;
                    e.a = {(f.zone.x0 + f.zone.x1) / 2, (f.zone.z0 + f.zone.z1) / 2, 0};
                    e.gurgle = 2.0f + 3.0f * frand();
                    e.body = Character::make(Kind::Drowned, e.variant);
                    dress_enemy(e, kind);
                    enemies_.push_back(std::move(e));
                }
            fights_.push_back(std::move(run));
        }
    }
    way_.lay(floors, statics_, 0.27f);
}

// ── The way to him ─────────────────────────────────────────────────────────────
void Game::mind_the_way(float dt) {
    if ((way_t_ -= dt) > 0) return;
    bool wanted = false;
    for (const Enemy& e : enemies_) wanted = wanted || (e.active && e.brain.state == EState::Pursuit);
    for (const FightRun& f : fights_) wanted = wanted || f.run.phase == Fight::Phase::On;
    way_known_ = wanted && way_.from(player_.x, player_.z, HUNT);
    way_t_ = 0.25f;
}

// ── Who comes when ──────────────────────────────────────────────────────────────
bool Game::in_picture(float x, float z) const {
    const framing::Lens L = lens();
    for (const float y : {0.3f, 1.0f, 1.7f}) {
        const Vector3 q = L.project({x, y, z});
        if (q.z <= 0.3f) continue;
        const Vector2 s = framing::to_screen(win_, {q.x, q.y});
        if (s.x < -0.06f || s.x > 1.06f || s.y < -0.02f || s.y > 1.02f) continue;
        const float d = plates_.depth_at(spec_.id, shot_, q.x, q.y, spec_.reach);
        if (d < 0 || d >= q.z - 0.25f) return true;   // (nothing painted in front of it)
    }
    return false;
}

bool Game::in_frame(float x, float z) const {
    const Vector3 q = lens().project({x, 1.0f, z});
    if (q.z <= 0.3f) return std::hypot(x - cam_.position.x, z - cam_.position.z) < 2.0f;
    const Vector2 s = framing::to_screen(win_, {q.x, q.y});
    return s.x > -0.2f && s.x < 1.2f && s.y > -0.3f && s.y < 1.3f;
}

bool Game::let_in(Enemy& e) {
    if (!way_known_ || way_.reached() == 0) return false;
    const auto free = [&](float x, float z) {
        for (const Enemy& o : enemies_)
            if (&o != &e && o.active && !o.brain.dead() && std::hypot(o.a.x - x, o.a.z - z) < 0.9f) return false;
        for (const Bottle& b : bottles_)
            if (!b.gone && std::hypot(b.at.x - x, b.at.z - z) < 0.6f) return false;
        return true;
    };
    const auto enter = [&](float x, float z) {
        e.waiting = false;
        e.active = true;
        e.hunts = true;
        e.a = {x, z, yaw_towards(x, z, player_.x, player_.z)};
        if (const int r = house::room_at(rooms_, storey_, x, z, e.room); r >= 0) e.room = r;
        e.body.place({x, 0, z}, e.a.yaw);
        e.body.settle();
        e.brain.go(EState::Pursuit);
        e.heard_t = 6;
        e.come_t = -1;
        if (e.breed == 3) { sfx_.play_at("prince_roar", {x, 1.8f, z}, 1.6f); shake_ = std::max(shake_, 0.6f); }
        else say(e, snd::Cue::Alert);
    };
    const size_t n = way_.reached();
    for (int k = 0; k < 90; ++k) {
        float x, z;
        int steps;
        way_.spot(size_t(frand() * float(n - 1)), x, z, steps);
        const float walk = float(steps) * Way::CELL * 0.8f;   // (counted along the squares: a diagonal counts long)
        if (walk < COME_NEAR || walk > COME_FAR || std::hypot(x - player_.x, z - player_.z) < 3.5f) continue;
        if (!free(x, z) || in_picture(x, z)) continue;
        enter(x, z);
        return true;
    }
    if (e.come_t < TOO_LONG) return false;
    for (int k = 0; k < 90; ++k) {   // nowhere out of the picture: up out of the water, a few steps off
        float x, z;
        int steps;
        way_.spot(size_t(frand() * float(n - 1)), x, z, steps);
        const float d = std::hypot(x - player_.x, z - player_.z);
        if (d < 2.6f || d > 12 || !free(x, z)) continue;
        enter(x, z);
        e.rise = 0;
        sfx_.play_at("splash", {x, 0.3f, z});
        return true;
    }
    return false;
}

void Game::update_fights(float dt) {
    gas_wait_ = std::max(0.0f, gas_wait_ - dt);
    taken_t_ = std::max(0.0f, taken_t_ - dt);
    for (Blast& b : blasts_) b.t += dt;
    blasts_.erase(std::remove_if(blasts_.begin(), blasts_.end(), [](const Blast& b) { return b.t > BURNS; }), blasts_.end());
    for (size_t k = 0; k < bottles_.size(); ++k)
        if (Bottle& b = bottles_[k]; b.fuse >= 0 && (b.fuse -= dt) < 0) { b.fuse = -1; blow_up(int(k)); }
    take_spoils();
    if (pmode_ == PMode::Dead || peace_) return;
    for (size_t i = 0; i < fights_.size(); ++i) {
        FightRun& f = fights_[i];
        if (f.run.phase == Fight::Phase::Won) continue;
        int standing = 0;
        for (const Enemy& e : enemies_) standing += e.fight == int(i) && !e.brain.dead() && (e.active || e.come_t != -1);
        const bool inside = room_ == f.room && f.spec.zone.has(player_.x, player_.z) && (f.spec.flag.empty() || world_.has_flag(f.spec.flag) || world_.taken.count(f.spec.flag) > 0);
        const bool waited = f.run.phase == Fight::Phase::Waiting;
        const int wave = f.run.update(dt, f.spec, inside, standing);
        if (waited && f.run.phase == Fight::Phase::On) way_t_ = 0;   // (find the ways in, now)
        if (wave >= 0) {
            float late = 0;
            for (Enemy& e : enemies_)
                if (e.fight == int(i) && e.wave == wave && e.waiting && !e.brain.dead()) { e.come_t = late; late -= 0.35f; }   // (not all on one beat)
            for (Enemy& e : enemies_)
                if (e.fight == int(i) && e.wave == wave && e.waiting) { if (e.come_t < 0) e.come_t -= 1; }   // (below -1: counting up to its turn)
            if (wave == 0) sfx_.play("fight_horn");
        }
        if (f.run.phase == Fight::Phase::Won) {
            world_.flags.insert(f.key);
            beat_t_ = 0.9f;   // the last one goes down slowly
            checkpoint();     // (won is won: dying later doesn't bring it back)
        }
    }
    // The ones on their way look for a place to come in by.
    for (Enemy& e : enemies_) {
        if (!e.waiting || e.fight < 0 || e.come_t == -1) continue;
        e.come_t += dt;
        if (e.come_t < -1) continue;
        if (e.come_t < 0) e.come_t = 0;
        let_in(e);
    }
}

// The train won't leave with that on the platform: some things wait until a fight is over.
const Game::FightRun* Game::held_by(int room, const std::string& id) const {
    for (const FightRun& f : fights_)
        if (f.room == room && f.run.holding() && std::find(f.spec.holds.begin(), f.spec.holds.end(), id) != f.spec.holds.end()) return &f;
    return nullptr;
}

// ── What the dead leave ───────────────────────────────────────────────────────────
void Game::leave_something(const Enemy& e) {
    const Carried c{inv_.count_of(I_HANDGUN_AMMO) + guns_[0].mag, inv_.count_of(I_SHELLS) + guns_[1].mag, inv_.has(I_SHOTGUN), health_,
                    inv_.count_of(I_MED_S) + inv_.count_of(I_MED_M) + inv_.count_of(I_MED_L)};
    Drop d = droppings_.kill(c, frand(), frand());
    if (breed(e.breed).tough) d = c.shotgun ? Drop{I_SHELLS, 10} : Drop{I_HANDGUN_AMMO, 30};   // (a giant is worth the trouble)
    if (d.item == I_NONE) return;
    float x = e.a.x + 0.35f * (frand() - 0.5f), z = e.a.z + 0.35f * (frand() - 0.5f);
    way_.stand(x, z);   // (where he can walk to it)
    world_.dropped.push_back({rooms_[size_t(std::max(e.room, 0))].id, d.item, d.count, x, z, true});
    refresh_loot();
}

void Game::take_spoils() {
    if (pmode_ == PMode::Dead) return;
    bool took = false;
    for (status::Dropped& d : world_.dropped) {
        if (!d.spoils || d.count <= 0 || std::hypot(d.x - player_.x, d.z - player_.z) > SPOILS) continue;
        const int r = room_index(d.room);
        if (r < 0 || rooms_[size_t(r)].floor != storey_) continue;
        const int some = sweeps(inv_, d.item, d.count);
        if (some == 0) continue;   // (enough of it)
        const int left = d.count - some + inv_.add(d.item, some);
        taken_ = TextFormat("+%d  %s", d.count - left, item_spec(d.item).name);
        taken_t_ = 1.8f;
        d.count = left;
        took = true;
    }
    // Ammunition anywhere, and a dressing on the ground, he sweeps up as he passes: nobody reads a label in a fight.
    for (const Loot& o : loot_) {
        if (o.dropped >= 0 || std::hypot(o.pos.x - player_.x, o.pos.z - player_.z) > SPOILS) continue;
        if (o.item != I_HANDGUN_AMMO && o.item != I_SHELLS && !(is_medicine(o.item) && o.pos.y < 0.3f)) continue;
        const int some = sweeps(inv_, o.item, o.count);
        if (some == 0) continue;
        const int left = o.count - some + inv_.add(o.item, some);
        taken_ = TextFormat("+%d  %s", o.count - left, item_spec(o.item).name);
        taken_t_ = 1.8f;
        world_.set_remaining(o.key, left);
        took = true;
    }
    if (!took) return;
    sfx_.play("pickup");
    refresh_loot();
}

void Game::draw_taken() const {
    if (taken_t_ <= 0) return;
    const float k = float(GetScreenHeight()) / float(H), a = std::min(1.0f, taken_t_ / 0.5f);
    DrawTextEx(f_body_b_, taken_.c_str(), {40 * k, float(GetScreenHeight()) - 62 * k}, 26 * k, 0, Color{226, 216, 196, static_cast<unsigned char>(230 * a)});
}

// ── Gas bottles ───────────────────────────────────────────────────────────────────
Vector3 Game::bottle_mark(int k) const { const Vector3 b = bottles_[size_t(k)].at; return {b.x, 0.6f, b.z}; }

int Game::bottle_worth_it() const {
    if (gas_wait_ > 0) return -1;
    const V2 f = forward_from_yaw(player_.yaw);
    for (const Enemy& e : enemies_)   // (somebody is on him: that one first)
        if (e.active && !e.brain.dead() && std::hypot(e.a.x - player_.x, e.a.z - player_.z) < 2.4f) return -1;
    int best = -1, most = 0;
    for (size_t k = 0; k < bottles_.size(); ++k) {
        const Vector3 b = bottles_[k].at;
        const float dx = b.x - player_.x, dz = b.z - player_.z, d = std::hypot(dx, dz);
        if (bottles_[k].gone || d > 18 || (dx * f.x + dz * f.z) / std::max(d, 1e-3f) < -0.17f) continue;
        int beside = 0;
        for (const Enemy& e : enemies_) beside += e.active && !e.brain.dead() && std::hypot(e.a.x - b.x, e.a.z - b.z) < blast::BESIDE;
        if (beside <= most || !blast::tempting(beside, d) || !sight_clear(player_.x, player_.z, b.x, b.z) || !in_picture(b.x, b.z)) continue;
        most = beside;
        best = int(k);
    }
    return best;
}

void Game::blow_up(int k) {
    Bottle& b = bottles_[size_t(k)];
    if (b.gone) return;
    b.gone = true;
    b.fuse = -1;
    world_.flags.insert(b.key);
    if (aim_gas_ == k) aim_gas_ = -1;
    const Vector3 at{b.at.x, 0.6f, b.at.z};
    blasts_.push_back({at, 0});
    const float off = std::hypot(player_.x - at.x, player_.z - at.z);
    sfx_.play_at("explosion", at, 1.5f);
    shake_ = std::max(shake_, std::clamp(1.35f - off / 22, 0.4f, 1.2f));
    stop_t_ = 0.07f;
    input_.rumble(1.0f, 1.0f, 0.5f);
    fx_.chips(at, 30);
    int killed = 0;
    for (Enemy& e : enemies_) {
        if (!e.active) continue;
        const float dx = e.a.x - at.x, dz = e.a.z - at.z, d = std::max(std::hypot(dx, dz), 1e-3f);
        const float share = blast::share(d);
        if (share <= 0 || !sight_clear(at.x, at.z, e.a.x, e.a.z)) continue;
        const Breed& kind = breed(e.breed);
        const Vector3 away = Vector3Normalize({dx / d, 0.7f, dz / d});
        const bool was_dead = e.brain.dead();
        fx_.blood_burst(e.body.joint(J_CHEST), int(26 * share));
        e.push_x = dx / d * 8 * share / e.body.size;
        e.push_z = dz / d * 8 * share / e.body.size;
        const EHit hit = was_dead ? EHit::Ignored : e.brain.take_hit(blast::DAMAGE * share, 2, !kind.tough);
        if (kind.tough && !e.brain.dead()) { e.brain.knock_back(1.4f); e.body.flinch(1.8f, frand() * 2 - 1); continue; }
        static constexpr int COMES_OFF[] = {R_FARM_L, R_SHIN_R, R_UARM_R, R_THIGH_L, R_FARM_R, R_SHIN_L};
        for (int n = blast::limbs(d), from = int(frand() * 5.99f); n > 0; --n) {
            const int r = COMES_OFF[(from + n * 2) % 6];
            if (const int gone = e.damage.hit(r, 1e6f); gone >= 0) cut_off(e, gone, away);
        }
        if (hit == EHit::Died) { ++killed; kill_enemy(e); }
        else if (!was_dead && !e.crawling && e.damage.lost_leg()) become_crawler(e);
    }
    if (killed >= 3) beat_t_ = std::max(beat_t_, 0.7f);   // (that one's worth a look)
    for (Bottle& o : bottles_)
        if (!o.gone && o.fuse < 0 && std::hypot(o.at.x - at.x, o.at.z - at.z) < blast::RADIUS) o.fuse = blast::CHAIN;
    if (const float s = blast::share(off); s > 0 && sight_clear(at.x, at.z, player_.x, player_.z)) hurt_player(blast::HIM * s, at.x, at.z);
    noise(at.x, at.z, blast::NOISE);
}

void Game::draw_bottles() {
    for (const Bottle& b : bottles_)
        if (!b.gone) DrawMesh(bottle_mesh_, char_mat_, MatrixMultiply(MatrixRotateY(b.at.x * 3.1f + b.at.z), MatrixTranslate(b.at.x, 0, b.at.z)));
}

Vector4 Game::blast_light(Vector3& colour) const {
    float best = 0;
    Vector4 out{};
    for (const Blast& b : blasts_) {
        const float hot = b.t < 0.06f ? 1.0f : std::exp(-(b.t - 0.06f) * 4.2f), burn = 0.07f * (1 - b.t / BURNS) * (fxlive::fire(time_, 3) + 0.2f);
        const float k = std::max(hot, burn);
        if (k <= best) continue;
        best = k;
        out = {b.at.x, b.at.y + 0.7f, b.at.z, 15.0f};
        colour = Vector3Scale(FIRE_COLOR, k);
    }
    return out;
}

void Game::draw_blasts() const {
    if (blasts_.empty() || peek_ >= 0) return;
    rlDrawRenderBatchActive();
    rlDisableDepthMask();
    rlDisableBackfaceCulling();
    const Vector3 fw = Vector3Normalize(Vector3Subtract(cam_.target, cam_.position)), r = Vector3Normalize(Vector3CrossProduct(fw, {0, 1, 0}));
    const Vector3 up = Vector3CrossProduct(r, fw);
    const auto card = [&](Vector3 c, float w, float h) {   // facing the camera, round its middle
        const Vector3 x = Vector3Scale(r, w / 2), y = Vector3Scale(up, h / 2);
        const Vector3 p[4] = {Vector3Subtract(Vector3Subtract(c, x), y), Vector3Subtract(Vector3Add(c, x), y), Vector3Add(Vector3Add(c, x), y), Vector3Add(Vector3Subtract(c, x), y)};
        static constexpr float UV[4][2] = {{0, 1}, {1, 1}, {1, 0}, {0, 0}};
        rlBegin(RL_QUADS);
        rlColor4ub(255, 255, 255, 255);
        for (int k = 0; k < 4; ++k) { rlTexCoord2f(UV[k][0], UV[k][1]); rlVertex3f(p[k].x, p[k].y, p[k].z); }
        rlEnd();
        rlDrawRenderBatchActive();
    };
    const auto set3 = [&](const Shader& sh, const int* loc, float seed, float power) {
        SetShaderValue(sh, loc[0], &time_, SHADER_UNIFORM_FLOAT);
        SetShaderValue(sh, loc[1], &seed, SHADER_UNIFORM_FLOAT);
        SetShaderValue(sh, loc[2], &power, SHADER_UNIFORM_FLOAT);
    };
    for (const Blast& b : blasts_) {
        const float seed = b.at.x * 1.7f + b.at.z;
        if (b.t < SMOKE) {   // the smoke rolls up out of it
            const float k = b.t / SMOKE, thick = std::min(1.0f, b.t / 0.25f) * (1 - k) * 1.5f;
            BeginBlendMode(BLEND_ALPHA);
            BeginShaderMode(smoke_sh_);
            for (int n = 0; n < 4; ++n) {
                const float a = float(n) * 1.9f + seed, wide = (1.6f + 2.6f * std::sqrt(k)) * (1 + 0.15f * float(n));
                set3(smoke_sh_, l_smoke_, seed * 7 + float(n), thick);
                card({b.at.x + std::cos(a) * 0.9f * k, b.at.y + 0.5f + (1.5f + 0.4f * float(n)) * std::sqrt(k) * 1.5f, b.at.z + std::sin(a) * 0.9f * k}, wide, wide * 1.5f);
            }
            EndShaderMode();
            EndBlendMode();
        }
        BeginBlendMode(BLEND_ADDITIVE);
        if (b.t < 0.3f) {   // white, all at once
            const float s = 2.2f * (1 - b.t / 0.3f), c[3] = {1.0f, 0.72f, 0.36f};
            BeginShaderMode(glow_sh_);
            SetShaderValue(glow_sh_, l_glow_[0], c, SHADER_UNIFORM_VEC3);
            SetShaderValue(glow_sh_, l_glow_[1], &s, SHADER_UNIFORM_FLOAT);
            card({b.at.x, b.at.y + 0.5f, b.at.z}, 4 + 20 * b.t, 4 + 20 * b.t);
            EndShaderMode();
        }
        BeginShaderMode(fire_sh_);
        if (b.t < FIREBALL) {   // the ball of it, thrown outward and up
            const float k = b.t / FIREBALL, out = 1.9f * std::pow(k, 0.45f), s = 1.3f + 2.5f * std::pow(k, 0.5f);
            for (int n = 0; n < 9; ++n) {
                const float a = float(n) * 0.698f + seed, ring = n == 0 ? 0.0f : out * (n % 2 ? 1.0f : 0.6f);
                set3(fire_sh_, l_fire_, seed * 5 + float(n), 2.4f * (1 - k * k));
                card({b.at.x + std::cos(a) * ring, b.at.y + 0.5f + (n % 3) * 0.45f * k + 1.1f * k * k, b.at.z + std::sin(a) * ring}, s, s * 1.3f);
            }
        }
        const float left = std::clamp((BURNS - b.t) / 2, 0.0f, 1.0f) * std::min(1.0f, b.t / 0.4f);
        for (int n = 0; n < 4; ++n) {   // and what stays alight on the floor
            const float a = float(n) * 1.571f + seed * 2, s = (0.55f + 0.25f * float(n % 2)) * (0.5f + 0.5f * left);
            set3(fire_sh_, l_fire_, seed * 3 + float(n), 0.9f * left * fxlive::fire(time_, n));
            card({b.at.x + std::cos(a) * 0.55f, s * 0.65f, b.at.z + std::sin(a) * 0.55f}, s, s * 1.5f);
        }
        EndShaderMode();
        EndBlendMode();
    }
    rlEnableBackfaceCulling();
    rlEnableDepthMask();
}

}  // namespace dw
