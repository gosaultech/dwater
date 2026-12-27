// damned_waters/engine/src/mixdown.cpp
// Purpose: the game's own mixer run to a file instead of a sound card:
//   dw_mixdown <sounds dir> <script> <out.wav> [tail seconds]
// The script is what DW_SOUND_LOG writes (audio.cpp), a line each: "<seconds> <what> ...": play, listen,
// move, place, ambience, quiet, or "end". So a playthrough on a silent machine can be heard, and the
// audition reel's fight (tools/audio/reel.py) goes through the very mix the player gets. Says how loud
// it came out, what the limiter did, and what a moment of mixing costs.
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iostream>
#include <sstream>

#include "dw/sound.hpp"

using namespace dw;

namespace {
int index_of(const std::string& s, const char* const* names, int n) {
    for (int i = 0; i < n; ++i) if (s == names[i]) return i;
    return 0;
}

snd::How read_how(std::istringstream& in) {
    snd::How h;
    std::string kv;
    while (in >> kv) {
        const size_t e = kv.find('=');
        if (e == std::string::npos) continue;
        const std::string k = kv.substr(0, e);
        const char* v = kv.c_str() + e + 1;
        if (k == "vol") h.volume = float(std::atof(v));
        else if (k == "at") h.placed = std::sscanf(v, "%f,%f,%f", &h.at.x, &h.at.y, &h.at.z) == 3;
        else if (k == "muffle") h.muffle = float(std::atof(v));
        else if (k == "owner") h.owner = std::atoi(v);
        else if (k == "throat") h.throat = std::atoi(v);
        else if (k == "who") h.who = std::atoi(v);
        else if (k == "floor") h.floor = std::isdigit(static_cast<unsigned char>(*v)) || *v == '-' ? std::atoi(v) : index_of(v, snd::FLOOR_NAME, int(snd::Floor::Count));
        else if (k == "cents") h.cents = float(std::atof(v));
        else if (k == "delay") h.delay = float(std::atof(v));
    }
    return h;
}

void put32(std::ofstream& f, uint32_t v) { f.write(reinterpret_cast<const char*>(&v), 4); }
void put16(std::ofstream& f, uint16_t v) { f.write(reinterpret_cast<const char*>(&v), 2); }
}  // namespace

int main(int argc, char** argv) {
    if (argc < 4) { std::fprintf(stderr, "usage: dw_mixdown <sounds dir> <script> <out.wav> [tail seconds]\n"); return 1; }
    snd::Bank bank;
    const int files = bank.load(argv[1]);
    std::ifstream script(argv[2]);
    if (!files || !script) { std::fprintf(stderr, "no sounds or no script\n"); return 1; }
    const double tail = argc > 4 ? std::atof(argv[4]) : 2.0;
    std::vector<float> out;
    double worst = 0, total = 0;
    long blocks = 0;
    int most = 0;
    auto run_to = [&](double t) {   // a block at a time, as a sound card asks for it
        constexpr int ASK = 240;
        while (double(out.size() / 2) + ASK <= t * mix::RATE + 0.5) {
            const size_t at = out.size();
            out.resize(at + ASK * 2);
            const auto a = std::chrono::steady_clock::now();
            bank.mixer().mix(out.data() + at, ASK);
            const double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - a).count();
            worst = std::max(worst, ms);
            total += ms;
            ++blocks;
            most = std::max(most, bank.mixer().playing());
        }
    };
    std::string line;
    double last = 0;
    while (std::getline(script, line)) {
        std::istringstream in(line);
        double t = 0;
        std::string what;
        if (!(in >> t >> what) || line[0] == '#') continue;
        run_to(t);
        last = std::max(last, t);
        if (what == "play") { std::string n; in >> n; const snd::How h = read_how(in); if (bank.play(n, h) <= 0) std::fprintf(stderr, "nothing plays for '%s'\n", n.c_str()); }
        else if (what == "listen") { mix::Vec e, r; in >> e.x >> e.y >> e.z >> r.x >> r.y >> r.z; bank.mixer().listen(e, r); }
        else if (what == "move") { int o = 0; mix::Vec a; float m = 0; in >> o >> a.x >> a.y >> a.z >> m; bank.mixer().move(o, a, m); }
        else if (what == "place") { std::string s, f; in >> s >> f; bank.place(snd::Space(index_of(s, snd::SPACE_NAME, mix::SPACES)), snd::Floor(index_of(f, snd::FLOOR_NAME, int(snd::Floor::Count)))); }
        else if (what == "ambience") { std::string n; float v = 0.45f; in >> n >> v; bank.ambience(n, v, 0.2f); }
        else if (what == "quiet") { float s = 0.3f; in >> s; bank.mixer().quiet(s); }
        else if (what == "end") break;
    }
    run_to(last + tail);
    float peak = 0;
    double sum = 0;
    for (float v : out) { peak = std::max(peak, std::fabs(v)); sum += double(v) * v; }
    std::ofstream f(argv[3], std::ios::binary);
    const uint32_t bytes = uint32_t(out.size()) * 3;
    f.write("RIFF", 4); put32(f, 36 + bytes); f.write("WAVEfmt ", 8); put32(f, 16); put16(f, 1); put16(f, 2);
    put32(f, mix::RATE); put32(f, mix::RATE * 6); put16(f, 6); put16(f, 24); f.write("data", 4); put32(f, bytes);
    for (float v : out) {
        const int s = int(std::lround(std::clamp(v, -1.0f, 1.0f) * 8388607.0f));
        const char b[3] = {char(s & 255), char(s >> 8 & 255), char(s >> 16 & 255)};
        f.write(b, 3);
    }
    std::printf("%.1f s, peak %.2f dBFS, rms %.1f dBFS, limiter's deepest %.1f dB, most at once %d, dropped %d; 5 ms of it mixes in %.3f ms (worst %.3f)\n",
                double(out.size() / 2) / mix::RATE, 20 * std::log10(std::max(peak, 1e-6f)), 10 * std::log10(sum / double(std::max<size_t>(out.size(), 1)) + 1e-12),
                20 * std::log10(bank.mixer().reduction()), most, bank.mixer().dropped(), total / double(std::max(blocks, 1L)), worst);
    return 0;
}
