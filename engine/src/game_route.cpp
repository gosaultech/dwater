// damned_waters/engine/src/game_route.cpp
// Purpose: the route (--routetest REPORT), a tool and a test: somebody who isn't very good plays the whole game, from the hall of
// the canal house to the last stop of line 52, through the same stick and buttons a player has: finds the keys, opens the
// doors, rides the train, shoots what comes, backs off, patches himself up. A line a step says how long it took, what it
// cost him and what he had left, so "can it be finished", "does he run dry" and "is there enough to do" are numbers.
//   DW_ROUTE=all     looks into every room on the way, and takes what lies there (else the story's road only)
//   DW_ROUTE_FROM=<room>   starts at the first step in that room, both guns on him
//   DW_ROUTE_TRACE=1       writes where he is once a second, to see why he got stuck
//   DW_ROUTE_PEACE=1       nobody about: the doors, the keys and the way only
//   DW_ROUTE_LET=<n>       lets a Drowned take hold of him n times before he fights back; DW_ROUTE_STAGE="x,z x,z ..." puts him, then the
//                          room's Drowned, there to start with; DW_ROUTE_HOW=0|1|2[b] is how he ends it, b: bitten first (all for filming a grab)
//   DW_ROUTE_MARKS=<file>  a line a second: when, where, how many dead, his health, how many near him (to find the best bits by)
//   DW_REEL=<from>,<to>,<out>   films those seconds of it, 30 pictures a second, sized as the window is (tools/dev/reel.py)
//
// ELI5: a robot friend who borrows your controller, plays badly but never gives up, and keeps a diary.
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <sstream>

#include <raylib.h>
#include <rlgl.h>

#include "game.hpp"
#ifdef _WIN32
#define popen _popen
#define pclose _pclose
static constexpr const char* PIPE = "wb";
#else
static constexpr const char* PIPE = "w";
#endif

