// damned_waters/engine/include/dw/face_file.hpp
// Purpose: reads a character's expressions (<name>.face, written by tools/characters/faces.py, which documents the bytes): for
// each move of the face, which points of which parts go where. Pure data, no GPU, unit-tested.
#ifndef DW_FACE_FILE_HPP
#define DW_FACE_FILE_HPP
#include <cstdint>
#include <string>
#include <vector>

#include "dw/face.hpp"

namespace dw {

struct FaceFile {
    struct Shift { uint16_t at; float d[3], n[3]; };             // a point: how far it goes (m), how its normal turns, at full
    struct On { std::string part; std::vector<Shift> points; };
    std::vector<On> moves[face::MOVES], own;                     // (own: how his face differs from what was baked, for good)
    struct Swing { uint16_t at; float upper, lower; };            // a lid's point: how far it turns about the eyeball (rad) with each lid
    struct Lid { std::string part; int eye; std::vector<Swing> points; };
    std::vector<Lid> lids;
    std::string error;                                            // empty: read fine
    bool ok() const { return error.empty(); }
    static FaceFile load(const std::string& path);
    static FaceFile parse(const std::vector<unsigned char>& bytes);
};

}  // namespace dw
#endif
