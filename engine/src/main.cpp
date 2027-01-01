// damned_waters/engine/src/main.cpp
// Purpose: entry point. Normal play, or --capture DIR to stage fixed setups
// and save screenshots (used to review the look without playing).
//   ./damned_waters                 play: WASD move, Shift run, Q quick turn, RMB/K aim (W/S: head/legs),
//                                   LMB/J/Space fire, R reload, 1/2/F guns, C/Alt dodge, E kick, L flashlight,
//                                   T tank/modern, F3 debug; Enter after dying to try again
//                                   (it opens on the title screen; --room id starts straight in that room)
//   ./damned_waters --room id --shoottest r.txt   a Drowned at many distances and bearings, a shot at it
//                                   each way players fire; a line per shot in r.txt; exit 3 if any missed
//   ./damned_waters --doortest r.txt              walk up to every door and press the button
//   ./damned_waters --peopletest r.txt            the people in every staged scene, drawn two ways and compared
//   ./damned_waters --room id --wandertest r.txt   the room's Drowned on their own for half a minute:
//                                   who stands, who shuffles about and how far; exit 4 if one ended up in something
//   --flashlight                    start with the flashlight on (also for --capture)
//   ./damned_waters --capture out   stage + screenshot every setup, then exit
//   ./damned_waters --walkthrough r.txt   hold the stick through every doorway and staircase, both
//                                   ways; a line per try in r.txt; exit 2 if he ever turned back
//   ./damned_waters --room proef --still 3.2,2.2,163 out.png [--shot c]
//                                   the survivor standing in a room (x, z, yaw degrees), one frame, then exit;
//                                   DW_ROOT=<dir> reads rooms, plates and audio from another tree
//   ./damned_waters --room id --clip x,z,yaw,mx,my,frames,every out_prefix [--shot c]
//                                   play on from a still with the stick held at (mx, my) for `frames`
//                                   frames, saving every `every`th as out_prefix_NNN.png and logging
//                                   the room, shot and heading of each (reviewing motion: static,
//                                   flicker, a turn at a cut), then exit
//   ./damned_waters --sheet out     studio turnaround of the cast (model review), then exit
//                                   (--only pieter,survivor: just those subjects)
//   ./damned_waters --view survivor,25,10,0.6,0,0.9,30 out.png   one full-resolution studio shot
//                                   (who, orbit, elevation, distance, target x, target height, fov), then exit;
//                                   who: survivor | drowned[N] [@head | @chest | @pelvis | @hand | @face: square
//                                   to the face however the head hangs],
//                                   or a gun, catalogue-lit: m92fs | r870 (see Game::gun_view),
//                                   or a thing from the case the same way: item2 .. item9 (an Item id)
//   ./damned_waters --fitgrips      a tool: fit his hands to both guns as people hold them, write
//                                   src/grips_fitted.inc, then exit
//   ./damned_waters --fitpistol     a tool: fit the pistol in both hands (aiming: the right arm and
//                                   wrist, the head; at the low ready and running: the arms; the left
//                                   hand goes on by IK), print it for the pose tables, exit
//   ./damned_waters --fit870        a tool: fit the hold on the 870 (aim, low ready, reload: arms,
//                                   wrists and the turn of his back; aiming, also his head and lean,
//                                   the cheek down on the stock), print it for the pose tables, exit
//   ./damned_waters --clearance     a tool: play each way he carries a gun (standing, walking, running,
//                                   raising it and lowering it) and each reload through and print, step
//                                   by step, how deep his arms, hands and gun go into his body (and each
//                                   other), his wrists, and where his trigger finger is
//   ./damned_waters --fitreload     a tool: fit where the pistol is brought in to reload (least wrist
//                                   strain, nothing through anything), print it, exit
//   ./damned_waters --frames 600    auto-exit (smoke tests)
#include <raylib.h>
#include <rlgl.h>
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <sstream>
#include <string>
#include <vector>

#include "dw/character.hpp"
#include "dw/flow.hpp"
#include "dw/room_spec.hpp"
#include "dw/telemetry.hpp"
#include "game.hpp"

