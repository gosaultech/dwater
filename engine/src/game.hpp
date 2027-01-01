// damned_waters/engine/src/game.hpp
// Purpose: the house, room by room: pre-rendered plates with depth, fixed camera cuts, the survivor
// and the Drowned. Rooms on a storey share one floor plan (house.hpp): he walks from one into the
// next through doors he pushes open (doors.hpp), no loading screen; a change of storey is a short
// beat in the dark (transition.hpp). Controller-first (input.hpp: Type A/B/C layouts, keyboard and mouse alongside).
// Survival-horror combat with skill in it (game_combat.cpp): lock-on aim with the right stick as a
// cursor over the body, the M92FS and the Remington 870, a counter kick and a perfect dodge;
// RE2-Remake-style gore; no HUD (the survivor's limp tells you how hurt he is); a pause menu with
// the options. The story moves on flags: taking the cellar key brings a bang at the front door
// and two more Drowned into the hall.
#ifndef DW_GAME_HPP
#define DW_GAME_HPP
#include <raylib.h>
#include <initializer_list>
#include <map>
#include <string>
#include <vector>
#include "audio.hpp"
#include "dw/character.hpp"
#include "dw/combat.hpp"
#include "dw/controls.hpp"
#include "dw/core.hpp"
#include "dw/detail.hpp"
#include "dw/doors.hpp"
#include "dw/framing.hpp"
#include "dw/people.hpp"
#include "dw/fxlive.hpp"
#include "dw/house.hpp"
#include "dw/rain.hpp"
#include "dw/room_spec.hpp"
#include "dw/settings.hpp"
#include "dw/status.hpp"
#include "dw/holds.hpp"
#include "dw/way.hpp"
#include "dw/streaming.hpp"
#include "dw/title.hpp"
#include "dw/transition.hpp"
#include "dw/world_map.hpp"
#include "effects.hpp"
#include "input.hpp"
#include "plates.hpp"

