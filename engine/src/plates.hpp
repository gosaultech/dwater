// damned_waters/engine/src/plates.hpp
// Purpose: the painted plates (colour + depth per camera shot) of the rooms around him, kept ready
// on the GPU. With seamless doors and many short shots, the next shot's picture must already be
// there the moment he crosses into its zone, so the plates of the shots near him (dw/streaming.hpp)
// are decoded on a worker thread in the background and uploaded a couple per frame; ones he's left
// well behind are let go. If he outruns it, the plate is loaded on the spot (a hitch, never a
// missing picture).
//
// ELI5: a stage crew that sets up the next scene's backdrops in the wings while the current scene
// plays, and strikes the ones nobody will need.
#ifndef DW_PLATES_HPP
#define DW_PLATES_HPP
#include <raylib.h>

#include <condition_variable>
#include <cstdint>
#include <deque>
#include <map>
#include <mutex>
#include <set>
#include <string>
#include <thread>
#include <utility>
#include <vector>

#include "dw/film.hpp"

namespace dw {

class PlateStore {
public:
    using Pair = std::pair<Texture2D, Texture2D>;   // colour, depth
    // dir: game/assets/rooms
    void start(const std::string& dir);
    void stop();
    // Decode this room's shots in the background (no-op if they're loaded or on their way).
    void want(const std::string& room, const std::vector<std::string>& shots);
    // Load this room's shots now if they aren't (blocking): the room he's standing in.
    bool need(const std::string& room, const std::vector<std::string>& shots);
    // Upload what the worker has decoded: at most `budget` plates this frame.
    void pump(int budget = 2);
    // Decode these plates in the background ("room/shot" keys; no-op for ones loaded or on their way).
    void want(const std::vector<std::string>& keys);
    // Let go of every plate not in `keep` ("room/shot" keys), and stop decoding ones not in it.
    void keep_only(const std::set<std::string>& keep);
    const Pair* get(const std::string& room, const std::string& shot) const;
    bool has(const std::string& room, const std::string& shot) const { return get(room, shot) != nullptr; }
    // The painted depth (m along the camera's view) at (u, v) on a loaded plate, from a small copy
    // kept on the CPU (SMALL_W x SMALL_H; reach: the room's, dw/room_spec.hpp): is he behind something in the painting? -1: not loaded.
    float depth_at(const std::string& room, const std::string& shot, float u, float v, float reach) const;
    static constexpr int SMALL_W = 320, SMALL_H = 180;
    // A shot's filmed fire (dw/film.hpp), streamed after its plate and put on the GPU a band a frame, so a big sheet never
    // costs a frame; null until all of it is there (or if the shot has none). flame: one number a pixel; smoke: two (firelight, hidden).
    struct Film { Texture2D flame{}, smoke{}; film::Reel reel; };
    const Film* film(const std::string& room, const std::string& shot) const;
    void wait_film(const std::string& room, const std::string& shot);           // (for a still: stops until it is on the card)

private:
    struct Job { std::string room, shot; bool film = false; };
    struct Rising { std::string key; Image flame{}, smoke{}; Film film; int row = 0; };       // a sheet on its way up
    void want_film(const std::string& room, const std::string& shot);             // (m_ held)
    void raise_films();
    std::map<std::string, Film> films_;
    std::deque<Rising> rising_;             // the worker's (m_ held) and then the main thread's
    std::set<std::string> film_queued_;
    struct Done { std::string room, shot; Image color{}, depth{}; std::vector<uint16_t> small; };
    void work();
    bool upload(const std::string& room, const std::string& shot, Image& c, Image& d, std::vector<uint16_t>&& small);
    std::string dir_;
    std::map<std::string, std::map<std::string, Pair>> loaded_;
    std::map<std::string, std::vector<uint16_t>> small_;   // "room/shot": the depth, small, on the CPU
    std::set<std::string> queued_;           // "room/shot" sent to the worker and not yet uploaded
    std::deque<Job> jobs_;
    std::deque<Done> done_;
    std::mutex m_;
    std::condition_variable cv_;
    std::thread worker_;
    bool quit_ = false;
};

}  // namespace dw
#endif
