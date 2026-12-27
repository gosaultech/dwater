// damned_waters/engine/include/dw/sound.hpp
// Purpose: what the game's sounds are made of and when they're due, as pure logic: the table of
// events (a shot is a dozen recordings stacked, each with its own level and moment), picking takes so
// the same one never comes twice running, what kind of space and floor a room is, a foot meeting the
// floor in the animation, his breath, and which of a Drowned's noises may cut off which. The bank
// that holds the recordings and hands them to the mixer (dw/mixer.hpp) is here too; it needs no audio
// device, so tests and tools/audio's mock fight use it as it is. Unit-tested (tests/test_sound.cpp).
//
// ELI5: a kitchen. The table is the recipe book, the takes are the ingredients, the mixer is the
// stove. Nobody serves the same plate twice in a row.
#ifndef DW_SOUND_HPP
#define DW_SOUND_HPP
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <map>
#include <memory>
#include <string>
#include <string_view>
#include <vector>

#include "dw/mixer.hpp"

namespace dw::snd {

using mix::Bus;
using mix::Space;
using mix::Vec;

// What's underfoot.
enum class Floor : int { Marble, Wood, Cobble, Water, Count };
constexpr const char* FLOOR_NAME[] = {"marble", "wood", "cobble", "water"};
constexpr const char* SPACE_NAME[] = {"small", "hall", "vast", "tunnel", "street"};
// Who a Drowned was: the office worker under his mussels, the woman in the summer dress and her eels,
// Pieter, swollen, his arm picked by crayfish (their order is the cast's: Character::make's variant).
constexpr const char* WHO_NAME[] = {"mussel", "eel", "pieter"};
constexpr int WHOS = 3;

// ── The events ───────────────────────────────────────────────────────────────────
// One recording in an event. file: a set of takes (file_1.wav, file_2.wav ...); "{space}", "{floor}"
// and "{who}" in it are filled in with where he is, what's underfoot and whose voice it is.
struct Layer {
    const char* file = nullptr;
    float level = 0;               // dB
    float delay = 0;               // ms after the event
    float cents = 60;              // pitch: up to this far either way, each time
    float wander = 1.0f;           // dB: level, the same
    float send = 0.35f;            // to the room's reverb (a gun's own tail is baked: 0)
    Bus bus = Bus::World;
    bool throat = false;           // it's a voice: a new one from the same throat shuts it up
};
constexpr int LAYERS = 8;
struct Event {
    const char* name = nullptr;
    int priority = 2;              // 5 the shot and the tell before a bite .. 0 cloth and drips (the voice limit)
    Layer layer[LAYERS];
    // What it leans on: the ambience (a gunshot), the shot's own ringing (a hit, so it's heard).
    Bus duck = Bus::Count;
    float duck_db = 0, duck_hold = 0, duck_release = 0;
};
const Event* events(int& count);

// ── Takes ────────────────────────────────────────────────────────────────────────
// The next take of `n`: any but the last (and, with four or more, the one before it).
struct Picker {
    int last = -1, before = -1;
    int next(int n, uint32_t r) {
        if (n <= 1) return 0;
        int out[2] = {last, n >= 4 ? before : -1};   // (left out)
        if (out[0] > out[1]) std::swap(out[0], out[1]);
        if (out[0] == out[1]) out[0] = -1;
        const int left = n - int(out[0] >= 0) - int(out[1] >= 0);
        int k = int(r % uint32_t(left));
        for (int o : out) if (o >= 0 && k >= o) ++k;
        before = last;
        last = k;
        return k;
    }
};

// ── Where he is ──────────────────────────────────────────────────────────────────
// w, d, h: the room (m). hard: a stone floor. under: below the street, or standing in water.
Space space_of(float w, float d, float h, bool hard, bool under, bool sky);
// The room file's "footsteps" word; a street's "marble" is really wet brick and setts.
Floor floor_of(std::string_view footsteps, bool sky);

// ── A foot meeting the floor ─────────────────────────────────────────────────────
// Fed where the ankle is every frame; says when the foot comes down. Not by its height: a foot swings
// forward within a finger's breadth of the floor for half its way. It's down when it stops: it flies at
// two or three times his own speed, and the moment the heel takes the ground it brakes. It watches the
// animation itself, so whatever he does (walks, limps, hops aside, comes down off a kick) the sound is on
// the foot; and a Drowned's dragged foot, which never leaves the floor, is heard when it's hauled to rest.
struct Foot {
    static constexpr float SWING = 0.7f;    // m/s: it's on its way
    static constexpr float BRAKE = 0.24f;   // of the fastest it went: the heel is down
    static constexpr float STILL = 0.55f;   // m/s: it has settled; only now can it leave again
    static constexpr float NEAR = 0.07f;    // m above where it stands: not while it's still in the air
    static constexpr float JUMP = 14.0f;    // m/s: nobody's foot; he's been put somewhere else
    float x = 0, z = 0, rest = 0, top = 0;
    bool known = false, swinging = false, settled = true;
    bool update(float ax, float ay, float az, float dt) {
        if (!known) { known = true; x = ax; z = az; rest = ay; return false; }
        if (dt <= 0) return false;
        const float v = std::hypot(ax - x, az - z) / dt;
        x = ax;
        z = az;
        if (v > JUMP) { swinging = false; return false; }
        rest = std::min(rest + dt * 0.01f, ay);   // (it learns where the floor is)
        if (!swinging) {
            settled = settled || v < STILL;
            if (settled && v > SWING) { swinging = true; top = v; }
            return false;
        }
        top = std::max(top, v);
        if (v > std::max(top * BRAKE, 0.3f) || ay > rest + NEAR) return false;
        swinging = settled = false;
        return true;
    }
    void forget() { known = swinging = false; settled = true; }
};

// A body going down: its chest, falling past knee height. Once a fall.
struct Fall {
    static constexpr float LOW = 0.40f, STANDING = 0.75f;   // m
    bool armed = false;
    bool update(float chest, bool down) {
        if (chest > STANDING) armed = true;
        if (!armed || !down || chest > LOW) return false;
        armed = false;
        return true;
    }
};

// Something swung forward and brought down, then hauled back (a crawler's arm): true on the frame it
// starts to pull, a hand's breadth after it reached as far as it goes.
struct Reach {
    static constexpr float HAUL = 0.015f, SWING = 0.06f;   // m
    float far = -1e9f, near = 1e9f;
    bool out = false;
    bool update(float r) {
        near = std::min(near, r);
        if (!out) { if (r > near + SWING) { out = true; far = r; } return false; }
        far = std::max(far, r);
        if (r > far - HAUL) return false;
        out = false;
        near = r;
        return true;
    }
};

// ── His breath ───────────────────────────────────────────────────────────────────
// Running winds him, standing brings it back; hurt, he never quite gets it back. Says when a breath
// goes in or out and how hard it is (0..1): under QUIET it can't be heard.
struct Breath {
    static constexpr float QUIET = 0.22f;
    float effort = 0, t = 0;
    bool in = false;
    enum Now { None, In, Out };
    Now update(float dt, float speed, float run_speed, float hurt, bool held) {
        const float want = std::clamp((speed / run_speed - 0.55f) / 0.45f, 0.0f, 1.0f);
        effort += want > effort ? (want - effort) * (1.0f - std::exp(-dt / 5.0f)) : (want - effort) * (1.0f - std::exp(-dt / 7.0f));
        if (held) { t = std::max(t, 0.12f); return None; }   // aiming, he holds it; and he doesn't sigh mid-dodge
        t -= dt;
        if (t > 0) return None;
        in = !in;
        const float k = level(hurt), beat = 3.6f - 2.45f * k;    // s, in and out
        t = beat * (in ? 0.44f : 0.56f);
        return k < QUIET ? None : in ? In : Out;
    }
    float level(float hurt) const { return std::clamp(std::max(effort, 0.55f * hurt) + 0.25f * effort * hurt, 0.0f, 1.0f); }
};

// ── A Drowned's throat ───────────────────────────────────────────────────────────
// Which noise may cut off the one it's making. The tell before a bite always sounds; a groan never
// talks over anything; nothing follows a death.
enum class Cue : int { Idle, Alert, Hurt, Attack, Windup, Death };
struct Throat {
    Cue now = Cue::Idle;
    float left = 0;                         // s of it still to come
    float since_hurt = 9;
    bool silent = false;                    // dead
    bool may(Cue c) const {
        if (silent) return false;
        if (c == Cue::Death || c == Cue::Windup || c == Cue::Attack) return true;
        if (c == Cue::Hurt) return since_hurt > 0.18f && !(now == Cue::Windup && left > 0.6f);
        return left <= 0 || (c == Cue::Alert && now == Cue::Idle);
    }
    void say(Cue c, float seconds) {
        now = c;
        left = seconds;
        if (c == Cue::Hurt) since_hurt = 0;
        if (c == Cue::Death) silent = true;
    }
    void tick(float dt) { left = std::max(0.0f, left - dt); since_hurt += dt; }
};

// ── The bank ─────────────────────────────────────────────────────────────────────
// How to play an event, this time.
struct How {
    float volume = 1;
    float cents = 0;               // a steady shift, on top of each layer's own wander
    bool placed = false;
    Vec at;
    float muffle = 0;              // 0..1: something solid between it and him
    int owner = 0, throat = 0;
    int who = 0;                   // "{who}"
    int floor = -1;                // "{floor}", if not the room's
    float delay = 0;               // s
};

class Bank {
public:
    Bank();
    ~Bank();
    // Every .wav in `dir`, read into memory once. Returns how many.
    int load(const std::string& dir);
    // An event by name, or a set of takes no event mentions (as one plain layer). Returns how long it
    // sounds (s; 0: no such thing, or none of its recordings are there). No disk, nothing allocated.
    float play(std::string_view name, const How& how = {});
    void ambience(std::string_view name, float volume, float fade = 1.2f);
    void place(Space s, Floor f);          // the room he's in now
    Space space() const { return space_; }
    Floor floor() const { return floor_; }
    bool has(std::string_view set) const { return find_set(set) >= 0; }
    int takes(std::string_view set) const { const int k = find_set(set); return k < 0 ? 0 : int(sets_[size_t(k)].take.size()); }
    size_t bytes() const { return bytes_; }
    mix::Mixer& mixer() { return *mixer_; }
    // Sets the table asks for that aren't there ("" when all is well): a test and the log use it.
    std::string missing() const;
    // Every set name an event's layer can turn into.
    static std::vector<std::string> names(const Layer& l);

private:
    struct Set { std::string name; std::vector<mix::Clip> take; Picker pick; };
    enum class By : int { Nothing, Space, Floor, Who };
    struct Ready { By by = By::Nothing; int set[5] = {-1, -1, -1, -1, -1}; };
    struct Known { std::string_view name; int event = -1, set = -1; };
    int find_set(std::string_view n) const;
    float sound(const Layer& l, int set, int priority, const How& h, float gain);
    uint32_t rnd() { rng_ ^= rng_ << 13; rng_ ^= rng_ >> 17; rng_ ^= rng_ << 5; return rng_; }
    float swing() { return float(rnd() & 0xFFFF) / 32767.5f - 1.0f; }   // -1..1
    std::vector<Set> sets_;                // sorted by name
    std::vector<Known> known_;             // events and loose sets, sorted
    std::vector<Ready> ready_;             // per event, LAYERS each: which sets it comes down to
    std::unique_ptr<mix::Mixer> mixer_;
    size_t bytes_ = 0;
    Space space_ = Space::Small;
    Floor floor_ = Floor::Wood;
    uint32_t rng_ = 0x2468ACE1u;
};

}  // namespace dw::snd
#endif