namespace dw {

struct Actor { float x = 0, z = 0, yaw = 0, speed = 0; Pose pose = Pose::Idle; };

// One Drowned: its body, where it is, its mind and what's been shot off it.
struct Enemy {
    std::string id;
    std::string key;              // "room/id": what the world remembers it by
    int room = -1;                // the room it's in now (index into Game::rooms_)
    int variant = 0;
    Character body;
    Actor a;
    EnemyBrain brain;
    BodyDamage damage;
    bool active = false;          // in the room (the second wave waits behind the front door)
    float owed = 0;               // s of movement it still has to make up (out of the picture it moves in bigger steps)
    float gurgle = 3, dead_t = 0, push_x = 0, push_z = 0;
    // Its sounds (game_sound.cpp): its voice, its feet, its fall, its arms as it crawls, and how much of
    // the house is between it and him (0..1).
    snd::Throat throat;
    snd::Foot feet[2];
    snd::Fall fall;
    snd::Reach reach_out[2];
    float muffle = 0, since_step = 1;
    grab::Counter thrown_by = grab::Counter::Headbutt;
    bool takes_hold = false;      // this time it comes to take hold of him, not to hit him
    float thrown = -1;            // s since he threw it off him (-1: he hasn't; dw/grab.hpp)
    float stumble = 0;            // overbalanced by a perfect dodge: its lunge still carrying it on
    Impact impact;                // the force of the shots it has taken (core.hpp): enough of it drives it back
    bool wanders = false;         // on its own, it shuffles about where it was left (core.hpp, Wander); else it stands
    Wander wander;
    Wedge wedge;                  // hunting him and getting nowhere: round whatever it is
    float last_x = 0, last_z = 0; // where it stood last frame (a wanderer stuck against something gives up)
    float speed = 0.85f, turn = 2.2f, reach = 1.7f, bite = 20;     // m/s, rad/s, m, and what a lunge takes off him
    bool pooled = false;          // blood has started spreading under it
    bool heard = false;           // a noise reached it this frame (a shot, a footstep)
    bool crawling = false;        // lost a leg: down on the floor for good
    bool submerged = false;       // under the water, waiting ("emerge" in the room file)
    bool lying = false;           // laid out on the floor among the dead, waiting ("lying" in the room file)
    float rise = -1;              // rising out of it: 0..1 (-1: not rising)
    float heard_t = 0;            // remembers a noise for a moment (keeps it on his trail through the house)
    float bang_t = 0;             // at a shut door: how long it has been beating on it
    std::string wake_flag;        // waits for this flag (requires_flag)
    int breed = 0;                // what kind it is (dw/fights.hpp)
    int fight = -1, wave = 0;     // the fight it belongs to (Game::fights_) and when it comes
    bool waiting = false;         // ... and it hasn't yet
    float come_t = -1;            // s it has been looking for a way in that he can't see (-1: it isn't coming yet)
    bool hunts = false;           // it came for him: it knows where he is
};

// The survivor's fighting state.
enum class PMode { Normal, Aim, QuickTurn, Dodge, Kick, Hurt, Dead, Grabbed };

class Game {
public:
    static constexpr int W = 1280, H = 720;   // plates are 16:9 at this aspect
    bool init(const std::string& room_id);
    // DW_STREAM_REPORT: how many plates are resident (for the tests of streaming by hand).
    int resident_rooms() const;
    void shutdown();
    void update(float dt);          // input, AI, animation
    void render();                  // scene -> offscreen target
    void pace(float dt);            // how long the last frame took: a slow machine draws the people with fewer samples
    void present() const;           // post-process to the window + HUD
    int capture_count() const { return 97; }
    std::string stage(int i);       // pose a capture setup; returns its name
    int people_test(const std::string& path);   // each setup's people drawn straight in and by the canvas: the same ones, in the same places
    // A still of the room (--still): the survivor standing at (x, z) facing yaw (degrees), no
    // Drowned, seen from `shot` (empty: whichever shot covers him). Render and present after.
    void pose_still(float x, float z, float yaw_deg, const std::string& shot);
    // Extra people for a still ("aim": him with the pistol up; "drowned:x,z,yaw[,who[,pose]]", world metres).
    void cast_still(const std::string& cast);
    // (--clip --script: play on by a script, "0.8:0,1,run;0.5:1,0,aim;0.1:0,0,aim,fire": seconds, the stick, what's held or pressed)
    void hands(Vector2 stick, bool run, bool aim, bool sneak, int press) { staged_in_ = stick, staged_run_ = run, staged_aim_ = aim, staged_sneak_ = sneak, staged_hit_ = press; }
    void hold_stick(Vector2 m) { staged_in_ = m; }   // (--clip: play on with the stick held, as captures do)
    std::string trace_line() const;   // one frame, for tools/dev/play_keys.py
    std::string where() const;                        // (--clip: the room, the shot and his heading, for the log)
    // The walk-through (game_walk.cpp): the stick held through every doorway and staircase, both
    // ways, walking and running; a line per try in `report`. Returns how many went wrong.
    int walkthrough(const std::string& report);
    int shambletest(const std::string& report);  // (game_shamble.cpp) a row of them put through their paces
    int grabtest(const std::string& report);     // (game_grab.cpp) the hands on him, the bodies out of each other, the feet down
    int shoottest(const std::string& report, const std::string& room);   // (game_shoot.cpp) shots that miss a Drowned in plain sight
    int wandertest(const std::string& report, const std::string& room);  // (game_shoot.cpp) the Drowned on their own for half a minute
    bool wander_clear_of_doors(int room, float x, float z, float px, float pz) const;   // (game_combat.cpp)
    int routetest(const std::string& report);   // (game_route.cpp) the whole game played by itself, first room to last
    int doortest(const std::string& report);   // (game_walk.cpp) walk up to every door and press the button
    // Studio turnaround of the cast (no room): body and head from several angles -> PNGs in dir.
    // only: a comma-separated list of subjects to render (empty: all).
    void model_sheet(const std::string& dir, const std::string& only = "");
    // One full-resolution studio shot, for close inspection. spec = "who,orbit_deg,elev_deg,dist,target_x,target_y,fovy"
    // (who: survivor | drowned[N], optionally @head, @chest or @pelvis); the camera orbits the point
    // (target_x, target_y, 0), or that joint offset by (target_x, target_y).
    bool studio_film(const std::string& path);
    bool studio_view(const std::string& spec, const std::string& png);
    // who: m92fs | r870, a gun on its own, side-on and catalogue-lit; opts: /slide=1 (worked back),
    // /roll=deg, /bg=dark, /synthetic (the 870 in black synthetic), /obj=stem (write the meshes out)
    bool gun_view(const std::string& who, const std::string& opts, float orbit, float elev, float dist, float tx, float ty,
                  float fovy, const std::string& png);
    bool debug = false;
    bool flashlight = false;   // L1 / L: the flashlight on his strap (a spot on the characters and on the painted room)
    std::string settings_path; // the SQLite database the options live in (set before init)
    bool quit_requested() const { return quit_; }
    // The title screen: play opens on it, and the route's end comes back to it. Time stands still
    // under it; New Game starts him fresh in the first room.
    void open_title();
    // What happened in the fight, for the telemetry database.
    struct Stats {
        int shots = 0, hits = 0, kills = 0, limbs = 0, heads = 0, kicks = 0, counters = 0, dodges = 0, perfect_dodges = 0, deaths = 0, grabs = 0, escapes = 0;
        float damage_taken = 0;
    };
    const Stats& stats() const { return stats_; }

private:
    // Real shadows from up to two lights at a time: each light gets a depth map of the characters
    // seen from it; the character shader reads it for self-shadowing, the plate shader for shadows
    // cast onto the painted room. The muzzle flash and the flashlight (lights the painting never
    // saw) come first while they're on; then the room's lamps that light the characters most.
    struct ShadowMap {
        RenderTexture2D rt{};           // depth only
        Matrix vp = MatrixIdentity();   // world -> the light's clip space
        int light = -1;                 // index into the light arrays, -1 = unused this frame
        int dyn = -1;                   // which light the painting never saw (0 flash, 1 flashlight), -1: a room lamp
    };
    static constexpr int SHADOW_RES = 1024;
    void init_shadows();
    // casters: everyone, for the room's lamps; gun_lit: the Drowned, for the flash and the
    // flashlight (they sit on the survivor, so they don't shadow him).
    void render_shadows(const std::vector<const Character*>& casters, const std::vector<const Character*>& gun_lit = {});
    void shadow_pass(int k, const Camera3D& from, double near_d, double far_d, const std::vector<const Character*>& casters);
    void bind_shadows();                // shadow uniforms for the character and plate shaders
    void bind_detail();                 // the detail maps, onto their texture units

