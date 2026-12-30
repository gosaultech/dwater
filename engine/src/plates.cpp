// damned_waters/engine/src/plates.cpp
// Purpose: see plates.hpp. The worker only reads and decodes PNGs (CPU); textures are made on the
// main thread, which owns the OpenGL context.
#include "plates.hpp"

#include <rlgl.h>

#include <algorithm>

#include "dw/core.hpp"

namespace dw {
namespace {
std::string key(const std::string& room, const std::string& shot) { return room + "/" + shot; }

// The depth picture, every few pixels (the nearest one: depth bytes are never blended), as the
// 16-bit values it holds.
std::vector<uint16_t> shrink(const Image& d) {
    std::vector<uint16_t> out;
    if (d.data == nullptr || d.width <= 0 || d.height <= 0) return out;
    constexpr int W = PlateStore::SMALL_W, H = PlateStore::SMALL_H;
    out.resize(size_t(W) * H);
    const int bpp = d.format == PIXELFORMAT_UNCOMPRESSED_R8G8B8 ? 3 : d.format == PIXELFORMAT_UNCOMPRESSED_R8G8B8A8 ? 4 : 0;
    const auto* px = static_cast<const unsigned char*>(d.data);
    for (int y = 0; y < H; ++y)
        for (int x = 0; x < W; ++x) {
            const int sx = std::min(d.width - 1, int((float(x) + 0.5f) * float(d.width) / W));
            const int sy = std::min(d.height - 1, int((float(y) + 0.5f) * float(d.height) / H));
            int hi, lo;
            if (bpp) {
                const unsigned char* p = px + (size_t(sy) * size_t(d.width) + size_t(sx)) * size_t(bpp);
                hi = p[0];
                lo = p[1];
            } else {
                const Color c = GetImageColor(d, sx, sy);
                hi = c.r;
                lo = c.g;
            }
            out[size_t(y) * W + size_t(x)] = uint16_t(hi * 256 + lo);
        }
    return out;
}
}  // namespace

void PlateStore::start(const std::string& dir) {
    dir_ = dir;
    quit_ = false;
    worker_ = std::thread([this] { work(); });
}

namespace {
// A shot's painting: a JPEG since the big plates (tools/pipeline/depth_pack.py), a PNG before.
Image painting(const std::string& base) {
    const std::string jpg = base + "_color.jpg";
    return LoadImage(FileExists(jpg.c_str()) ? jpg.c_str() : (base + "_color.png").c_str());
}
// The smoke's sheet: its firelight in the upper half, how much it hides in the lower; together, two numbers a pixel.
Image halves(Image im) {
    ImageFormat(&im, PIXELFORMAT_UNCOMPRESSED_GRAYSCALE);
    if (!im.data) return im;
    const int w = im.width, h = im.height / 2;
    const size_t n = size_t(w) * size_t(h);
    auto* two = static_cast<unsigned char*>(RL_MALLOC(n * 2));
    const auto* one = static_cast<const unsigned char*>(im.data);
    for (size_t i = 0; i < n; ++i) two[2 * i] = one[i], two[2 * i + 1] = one[n + i];
    UnloadImage(im);
    return {two, w, h, 1, PIXELFORMAT_UNCOMPRESSED_GRAY_ALPHA};
}
template <class F> void drop(const F& f) {
    if (f.flame.id) UnloadTexture(f.flame);
    if (f.smoke.id) UnloadTexture(f.smoke);
}
}  // namespace

void PlateStore::stop() {
    {
        std::lock_guard<std::mutex> lk(m_);
        quit_ = true;
        jobs_.clear();
    }
    cv_.notify_all();
    if (worker_.joinable()) worker_.join();
    for (auto& d : done_) { UnloadImage(d.color); UnloadImage(d.depth); }
    done_.clear();
    for (auto& [room, shots] : loaded_)
        for (auto& [id, p] : shots) { UnloadTexture(p.first); UnloadTexture(p.second); }
    for (auto& r : rising_) { UnloadImage(r.flame); UnloadImage(r.smoke); drop(r.film); }
    rising_.clear();
    for (auto& [k, f] : films_) drop(f);
    films_.clear();
    film_queued_.clear();
    loaded_.clear();
    small_.clear();
    queued_.clear();
}

void PlateStore::work() {
    for (;;) {
        Job j;
        {
            std::unique_lock<std::mutex> lk(m_);
            cv_.wait(lk, [this] { return quit_ || !jobs_.empty(); });
            if (quit_) return;
            j = jobs_.front();
            jobs_.pop_front();
        }
        const std::string base = dir_ + "/" + j.room + "/" + j.shot;
        if (j.film) {
            Rising r;
            r.key = key(j.room, j.shot);
            if (char* text = LoadFileText((base + "_vuur.json").c_str())) { r.film.reel = film::parse(text); UnloadFileText(text); }
            if (r.film.reel.ok()) {
                r.flame = LoadImage((base + "_vlam.jpg").c_str());
                ImageFormat(&r.flame, PIXELFORMAT_UNCOMPRESSED_GRAYSCALE);
                r.smoke = halves(LoadImage((base + "_rook.jpg").c_str()));
            }
            std::lock_guard<std::mutex> lk(m_);
            if (quit_ || !r.flame.data || !r.smoke.data) { UnloadImage(r.flame); UnloadImage(r.smoke); if (quit_) return; continue; }
            rising_.push_back(r);
            continue;
        }
        Done d{j.room, j.shot, painting(base), LoadImage((base + "_depth.png").c_str()), {}};
        d.small = shrink(d.depth);   // (here, off the main thread)
        std::lock_guard<std::mutex> lk(m_);
        if (quit_) { UnloadImage(d.color); UnloadImage(d.depth); return; }
        done_.push_back(d);
    }
}

bool PlateStore::upload(const std::string& room, const std::string& shot, Image& c, Image& d, std::vector<uint16_t>&& small) {
    if (c.data == nullptr || d.data == nullptr) {
        TraceLog(LOG_WARNING, "plates: missing %s/%s", room.c_str(), shot.c_str());
        UnloadImage(c);
        UnloadImage(d);
        return false;
    }
    Pair p{LoadTextureFromImage(c), LoadTextureFromImage(d)};
    UnloadImage(c);
    UnloadImage(d);
    SetTextureFilter(p.first, TEXTURE_FILTER_BILINEAR);
    SetTextureFilter(p.second, TEXTURE_FILTER_POINT);   // depth bytes must never be blended
    auto& slot = loaded_[room][shot];
    if (slot.first.id) { UnloadTexture(slot.first); UnloadTexture(slot.second); }
    slot = p;
    small_[key(room, shot)] = std::move(small);
    return true;
}

float PlateStore::depth_at(const std::string& room, const std::string& shot, float u, float v, float reach) const {
    const auto it = small_.find(key(room, shot));
    if (it == small_.end() || it->second.empty()) return -1.0f;
    const int x = std::clamp(int(u * SMALL_W), 0, SMALL_W - 1), y = std::clamp(int(v * SMALL_H), 0, SMALL_H - 1);
    return float(it->second[size_t(y) * SMALL_W + size_t(x)]) / 65535.0f * reach;
}

void PlateStore::want(const std::string& room, const std::vector<std::string>& shots) {
    {
        std::lock_guard<std::mutex> lk(m_);
        for (const auto& s : shots) {
            if (has(room, s) || queued_.count(key(room, s))) continue;
            queued_.insert(key(room, s));
            jobs_.push_back({room, s});
            want_film(room, s);
        }
    }
    cv_.notify_one();
}

bool PlateStore::need(const std::string& room, const std::vector<std::string>& shots) {
    bool ok = true;
    for (const auto& s : shots) {
        if (has(room, s)) continue;
        {   // take it out of the worker's queue if it hasn't started on it (a duplicate later is harmless)
            std::lock_guard<std::mutex> lk(m_);
            for (auto it = jobs_.begin(); it != jobs_.end(); ++it)
                if (it->room == room && it->shot == s && !it->film) { jobs_.erase(it); break; }
            want_film(room, s);
        }
        cv_.notify_one();
        const std::string base = dir_ + "/" + room + "/" + s;
        Image c = painting(base), d = LoadImage((base + "_depth.png").c_str());
        ok = upload(room, s, c, d, shrink(d)) && ok;
    }
    return ok;
}

void PlateStore::want_film(const std::string& room, const std::string& shot) {
    const std::string k = key(room, shot);
    if (films_.count(k) || film_queued_.count(k) || !FileExists((dir_ + "/" + k + "_vuur.json").c_str())) return;
    film_queued_.insert(k);
    jobs_.push_back({room, shot, true});
}

const PlateStore::Film* PlateStore::film(const std::string& room, const std::string& shot) const {
    const auto it = films_.find(key(room, shot));
    return it == films_.end() ? nullptr : &it->second;
}

void PlateStore::wait_film(const std::string& room, const std::string& shot) {
    for (int ms = 0; ms < 8000 && !film(room, shot); ++ms) {
        {
            std::lock_guard<std::mutex> lk(m_);
            if (!film_queued_.count(key(room, shot))) return;     // (it has none)
        }
        raise_films();
        WaitTime(0.001);
    }
}

// One band of one sheet a frame: about a megabyte.
void PlateStore::raise_films() {
    std::lock_guard<std::mutex> lk(m_);
    if (rising_.empty()) return;
    Rising& r = rising_.front();
    const bool first = r.flame.data != nullptr;                    // (the flames, then the smoke)
    Image& im = first ? r.flame : r.smoke;
    Texture2D& tex = first ? r.film.flame : r.film.smoke;
    const int line = im.width * (first ? 1 : 2);
    if (!tex.id) {
        tex = {rlLoadTexture(nullptr, im.width, im.height, im.format, 1), im.width, im.height, 1, im.format};
        SetTextureFilter(tex, TEXTURE_FILTER_BILINEAR);
        SetTextureWrap(tex, TEXTURE_WRAP_CLAMP);
    }
    const int high = std::min(1000000 / line + 1, im.height - r.row);
    rlUpdateTexture(tex.id, 0, r.row, im.width, high, im.format, static_cast<const unsigned char*>(im.data) + size_t(r.row) * size_t(line));
    r.row += high;
    if (r.row < im.height) return;
    UnloadImage(im);
    im = {};
    r.row = 0;
    if (first) return;
    films_[r.key] = r.film;
    film_queued_.erase(r.key);
    rising_.pop_front();
}

void PlateStore::pump(int budget) {
    raise_films();
    for (int i = 0; i < budget; ++i) {
        Done d;
        {
            std::lock_guard<std::mutex> lk(m_);
            if (done_.empty()) return;
            d = done_.front();
            done_.pop_front();
            queued_.erase(key(d.room, d.shot));
        }
        if (has(d.room, d.shot)) { UnloadImage(d.color); UnloadImage(d.depth); continue; }   // loaded on the spot meanwhile
        upload(d.room, d.shot, d.color, d.depth, std::move(d.small));
    }
}

void PlateStore::want(const std::vector<std::string>& keys) {
    {
        std::lock_guard<std::mutex> lk(m_);
        for (const auto& k : keys) {
            const size_t slash = k.find('/');
            if (slash == std::string::npos) continue;
            const std::string room = k.substr(0, slash), shot = k.substr(slash + 1);
            if (has(room, shot) || queued_.count(k)) continue;
            queued_.insert(k);
            jobs_.push_back({room, shot});
            want_film(room, shot);
        }
    }
    cv_.notify_one();
}

void PlateStore::keep_only(const std::set<std::string>& keep) {
    {
        std::lock_guard<std::mutex> lk(m_);   // not started yet and no longer wanted: don't
        for (auto it = jobs_.begin(); it != jobs_.end();) {
            const std::string k = key(it->room, it->shot);
            if (keep.count(k)) { ++it; continue; }
            (it->film ? film_queued_ : queued_).erase(k);
            it = jobs_.erase(it);
        }
    }
    for (auto f = films_.begin(); f != films_.end();) {
        if (keep.count(f->first)) { ++f; continue; }
        drop(f->second);
        f = films_.erase(f);
    }
    for (auto r = loaded_.begin(); r != loaded_.end();) {
        for (auto s = r->second.begin(); s != r->second.end();) {
            if (keep.count(key(r->first, s->first))) { ++s; continue; }
            UnloadTexture(s->second.first);
            UnloadTexture(s->second.second);
            small_.erase(key(r->first, s->first));
            s = r->second.erase(s);
        }
        r = r->second.empty() ? loaded_.erase(r) : std::next(r);
    }
}

const PlateStore::Pair* PlateStore::get(const std::string& room, const std::string& shot) const {
    const auto r = loaded_.find(room);
    if (r == loaded_.end()) return nullptr;
    const auto s = r->second.find(shot);
    return s == r->second.end() ? nullptr : &s->second;
}

}  // namespace dw
