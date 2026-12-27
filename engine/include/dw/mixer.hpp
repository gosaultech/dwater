// damned_waters/engine/include/dw/mixer.hpp
// Purpose: the game's mixing desk, in plain C++ with no audio device: voices that start on the exact
// sample they're asked for, distance and direction worked out as they play, a cheap reverb shaped like
// the space he's in, buses that duck under a gunshot, and a limiter so nothing ever clips. The game
// thread only drops small notes into a queue; the audio thread (mix) reads them. Nothing is allocated,
// locked, decoded or read from disk once it runs. Tests and tools/audio's mock fight run the very same
// code as the game. Unit-tested (tests/test_mixer.cpp).
//
// ELI5: a sound desk at a gig. Every channel has a fader, a pan and a reverb send; when the big drum
// goes, someone leans on the crowd's fader for a second; and the last box before the speakers catches
// anything too loud a hair before it arrives.
#ifndef DW_MIXER_HPP
#define DW_MIXER_HPP
#include <array>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <vector>

namespace dw::mix {

constexpr int RATE = 48000;        // Hz: what the mix runs at (most sound cards' own)
constexpr int VOICES = 40;         // as many sounds as can play at once ...
constexpr int SPARE = 12;          // ... and places for the ones let go to fade out in
constexpr int BLOCK = 64;          // frames mixed at a time: faders move this often, smoothed in between
constexpr float CEILING = 0.891f;  // -1 dBFS: the loudest a sample ever gets

inline float db(float d) { return std::pow(10.0f, d / 20.0f); }

struct Vec { float x = 0, y = 0, z = 0; };

// The faders a sound can sit on.
enum class Bus : int { World, Weapon, Tail, Voice, Foley, Ambience, Ui, Count };
constexpr int BUSES = int(Bus::Count);

// The kinds of space he can be in: what the walls send back.
enum class Space : int { Small, Hall, Vast, Tunnel, Street, Count };   // a furnished room, a marble hall, a church, a cellar, a street of house fronts
constexpr int SPACES = int(Space::Count);

// ── Distance and direction ───────────────────────────────────────────────────────
// What a sound from `at` is like for a listener at `ear` whose right-hand side is `right`.
struct Heard { float left = 0.7071f, right = 0.7071f, send = 1, cutoff = 20000; };
constexpr float NEAR = 1.6f;       // m: full level within this
constexpr float ROLL = 0.75f;      // how fast it falls off past it (1: as in the open air)
constexpr float PAN_MOST = 0.80f;  // never hard over to one side: both ears hear everything
// muffle (0..1): something solid in between (a wall, a shut door): quieter, and only the low end comes through.
Heard heard(Vec at, Vec ear, Vec right, float muffle);
inline float distance_gain(float d) { return NEAR / (NEAR + ROLL * std::fmax(d - NEAR, 0.0f)); }
inline float distance_cutoff(float d) { return 20000.0f / (1.0f + std::pow(std::fmax(d - 1.0f, 0.0f) / 9.0f, 1.3f)); }

// ── The voice limit ──────────────────────────────────────────────────────────────
// Which playing sound gives way when every place is taken: the least important, and of those the one
// furthest through (it has said most of what it had to say). -1: the newcomer matters less than all of them.
struct Standing { bool on = false; int priority = 0; float progress = 0; };
int gives_way(const Standing* v, int n, int priority);

// ── A recording in memory ────────────────────────────────────────────────────────
struct Clip {
    std::vector<int16_t> pcm;      // interleaved
    int channels = 1, rate = 44100;
    int frames() const { return channels ? int(pcm.size()) / channels : 0; }
};
bool load_wav(const char* path, Clip& out);   // 16-bit PCM, one or two channels

// ── What the game asks for ───────────────────────────────────────────────────────
struct Play {
    const Clip* clip = nullptr;
    float gain = 1, rate = 1;      // rate: playback speed (pitch)
    int delay = 0;                 // frames from now
    Bus bus = Bus::World;
    float send = 0.2f;             // how much goes to the room's reverb
    int priority = 1;
    bool placed = false;           // at a point in the room (else in the middle: his own sounds, the interface)
    Vec at;
    float muffle = 0;
    int owner = 0;                 // whose sound it is: move() carries it along (0: nobody's)
    int throat = 0;                // sounds from one throat never overlap: a new one shuts the last one up (0: not a voice)
    bool loop = false;
    float fade_in = 0;             // s
    float lowcut = 0;              // Hz (0: none)
};

// The reverb and early echoes of a space.
struct SpaceSound {
    float wet;                     // how loud the room answers
    float t60_low, t60_high;       // s: how long its low and high ends ring
    float pre;                     // s before the wash builds
    int taps;
    struct Tap { float s, l, r; } tap[6];   // the first echoes: when, and how loud on each side
    float tap_cut;                 // Hz: what the walls soak up of them
};
const SpaceSound& space_sound(Space s);

class Mixer {
public:
    Mixer();
    // ── the game thread ──
    bool play(const Play& p) { Note n; n.kind = Note::PLAY; n.play = p; return post(n); }
    void listen(Vec ear, Vec right) { Note n; n.kind = Note::LISTEN; n.a = ear; n.b = right; post(n); }
    void move(int owner, Vec at, float muffle) { Note n; n.kind = Note::MOVE; n.i = owner; n.a = at; n.f[0] = muffle; post(n); }
    void hush(int owner, float seconds) { Note n; n.kind = Note::HUSH; n.i = owner; n.f[0] = seconds; post(n); }   // fade out all of this owner's sounds
    void quiet(float seconds) { Note n; n.kind = Note::QUIET; n.f[0] = seconds; post(n); }                       // fade out everything but the ambience
    void space(Space s) { Note n; n.kind = Note::SPACE; n.i = int(s); post(n); }
    void ambience(const Clip* c, float gain, float fade) { Note n; n.kind = Note::AMBIENCE; n.play.clip = c; n.f[0] = gain; n.f[1] = fade; post(n); }
    // Lean on a bus: down by `depth` dB at once, held, then back up over `release` seconds.
    void duck(Bus b, float depth_db, float hold, float release) { Note n; n.kind = Note::DUCK; n.i = int(b); n.f[0] = depth_db; n.f[1] = hold; n.f[2] = release; post(n); }
    // ── the audio thread ──
    void mix(float* stereo, int frames);
    // ── for tests and the log ──
    int playing() const { return playing_.load(std::memory_order_relaxed); }
    float reduction() const { return worst_gain_; }   // the limiter's lowest gain so far
    int dropped() const { return dropped_.load(std::memory_order_relaxed); }

private:
    struct Note {
        enum Kind { PLAY, LISTEN, MOVE, HUSH, QUIET, SPACE, AMBIENCE, DUCK } kind = PLAY;
        Play play;
        int i = 0;
        float f[3]{};
        Vec a, b;
    };
    static constexpr unsigned NOTES = 512;   // (a power of two)
    std::array<Note, NOTES> notes_;
    std::atomic<unsigned> head_{0}, tail_{0};
    std::atomic<int> playing_{0}, dropped_{0};
    bool post(const Note& n);
    void take(const Note& n);

