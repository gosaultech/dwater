// damned_waters/engine/include/dw/face.hpp
// Purpose: what his face does. The game says what is going on (Cue: he's aiming, something is close, he's hurt, he's looking
// about); here that becomes how far each small move of the face goes (the brows, the lids, the lips: tools/characters/faces.py),
// when he blinks, and where his eyes and then his head turn. A face is never one expression switched for another: every feeling
// comes on and wears off at its own pace, the strongest has first say, and under them all he breathes, blinks and glances.
// Pure, unit-tested (tests/test_face.cpp); src/character_face.cpp puts it on the mesh.
//
// ELI5: a puppeteer with two dozen strings and a list of what each feeling pulls. Several feelings pull at once; fear pulls first.
#ifndef DW_FACE_HPP
#define DW_FACE_HPP
#include <array>
#include <cstddef>
#include <cstdint>

namespace dw::face {
using std::size_t;

enum Move : int {
    BROW_DOWN_L, BROW_DOWN_R, BROW_IN_UP_L, BROW_IN_UP_R, BROW_UP_L, BROW_UP_R, LID_SHUT_L, LID_SHUT_R, LID_WIDE_L, LID_WIDE_R, SQUINT_L, SQUINT_R,
    NOSE_WRINKLE, NOSTRILS, MOUTH_OPEN, LIPS_PART, LIPS_PRESS, SMILE_L, SMILE_R, FROWN_L, FROWN_R, SNARL_L, SNARL_R, GRIMACE, ASIDE, PUCKER, NECK_TENSE, MOVES
};
constexpr const char* MOVE_NAME[MOVES] = {
    "brow_down_l", "brow_down_r", "brow_in_up_l", "brow_in_up_r", "brow_up_l", "brow_up_r", "lid_shut_l", "lid_shut_r", "lid_wide_l", "lid_wide_r", "squint_l", "squint_r",
    "nose_wrinkle", "nostrils", "mouth_open", "lips_part", "lips_press", "smile_l", "smile_r", "frown_l", "frown_r", "snarl_l", "snarl_r", "grimace", "aside", "pucker", "neck_tense"};
using Weights = std::array<float, MOVES>;

// The feelings, the one with first say on his face first.
enum Mood : int { DEAD, PAIN, FEAR, FOCUS, STRAIN, READ, WARY, WORN, WONDER, DOUBT, INTENT, MOODS };
constexpr const char* MOOD_NAME[MOODS] = {"dead", "pain", "fear", "focus", "strain", "read", "wary", "worn", "wonder", "doubt", "intent"};
const Weights& look_of(Mood m);      // what a feeling at its full does to a face
const Weights& at_rest();            // and what his does when he feels nothing much: tired, a little on his guard, never empty

struct Look { float yaw = 0, pitch = 0; };                           // radians; yaw + to his left, pitch + up

struct Cue {
    bool aiming = false, fired = false, reloading = false;          // (fired: this frame)
    float danger = 0;                                                // 0..1: how close something that would kill him is, that he knows of
    float fight = 0, cry = 0;                                        // 0..1: he has got over the fright and is fighting it; how loud he cries out
    bool grabbed = false, struck = false;                            // it has hold of him; it hurt him (this frame)
    float hurt = 0;                                                  // 0..1: how badly off he is
    float effort = 0;                                                // 0..1: running, kicking, dodging
    bool reading = false, dead = false;
    bool sees = false, keen = false;                                 // something to look at (keen: he can't take his eyes off it)
    Look at{};                                                       // which way it is from the way his chest faces
};

class Face {
public:
    explicit Face(unsigned seed = 7) : rng_(seed * 2654435761u + 1) {}
    void update(float dt, const Cue& c);
    const Weights& weights() const { return w_; }
    float breath() const { return breath_; }     // where he is in a breath (loops): his chest goes with it (dw/stride.hpp)
    Look head() const { return head_; }          // how far his head has turned, on top of the pose
    Look eyes() const { return eyes_; }          // and his eyes in it
    float feels(Mood m) const { return mood_[size_t(m)]; }
    bool blinking() const { return blink_ >= 0; }
    void feel(Mood m, float k) { mood_[size_t(m)] = k; }   // (a tool: this and no other, at once)
    void hold(bool on) { held_ = on; }                     // (a tool: stay as felt)
    void pull(Move m, float k) { pulled_[size_t(m)] = k; }  // (a tool: one string, on top of the rest)

private:
    void mouth(float dt, const Cue& c, Weights& w);   // what it does by itself: it is never still for long
    float rnd();                                 // 0..1
    float between(float a, float b) { return a + (b - a) * rnd(); }
    std::array<float, MOODS> mood_{};
    Weights w_{}, drift_{}, drift_to_{}, pulled_{};
    Look head_{}, eyes_{}, glance_{};
    float blink_ = -1, next_blink_ = 1.5f, next_glance_ = 0, next_mind_ = 0, next_drift_ = 0, breath_ = 0, wince_ = 0, squeeze_ = 0, scared_ = 0;
    enum Habit { NONE, PURSE, SIGH, SWALLOW, CORNER, BITE, SPEAK, HABITS };
    Habit habit_ = NONE;                         // the small thing his mouth is doing
    float habit_t_ = 0, habit_for_ = 1, next_habit_ = 0.8f, side_ = 1;
    int again_ = 0;                              // blinks to follow this one
    Mood mind_ = WONDER;                         // what goes through him as he looks round
    float mind_k_ = 0.6f;
    std::uint32_t rng_;
    bool held_ = false;
};

}  // namespace dw::face
#endif