    void cut_to(const std::string& id);
    void update_view(float dt);                     // the window over the background follows him (dw/framing.hpp)
    framing::Lens lens() const;                     // the shot's camera, as the window sees it
    float shot_zoom(const std::string& id);         // the zoom a shot starts from (his typical size in it)
    float shot_least(const std::string& id) const;  // how small he may be in it
    void upload_lights();
    void upload_studio_lights(Vector3 at = {}, float turn = 0);      // (round someone who isn't in the middle of it, or has turned)
    void set_lights(const Vector4* pos, const Vector4* col, const Vector4* dir, int n);   // uploads and remembers them
    void move_player(float dt, Vector2 in, float speed_scale);   // walking and running
    void walk_him(float dt);                                      // as far as his weight carries him and the walls let him
    void collide(float& x, float& z, float r) const;
    void animate(float dt);
    // Combat (game_combat.cpp).
    void reset_fight();                          // a fresh start: full health, guns loaded, the first Drowned waiting
    void update_player(float dt);
    // A Drowned with its hands on him (game_grab.cpp; the rules and the movements: dw/grab.hpp).
    bool grab_him(int i);                        // it lands its hands on him (false: it can't, now)
    void update_grabbed(float dt);               // ... and he fights it off (PMode::Grabbed)
    void let_go();
    bool will_hold(const Enemy& e);              // as it starts at him: to take hold of him, or (the big ones, a crawler) to hit him
    bool grabs(const Enemy& e) const;            // this kind takes hold, rather than bite and back off
    void shape_grab(Enemy* e, float dt);                   // before a body is animated: what shape it is in, where its palms go (nullptr: his)
    void draw_struggle() const;
    grab::Grab grab_;
    grab::Seek seek_;                            // its mouth after his neck
    float strike_ = 0;                           // how high its neck was as he went for its face
    int grab_last_ = 0;                          // how he got out of the last one
    float grab_breath_ = 0, grab_grunt_ = 0;     // s to his next breath, and until he may grunt again
    bool grab_in_ = false;
    int grab_foe_ = -1;
    grab::Snug snug_;
    Vector3 hurl_{};                             // m/s, over the floor: thrown by the Canal Prince
    bool grab_landed_ = false;
    float grab_rest_ = 0, grab_side_ = 1, grab_push_ = 0, grab_zoom_ = 1.22f, push_was_ = 1;
    void update_enemies(float dt);
    void enter_aim();
    void aim(float dt);
    void switch_target(int dir);                 // a flick (or the wheel): the next Drowned that way on screen
    void fire();
    void reload();
    void switch_gun(int g);
    void put_away();                      // his hands empty, until he takes a gun out again (switch_gun)
    void load_shell(bool first_into_empty);      // the 870: one shell went into the tube
    void work_actions(float dt);                 // the 870's pump and the M92FS's slide, and the brass they throw
    void reload_hands();                         // the hands through a reload (reload.hpp), and what they drop and click home
    bool common_actions();                       // dodge, reload, weapon buttons: true if a dodge took over
    void start_dodge(Vector2 in);
    bool try_kick();                             // what's in front of him: a counter, a kick, or a whiff
    void perfect_dodge_on(Enemy& e);
    int kickable() const;
    void hurt_player(float dmg, float from_x, float from_z);
    void cut_off(Enemy& e, int region, Vector3 dir);   // a part of it comes away: the piece falls, blood
    float wall_hit(Vector3 from, Vector3 dir, float range) const;   // how far a shot flies before a wall (or range)
    void noise(float x, float z, float radius);   // every Drowned in earshot hears it
    void set_pmode(PMode m) { pmode_ = m; pmode_t_ = 0; }
    bool aim_held() const;
    bool fire_pressed() const;
    Vector3 aim_point(const Enemy& e) const;     // where on the target the gun points (W: the head, S: a leg)
    Vector3 shot_dir() const;                    // the way a shot flies (before any spread)
    float aim_yaw(Vector3 at) const;             // the way he faces to put the gun on it
    bool on_target() const;                      // the gun is on the locked Drowned
    void kill_enemy(Enemy& e);
    void become_crawler(Enemy& e);
    Vector3 ear() const { return {player_.x, 1.6f, player_.z}; }
    Vector3 ear_right() const;                   // the screen's right: sounds pan the way the camera sees them
    // Sound (game_sound.cpp).
    void say(Enemy& e, snd::Cue cue);            // a Drowned's voice
    void his_voice(const char* event);
    void impact(Vector3 at, const char* event);  // a hit, at the wound
    void missed(Vector3 from, Vector3 dir, float range);   // a round into the wall, the floor or the water
    void landings();                             // brass, hulls, magazines, pieces, where they fall
    void stair_step();
    void foley(float dt);                        // feet, falls, breath, triggers and voices, off the bodies as posed
    float frand() { rng_ ^= rng_ << 13; rng_ ^= rng_ >> 17; rng_ ^= rng_ << 5; return float(rng_ & 0xFFFFFF) / 16777215.0f; }

