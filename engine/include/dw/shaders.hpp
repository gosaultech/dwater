// damned_waters/engine/include/dw/shaders.hpp
// Purpose: all GLSL, embedded (no shader files to ship or lose).
#ifndef DW_SHADERS_HPP
#define DW_SHADERS_HPP
namespace dw::shaders {
extern const char* CHAR_VS;
extern const char* CHAR_FS;
extern const char* PLATE_FS;
extern const char* FRONT_FS;   // the people's side canvas (game_people.cpp): what stands in front of them,
extern const char* PEOPLE_FS;  // and the canvas averaged down over the picture
extern const char* FIRE_FS;    // the live layer (dw/fxlive.hpp): flames,
extern const char* SMOKE_FS;   // smoke,
extern const char* VUUR_VS;    // a filmed fire (dw/film.hpp),
extern const char* VUUR_FS;
extern const char* GLOW_FS;    // and a lamp's halo
extern const char* BLOB_FS;
extern const char* POST_FS;
extern const char* RAIN_FS;
extern const char* MIRROR_FS;
extern const char* SPLASH_FS;
}  // namespace dw::shaders
#endif
