// damned_waters/engine/src/face_file.cpp
// Purpose: see face_file.hpp.
#include "dw/face_file.hpp"

#include <cstring>
#include <fstream>
#include <iterator>

namespace dw {

FaceFile FaceFile::parse(const std::vector<unsigned char>& b) {
    FaceFile f;
    size_t at = 0;
    bool good = true;
    auto take = [&](void* to, size_t n) {
        if (!good || at + n > b.size()) { good = false; std::memset(to, 0, n); return; }
        std::memcpy(to, b.data() + at, n);
        at += n;
    };
    auto u32 = [&] { uint32_t v; take(&v, 4); return v; };
    auto text = [&] { uint8_t n; take(&n, 1); std::string s(n, ' '); if (n) take(s.data(), n); return s; };
    char magic[4];
    take(magic, 4);
    if (!good || std::memcmp(magic, "DWF1", 4) != 0) { f.error = "not a .face file"; return f; }
    const uint32_t units = u32();
    for (uint32_t u = 0; good && u < units; ++u) {
        const std::string name = text();
        int move = -1;
        for (int m = 0; m < face::MOVES; ++m) if (name == face::MOVE_NAME[m]) move = m;
        const uint32_t parts = u32();
        for (uint32_t p = 0; good && p < parts; ++p) {
            On on{text(), {}};
            const uint32_t n = u32();
            if (at + size_t(n) * 11 > b.size()) { good = false; break; }
            on.points.resize(n);
            for (Shift& s : on.points) {
                int16_t d[3];
                int8_t q[3];
                take(&s.at, 2), take(d, 6), take(q, 3);
                for (int k = 0; k < 3; ++k) s.d[k] = float(d[k]) * 50e-6f, s.n[k] = float(q[k]) / 127.0f;
            }
            if (name == "own") f.own.push_back(std::move(on));
            else if (move >= 0) f.moves[move].push_back(std::move(on));       // (a move this build doesn't know is left out)
        }
    }
    const uint32_t lids = good ? u32() : 0;
    for (uint32_t l = 0; good && l < lids; ++l) {
        Lid lid{text(), 0, {}};
        uint8_t eye;
        take(&eye, 1);
        lid.eye = eye ? 1 : 0;
        const uint32_t n = u32();
        if (at + size_t(n) * 6 > b.size()) { good = false; break; }
        lid.points.resize(n);
        for (Swing& s : lid.points) {
            int16_t a[2];
            take(&s.at, 2), take(a, 4);
            s.upper = float(a[0]) * 1e-4f, s.lower = float(a[1]) * 1e-4f;
        }
        f.lids.push_back(std::move(lid));
    }
    if (!good) f.error = "cut short";
    return f;
}

FaceFile FaceFile::load(const std::string& path) {
    std::ifstream in(path, std::ios::binary);
    if (!in) { FaceFile f; f.error = "no file"; return f; }
    return parse({std::istreambuf_iterator<char>(in), {}});
}

}  // namespace dw
