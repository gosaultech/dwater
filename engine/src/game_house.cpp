// damned_waters/engine/src/game_house.cpp
// Purpose: the house around the fight. Every room is loaded at the start and moved to where it lies
// (its "origin"), so the rooms of a storey share one floor plan; he walks from one into the next
// through a doorway and the camera simply cuts to the new room's shot (the next room's plates were
// decoded in the background while he was still next door). Doors are real: walking or running into
// one, or pressing at it, swings it wide; sneaking up against it eases it ajar and, leaning on it, he
// looks through the crack (the door's peek shot); Cross at an open door, standing, slams it. The Drowned follow him
// through the house by the doorways, beat on a shut door and shove it open. A change of storey
// (down the cellar stairs) is a short beat in the dark. Rooms remember what was taken, read and
// killed; dying puts him back on the threshold of the room he last walked into.
#include <algorithm>
#include <cmath>
#include <filesystem>
#include <set>

#include "game.hpp"

namespace dw {
namespace {
constexpr float REACH = 0.8f;        // how close to a doorway's line he must be to lean on its door (m)
constexpr float BEAT_ON_DOOR = 1.1f; // how long a Drowned beats on a shut door before it gives (s)
constexpr float RISE_TIME = 1.7f;    // a Drowned coming up out of the water (s)
constexpr float RISE_NEAR = 4.0f;    // how near he must come for it to rise (m)
constexpr float RISE_DEPTH = 1.75f;  // how far under it waits (m)
constexpr float WAKE_DELAY = 1.4f;   // from the bang to them coming in (s)
constexpr int VARIANTS[] = {0, 2, 1};   // who they were: the office worker, Pieter, Sanne

// A door leaf, hinge at the origin, its width along +x, up +y, its thickness across z: a framed
// leaf with two raised panels each side and a brass knob each side near the latch.
// A shop door's glass (in the leaf's frame, the hinge at the origin): one pane inside the frame.
Mesh pane_mesh(float w, float h) {
    MeshData d;
    MeshBuilder b(d);
    b.material(MAT_PANE).color({4, 5, 6, 255}).plank({w / 2, (0.24f + h - 0.1f) / 2, 0}, {w / 2 - 0.07f, (h - 0.1f - 0.24f) / 2, 0.004f});
    return upload(d);
}

// The canal house's own door: each face finished like the room it looks into (white paint to the hall, dark
// oak to the library), six raised panels in mouldings, a brass box lock with a turned knob, and the flood's
// line across it like everything else.
Mesh manor_leaf(float w, float h, float flood, const std::array<unsigned char, 3>& back, const std::array<unsigned char, 3>& front) {
    MeshData d;
    MeshBuilder b(d);
    const Color line{30, 25, 18, 255}, brass{168, 128, 58, 255};
    const float t = doors::THICK / 2;
    struct Band { float y0, y1; Color c; };
    const float stile = 0.115f, mid = w / 2;
    const std::pair<float, float> rows[] = {{0.24f, 0.86f}, {1.06f, h * 0.76f}, {h * 0.76f + 0.1f, h - 0.13f}};
    for (float side : {-1.0f, 1.0f}) {
        const auto& own = side < 0 ? back : front;
        auto tone = [&](float k, float r, float g, float bl) {   // (the finish, k as bright, r g bl of the way to silt)
            auto c = [k](unsigned char v, float to) { return static_cast<unsigned char>(std::min(255.0f, k * (float(v) * 0.4f + to * 0.6f))); };
            return Color{c(own[0], r < 0 ? own[0] : r), c(own[1], g < 0 ? own[1] : g), c(own[2], bl < 0 ? own[2] : bl), 255};
        };
        const Color paint = tone(1, -1, -1, -1), edge = tone(0.88f, -1, -1, -1), mud = tone(0.62f, 118, 100, 76);
        // The face in bands up its height, so the water's mark is in its finish: brown below, a dark line, clean above.
        const Band bands[] = {{0.003f, flood - 0.035f, mud}, {flood - 0.035f, flood, line}, {flood, h - 0.003f, paint}};
        for (const Band& k : bands) {
            if (k.y1 - k.y0 < 0.01f) continue;
            b.material(MAT_COTTON).color(k.c).box({w / 2, (k.y0 + k.y1) / 2, side * t / 2}, {w / 2 - 0.003f, (k.y1 - k.y0) / 2, t / 2}, 0.02f, 10, 6);
        }
        for (const auto& [y0, y1] : rows)
            for (const float x0 : {stile, mid + 0.045f}) {
                const float x1 = x0 + (w / 2 - stile - 0.045f), cx = (x0 + x1) / 2, hx = (x1 - x0) / 2;
                auto piece = [&](float lo, float hi, float inset, float out, Color c) {   // cut at the line
                    for (const Band& k : bands) {
                        const float a = std::max(lo, k.y0), e = std::min(hi, k.y1);
                        if (e - a < 0.012f) continue;
                        const Color col = k.y0 < flood - 0.01f ? k.c : c;
                        b.material(MAT_COTTON).color(col).box({cx, (a + e) / 2, side * (t + out / 2)}, {hx - inset, (e - a) / 2, out / 2}, 0.12f, 8, 4);
                    }
                };
                piece(y0, y1, 0.0f, 0.012f, edge);                     // the moulding standing round it
                piece(y0 + 0.022f, y1 - 0.022f, 0.022f, 0.006f, line);  // its shadow line
                piece(y0 + 0.03f, y1 - 0.03f, 0.03f, 0.015f, paint);    // the raised field
            }
        b.material(MAT_METAL).color(brass);
        b.box({w - 0.085f, 1.0f, side * (t + 0.012f)}, {0.055f, 0.038f, 0.012f}, 0.15f, 4, 4);
        b.tube({w - 0.085f, 1.0f, side * (t + 0.02f)}, {w - 0.085f, 1.0f, side * (t + 0.062f)}, 0.009f, 0.009f, 12);
        b.ellipsoid({w - 0.085f, 1.0f, side * (t + 0.07f)}, {0.027f, 0.027f, 0.019f}, 18, 10);
    }
    return upload(d);
}

Mesh leaf_mesh(float w, float h, bool grate, bool glass) {
    MeshData d;
    MeshBuilder b(d);
    if (glass) {   // a shop door: a dark anodised frame, a kick plate, a long push bar each side
        const Color frame{24, 24, 25, 255}, bar{150, 150, 152, 255};
        b.material(MAT_DEFAULT).color(frame);   // (plain paint: brushed steel this thin only glitters from across a street)
        for (const float x : {0.035f, w - 0.035f}) b.plank({x, h / 2, 0}, {0.035f, h / 2, 0.022f}, 0.003f);   // stiles
        b.plank({w / 2, h - 0.05f, 0}, {w / 2 - 0.07f, 0.05f, 0.02f}, 0.003f);                                // top rail
        b.plank({w / 2, 0.12f, 0}, {w / 2 - 0.07f, 0.12f, 0.02f}, 0.003f);                                    // kick plate
        b.material(MAT_METAL).color(bar);
        for (float side : {-1.0f, 1.0f}) {
            b.tube({0.18f, 1.02f, side * 0.07f}, {w - 0.12f, 1.02f, side * 0.07f}, 0.016f, 0.016f, 10);
            for (const float x : {0.22f, w - 0.16f}) b.tube({x, 1.02f, side * 0.022f}, {x, 1.02f, side * 0.07f}, 0.012f, 0.012f, 8);
        }
        return upload(d);
    }
    if (grate) {   // an iron gate: a flat frame, round bars, two rails, a ring to pull it by
        const Color iron{24, 24, 26, 255}, rust{70, 38, 22, 255};
        b.material(MAT_METAL).color(iron);
        for (const float y : {0.04f, h * 0.5f, h - 0.04f}) b.plank({w / 2, y, 0}, {w / 2, 0.025f, 0.012f}, 0.002f);
        for (const float x : {0.03f, w - 0.03f}) b.plank({x, h / 2, 0}, {0.025f, h / 2, 0.015f}, 0.002f);
        const int n = std::max(3, int(w / 0.13f));
        for (int k = 1; k < n; ++k) {
            const float x = w * float(k) / float(n);
            b.color(k % 3 ? iron : rust).tube({x, 0.03f, 0}, {x, h - 0.03f, 0}, 0.011f, 0.011f, 8);
        }
        b.color(iron).tube({w - 0.12f, h * 0.5f - 0.07f, 0.02f}, {w - 0.12f, h * 0.5f + 0.07f, 0.02f}, 0.008f, 0.008f, 8);
        return upload(d);
    }
    const Color wood{62, 39, 24, 255}, panel{54, 33, 20, 255}, brass{182, 142, 66, 255};
    const float t = doors::THICK / 2;
    b.material(MAT_WOOD).color(wood).box({w / 2, h / 2, 0}, {w / 2 - 0.003f, h / 2 - 0.003f, t}, 0.05f, 16, 10);
    for (float side : {-1.0f, 1.0f}) {
        for (const auto& [pv, ph] : {std::pair{0.70f, 0.38f}, std::pair{0.27f, 0.34f}})
            b.color(panel).box({w * 0.5f, h * pv, side * (t + 0.005f)}, {w * 0.34f, h * ph / 2, 0.008f}, 0.2f, 12, 6);
        b.material(MAT_METAL).color(brass);
        b.tube({w - 0.09f, 0.98f, side * t}, {w - 0.09f, 0.98f, side * (t + 0.045f)}, 0.009f, 0.009f, 10);
        b.ellipsoid({w - 0.09f, 0.98f, side * (t + 0.05f)}, {0.027f, 0.027f, 0.022f}, 14, 8);
        b.material(MAT_WOOD).color(wood);
    }
    return upload(d);
}
}  // namespace

int Game::room_index(const std::string& id) const {
    for (size_t i = 0; i < rooms_.size(); ++i)
        if (rooms_[i].id == id) return int(i);
    return -1;
}

bool Game::load_house(const std::string& start) {
    rooms_.clear();
    std::vector<std::string> files;
    std::error_code ec;
    for (const auto& e : std::filesystem::directory_iterator(repo_root() + "/game/data/rooms", ec))
        if (e.path().extension() == ".json") files.push_back(e.path().string());
    std::sort(files.begin(), files.end());
    for (const auto& f : files) {
        RoomSpec r = RoomSpec::load(f);
        if (!r.ok()) {
            for (auto& e : r.errors) TraceLog(LOG_ERROR, "RoomSpec %s: %s", f.c_str(), e.c_str());
            continue;
        }
        r.translate(r.origin_x, r.origin_z);   // into the house (no origin: it stays where it's written)
        rooms_.push_back(std::move(r));
    }
    room_ = room_index(start);
    if (room_ < 0) { TraceLog(LOG_ERROR, "no room '%s'", start.c_str()); return false; }
    start_room_ = start;
    doorways_ = house::doorways(rooms_);
    leaves_.clear();
    for (const auto& d : doorways_) {
        leaves_.push_back(doors::hang(d.ax, d.az, d.bx, d.bz, d.nx, d.nz, d.hinge_at_a));
        const RoomSpec &ra = rooms_[size_t(d.a)], &rb = rooms_[size_t(d.b >= 0 ? d.b : d.a)];
        const bool fb = d.front_faces_b();
        leaf_meshes_.push_back(d.live && !d.passage && d.manor ? manor_leaf(d.width(), d.height, ra.flood, fb ? ra.door_paint : rb.door_paint, fb ? rb.door_paint : ra.door_paint) : d.live && !d.passage ? leaf_mesh(d.width(), d.height, d.grate, d.glass) : Mesh{});
        pane_meshes_.push_back(d.live && !d.passage && d.glass ? pane_mesh(d.width(), d.height) : Mesh{});
    }
    shut_doors();   // (the passages among them stand open)
    storey_ = rooms_[size_t(room_)].floor;
    return true;
}

void Game::build_storey(int storey) {
    storey_ = storey;
    sfx_.quiet(0.3f);   // (whoever was groaning up there stays up there)
    statics_.clear();
    sight_.clear();
    Rect2 all{1e9f, 1e9f, -1e9f, -1e9f};
    for (const auto& r : rooms_) {
        if (r.floor != storey) continue;
        statics_.insert(statics_.end(), r.colliders.begin(), r.colliders.end());
        sight_.insert(sight_.end(), r.colliders.begin(), r.colliders.begin() + long(r.wall_count));
        all = {std::min(all.x0, r.bounds.x0), std::min(all.z0, r.bounds.z0), std::max(all.x1, r.bounds.x1), std::max(all.z1, r.bounds.z1)};
    }
    fx_.clear();
    fx_.set_bounds(all.x0, all.z0, all.x1, all.z1);
    // Doors: painted shut ones never move; a locked one waits for its key (from either side).
    for (size_t i = 0; i < doorways_.size(); ++i) {
        const auto& d = doorways_[i];
        bool locked = !d.live;
        for (const auto& [r, id] : {std::pair{d.a, d.door_a}, std::pair{d.b, d.door_b}}) {
            if (r < 0 || id.empty()) continue;
            for (const auto& it : rooms_[size_t(r)].interactables)
                if (it.id == id && !it.lock.empty() && !world_.unlocked.count(status::WorldState::key(rooms_[size_t(r)].id, it.id))) locked = true;
        }
        leaves_[i].locked = locked || d.passage;   // (a passage never swings: it's not a door)
    }
    // The Drowned of this storey, as the world remembers them: the dead stay dead, the rest are
    // back where they were waiting.
    for (auto& e : enemies_) e.body.unload();
    enemies_.clear();
    enemies_.reserve(MAX_ENEMIES);
    for (size_t r = 0; r < rooms_.size(); ++r) {
        if (rooms_[r].floor != storey) continue;
        for (const auto& s : rooms_[r].enemies) {
            const std::string k = status::WorldState::key(rooms_[r].id, s.id);
            const int kind = breed_by_key(s.kind);
            if (kind < 0 || enemies_.size() >= size_t(MAX_ENEMIES) || world_.dead.count(k)) continue;
            Enemy e;
            e.id = s.id;
            e.key = k;
            e.room = int(r);
            e.variant = VARIANTS[enemies_.size() % 3];
            e.a = {s.pos.x, s.pos.z, s.yaw};
            e.wake_flag = s.requires_flag;
            e.submerged = s.emerge;
            e.active = !e.submerged && (s.requires_flag.empty() || world_.has_flag(s.requires_flag));
            e.lying = s.lying && !e.submerged;
            if (e.lying) e.brain.go(EState::Floored);   // (held there: its floor timer doesn't run till it wakes)
            // About half of them shuffle about where they were left; the rest stand. Which, decided
            // by who they are, so a room is the same every time.
            {
                unsigned h = 2166136261u;
                for (char ch : k) h = (h ^ unsigned(char(ch))) * 16777619u;
                e.wanders = !e.lying && !e.submerged && (h >> 7) % 5 < 3;
                e.wander.seed = h | 1u;
                e.wander.home_x = s.pos.x;
                e.wander.home_z = s.pos.z;
                e.wander.pause = 0.5f + 3.0f * float((h >> 11) % 100) / 100.0f;
            }
            e.gurgle = 2.0f + 3.0f * frand();
            e.body = Character::make(Kind::Drowned, e.variant);
            dress_enemy(e, kind);
            enemies_.push_back(std::move(e));
        }
    }
    build_fights(storey);
    build_corpses(storey);
    aim_target_ = kick_target_ = -1;
    refresh_loot();
}

void Game::build_corpses(int storey) {
    for (auto& c : corpses_) c.body.unload();
    corpses_.clear();
    constexpr size_t MOST = 24;   // (on one storey: each is a body to draw)
    for (const auto& r : rooms_) {
        if (r.floor != storey) continue;
        for (const auto& d : r.dead) {
            if (corpses_.size() >= MOST) break;
            Corpse c;
            c.body = Character::make(Kind::Drowned, std::clamp(d.variant, 0, 2));
            c.at = {d.pos.x, d.pos.y, d.pos.z};   // (y below the street: afloat in a canal, the water over most of it)
            c.blood = d.blood;
            c.body.place(c.at, d.yaw);
            c.body.mirror = (int(std::floor(d.pos.x * 7.0f + d.pos.z * 3.0f)) & 1) != 0;   // (not every body sprawled alike)
            c.body.sit = d.sitting;
            constexpr float DT = 1.0f / 30;
            if (d.prone)   // (face down: it died crawling)
                for (int f = 0; f < 20; ++f) c.body.animate(Pose::Crawl, 0.0f, DT);
            for (int f = 0; f < 75; ++f) c.body.animate(Pose::Dead, 0.0f, DT);
            c.body.settle();
            corpses_.push_back(std::move(c));
        }
    }
    pool_corpses();
}

void Game::pool_corpses() {
    for (const auto& c : corpses_)   // (pooled long since, on the floor it lies on: a pavement, the road)
        if (c.blood > 0) {
            const Vector3 chest = c.body.joint(J_CHEST);
            fx_.pool({chest.x, c.at.y, chest.z}, c.blood, true);
        }
}

void Game::enter_room(int r) {
    room_ = r;
    spec_ = rooms_[size_t(r)];
    const bool first = !world_.visited.count(spec_.id);
    if (first) {
        world_.visited.insert(spec_.id);
        banner_t_ = 3.5f;   // its name, the first time
    }
    if (spec_.ambience != ambience_) {
        ambience_ = spec_.ambience;
        sfx_.ambience(spec_.ambience);
    }
    sfx_.place(snd::space_of(spec_.bounds.x1 - spec_.bounds.x0, spec_.bounds.z1 - spec_.bounds.z0, spec_.height, spec_.footsteps != "wood",
                             spec_.floor < 0 || spec_.footsteps == "water", spec_.rain),
                snd::floor_of(spec_.footsteps, spec_.rain));
    peek_ = -1;
    cut_to(select_shot(spec_.zones(), "", player_.x, player_.z));
    // The first time in a big space, the cut opens on the whole picture and closes in on him.
    const Rect2& b = spec_.bounds;
    view_establish_ = first && establish_ && (b.x1 - b.x0) * (b.z1 - b.z0) >= framing::BIG;
    upload_lights();
    stream_plates();
    checkpoint();
}

void Game::stream_plates() {
    // Every shot on this storey he could step into within a few seconds, and each door's view through
    // the crack near him; down (or up) the stairs near him, the shots round where he'll stand. The
    // rest are let go once he's well away (dw/streaming.hpp: two radii, so nothing bounces).
    stream_at_ = {player_.x, player_.z};
    plate_cands_.clear();
    for (const auto& r : rooms_) {
        if (r.floor != storey_) continue;
        for (const auto& s : r.shots) plate_cands_.push_back({r.id, s.id, s.zone});
        for (const auto& i : r.interactables)
            if (!i.peek.id.empty()) plate_cands_.push_back({r.id, i.peek.id, {i.pos.x - 1, i.pos.z - 1, i.pos.x + 1, i.pos.z + 1}});
    }
    const std::string now = peek_ >= 0 ? rooms_[size_t(peek_room_)].id + "/" + peek_shot_.id : spec_.id + "/" + shot_;
    std::vector<std::string> want = streaming::within(plate_cands_, player_.x, player_.z, streaming::WANT, now);
    const std::vector<std::string> near = streaming::within(plate_cands_, player_.x, player_.z, streaming::KEEP, now);
    std::set<std::string> keep(near.begin(), near.end());
    std::vector<streaming::Candidate> far;
    for (const auto& r : rooms_) {
        if (r.floor != storey_) continue;
        for (const auto& i : r.interactables) {
            const int t = i.kind == "door" ? room_index(i.target_room) : -1;
            if (t < 0 || rooms_[size_t(t)].floor == storey_) continue;
            const float d = std::hypot(i.pos.x - player_.x, i.pos.z - player_.z);
            if (d > streaming::KEEP) continue;
            const RoomSpec& to = rooms_[size_t(t)];
            const auto sp = to.spawns.find(i.target_spawn);
            if (to.spawns.empty()) continue;
            const Spawn s = sp != to.spawns.end() ? sp->second : to.spawns.begin()->second;
            far.clear();
            for (const auto& sh : to.shots) far.push_back({to.id, sh.id, sh.zone});
            for (const auto& k : streaming::within(far, s.pos.x, s.pos.z, 6.0f)) {
                keep.insert(k);
                if (d <= streaming::WANT) want.push_back(k);
            }
        }
    }
    plates_.want(want);
    plates_.keep_only(keep);
}

int Game::resident_rooms() const {
    int n = 0;
    for (const auto& r : rooms_)
        if (!r.shots.empty() && plates_.has(r.id, r.shots.front().id)) ++n;
    return n;
}

int Game::doorway_of(int room, const std::string& door_id) const {
    for (size_t i = 0; i < doorways_.size(); ++i) {
        const auto& d = doorways_[i];
        if ((d.a == room && d.door_a == door_id) || (d.b == room && d.door_b == door_id)) return int(i);
    }
    return -1;
}

// The doors, every frame: they swing, they creak and slam; and the one he's against answers him.
// want: the way the stick points him on the floor (length: how far it's pushed, 0..1).
void Game::update_doors(float dt, Vector2 want, float tilt) {
    for (size_t i = 0; i < leaves_.size(); ++i) {
        const auto& d = doorways_[i];
        if (!d.live || rooms_[size_t(d.a)].floor != storey_) continue;
        const doors::Event ev = leaves_[i].update(dt);
        const Vector3 at{d.mid_x(), 1.2f, d.mid_z()};
        if (ev == doors::Event::Creak) sfx_.play_at("door_open", at);
        if (ev == doors::Event::Slam) {
            sfx_.play_at("door_bang", at);
            noise(at.x, at.z, 7.0f);
        }
    }
    const int was_peek = peek_;
    peek_ = -1;
    if (pmode_ == PMode::Normal && tilt > 0.05f && gait_ != Gait::Still) {
        const float wl = std::max(Vector2Length(want), 1e-4f);
        for (size_t i = 0; i < leaves_.size(); ++i) {
            const auto& d = doorways_[i];
            if (!d.live || rooms_[size_t(d.a)].floor != storey_) continue;
            doors::Leaf& L = leaves_[i];
            if (L.give_way(player_.x, player_.z, want.x / wl, want.y / wl, dt)) continue;
            const float ux = (d.bx - d.ax) / d.width(), uz = (d.bz - d.az) / d.width();
            const float px = player_.x - d.mid_x(), pz = player_.z - d.mid_z();
            const float along = px * ux + pz * uz, across = px * d.nx + pz * d.nz;
            if (std::fabs(along) > d.width() / 2 + 0.05f || std::fabs(across) > REACH) continue;
            const int side = across <= 0 ? 1 : -1;   // +1: he's on room a's side, pushing toward b
            const float into = (want.x * d.nx + want.y * d.nz) / wl * float(side);
            if (into < 0.6f || L.passable()) continue;
            if (L.locked) break;   // (Cross says why)
            if (gait_ != Gait::Sneak) {   // walking or running into it: it swings open (only a sneak leans on it)
                if (!L.opening()) L.push(side);
                break;
            }
            L.ease(side, dt);
            // Braced against it: he stays on his side of the door while he leans (it isn't open).
            constexpr float BRACE = 0.3f;
            if (across * float(side) > -BRACE) {
                const float back = across * float(side) + BRACE;
                player_.x -= d.nx * float(side) * back;
                player_.z -= d.nz * float(side) * back;
                mover_.stop();
            }
            if (std::fabs(L.angle) >= 0.3f) {   // leaning on the crack: the view through it
                const int mine = side > 0 ? d.a : d.b;
                const std::string& door = side > 0 ? d.door_a : d.door_b;
                if (mine >= 0)
                    for (const auto& it : rooms_[size_t(mine)].interactables)
                        if (it.id == door && !it.peek.id.empty()) { peek_ = int(i); peek_room_ = mine; peek_shot_ = it.peek; }
            }
            break;
        }
    }
    if (peek_ != was_peek) {
        if (peek_ >= 0) {
            plates_.need(rooms_[size_t(peek_room_)].id, {peek_shot_.id});
            cam_ = shot_camera(peek_shot_);
        } else {
            cut_to(shot_);
        }
        upload_lights();
    }
    // Through a doorway that leads down (or up) the stairs: the beat between storeys.
    for (size_t i = 0; i < leaves_.size() && !beat_.busy(); ++i) {
        const auto& d = doorways_[i];
        if (!d.live || d.b >= 0 || rooms_[size_t(d.a)].floor != storey_ || !leaves_[i].passable()) continue;
        const float ux = (d.bx - d.ax) / d.width(), uz = (d.bz - d.az) / d.width();
        const float px = player_.x - d.mid_x(), pz = player_.z - d.mid_z();
        if (std::fabs(px * ux + pz * uz) > d.width() / 2 || px * d.nx + pz * d.nz < 0.02f) continue;
        for (const auto& it : rooms_[size_t(d.a)].interactables)
            if (it.id == d.door_a && !it.target_room.empty()) start_beat(it.target_room, it.target_spawn);
    }
}

bool Game::use_door(int room, const Interactable& it) {
    const RoomSpec& r = rooms_[size_t(room)];
    const std::string k = status::WorldState::key(r.id, it.id);
    if (const FightRun* f = held_by(room, it.id)) { show_text(f->spec.hold_text); return true; }
    if (!it.lock.empty() && !world_.unlocked.count(k)) {
        const int key = item_by_key(it.lock.c_str());
        if (key != I_NONE && inv_.has(key)) {
            world_.unlocked.insert(k);
            inv_.remove(key, 1);   // (one door, one key: it has no more use)
            show_text(it.unlock_text.empty() ? "The lock gives." : it.unlock_text);
            sfx_.play("door_open");
            if (const int di = doorway_of(room, it.id); di >= 0) leaves_[size_t(di)].locked = false;
        } else {
            show_text(it.locked_text.empty() ? "It's locked." : it.locked_text);
            sfx_.play("door_locked");
        }
        return true;
    }
    const int di = doorway_of(room, it.id);
    if (di < 0 || !doorways_[size_t(di)].live) {   // no leaf: a flight of stairs (the cellar's way up)
        const int t = room_index(it.target_room);
        if (t >= 0 && rooms_[size_t(t)].floor != storey_) { start_beat(it.target_room, it.target_spawn); return true; }
        if (!it.text.empty()) show_text(it.text);
        return !it.text.empty();
    }
    if (doorways_[size_t(di)].passage) {   // a way through, not a door: across it to another storey, or nothing to do
        const int t = room_index(it.target_room);
        if (t >= 0 && rooms_[size_t(t)].floor != storey_) { start_beat(it.target_room, it.target_spawn); return true; }
        return false;
    }
    doors::Leaf& L = leaves_[size_t(di)];
    if (L.locked) { sfx_.play("door_locked"); show_text("It won't open."); return true; }
    const auto& d = doorways_[size_t(di)];
    const int side = L.side_of(player_.x, player_.z);
    if (L.passable()) {
        const Vector2 w = push_way();
        const bool heading_in = gait_ != Gait::Still && (w.x * d.nx + w.y * d.nz) * float(side) > 0;
        if (!L.press_shuts(heading_in)) return false;   // (on his way through, or it has only just swung open)
        L.shut_it();
    } else {
        L.push(side);
        if (gait_ != Gait::Still) return false;   // (it opens as he walks: no dead stop at the door)
    }
    return true;
}

void Game::start_beat(const std::string& room, const std::string& spawn) {
    if (room_index(room) < 0) return;
    beat_.start();
    beat_room_ = room;
    beat_spawn_ = spawn;
    mover_.stop();
    peek_ = -1;
    {   // the shots round where he'll come out, ahead of the dark
        const RoomSpec& to = rooms_[size_t(room_index(room))];
        const auto sp = to.spawns.find(spawn);
        std::vector<streaming::Candidate> c;
        for (const auto& sh : to.shots) c.push_back({to.id, sh.id, sh.zone});
        if (!to.spawns.empty()) {
            const Spawn s = sp != to.spawns.end() ? sp->second : to.spawns.begin()->second;
            plates_.want(streaming::within(c, s.pos.x, s.pos.z, 6.0f));
        }
    }
}

// In the dark: the other floor goes in, he stands at the foot (or the head) of the stairs.
void Game::finish_beat() {
    const int r = room_index(beat_room_);
    if (r < 0) return;
    const RoomSpec& to = rooms_[size_t(r)];
    const auto sp = to.spawns.find(beat_spawn_);
    const Spawn s = sp != to.spawns.end() ? sp->second : to.spawns.begin()->second;
    player_ = {s.pos.x, s.pos.z, s.yaw};
    frame_ = {};
    if (Vector2Length(in_.move) > 0.2f) {   // pushing on through it: on the way he faces now
        const V2 f = forward_from_yaw(s.yaw);
        frame_.take(basis_for(in_.move, {f.x, f.z}), in_.move);
    }
    if (to.floor != storey_) build_storey(to.floor);
    enter_room(r);
    hero_.settle();
    animate(0.0f);
}

void Game::set_flag(const std::string& flag) {
    if (flag.empty() || !world_.flags.insert(flag).second) return;
    // Whoever was waiting for it: a bang at the door they come through, then they're in.
    Vector3 at{};
    int n = 0;
    for (const auto& e : enemies_)
        if (!e.active && !e.submerged && e.wake_flag == flag) { at = Vector3Add(at, {e.a.x, 1.2f, e.a.z}); ++n; }
    if (n == 0) return;
    at = Vector3Scale(at, 1.0f / float(n));
    sfx_.play_at("door_beat", at, 1.6f);
    wake_t_ = WAKE_DELAY;
    wake_flag_ = flag;
}

void Game::wake(const std::string& flag) {
    for (auto& e : enemies_) {
        if (e.active || e.submerged || e.wake_flag != flag) continue;
        e.active = true;
        if (std::hypot(e.a.x - player_.x, e.a.z - player_.z) < 1.2f) e.a.x += 1.2f;   // don't land on him
        e.a.yaw = yaw_towards(e.a.x, e.a.z, player_.x, player_.z);
        e.brain.go(EState::Pursuit);   // they heard him: they know where he is
        e.heard_t = 6.0f;
        say(e, snd::Cue::Alert);
    }
}

bool Game::sight_clear(float ax, float az, float bx, float bz) const {
    return !house::crosses(sight_, ax, az, bx, bz) && !house::crosses(shut_, ax, az, bx, bz);
}

// A Drowned on his trail: straight at him in the same room; else to the doorway that leads his
// way: first to a spot before it on its own side, then on through.
void Game::steer_target(const Enemy& e, float& tx, float& tz) const {
    tx = player_.x;
    tz = player_.z;
    if (way_known_ && !way_.clear(e.a.x, e.a.z, tx, tz) && way_.next(e.a.x, e.a.z, tx, tz)) return;   // (round the bus, not into it)
    if (e.room < 0 || e.room == room_) return;
    const int di = house::next_doorway(doorways_, e.room, room_);
    if (di < 0) return;
    const auto& d = doorways_[size_t(di)];
    const int s = leaves_[size_t(di)].side_of(e.a.x, e.a.z);
    const float fx = d.mid_x() - d.nx * float(s) * 0.55f, fz = d.mid_z() - d.nz * float(s) * 0.55f;
    if (std::hypot(e.a.x - fx, e.a.z - fz) > 0.3f && std::hypot(e.a.x - d.mid_x(), e.a.z - d.mid_z()) > 0.5f) {
        tx = fx;
        tz = fz;
    } else {
        tx = d.mid_x() + d.nx * float(s) * 0.9f;
        tz = d.mid_z() + d.nz * float(s) * 0.9f;
    }
}

// At a shut door on its way: it beats on it for a moment (he hears it), then shoves it open.
void Game::push_on_doors(Enemy& e, float dt) {
    if (e.brain.state == EState::Pursuit) {
        const V2 f = forward_from_yaw(e.a.yaw);
        for (size_t i = 0; i < leaves_.size(); ++i)
            if (doorways_[i].live && !doorways_[i].passage) leaves_[i].give_way(e.a.x, e.a.z, f.x, f.z, dt);
    }
    if (e.brain.state != EState::Pursuit || e.room == room_ || e.room < 0) { e.bang_t = 0; return; }
    const int di = house::next_doorway(doorways_, e.room, room_);
    if (di < 0) return;
    doors::Leaf& L = leaves_[size_t(di)];
    const auto& d = doorways_[size_t(di)];
    if (L.passable() || std::hypot(e.a.x - d.mid_x(), e.a.z - d.mid_z()) > 0.95f) { e.bang_t = 0; return; }
    const float before = e.bang_t;
    e.bang_t += dt;
    if (std::floor(before / 0.45f) != std::floor(e.bang_t / 0.45f))
        sfx_.play_at("door_beat", {d.mid_x(), 1.2f, d.mid_z()});
    if (e.bang_t >= BEAT_ON_DOOR && !L.locked) {
        L.push(L.side_of(e.a.x, e.a.z));
        e.bang_t = 0;
    }
}

// Under the cellar's water until he comes close (or a shot goes off near it); then it rises.
void Game::update_emerging(Enemy& e, float dt) {
    if (e.submerged) {
        const float d = std::hypot(player_.x - e.a.x, player_.z - e.a.z);
        if ((d < RISE_NEAR && sight_clear(e.a.x, e.a.z, player_.x, player_.z)) || e.heard) {
            e.submerged = false;
            e.active = true;
            e.rise = 0;
            e.a.yaw = yaw_towards(e.a.x, e.a.z, player_.x, player_.z);
            e.brain.go(EState::Alert);
            sfx_.play_at("splash", {e.a.x, 0.3f, e.a.z});
            say(e, snd::Cue::Alert);
        }
        return;
    }
    if (e.rise >= 0) {
        e.rise += dt / RISE_TIME;
        if (e.rise >= 1.0f) { e.rise = -1; e.brain.go(EState::Pursuit); }
    }
}

// Laid out among the dead (the Beurs's rows of body bags): still until he comes near and it can see
// him, or a shot goes off, or it's hit; then it gets up the way a floored one does, facing him.
void Game::update_lying(Enemy& e) {
    const float d = std::hypot(player_.x - e.a.x, player_.z - e.a.z);
    const bool near = d < RISE_NEAR && sight_clear(e.a.x, e.a.z, player_.x, player_.z);
    if ((!near || e.waiting) && !e.heard && e.brain.state == EState::Floored) return;
    e.lying = false;
    if (e.brain.state != EState::Floored) return;   // hit: whatever the hit did, it does
    e.a.yaw = yaw_towards(e.a.x, e.a.z, player_.x, player_.z);
    e.brain.go(EState::Floored);   // its floor timer from now: up in floor_time
    say(e, snd::Cue::Alert);
}

void Game::checkpoint() {
    checkpoint_.inv = inv_;
    checkpoint_.guns[0] = guns_[0];
    checkpoint_.guns[1] = guns_[1];
    checkpoint_.gun = gun_;
    checkpoint_.health = health_;
    checkpoint_.world = world_;
    checkpoint_.notes = notes_;
    checkpoint_.at = player_;
    checkpoint_.room = room_;
    checkpoint_.set = true;
}

// Try again: as he was when he last stepped into a room, on its threshold.
void Game::retry() {
    if (!checkpoint_.set) { reset_fight(); return; }
    const Checkpoint c = checkpoint_;
    reset_fight();   // a clean survivor, the fight's state cleared
    inv_ = c.inv;
    guns_[0] = c.guns[0];
    guns_[1] = c.guns[1];
    gun_ = c.gun;
    hero_.set_weapon(gun_);
    // Nobody comes back to a fight he can't win: patched up, and something in both guns.
    health_ = std::max(c.health, 75.0f);
    if (const int r = guns_[0].mag + inv_.count_of(I_HANDGUN_AMMO); r < 45) inv_.add(I_HANDGUN_AMMO, 45 - r);
    if (const int r = guns_[1].mag + inv_.count_of(I_SHELLS); inv_.has(I_SHOTGUN) && r < 12) inv_.add(I_SHELLS, 12 - r);
    world_ = c.world;
    notes_ = c.notes;
    player_ = c.at;
    shut_doors();
    build_storey(rooms_[size_t(c.room)].floor);
    enter_room(c.room);
    hero_.settle();
    animate(0.0f);
}

const PlateStore::Pair* Game::current_plate() const {
    if (peek_ >= 0) return plates_.get(rooms_[size_t(peek_room_)].id, peek_shot_.id);
    return plates_.get(spec_.id, shot_);
}

Camera3D Game::shot_camera(const Shot& s) const {
    Camera3D c{};
    c.position = {s.pos.x, s.pos.y, s.pos.z};
    c.target = {s.look_at.x, s.look_at.y, s.look_at.z};
    c.up = {0, 1, 0};
    c.fovy = s.fov;
    c.projection = CAMERA_PERSPECTIVE;
    return c;
}

// Every door shut again (a fresh start, trying again). A passage has no door: it stays open, or
// walking through it into the next district would never start the beat.
void Game::shut_doors() {
    for (size_t i = 0; i < leaves_.size(); ++i) {
        doors::Leaf& l = leaves_[i];
        l.angle = l.target = doorways_[i].passage ? doors::OPEN : 0.0f;
        l.moving = l.closing = false;
    }
}

Matrix Game::leaf_matrix(size_t i) const {
    const doors::Leaf& L = leaves_[i];
    const V2 dir = L.dir();
    return MatrixMultiply(MatrixRotateY(std::atan2(-dir.z, dir.x)), MatrixTranslate(L.hx, 0.0f, L.hz));
}

void Game::draw_leaves() {
    for (size_t i = 0; i < leaves_.size(); ++i) {
        const auto& d = doorways_[i];
        if (!d.live || leaf_meshes_[i].vertexCount == 0 || rooms_[size_t(d.a)].floor != storey_) continue;
        DrawMesh(leaf_meshes_[i], char_mat_, leaf_matrix(i));
    }
}

void Game::draw_panes() {
    const int off = 0, on = int(misty_);   // (a pane only adds what it mirrors: the air in front of it is in the painting behind)
    SetShaderValue(char_, l_mistOn_, &off, SHADER_UNIFORM_INT);
    for (size_t i = 0; i < pane_meshes_.size(); ++i)
        if (pane_meshes_[i].vertexCount > 0 && rooms_[size_t(doorways_[i].a)].floor == storey_)
            DrawMesh(pane_meshes_[i], char_mat_, leaf_matrix(i));
    SetShaderValue(char_, l_mistOn_, &on, SHADER_UNIFORM_INT);
}

}  // namespace dw
