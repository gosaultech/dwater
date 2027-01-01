// damned_waters/engine/include/dw/room_spec.hpp
// Purpose: the RoomSpec JSON (game/data/rooms/<id>.json) as C++ data. The SAME
// file drives the Blender background renders, so collision, cameras and
// pictures always agree. A room is written in its own coordinates (its corner at 0, 0); its
// "origin" says where that corner lies in the house, and translate() moves it there, so rooms
// on a storey share one floor plan (house.hpp).
#ifndef DW_ROOM_SPEC_HPP
#define DW_ROOM_SPEC_HPP
#include <array>
#include <map>
#include <string>
#include <vector>
#include "dw/core.hpp"
#include "dw/fights.hpp"

namespace dw {

struct V3 { float x = 0, y = 0, z = 0; };
struct Shot { std::string id; V3 pos, look_at; float fov = 55; Rect2 zone{}; int priority = 0;
              float zoom = 0;      // the following view closes in no further than this (1: the whole picture, as composed; 0: by rule)
              float least = 0; };   // how small he may stand in it (a share of its height; 0: by rule): for a picture he mustn't pull in on
struct Spawn { V3 pos; float yaw = 0; };
struct Light { std::string kind; V3 pos, look_at, dir_from; V3 color{1, 1, 1}; float energy = 1, range = 6, spot_angle = 60; bool flicker = false;
    float shadow = 1;
    V3 true_pos; float watts = 0;
    std::string shot; };   // shadow: how hard a character's shadow from it falls on the painting (a floodlight outside: well over 1). true_pos, watts: the painter's own lamp, for "lighting": "physical". shot: hung for this view alone, over its lens ("for_shot")
// Something alive over the painting (dw/fxlive.hpp): "fire", "blaze" (a painted fire's
// light alone), "smoke", "sparks", "strobe" (a beacon),
// "flicker" (a failing light). size: a fire's or smoke's width (m); radius: how far its light reaches;
// amount: how much a flicker dims; rate: a beacon's turns a second; every: seconds between bursts.
struct Fx { std::string kind; V3 pos; V3 color{1.0f, 0.55f, 0.2f}; float size = 1, radius = 5, amount = 0.4f, rate = 2, every = 2.5f; int seed = 0; float high = 1, yaw = 0;   // (high, yaw: a "screen", `size` wide)
             float water = -100; V2 wind{0, 0}; };                                      // (a "film": a filmed fire, dw/film.hpp; `size` long, `high` across, `water`: the level it is mirrored in)
// One of the dead, where they fell (the room's "dead"; never rises, unlike a "lying" Drowned): who they
// were (variant: the cast's bodies), face down or on the back, how far their blood has spread (m).
struct DeadSpawn { V3 pos; float yaw = 0; int variant = 0; bool prone = false, sitting = false; float blood = 0.55f; };   // (sitting: slumped against what's behind it)
constexpr float LAMP_HEAD = 3.27f;   // m: a street lamp's lantern ("outdoor": {"lamps": [[x, z], ...]}; tools/blender/street.py)
struct EnemySpawn { std::string id, kind, requires_flag; V3 pos; float yaw = 0; bool emerge = false, lying = false; };
// Something to walk up to and press Interact at. kind: "pickup" (item, count), "note" (title,
// text), "examine" (text), "door" (target_room, target_spawn; lock: the key it needs), "save",
// "end". Text fields hold what that kind shows.
struct Interactable {
    std::string id, kind, item, title, text, target_room, target_spawn, lock, locked_text, unlock_text, sets_flag, then_text;
    V3 pos;
    float radius = 1;
    int count = 1;
    Shot peek;              // a door: the view through the crack when it's eased ajar (peek.id empty: none)
};
// A hole in a wall: "door", "window", "gate". side: north (the -z wall), south, west (-x), east.
// center: along the wall from its low corner (x for north/south, z for west/east).
struct Opening {
    std::string side, kind, hinge;   // hinge: "left" / "right" as seen from inside this room (doors)
    float center = 0, width = 1, height = 2, sill = 0;
    std::string style;               // a door's leaf: "" wood, "grate" iron bars (you see through it), "glass" a shop's, "manor" painted panels
};

struct RoomSpec {
    std::string id, display_name;
    std::string footsteps = "wood", ambience;   // which step_*.wav the floor makes; the looping amb_*.wav
    Rect2 bounds{};
    float height = 3;
    std::vector<Shot> shots;
    std::map<std::string, Spawn> spawns;
    std::vector<Light> lights;
    std::vector<Fx> fx;            // the live layer over the painting: fire, smoke, sparks, beacons, a failing light
    std::vector<DeadSpawn> dead;   // the dead lying in the street (drawn by the engine, over the painting)
    std::vector<EnemySpawn> enemies;
    std::vector<Interactable> interactables;
    std::vector<FightSpec> fights;     // who comes at him here, and when ("fights"; dw/fights.hpp)
    std::vector<V3> gas;               // gas bottles standing about ("gas": [[x, z], ...]): one good shot and they go up
    int floor = 0;                 // which storey it's on ("storey": 0 the ground floor, -1 a cellar): for the map
    float origin_x = 0, origin_z = 0;   // where the room's corner lies in the house ("origin": [x, z])
    bool has_origin = false;
    bool physical = false;         // lit by the painter's lamps at their true strength, a probe and a light grid (game_light.cpp)
    float exposure = 0;            // stops: the painting's own ("render": {"exposure"})
    float reach = 32;              // m: how far its painted depth runs ("render": {"reach"}); past it nobody can be seen
    float flood = 0;               // m: how high the water stood on everything (0: never)
    std::array<unsigned char, 3> door_paint{168, 170, 154};   // the canal house's doors, on this room's side ("manor": {"leaf": [r, g, b]})
    float film = -1;               // m: water lying on the floor ("manor": {"water": level}), mirrored (game_mirror.cpp); -1: none
    bool rain = false;             // out under the sky ("outdoor", unless its "rain": false)
    std::vector<Opening> openings;
    std::vector<Obb2> colliders;   // walls (with gaps at the doors) + solid props, on the floor plane
    size_t wall_count = 0;         // the first wall_count colliders are the walls (they block sight; props don't)
    std::vector<std::string> errors;