    // The status screen (status_view.cpp) and what lies about in the room to be picked up, read or
    // looked at (game_world.cpp). Time stands still while either has the screen.
    struct Loot { std::string key; int item = I_NONE, count = 0; Vector3 pos{}; int dropped = -1; };   // still lying here
    struct NoteRead { std::string key, title, text; };
    void init_status();
    void unload_status();
    void reset_world();                          // a fresh start (and after dying): nothing taken, nothing read
    void refresh_loot();                         // this storey's pickups, as the world remembers them
    bool interact();                             // Cross with nothing to kick: whatever he's facing, close enough
    int loot_in_reach() const;                   // the pickup he's facing (-1: none)
    std::pair<int, int> spot_in_reach() const;   // the interactable he's facing: (room, index), room -1: none
    void update_status(float dt);
    void apply(const status::Command& c);
    status::Pad status_pad() const;
    void render_status();                        // the preview, his figure and the screen, into ui_rt_
    void draw_status_ui();
    void draw_loot();                            // in the 3D pass: what lies in the room, and its glint
    void draw_text_box() const;                  // a line of text at the bottom (present)
    void draw_glints() const;                    // the glint that marks each pickup (present)
    void draw_death() const;                     // YOU DIED, and the choice after it (present; death.hpp times it)
    void draw_end() const;                       // the route's end: the dark, the title, to be continued
    void draw_glyph(float x, float y, int which, const char* label, float size) const;   // a button, as this pad shows it
    float draw_hint(float x, float y, int which, const char* what) const;
    void draw_choose(float alpha, const char* what) const;   // the confirm button and what it does, centred at the foot
    void show_text(const std::string& text);     // shown at the bottom, time stopped until it's read
    void notice(const std::string& s) { notice_ = s; notice_t_ = 3.0f; }

    void update_title(float dt);
    void draw_title() const;

    // The pause menu (time stands still) with the options, saved to the database.
    void update_menu();
    void draw_menu() const;
    void save_settings() const { if (!settings_path.empty()) settings_.save(settings_path); }

