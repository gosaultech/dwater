// damned_waters/engine/src/gear.cpp
// Purpose: see gear.hpp: loads the sculpted guns and items.
#include "gear.hpp"

#include <map>

#include "dw/character.hpp"
#include "dw/character_file.hpp"
#include "dw/room_spec.hpp"

namespace dw::gear {
namespace {
std::string base(const std::string& name) { return repo_root() + "/engine/assets/gear/" + name; }

const CharacterFile& file(const std::string& name) {   // (read once: a gun is asked for part by part)
    static std::map<std::string, CharacterFile> read;
    auto it = read.find(name);
    if (it == read.end()) {
        it = read.emplace(name, CharacterFile::load(base(name) + ".dwc")).first;
        if (!it->second.ok()) TraceLog(LOG_ERROR, "gear: %s", it->second.error.c_str());   // (else it would quietly look like the old one)
    }
    return it->second;
}
}  // namespace

MeshData part(const std::string& name, const char* which) {
    MeshData d;
    if (!FileExists((base(name) + ".dwc").c_str()) || !file(name).ok()) return d;
    for (const FilePart& p : file(name).parts) {
        if (*which && p.name != which) continue;
        for (const uint16_t i : p.index) {
            for (int k = 0; k < 3; ++k) d.pos.push_back(p.pos[size_t(i) * 3 + size_t(k)]);
            for (int k = 0; k < 3; ++k) d.nrm.push_back(p.nrm[size_t(i) * 3 + size_t(k)]);
            for (int k = 0; k < 3; ++k) d.tan.push_back(p.pos[size_t(i) * 3 + size_t(k)]);
            d.tan.push_back(0.0f);
            d.uv.insert(d.uv.end(), {float(p.mat[i]), p.uv[size_t(i) * 2]});
            d.uv2.insert(d.uv2.end(), {0.0f, p.uv[size_t(i) * 2 + 1]});
            for (int k = 0; k < 4; ++k) d.col.push_back(p.col[size_t(i) * 4 + size_t(k)]);
        }
    }
    return d;
}

Maps maps(const std::string& name) { return Character::shared_maps(base(name), false); }

cast::GunParts dressed(cast::GunParts g, const std::string& name, const Matrix& hold, bool& made) {
    MeshData f = part(name, "fixed");
    made = f.count() > 0;
    if (!made) return g;
    g.fixed = g.moving = g.load = {};
    g.fixed.append(f, hold);
    g.moving.append(part(name, "moving"), hold);
    g.load.append(part(name, "load"), hold);
    return g;
}

}  // namespace dw::gear
