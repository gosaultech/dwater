// damned_waters/engine/src/audio.cpp
// Purpose: see audio.hpp.
#include "audio.hpp"

#include <atomic>
#include <cstdlib>

namespace dw {
namespace {
std::atomic<mix::Mixer*> desk{nullptr};   // (raylib's callback carries no pointer of ours)
void pull(void* out, unsigned int frames) {
    if (mix::Mixer* m = desk.load(std::memory_order_acquire)) m->mix(static_cast<float*>(out), int(frames));
}
}  // namespace

bool SoundBank::init(const std::string& dir) {
    if (const char* p = std::getenv("DW_SOUND_LOG")) log_ = std::fopen(p, "w");
    if (!IsAudioDeviceReady()) {
        InitAudioDevice();
        owns_device_ = IsAudioDeviceReady();
    }
    ready_ = IsAudioDeviceReady();
    if (!ready_) return false;
    const double t0 = GetTime();
    const int files = bank_.load(dir);
    TraceLog(LOG_INFO, "SOUND: %d recordings, %.1f MB, in %.0f ms", files, double(bank_.bytes()) / 1048576.0, (GetTime() - t0) * 1000.0);
    if (const std::string gone = bank_.missing(); !gone.empty()) TraceLog(LOG_WARNING, "SOUND: not there: %s", gone.c_str());
    desk.store(&bank_.mixer(), std::memory_order_release);
    out_ = LoadAudioStream(unsigned(mix::RATE), 32, 2);
    SetAudioStreamCallback(out_, pull);   // the card asks, the mixer answers: no buffer of ours in between
    SetAudioStreamVolume(out_, 1.0f / 0.6875f);   // (raylib's pan law takes 3.3 dB off a stream sat in the middle: given back)
    PlayAudioStream(out_);
    return true;
}

void SoundBank::shutdown() {
    if (ready_) {
        StopAudioStream(out_);
        UnloadAudioStream(out_);
        desk.store(nullptr, std::memory_order_release);
    }
    out_ = {};
    if (owns_device_) CloseAudioDevice();
    if (log_) std::fclose(log_);
    log_ = nullptr;
    ready_ = owns_device_ = false;
}

float SoundBank::play(std::string_view name, const snd::How& h) {
    if (log_) {
        std::fprintf(log_, "%.4f play %.*s vol=%.3f", when(), int(name.size()), name.data(), h.volume);
        if (h.placed) std::fprintf(log_, " at=%.2f,%.2f,%.2f", h.at.x, h.at.y, h.at.z);
        std::fprintf(log_, " muffle=%.2f owner=%d throat=%d who=%d floor=%d cents=%.0f delay=%.3f\n", h.muffle, h.owner, h.throat, h.who, h.floor, h.cents, h.delay);
    }
    return ready_ ? bank_.play(name, h) : 0.0f;
}

void SoundBank::listen(Vector3 ear, Vector3 right) {
    ++frame_;
    if (log_) std::fprintf(log_, "%.4f listen %.2f %.2f %.2f %.3f %.3f %.3f\n", when(), ear.x, ear.y, ear.z, right.x, right.y, right.z);
    if (ready_) bank_.mixer().listen({ear.x, ear.y, ear.z}, {right.x, right.y, right.z});
}

void SoundBank::move(int owner, Vector3 at, float muffle) {
    if (log_) std::fprintf(log_, "%.4f move %d %.2f %.2f %.2f %.2f\n", when(), owner, at.x, at.y, at.z, muffle);
    if (ready_) bank_.mixer().move(owner, {at.x, at.y, at.z}, muffle);
}

void SoundBank::quiet(float seconds) {
    if (log_) std::fprintf(log_, "%.4f quiet %.2f\n", when(), seconds);
    if (ready_) bank_.mixer().quiet(seconds);
}

void SoundBank::place(snd::Space s, snd::Floor f) {
    if (log_) std::fprintf(log_, "%.4f place %s %s\n", when(), snd::SPACE_NAME[int(s)], snd::FLOOR_NAME[int(f)]);
    bank_.place(s, f);
}

void SoundBank::ambience(std::string_view name, float volume) {
    if (log_) std::fprintf(log_, "%.4f ambience %.*s %.2f\n", when(), int(name.size()), name.empty() ? "" : name.data(), volume);
    if (ready_) bank_.ambience(name, volume);
}

}  // namespace dw
