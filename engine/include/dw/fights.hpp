// damned_waters/engine/include/dw/fights.hpp
// Purpose: the action, as pure rules with no window behind them (tests/test_fights.cpp): the kinds of Drowned there are, a
// fight that comes at him in waves, what a dead one leaves behind, and what an exploding gas bottle does.
//
// ELI5: a fight is a concert with a running order. Stepping onto the stage starts it, each act waits for the one before to
// thin out, and nobody plays until the running order says so.
#ifndef DW_FIGHTS_HPP
#define DW_FIGHTS_HPP
#include <algorithm>
#include <cmath>
#include <cstring>
#include <string>
#include <vector>

#include "dw/combat.hpp"

namespace dw {

constexpr int MAX_ENEMIES = 40;   // Drowned on one storey, the ones still waiting for their wave among them

// ── The kinds of Drowned ───────────────────────────────────────────────────────
struct Breed {
    const char* key;                                        // the room data's "kind"
    float hp, speed, turn;                                  // m/s, rad/s
    float reach, bite, attack_range, windup, recovery, alert_time;
    float size;                                             // 1: a person's
    bool tough;                                             // a bullet doesn't stagger it, a headshot alone doesn't finish it
};
inline const Breed& breed(int k) {
    static const Breed T[] = {
        {"verdronkene", 60, 0.85f, 2.2f, 1.7f, 16, 1.25f, 0.85f, 1.1f, 0.7f, 1.0f, false},     // the walker: what most of the city became
        {"loper", 45, 2.3f, 4.2f, 1.7f, 10, 1.3f, 0.62f, 0.9f, 0.3f, 0.97f, false},            // the runner: weak, and on him in seconds
        {"reus", 260, 1.0f, 1.9f, 2.0f, 26, 1.5f, 1.0f, 1.2f, 0.6f, 1.16f, true},              // the giant: it takes a tube of shells
        {"grachtenvorst", 850, 1.35f, 2.1f, 2.4f, 30, 1.9f, 1.0f, 0.95f, 0.5f, 1.36f, true},  // the Canal Prince: there is one
    };
    return T[std::clamp(k, 0, int(std::size(T)) - 1)];
}
inline int breed_by_key(const std::string& key) {   // -1: no such kind in the game yet
    for (int k = 0; k < 4; ++k)
        if (key == breed(k).key) return k;
    return -1;
}
// A limb of a bigger one takes that much more before it comes off.
inline float limb_share(const Breed& b) { return 60.0f / std::max(60.0f, b.hp * 0.5f); }

// ── A fight, in waves ─────────────────────────────────────────────────────────────
struct WaveSpec {
    int left = 0;                    // it comes once no more than this many of the ones before still stand
    float after = 0;                 // ... and this long after (s)
    std::vector<std::string> who;    // the kinds in it
};
struct FightSpec {
    std::string id;
    Rect2 zone{};                    // stepping in here starts it
    std::string flag;                // ... once this is so as well: a flag, or "room/id" of a thing he took ("": nothing)
    std::vector<WaveSpec> waves;
    std::vector<std::string> holds;  // things in the room that won't let him leave while it goes on ("the train")
    std::string hold_text;           // ... and what he thinks then
};
struct Fight {
    enum class Phase { Waiting, On, Won };
    Phase phase = Phase::Waiting;
    int next = 0;                    // the wave still to come
    float gone_on = 0;               // s it has lasted
    static constexpr float LONGEST = 240;   // s: after this it no longer holds him, whatever became of the last one
    bool holding() const { return phase == Phase::On && gone_on < LONGEST; }
    float t = 0;                     // s since the last one thinned out enough
    // inside: he's in its zone (and its flag is up). standing: how many of the ones that came are still up. Returns the wave to
    // let in now, or -1; the last one down turns it to Won.
    int update(float dt, const FightSpec& s, bool inside, int standing) {
        if (phase == Phase::Won) return -1;
        if (phase == Phase::Waiting) {
            if (!inside) return -1;
            phase = Phase::On;
            t = 0;
        }
        gone_on += dt;
        if (next >= int(s.waves.size())) {
            if (standing == 0) phase = Phase::Won;
            return -1;
        }
        const WaveSpec& w = s.waves[size_t(next)];
        if (next > 0 && standing > w.left) { t = 0; return -1; }
        if ((t += dt) < w.after) return -1;
        t = 0;
        return next++;
    }
};

// ── What a dead one leaves ───────────────────────────────────────────────────────────
// Ammunition never runs out for somebody who keeps fighting: the less he carries, the likelier (and the more) the next body has
// some on it, and nobody goes more than four kills without. ELI5: the referee quietly passes the losing side the ball.
struct Carried { int rounds = 0, shells = 0; bool shotgun = false; float health = 100; int meds = 0; };
struct Drop { int item = I_NONE, count = 0; };
struct Droppings {
    static constexpr int WANT_ROUNDS = 75, WANT_SHELLS = 16, DROUGHT = 4;
    int dry = 0;   // kills since the last
    Drop kill(const Carried& c, float roll, float which) {
        const float rounds = std::min(1.0f, float(c.rounds) / WANT_ROUNDS), shells = c.shotgun ? std::min(1.0f, float(c.shells) / WANT_SHELLS) : 1.0f;
        const float need = 1.0f - std::min(rounds, shells);
        if (c.health < 45 && c.meds == 0 && roll < 0.5f) { dry = 0; return {I_MED_S, 1}; }
        if (roll > 0.22f + 0.5f * need && ++dry < DROUGHT) return {};
        dry = 0;
        const bool shell = c.shotgun && which < 0.5f + 0.4f * (rounds - shells);
        return shell ? Drop{I_SHELLS, need > 0.6f ? 6 : 4} : Drop{I_HANDGUN_AMMO, need > 0.6f ? 15 : 10};
    }
};

// How many of these he sweeps up as he passes: one stack of each kind of ammunition and no more, and a dressing only while
// two places in the case stay free, so there is always room for a key. ELI5: a shopper who keeps one hand empty for the door.
inline int sweeps(const Inventory& inv, int item, int count) {
    if (is_medicine(item)) return inv.free_slots() >= 3 ? count : 0;
    const int room = item_spec(item).max_stack - inv.count_of(item);
    return inv.count_of(item) == 0 && inv.free_slots() < 1 ? 0 : std::clamp(room, 0, count);
}

// ── A gas bottle going up ──────────────────────────────────────────────────────────
namespace blast {
constexpr float RADIUS = 4.2f;          // m: nobody past it feels more than the noise
constexpr float CORE = 1.9f;            // m: nobody inside it gets up
constexpr float DAMAGE = 130.0f;        // at the middle, to a Drowned
constexpr float HIM = 45.0f;            // and to him (he was told to keep back)
constexpr float CHAIN = 0.16f;          // s before the next bottle it reaches goes as well
constexpr float NOISE = 30.0f;          // m
inline float share(float d) {           // 1 inside the core, falling to nothing at the edge
    return d <= CORE ? 1.0f : d >= RADIUS ? 0.0f : 1.0f - (d - CORE) / (RADIUS - CORE);
}
// How many limbs one this far off loses.
inline int limbs(float d) { return d <= CORE * 0.7f ? 3 : d <= CORE ? 2 : d <= 2.8f ? 1 : 0; }
// Worth aiming at by itself: a crowd round it, and he's out of its reach.
inline bool tempting(int beside, float from_him) { return beside >= 2 && from_him > RADIUS * 0.95f; }
constexpr float BESIDE = 2.4f;          // m: what "round it" means
}  // namespace blast

}  // namespace dw
#endif
