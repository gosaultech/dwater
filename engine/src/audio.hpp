// damned_waters/engine/src/audio.hpp
// Purpose: the game's sound, plugged into the sound card. The recordings, the table of events and the
// mixing are in dw/sound.hpp and dw/mixer.hpp (pure, tested); this opens the device and lets it pull
// the mix, a few milliseconds at a time, straight out of memory. Without a device (a headless run)
// everything quietly does nothing.
// DW_SOUND_LOG=<file>: everything asked for, frame by frame, device or no device, as a script the
// mixdown tool (mixdown.cpp) turns back into a WAV: to check that a sound is on its frame, or to hear
// a playthrough that ran on a machine with no sound card.
#ifndef DW_AUDIO_HPP
#define DW_AUDIO_HPP
#include <raylib.h>
#include <cstdio>
#include <string>
#include <string_view>

#include "dw/sound.hpp"

namespace dw {

class SoundBank {
public:
    bool init(const std::string& dir);   // every recording in dir, into memory; false if there's no audio device
    void shutdown();
    // By name: an event of the table (dw/sound.hpp), or a loose recording. In the middle: his own
    // sounds and the interface. Returns how long it lasts (s; 0: nothing plays).
    float play(std::string_view name, float volume = 1.0f) { snd::How h; h.volume = volume; return play(name, h); }
    float play(std::string_view name, const snd::How& how);
    // From a point in the room; `how` says the rest (whose it is, what's in between).
    float play_at(std::string_view name, Vector3 at, float volume = 1.0f, snd::How how = {}) {
        how.volume = volume;
        how.placed = true;
        how.at = {at.x, at.y, at.z};
        return play(name, how);
    }
    void listen(Vector3 ear, Vector3 right);                       // once a frame
    void move(int owner, Vector3 at, float muffle);                // its sounds go with it
    void quiet(float seconds);                                     // everything but the ambience dies away
    void place(snd::Space s, snd::Floor f);                        // the room he's walked into: its echo, its floor
    snd::Floor floor() const { return bank_.floor(); }
    void ambience(std::string_view name, float volume = 1.0f);     // the room's own loop ("": silence)
    bool ready() const { return ready_; }

private:
    snd::Bank bank_;
    AudioStream out_{};
    bool ready_ = false, owns_device_ = false;
    std::FILE* log_ = nullptr;
    long frame_ = 0;                                               // (the log's clock: 60 a second)
    double when() const { return double(frame_) / 60.0; }
};

}  // namespace dw
#endif