namespace dw {
namespace {
constexpr float DT = 1.0f / 60;
struct Step { enum What { Go, Take, Through, End } what; const char* room; const char* id; bool aside = false; };
const Step ROUTE[] = {
    {Step::Go, "voorkamer", ""}, {Step::Take, "voorkamer", "shotgun"}, {Step::Take, "voorkamer", "ammo_box"}, {Step::Take, "voorkamer", "cellar_key"},
    {Step::Take, "gang", "shells_gang"}, {Step::Go, "bibliotheek", "", true},
    {Step::Through, "gang", "door_kelder"}, {Step::Go, "kelder", ""}, {Step::Go, "waterpoort", ""}, {Step::Through, "waterpoort", "stairs_up"},
    {Step::Through, "herengracht", "to_thorbeckeplein"}, {Step::Go, "rembrandtplein", ""}, {Step::Through, "rembrandtplein", "to_reguliersbreestraat"},
    {Step::Go, "bioscoop", "", true}, {Step::Go, "apotheek", "", true}, {Step::Go, "muntplein", ""}, {Step::Go, "bloemenmarkt", "", true}, {Step::Go, "bloemenkraam", "", true},
    {Step::Through, "muntplein", "to_kalverstraat", true}, {Step::Go, "kalverstraat", "", true}, {Step::Go, "drogist", "", true}, {Step::Go, "wapenhandel", "", true},
    {Step::Go, "juwelier", "", true}, {Step::Go, "kalverstraat_noord", "", true}, {Step::Go, "kalversteeg", "", true}, {Step::Through, "kalversteeg", "to_muntplein", true},
    {Step::Through, "muntplein", "to_rokin"}, {Step::Go, "hotel_lobby", "", true}, {Step::Go, "rokin_noord", ""}, {Step::Go, "politiepost", "", true},
    {Step::Go, "metro_rokin", "", true}, {Step::Through, "rokin_noord", "to_dam"},
    {Step::Go, "nieuwe_kerk", "", true}, {Step::Go, "warenhuis", ""}, {Step::Take, "beveiliging", "staff_pass"}, {Step::Through, "warenhuis", "door_damrak"},
    {Step::Go, "souvenirwinkel", "", true}, {Step::Go, "magazijn", "", true}, {Step::Go, "wisselkantoor", "", true}, {Step::Go, "beurs_zaal", "", true},
    {Step::Go, "rondvaartboot", "", true}, {Step::Go, "hotel_bar", "", true}, {Step::Go, "damrak_noord", ""}, {Step::Through, "damrak_noord", "to_stationsplein"},
    {Step::Go, "centraal_hal", ""}, {Step::Through, "centraal_hal", "escalator_down"}, {Step::Through, "metro_centraal", "board_train_4"},
    {Step::End, "station_noord", "the_end"},
};
}  // namespace

int Game::routetest(const std::string& report) {
    std::ofstream out(report);
    const char* mode = std::getenv("DW_ROUTE");
    const bool all = mode && std::string(mode) == "all", calm = std::getenv("DW_ROUTE_PEACE") != nullptr;
    const char* from = std::getenv("DW_ROUTE_FROM");
    title_ = paused_ = false;
    end_t_ = -1;
    banner_t_ = 0;
    peace_ = calm;
    settings_.tank = false;
    settings_.slowmo = false;
    reset_fight();
    Way go;                                  // the way to where he's going
    int go_storey = 1 << 20;
    float gx = 1e9f, gz = 1e9f;
    double busy = 0, worst = 0;
    long frames = 0, late = 0;
    int most = 0, most_near = 0, deaths = 0;
    float clock = 0;
    std::ofstream marks;
    if (const char* p = std::getenv("DW_ROUTE_MARKS")) marks.open(p);
    float film_from = 1e9f, film_to = 1e9f;
    FILE* film = nullptr;
    if (const char* p = std::getenv("DW_REEL")) {
        char path[400] = "";
        if (std::sscanf(p, "%f,%f,%399s", &film_from, &film_to, path) == 3)
            film = popen(TextFormat("ffmpeg -v error -y -f rawvideo -pix_fmt rgba -s %dx%d -r 30 -i - -c:v libx264 -preset veryfast -crf 17 -pix_fmt yuv420p '%s'", GetScreenWidth(), GetScreenHeight(), path), PIPE);
    }

    const auto tick = [&] {
        const auto t0 = std::chrono::steady_clock::now();
        update(DT);
        const double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();
        busy += ms, worst = std::max(worst, ms), ++frames, late += ms > 8.0;
        clock += DT;
        if (marks && frames % 60 == 0) {
            int near = 0;
            float closest = 99;
            int shown = 0;   // in the picture with him
            if (in_picture(player_.x, player_.z))
                for (const auto& e : enemies_) shown += e.active && !e.brain.dead() && std::hypot(e.a.x - player_.x, e.a.z - player_.z) < 10 && in_picture(e.a.x, e.a.z);
            for (const auto& e : enemies_)
                if (const float d = std::hypot(e.a.x - player_.x, e.a.z - player_.z); e.active && !e.brain.dead()) near += d < 9, closest = std::min(closest, d);
            int blown = 0;
            for (const auto& b : bottles_) blown += b.gone;
            marks << int(clock + 0.5f) << " " << rooms_[size_t(room_)].id << " " << shot_ << " kills " << stats_.kills << " hp " << int(health_) << " near " << near << " closest " << closest << " mode " << int(pmode_) << " gun " << gun_ << ":" << guns_[gun_].mag << " shown " << shown << " bottles " << blown
                  << " at " << player_.x - rooms_[size_t(room_)].bounds.x0 << "," << player_.z - rooms_[size_t(room_)].bounds.z0 << std::endl;
        }
        if (film && clock >= film_from && frames % 2 == 0) {
            render();
            BeginDrawing();
            present();
            rlDrawRenderBatchActive();
            const Image img = LoadImageFromScreen();
            fwrite(img.data, 4, size_t(img.width) * size_t(img.height), film);
            UnloadImage(img);
            EndDrawing();
        }
        staged_aim_ = staged_run_ = false;
        staged_in_ = {};
        staged_hold_ = false;
        if (calm) for (auto& e : enemies_) e.active = false, e.submerged = false;
    };
    const auto press = [&](int act) { staged_hit_ = act; };
    const auto push = [&](float dx, float dz, float tilt) {   // the stick that takes him that way
        const float l = std::hypot(dx, dz);
        if (l < 1e-3f) return;
        const Vector2 f = frame_fwd_;
        staged_in_ = {(dx * -f.y + dz * f.x) / l * tilt, (dx * f.x + dz * f.y) / l * tilt};
    };
    const auto know_floor = [&] {
        if (go_storey != storey_) {
            std::vector<Rect2> floors;
            for (const auto& r : rooms_) if (r.floor == storey_) floors.push_back(r.bounds);
            std::vector<Obb2> solid = statics_;
            for (const Bottle& b : bottles_) if (!b.gone) solid.push_back({b.at.x, b.at.z, 0.14f, 0.14f, 0});
            go.lay(floors, solid, 0.29f);
            go_storey = storey_;
            gx = 1e9f;
        }
    };
    const auto walk_to = [&](float x, float z, float tilt) {
        know_floor();
        if (std::hypot(gx - x, gz - z) > 0.3f) { go.from(x, z); gx = x, gz = z; }
        float tx, tz;
        if (!go.next(player_.x, player_.z, tx, tz, 40)) return false;
        if (std::hypot(tx - player_.x, tz - player_.z) < 0.2f) tx = x, tz = z;
        push(tx - player_.x, tz - player_.z, tilt);
        staged_run_ = tilt >= 1 && std::hypot(x - player_.x, z - player_.z) > 3;
        return true;
    };

    int astray = 0;
    float quiet = 0;   // s since he last saw one of them
    float spent[6] = {};   // s: walking, backing off, aiming, reloading, hurt, dead
    float run_t = 0, ease = 0, flee_x = 0, flee_z = 0, fire_gap = 0, side = 1;
    // One frame of looking after himself. True: he was busy with that.
    const auto fight = [&]() -> bool {
        if (pmode_ == PMode::Grabbed) {        // taps, about as fast as a person does, and sometimes not fast enough
            if (const char* how = std::getenv("DW_ROUTE_HOW")) {      // (for a film: "0" forehead, "1" shove, "2" kick, "b" after it: it bites him first)
                if (const auto c = grab::Counter(std::clamp(how[0] - '0', 0, grab::COUNTERS - 1)); grab::answers(grab_.hold, c)) grab_.counter = c;
                if (how[1] == 'b') return true;
            }
            if (settings_.hold_free) { staged_hold_ = true; return true; }
            if (fire_gap -= DT; fire_gap <= 0) press(ACT_INTERACT), fire_gap = (std::getenv("DW_ROUTE_LET") ? 0.24f : 0.14f) + 0.22f * frand();
            return true;
        }
        run_t -= DT, ease -= DT, fire_gap -= DT;
        know_floor();
        if (health_ < 45 && run_t <= 0)
            for (int k = 0; k < int(inv_.slots.size()); ++k)
                if (is_medicine(inv_.slots[size_t(k)].item)) { apply({status::Command::Use, k}); break; }
        float near = 1e9f;
        int who = -1, crowd = 0;
        for (size_t i = 0; i < enemies_.size(); ++i) {
            const Enemy& e = enemies_[i];
            if (!e.active || e.brain.dead() || e.rise >= 0 || (e.lying && e.brain.state == EState::Floored)) continue;
            const float d = std::hypot(e.a.x - player_.x, e.a.z - player_.z);
            if (d > 14 || !sight_clear(player_.x, player_.z, e.a.x, e.a.z)) continue;
            const bool at_him = e.brain.state != EState::Idle;
            if (d > 7 && !at_him) continue;
            crowd += d < 4;
            if (d < near) near = d, who = int(i);
        }
        if (who < 0) { run_t = 0; return false; }
        const Enemy& e = enemies_[size_t(who)];
        if (std::getenv("DW_ROUTE_LET") && stats_.grabs < std::atoi(std::getenv("DW_ROUTE_LET")) && e.damage.hands() > 0 && near < 4 && grab_rest_ <= 0) {      // (to film it: he lets one take hold of him)
            player_.yaw = yaw_towards(player_.x, player_.z, e.a.x, e.a.z);
            return true;
        }
        if (run_t > 0) { push(flee_x, flee_z, 1); staged_run_ = true; return true; }   // (backing off)
        const float strike = e.brain.time_to_strike();
        if (near < 2.0f && strike >= 0 && strike < 0.22f && ease <= 0) {   // he sees about half of them coming
            ease = 0.8f;
            if (const float r = frand(); r < 0.3f) { press(ACT_KICK); return true; }
            else if (r < 0.62f) { const V2 f = forward_from_yaw(player_.yaw); push(-f.z * side, f.x * side, 1); side = -side; press(ACT_DODGE); return true; }
        }
        const bool dry = guns_[gun_].mag == 0 && inv_.count_of(guns_[gun_].spec().ammo) == 0;
        if (near < 2.3f && (crowd >= 3 || guns_[gun_].mag == 0 || breed(e.breed).tough) && pmode_ != PMode::Hurt) {   // away from them, whichever way leads furthest
            float best = -1;
            for (int k = 0; k < 16; ++k) {
                const float a = float(k) * kPi / 8, dx = std::sin(a), dz = std::cos(a);
                float free = 0;
                const Rect2& in = rooms_[size_t(room_)].bounds;   // (not out of the door)
                while (free < 7 && player_.x + dx * (free + 1) > in.x0 && player_.x + dx * (free + 1) < in.x1 && player_.z + dz * (free + 1) > in.z0 && player_.z + dz * (free + 1) < in.z1 &&
                       go.open(player_.x + dx * (free + 0.3f), player_.z + dz * (free + 0.3f))) free += 0.3f;
                for (const Enemy& o : enemies_)
                    if (o.active && !o.brain.dead()) free -= 3 * std::max(0.0f, 2.2f - std::hypot(o.a.x - player_.x - dx * 2.5f, o.a.z - player_.z - dz * 2.5f));
                if (free > best) best = free, flee_x = dx, flee_z = dz;
            }
            if (best > 1.5f) { run_t = breed(e.breed).tough ? 1.5f : 0.8f; push(flee_x, flee_z, 1); return true; }
        }
        const int shells = guns_[1].mag + inv_.count_of(I_SHELLS), rounds = guns_[0].mag + inv_.count_of(I_HANDGUN_AMMO);
        const bool shotgun = inv_.has(I_SHOTGUN) && shells > 0 && (rounds == 0 || (near < (breed(e.breed).tough ? 7.0f : 4.5f) && guns_[1].mag > 0));
        const int want = shotgun ? 1 : rounds > 0 ? 0 : gun_;   // (the empty one is for later: the other is quicker than filling it)
        if (want != gun_ && !hero_.changing()) { press(want ? ACT_WEAPON_2 : ACT_WEAPON_1); return true; }
        if (dry && near < 2.5f) { press(ACT_KICK); return true; }
        if (dry) return false;   // (nothing to shoot with: on with the road)
        staged_aim_ = true;
        if (guns_[gun_].mag == 0) { if (!guns_[gun_].is_reloading()) press(ACT_RELOAD); return true; }
        if (pmode_ == PMode::Aim && fire_gap <= 0 && guns_[gun_].can_fire() && (on_target() || aim_target_ < 0)) {
            press(ACT_FIRE);
            fire_gap = gun_ ? 0.95f : 0.45f;   // (no faster than somebody who looks first)
            if (aim_target_ < 0 && aim_gas_ < 0) { const float w = yaw_towards(player_.x, player_.z, e.a.x, e.a.z); player_.yaw = w; }
        }
        return true;
    };
    // What a dead one left, if it's close by.
    float loot_t = 0;
    const auto loot = [&]() -> bool {
        if (loot_t > 8) { loot_t = loot_t > 20 ? 0 : loot_t + DT; return false; }   // (can't get at it: leave it be for a while)
        float bd = 7;
        const status::Dropped* b = nullptr;
        for (const auto& d : world_.dropped)
            if (d.spoils && d.count > 0 && std::hypot(d.x - player_.x, d.z - player_.z) < bd && sweeps(inv_, d.item, d.count) > 0 &&
                sight_clear(player_.x, player_.z, d.x, d.z)) { bd = std::hypot(d.x - player_.x, d.z - player_.z); b = &d; }
        status::Dropped lies;   // (and what lies about)
        for (const Loot& o : loot_)
            if (o.dropped < 0 && (o.item == I_HANDGUN_AMMO || o.item == I_SHELLS || (is_medicine(o.item) && o.pos.y < 0.3f)) && sweeps(inv_, o.item, o.count) > 0 &&
                std::hypot(o.pos.x - player_.x, o.pos.z - player_.z) < bd && sight_clear(player_.x, player_.z, o.pos.x, o.pos.z)) {
                bd = std::hypot(o.pos.x - player_.x, o.pos.z - player_.z);
                lies = {"", o.item, o.count, o.pos.x, o.pos.z};
                b = &lies;
            }
        loot_t = b ? loot_t + DT : 0;
        return b && walk_to(b->x, b->z, 1);
    };

    int fails = 0;
    Stats was = stats_;
    const auto say_step = [&](const Step& s, const char* verdict, float took, const std::string& why) {
        char line[1400];
        std::snprintf(line, sizeof line, "%-8s %-9s %-20s %-22s %5.0f s  kills %3d shots %3d hurt %3.0f deaths %d | hp %3.0f rounds %3d shells %2d meds %d %s", verdict,
                      s.what == Step::Go ? "go" : s.what == Step::Take ? "take" : s.what == Step::Through ? "through" : "end", s.room, s.id, took, stats_.kills - was.kills,
                      stats_.shots - was.shots, stats_.damage_taken - was.damage_taken, stats_.deaths - was.deaths, health_, guns_[0].mag + inv_.count_of(I_HANDGUN_AMMO),
                      inv_.has(I_SHOTGUN) ? guns_[1].mag + inv_.count_of(I_SHELLS) : 0, inv_.count_of(I_MED_S) + inv_.count_of(I_MED_M) + inv_.count_of(I_MED_L), why.c_str());
        out << line << "\n";
        out.flush();
        was = stats_;
    };
    bool started = from == nullptr;
    if (std::getenv("DW_ROUTE_HOLD")) settings_.hold_free = true;      // (he holds the button to get free, instead of tapping it)
    for (const Step& s : ROUTE) {
        if (s.aside && !all) continue;
        const int to = room_index(s.room);
        if (!started) {
            if (std::string(from) != s.room) continue;
            started = true;
            inv_.add(I_SHOTGUN, 1);
            inv_.add(I_SHELLS, 12);
            inv_.add(I_HANDGUN_AMMO, 30);
            inv_.add(I_MED_M, 1);
            if (s.what != Step::Take) inv_.add(I_STAFF_PASS, 1);
            const char* in = std::getenv("DW_ROUTE_IN");   // (the same steps, but on from another room)
            const int first = in ? room_index(in) : to;
            const RoomSpec& r = rooms_[size_t(first)];
            Spawn at = r.spawns.begin()->second;
            for (const auto& [name, where] : r.spawns) if (const char* p = std::getenv("DW_ROUTE_SPAWN"); p && name == p) at = where;
            player_ = {at.pos.x, at.pos.z, at.yaw};
            build_storey(r.floor);
            enter_room(first);
            staged_holds_ = std::getenv("DW_ROUTE_KINDS") != nullptr;
            if (const char* p = std::getenv("DW_ROUTE_STAGE")) {      // (him there, and those of the room's Drowned that are up)
                std::istringstream where(p);
                char comma;
                where >> player_.x >> comma >> player_.z;
                player_.x += r.bounds.x0, player_.z += r.bounds.z0;      // (as the room file has them)
                const char* kinds = std::getenv("DW_ROUTE_KINDS");        // (and what each of them is, "124": dw/fights.hpp's number, 4 a crawler)
                for (auto& e : enemies_)
                    if (float ex, ez; e.active && e.room == first && !e.lying && where >> ex >> comma >> ez)
                        e.a.x = ex + r.bounds.x0, e.a.z = ez + r.bounds.z0, e.a.yaw = yaw_towards(e.a.x, e.a.z, player_.x, player_.z), e.hunts = true, e.brain.go(EState::Pursuit), kinds = kinds && *kinds ? (*kinds == '4' ? cut_off(e, R_SHIN_L, {0, 0, 1}), e.damage.off[R_SHIN_L] = true, become_crawler(e) : dress_enemy(e, *kinds - '0'), kinds + 1) : kinds;
            }
        }
        const RoomSpec& room = rooms_[size_t(to)];
        const Interactable* thing = nullptr;
        for (const auto& i : room.interactables) if (i.id == s.id) thing = &i;
        float x = (room.bounds.x0 + room.bounds.x1) / 2, z = (room.bounds.z0 + room.bounds.z1) / 2;
        if (!room.spawns.empty()) x = room.spawns.begin()->second.pos.x, z = room.spawns.begin()->second.pos.z;   // (just inside one of its doors)
        if (thing) x = thing->pos.x, z = thing->pos.z;
        if (room.floor != storey_) { out << "LOST     he's on storey " << storey_ << ", not where " << s.room << " is\n"; ++fails; break; }
        // Where to stand: by the thing, or some way into the room.
        const float start = clock;
        const std::string key = status::WorldState::key(s.room, s.id);
        bool done = false;
        std::string why;
        float stuck = 0, best = 1e9f, wait = 0;
        int died = stats_.deaths;
        for (int f = 0; f < 60 * 240 && !done; ++f) {
            if (clock >= film_to) { if (film) pclose(film); return 0; }
            if (!text_queue_.empty()) { if (f % 12 == 0) press(ACT_CONFIRM); tick(); continue; }
            if (status_.is_open()) { if (f % 12 == 0) press(ACT_CONFIRM); tick(); continue; }
            if (beat_.busy()) { tick(); continue; }
            spent[pmode_ == PMode::Dead ? 5 : pmode_ == PMode::Hurt ? 4 : guns_[gun_].is_reloading() ? 3 : run_t > 0 ? 1 : pmode_ == PMode::Aim ? 2 : 0] += DT;
            if (pmode_ == PMode::Dead) {
                if (stats_.deaths - died > 5) { why = "(killed six times here)"; break; }
                if (death::choosing(dead_t_)) { ++deaths; retry(); go_storey = 1 << 20; }
                tick();
                continue;
            }
            int up = 0, close = 0;
            for (const auto& e : enemies_) if (e.active && !e.brain.dead()) { ++up; close += std::hypot(e.a.x - player_.x, e.a.z - player_.z) < 12; }
            most = std::max(most, up), most_near = std::max(most_near, close);
            switch (s.what) {
                case Step::Go: done = room_ == to && room.bounds.has(player_.x, player_.z); break;
                case Step::Take: done = world_.taken.count(key) > 0; break;
                case Step::Through: {
                    const int past = thing ? room_index(thing->target_room) : -1;
                    done = storey_ != room.floor && (past < 0 || storey_ == rooms_[size_t(past)].floor);
                    break;
                }
                case Step::End: done = end_t_ >= 0; break;
            }
            if (done) break;
            if (storey_ != room.floor) {   // (backed out of another door in a fight: in again)
                ++astray;
                start_beat(s.room, room.spawns.begin()->first);
                tick();
                continue;
            }
            if (std::getenv("DW_ROUTE_TRACE") && f % 60 == 0)      // (where he is, once a second: to see why he got stuck)
                out << TextFormat("   %3d s  %6.2f,%6.2f  %4d steps off (best %.0f) stuck %.1f, %d rounds, hp %.0f\n", f / 60, player_.x - rooms_[size_t(room_)].bounds.x0, player_.z - rooms_[size_t(room_)].bounds.z0,
                                  go.steps(player_.x, player_.z), double(best), double(stuck), guns_[gun_].mag, double(health_));
            if (!calm && fight()) { quiet = 0; tick(); stuck = std::max(0.0f, stuck - DT); continue; }
            quiet += DT;
            if (!calm && loot()) { tick(); continue; }
            if (const int o = 1 - gun_; quiet > 1.5f && !guns_[gun_].is_reloading() && !hero_.changing() && guns_[gun_].mag >= guns_[gun_].spec().mag / 2 && (o == 0 || inv_.has(I_SHOTGUN)) &&
                                        guns_[o].mag < guns_[o].spec().mag / 2 && inv_.count_of(guns_[o].spec().ammo) > 0) press(o ? ACT_WEAPON_2 : ACT_WEAPON_1);   // (fills the other one too, in the quiet: not in the blink one of them is behind a pillar, or he swaps guns on the spot for good)
            if (guns_[gun_].mag < guns_[gun_].spec().mag / 2 && !guns_[gun_].is_reloading() && inv_.count_of(guns_[gun_].spec().ammo) > 0) press(ACT_RELOAD);
            const float d = std::hypot(x - player_.x, z - player_.z);
            const bool there = thing && d < std::min(0.85f, thing->radius * 0.8f);
            if (!walk_to(x, z, there ? 0.5f : 1)) why = "(no way there on the floor)";
            if (thing && d < std::max(1.1f, thing->radius) && room_ == to) {   // at it: the button, and if it's a way through, on
                push(x - player_.x, z - player_.z, 0.5f);
                if ((wait -= DT) <= 0) {
                    bool open = false;
                    if (const int di = s.what == Step::Through ? doorway_of(to, s.id) : -1; di >= 0) {
                        const auto& w = doorways_[size_t(di)];
                        open = leaves_[size_t(di)].passable() || w.passage;
                        const float sgn = w.a == to ? 1.0f : -1.0f;
                        push(w.mid_x() + w.nx * sgn * 1.2f - player_.x, w.mid_z() + w.nz * sgn * 1.2f - player_.z, 1);
                    }
                    if (!open || stuck > 3) { press(ACT_INTERACT); wait = 0.5f; }
                }
            } else {   // a shut door on the way: walking into it opens it; if not, the button
                if (stuck > 1.0f && (wait -= DT) <= 0) { press(ACT_INTERACT); wait = 0.7f; }
            }
            const int left = go.steps(player_.x, player_.z);
            if (float(left) < best - 1) best = float(left), stuck = 0;
            else stuck += DT;
            if (held_by(to, s.id)) stuck = 0;   // (not until it's over)
            if (stuck > 6 && f % 90 < 30) push(std::sin(float(f)), std::cos(float(f)), 1);   // (shake himself loose)
            if (stuck > 25) { if (why.empty()) why = "(stuck)"; break; }
            tick();
        }
        if (!done) {
            char at[160];
            std::snprintf(at, sizeof at, " at %.2f,%.2f in %s (%d steps from it)", player_.x - rooms_[size_t(room_)].bounds.x0, player_.z - rooms_[size_t(room_)].bounds.z0,
                          rooms_[size_t(room_)].id.c_str(), go.steps(player_.x, player_.z));
            why += at;
            for (const Enemy& e : enemies_)
                if (const float d = std::hypot(e.a.x - player_.x, e.a.z - player_.z); d < 9 && !e.brain.dead() && e.active)
                    why += TextFormat("; %s %.1f m off, state %d, hp %.0f, rise %.1f, lying %d, seen %d", e.id.c_str(), d, int(e.brain.state), e.brain.hp, e.rise, int(e.lying), int(sight_clear(player_.x, player_.z, e.a.x, e.a.z)));
            why += TextFormat("; he: mode %d, aims at %d, in the magazine %d", int(pmode_), aim_target_, guns_[gun_].mag);
            ++fails;
        }
        why += TextFormat(" [walks %.0f s, backs off %.0f, aims %.0f, reloads %.0f, hurt %.0f, dead %.0f]", spent[0], spent[1], spent[2], spent[3], spent[4], spent[5]);
        std::fill(std::begin(spent), std::end(spent), 0.0f);
        say_step(s, done ? "OK" : "STUCK", clock - start, why);
        if (!done) {
            if (!s.aside) {   // on from the far side, so one run finds every fault
                if (s.what == Step::Through && thing && !thing->target_room.empty()) { start_beat(thing->target_room, thing->target_spawn); for (int k = 0; k < 240; ++k) tick(); }
                else if (s.what == Step::Take) inv_.add(item_by_key(thing ? thing->item.c_str() : ""), 1);
            }
        }
    }
    if (astray) out << "backed out of a wrong door " << astray << " times\n";
    if (film) pclose(film);
    char tail[400];
    std::snprintf(tail, sizeof tail, "%d failed; %.0f minutes, %d killed, %d deaths, %d shots, %d hits, %d heads, %d limbs, %d grabs (%d shaken off); at most %d up at once, %d within 12 m; a frame's thinking %.2f ms, the longest %.0f, %ld of %ld over 8",
                  fails, clock / 60, stats_.kills, deaths, stats_.shots, stats_.hits, stats_.heads, stats_.limbs, stats_.grabs, stats_.escapes, most, most_near, busy / double(std::max(frames, 1L)), worst, late, frames);
    out << tail << "\n";
    TraceLog(LOG_INFO, "route: %s", tail);
    return fails;
}

}  // namespace dw