    struct Voice {
        Play p;
        bool on = false, letting_go = false;
        int wait = 0;
        double pos = 0;
        float step = 1;
        float gl = 0, gr = 0, gs = 0;          // the faders where they are now
        float fade = 1, fade_step = 0;         // the envelope (fading in, or let go)
        float cut = 20000;
        float lp1[2]{}, lp2[2]{}, hp[2]{};     // the distance filter's memory (two poles), and the low cut's
        bool fresh = true;
        unsigned born = 0;
    };
    void start(const Play& p);
    void let_go(Voice& v, float seconds);
    void render(Voice& v, int n);
    void reverb(float* out, int n);
    void limit(float* out, int n);

    std::array<Voice, VOICES + SPARE> v_;
    unsigned births_ = 0;
    Vec ear_, right_{1, 0, 0};
    // the buses, a block at a time
    float bus_[BUSES][BLOCK * 2]{}, send_[BLOCK * 2]{};
    struct Duck { float now = 1, depth = 1, hold = 0, release = 0.3f; } duck_[BUSES];
    // ambience: two decks, one fading into the other
    struct Deck { const Clip* clip = nullptr; double pos = 0; float gain = 0, target = 0, step = 0; } deck_[2];
    int on_deck_ = 0;
    // reverb: eight delay lines feeding each other (each loses a little of its top on every round), and
    // the first echoes read straight off a tape of what went in
    static constexpr int LINES = 8, LINE_MAX = 4096, TAP_MAX = 16384;
    float line_[LINES][LINE_MAX]{}, lp_[LINES]{}, keep_[LINES]{}, damp_[LINES]{};
    float ap_[2][2][1024]{};
    float tape_[2][TAP_MAX]{}, tap_lp_[2]{};
    float share_[SPACES]{};                  // each space's share of the echoes: rooms fade into each other
    unsigned at_ = 0;
    Space space_ = Space::Small;
    void tune(Space s);
    // the limiter: the gain each sample needs, the lowest of the next LOOK, eased over as many
    static constexpr int LOOK = 64;
    float late_[LOOK][2]{}, box_[LOOK]{};
    struct Low { float g; unsigned at; } low_[LOOK]{};   // (a sliding minimum)
    unsigned low_head_ = 0, low_tail_ = 0, now_ = 0;
    float env_ = 1, worst_gain_ = 1;
};

}  // namespace dw::mix
#endif