    static RoomSpec load(const std::string& path);
    std::vector<ShotZone> zones() const;
    bool ok() const { return errors.empty(); }
    // Move everything (bounds, shots, spawns, lights, things, colliders) by (dx, dz).
    void translate(float dx, float dz);
    // An opening's ends on the wall's centre line, in this room's current coordinates.
    void opening_ends(const Opening& o, float& ax, float& az, float& bx, float& bz) const;
};

}  // namespace dw
#include <nlohmann/json_fwd.hpp>
namespace dw {
// Whether a prop in a RoomSpec stands in his way, and if so its footprint (room_spec.cpp says the
// rule). sizes: a Poly Haven model's real size (across, deep, high; m) by its id.
bool solid_footprint(const nlohmann::json& prop, const std::map<std::string, V3>& sizes, Obb2& out);
constexpr float WALL_T = 0.3f;   // wall thickness: walls grow outward from a room's bounds (as Blender builds them)

// How much of a painter's lamp reaches a spot, with nothing in between: its watts, falling off with the square of the
// distance, and only the way it points (a spot's cone, a panel's face). For choosing which lamps light him.
float light_at(const Light& L, V3 at);

// Which of a room's lamps light him in this shot, `most` at the most, into `out` (their places in `lamps`); returns how many.
// The first four always (their shadows are measured); then the one hung for this shot; then whichever light him most.
// ELI5: the crew's own lamp for this camera is never the one left in the van.
constexpr size_t MAX_LAMPS = 48;
size_t lamps_on(const std::vector<Light>& lamps, V3 him, const std::string& shot, size_t most, size_t* out);

std::string repo_root();

}  // namespace dw
#endif
