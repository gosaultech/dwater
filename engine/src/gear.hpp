// damned_waters/engine/src/gear.hpp
// Purpose: the sculpted versions of what he carries (tools/characters/gear.py), from
// engine/assets/gear/<name>.dwc and its three maps. cast_guns.cpp's own guns, built from drawings,
// stay the measure of them: the grips are fitted to those, the tests and the reload's clearances
// use them, and they are drawn wherever a sculpted one hasn't been made. Think of them as the
// jig and these as the casting: same holes, same length, better finish.
#ifndef DW_GEAR_HPP
#define DW_GEAR_HPP
#include <array>
#include <string>

#include "cast_guns.hpp"
#include "dw/mesh_builder.hpp"

namespace dw::gear {

using Maps = std::array<Texture2D, 3>;   // colour, facing, surface (id 0: none)

// One part of a sculpted thing ("" for all of it), as triangles; empty if there is no such file.
MeshData part(const std::string& name, const char* which = "");
// Its maps (loaded once and shared).
Maps maps(const std::string& name);
// A gun in its sculpted parts, turned by `hold`, if it has been made; else `g` as it is. `made`
// says which.
cast::GunParts dressed(cast::GunParts g, const std::string& name, const Matrix& hold, bool& made);

}  // namespace dw::gear
#endif
