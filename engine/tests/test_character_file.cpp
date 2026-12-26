// damned_waters/engine/tests/test_character_file.cpp
// Purpose: GoogleTest suite for the .dwc loader: the shipped survivor and Drowned citizens load
// with a full rig and sane skinning, and a damaged file gives an error instead of a crash.
#include <gtest/gtest.h>
#include <cmath>
#include <filesystem>
#include <cstring>
#include <fstream>
#include <iterator>

#include "dw/character_file.hpp"
#include "dw/room_spec.hpp"

using namespace dw;

namespace {
const std::string SURVIVOR = repo_root() + "/engine/assets/characters/survivor.dwc";

std::vector<char> read_all(const std::string& path) {
    std::ifstream in(path, std::ios::binary);
    return {std::istreambuf_iterator<char>(in), {}};
}

std::string write_temp(const std::string& name, const std::vector<char>& bytes) {
    const std::string path = testing::TempDir() + name;
    std::ofstream(path, std::ios::binary).write(bytes.data(), std::streamsize(bytes.size()));
    return path;
}
}  // namespace

TEST(CharacterFile, ShippedSurvivorLoadsWithAFullRig) {
    const CharacterFile f = CharacterFile::load(SURVIVOR);
    ASSERT_TRUE(f.ok()) << f.error;
    EXPECT_EQ(f.joints.size(), 48u);                       // dw::J_COUNT
    for (const char* name : {"body", "trousers", "knit", "shell", "gloves", "boot_l", "boot_r", "bag", "torch"})
        EXPECT_NE(f.part(name), nullptr) << name;
    EXPECT_EQ(f.part("cape"), nullptr);
    int locs = 0, lens = 0;
    for (const auto& a : f.anchors) { locs += a.name.rfind("loc", 0) == 0; lens += a.name == "lens"; }
    EXPECT_GT(locs, 120);
    EXPECT_EQ(lens, 1);
}

// A sculpted part says where every point is on its maps, and has them beside it.
TEST(CharacterFile, SculptedPartsHaveTheirMaps) {
    for (const char* id : {"characters/survivor", "characters/office_worker", "characters/pieter", "characters/woman_dress", "gear/pistol",
                           "gear/shotgun", "gear/ammo", "gear/shells", "gear/med_s", "gear/med_m", "gear/med_l", "gear/key", "gear/pass"}) {
        const std::string base = repo_root() + "/engine/assets/" + id;
        const CharacterFile f = CharacterFile::load(base + ".dwc");
        ASSERT_TRUE(f.ok()) << id << ": " << f.error;
        size_t baked = 0;
        for (const auto& p : f.parts) {
            ASSERT_EQ(p.uv.size(), p.vertices() * 2) << id;
            for (size_t v = 0; v < p.vertices(); ++v) {
                if (p.mat[v] < 100) continue;
                ++baked;
                for (int k = 0; k < 2; ++k) ASSERT_TRUE(p.uv[v * 2 + size_t(k)] >= -0.001f && p.uv[v * 2 + size_t(k)] <= 1.001f) << id << " " << p.name;
            }
        }
        EXPECT_GT(baked, 200u) << id;
        for (const char* k : {"_color.png", "_facing.png", "_surface.png"}) EXPECT_TRUE(std::filesystem::exists(base + k)) << id << k;
    }
}

TEST(CharacterFile, EveryVertexIsFullySkinned) {
    const CharacterFile f = CharacterFile::load(SURVIVOR);
    ASSERT_TRUE(f.ok()) << f.error;
    for (const auto& p : f.parts) {
        ASSERT_EQ(p.weight.size(), p.vertices() * 4) << p.name;
        ASSERT_EQ(p.index.size() % 3, 0u) << p.name;
        for (size_t v = 0; v < p.vertices(); ++v) {
            const float* w = &p.weight[v * 4];
            ASSERT_NEAR(w[0] + w[1] + w[2] + w[3], 1.0f, 1e-3f) << p.name << " vertex " << v;
        }
        for (float x : p.pos) ASSERT_TRUE(std::isfinite(x)) << p.name;
    }
}

// The Drowned citizens: each loads, is fully skinned, and every part fits the engine's 16-bit
// index buffers (a part past 65535 vertices would wrap its indices and tear).
TEST(CharacterFile, ShippedCitizensLoadAndFitSixteenBitIndices) {
    for (const char* id : {"office_worker", "pieter", "woman_dress"}) {
        const CharacterFile f = CharacterFile::load(repo_root() + "/engine/assets/characters/" + id + ".dwc");
        ASSERT_TRUE(f.ok()) << id << ": " << f.error;
        EXPECT_EQ(f.joints.size(), 48u) << id;
        EXPECT_NE(f.part("body"), nullptr) << id;
        bool drips = false;
        for (const auto& a : f.anchors) drips |= a.name == "drip_chin";
        EXPECT_TRUE(drips) << id;
        EXPECT_NE(f.part("throat"), nullptr) << id;   // the scream's black hollow
        for (const auto& p : f.parts) {
            EXPECT_LE(p.vertices(), 65535u) << id << "/" << p.name;
            for (size_t v = 0; v < p.vertices(); ++v) {
                const float* w = &p.weight[v * 4];
                ASSERT_NEAR(w[0] + w[1] + w[2] + w[3], 1.0f, 1e-3f) << id << "/" << p.name << " vertex " << v;
            }
        }
    }
}

TEST(CharacterFile, TruncatedFileIsAnErrorNotACrash) {
    const std::vector<char> whole = read_all(SURVIVOR);
    ASSERT_GT(whole.size(), 4096u);
    for (size_t keep : {size_t(6), size_t(200), whole.size() / 2, whole.size() - 3}) {
        const CharacterFile f = CharacterFile::load(write_temp("dw_truncated.dwc", {whole.begin(), whole.begin() + long(keep)}));
        EXPECT_FALSE(f.ok()) << "kept " << keep << " bytes";
    }
}

TEST(CharacterFile, ForeignOrMissingFileIsRejected) {
    EXPECT_NE(CharacterFile::load(write_temp("dw_foreign.dwc", {'G', 'L', 'T', 'F', 1, 0, 0, 0})).error.find("not a .dwc"),
              std::string::npos);
    EXPECT_NE(CharacterFile::load("/nonexistent/x.dwc").error.find("cannot open"), std::string::npos);
}

TEST(CharacterFile, OutOfRangeJointIsRejected) {
    std::vector<char> b = read_all(SURVIVOR);
    ASSERT_GT(b.size(), 4096u);
    // The first part's header follows the joint table: magic, version, count, count x 12 bytes, part count.
    uint32_t nj = 0;
    std::memcpy(&nj, &b[8], 4);
    ASSERT_EQ(nj, 48u);
    const size_t part0 = 4 + 4 + 4 + size_t(nj) * 12 + 4;
    uint32_t nv = 0;
    std::memcpy(&nv, &b[part0 + 24], 4);
    const size_t joint_ids = part0 + 24 + 8 + size_t(nv) * (12 + 12 + 4 + 1 + 1);
    b[joint_ids] = char(200);                              // vertex 0's first joint: far past the rig
    EXPECT_NE(CharacterFile::load(write_temp("dw_badjoint.dwc", b)).error.find("joint out of range"), std::string::npos);
}