    // The house (game_house.cpp): every room, moved to where it lies; the one he's in; its storey's
    // walls, doorways and door leaves; the plates around him; the beat between storeys.
    bool load_house(const std::string& start_room);
    void build_storey(int storey);                  // colliders, sight walls, enemies and loot for that floor
    void enter_room(int r);                         // he's stepped into room r (seamless): its shots, lights, sound
    void stream_plates();                           // the plates of the shots near him, decoded in the background (dw/streaming.hpp)
    int room_index(const std::string& id) const;
    Vector2 push_way() const;
    void update_doors(float dt, Vector2 want, float tilt);   // pushing, leaning, peeking, the stairs
    bool use_door(int room, const Interactable& it);  // Cross at a door: unlock, open, shut, or the stairs
    int doorway_of(int room, const std::string& door_id) const;
    void start_beat(const std::string& room, const std::string& spawn);
    void finish_beat();
    void set_flag(const std::string& flag);
    void wake(const std::string& flag);             // the Drowned that were waiting for it come in
    bool sight_clear(float ax, float az, float bx, float bz) const;   // no wall or shut door between
    void steer_target(const Enemy& e, float& tx, float& tz) const;    // where it heads for to reach him (a doorway first)
    void push_on_doors(Enemy& e, float dt);          // a Drowned at a shut door beats on it, then shoves it open
    void update_emerging(Enemy& e, float dt);        // under the water until he comes near; then it rises
    void update_lying(Enemy& e);                     // still on the floor until he comes near; then it gets up
    // The action (game_fights.cpp).
    void dress_enemy(Enemy& e, int breed);           // the numbers of its kind
    void build_fights(int storey);                   // this storey's fights, gas bottles, and the way round its things
    void update_fights(float dt);                    // who comes when; what the dead leave; what goes up
    bool let_in(Enemy& e);                           // somewhere he can't see, a few seconds' walk off (false: no such place now)
    bool in_picture(float x, float z) const;         // would the camera show someone standing here
    bool in_frame(float x, float z) const;                  // ... by the edges of the picture alone
    void leave_something(const Enemy& e);            // what a dead one had on him
    void take_spoils();                              // ... picked up by walking over it
    int bottle_worth_it() const;                     // the gas bottle to aim at: a crowd round it, him out of its reach (-1)
    Vector3 bottle_mark(int k) const;                // where on it the gun points
    void blow_up(int k);
    void draw_bottles();
    void draw_blasts() const;
    Vector4 blast_light(Vector3& colour) const;      // the fireball as a light: where and how far (w 0: none)
    void draw_taken() const;                         // "+10 9mm Rounds", for a moment
    void mind_the_way(float dt);                     // the way to him, numbered afresh a few times a second
    void draw_leaves();
    void draw_rain() const;
    void draw_panes();                           // the glass in shop doors (drawn additively, after the solids)
    void shut_doors();                           // every leaf shut, every passage open (a fresh start, trying again)
    Matrix leaf_matrix(size_t i) const;          // where leaf i hangs now (hinge at the origin, along +x)
    void checkpoint();                              // remember him as he came into this room (Try again)
    void retry();                                   // dead: back to the last room's threshold, as he was
    const PlateStore::Pair* current_plate() const;
    Camera3D shot_camera(const Shot& s) const;

    std::vector<RoomSpec> rooms_;                   // every room of the house, in house coordinates
    std::string start_room_;                        // where a new game begins
    int room_ = -1, storey_ = 0;
    std::vector<house::Doorway> doorways_;
    std::vector<doors::Leaf> leaves_;               // one per doorway (painted-shut ones never move and aren't drawn)
    std::vector<Obb2> statics_, sight_, solid_;     // this storey's walls and props; walls only; + the leaves (per frame)
    std::vector<Obb2> shut_;                        // the leaves that block sight now (per frame; kept: no allocation)
    std::vector<Mesh> leaf_meshes_;                 // each live doorway's leaf: the hinge at the origin, along +x
    std::vector<Mesh> pane_meshes_;                 // a glass door's pane, in the leaf's frame (empty: no glass)
    std::string ambience_;                          // the loop playing now (changes only when a room's differs)
    int peek_ = -1, peek_room_ = -1;                // peeking through doorway peek_ (from room peek_room_'s side)
    Shot peek_shot_;
    Beat beat_;
    std::string beat_room_, beat_spawn_;
    float wake_t_ = -1;                             // a wave on its way in (after the bang)
    std::string wake_flag_;
    struct Checkpoint {
        Inventory inv;
        Firearm guns[2];
        int gun = 0;
        float health = 100;
        status::WorldState world;
        std::vector<NoteRead> notes;
        Actor at;
        int room = -1;
        bool set = false;
    } checkpoint_;

