# damned_waters/engine/CMakeLists.txt
# Purpose: the Damned Waters C++ engine (raylib 5.5, C++17).
# Dependencies are fetched and pinned (like Bumper Ball Maze):
#   raylib 5.5, nlohmann/json 3.11.3, GoogleTest 1.14. SQLite and GoogleTest: the system
#   package when present (macOS SDK / libsqlite3-dev, libgtest-dev), else fetched.
# Build:  cmake -S engine -B build -DCMAKE_BUILD_TYPE=Release && cmake --build build -j
cmake_minimum_required(VERSION 3.20)
project(damned_waters LANGUAGES C CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)
option(DW_BUILD_TESTS "Build unit tests" ON)

include(FetchContent)
set(BUILD_EXAMPLES OFF CACHE BOOL "" FORCE)
set(GLFW_BUILD_WAYLAND OFF CACHE BOOL "" FORCE)
FetchContent_Declare(raylib GIT_REPOSITORY https://github.com/raysan5/raylib.git GIT_TAG 5.5 GIT_SHALLOW TRUE)
FetchContent_Declare(json URL https://github.com/nlohmann/json/releases/download/v3.11.3/json.tar.xz)
FetchContent_MakeAvailable(raylib json)
# Sound: 5 ms at a time from the card, three of those in hand (miniaudio's own: 10 ms, three times over), so a
# trigger is heard about 15 ms sooner. The mixer needs well under a tenth of that time (dw_mixdown says how much).
target_compile_definitions(raylib PRIVATE MA_DEFAULT_PERIOD_SIZE_IN_MILLISECONDS_LOW_LATENCY=5 MA_DEFAULT_PERIODS=3)
target_compile_definitions(raylib PRIVATE SUPPORT_FILEFORMAT_JPG=1)   # the paintings: a fifth of a PNG's size, and quicker to open

find_package(SQLite3 QUIET)
if(NOT SQLite3_FOUND)
    FetchContent_Declare(sqlite3_src
        URL https://www.sqlite.org/2024/sqlite-amalgamation-3450000.zip
        SOURCE_SUBDIR _no_cmake_here)
    FetchContent_MakeAvailable(sqlite3_src)
    add_library(sqlite3_static STATIC ${sqlite3_src_SOURCE_DIR}/sqlite3.c)
    target_include_directories(sqlite3_static SYSTEM PUBLIC ${sqlite3_src_SOURCE_DIR})
    add_library(SQLite::SQLite3 ALIAS sqlite3_static)
endif()

# Core library: pure logic + data (no window needed) so tests link it without a GPU.
add_library(dw_core STATIC src/room_spec.cpp src/telemetry.cpp src/character_file.cpp src/settings.cpp src/two_bone.cpp src/reload.cpp src/clearance.cpp src/status.cpp src/world_map.cpp src/house.cpp src/rain.cpp src/mocap.cpp src/framing.cpp src/fxlive.cpp src/film.cpp src/face.cpp src/face_file.cpp src/people.cpp src/strand_tube.cpp src/loc_style.cpp src/mixer.cpp src/sound.cpp)
target_include_directories(dw_core PUBLIC include)
target_link_libraries(dw_core PUBLIC nlohmann_json::nlohmann_json SQLite::SQLite3 raylib)
target_compile_definitions(dw_core PUBLIC DW_REPO_ROOT="${CMAKE_SOURCE_DIR}/..")

set(DW_CAST src/character.cpp src/character_face.cpp src/character_drowned.cpp src/character_combat.cpp src/character_carry.cpp src/motion_check.cpp src/grip_fit.cpp src/character_clearance.cpp src/cast_items.cpp src/cast_survivor.cpp src/cast_guns.cpp src/gear.cpp src/cast_drowned.cpp src/cast_citizens.cpp
            src/mesh_builder.cpp)
find_package(Threads REQUIRED)
add_executable(damned_waters src/main.cpp src/game.cpp src/game_combat.cpp src/game_world.cpp src/game_house.cpp src/game_walk.cpp src/game_shoot.cpp src/game_fights.cpp src/game_grab.cpp src/game_shamble.cpp src/game_route.cpp src/game_mirror.cpp src/game_people.cpp src/game_light.cpp src/game_view.cpp src/game_fx.cpp src/game_film.cpp src/game_face.cpp src/game_sound.cpp src/plates.cpp src/status_view.cpp src/input.cpp src/audio.cpp src/effects.cpp src/shaders.cpp ${DW_CAST})
target_link_libraries(damned_waters PRIVATE dw_core raylib Threads::Threads)
if(MSVC)
    target_compile_options(damned_waters PRIVATE /W4)
else()
    target_compile_options(damned_waters PRIVATE -Wall -Wextra -Wno-missing-field-initializers)
endif()

# The game's mixer, offline: a script of sound events (DW_SOUND_LOG writes one) into a WAV. tools/audio/reel.py uses it.
add_executable(dw_mixdown src/mixdown.cpp)
target_link_libraries(dw_mixdown PRIVATE dw_core)

if(DW_BUILD_TESTS)
    find_package(GTest 1.14 QUIET)
    if(NOT GTest_FOUND)
        FetchContent_Declare(googletest URL https://github.com/google/googletest/archive/refs/tags/v1.14.0.tar.gz)
        set(gtest_force_shared_crt ON CACHE BOOL "" FORCE)
        FetchContent_MakeAvailable(googletest)
    endif()
    add_executable(dw_tests tests/test_core.cpp tests/test_character_file.cpp tests/test_combat.cpp tests/test_controls.cpp tests/test_mesh_builder.cpp tests/test_guns.cpp
                            tests/test_two_bone.cpp tests/test_grips.cpp tests/test_reload.cpp tests/test_clearance.cpp tests/test_status.cpp tests/test_world_map.cpp tests/test_death.cpp tests/test_title.cpp tests/test_house.cpp tests/test_doors.cpp tests/test_ready.cpp tests/test_rain.cpp tests/test_streaming.cpp tests/test_mocap.cpp tests/test_framing.cpp tests/test_fxlive.cpp tests/test_film.cpp tests/test_face.cpp tests/test_handling.cpp tests/test_flow.cpp tests/test_moves.cpp tests/test_stride.cpp tests/test_people.cpp tests/test_pose.cpp tests/test_strand_tube.cpp tests/test_loc_style.cpp tests/test_props.cpp tests/test_mixer.cpp tests/test_sound.cpp tests/test_fights.cpp tests/test_way.cpp tests/test_grab.cpp tests/test_holds.cpp tests/test_manner.cpp src/mesh_builder.cpp src/cast_guns.cpp)
    target_link_libraries(dw_tests PRIVATE dw_core GTest::gtest_main)
    enable_testing()
    add_test(NAME dw_tests COMMAND dw_tests)
endif()
