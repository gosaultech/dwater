// damned_waters/engine/src/sound.cpp
// Purpose: see dw/sound.hpp: the table of the game's sound events (the mix lives here: every level,
// delay and reverb send), and the bank that holds the recordings and plays the events from memory.
#include "dw/sound.hpp"

#include <filesystem>
#include <set>

namespace dw::snd {
namespace {
// Each recording is built at the loudness it should have in the game, close by (tools/audio's recipes
// say what that is), so 0 dB here is right and a number is a trim; delays are ms.
// The order in a layer: file, level, delay, cents, wander, send, bus, throat.
constexpr Bus W = Bus::Weapon, T = Bus::Tail, V = Bus::Voice, F = Bus::Foley, U = Bus::Ui, O = Bus::World;
const Event EVENTS[] = {
    // ── The guns ──
    // The sear lets go on the very frame he pulls; the hammer takes 5 ms to fall, as a real one does; then it's all at once.
    {"pistol_fire", 5, {{"pistol_sear", 0, 0, 40, 1, 0.02f, W}, {"pistol_crack", 0, 5, 70, 0.8f, 0.03f, W}, {"pistol_body", 0, 5, 90, 0.8f, 0.05f, W},
                        {"pistol_thump", 1, 5, 80, 0.8f, 0.0f, W}, {"pistol_slide", 0, 9, 50, 1.5f, 0.10f, W}, {"pistol_tail_{space}", 0, 14, 60, 0.8f, 0, T}},
     Bus::Ambience, 11, 0.10f, 0.9f},
    {"shotgun_fire", 5, {{"shotgun_sear", 0, 0, 40, 1, 0.02f, W}, {"shotgun_crack", 0, 6, 60, 0.6f, 0.03f, W}, {"shotgun_body", 0, 6, 80, 0.6f, 0.05f, W},
                         {"shotgun_thump", 1, 6, 60, 0.6f, 0.0f, W}, {"shotgun_tail_{space}", 0, 16, 50, 0.6f, 0, T}},
     Bus::Ambience, 15, 0.18f, 1.4f},
    {"pistol_dry", 3, {{"pistol_dry", 0, 0, 40, 1, 0.12f, W}}},
    {"shotgun_dry", 3, {{"shotgun_dry", 0, 0, 40, 1, 0.12f, W}}},
    {"trigger_slack", 1, {{"trigger_slack", 0, 0, 80, 2, 0.02f, F}}},     // the slack coming out of the trigger, before it breaks
    {"trigger_reset", 1, {{"trigger_reset", 0, 0, 60, 2, 0.02f, F}}},     // ... and the click as it comes forward again
    {"pump_slide", 3, {{"pump_slide", 0, 0, 60, 1.5f, 0.15f, W}}},            // the fore-end running; then the steel at the end of it
    {"pump_back", 4, {{"pump_back", 0, 0, 40, 1, 0.22f, W}, {"gear_walk", -2, 10, 120, 2, 0.1f, F}}},
    {"pump_home", 4, {{"pump_home", 0, 0, 40, 1, 0.22f, W}}},
    {"brass", 1, {{"brass_{floor}", 0, 0, 90, 2.5f, 0.45f, O}}},
    {"hull", 1, {{"hull_{floor}", 0, 0, 90, 2, 0.40f, O}}},
    {"mag_out", 3, {{"mag_out", 0, 0, 40, 1, 0.15f, W}}},
    {"mag_in", 3, {{"mag_in", 0, 0, 40, 1, 0.20f, W}, {"gear_walk", -1, 30, 120, 2, 0.1f, F}}},
    {"mag_drop", 2, {{"mag_drop_{floor}", 0, 0, 60, 1.5f, 0.40f, O}}},
    {"slide_release", 4, {{"slide_release", 0, 0, 40, 1, 0.25f, W}}},
    {"shell_push", 2, {{"shell_push", 0, 0, 70, 2, 0.12f, W}}},
    {"shell_insert", 3, {{"shell_insert", 0, 0, 70, 1.5f, 0.15f, W}}},
    {"weapon_switch", 3, {{"weapon_switch", 0, 0, 50, 1.5f, 0.12f, F}}},
    {"gun_up", 2, {{"gun_up", 0, 0, 70, 2, 0.10f, F}}},
    {"aim_tick", 2, {{"trigger_slack", 0, 0, 60, 1, 0.0f, F}}},
    {"flashlight", 2, {{"flashlight", 0, 0, 30, 1, 0.10f, F}}},
    // ── What they hit ──
    // On the frame of the shot: the slap under the crack, the thud in the chest just behind it, then the
    // part you hear in the clear once the bang has passed: the tear, and bits of it coming down.
    {"hit_flesh", 4, {{"flesh_slap", 0, 7, 90, 1.5f, 0.18f, O}, {"flesh_thud", 0, 9, 90, 1, 0.08f, O}, {"flesh_tear", 1, 62, 130, 1.5f, 0.22f, O}, {"bits_{floor}", -3, 280, 120, 3, 0.35f, O}},
     Bus::Tail, 10, 0.20f, 0.45f},
    {"hit_head", 5, {{"skull_crack", 1, 6, 70, 1, 0.22f, O}, {"flesh_slap", 0, 7, 90, 1.5f, 0.18f, O}, {"flesh_thud", -3, 9, 90, 1, 0.08f, O}, {"skull_crack", 1, 66, 140, 1.5f, 0.25f, O}, {"flesh_tear", 2, 78, 90, 1.5f, 0.22f, O}, {"bits_{floor}", -1, 260, 120, 3, 0.35f, O}},
     Bus::Tail, 11, 0.24f, 0.5f},
    {"hit_buck", 5, {{"buck_smack", 1, 5, 70, 1, 0.22f, O}, {"flesh_thud", 1, 7, 60, 1, 0.08f, O}, {"buck_tear", 2, 85, 90, 1, 0.25f, O}, {"bits_{floor}", 1, 300, 120, 2, 0.35f, O}, {"bits_{floor}", -1, 520, 140, 3, 0.4f, O}},
     Bus::Tail, 12, 0.34f, 0.6f},
    {"hit_dead", 3, {{"flesh_slap", -9, 7, 90, 2, 0.18f, O}, {"flesh_thud", -3, 9, 90, 1.5f, 0.08f, O}, {"flesh_tear", -8, 50, 130, 2, 0.2f, O}}},
    {"head_burst", 5, {{"head_burst", 1, 40, 60, 1, 0.28f, O}, {"bits_{floor}", 1, 240, 120, 2, 0.4f, O}, {"bits_{floor}", 0, 430, 140, 3, 0.4f, O}, {"shards", 0, 380, 140, 3, 0.45f, O}},
     Bus::Tail, 12, 0.40f, 0.6f},
    {"explosion", 5, {{"explosion", 0, 0, 60, 1, 0.04f, W}, {"shotgun_thump", 2, 4, 60, 0.6f, 0.0f, W}, {"shotgun_tail_{space}", 1, 30, 60, 0.6f, 0, T}, {"shards", 2, 420, 140, 3, 0.5f, O}, {"shards", 0, 760, 160, 3, 0.5f, O}},
     Bus::Ambience, 18, 0.5f, 2.2f},
    {"fight_horn", 5, {{"boss_emerge", -4, 0, 30, 1, 0.3f, O}}},
    {"prince_roar", 5, {{"boss_roar", 0, 0, 30, 1, 0.3f, V}}},
    {"limb_off", 5, {{"limb_off", 0, 45, 80, 1, 0.25f, O}, {"bits_{floor}", 0, 300, 120, 2, 0.4f, O}}, Bus::Tail, 10, 0.30f, 0.6f},
    {"gib_land", 3, {{"gib_land", -1, 0, 120, 2, 0.35f, O}, {"bits_{floor}", -3, 20, 120, 3, 0.4f, O}}},
    {"miss_wall", 4, {{"miss_plaster", 0, 8, 90, 1.5f, 0.45f, O}}, Bus::Tail, 3, 0.05f, 0.2f},
    {"miss_brick", 4, {{"miss_brick", 0, 8, 90, 1.5f, 0.45f, O}}, Bus::Tail, 3, 0.05f, 0.2f},
    {"miss_floor", 4, {{"miss_{floor}", 0, 8, 90, 1.5f, 0.45f, O}}, Bus::Tail, 3, 0.05f, 0.2f},
    {"kick", 4, {{"kick_swing", 0, 60, 60, 1.5f, 0.12f, F}, {"gear_run", 2, 0, 100, 2, 0.1f, F}}},
    {"kick_hit", 5, {{"kick_hit", 0, 0, 60, 1, 0.22f, O}, {"flesh_thud", 0, 2, 80, 1, 0.1f, O}, {"flesh_slap", -4, 6, 90, 2, 0.2f, O}}},
    // ── The Drowned ──
    {"drowned_idle", 2, {{"{who}_idle", 0, 0, 90, 2, 0.45f, V, true}}},
    {"drowned_alert", 4, {{"{who}_alert", 0, 0, 70, 1.5f, 0.45f, V, true}, {"{who}_move", 2, 60, 120, 2, 0.3f, V}}},
    {"drowned_windup", 5, {{"{who}_windup", 0, 0, 60, 1, 0.40f, V, true}, {"{who}_move", 4, 90, 120, 2, 0.3f, V}}, Bus::Ambience, 5, 0.6f, 0.6f},
    {"drowned_attack", 5, {{"{who}_attack", 0, 0, 60, 1, 0.35f, V, true}, {"squelch", 0, 20, 120, 2, 0.25f, O}}},
    {"drowned_hurt", 4, {{"{who}_hurt", 0, 70, 90, 1.5f, 0.40f, V, true}}},     // (once the shot has made its point)
    {"drowned_death", 5, {{"{who}_death", 0, 85, 60, 1, 0.45f, V, true}}},
    {"drowned_move", 1, {{"{who}_move", 0, 0, 140, 3, 0.30f, O}}},
    {"drowned_step", 2, {{"drag_{floor}", 0, 0, 110, 2, 0.35f, O}, {"squelch", -13, 40, 160, 3, 0.3f, O}}},
    {"drowned_crawl", 2, {{"crawl_{floor}", 0, 0, 110, 2, 0.35f, O}, {"squelch", -11, 90, 160, 3, 0.3f, O}}},
    {"drowned_bite", 5, {{"bite", 0, 0, 70, 1, 0.2f, O}}},
    {"body_fall", 4, {{"body_{floor}", 0, 0, 70, 1.5f, 0.40f, O}, {"squelch", -4, 60, 140, 2, 0.3f, O}}},
    // ── Him ──
    {"step_walk", 2, {{"step_{floor}_walk", 0, 0, 70, 1.8f, 0.45f, F}, {"gear_walk", 0, 35, 140, 3, 0.12f, F}}},
    {"step_run", 3, {{"step_{floor}_run", 0, 0, 70, 1.5f, 0.45f, F}, {"gear_run", 0, 25, 140, 2.5f, 0.12f, F}}},
    {"step_film", 1, {{"film_step", -6, 4, 140, 2.5f, 0.35f, F}}},              // the skin of water lying on every floor since the flood
    {"dodge", 3, {{"dodge", 0, 0, 60, 1.5f, 0.12f, F}, {"gear_run", 3, 10, 100, 2, 0.12f, F}}},
    {"perfect_dodge", 4, {{"perfect_dodge", 0, 0, 20, 0.5f, 0.3f, F}}, Bus::Ambience, 9, 0.35f, 0.9f},
    {"player_hurt", 5, {{"him_hurt", 0, 40, 60, 1, 0.2f, F, true}, {"gear_run", 3, 0, 100, 2, 0.1f, F}}},
    {"player_gasp", 5, {{"him_gasp", 0, 0, 60, 1, 0.2f, F, true}, {"gear_run", 3, 0, 100, 2, 0.1f, F}}},
    {"player_strain", 4, {{"him_strain", 0, 0, 80, 1.5f, 0.15f, F, true}, {"gear_run", 1, 0, 100, 2, 0.1f, F}}},
    {"player_scream", 5, {{"him_scream", 0, 30, 50, 1, 0.35f, F, true}, {"gear_run", 3, 0, 100, 2, 0.1f, F}}, Bus::Ambience, 5, 0.9f, 0.6f},
    {"player_roar", 5, {{"him_roar", 0, 0, 60, 1, 0.3f, F, true}, {"gear_run", 3, 120, 100, 2, 0.1f, F}}},
    {"headbutt", 5, {{"skull_crack", 1, 0, 60, 1, 0.25f, O}, {"kick_hit", 0, 0, 60, 1, 0.22f, O}, {"flesh_thud", 1, 3, 80, 1, 0.1f, O}}, Bus::Ambience, 6, 0.2f, 0.4f},
    {"player_death", 5, {{"him_death", 0, 60, 40, 0.5f, 0.3f, F, true}}},
    {"player_fall", 4, {{"him_fall", 0, 0, 50, 1, 0.35f, F}}},
    {"breath_in", 1, {{"breath_in", 0, 0, 80, 2, 0.05f, F, true}}},
    {"breath_out", 1, {{"breath_out", 0, 0, 80, 2, 0.05f, F, true}}},
    {"breath_hurt_in", 1, {{"breath_hurt_in", 0, 0, 80, 2, 0.05f, F, true}}},
    {"breath_hurt_out", 1, {{"breath_hurt_out", 0, 0, 80, 2, 0.05f, F, true}}},
    // ── The house ──
    {"door_open", 3, {{"door_latch", 0, 0, 60, 1.5f, 0.35f, O}, {"door_creak", 0, 60, 110, 2, 0.45f, O}}},
    {"door_bang", 4, {{"door_slam", 0, 0, 70, 1, 0.55f, O}}, Bus::Ambience, 5, 0.1f, 0.6f},
    {"door_beat", 4, {{"door_beat", 0, 0, 110, 1.5f, 0.50f, O}}},
    {"door_locked", 3, {{"door_locked", 0, 0, 60, 1.5f, 0.35f, O}}},
    {"splash", 4, {{"splash_big", 0, 0, 90, 1.5f, 0.45f, O}}},
    {"pickup", 3, {{"pickup", 0, 0, 50, 1, 0.12f, U}}},
    {"med_use", 3, {{"med_use", 0, 0, 40, 1, 0.08f, U}}},
    {"ui_move", 3, {{"ui_move", 0, 0, 25, 1, 0, U}}},
    {"ui_confirm", 3, {{"ui_confirm", 0, 0, 15, 0.5f, 0, U}}},
    {"ui_back", 3, {{"ui_back", 0, 0, 15, 0.5f, 0, U}}},
    {"ui_deny", 3, {{"ui_deny", 0, 0, 15, 0.5f, 0, U}}},
    {"case_open", 3, {{"case_open", 0, 0, 25, 0.5f, 0.05f, U}}},
    {"case_close", 3, {{"case_close", 0, 0, 25, 0.5f, 0.05f, U}}},
    {"paper", 3, {{"paper", 0, 0, 60, 1, 0.03f, U}}},
};

std::string fill(std::string s, const char* what, const char* with) {
    const size_t k = s.find(what);
    return k == std::string::npos ? s : s.replace(k, std::string_view(what).size(), with);
}
}  // namespace

const Event* events(int& count) { count = int(std::size(EVENTS)); return EVENTS; }

Space space_of(float w, float d, float h, bool hard, bool under, bool sky) {
    if (sky) return Space::Street;
    if (h >= 9.0f) return Space::Vast;
    if (under) return Space::Tunnel;
    const float volume = w * d * h, longest = std::max(w, d);
    if (volume > 380.0f || (hard && (longest >= 8.0f || volume > 150.0f))) return Space::Hall;
    return Space::Small;
}

Floor floor_of(std::string_view footsteps, bool sky) {
    if (footsteps == "water") return Floor::Water;
    if (footsteps == "wood") return Floor::Wood;
    return sky || footsteps == "cobble" ? Floor::Cobble : Floor::Marble;
}

Bank::Bank() : mixer_(std::make_unique<mix::Mixer>()) {}
Bank::~Bank() = default;

std::vector<std::string> Bank::names(const Layer& l) {
    std::vector<std::string> out;
    if (!l.file) return out;
    const std::string f = l.file;
    if (f.find("{space}") != std::string::npos) for (const char* n : SPACE_NAME) out.push_back(fill(f, "{space}", n));
    else if (f.find("{floor}") != std::string::npos) for (const char* n : FLOOR_NAME) out.push_back(fill(f, "{floor}", n));
    else if (f.find("{who}") != std::string::npos) for (const char* n : WHO_NAME) out.push_back(fill(f, "{who}", n));
    else out.push_back(f);
    return out;
}

int Bank::find_set(std::string_view n) const {
    const auto it = std::lower_bound(sets_.begin(), sets_.end(), n, [](const Set& s, std::string_view v) { return std::string_view(s.name) < v; });
    return it != sets_.end() && it->name == n ? int(it - sets_.begin()) : -1;
}

int Bank::load(const std::string& dir) {
    int n = 0;
    const Event* ev = events(n);
    std::set<std::string> wanted;   // (the folder holds the Godot prototype's sounds too: those stay on the disk)
    for (int i = 0; i < n; ++i)
        for (const Layer& l : ev[i].layer)
            for (auto& name : names(l)) wanted.insert(std::move(name));
    std::map<std::string, std::vector<std::string>> takes;   // a set's name -> its files, in order
    std::map<std::string, std::string> single;
    std::error_code ec;
    for (const auto& e : std::filesystem::directory_iterator(dir, ec)) {
        if (e.path().extension() != ".wav") continue;
        std::string name = e.path().stem().string();
        const size_t bar = name.find_last_not_of("0123456789");
        const bool numbered = bar != std::string::npos && bar + 1 < name.size() && name[bar] == '_';
        if (numbered) name.resize(bar);
        if (!wanted.count(name) && name.rfind("amb_", 0) != 0 && name.rfind("title_", 0) != 0) continue;
        if (numbered) takes[name].push_back(e.path().string());
        else single[name] = e.path().string();
    }
    for (auto& [name, path] : single)
        if (!takes.count(name)) takes[name].push_back(path);   // (beside numbered takes, a file without a number is the prototype's)
    sets_.clear();
    bytes_ = 0;
    int files = 0;
    for (auto& [name, paths] : takes) {
        std::sort(paths.begin(), paths.end());
        Set s;
        s.name = name;
        for (const auto& p : paths) {
            mix::Clip c;
            if (!mix::load_wav(p.c_str(), c)) continue;
            bytes_ += c.pcm.size() * 2;
            s.take.push_back(std::move(c));
            ++files;
        }
        if (!s.take.empty()) sets_.push_back(std::move(s));   // (the map was sorted: so is this)
    }
    // Everything looked up now, so nothing is while playing.
    known_.clear();
    ready_.assign(size_t(n) * LAYERS, {});
    for (int i = 0; i < n; ++i) {
        known_.push_back({ev[i].name, i, -1});
        for (int k = 0; k < LAYERS; ++k) {
            const std::vector<std::string> all = names(ev[i].layer[k]);
            Ready& r = ready_[size_t(i) * LAYERS + size_t(k)];
            if (all.size() > 1) {
                const std::string f = ev[i].layer[k].file;
                r.by = f.find("{space}") != std::string::npos ? By::Space : f.find("{floor}") != std::string::npos ? By::Floor : By::Who;
            }
            for (size_t j = 0; j < all.size() && j < 5; ++j) r.set[j] = find_set(all[j]);
        }
    }
    for (size_t k = 0; k < sets_.size(); ++k) {
        const std::string_view nm = sets_[k].name;
        if (std::none_of(known_.begin(), known_.end(), [&](const Known& q) { return q.name == nm; })) known_.push_back({nm, -1, int(k)});
    }
    std::sort(known_.begin(), known_.end(), [](const Known& a, const Known& b) { return a.name < b.name; });
    return files;
}

std::string Bank::missing() const {
    std::string out;
    int n = 0;
    const Event* ev = events(n);
    for (int i = 0; i < n; ++i)
        for (const Layer& l : ev[i].layer)
            for (const auto& name : names(l))
                if (find_set(name) < 0 && out.find(name + " ") == std::string::npos) out += name + " ";
    return out;
}

float Bank::sound(const Layer& l, int set, int priority, const How& h, float gain) {
    if (set < 0) return 0;
    Set& s = sets_[size_t(set)];
    const mix::Clip& c = s.take[size_t(s.pick.next(int(s.take.size()), rnd()))];
    mix::Play p;
    p.clip = &c;
    p.gain = gain * mix::db(l.level + swing() * l.wander);
    p.rate = std::pow(2.0f, (h.cents + swing() * l.cents) / 1200.0f);
    p.delay = int((l.delay * 0.001f + h.delay) * float(mix::RATE));
    p.bus = l.bus;
    p.send = l.send;
    p.priority = priority;
    p.placed = h.placed;
    p.at = h.at;
    p.muffle = h.muffle;
    p.owner = h.owner;
    p.throat = l.throat ? h.throat : 0;
    mixer_->play(p);
    return l.delay * 0.001f + h.delay + float(c.frames()) / float(c.rate) / p.rate;
}

float Bank::play(std::string_view name, const How& h) {
    const auto it = std::lower_bound(known_.begin(), known_.end(), name, [](const Known& k, std::string_view v) { return k.name < v; });
    if (it == known_.end() || it->name != name) return 0;
    const float gain = std::clamp(h.volume, 0.0f, 2.0f);
    if (it->event < 0) {   // a recording nobody wrote a recipe for: as it is
        static const Layer PLAIN{"", -8, 0, 60, 1, 0.3f, Bus::World, false};
        return sound(PLAIN, it->set, 2, h, gain);
    }
    int n = 0;
    const Event& e = events(n)[it->event];
    float longest = 0;
    for (int k = 0; k < LAYERS && e.layer[k].file; ++k) {
        const Ready& r = ready_[size_t(it->event) * LAYERS + size_t(k)];
        const int i = r.by == By::Space ? int(space_) : r.by == By::Floor ? std::clamp(h.floor < 0 ? int(floor_) : h.floor, 0, int(Floor::Count) - 1)
                    : r.by == By::Who ? std::clamp(h.who, 0, WHOS - 1) : 0;
        longest = std::max(longest, sound(e.layer[k], r.set[i], e.priority, h, gain));
    }
    if (e.duck != Bus::Count) mixer_->duck(e.duck, e.duck_db, e.duck_hold, e.duck_release);
    return longest;
}

void Bank::ambience(std::string_view name, float volume, float fade) {
    const int k = name.empty() ? -1 : find_set(name);
    mixer_->ambience(k < 0 ? nullptr : &sets_[size_t(k)].take[0], volume, fade);
}

void Bank::place(Space s, Floor f) {
    space_ = s;
    floor_ = f;
    mixer_->space(s);
}

}  // namespace dw::snd
