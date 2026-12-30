// damned_waters/engine/src/character_face.cpp
// Purpose: puts his expression (dw/face.hpp) on his mesh: every point the moves of the face shift is worked out here once a
// frame (some seven thousand of them, a few hundredths of a millisecond) and sent to the card; the eyeballs turn in their
// sockets; and how his skin's normals turn goes along in the vertex colour, which a baked body doesn't use. The joints then
// carry the head as ever.
#include <raylib.h>
#include <raymath.h>
#include <rlgl.h>

#include <algorithm>
#include <cmath>
#include <cstring>

#include "dw/character.hpp"
#include "dw/face_file.hpp"

namespace dw {

namespace {
// The shapes are a real face's; he is mostly seen from across a room or a street, and an actor on a stage plays bigger than one
// in a close-up. How much further than life each move goes.
float bigger(int move) {
    switch (move) {
        case face::BROW_DOWN_L: case face::BROW_DOWN_R: case face::BROW_IN_UP_L: case face::BROW_IN_UP_R: return 1.55f;
        case face::BROW_UP_L: case face::BROW_UP_R: return 1.35f;
        case face::LID_WIDE_L: case face::LID_WIDE_R: case face::SQUINT_L: case face::SQUINT_R: return 1.25f;
        case face::NOSE_WRINKLE: case face::NOSTRILS: case face::GRIMACE: case face::ASIDE: return 1.25f;
        case face::SMILE_L: case face::SMILE_R: case face::FROWN_L: case face::FROWN_R: return 1.2f;
        default: return 1.0f;
    }
}
}  // namespace

void Character::load_face(const std::string& path) {
    const FaceFile f = FaceFile::load(path);
    if (!f.ok()) { TraceLog(LOG_WARNING, "face: %s: %s", path.c_str(), f.error.c_str()); return; }
    for (size_t i = 0; i < skinned_.size(); ++i) {
        const Mesh& m = skinned_[i].mesh;
        FacePart p;
        p.mesh = i;
        p.eye = skinned_[i].name == "eye_l" || skinned_[i].name == "eye_r";
        for (int k = 0; k < face::MOVES; ++k)
            for (const auto& on : f.moves[k])
                if (on.part == skinned_[i].name)
                    for (const auto& s : on.points)
                        if (int(s.at) < m.vertexCount) {
                            const float g = bigger(k);
                            p.shifts.push_back({k, int(s.at), {s.d[0] * g, s.d[1] * g, s.d[2] * g}, {s.n[0] * g, s.n[1] * g, s.n[2] * g}});
                        }
        for (const auto& l : f.lids)
            if (l.part == skinned_[i].name)
                for (const auto& s : l.points)
                    if (int(s.at) < m.vertexCount) p.lids.push_back({int(s.at), l.eye, s.upper, s.lower});
        bool own = false;
        for (const auto& on : f.own)                                           // his own face, once and for all
            if (on.part == skinned_[i].name)
                for (const auto& s : on.points)
                    if (int(s.at) < m.vertexCount) {
                        float *x = m.vertices + s.at * 3, *q = m.normals + s.at * 3;
                        const Vector3 u = Vector3Normalize({q[0] + s.n[0], q[1] + s.n[1], q[2] + s.n[2]});
                        for (int k = 0; k < 3; ++k) x[k] += s.d[k];
                        q[0] = u.x, q[1] = u.y, q[2] = u.z;
                        own = true;
                    }
        if (own) {
            UpdateMeshBuffer(m, 0, m.vertices, m.vertexCount * 12, 0);
            UpdateMeshBuffer(m, 2, m.normals, m.vertexCount * 12, 0);
        }
        p.teeth = skinned_[i].name == "teeth_up" || skinned_[i].name == "teeth_lo";
        if (p.shifts.empty() && p.lids.empty() && !p.eye && !p.teeth) continue;
        const size_t n = size_t(m.vertexCount) * 3;
        p.rest.assign(m.vertices, m.vertices + n);
        p.rest_n.assign(m.normals, m.normals + n);
        if (p.teeth) {
            p.up = skinned_[i].name == "teeth_up";
            p.edge = p.rest[1];
            for (int v = 0; v < m.vertexCount; ++v) p.edge = p.up ? std::min(p.edge, p.rest[size_t(v) * 3 + 1]) : std::max(p.edge, p.rest[size_t(v) * 3 + 1]);
        }
        p.tints = !p.eye && !p.teeth && m.texcoords[0] >= 100;                             // (a baked part: its colour is free)
        if (p.eye) {
            for (int v = 0; v < m.vertexCount; ++v) p.centre = Vector3Add(p.centre, {m.vertices[v * 3], m.vertices[v * 3 + 1], m.vertices[v * 3 + 2]});
            p.centre = Vector3Scale(p.centre, 1.0f / float(m.vertexCount));
            eye_at_[skinned_[i].name == "eye_r"] = p.centre;
            for (int v = 0; v < m.vertexCount; ++v) eye_r_ = std::max(eye_r_, Vector3Distance(p.centre, {m.vertices[v * 3], m.vertices[v * 3 + 1], m.vertices[v * 3 + 2]}));
        }
        if (skinned_[i].name == "tongue") {                                    // (it lay against the back of his lips: down and back, in the dark, where a tongue is)
            for (int v = 0; v < m.vertexCount; ++v) {
                p.rest[size_t(v) * 3 + 1] -= 0.005f, p.rest[size_t(v) * 3 + 2] += 0.013f;
                for (int q = 0; q < 3; ++q) m.colors[v * 4 + q] = static_cast<unsigned char>(m.colors[v * 4 + q] * 0.42f);
            }
            UpdateMeshBuffer(m, 3, m.colors, m.vertexCount * 4, 0);
        }
        if (p.tints) {
            for (int v = 0; v < m.vertexCount; ++v) m.colors[v * 4] = m.colors[v * 4 + 1] = m.colors[v * 4 + 2] = 128;       // (no turn)
            UpdateMeshBuffer(m, 3, m.colors, m.vertexCount * 4, 0);
        }
        for (const auto& s : p.shifts) { p.first = std::min(p.first, s.v); p.last = std::max(p.last, s.v); }
        for (const auto& s : p.lids) { p.first = std::min(p.first, s.v); p.last = std::max(p.last, s.v); }
        if (p.eye) p.first = 0, p.last = m.vertexCount - 1;
        if (p.first > p.last) p.first = p.last = 0;                            // (his upper teeth: they don't move, but the shader is told they are teeth)
        face_parts_.push_back(std::move(p));
    }
    has_face_ = !face_parts_.empty();
}

void Character::express(float dt, const face::Cue& c) {
    if (!has_face_) return;
    face.update(dt, c);
    const face::Weights& w = face.weights();
    const Matrix turn = MatrixMultiply(MatrixRotateX(face.eyes().pitch), MatrixRotateY(face.eyes().yaw));
    for (auto& p : face_parts_) {
        Mesh& m = skinned_[p.mesh].mesh;
        const size_t a = size_t(p.first) * 3, n = size_t(p.last - p.first + 1) * 3;
        if (p.eye) {
            for (int v = 0; v < m.vertexCount; ++v) {
                const Vector3 q{p.rest[size_t(v) * 3], p.rest[size_t(v) * 3 + 1], p.rest[size_t(v) * 3 + 2]}, k{p.rest_n[size_t(v) * 3], p.rest_n[size_t(v) * 3 + 1], p.rest_n[size_t(v) * 3 + 2]};
                const Vector3 t = Vector3Add(p.centre, Vector3Transform(Vector3Subtract(q, p.centre), turn)), u = Vector3Transform(k, turn);
                std::memcpy(m.vertices + v * 3, &t, sizeof t);
                std::memcpy(m.normals + v * 3, &u, sizeof u);
            }
        } else {
            std::memcpy(m.vertices + a, p.rest.data() + a, n * sizeof(float));
            p.turned.assign(size_t(m.vertexCount) * 3, 0.0f);
            for (const auto& s : p.shifts) {
                const float k = w[size_t(s.move)];
                if (k < 1e-4f) continue;
                float* x = m.vertices + s.v * 3;
                float* t = p.turned.data() + s.v * 3;
                x[0] += s.d.x * k, x[1] += s.d.y * k, x[2] += s.d.z * k;
                t[0] += s.n.x * k, t[1] += s.n.y * k, t[2] += s.n.z * k;
            }
            for (const auto& s : p.lids) {
                const size_t e = size_t(s.eye);
                const float shut = w[face::LID_SHUT_L + e], squint = w[face::SQUINT_L + e], wide = w[face::LID_WIDE_L + e];
                const float turn = -s.upper * std::min(1.03f, 1.03f * shut + 0.20f * squint) + s.upper * 0.32f * wide + s.lower * std::min(0.4f, 0.05f * shut + 0.30f * squint) - s.lower * 0.10f * wide;
                const float c0 = std::cos(turn), s0 = std::sin(turn);       // (about the line through both his eyes: + is up)
                float* x = m.vertices + s.v * 3;
                float* t = p.turned.data() + s.v * 3;
                const float y = x[1] - eye_at_[e].y, z = x[2] - eye_at_[e].z, ny = p.rest_n[size_t(s.v) * 3 + 1], nz = p.rest_n[size_t(s.v) * 3 + 2];
                const float over = 1 + 0.055f * std::min(1.0f, std::fabs(turn) / 0.45f);      // (over the bulge of the cornea)
                x[0] = eye_at_[e].x + (x[0] - eye_at_[e].x) * over;
                x[1] = eye_at_[e].y + (y * c0 - z * s0) * over, x[2] = eye_at_[e].z + (y * s0 + z * c0) * over;
                t[1] += ny * c0 - nz * s0 - ny, t[2] += ny * s0 + nz * c0 - nz;
            }
            for (int v = p.first; v <= p.last; ++v) {
                const float* t = p.turned.data() + v * 3;
                const Vector3 q = Vector3Normalize({p.rest_n[size_t(v) * 3] + t[0], p.rest_n[size_t(v) * 3 + 1] + t[1], p.rest_n[size_t(v) * 3 + 2] + t[2]});
                std::memcpy(m.normals + v * 3, &q, sizeof q);
                if (p.tints)
                    for (int c3 = 0; c3 < 3; ++c3) m.colors[v * 4 + c3] = static_cast<unsigned char>(std::clamp(t[c3] * 100.0f + 128.0f, 0.0f, 255.0f));
            }
            if (p.tints) UpdateMeshBuffer(m, 3, m.colors + size_t(p.first) * 4, (p.last - p.first + 1) * 4, p.first * 4);
        }
        UpdateMeshBuffer(m, 0, m.vertices + a, int(n * sizeof(float)), int(a * sizeof(float)));
        UpdateMeshBuffer(m, 2, m.normals + a, int(n * sizeof(float)), int(a * sizeof(float)));
    }
}

// The shader's share: which part's colour is a turn of the normal, where his eyes are, and how hard his skin is creased.
void Character::face_uniforms(const Shader& sh, size_t part) const {
    static unsigned id = 0;
    static int l[4];
    if (id != sh.id) {
        id = sh.id;
        l[0] = GetShaderLocation(sh, "u_face"), l[1] = GetShaderLocation(sh, "u_eyes"), l[2] = GetShaderLocation(sh, "u_crease"), l[3] = -1;
    }
    int on = 0;
    if (has_face_)
        for (const auto& p : face_parts_) if (p.mesh == part) on = p.tints ? 1 : p.teeth ? 3 : 2;      // (2: what goes with it, his lashes)
    SetShaderValue(sh, l[0], &on, SHADER_UNIFORM_INT);
    if (on == 0) return;
    if (on == 3) {                                                             // where the edges of these teeth are now, and which way their gums lie
        for (const auto& p : face_parts_)
            if (p.mesh == part) {
                const float bite[4] = {p.edge + skinned_[part].mesh.vertices[1] - p.rest[1], p.up ? 1.0f : -1.0f, 0, 0};
                SetShaderValue(sh, l[2], bite, SHADER_UNIFORM_VEC4);
            }
    }
    const face::Weights& w = face.weights();
    const float eyes[4] = {(std::fabs(eye_at_[0].x) + std::fabs(eye_at_[1].x)) / 2, (eye_at_[0].y + eye_at_[1].y) / 2, (eye_at_[0].z + eye_at_[1].z) / 2, 0};
    const float knit = std::max(0.0f, (w[face::BROW_DOWN_L] + w[face::BROW_DOWN_R]) / 2 + 0.5f * w[face::NOSE_WRINKLE] - 0.12f),
                lift = std::max(w[face::BROW_IN_UP_L] + w[face::BROW_UP_L], w[face::BROW_IN_UP_R] + w[face::BROW_UP_R]) * 0.7f;
    const float crease[4] = {std::min(knit, 1.2f), std::min(lift, 1.2f), std::min(1.2f, (w[face::SQUINT_L] + w[face::LID_SHUT_L] * 0.6f)), std::min(1.2f, (w[face::SQUINT_R] + w[face::LID_SHUT_R] * 0.6f))};
    SetShaderValue(sh, l[1], eyes, SHADER_UNIFORM_VEC4);
    if (on == 1) SetShaderValue(sh, l[2], crease, SHADER_UNIFORM_VEC4);
}

}  // namespace dw
