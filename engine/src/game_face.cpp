// damned_waters/engine/src/game_face.cpp
// Purpose: tells his face what is going on (dw/face.hpp): the gun up or being loaded, how near the nearest thing is that he
// can see or hear coming, whether it has hurt him, how hard he's working, and what there is to look at: whoever he's aiming
// at, whoever is coming, a thing worth picking up, or nothing, and then his eyes wander on their own.
#include <algorithm>
#include <cmath>

#include "game.hpp"

namespace dw {

face::Cue Game::face_cue() {
    face::Cue c;
    c.dead = pmode_ == PMode::Dead;
    c.aiming = pmode_ == PMode::Aim && player_.pose != Pose::Reload;
    c.reloading = player_.pose == Pose::Reload;
    c.fired = stats_.shots != face_shots_, c.struck = health_ < face_health_ - 0.01f;
    face_shots_ = stats_.shots, face_health_ = health_;
    c.hurt = std::clamp((60 - health_) / 50, 0.0f, 1.0f);
    c.effort = pmode_ == PMode::Dodge || pmode_ == PMode::Kick ? 1.0f : std::max(player_.pose == Pose::Run ? 0.75f : 0.0f, 0.6f * hero_.spent());
    if (pmode_ == PMode::Grabbed) {      // the fright, then the fight; and if it gets its teeth in him, that
        const bool hurts = grab_.hurting();
        c.fight = 1 - grab_.panic, c.effort = std::max(c.effort, c.fight);
        c.grabbed = !hurts && grab_.panic > 0.4f;
        c.struck = c.struck || hurts;
        c.cry = hurts ? 1 - grab::ease((grab_.t - grab::BITE_AT - 0.45f) / 0.3f) : grab_.phase == grab::Phase::Free ? 0.6f * grab::ease(grab_.t / 0.2f) * (1 - grab::ease((grab_.t - 0.4f) / 0.2f)) : 0.45f * grab_.panic * (1 - grab::ease((grab_.clock - 0.25f) / 0.35f));
    }
    c.reading = !text_queue_.empty();

    // Which way a point is, from the way his chest faces, and how far up or down his eyes would have to go.
    const V2 ahead_of_him = forward_from_yaw(player_.yaw);
    const Vector3 f{ahead_of_him.x, 0, ahead_of_him.z}, left{f.z, 0, -f.x}, eye = hero_.head_point();
    auto way = [&](Vector3 p) {
        const Vector3 d = Vector3Subtract(p, eye);
        const float ahead = d.x * f.x + d.z * f.z, side = d.x * left.x + d.z * left.z;
        return face::Look{std::atan2(side, ahead), std::atan2(d.y, std::hypot(ahead, side))};
    };
    const Enemy* who = nullptr;
    float near = 12;
    for (const auto& e : enemies_) {
        if (!e.active || e.brain.dead() || e.rise >= 0) continue;
        const float d = std::hypot(e.a.x - player_.x, e.a.z - player_.z);
        const bool coming = e.brain.state != EState::Idle, seen = sight_clear(player_.x, player_.z, e.a.x, e.a.z);
        if (d >= near || (!seen && !(coming && d < 6))) continue;
        if (std::fabs(way(e.body.head_point()).yaw) > 1.9f && !coming) continue;       // (behind him, and quiet: he doesn't know)
        near = d, who = &e;
    }
    if (who) c.danger = std::clamp((10 - near) / 8.5f, 0.0f, 1.0f) * (who->brain.state == EState::Idle ? 0.5f : 1.0f);
    if (c.aiming && aim_target_ >= 0 && size_t(aim_target_) < enemies_.size()) who = &enemies_[size_t(aim_target_)];
    if (who) {
        c.sees = c.keen = true;
        c.at = way(who->body.head_point());
    } else if (const auto [room, i] = spot_in_reach(); room >= 0) {
        const auto& at = rooms_[size_t(room)].interactables[size_t(i)].pos;
        c.sees = true;
        c.at = way({at.x, at.y, at.z});
    }
    return c;
}

}  // namespace dw