int main(int argc, char** argv) {
    std::string doors, route, grab, people, capture, sheet, only, view, view_png, room = "gang", still, still_png, cast, script, shot, walk, clip, clip_out, shoot, wander, motion, film;
    bool shamble = false;
    long max_frames = -1;
    int win_w = dw::Game::W, win_h = dw::Game::H;
    bool chose_room = false;
    for (int i = 1; i + 1 < argc; ++i) {
        std::string a = argv[i];
        if (a == "--capture") capture = argv[++i];
        else if (a == "--walkthrough") walk = argv[++i];
        else if (a == "--shoottest") shoot = argv[++i];
        else if (a == "--wandertest") wander = argv[++i];
        else if (a == "--doortest") doors = argv[++i];
        else if (a == "--routetest") route = argv[++i];
        else if (a == "--grabtest") grab = argv[++i];
        else if (a == "--shambletest") grab = argv[++i], shamble = true;
        else if (a == "--peopletest") people = argv[++i];
        else if (a == "--sheet") sheet = argv[++i];
        else if (a == "--film") film = argv[++i];       // a tool: the same routine filmed (tools/dev/film_him.sh)
        else if (a == "--motion") motion = argv[++i];   // a tool: how fluid he is (tools/dev/motion_report.py reads it)
        else if (a == "--only") only = argv[++i];
        else if (a == "--view" && i + 2 < argc) { view = argv[++i]; view_png = argv[++i]; }
        else if (a == "--room") { room = argv[++i]; chose_room = true; }
        else if (a == "--still" && i + 2 < argc) { still = argv[++i]; still_png = argv[++i]; }
        else if (a == "--script" && i + 1 < argc) script = argv[++i];
        else if (a == "--clip" && i + 2 < argc) { clip = argv[++i]; clip_out = argv[++i]; }
        else if (a == "--cast") cast = argv[++i];   // (who else is in a still: "aim;drowned:x,z,yaw,who")
        else if (a == "--shot") shot = argv[++i];
        else if (a == "--size") std::sscanf(argv[++i], "%dx%d", &win_w, &win_h);   // (the window: --size 1920x1080)
        else if (a == "--frames") max_frames = std::stol(argv[++i]);
    }
    bool flashlight = false, fit870 = false, fitgrips = false, fitpistol = false, fitcarry = false, clear = false, fitreload = false;
    for (int i = 1; i < argc; ++i) {
        flashlight = flashlight || std::string(argv[i]) == "--flashlight";
        fit870 = fit870 || std::string(argv[i]) == "--fit870";   // a tool: fit the shotgun hold, print it, exit
        fitgrips = fitgrips || std::string(argv[i]) == "--fitgrips";   // a tool: fit the hands to the guns, write them, exit
        fitpistol = fitpistol || std::string(argv[i]) == "--fitpistol";
        fitcarry = fitcarry || std::string(argv[i]) == "--fitcarry";   // a tool: fit a carry (DW_CARRY="gun x y z yaw pitch cant turned bent speed swing"), print it, exit
        clear = clear || std::string(argv[i]) == "--clearance";   // a tool: play the reloads through, say what goes through what, exit
        fitreload = fitreload || std::string(argv[i]) == "--fitreload";   // a tool: fit where the pistol goes to reload, print it, exit
    }
    SetConfigFlags(FLAG_VSYNC_HINT | FLAG_WINDOW_RESIZABLE);
    InitWindow(std::max(win_w, 320), std::max(win_h, 180), "Damned Waters");
    SetExitKey(KEY_NULL);   // Esc pauses (the menu has Quit)
    SetTargetFPS(60);
    dw::Telemetry tel(std::string(GetApplicationDirectory()) + "damned_waters.db");
    tel.begin(!view.empty() ? "view" : !sheet.empty() ? "sheet" : !route.empty() ? "route" : !walk.empty() ? "walkthrough" : capture.empty() ? "play" : "capture", room);
    dw::Game game;
    game.flashlight = flashlight;
    game.settings_path = std::string(GetApplicationDirectory()) + "damned_waters.db";   // the options live next to the telemetry
    if (!game.init(room)) {
        tel.end("init_failed", 0, 0, 0);
        CloseWindow();
        return 1;
    }
    double start = GetTime(), worst = 0;
    long frames = 0;
    int status = 0;
    if (!doors.empty()) {   // walk up to every door and press the button: non-zero if one didn't answer
        status = game.doortest(doors) > 0 ? 5 : 0;
    } else if (!grab.empty()) {   // a Drowned takes hold of him: both bodies measured through it
        status = (shamble ? game.shambletest(grab) : game.grabtest(grab)) > 0 ? 7 : 0;
    } else if (!route.empty()) {   // play it from the first room to the last: non-zero if he never got there
        status = game.routetest(route) > 0 ? 6 : 0;
    } else if (!people.empty()) {
        status = game.people_test(people) > 0 ? 6 : 0;
    } else if (!wander.empty()) {
        status = game.wandertest(wander, room) > 0 ? 4 : 0;
    } else if (!shoot.empty()) {
        status = game.shoottest(shoot, room) > 0 ? 3 : 0;
    } else if (!walk.empty()) {   // a held stick through every doorway and staircase: non-zero if he ever turned back
        status = game.walkthrough(walk) > 0 ? 2 : 0;
    } else if (fitreload) {
        dw::Character c = dw::Character::make(dw::Kind::Survivor);
        TraceLog(LOG_INFO, "FITRELOAD%s", c.fit_reload().c_str());
        c.unload();
    } else if (clear) {
        dw::Character c = dw::Character::make(dw::Kind::Survivor);
        const char* part = std::getenv("DW_CLEAR_ONLY");   // (stance or reload: just that half)
        if (!part || std::string(part) == "stance") TraceLog(LOG_INFO, "CLEARANCE (carrying the guns)%s", c.stance_clearance().c_str());
        if (!part || std::string(part) == "reload") TraceLog(LOG_INFO, "CLEARANCE (the reloads)%s", c.reload_clearance().c_str());
        c.unload();
    } else if (fitgrips) {
        dw::Character c = dw::Character::make(dw::Kind::Survivor);
        TraceLog(LOG_INFO, "FITGRIPS\n%s", c.fit_grips(dw::repo_root() + "/engine/src/grips_fitted.inc").c_str());
        c.unload();
    } else if (!film.empty()) {
        if (!game.studio_film(film)) TraceLog(LOG_ERROR, "couldn't write %s", film.c_str());
    } else if (!motion.empty()) {
        dw::Character c = dw::Character::make(dw::Kind::Survivor);
        if (!c.write_motion(motion)) TraceLog(LOG_ERROR, "couldn't write %s", motion.c_str());
        c.unload();
    } else if (fitcarry) {
        dw::Character c = dw::Character::make(dw::Kind::Survivor);
        std::stringstream all(std::getenv("DW_CARRY") ? std::getenv("DW_CARRY") : "");      // (several: ; between them)
        for (std::string one; std::getline(all, one, ';');) {
            dw::Character::CarryFit f;
            std::sscanf(one.c_str(), "%d %f %f %f %f %f %f %f %f %f %f", &f.gun, &f.at.x, &f.at.y, &f.at.z, &f.yaw, &f.pitch, &f.cant, &f.turned, &f.bent, &f.speed, &f.swing);
            f.pose = f.speed > 2.6f ? dw::Pose::Run : f.speed > 0.1f ? dw::Pose::Walk : dw::Pose::Idle;
            TraceLog(LOG_INFO, "FITCARRY %s\n%s", one.c_str(), c.fit_carry(f).c_str());
        }
        c.unload();
    } else if (fitpistol) {
        dw::Character c = dw::Character::make(dw::Kind::Survivor);
        dw::Character::PistolFit aim, low, run;
        // The low ready, standing and walking: the gun low in front of him on his middle line, between
        // his belly and the bottom of his chest, the muzzle at the floor 1.5 to 2 m ahead.
        low.sights = false;
        low.grip_at = {0.02f, -0.30f, -0.48f};
        low.grip_band = {0.04f, 0.06f, 0.1f};
        low.floor_near = 1.5f;
        low.floor_far = 2.0f;
        low.pose = dw::Pose::Idle;
        // Running: the low ready still, on his running body (leaning into it), the gun pulled in a
        // little and the muzzle at the floor a little nearer. (Pulled in close to his chest, a
        // compressed ready, this rig's one-piece palm would bend the wrists past 55 degrees.)
        run.sights = false;
        run.grip_at = {0.02f, -0.30f, -0.46f};
        run.grip_band = {0.04f, 0.06f, 0.08f};
        run.floor_near = 1.3f;
        run.floor_far = 1.8f;
        run.pose = dw::Pose::Run;
        const char* only = std::getenv("DW_FIT_ONLY");   // (aim, low or run: just that one)
        auto want = [only](const char* id) { return !only || std::string(only) == id; };
        if (want("aim")) TraceLog(LOG_INFO, "FIT pistol aim %s", c.fit_pistol(aim).c_str());
        if (want("low")) TraceLog(LOG_INFO, "FIT pistol low ready %s", c.fit_pistol(low).c_str());
        if (want("run")) TraceLog(LOG_INFO, "FIT pistol running %s", c.fit_pistol(run).c_str());
        c.unload();
    } else if (fit870) {
        dw::Character c = dw::Character::make(dw::Kind::Survivor);
        dw::Character::ShotgunFit aim, low, reload;
        // Aiming: the pad in the shoulder pocket against his coat, pressing it a few millimetres,
        // not through it (measured against the coat's own skin). The pocket is where the pad comes
        // to rest on the coat with the cheek on the comb: just inboard of the shoulder, toward the
        // collarbone. The wrists as cared for as at the low ready.
        aim.pad_press = 0.008f;
        aim.pocket = {-0.075f, 0.015f, -0.167f};
        aim.wrist_easy = 60;
        if (const char* e = std::getenv("DW_870_AIM"))   // (trying others: pocket xyz, the press)
            std::sscanf(e, "%f,%f,%f,%f", &aim.pocket.x, &aim.pocket.y, &aim.pocket.z, &aim.pad_press);
        // The low ready: the muzzle 35 degrees down, the butt dropped from the shoulder pocket to just
        // under it, on the chest by the armpit (pinned in the pocket, the right wrist would have to
        // turn round it, past what wrists do).
        low.aim = {0, -0.574f, -0.819f};
        low.pocket = {-0.03f, -0.14f, -0.17f};
        low.cheek = false;
        low.wrist_easy = 60;               // (carried a long time: the wrists no more strained than aiming)
        low.turn_as_aim = true;            // (bladed as he aims: raising it is the arms alone)
        low.pose = dw::Pose::Idle;          // carried like this while he stands, walks and runs
        if (const char* e = std::getenv("DW_870_LOW"))   // (trying others: aim xyz, pocket xyz)
            std::sscanf(e, "%f,%f,%f,%f,%f,%f", &low.aim.x, &low.aim.y, &low.aim.z, &low.pocket.x, &low.pocket.y, &low.pocket.z);
        reload.aim = {0, 0.2f, -0.98f};   // loading: under the armpit, muzzle up a little, left hand at the port
        reload.pocket = {0.0f, -0.2f, 0.02f};
        reload.left = {0, -0.2447f, -0.0068f};
        reload.cheek = false;
        if (const char* e = std::getenv("DW_870_RELOAD"))   // (trying others: aim xyz, pocket xyz)
            std::sscanf(e, "%f,%f,%f,%f,%f,%f", &reload.aim.x, &reload.aim.y, &reload.aim.z, &reload.pocket.x, &reload.pocket.y, &reload.pocket.z);
        reload.pose = dw::Pose::Reload;
        const char* only = std::getenv("DW_FIT_ONLY");   // (aim, low or reload: just that one)
        auto want = [only](const char* id) { return !only || std::string(only) == id; };
        if (want("aim")) TraceLog(LOG_INFO, "FIT aim %s", c.fit_shotgun(aim).c_str());
        if (want("low")) TraceLog(LOG_INFO, "FIT low ready %s", c.fit_shotgun(low).c_str());
        if (want("reload")) TraceLog(LOG_INFO, "FIT reload %s", c.fit_shotgun(reload).c_str());
        c.unload();
    } else if (!clip.empty()) {   // a still, then played on with the stick held: a frame every so often
        float x = 0, z = 0, yaw = 0, mx = 0, my = 0;
        int n = 0, every = 1;
        if (std::sscanf(clip.c_str(), "%f,%f,%f,%f,%f,%d,%d", &x, &z, &yaw, &mx, &my, &n, &every) == 7) {
            game.pose_still(x, z, yaw, shot);
            if (!cast.empty()) game.cast_still(cast);
            struct Beat { float until = 0; Vector2 stick{}; bool run = false, aim = false, sneak = false; int press = -1; };
            std::vector<Beat> beats;
            std::stringstream list(script);
            float total = 0;
            for (std::string b; std::getline(list, b, ';');) {
                Beat q;
                float secs = 0;
                std::sscanf(b.c_str(), "%f:%f,%f", &secs, &q.stick.x, &q.stick.y);
                auto has = [&](const char* w) { return b.find(w) != std::string::npos; };
                q.run = has("run"), q.aim = has("aim"), q.sneak = has("sneak");
                q.press = has("fire") ? int(dw::ACT_FIRE) : has("reload") ? int(dw::ACT_RELOAD) : has("dodge") ? int(dw::ACT_DODGE) : has("kick") ? int(dw::ACT_KICK) : has("pistol") ? int(dw::ACT_WEAPON_1) : has("shotgun") ? int(dw::ACT_WEAPON_2) : -1;
                q.until = total += secs;
                beats.push_back(q);
            }
            size_t beat = 0;
            bool pressed = false;
            for (int f = 0; f < n; ++f) {
                if (beats.empty()) game.hold_stick({mx, my});
                else {
                    while (beat + 1 < beats.size() && float(f) / 60 >= beats[beat].until) ++beat, pressed = false;
                    const Beat& q = beats[beat];
                    game.hands(q.stick, q.run, q.aim, q.sneak, pressed ? -1 : q.press);      // (pressed once, as its beat begins)
                    pressed = true;
                }
                game.update(1.0f / 60);
                game.render();
                BeginDrawing();
                game.present();
                if (f % std::max(every, 1) == 0) {
                    rlDrawRenderBatchActive();
                    Image img = LoadImageFromScreen();
                    ExportImage(img, TextFormat("%s_%03d.png", clip_out.c_str(), f / std::max(every, 1)));
                    UnloadImage(img);
                    TraceLog(LOG_INFO, "CLIP %03d %s", f / std::max(every, 1), game.where().c_str());
                }
                EndDrawing();
            }
        } else {
            TraceLog(LOG_ERROR, "bad --clip spec: %s (want x,z,yaw,mx,my,frames,every)", clip.c_str());
        }
    } else if (!still.empty()) {   // the survivor standing in a room: --still x,z,yaw out.png [--shot id]
        float x = 0, z = 0, yaw = 0;
        if (std::sscanf(still.c_str(), "%f,%f,%f", &x, &z, &yaw) == 3) {
            game.pose_still(x, z, yaw, shot);
            if (!cast.empty()) game.cast_still(cast);
            for (int warm = 0; warm < 2; ++warm) {
                game.render();
                BeginDrawing();
                game.present();
                if (warm == 1) {
                    rlDrawRenderBatchActive();
                    Image img = LoadImageFromScreen();
                    ExportImage(img, still_png.c_str());
                    UnloadImage(img);
                }
                EndDrawing();
            }
        } else {
            TraceLog(LOG_ERROR, "bad --still spec: %s (want x,z,yaw)", still.c_str());
        }
    } else if (!view.empty()) {
        if (!game.studio_view(view, view_png)) TraceLog(LOG_ERROR, "bad --view spec: %s", view.c_str());
    } else if (!sheet.empty()) {
        game.model_sheet(sheet, only);
    } else if (!capture.empty()) {
        for (int i = 0; i < game.capture_count(); ++i) {
            std::string name = game.stage(i);
            for (int warm = 0; warm < 2; ++warm) {   // first frame after a cut can be stale on some drivers
                game.render();
                BeginDrawing();
                game.present();
                if (warm == 1) {
                    rlDrawRenderBatchActive();   // text and overlays are batched: draw them before reading the screen
                    Image img = LoadImageFromScreen();
                    ExportImage(img, (capture + "/" + name + ".png").c_str());
                    UnloadImage(img);
                }
                EndDrawing();
            }
            TraceLog(LOG_INFO, "captured %s", name.c_str());
        }
    } else {
        if (!chose_room) game.open_title();
        // DW_PLAY_TRACE=<file>: a line a frame of where he is, so a tool that presses real keys
        // (tools/dev/play_keys.py) can see what its presses did.
        std::FILE* trace = std::getenv("DW_PLAY_TRACE") ? std::fopen(std::getenv("DW_PLAY_TRACE"), "w") : nullptr;
        double played = 0;
        // The screen sets the pace, and nothing else: raylib's own timer beside it (SetTargetFPS) waits a second time, and drops or doubles
        // a frame now and then. Only where the driver doesn't wait for the screen does the timer take over, at the screen's own rate.
        const int hz = std::clamp(GetMonitorRefreshRate(GetCurrentMonitor()), 30, 360);
        SetTargetFPS(0);
        int seen = 0, early = 0;
        while (!WindowShouldClose() && !game.quit_requested()) {
            if (seen < 90 && ++seen > 30 && GetFrameTime() * float(hz) < 0.6f && ++early == 30) SetTargetFPS(hz);
            const float dt = std::min(dw::flow::steady(GetFrameTime(), float(hz)), 1.0f / 20.0f);
            worst = std::max(worst, double(GetFrameTime()) * 1000.0);
            game.pace(GetFrameTime());
            game.update(dt);
            game.render();
            BeginDrawing();
            game.present();
            EndDrawing();
            if (trace) { std::fprintf(trace, "%.3f %s\n", played += dt, game.trace_line().c_str()); std::fflush(trace); }
            if (max_frames > 0 && ++frames >= max_frames) break;
        }
        if (trace) std::fclose(trace);
    }
    tel.end(status ? "failed" : "clean", GetTime() - start, frames, worst);
    game.shutdown();
    CloseWindow();
    return status;
}
