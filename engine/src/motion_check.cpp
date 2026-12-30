// damned_waters/engine/src/motion_check.cpp
// Purpose: a tool (--motion out.csv): how fluid he is, in numbers. Plays him through a routine as the game would (his weight and turning by
// dw/handling.hpp): standing, walking, running, stopping, turning about, aiming, dodging, kicking, putting his gun away. Writes where his
// joints are every frame (or, --film out.rgb, films it: Game::studio_film); tools/dev/motion_report.py says how far his feet slid on the ground and how hard any part of him was jerked.
//
// ELI5: a slow-motion replay with a ruler.
#include <cstdio>
#include <functional>
#include <string>

#include "dw/anatomy.hpp"
#include "dw/character.hpp"
#include "dw/combat.hpp"
#include "dw/controls.hpp"
#include "dw/handling.hpp"
#include "dw/moves.hpp"

namespace dw {

void Character::perform(float dt, const std::function<void(const char* beat, float t)>& each) {
    struct Beat { const char* name; float secs, speed, way; Pose pose; int gun; };      // way: degrees round, + to his left
    static const Beat BEATS[] = {
        {"stand", 1.5f, 0, 0, Pose::Idle, 0},     {"walk", 1.6f, WALK_SPEED, 0, Pose::Walk, 0},  {"stop walking", 1.0f, 0, 0, Pose::Idle, 0},
        {"sneak", 1.6f, SNEAK_SPEED, 0, Pose::Walk, 0}, {"run", 1.8f, RUN_SPEED, 0, Pose::Run, 0}, {"stop running", 1.0f, 0, 0, Pose::Idle, 0},
        {"run again", 1.2f, RUN_SPEED, 0, Pose::Run, 0}, {"bend left", 0.9f, RUN_SPEED, 70, Pose::Run, 0}, {"about turn", 1.3f, RUN_SPEED, -110, Pose::Run, 0},
        {"stop", 0.8f, 0, -110, Pose::Idle, 0},   {"aim", 0.9f, 0, 0, Pose::Aim, 0},             {"step right", 1.3f, 1.05f, -90, Pose::Aim, 0}, {"step back", 1.3f, 0.95f, 180, Pose::Aim, 0}, {"step left and ahead", 1.3f, 1.1f, 45, Pose::Aim, 0},
        {"lower it", 0.8f, 0, 0, Pose::Idle, 0},
        {"kick", verbs::KICK_TIME, 0, 0, Pose::Kick, 0}, {"after the kick", 0.8f, 0, 0, Pose::Idle, 0}, {"dodge right", verbs::DODGE_TIME, 0, -90, Pose::Dodge, 0},
        {"after the dodge", 0.8f, 0, 0, Pose::Idle, 0}, {"put it away", 0.9f, 0, 0, Pose::Idle, -1}, {"run empty-handed", 1.6f, RUN_SPEED, -110, Pose::Run, -1},
        {"walk empty-handed", 1.4f, WALK_SPEED, -110, Pose::Walk, -1}, {"take the shotgun", 0.9f, 0, 0, Pose::Idle, 1}, {"run with it", 1.6f, RUN_SPEED, 60, Pose::Run, 1},
        {"stop with it", 0.8f, 0, 0, Pose::Idle, 1}, {"walk with it", 1.4f, WALK_SPEED, 60, Pose::Walk, 1}, {"stand", 0.5f, 0, 0, Pose::Idle, 1},
        {"kick with it", verbs::KICK_TIME, 0, 0, Pose::Kick, 1}, {"after that kick", 0.7f, 0, 0, Pose::Idle, 1}, {"dodge back with it", verbs::DODGE_TIME, 0, 180, Pose::Dodge, 1},
        {"after that dodge", 0.7f, 0, 0, Pose::Idle, 1}, {"back to the pistol", 1.0f, 0, 0, Pose::Idle, 0}, {"badly hurt", 2.6f, 1.3f, 60, Pose::Walk, 0},
    };
    const float DT = dt;
    handling::Mover m;
    V2 p{0, 0};
    float yaw = 0, t = 0;
    set_weapon(0);
    place({0, 0, 0}, 0);
    for (int i = 0; i < 90; ++i) animate(Pose::Idle, 0, DT);
    for (const Beat& b : BEATS) {
        change_weapon(b.gun);
        limp = std::string(b.name) == "badly hurt" ? 1.0f : 0.0f;
        const float from = yaw;
        for (float s = 0; s < b.secs - 1e-4f; s += DT, t += DT) {
            Pose pose = b.pose;
            float speed = 0;
            if (pose == Pose::Kick || pose == Pose::Dodge) {
                const V2 f0 = forward_from_yaw(from);
                const float go = pose == Pose::Kick ? moves::kick_travel(s + DT) - moves::kick_travel(s) : moves::dodge_travel(s + DT) - moves::dodge_travel(s);
                way = pose == Pose::Kick ? Vector2{0, 1} : Vector2{-std::sin(b.way * DEG2RAD), std::cos(b.way * DEG2RAD)};
                p = {p.x + (f0.x * way.y - f0.z * way.x) * go, p.z + (f0.z * way.y + f0.x * way.x) * go};
                m.stop();
            } else if (pose == Pose::Aim) {                              // his eyes and the gun ahead, whichever way he steps
                const V2 f0 = forward_from_yaw(yaw);
                stepping = {-std::sin(b.way * DEG2RAD) * b.speed, std::cos(b.way * DEG2RAD) * b.speed};
                p = {p.x + (f0.x * stepping.y - f0.z * stepping.x) * DT, p.z + (f0.z * stepping.y + f0.x * stepping.x) * DT};
                m.stop();
            } else {
                stepping = {};
                m.step(DT, {forward_from_yaw(b.way * DEG2RAD), b.speed}, yaw);
                p = {p.x + m.v.x * DT, p.z + m.v.z * DT};
                speed = m.speed();
                pose = speed > 2.6f ? Pose::Run : speed > 0.1f ? Pose::Walk : Pose::Idle;      // (as the game picks it)
            }
            weight = m.body;
            place({p.x, 0, p.z}, yaw);
            animate(pose, speed, DT);
            each(b.name, t);
        }
    }
}

bool Character::write_motion(const std::string& path) {
    static const struct { const char* name; int j; } JOINTS[] = {{"head", J_HEAD}, {"chest", J_CHEST}, {"pelvis", J_PELVIS}, {"hand_l", J_WRI_L}, {"hand_r", J_WRI_R},
                                                                 {"elbow_l", J_ELB_L}, {"elbow_r", J_ELB_R}, {"knee_l", J_KNE_L}, {"knee_r", J_KNE_R}, {"ankle_l", J_ANK_L}, {"ankle_r", J_ANK_R}, {"hip_l", J_HIP_L}, {"hip_r", J_HIP_R}};
    std::FILE* f = std::fopen(path.c_str(), "w");
    if (!f) return false;
    std::fprintf(f, "beat,t,x,z,yaw,down_l,down_r");
    for (const auto& j : JOINTS) std::fprintf(f, ",%s_x,%s_y,%s_z", j.name, j.name, j.name);
    std::fprintf(f, ",gun,muzzle_x,muzzle_y,muzzle_z,bore_x,bore_y,bore_z\n");
    perform(1.0f / 60, [&](const char* beat, float t) {
        std::fprintf(f, "%s,%.4f,%.4f,%.4f,%.4f,%d,%d", beat, t, pos_.x, pos_.z, yaw_, foot_[0].down, foot_[1].down);
        for (const auto& j : JOINTS) { const Vector3 at = joint(j.j); std::fprintf(f, ",%.5f,%.5f,%.5f", at.x, at.y, at.z); }
        const Vector3 at = muzzle(), way_out = barrel_dir();
        std::fprintf(f, ",%d,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f\n", weapon_, at.x, at.y, at.z, way_out.x, way_out.y, way_out.z);
    });
    return std::fclose(f) == 0;
}

}  // namespace dw