    RoomSpec spec_;                                 // the room he's in (a copy of rooms_[room_])
    Input input_;
    InputFrame in_;                              // this frame's actions (polled once in update)
    GaitPicker gaits_;                           // how hard he's being pushed: sneak, walk or run (controls.hpp)
    Gait gait_ = Gait::Still;                    // ... this frame
    BackTurnChord back_turn_;                    // stick back + the right face button: a quick turn (an option)
    Settings settings_;
    bool paused_ = false, quit_ = false;
    int menu_sel_ = 0;
    PlateStore plates_;
    std::string shot_;
    Camera3D cam_{};
    Shader plate_{}, char_{}, blob_{}, post_{};
    Material char_mat_{}, blob_mat_{};
    Texture2D detail_[detail::COUNT]{};   // the tiling detail maps (dw/detail.hpp)
    Mesh blob_mesh_{};
    // The room and everyone in it are drawn at RW x RH and shrunk to the window: twice the design size, so
    // edges come out smooth (DW_SCALE=1 for a slow machine).
    int RW = W * 2, RH = H * 2;
    float focus_ = 0.5f;             // where across the picture it's cut for a narrow window (framing.hpp, Fit)
    int light_slot_[MAX_LAMPS]{};                   // which of the shader's lights each of the room's lamps is this frame (-1: none)
    RenderTexture2D rt_{};
    RenderTexture2D scene_{};   // a copy of the frame as it stands before the rain: what each drop is lit by
    Character hero_;
    Actor player_;
    std::vector<Enemy> enemies_;
    struct FightRun { FightSpec spec; Fight run; std::string key; int room = -1; };
    std::vector<FightRun> fights_;
    struct Bottle { Vector3 at{}; std::string key; float fuse = -1; bool gone = false; };
    std::vector<Bottle> bottles_;
    struct Blast { Vector3 at{}; float t = 0; };
    std::vector<Blast> blasts_;
    Mesh bottle_mesh_{};
    Droppings droppings_;
    Way way_;                                    // from every spot near him, the way to him
    float way_t_ = 0;
    const FightRun* held_by(int room, const std::string& id) const;   // the fight that keeps him from using this, if one does
    bool way_known_ = false;
    bool peace_ = false;                         // (a test of the doors or the cameras: no fight starts)
    int aim_gas_ = -1;                           // the gas bottle he aims at, if it's that and not a Drowned
    float gas_wait_ = 0, shake_ = 0, stop_t_ = 0, beat_t_ = 0;   // s before he looks at a bottle again; the picture shaken; time held; a big moment drawn out
    std::string taken_;                          // what he walked over just now
    float taken_t_ = 0;
    SoundBank sfx_;
    snd::Foot feet_[2];                          // his feet, his fall, his breath
    snd::Fall his_fall_;
    snd::Breath breath_;
    float since_step_ = 1, since_shot_ = 0;
    bool was_aiming_ = false, slack_out_ = false, trigger_down_ = false;   // the gun's small noises: up, the slack, the reset
    Effects fx_;
    Shader rain_sh_{};                              // the rain's sheets over the streets (spec_.rain; dw/rain.hpp)
    int l_rTime_ = -1, l_rDist_ = -1, l_rSeed_ = -1, l_rPlate_ = -1, l_rScreen_ = -1;
    // The room's own light on the characters (game_light.cpp).
    static constexpr int GRID_UNIT = 14, MIST_UNIT = 15;
    bool misty_ = false;          // this view has a mist map, and people stand in it
    std::map<std::string, Texture2D> light_maps_;   // probes and light grids, by file
    int l_physical_ = -1, l_probeGain_ = -1, l_gridBox_ = -1, l_gridOn_ = -1, l_mistVP_ = -1, l_mistReach_ = -1, l_mistOn_ = -1;
    void init_light();
    void unload_light();
    Texture2D light_map(const std::string& name, bool mips);
    bool use_real_light();
    void real_lamp(const Light& L, float flick, Vector4& pos, Vector4& col, Vector4& dir) const;
    Shader mirror_sh_{};                            // the characters reflected in standing water (game_mirror.cpp)
    RenderTexture2D mirror_{};
    int l_mMirror_ = -1, l_mScreen_ = -1, l_mInv_ = -1, l_mTan_ = -1, l_mMax_ = -1, l_mTime_ = -1, l_mFeet_ = -1;
    // The people, on a side canvas and averaged down (game_people.cpp, dw/people.hpp).
    RenderTexture2D canvas_{};
    Shader front_sh_{}, people_sh_{};
    int l_fNear_ = -1, l_fFar_ = -1, l_fMax_ = -1, l_fFold_ = -1, l_fFrom_ = -1, l_fPixel_ = -1;
    int l_pDeep_ = -1, l_pFold_ = -1, l_pFrom_ = -1, l_pAt_ = -1, l_pRange_ = -1, l_pRoom_ = -1;
    people::Governor aa_;
    people::Plan crowd_;
    std::vector<const Character*> bodies_;          // (reused: no allocation per frame)
    bool straight_ = false, white_ = false;         // (a test: draw them straight into the picture; as plain white shapes)
    void people_white(bool on);
    void init_people();
    void unload_people();
    void cast_people();
    void draw_canvas(const PlateStore::Pair& plate);
    void lay_people();
    void init_mirror();
    void unload_mirror();
    void render_mirror();
    void draw_mirror(const PlateStore::Pair& plate, Rectangle src, Rectangle dst);
    void crop_frustum() const;                      // the 3D through the following view's window (after BeginMode3D)
    Shader splash_sh_{};                            // the rain landing on the floor
    int l_sTime_ = -1, l_sCam_ = -1, l_sPlate_ = -1, l_sScreen_ = -1;
    // The survivor in a fight.
    PMode pmode_ = PMode::Normal;
    float pmode_t_ = 0, invuln_ = 0, dodge_cd_ = 0, aim_pitch_ = 0, aim_snap_ = 0, dead_t_ = 0;
    handling::Mover mover_;                      // how he moves on the floor, and what his body makes of it (dw/handling.hpp)
    bool creeping_ = false;                      // the pad's sneak button, on until it's pressed again or he runs
    Vector2 aim_look_{};                         // the aim cursor over the target's body (-1..1; controls.hpp body_aim)
    FlickDetector flick_;
    float focus_t_ = 0;                          // after a perfect dodge: the next shot does double
    float slowmo_t_ = 0, time_scale_ = 1;        // the slow-motion beat after a perfect dodge (an option)
    Vector3 dodge_dir_{}, knock_{};              // the dodge's direction; being knocked back (m/s)
    int aim_target_ = -1, kick_target_ = -1, gun_ = 0;
    bool stowed_ = false, load_next_ = false;   // the gun put away; loading asked for while it comes out
    float fire_wait_ = 0;   // s a pulled trigger waits for the gun to come on target (aim)
    bool kick_done_ = false, kick_counter_ = false;
    Firearm guns_[2];
    Inventory inv_;
    float step_accum_ = 0;
    float pump_t_ = -1;                          // the 870: time since the pump began (-1: at rest)
    bool pump_eject_ = false;                    // ... and whether it throws out a spent hull (not when racking a fresh load)
    float slide_t_ = -1;                         // the M92FS: time since the slide last cycled (-1: at rest)
    bool slide_locked_ = false;                  // ... locked open on an empty magazine, until a reload drops it home
    bool shell_from_grip_ = true;                // the 870's next shell: the hand starts from the fore-end (else the port)
    unsigned rng_ = 0x9E3779B9u;
    Stats stats_;
    int staged_hit_ = -1;                        // a test presses a button from code (an ACT_*), once
    bool staged_run_ = false, staged_sneak_ = false;
    bool staged_aim_ = false;                    // capture setups hold the aim and the stick from code
    bool staged_holds_ = false;                  // filming: every one that can take hold of him does
    bool staged_hold_ = false;                   // and the button to get free
    Vector2 staged_in_{};
    std::vector<const Character*> casters_, gun_lit_;   // who casts shadows this frame (kept: no allocation per frame)
    // The status screen and the room's things.
    status::Screen status_;
    status::WorldState world_;
    std::vector<NoteRead> notes_;                // read, in the order found
    std::vector<worldmap::Room> map_;
    std::vector<int> storeys_;
    std::vector<Loot> loot_;
    int pickup_loot_ = -1;                       // the pickup the screen is asking about
    std::vector<std::string> text_queue_;        // lines waiting to be read (examine, a door, what happens next)
    float text_t_ = 0;                           // how long the current line has been up (it types itself out)
    Font f_head_{}, f_head_b_{}, f_body_{}, f_body_b_{}, f_italic_{};
    Font f_fell_{};                              // the death screen's words (IM FELL English)
    int death_sel_ = 0;                          // dead: 0 try again, 1 quit
    float end_t_ = -1;                           // since the route's end was read (-1: not reached)
    bool title_ = false;                         // the title screen is up
    float title_t_ = 0, leave_t_ = -1;           // since it came up; since New Game was chosen (-1: not yet)
    int title_sel_ = 0;                          // 0 New Game, 1 Quit (title.hpp)
    Mesh item_mesh_[I_COUNT]{};
    std::array<Texture2D, 3> item_maps_[I_COUNT]{};   // the sculpted ones' (gear.hpp)
    Matrix item_lay_[I_COUNT]{};
    void draw_item_mesh(int item, const Matrix& at);
    Vector3 item_centre_[I_COUNT]{};
    float item_size_[I_COUNT]{}, item_base_[I_COUNT]{};
    RenderTexture2D preview_rt_{}, figure_rt_{}, ui_rt_{}, blur_rt_{};
    RenderTexture2D icon_rt_{};                  // every item's icon, rendered once from its model (a row of 128 px cells)
    bool icons_ready_ = false;
    void draw_item(int item, float spin, float tilt, float aspect);   // the model, filling the current target's view
    float ui_t_ = 0, spin_ = 0, tilt_ = 0;       // the screen's own clock; the preview's turn
    std::string notice_;                         // what the last action did ("Loaded 12 rounds.")
    float notice_t_ = 0;
    bool status_drawn_ = false;                  // ui_rt_ holds this frame's screen
    float health_ = 100, time_ = 0, banner_t_ = 3.5f, qt_ = -1, qt_from_ = 0, near_ = 0.01f, far_ = 1000.0f;
    int static_lights_ = 0;                      // room lights; the flash and the flashlight come after them
    int flash_light_ = -1, lamp_light_ = -1;     // where the flash and the flashlight sit in the light arrays (-1: off)
    int l_dynPos_ = -1, l_dynCol_ = -1, l_dynDir_ = -1, l_pDynSh_ = -1;
    std::vector<streaming::Candidate> plate_cands_;  // (stream_plates: kept so it allocates once)
    // The following view (dw/framing.hpp): a window over the shot's background that keeps him in it.
    framing::Operator view_;
    framing::Window win_{};                      // this frame's window over the background ({}: the whole of it)
    std::vector<std::vector<float>> shot_zoom_;  // each room's shots' starting zoom (-1: not worked out yet)
    std::vector<float> zoom_scratch_;            // (shot_zoom: kept so it allocates once)
    std::vector<Obb2> near_solid_;               // (... and the solids round the shot it measures over)
    bool view_cut_ = true;                       // a cut: the next frame starts straight on him...
    bool view_establish_ = false;                // ... or opens wide (the first time in a big space)
    bool establish_ = true;                      // (off for the capture setups, stills and the walk-through)
    float item_push_ = 1;                        // a little closer while a pickup is within reach
    int l_rScene_ = -1;
    int l_rWin_ = -1, l_sWin_ = -1, l_sFwd_ = -1, l_sDepth_ = -1, l_sDmax_ = -1, l_fill_ = -1, l_lay_ = -1, l_wet_ = -1;
    // The live layer over the painting (dw/fxlive.hpp, game_fx.cpp): flames, smoke, sparks, beacons.
    Shader fire_sh_{}, smoke_sh_{}, glow_sh_{}, vuur_sh_{};
    int l_vuur_[10]{};                            // (its uniforms, in the order game_fx.cpp asks for them)
    float film_on_ = 0;                           // a filmed fire fading in once its sheet is there (0..1)
    std::string film_shot_;
    int l_fire_[3]{-1, -1, -1}, l_smoke_[3]{-1, -1, -1}, l_glow_[2]{-1, -1}, l_pFxPos_ = -1, l_pFxCol_ = -1;
    std::vector<fxlive::Sparks> sparks_;          // one per "sparks" fx in this room (others unused)
    // The dead in the streets (the rooms' "dead"): the cast's bodies posed once where they fell, still.
    struct Corpse { Character body; Vector3 at{}; float blood = 0.55f; };
    std::vector<Corpse> corpses_;
    void build_corpses(int storey);
    void pool_corpses();                          // their blood (again after the floor's been mopped)
    void init_fx();
    void update_fx(float dt);
    void fx_plate();                              // the live lights' change, for the plate shader
    void draw_fx() const;
    void draw_film(const Fx& f) const;            // a filmed fire, its mirror image, its embers and its glow (game_film.cpp)
    face::Cue face_cue();                         // what his face goes by (game_face.cpp)
    int face_shots_ = 0;
    float face_health_ = 100;
    float film_light(const Fx& f) const;          // how bright it burns now: 1 its average
    Vector2 stream_at_{1e9f, 1e9f};                  // where he stood when the plates were last thought about
    HeldFrame frame_;                // the camera directions the stick is read by: kept through cuts while it's held (controls.hpp)
    Vector2 frame_fwd_{0, -1};       // this frame's forward on the floor (x, z), from update_player
    int l_cam_ = -1, l_count_ = -1, l_pos_ = -1, l_col_ = -1, l_dir_ = -1, l_top_ = -1, l_bot_ = -1, l_rim_ = -1, l_fog_ = -1, l_fogr_ = -1;
    int l_env_top_ = -1, l_env_bot_ = -1, l_softbox_ = -1;
    int l_depth_ = -1, l_near_ = -1, l_far_ = -1, l_dmax_ = -1, l_blob_ = -1, l_time_ = -1, l_res_ = -1;
    ShadowMap shadows_[2];
    Vector4 light_pos_[8]{}, light_col_[8]{}, light_dir_[8]{};
    int light_n_ = 0;
    int l_depthOnly_ = -1, l_shVP_[2]{-1, -1}, l_shLight_ = -1;                              // character shader
    int l_pInvView_ = -1, l_pTan_ = -1, l_pSh0_ = -1, l_pSh1_ = -1, l_pShVP_[2]{-1, -1}, l_pShL_ = -1;   // plate shader
};

}  // namespace dw
#endif
