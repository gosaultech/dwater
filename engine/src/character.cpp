// damned_waters/engine/src/character.cpp
// Purpose: the rig shared by the whole cast: joint forward kinematics, a root
// that can topple (falls, knock-downs) or go prone (crawling), eased pose tables,
// involuntary twitches, and "dangles": verlet rope simulations for anything that
// should swing. The cast itself is built in cast_survivor.cpp and cast_drowned.cpp.
#include "dw/character.hpp"

#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <cstring>
#include <map>

#include "dw/character_file.hpp"
#include "dw/core.hpp"
#include "dw/controls.hpp"
#include "dw/mocap.hpp"
#include "dw/ready.hpp"
#include "dw/room_spec.hpp"
#include "dw/stride.hpp"
#include "cast_guns.hpp"
#include "grips.hpp"

namespace dw {
namespace {
constexpr float TOGETHER = 0.45f;       // (loops) his feet pass each other here, and half a loop on: where a walk begins and ends
// A joint's turn from the rig's angles.
Matrix turned(Vector3 a) { return MatrixMultiply(MatrixMultiply(MatrixRotateZ(a.z), MatrixRotateX(a.x)), MatrixRotateY(a.y)); }
constexpr std::array<int, J_COUNT> make_parents() {
    std::array<int, J_COUNT> p{-1,      J_PELVIS, J_SPINE, J_CHEST, J_NECK,   J_HEAD,  J_CHEST, J_SHO_L, J_ELB_L,
                               J_CHEST, J_SHO_R,  J_ELB_R, J_PELVIS, J_HIP_L, J_KNE_L, J_PELVIS, J_HIP_R, J_KNE_R};
    for (int side = 0; side < 2; ++side)   // each finger hangs off the wrist, segment after segment
        for (int f = 0; f < 5; ++f)
            for (int k = 0; k < 3; ++k) {
                const int j = finger_joint(side == 1, f, k);
                p[size_t(j)] = k == 0 ? (side ? J_WRI_R : J_WRI_L) : j - 1;
            }
    return p;
}
constexpr std::array<int, J_COUNT> PARENT = make_parents();
enum RootMode { STAND = 0, BACK = 1, PRONE = 2, SIT = 3 };

float frand(unsigned& s) {   // xorshift: deterministic per character, no global RNG state
    s ^= s << 13; s ^= s >> 17; s ^= s << 5;
    return float(s & 0xFFFFFF) / float(0xFFFFFF);
}
Vector3 closest_on_segment(Vector3 p, Vector3 a, Vector3 b) {
    Vector3 ab = Vector3Subtract(b, a);
    float t = std::clamp(Vector3DotProduct(Vector3Subtract(p, a), ab) / std::max(Vector3LengthSqr(ab), 1e-8f), 0.0f, 1.0f);
    return Vector3Add(a, Vector3Scale(ab, t));
}
}  // namespace

Character build_survivor();
Character build_drowned(int variant);
Character build_citizen(const std::string& id, int variant);
// The Drowned are townspeople built by tools/characters (.dwc files); until one is built, the
// procedural corpse stands in for it.
Character Character::make(Kind k, int variant) {
    if (k == Kind::Survivor) return build_survivor();
    static const char* const CITIZENS[] = {"office_worker", "woman_dress", "pieter"};
    const std::string id = CITIZENS[((variant % 3) + 3) % 3];
    if (FileExists((repo_root() + "/engine/assets/characters/" + id + ".dwc").c_str())) return build_citizen(id, variant);
    return build_drowned(variant);
}

// Procedural detail is sampled in each part's own space; without an offset every part (both
// hands, both feet...) would start at the same spot in the pattern and share its blotches.
Vector3 Character::pattern_offset() {
    unsigned h = (++parts_) * 2654435761u ^ 0x5bd1e995u;
    auto f = [&h]() { h ^= h << 13; h ^= h >> 17; h ^= h << 5; return float(h % 10000) / 10000.0f * 40.0f - 20.0f; };
    float x = f(), y = f(), z = f();
    return {x, y, z};
}

void Character::add_rigid(int joint, int region, MeshData& d, int tag, int drive, Vector3 travel, const std::array<Texture2D, 3>& maps, const Matrix& lay) {
    if (!d.count()) return;
    const Vector3 o = pattern_offset();
    for (size_t i = 0; i < d.count(); ++i) { d.tan[i * 4] += o.x; d.tan[i * 4 + 1] += o.y; d.tan[i * 4 + 2] += o.z; }
    rigid_.push_back({joint, region, upload(d), tag, drive, travel, maps, lay});
}

void Character::add_sweep(Sweep s, std::vector<Pt> pts) {
    s.surface(pattern_offset());
    Dyn d{std::move(s), std::move(pts), {}};
    d.mesh = upload(d.sweep.data, true);   // real positions arrive on the first animate()
    dyn_.push_back(std::move(d));
}

void Character::add_dangle(int joint, int region, Vector3 anchor, Vector3 rest, int n, float seg, Profile prof, int mat, Color c,
                           float drag, float stiff, int pin_joint, Vector3 pin) {
    Dangle d{joint, region, anchor, Vector3Normalize(rest), pin_joint, pin, n, seg, drag, stiff, {}, {},
             Sweep(std::max(6, (n - 1) * 3 + 1), 6, std::move(prof), mat, c, seg * (n - 1)), {}, false};
    d.sweep.surface(pattern_offset());
    d.p.assign(n, {});
    d.prev.assign(n, {});
    d.mesh = upload(d.sweep.data, true);
    dangles_.push_back(std::move(d));
}

// Each finger joint bends about the line across its finger and along the palm (the finger's
// direction crossed with the way the palm faces): a hinge, like a knuckle. The palm faces across
// the knuckle line, away from the back of the hand; the thumb bends toward the palm the same way.
void Character::find_hinges() {
    for (int side = 0; side < 2; ++side) {
        const bool right = side == 1;
        const Vector3 wrist = rest_[right ? J_WRI_R : J_WRI_L];
        const Vector3 index = Vector3Subtract(rest_[finger_joint(right, F_INDEX, 0)], wrist);
        const Vector3 little = Vector3Subtract(rest_[finger_joint(right, F_LITTLE, 0)], wrist);
        Vector3 palm = Vector3Normalize(Vector3CrossProduct(index, little));   // (the right hand's; the left is its mirror)
        if (!right) palm = Vector3Negate(palm);
        for (int f = 0; f < 5; ++f)
            for (int k = 0; k < 3; ++k) {
                const int j = finger_joint(right, f, k);
                const Vector3 along = k < 2 ? Vector3Subtract(rest_[j + 1], rest_[j]) : Vector3Subtract(rest_[j], rest_[j - 1]);
                hinge_[j] = Vector3Normalize(Vector3CrossProduct(Vector3Normalize(along), palm));
            }
    }
}

void Character::curl(Vector3* T, bool right, int finger, float k0, float k1, float k2, float together) const {
    const float a[3] = {k0, k1, k2};
    // Brought in toward the middle finger at the knuckle (`together` of the way): the rest pose's
    // hand is splayed, and a flat hand with its fingers apart looks like a starfish, not a hand.
    Matrix in = MatrixIdentity();
    if (together != 0 && finger != F_MIDDLE) {        // (and a thumb down alongside them)
        const int j0 = finger_joint(right, finger, 0), m0 = finger_joint(right, F_MIDDLE, 0);
        const Vector3 d = Vector3Normalize(Vector3Subtract(rest_[j0 + 1], rest_[j0]));
        const Vector3 dm = Vector3Normalize(Vector3Subtract(rest_[m0 + 1], rest_[m0]));
        const Vector3 axis = Vector3CrossProduct(d, dm);
        const float len = Vector3Length(axis);
        if (len > 1e-4f) in = MatrixRotate(Vector3Scale(axis, 1.0f / len), together * std::atan2(len, Vector3DotProduct(d, dm)));
    }
    for (int k = 0; k < 3; ++k) {
        const int j = finger_joint(right, finger, k);
        // The bend as this rig's three angles (z, then x, then y): R = Ry Rx Rz.
        const Matrix m = k == 0 ? MatrixMultiply(in, MatrixRotate(hinge_[j], a[k])) : MatrixRotate(hinge_[j], a[k]);
        T[j] = {std::asin(std::clamp(-m.m9, -1.0f, 1.0f)), std::atan2(m.m8, m.m10), std::atan2(m.m1, m.m5)};
    }
}

// Three maps on disk, <base>_color.png, _facing.png and _surface.png: loaded once, shared by everyone
// who wears them (for the program's life: a few dozen MB). No files: no textures (id 0).
std::array<Texture2D, 3> Character::shared_maps(const std::string& base, bool tiles) {
    static std::map<std::string, std::array<Texture2D, 3>> shared;
    auto it = shared.find(base);
    if (it == shared.end()) {
        std::array<Texture2D, 3> t{};
        const char* kinds[3] = {"_color.png", "_facing.png", "_surface.png"};
        for (size_t k = 0; k < 3; ++k) {
            if (!FileExists((base + kinds[k]).c_str())) continue;
            t[k] = LoadTexture((base + kinds[k]).c_str());
            GenTextureMipmaps(&t[k]);
            SetTextureFilter(t[k], TEXTURE_FILTER_ANISOTROPIC_8X);
            SetTextureWrap(t[k], tiles ? TEXTURE_WRAP_REPEAT : TEXTURE_WRAP_CLAMP);
        }
        it = shared.emplace(base, t).first;
    }
    return it->second;
}

// A sculpted body's baked maps are next to its file; a plain body has none.
void Character::load_maps(const std::string& path) {
    maps_ = shared_maps(path.substr(0, path.size() - 4), false);
    head_maps_ = shared_maps(path.substr(0, path.size() - 4) + "_head", false);
}

bool Character::load_body(const std::string& path) {
    const CharacterFile f = CharacterFile::load(path);
    if (!f.ok() || f.joints.size() != size_t(J_COUNT)) {
        TraceLog(LOG_ERROR, "character: %s", f.ok() ? "joint count mismatch" : f.error.c_str());
        return false;
    }
    for (int j = 0; j < J_COUNT; ++j) {
        rest_[j] = {f.joints[j][0], f.joints[j][1], f.joints[j][2]};
        off_[j] = PARENT[j] < 0 ? rest_[j] : Vector3Subtract(rest_[j], rest_[PARENT[j]]);
    }
    find_hinges();
    load_maps(path);
    pelvis_h_ = rest_[J_PELVIS].y;
    for (const auto& p : f.parts) add_skinned(p);
    // The torso's shape, for keeping the elbows and forearms out of it (arm_to): the body's own
    // vertices (torso, coat), each in the frame of the joint that carries it most, the chest's
    // for the upper half and the pelvis's for the lower.
    for (const auto& p : f.parts)
        for (size_t v = 0; v < p.vertices(); ++v) {
            if (v < p.region.size() && p.region[v] != R_BODY) continue;
            int top = 0;
            for (int k = 1; k < 4; ++k)
                if (p.weight[v * 4 + k] > p.weight[v * 4 + top]) top = k;
            const int j = p.joint[v * 4 + top];
            const Vector3 at{p.pos[v * 3], p.pos[v * 3 + 1], p.pos[v * 3 + 2]};
            auto in = [&](int frame) { const Vector3 l = Vector3Subtract(at, rest_[frame]); return clearance::V3{l.x, l.y, l.z}; };
            if (j == J_CHEST || j == J_SPINE) torso_[0].add(in(J_CHEST));
            if (j == J_PELVIS || j == J_SPINE) torso_[1].add(in(J_PELVIS));
        }
    for (auto& t : torso_) t.finish();
    if (const std::string moves = path.substr(0, path.size() - 4) + ".face"; FileExists(moves.c_str())) load_face(moves);
    for (const auto& a : f.anchors)
        anchors_.push_back({a.name, a.joint, {a.pos[0], a.pos[1], a.pos[2]}, {a.dir[0], a.dir[1], a.dir[2]}});
    return true;
}

const Character::Anchor* Character::anchor(const std::string& name) const {
    for (const auto& a : anchors_)
        if (a.name == name) return &a;
    return nullptr;
}

// Each strand is a tube: rings of (sides + 1) vertices (the last repeats the first, so the
// pattern coordinate "around" can run 0..1 without jumping back at a seam), plus a tip vertex.
// A tube has strand::rings(n, sub) of them (dw/strand_tube.hpp); a ribbon one per point.
// Pattern space for strands (read by the shader's locs material): x = around (0..1, plus a
// per-strand phase), y = metres along the strand, z = a per-strand seed.
void Character::add_strands(Strands s) {
    if (s.ribbon) s.sides = 2;   // three vertices across: edge, middle, edge
    const int count = int(s.anchor.size()), ring = s.sides, row = ring + 1;
    const int rows = s.ribbon ? s.n : strand::rings(s.n, s.sub), per = rows * row + (s.ribbon ? 0 : 1);
    s.p.assign(size_t(count) * s.n, {});
    s.prev = s.p;
    Mesh m{};
    m.vertexCount = count * per;
    m.triangleCount = count * ((rows - 1) * ring * 2 + (s.ribbon ? 0 : ring));
    m.vertices = static_cast<float*>(MemAlloc(unsigned(m.vertexCount * 3 * sizeof(float))));
    m.normals = static_cast<float*>(MemAlloc(unsigned(m.vertexCount * 3 * sizeof(float))));
    m.texcoords = static_cast<float*>(MemAlloc(unsigned(m.vertexCount * 2 * sizeof(float))));
    m.tangents = static_cast<float*>(MemAlloc(unsigned(m.vertexCount * 4 * sizeof(float))));
    m.colors = static_cast<unsigned char*>(MemAlloc(unsigned(m.vertexCount * 4)));
    m.indices = static_cast<unsigned short*>(MemAlloc(unsigned(m.triangleCount * 3 * sizeof(unsigned short))));
    unsigned short* ix = m.indices;
    for (int k = 0; k < count; ++k) {
        const int base = k * per;
        for (int i = 0; i + 1 < rows; ++i)
            for (int j = 0; j < ring; ++j) {
                const int a = base + i * row + j, b = a + 1, c = a + row, d = b + row;
                *ix++ = (unsigned short)a; *ix++ = (unsigned short)c; *ix++ = (unsigned short)b;
                *ix++ = (unsigned short)b; *ix++ = (unsigned short)c; *ix++ = (unsigned short)d;
            }
        const int tip = base + rows * row, last = base + (rows - 1) * row;
        for (int j = 0; j < ring && !s.ribbon; ++j) {
            *ix++ = (unsigned short)(last + j); *ix++ = (unsigned short)tip; *ix++ = (unsigned short)(last + j + 1);
        }
        Vector3 o = pattern_offset();
        if (s.ribbon) o.x = std::floor(o.x);   // so the shader finds "across" (0..1) as the fraction
        const float shade = 0.88f + 0.24f * (o.x + 20.0f) / 40.0f;   // no two strands quite the same colour
        strand::Shape shape;
        shape.n = s.n; shape.sub = s.sub; shape.seg = s.seg[k];
        shape.cuff = size_t(k) < s.cuff.size() ? s.cuff[size_t(k)] : 0.0f;
        const int cuff = s.ribbon ? -1 : strand::cuff_ring(shape);
        const float length = float(s.n - 1) * s.seg[k], lit = size_t(k) < s.shade.size() ? s.shade[size_t(k)] : 1.0f;
        for (int v = 0; v < per; ++v) {
            const int idx = base + v, ringi = std::min(v / row, rows - 1), j = v == per - 1 ? 0 : v % row;
            // How far along (m): a ribbon's rows are its points; a tube's are spread along the curve.
            const float along = s.ribbon ? float(ringi) * s.seg[k]
                              : v == per - 1 ? length + s.radius[k]
                              : ringi >= rows - strand::CAP ? length + s.radius[k] * 0.5f
                                             : strand::ring_along(shape, ringi);
            const bool brass = cuff >= 0 && (ringi == cuff + 1 || ringi == cuff + 2);
            const float frac = std::clamp(along / std::max(length, 1e-5f), 0.0f, 1.0f);
            m.texcoords[idx * 2] = float(brass ? MAT_METAL : s.mat);
            m.texcoords[idx * 2 + 1] = (0.6f + 0.4f * std::min(1.0f, along / 0.06f)) * lit;   // shadowed where they leave the scalp
            if (!s.light.empty()) {
                const float x = std::min(along / s.seg[k], float(s.n - 1) - 1e-3f);
                const float* l = &s.light[size_t(k) * size_t(s.n) + size_t(x)];
                m.texcoords[idx * 2 + 1] = l[0] + (l[1] - l[0]) * (x - std::floor(x));
            }
            m.tangents[idx * 4] = o.x + float(j) / float(ring) * (s.ribbon ? 0.999f : 1.0f);
            m.tangents[idx * 4 + 1] = o.y + along;
            m.tangents[idx * 4 + 2] = o.z;
            // Ribbons: how far toward a thinned-out edge or end (0 in the middle, 1 at the edge).
            // Tubes: how far along the strand (0 at the root, 1 at the tip).
            m.tangents[idx * 4 + 3] = s.ribbon ? std::max(std::fabs(float(j) - 1.0f), std::clamp((frac - 0.55f) / 0.45f, 0.0f, 1.0f))
                                               : s.aux_along ? frac : 0.0f;
            float t = std::clamp((frac - 0.45f) / 0.55f, 0.0f, 1.0f);   // the last half fades
            t = s.tip.a > 0 ? t * t * (3 - 2 * t) : 0.0f;
            auto ch = [&](unsigned char a, unsigned char b) {
                return (unsigned char)std::clamp((float(a) + (float(b) - float(a)) * t) * shade, 0.0f, 255.0f);
            };
            m.colors[idx * 4] = ch(s.col.r, s.tip.r); m.colors[idx * 4 + 1] = ch(s.col.g, s.tip.g);
            m.colors[idx * 4 + 2] = ch(s.col.b, s.tip.b); m.colors[idx * 4 + 3] = 255;
            if (brass) { m.colors[idx * 4] = 176; m.colors[idx * 4 + 1] = 134; m.colors[idx * 4 + 2] = 74; }
        }
    }
    UploadMesh(&m, true);
    s.mesh = m;
    strands_.push_back(std::move(s));
}

void Character::settle() {
    for (auto& s : strands_) s.live = false;
    for (auto& d : dangles_) d.live = false;
}

void Character::step_strands(float dt) {
    const float h = std::clamp(dt, 1e-4f, 1.0f / 20.0f);
    const Vector3 grav{0, -9.8f * h * h, 0};
    // The numbers were found at 60 frames a second; at any other rate they do the same in the same time.
    const float beats = h * 60, keep = std::pow(0.95f, beats) * strand::pace(h, strand_h_);
    strand_h_ = h;
    // Thrown about in a kick, a dodge or by a blow, his locs go along with his head for the most part: they're heavy, and tied to it.
    const bool thrown = kind == Kind::Survivor && (pose_was_ == Pose::Kick || pose_was_ == Pose::Dodge || pose_was_ == Pose::Hurt);
    thrown_ += ((thrown ? 0.68f : 0.0f) - thrown_) * smoothing(thrown ? 60.0f : 5.0f, h);
    const Vector3 head = joint(J_HEAD), along = Vector3Scale(Vector3Subtract(head, head_was_), thrown_);
    head_was_ = head;
    struct Seg { Vector3 a, b; float r; };
    std::vector<Seg> caps;
    for (const auto& c : colliders_) caps.push_back({Vector3Transform(c.oa, W_[c.a]), Vector3Transform(c.ob, W_[c.b]), c.r});
    for (auto& s : strands_) {
        const Matrix& W = W_[s.joint];
        const int count = int(s.anchor.size());
        // The hairstyle was set on an upright head: a head lying on the ground lets go of it (the
        // hair falls where gravity takes it, and lies on the floor).
        const float upright = std::clamp(W.m5, 0.0f, 1.0f), hold = upright * upright * (3 - 2 * upright);
        const float floor_y = pos_.y;
        if (s.live && count > 0 && strand::leapt(s.p[0], Vector3Transform(s.rest[0], W))) s.live = false;   // (put somewhere else: it comes along)
        for (int k = 0; k < count; ++k) {
            Vector3* p = &s.p[size_t(k) * s.n];
            Vector3* q = &s.prev[size_t(k) * s.n];
            auto rest_at = [&](int i) { return Vector3Transform(s.rest[size_t(k) * s.n + i], W); };
            if (!s.live)
                for (int i = 0; i < s.n; ++i) p[i] = q[i] = rest_at(i);
            const int held = size_t(k) < s.pinned.size() ? std::clamp(s.pinned[size_t(k)], 1, s.n) : 1;   // (these go where the head goes)
            for (int i = 0; i < held; ++i) p[i] = q[i] = rest_at(i);
            for (int i = held; i < s.n; ++i) {
                const Vector3 v = Vector3Scale(Vector3Subtract(p[i], q[i]), keep);
                q[i] = Vector3Add(p[i], along);
                p[i] = Vector3Add(q[i], Vector3Add(v, grav));
                p[i] = Vector3Lerp(p[i], rest_at(i), 1 - std::pow(1 - std::min(0.999f, hold * s.stiff[k] * (1.0f - 0.45f * float(i) / float(s.n - 1))), beats));   // firm at the root
            }
            for (int it = 0; it < 3; ++it) {
                for (int i = held - 1; i + 1 < s.n; ++i) {
                    Vector3 d = Vector3Subtract(p[i + 1], p[i]);
                    const float L = Vector3Length(d);
                    if (L < 1e-6f) continue;
                    const Vector3 corr = Vector3Scale(d, (L - s.seg[k]) / L);
                    if (i == held - 1) p[i + 1] = Vector3Subtract(p[i + 1], corr);
                    else { p[i] = Vector3Add(p[i], Vector3Scale(corr, 0.5f)); p[i + 1] = Vector3Subtract(p[i + 1], Vector3Scale(corr, 0.5f)); }
                }
                for (int i = held; i < s.n; ++i)
                    for (const auto& c : caps) {
                        const Vector3 cq = closest_on_segment(p[i], c.a, c.b), off = Vector3Subtract(p[i], cq);
                        const float l = Vector3Length(off), r = c.r + (s.ribbon ? 0.003f : s.radius[k]);
                        if (l < r && l > 1e-6f) p[i] = Vector3Add(cq, Vector3Scale(off, r / l));
                    }
                for (int i = held; i < s.n; ++i) p[i].y = std::max(p[i].y, floor_y + (s.ribbon ? 0.003f : s.radius[k]));
            }
        }
        s.live = true;
        const int ring = s.sides, row = ring + 1;
        const int rows = s.ribbon ? s.n : strand::rings(s.n, s.sub), per = rows * row + (s.ribbon ? 0 : 1);
        if (s.ribbon) {
            // Ribbons: across each point, perpendicular to the strand and to the way out from the
            // skull, so they lie flat against the head and hang flat down the back.
            const Vector3 A = Vector3Transform(s.axisA, W), B = Vector3Transform(s.axisB, W);
            for (int k = 0; k < count; ++k) {
                const Vector3* p = &s.p[size_t(k) * s.n];
                for (int i = 0; i < s.n; ++i) {
                    const Vector3 t = Vector3Normalize(Vector3Subtract(p[std::min(i + 1, s.n - 1)], p[std::max(i - 1, 0)]));
                    Vector3 out = Vector3Subtract(p[i], closest_on_segment(p[i], A, B));
                    out = Vector3Subtract(out, Vector3Scale(t, Vector3DotProduct(out, t)));
                    if (Vector3LengthSqr(out) < 1e-10f) out = {0, 0, 1};
                    out = Vector3Normalize(out);
                    const Vector3 across = Vector3CrossProduct(t, out);
                    const float half = s.radius[k] * 0.5f * (1.0f - s.taper * float(i) / float(s.n - 1));
                    for (int j = 0; j <= ring; ++j) {
                        const float u = float(j) - 1.0f;   // -1, 0, 1
                        const Vector3 pos = Vector3Add(Vector3Add(p[i], Vector3Scale(across, u * half)),
                                                       Vector3Scale(out, (1.0f - u * u) * half * 0.2f));   // cupped a little
                        const int idx = k * per + i * row + j;
                        std::memcpy(&s.mesh.vertices[idx * 3], &pos, 12);
                        std::memcpy(&s.mesh.normals[idx * 3], &out, 12);
                    }
                }
            }
            UpdateMeshBuffer(s.mesh, 0, s.mesh.vertices, s.mesh.vertexCount * 12, 0);
            UpdateMeshBuffer(s.mesh, 2, s.mesh.normals, s.mesh.vertexCount * 12, 0);
            continue;
        }
        // Rebuild the tubes (dw/strand_tube.hpp): a smooth, lumpy rope through each strand's points,
        // rounded off at its end.
        std::vector<strand::Ring>& rings = ring_scratch_;
        rings.resize(size_t(rows));
        std::vector<float>& cs = circle_scratch_;
        cs.resize(size_t(row) * 2);
        for (int j = 0; j <= ring; ++j) {
            const float a = 2.0f * PI * float(j % ring) / float(ring);
            cs[size_t(j) * 2] = std::cos(a);
            cs[size_t(j) * 2 + 1] = std::sin(a);
        }
        strand::Shape shape;
        shape.n = s.n; shape.sub = s.sub; shape.taper = s.taper; shape.lump = s.lump; shape.wave = s.wave; shape.root = s.root;
        for (int k = 0; k < count; ++k) {
            shape.seg = s.seg[k];
            shape.radius = s.radius[k] * s.fluff;
            shape.phase = float(k) * 1.7f;
            shape.cuff = size_t(k) < s.cuff.size() ? s.cuff[size_t(k)] : 0.0f;
            const Vector3 tip = strand::build(&s.p[size_t(k) * s.n], shape, {W.m0, W.m1, W.m2}, rings.data());
            float* vp = &s.mesh.vertices[size_t(k) * per * 3];
            float* np = &s.mesh.normals[size_t(k) * per * 3];
            for (int i = 0; i < rows; ++i) {
                const strand::Ring& g = rings[size_t(i)];
                for (int j = 0; j <= ring; ++j, vp += 3, np += 3) {
                    const float c = cs[size_t(j) * 2], sn = cs[size_t(j) * 2 + 1];
                    const Vector3 nrm{g.x.x * c + g.y.x * sn, g.x.y * c + g.y.y * sn, g.x.z * c + g.y.z * sn};
                    vp[0] = g.c.x + nrm.x * g.r; vp[1] = g.c.y + nrm.y * g.r; vp[2] = g.c.z + nrm.z * g.r;
                    np[0] = nrm.x; np[1] = nrm.y; np[2] = nrm.z;
                }
            }
            const Vector3 dir = Vector3Normalize(Vector3Subtract(tip, rings[size_t(rows - 1)].c));
            std::memcpy(vp, &tip, 12);
            std::memcpy(np, &dir, 12);
        }
        UpdateMeshBuffer(s.mesh, 0, s.mesh.vertices, s.mesh.vertexCount * 12, 0);
        UpdateMeshBuffer(s.mesh, 2, s.mesh.normals, s.mesh.vertexCount * 12, 0);
    }
}

// How much of the wrist's turn a sleeve's very end takes (add_skinned).
constexpr float CUFF_FOLLOWS = 0.55f;

// Upload one skinned part. Vertex layout as the character shader expects (see mesh_builder.hpp),
// plus four joint ids and weights; the shader blends the joints' matrices (GPU skinning).
void Character::add_skinned(const FilePart& p) {
    const int n = int(p.vertices());
    auto alloc = [](size_t bytes) { return MemAlloc(static_cast<unsigned int>(bytes)); };
    Mesh m{};
    m.vertexCount = n;
    m.triangleCount = int(p.index.size() / 3);
    m.vertices = static_cast<float*>(alloc(p.pos.size() * sizeof(float)));
    m.normals = static_cast<float*>(alloc(p.nrm.size() * sizeof(float)));
    m.texcoords = static_cast<float*>(alloc(size_t(n) * 2 * sizeof(float)));
    m.tangents = static_cast<float*>(alloc(size_t(n) * 4 * sizeof(float)));
    m.colors = static_cast<unsigned char*>(alloc(p.col.size()));
    m.indices = static_cast<unsigned short*>(alloc(p.index.size() * sizeof(unsigned short)));
    m.boneIds = static_cast<unsigned char*>(alloc(p.joint.size()));
    m.boneWeights = static_cast<float*>(alloc(p.weight.size() * sizeof(float)));
    static_assert(J_COUNT == 48, "the skinning shader (shaders.cpp, CHAR_VS) holds boneMatrices[48]: one per joint");
    m.boneCount = J_COUNT;
    m.boneMatrices = static_cast<Matrix*>(alloc(sizeof(Matrix) * J_COUNT));
    m.texcoords2 = static_cast<float*>(alloc(size_t(n) * 2 * sizeof(float)));   // x: the body region (cut-off ones aren't drawn)
    std::vector<std::vector<int>> by_region(R_COUNT);
    std::memcpy(m.vertices, p.pos.data(), p.pos.size() * sizeof(float));
    std::memcpy(m.normals, p.nrm.data(), p.nrm.size() * sizeof(float));
    std::memcpy(m.colors, p.col.data(), p.col.size());
    std::memcpy(m.indices, p.index.data(), p.index.size() * sizeof(unsigned short));
    std::memcpy(m.boneIds, p.joint.data(), p.joint.size());
    std::memcpy(m.boneWeights, p.weight.data(), p.weight.size() * sizeof(float));
    const Vector3 o = pattern_offset();
    for (int i = 0; i < n; ++i) {
        m.texcoords[i * 2] = float(p.mat[i]);
        m.texcoords[i * 2 + 1] = float(p.col[i * 4 + 3]) / 255.0f;   // baked occlusion rides in the colour's alpha
        m.tangents[i * 4] = p.pos[i * 3] + o.x;   // pattern space: the rest pose, so detail sticks to the skin
        m.tangents[i * 4 + 1] = p.pos[i * 3 + 1] + o.y;
        m.tangents[i * 4 + 2] = p.pos[i * 3 + 2] + o.z;
        m.tangents[i * 4 + 3] = i < int(p.aux.size()) ? p.aux[i] : 0.0f;   // the material's spare value (see dwc.py)
        const int reg = i < int(p.region.size()) ? std::min(int(p.region[i]), int(R_COUNT) - 1) : int(R_BODY);
        m.texcoords2[i * 2] = float(reg);
        m.texcoords2[i * 2 + 1] = 0;
        if (p.mat[i] >= 100) {   // baked: its place on the maps (its occlusion is in them)
            m.texcoords[i * 2 + 1] = p.uv[size_t(i) * 2];
            m.texcoords2[i * 2 + 1] = p.uv[size_t(i) * 2 + 1];
        }
        by_region[size_t(reg)].push_back(i);
    }
    // A sleeve's cuff follows the hand a little as the wrist bends, the way cloth gathered round a
    // wrist does: skinned to the forearm alone, a bent wrist's skin pokes out through it.
    if (p.name != "body")
        for (int i = 0; i < n; ++i) {
            if (m.texcoords2[i * 2] != float(R_FARM_L) && m.texcoords2[i * 2] != float(R_FARM_R)) continue;
            const int wrist = m.texcoords2[i * 2] == float(R_FARM_L) ? J_WRI_L : J_WRI_R;
            const float d = Vector3Distance({p.pos[size_t(i) * 3], p.pos[size_t(i) * 3 + 1], p.pos[size_t(i) * 3 + 2]}, rest_[wrist]);
            constexpr float REACH = 0.06f;
            if (d >= REACH) continue;
            float* w = &m.boneWeights[i * 4];
            unsigned char* id = &m.boneIds[i * 4];
            const float share = CUFF_FOLLOWS * (1.0f - d / REACH);
            int slot = -1;
            for (int k = 0; k < 4; ++k) if (id[k] == wrist) slot = k;
            if (slot < 0) {   // (the slot with the least weight makes room)
                slot = 0;
                for (int k = 1; k < 4; ++k) if (w[k] < w[slot]) slot = k;
                const float freed = w[slot];
                w[slot] = 0;
                id[slot] = static_cast<unsigned char>(wrist);
                const float rest = 1.0f - freed;
                if (rest > 1e-5f) for (int k = 0; k < 4; ++k) w[k] /= rest;
            }
            for (int k = 0; k < 4; ++k) w[k] *= 1.0f - share;
            w[slot] += share;
        }
    for (int j = 0; j < J_COUNT; ++j) m.boneMatrices[j] = MatrixIdentity();
    UploadMesh(&m, false);
    skinned_.push_back({p.name, m, std::move(by_region)});
}

void Character::fk() {
    // Root: (pitch about a pivot height, then lift) -> yaw -> position. Pitch +x topples the body
    // backward about the pivot; -x pitches it face-down.
    Matrix root = MatrixMultiply(MatrixMultiply(MatrixTranslate(0, -pivot_, 0), MatrixRotateX(pitch_)),
                                 MatrixTranslate(0, pivot_ + lift_, 0));
    if (size != 1) root = MatrixMultiply(root, MatrixScale(size, size, size));
    root = MatrixMultiply(MatrixMultiply(root, MatrixRotateY(yaw_)), MatrixTranslate(pos_.x, pos_.y, pos_.z));
    for (int j = 0; j < J_COUNT; ++j) {
        const Vector3 a = Vector3Add(Vector3Add(ang_[j], twitch_[j]), Vector3Add(glance(j), bearing(j)));
        Matrix R = MatrixMultiply(MatrixMultiply(MatrixRotateZ(a.z), MatrixRotateX(a.x)), MatrixRotateY(a.y));
        Vector3 o = seat(j);
        if (j == J_PELVIS) o = {off_[j].x + sway_.x, pelvis_h_ + bob_ - weight.sink, off_[j].z + sway_.y};
        Matrix L = MatrixMultiply(R, MatrixTranslate(o.x, o.y, o.z));
        W_[j] = MatrixMultiply(L, PARENT[j] < 0 ? root : W_[PARENT[j]]);
    }
}

// An arm reaching for a place, solved outright (no searching, the same every frame):
//  1. the elbow bends until shoulder-to-wrist is as long as shoulder-to-goal;
//  2. the upper arm swings to point the wrist at the goal, keeping the elbow's hinge as near as it
//     can to where the pose had it (so the elbow stays down and out, the way the pose was made);
//  3. the wrist turns the hand onto the place, and the fingers ride along.
// `w` blends it in from where the pose put the hand (the goal slides from there to the place).
Vector3 Character::arm_to(bool right, const Matrix& want, float w, bool free, float* swivel) {
    const int sho = right ? J_SHO_R : J_SHO_L, elb = right ? J_ELB_R : J_ELB_L, wri = right ? J_WRI_R : J_WRI_L;
    const Matrix now = W_[wri];
    const Vector3 goal = Vector3Lerp({now.m12, now.m13, now.m14}, {want.m12, want.m13, want.m14}, w);
    const Quaternion turn = QuaternionSlerp(QuaternionFromMatrix(now), QuaternionFromMatrix(want), w);
    // 1 and 2: the elbow and the upper arm.
    const Vector3 oe = off_[elb], ow = off_[wri];
    const Vector3 os = seat(sho);
    const Matrix S = MatrixMultiply(MatrixTranslate(os.x, os.y, os.z), W_[PARENT[sho]]);   // the shoulder, unturned
    const Matrix Si = MatrixInvert(S);
    const Vector3 hinge = Vector3Subtract(Vector3Transform({W_[sho].m0, W_[sho].m1, W_[sho].m2}, Si), Vector3Transform({0, 0, 0}, Si));
    const TwoBone arm = solve_two_bone(oe, ow, Vector3Transform(goal, Si), hinge);
    W_[sho] = MatrixMultiply(arm.turn, S);
    W_[elb] = MatrixMultiply(MatrixMultiply(MatrixRotateX(arm.elbow), MatrixTranslate(oe.x, oe.y, oe.z)), W_[sho]);
    // ... and then the elbow swung round the shoulder-to-wrist line (the hand stays put) to where
    // the arm is out of his body and, when `free` (working a reload, where nothing fitted says
    // where the elbow goes), the wrist is least bent and twisted: an elbow finds its own way, the
    // way you lift it off your ribs or turn it out to bring a hand round. Eased, so it never snaps.
    float& swung = swivel ? *swivel : swivel_[right ? 1 : 0];      // (one of its own where an arm is placed twice in a frame)
    float want_swivel = 0;
    if (!torso_[0].empty()) {
        const Vector3 s0 = joint(sho), e0 = joint(elb);
        const Vector3 axis = Vector3Normalize(Vector3Subtract(goal, s0));
        const Matrix T = QuaternionToMatrix(turn);
        auto about = [&](float a) {
            return MatrixMultiply(MatrixMultiply(MatrixTranslate(-s0.x, -s0.y, -s0.z), MatrixRotate(axis, a)), MatrixTranslate(s0.x, s0.y, s0.z));
        };
        auto into = [&](float a) {   // how far the arm, swivelled by a, is in the body (m)
            const Vector3 e = Vector3Add(s0, Vector3RotateByAxisAngle(Vector3Subtract(e0, s0), axis, a));
            float d = -1;
            for (float k : {0.6f, 1.0f}) d = std::max(d, torso_in(Vector3Lerp(s0, e, k), 0.05f));   // the upper arm, the elbow
            for (float k : {0.3f, 0.6f}) d = std::max(d, torso_in(Vector3Lerp(e, goal, k), 0.042f));   // the forearm
            return d - press_;
        };
        auto strain = [&](float a) {   // how far past comfortable the wrist would be (radians)
            Matrix X = MatrixMultiply(MatrixTranslate(ow.x, ow.y, ow.z), MatrixMultiply(W_[elb], about(a)));
            X.m12 = X.m13 = X.m14 = 0;
            float sw = 0, tw = 0;
            swing_twist(QuaternionFromMatrix(MatrixMultiply(T, MatrixInvert(X))), ow, sw, tw);
            return std::max(sw - 40.0f * DEG2RAD, 0.0f) + 0.6f * std::max(std::fabs(tw) - 75.0f * DEG2RAD, 0.0f);
        };
        // The cost of a swivel: being in the body above all, then a strained wrist, then lifting
        // the elbow (people keep their elbows down), then how far it swings.
        auto cost = [&](float a) {
            const Vector3 e = Vector3RotateByAxisAngle(Vector3Subtract(e0, s0), axis, a);   // (from the shoulder)
            const float lift = e.y - (e0.y - s0.y);
            const float wing = std::max(e.y + 0.08f, 0.0f);   // the elbow up near the shoulder's height or over it: a chicken wing
            return std::max(into(a), 0.0f) * 60.0f + (free ? strain(a) * 0.8f : 0.0f) + std::max(lift, 0.0f) * 1.5f +
                   wing * 25.0f + std::fabs(a) * 0.01f;
        };
        if (free || into(0) > 0) {
            float best = cost(0);
            for (int i = -17; i <= 18; ++i) {   // every 10 degrees round
                const float a = float(i) * (10.0f * DEG2RAD), c = cost(a);
                if (c < best) { best = c; want_swivel = a; }
            }
        }
    }
    want_swivel += (right ? -1.0f : 1.0f) * flare_;      // (lifted out to the sides)
    // (eased the short way round)
    const float gap = std::remainder(want_swivel * w - swung, 2 * PI);
    swung = std::remainder(swung + std::clamp(gap * smoothing(18.0f, dt_), -10.0f * dt_, 10.0f * dt_), 2 * PI);
    if (std::fabs(swung) > 1e-4f) {
        const Vector3 s0 = joint(sho);
        const Vector3 axis = Vector3Normalize(Vector3Subtract(goal, s0));
        const Matrix about = MatrixMultiply(MatrixMultiply(MatrixTranslate(-s0.x, -s0.y, -s0.z), MatrixRotate(axis, swung)),
                                            MatrixTranslate(s0.x, s0.y, s0.z));
        W_[sho] = MatrixMultiply(W_[sho], about);
        W_[elb] = MatrixMultiply(W_[elb], about);
    }
    // 3. The wrist: whatever turn takes the forearm's end to the place's.
    const Matrix X = MatrixMultiply(MatrixTranslate(ow.x, ow.y, ow.z), W_[elb]);
    Matrix Xr = X;
    Xr.m12 = Xr.m13 = Xr.m14 = 0;
    const Matrix bend = MatrixMultiply(QuaternionToMatrix(turn), MatrixInvert(Xr));   // the wrist's own turn
    W_[wri] = MatrixMultiply(bend, X);
    const int f0 = right ? J_THUMB1_R : J_THUMB1_L;
    for (int j = f0; j < f0 + 15; ++j) {   // the fingers ride the wrist
        const Vector3 a = Vector3Add(Vector3Add(ang_[j], twitch_[j]), Vector3Add(glance(j), bearing(j)));
        const Matrix Rj = MatrixMultiply(MatrixMultiply(MatrixRotateZ(a.z), MatrixRotateX(a.x)), MatrixRotateY(a.y));
        W_[j] = MatrixMultiply(MatrixMultiply(Rj, MatrixTranslate(off_[j].x, off_[j].y, off_[j].z)), W_[PARENT[j]]);
    }
    return {std::asin(std::clamp(-bend.m9, -1.0f, 1.0f)), std::atan2(bend.m8, bend.m10), std::atan2(bend.m1, bend.m5)};
}

// How far a ball at `p` (world) of radius `r` is into his torso (m; <= 0: clear), by the shape
// load_body took of it.
float Character::torso_in(Vector3 p, float r) const {
    float d = -1;
    for (int i = 0; i < 2; ++i) {
        if (torso_[i].empty()) continue;
        const Vector3 l = Vector3Transform(p, MatrixInvert(W_[i == 0 ? J_CHEST : J_PELVIS]));
        d = std::max(d, torso_[i].depth({l.x, l.y, l.z}, r));
    }
    return d;
}

namespace {
// Between two wrist places: the position along a curve, the turn the shortest way round.
Matrix blend_frames(const Matrix& a, const Matrix& b, Vector3 at, float k) {
    Matrix m = QuaternionToMatrix(QuaternionSlerp(QuaternionFromMatrix(a), QuaternionFromMatrix(b), k));
    m.m12 = at.x; m.m13 = at.y; m.m14 = at.z;
    return m;
}
Vector3 origin(const Matrix& m) { return {m.m12, m.m13, m.m14}; }
}  // namespace

// The front of the torso at a height: from well ahead of it, in until it's met.
Vector3 Character::coat_at(float x, float y) const {
    float z = -0.34f;
    if (!torso_[0].empty())
        while (z < 0 && torso_[0].depth({x, y, z}, 0) < 0) z += 0.004f;
    else z = -0.14f;
    return Vector3Transform({x, y, z}, W_[J_CHEST]);
}

Vector3 Character::palm_point(bool right) const {
    const int w = right ? J_WRI_R : J_WRI_L;
    return Vector3Transform(Vector3Scale(off_[finger_joint(right, F_MIDDLE, 0)], 0.75f), W_[w]);
}

Matrix Character::palm_to(bool right, const Palm& p) const {
    const int m = finger_joint(right, F_MIDDLE, 0);
    const Vector3 mid = off_[m], f = Vector3Normalize(mid), h = hinge_[m];
    const Vector3 n = Vector3Normalize(Vector3CrossProduct(h, f));                        // (the hinge curls the fingers toward the palm)
    const Vector3 into = Vector3Normalize(p.into), along = Vector3Normalize(Vector3Subtract(p.fingers, Vector3Scale(into, Vector3DotProduct(p.fingers, into))));
    auto frame = [](Vector3 a, Vector3 b) {       // a, b, a x b as the axes
        const Vector3 c = Vector3CrossProduct(a, b);
        return Matrix{a.x, b.x, c.x, 0, a.y, b.y, c.y, 0, a.z, b.z, c.z, 0, 0, 0, 0, 1};
    };
    Matrix R = MatrixMultiply(MatrixTranspose(frame(f, n)), frame(along, into));
    const Vector3 palm = Vector3Transform(Vector3Add(Vector3Scale(mid, 0.75f), Vector3Scale(n, 0.016f)), R);
    R.m12 = p.at.x - palm.x, R.m13 = p.at.y - palm.y, R.m14 = p.at.z - palm.z;
    return R;
}

Matrix Character::reload_place(const reload::Step& s, const Matrix& G) const {
    switch (s.place) {
        case reload::Place::Grip: {   // on the gun (the 870's fore-end where the pump has it)
            Matrix at = G;
            if (weapon_ == 1)
                for (const Rigid& r : rigid_)
                    if (r.drive == 2 && r.tag == 2) {
                        const Vector3 t = Vector3Transform(Vector3Scale(r.travel, pump), MatrixTranspose(shotgun_hold()));   // (wrist -> built: the hold's turn undone)
                        at = MatrixMultiply(MatrixTranslate(t.x, t.y, t.z), G);
                    }
            return MatrixMultiply(MatrixInvert(support_ ? support_->hold : MatrixIdentity()), at);
        }
        case reload::Place::Pocket: {
            const ReloadShape& r = reload_shape;
            const Matrix in = MatrixMultiply(MatrixMultiply(MatrixRotateX(r.pocket_tilt), MatrixRotateY(r.pocket_turn)),
                                             MatrixTranslate(r.pocket_at.x, r.pocket_at.y, r.pocket_at.z));
            return MatrixMultiply(in, W_[J_PELVIS]);
        }
        case reload::Place::Load:
        default:
            if (weapon_ == 1) return MatrixMultiply(MatrixInvert(grips::SHELL_LEFT.hold), MatrixMultiply(cast::shell_in(s.along), G));
            const Vector3 out = Vector3Scale(cast::m92fs_well_out(), s.along * 0.001f);   // (mm out of the grip)
            return MatrixMultiply(MatrixInvert(grips::MAG_LEFT.hold), MatrixMultiply(MatrixTranslate(out.x, out.y, out.z), G));
    }
}

void Character::reload_fingers(reload::Hand h, Vector3* f) const {
    const Grip& held = weapon_ == 1 ? grips::SHELL_LEFT : grips::MAG_LEFT;
    const Grip* grip = want_support_ ? want_support_ : support_;
    Vector3 T[J_COUNT]{};
    for (int k = F_INDEX; k <= F_LITTLE; ++k) {   // an open hand, the fingers a little curled
        const float more = 0.05f * float(k - F_INDEX);
        curl(T, false, k, 0.12f + more, 0.2f + more, 0.1f);
    }
    curl(T, false, F_THUMB, 0, 0.1f, 0.05f);
    Vector3 flat[J_COUNT]{};   // the heel of the hand: the fingers nearly straight, close together, the thumb along them
    for (int k = F_INDEX; k <= F_LITTLE; ++k) curl(flat, false, k, 0.05f, 0.08f, 0.04f, 1.2f);
    curl(flat, false, F_THUMB, 0.6f, 0.4f, 0.05f);
    // Holding the magazine: the forefinger up its front and the thumb along its side as fitted
    // (MAG_LEFT); the last three fingers wrapped loosely under the plate as a hand rests, not
    // clenched as tight as the fit pulls them (a fist's worth of bend at every joint folds the
    // fingers into the palm).
    Vector3 mag[J_COUNT]{};
    for (int k = F_MIDDLE; k <= F_LITTLE; ++k) {
        const float more = 0.08f * float(k - F_MIDDLE);
        curl(mag, false, k, 0.95f + more, 1.05f + more, 0.55f, 0.5f);
    }
    for (int k = 0; k < 15; ++k) {
        const Vector3 open = T[J_THUMB1_L + k];
        switch (h) {
            case reload::Hand::Grip: f[k] = grip ? grip->fingers[k] : open; break;
            case reload::Hand::Open: f[k] = open; break;
            case reload::Hand::Hold: f[k] = weapon_ == 0 && k >= 6 ? mag[J_THUMB1_L + k] : held.fingers[k]; break;
            case reload::Hand::Push: f[k] = k < 3 ? held.fingers[k] : Vector3Lerp(held.fingers[k], open, 0.7f); break;   // the thumb stays
            case reload::Hand::Slap: f[k] = flat[J_THUMB1_L + k]; break;
        }
    }
}

Matrix Character::load_frame() const { return W_[J_WRI_R]; }

// The hands, after the pose: each arm that has somewhere to be is bent there (arm_to), blended in
// by a weight that eases as the pose changes, so a hand slides onto the gun rather than jumping.
//  * Reloading the pistol, the right arm brings it in close (close_w_).
//  * The left hand: on the gun where its grip holds it, wherever the right hand has taken the gun
//    (aimed up or down, bucking from a shot, the 870's fore-end racked back under it); or through a
//    reload's steps (reload.hpp), curving through them; when what it follows changes, it eases
//    over from where it was (lh_fade_), held on the gun meanwhile (support_w_ eases it on and off).
void Character::hands(float dt) {
    ik_[0] = ik_[1] = false;
    const bool grapples = pose_was_ == Pose::Grapple;
    bar_ += ((grapples && weapon_ == 1 && kind == Kind::Survivor ? 1.0f : 0.0f) - bar_) * smoothing(13.0f, dt);
    // What's in the gun, what's in the hand.
    reload::Step st[reload::MAX_STEPS];
    int n = 0, seg = 0;
    float f = 0;
    if (reloading.on) {
        n = reload::steps(reloading.kind, reloading.from_grip, st);
        seg = reload::segment(st, n, reloading.t, f);
    }
    load_at_ = weapon_ == 1 ? 1 : 0;
    if (reloading.on && weapon_ == 0 && reloading.kind == reload::Kind::Magazine) {
        const float t = reloading.t;
        load_at_ = t < reload::MAG_DROP ? 0 : t < reload::MAG_GRAB ? 1 : t < reload::MAG_HOME ? 2 : 0;
    } else if (reloading.on && weapon_ == 1 && reloading.kind != reload::Kind::Magazine) {
        const float u = reload::shell_time(reloading.kind, reloading.t);
        load_at_ = u < reload::SHELL_GRAB ? 1 : u < reload::SHELL_LET_GO ? 2 : u < 0.99f ? 3 : 1;
        if (load_at_ == 3) {
            const float k = f * f * (3 - 2 * f);
            load_along_ = Lerp(st[seg].along, st[seg + 1].along, k);
        }
    }
    if (kind == Kind::Survivor) ride(), stow();
    // 1. The pistol brought in close.
    if (close_w_ > 1e-3f && weapon_ == 0) {
        float cant = reload_shape.cant, lift = 0;
        const Vector3 CLOSE_AT = reload_shape.close_at;
        const float CLOSE_PITCH = reload_shape.pitch, CLOSE_YAW = reload_shape.yaw;
        if (reloading.on && reloading.kind == reload::Kind::Magazine) {   // a flick as the empty one drops; the slap lifts it
            const float t = reloading.t;
            cant += 0.12f * std::max(0.0f, 1.0f - std::fabs(t - 0.1f) / 0.06f);
            lift = 0.012f * std::max(0.0f, 1.0f - std::fabs(t - (reload::MAG_HOME + 0.02f)) / 0.04f);
        }
        const Matrix turn = MatrixMultiply(MatrixMultiply(MatrixMultiply(MatrixRotateX(PI / 2), MatrixRotateZ(cant)), MatrixRotateX(CLOSE_PITCH)),
                                           MatrixRotateY(CLOSE_YAW));
        const Vector3 grip = Vector3Transform(cast::m92fs_at(20, -75), turn);
        const Matrix G = MatrixMultiply(MatrixMultiply(turn, MatrixTranslate(CLOSE_AT.x - grip.x, CLOSE_AT.y + lift - grip.y, CLOSE_AT.z - grip.z)),
                                        W_[J_CHEST]);
        ik_wrist_[1] = arm_to(true, MatrixMultiply(MatrixInvert(pistol_hold()), G), close_w_, reloading.on);
        ik_[1] = true;
    }
    // In a grab: each palm where it belongs on the other one. (With the shotgun it's the gun that holds it off.)
    if (grapples && !(kind == Kind::Survivor && weapon_ == 1))
        for (int side = 0; side < 2; ++side)
            if (const Palm& p = held.palm[side]; p.w > 1e-3f && !severed(side ? R_FARM_R : R_FARM_L) && !severed(side ? R_UARM_R : R_UARM_L)) {
                ik_wrist_[side] = arm_to(side == 1, palm_to(side == 1, p), p.w, true);
                ik_[side] = true;
            }
    // 2. The left hand.
    if (!support_ || support_w_ < 1e-3f) { lh_source_ = 0; return; }
    const Matrix G = gun_frame();   // the gun's built space -> world
    Matrix want;
    int source;
    if (steps_ && reloading.on && n >= 2) {   // through the steps: a curve through their places, stopping where they stop
        source = 2 + 4 * weapon_;
        const int i0 = std::max(seg - 1, 0), i3 = std::min(seg + 2, n - 1);
        const Matrix A = reload_place(st[seg], G), B = reload_place(st[seg + 1], G);
        const Vector3 p0 = origin(reload_place(st[i0], G)), p1 = origin(A), p2 = origin(B), p3 = origin(reload_place(st[i3], G));
        const float h = st[seg + 1].t - st[seg].t;
        const Vector3 m1 = st[seg].stop || seg == 0 ? Vector3{} : Vector3Scale(Vector3Subtract(p2, p0), h / std::max(st[seg + 1].t - st[i0].t, 1e-4f));
        const Vector3 m2 = st[seg + 1].stop || seg + 1 == n - 1 ? Vector3{} : Vector3Scale(Vector3Subtract(p3, p1), h / std::max(st[i3].t - st[seg].t, 1e-4f));
        const float f2 = f * f, f3 = f2 * f;
        const Vector3 at = Vector3Add(Vector3Add(Vector3Scale(p1, 2 * f3 - 3 * f2 + 1), Vector3Scale(m1, f3 - 2 * f2 + f)),
                                      Vector3Add(Vector3Scale(p2, -2 * f3 + 3 * f2), Vector3Scale(m2, f3 - f2)));
        // The turn eases in and out where the hand stops, and runs on through where it doesn't.
        const float s0 = st[seg].stop ? 0.0f : 1.0f, s1 = st[seg + 1].stop ? 0.0f : 1.0f;
        const float k = std::clamp((f3 - 2 * f2 + f) * s0 + (-2 * f3 + 3 * f2) + (f3 - f2) * s1, 0.0f, 1.0f);
        want = blend_frames(A, B, at, k);
    } else {   // on the gun where its grip holds it
        source = 1 + 4 * weapon_;
        const reload::Step grip{0, reload::Place::Grip, 0, reload::Hand::Grip, true};
        want = reload_place(grip, G);
    }
    // What it follows has changed: ease over from where it was (held on the gun).
    if (source != lh_source_) {
        if (lh_source_ != 0) { lh_from_ = lh_last_; lh_fade_ = 0; }
        lh_source_ = source;
    }
    if (lh_fade_ < 1) {
        lh_fade_ = std::min(1.0f, lh_fade_ + dt / 0.22f);
        const float k = lh_fade_ * lh_fade_ * (3 - 2 * lh_fade_);
        const Matrix from = MatrixMultiply(lh_from_, G);
        want = blend_frames(from, want, Vector3Lerp(origin(from), origin(want), k), k);
    }
    lh_last_ = MatrixMultiply(want, MatrixInvert(G));
    ik_wrist_[0] = arm_to(false, want, support_w_, steps_ && reloading.on);
    ik_[0] = true;
}

// A moment of a movement (dw/moves.hpp) laid out over his joints. His face stays on what's ahead of him whatever the rest does.
void Character::play(const moves::Body& m, Vector3* T, float& bob) {
    T[J_PELVIS] = m.pelvis, T[J_SPINE] = m.spine, T[J_CHEST] = m.chest;
    const Vector3 all = Vector3Add(m.pelvis, Vector3Add(m.spine, m.chest));
    T[J_NECK] = {-0.42f * all.x - 0.04f, -0.45f * all.y, -0.42f * all.z};
    T[J_HEAD] = {-0.38f * all.x, -0.45f * all.y, -0.42f * all.z};
    T[J_SHO_L] = m.sho_l, T[J_SHO_R] = m.sho_r, T[J_ELB_L] = {m.elb_l, 0, 0}, T[J_ELB_R] = {m.elb_r, 0, 0};
    bob = m.hips.y;
    sway_t_ = {m.hips.x, m.hips.z};
    lift_gun_ = m.gun, raise_gun_ = m.raise, flare_ = m.flare;
}

// A leg reaching for a place: the arm's own sum (solve_two_bone), seen in a mirror, for a knee folds the other way.
void Character::leg_to(int side, Vector3 goal, Quaternion foot, Vector3 across) {
    const int hip = side ? J_HIP_R : J_HIP_L, knee = side ? J_KNE_R : J_KNE_L, ankle = side ? J_ANK_R : J_ANK_L;
    const Vector3 thigh = off_[knee], shin = off_[ankle];
    const Matrix P = MatrixMultiply(MatrixTranslate(off_[hip].x, off_[hip].y, off_[hip].z), W_[J_PELVIS]), Pi = MatrixInvert(P);
    Vector3 g = Vector3Transform(goal, Pi);
    const float most = 0.996f * (Vector3Length(thigh) + Vector3Length(shin)), far = Vector3Length(g);
    // (nearly straight, it gives a little rather than snapping: a knee that locks jumps)
    const float soft = 0.965f * most, room = most - soft;
    if (far > soft) g = Vector3Scale(g, (most - room * std::exp(-(far - soft) / room)) / far);
    const Vector3 hinge = Vector3Subtract(Vector3Transform(across, Pi), Vector3Transform({0, 0, 0}, Pi));
    auto mirror = [](Vector3 v) { return Vector3{v.x, v.y, -v.z}; };
    TwoBone b = solve_two_bone(mirror(thigh), mirror(shin), mirror(g), mirror(hinge));
    for (float* m : {&b.turn.m2, &b.turn.m6, &b.turn.m8, &b.turn.m9}) *m = -*m;
    W_[hip] = MatrixMultiply(b.turn, P);
    W_[knee] = MatrixMultiply(MatrixMultiply(MatrixRotateX(-b.elbow), MatrixTranslate(thigh.x, thigh.y, thigh.z)), W_[hip]);
    const Vector3 a = Vector3Transform(shin, W_[knee]);
    W_[ankle] = QuaternionToMatrix(foot);
    W_[ankle].m12 = a.x, W_[ankle].m13 = a.y, W_[ankle].m14 = a.z;
}

// His feet on the ground. The pose says where they'd be; one that's down stays down where it is, and is let go when it's lifted, or when
// he has gone too far past it or round on it: then it steps after him. In the frame of his middle, so his going along isn't a jump.
void Character::feet(Pose pose, float dt) {
    const bool keyed = pose == Pose::Kick || pose == Pose::Dodge;
    const bool stands = keyed || pose == Pose::Grapple || pose == Pose::Idle || pose == Pose::Walk || pose == Pose::Run || pose == Pose::Aim || pose == Pose::Reload || pose == Pose::Hurt;
    if (!stands || pitch_ != 0 || root_k_ < 1) {
        for (Foot& f : foot_) f = Foot{};
        return;
    }
    const Matrix R = MatrixMultiply(MatrixRotateY(yaw_), MatrixTranslate(pos_.x, pos_.y, pos_.z)), Ri = MatrixInvert(R);
    const Quaternion about = QuaternionFromMatrix(MatrixRotateY(yaw_)), unabout = QuaternionInvert(about);
    const bool goes = gait_now_.sneak + gait_now_.walk + gait_now_.run > 0.25f;
    constexpr float STEP = 0.20f;                                     // s a step to catch up takes
    // On the ground: this near it and this slow over it. (Running he lands on the ball of his foot, his ankle higher, and quicker.)
    const float low = Lerp(0.030f, 0.058f, gait_now_.run), slow = Lerp(1.8f, 4.6f, std::sqrt(gait_now_.run)), reach = Lerp(0.16f, 0.27f, gait_now_.run);
    for (int side = 0; side < 2; ++side) {
        Foot& f = foot_[side];
        Foot& other = foot_[1 - side];
        const int ankle = side ? J_ANK_R : J_ANK_L, hip = side ? J_HIP_R : J_HIP_L;
        Vector3 goal, across;
        Quaternion turn;
        if (keyed) {
            goal = Vector3Transform(step_to_[side], R);
            turn = QuaternionMultiply(about, QuaternionFromMatrix(MatrixRotateX(step_toe_[side])));
            across = Vector3Normalize(Vector3Add(Vector3Scale({R.m0, R.m1, R.m2}, 0.6f), Vector3Scale({W_[J_PELVIS].m0, W_[J_PELVIS].m1, W_[J_PELVIS].m2}, 0.4f)));
            f.down = false, f.step = STEP;
        } else {
            const Matrix& A = W_[ankle];
            goal = {A.m12, std::max(A.m13, pos_.y + rest_[ankle].y), A.m14}, turn = QuaternionFromMatrix(A), across = {W_[hip].m0, W_[hip].m1, W_[hip].m2};
            const grab::Shape& g = held.shape;
            const bool kicks = pose == Pose::Grapple && side == held.kicks && g.knee > 1e-3f;      // (up in front of him, and out into it)
            if (kicks) {
                const Vector3 knee = Vector3Transform({side ? 0.07f : -0.07f, 0.56f, -0.27f}, R);
                goal = Vector3Lerp(Vector3Lerp(goal, knee, g.knee), held.boot, g.leg);
                turn = QuaternionSlerp(turn, QuaternionMultiply(about, QuaternionFromMatrix(MatrixRotateX(0.35f + 0.75f * g.leg))), g.knee);
            }
            const Vector3 v = dt > 1e-5f ? Vector3Scale(Vector3Subtract(goal, f.was), 1 / dt) : Vector3{};
            const Vector3 toe = Vector3Subtract(Vector3Transform({0, 0, -1}, A), goal);
            const float over = goal.y - pos_.y - rest_[ankle].y, slip = std::hypot(v.x, v.z), yaw = std::atan2(-toe.x, -toe.z);
            f.was = goal, f.step += dt;
            const float away = std::hypot(f.held.x - goal.x, f.held.z - goal.z), round = std::fabs(std::remainder(f.held_yaw - yaw, 2 * PI));
            if (kicks) f.down = false, f.catches_up = true, f.step = STEP;
            else if (f.down) {
                const bool lifted = goes && over > low + 0.018f, left = away > (goes ? reach : 0.11f) || round > 0.45f;
                const bool now = other.down || away > reach + 0.10f || round > 1.1f;         // (one at a time, unless it can't wait)
                if (away > 0.7f) f = Foot{}, f.was = goal;                             // (he's somewhere else altogether)
                else if (lifted || (left && now)) f.down = false, f.step = 0, f.catches_up = !lifted;
            } else if (f.step >= (goes && !f.catches_up ? 0.08f : STEP) && (over < low || f.touches) && (!goes || ((slip < slow || f.touches) && v.y < 0.5f))) {
                const Vector3 at = f.at.started ? Vector3Transform(Vector3Add(f.at.want, f.at.off), R) : goal;      // where it is, not where it would be
                f.down = true, f.held = at, f.held_yaw = yaw;
                if (dt > 1e-5f) {                                      // (the ground stops it, but for a little give)
                    const Vector3 now = Vector3Transform(at, Ri), before = Vector3Transform(at, root_was_);
                    f.at.land(before, Vector3Scale(Vector3Subtract(now, before), 1 / dt), 0.25f);
                }
            }
            if (f.down) {
                turn = QuaternionMultiply(QuaternionFromAxisAngle({0, 1, 0}, std::remainder(f.held_yaw - yaw, 2 * PI)), turn);
                goal.x = f.held.x, goal.z = f.held.z;
            } else if (f.catches_up && f.step < STEP) {
                goal.y += 0.055f * std::sin(PI * f.step / STEP);
            }
        }
        Vector3 to = Vector3Transform(f.at.step(Vector3Transform(goal, Ri), dt, keyed ? 0.030f : f.down ? 0.020f : 0.055f, 0.022f), R);
        const Quaternion q = QuaternionMultiply(about, f.turn.step(QuaternionMultiply(unabout, turn), dt, keyed ? 0.030f : 0.050f, 0.08f));
        to.y = std::max(to.y, pos_.y + rest_[ankle].y - 0.002f);
        f.touches = !f.down && to.y < pos_.y + rest_[ankle].y + 0.002f;
        leg_to(side, to, q, across);
    }
    root_was_ = Ri;
}

// The upper half of him: dw/stride.hpp, handed how he's moving, and its answer laid out over the joints.
void Character::live(Pose pose, float speed, float dt, Vector3* T) {
    const bool moves = pose == Pose::Idle || pose == Pose::Walk || pose == Pose::Run, up = pose == Pose::Aim || pose == Pose::Reload;
    const float k = smoothing(9.0f, dt);
    alive_ += ((moves || up ? 1.0f : 0.0f) - alive_) * k;
    up_w_ += ((up ? 1.0f : 0.0f) - up_w_) * k;
    const stride::Gait to = stride::Gait::at(up ? std::hypot(stepping.x, stepping.y) : moves ? speed : 0.0f, SNEAK_SPEED, WALK_SPEED, RUN_SPEED);
    gait_now_ = {gait_now_.sneak + (to.sneak - gait_now_.sneak) * k, gait_now_.walk + (to.walk - gait_now_.walk) * k, gait_now_.run + (to.run - gait_now_.run) * k};
    spent_ = std::clamp(spent_ + dt * (gait_now_.run > 0.5f ? 1.0f / 7 : -1.0f / 9), 0.0f, 1.0f);
    air_ += dt * (0.24f + 0.42f * spent_);
    air_ -= std::floor(air_);
    const float air = has_face_ ? face.breath() : air_;
    const stride::Upper a = stride::upper(loco_, gait_now_, air, spent_, up_w_);
    auto add = [&](int j, Vector3 v) { T[j] = Vector3Add(T[j], Vector3Scale(v, alive_)); };
    add(J_SPINE, a.spine), add(J_CHEST, a.chest), add(J_NECK, a.neck), add(J_HEAD, a.head);
    seat_[0] = Vector3Scale(a.lift_l, alive_), seat_[1] = Vector3Scale(a.lift_r, alive_);
    if (weapon_ < 0 && moves) {
        const mocap::Arms a = mocap::arms(pace_, loco_, still_w_, idle_);
        const float in = (stride::breath(air) - 0.4f) * (0.35f + 0.65f * spent_);
        T[J_SHO_L] = Vector3Add(a.sho[0], {0, 0, 0.02f * in}), T[J_SHO_R] = Vector3Add(a.sho[1], {0, 0, -0.02f * in});
        T[J_ELB_L] = {a.elb[0], 0, 0}, T[J_ELB_R] = {a.elb[1], 0, 0};
        // What hangs on the end comes a moment later: the hand trails the forearm. Setting off, stopping, turning, both arms are left behind
        // and come after him (the same drag a gun has). The backs of his hands face out and a little ahead, as hands hang.
        const mocap::Arms was = mocap::arms(pace_, loco_ - 0.07f, still_w_, idle_ - 0.01f);
        for (int s = 0; s < 2; ++s) {
            const float side = s ? 1.0f : -1.0f, trails = (was.sho[s].x + was.elb[s]) - (a.sho[s].x + a.elb[s]);
            Vector3& sho = T[s ? J_SHO_R : J_SHO_L];
            sho = Vector3Add(sho, {-7.0f * drag_.at.z, 0, 5.0f * drag_.at.x});
            T[s ? J_ELB_R : J_ELB_L].x = std::max(0.05f, T[s ? J_ELB_R : J_ELB_L].x - 5.0f * drag_.at.z);
            T[s ? J_WRI_R : J_WRI_L] = {std::clamp(0.55f * trails, -0.30f, 0.30f), side * 0.22f, 0};
        }
    }
    // How he's being thrown about: from where he was and where he is. (Moved from one place to another at once, he wasn't thrown.)
    if (dt > 1e-4f) {
        const Vector3 v = Vector3Scale(Vector3Subtract(pos_, was_at_), 1 / dt);
        const float turn = std::remainder(yaw_ - was_yaw_, 2 * PI) / dt;
        Vector3 push{};
        if (Vector3Length(v) < 9 && std::fabs(turn) < 25) {
            const Vector3 w = Vector3Scale(Vector3Subtract(v, was_v_), 1 / dt);
            const float c = std::cos(yaw_), s = std::sin(yaw_);
            push = {w.x * c - w.z * s - 0.22f * (turn - was_turn_) / dt, 0, w.x * s + w.z * c};
            was_v_ = v, was_turn_ = turn;
        } else {
            was_v_ = {}, was_turn_ = 0;
        }
        was_at_ = pos_, was_yaw_ = yaw_;
        drag_.step(dt, push);
    }
    const float held = alive_ * (1 - 0.6f * up_w_);
    gun_shift_ = Vector3Add(Vector3Scale(a.gun_shift, alive_), Vector3Scale(drag_.at, held));
    gun_turn_ = Vector3Add(Vector3Scale(a.gun_turn, alive_), {2.0f * drag_.at.z * held, -2.6f * drag_.at.x * held, 1.4f * drag_.at.x * held});
}

// One gun away, the other out: the hand to the one's place, across to the other's, and back to the pose.
void Character::stow() {
    if (change_ >= 1) return;
    auto place = [&](int gun) {        // where the wrist goes, and how the hand lies there
        if (gun == 1) return MatrixMultiply(MatrixMultiply(MatrixRotateX(3.55f), MatrixTranslate(0.150f, 0.250f, 0.085f)), W_[J_CHEST]);
        // The pistol goes in muzzle down, back and away from him: at no time at his own leg.
        Matrix hand = MatrixMultiply(MatrixInvert(pistol_hold()), MatrixMultiply(MatrixMultiply(MatrixRotateX(PI / 2), MatrixRotateX(-1.95f)), MatrixRotateZ(0.30f)));
        hand.m12 = 0.235f, hand.m13 = 0.125f, hand.m14 = 0.130f;
        return MatrixMultiply(hand, W_[J_PELVIS]);
    };
    auto ease = [](float x) { x = std::clamp(x, 0.0f, 1.0f); return x * x * (3 - 2 * x); };
    const int old = change_ < 0.5f ? weapon_ : was_weapon_, now = next_weapon_;
    const Matrix a = place(old < 0 ? now : old), b = place(now < 0 ? old : now);
    const float over = ease((change_ - 0.36f) / 0.28f), w = std::min(ease(change_ / 0.42f), ease((1 - change_) / 0.42f));
    // (from the one to the other round the outside of him, not through his shoulder)
    const Vector3 round = Vector3Subtract(Vector3Transform(Vector3Add(Vector3Scale({0.16f, 0, -0.24f}, 4 * over * (1 - over) * std::min(1.0f, Vector3Distance(origin(a), origin(b)) / 0.3f)),
                                                                         Vector3Scale(now == 1 || old == 1 ? Vector3{0.10f, 0.06f, -0.30f} : Vector3{0.11f, 0.02f, -0.02f}, 3.2f * (1 - w))), W_[J_CHEST]), joint(J_CHEST));
    ik_wrist_[1] = arm_to(true, blend_frames(a, b, Vector3Add(Vector3Lerp(origin(a), origin(b), over), round), over), w, false, &stow_swivel_);
    ik_[1] = true;
}

// The gun he carries goes along with his stride: moved and turned about its grip in his chest's frame, his right arm following.
void Character::ride() {
    if (weapon_ < 0 || grip_view >= 0) return;
    const Matrix G = gun_frame(), C = W_[J_CHEST];
    const Vector3 grip = Vector3Transform(Vector3Transform(weapon_ == 1 ? cast::r870_at(-60, -45) : cast::m92fs_at(20, -75), G), MatrixInvert(C)), to = Vector3Add(grip, Vector3Add(gun_shift_, Vector3Add(lift_gun_, {0, 0, weapon_ == 1 ? -0.030f * (1 - up_w_) : 0.0f})));      // (a long gun clear of his coat)
    const Matrix turn = MatrixMultiply(MatrixMultiply(MatrixRotateZ(gun_turn_.z), MatrixRotateX(gun_turn_.x)), MatrixRotateY(gun_turn_.y));
    const Matrix L = MatrixMultiply(MatrixMultiply(MatrixTranslate(-grip.x, -grip.y, -grip.z), turn), MatrixTranslate(to.x, to.y, to.z));
    Matrix now = MatrixMultiply(MatrixMultiply(MatrixMultiply(G, MatrixInvert(C)), L), C);
    if (weapon_ == 0 && raise_gun_ > 1e-3f) {       // up in front of his chest, level, wherever his chest leans: over the leg, not at it
        const Vector3 mid = cast::m92fs_at(20, -75), from = Vector3Transform(mid, now), up = Vector3Transform(Vector3Add({0.000f, -0.050f, -0.415f}, lift_gun_), C);
        Matrix a = now, level = MatrixMultiply(MatrixMultiply(MatrixRotateX(PI / 2), MatrixRotateX(0.05f)), MatrixRotateY(yaw_));
        a.m12 = a.m13 = a.m14 = 0;
        const Matrix r = blend_frames(a, level, {}, raise_gun_);
        const Vector3 at = Vector3Subtract(Vector3Lerp(from, up, raise_gun_), Vector3Transform(mid, r));
        now = r, now.m12 = at.x, now.m13 = at.y, now.m14 = at.z;
    }
    if (weapon_ == 1 && bar_ > 1e-3f) {             // the long gun across him, between him and it
        const Vector3 mid = cast::r870_at(110, -35), from = Vector3Transform(mid, now), at = Vector3Transform({0.02f, 0.03f, -0.36f}, C);
        Matrix a = now, across = MatrixMultiply(MatrixMultiply(MatrixMultiply(MatrixRotateX(PI / 2), MatrixRotateX(0.22f)), MatrixRotateY(PI / 2)), MatrixRotateY(yaw_));
        a.m12 = a.m13 = a.m14 = 0;
        const Matrix r = blend_frames(a, across, {}, bar_);
        const Vector3 to2 = Vector3Subtract(Vector3Lerp(from, at, bar_), Vector3Transform(mid, r));
        now = r, now.m12 = to2.x, now.m13 = to2.y, now.m14 = to2.z;
    }
    press_ = weapon_ == 0 ? 0.045f : 0.0f;       // (his sleeves press into his coat: it's soft, and his elbows belong at his ribs)
    ik_wrist_[1] = arm_to(true, MatrixMultiply(MatrixInvert(weapon_ == 1 ? shotgun_hold() : pistol_hold()), now), 1, false);
    ik_[1] = true;
}

void Character::animate(Pose pose, float speed, float dt, float aim_pitch) {
    t_ += dt;
    dt_ = dt;
    if (change_ < 1) {
        const bool before = change_ < 0.5f;
        change_ = std::min(1.0f, change_ + dt / change_secs_);
        if (before && change_ >= 0.5f) was_weapon_ = weapon_, weapon_ = next_weapon_;
    }
    Vector3 T[J_COUNT]{};
    float bob = 0;
    pose_t_ = pose == pose_was_ ? pose_t_ + dt : dt;
    pose_was_ = pose;
    targets(pose, speed, dt, aim_pitch, T, bob);
    const bool sharp = pose == Pose::Windup || pose == Pose::Strike || pose == Pose::Hurt || pose == Pose::Stagger ||
                       pose == Pose::CrawlStrike || pose == Pose::Kick || pose == Pose::Dodge;
    const float k = smoothing(sharp ? 16.0f : 9.0f, dt);
    if (kind == Kind::Survivor) {
        live(pose, speed, dt, T);
        // He follows what's asked exactly, and what jumps runs on from how he was moving (dw/flow.hpp).
        const float half = pose == Pose::Hurt ? 0.035f : pose == Pose::Dodge || pose == Pose::Kick ? 0.045f : pose == Pose::Aim ? 0.070f : 0.090f;
        for (int j = 0; j < J_COUNT; ++j) {
            const bool hinge = j == J_ELB_L || j == J_ELB_R || j == J_KNE_L || j == J_KNE_R;
            if (hinge) { ang_[j] = folds_[j].step(T[j], dt, half, 0.06f); continue; }
            const Quaternion q = turns_[j].step(QuaternionFromMatrix(turned(T[j])), dt, j >= J_THUMB1_L && (steps_ || change_ < 1) ? 0.025f : half);
            const Matrix m = QuaternionToMatrix(q);
            ang_[j] = angles_near({std::asin(std::clamp(-m.m9, -1.0f, 1.0f)), std::atan2(m.m8, m.m10), std::atan2(m.m1, m.m5)}, T[j]);
        }
        const Vector3 at = hips_at_.step({sway_t_.x, bob, sway_t_.y}, dt, half, 0.012f);
        bob_ = at.y, sway_ = {at.x, at.z};
    } else {
        // The dead run on from one movement into the next as he does (dw/flow.hpp), heavier: what's further from the middle comes later.
        const float half = pose == Pose::Stagger || pose == Pose::Strike || pose == Pose::CrawlStrike ? 0.045f : pose == Pose::Grapple ? 0.055f : 0.11f;
        for (int j = 0; j < J_COUNT; ++j) {
            const bool hinge = j == J_ELB_L || j == J_ELB_R || j == J_KNE_L || j == J_KNE_R;
            const float late = half * (j == J_HEAD || j == J_WRI_L || j == J_WRI_R ? 1.5f : j == J_NECK || j == J_ELB_L || j == J_ELB_R ? 1.25f : 1.0f);
            if (hinge) { ang_[j] = folds_[j].step(T[j], dt, late, 0.06f); continue; }
            const Matrix m = QuaternionToMatrix(turns_[j].step(QuaternionFromMatrix(turned(T[j])), dt, late));
            ang_[j] = angles_near({std::asin(std::clamp(-m.m9, -1.0f, 1.0f)), std::atan2(m.m8, m.m10), std::atan2(m.m1, m.m5)}, T[j]);
        }
        const Vector3 at = hips_at_.step({sway_t_.x, bob, sway_t_.y}, dt, half, 0.012f);
        bob_ = at.y, sway_ = {at.x, at.z};
    }
    // Trigger discipline (ready.hpp): the gun comes up as the arms ease to the aim, and only once
    // it's nearly there does the trigger finger leave the frame for the trigger; it comes off first
    // when he lowers it, and stays off through a reload, a dodge, a kick.
    if (kind == Kind::Survivor && grip_view < 0 && weapon_ >= 0) {
        const bool aiming = pose == Pose::Aim;
        raise_ = ready::raise(raise_, aiming, k);
        trigger_ = ready::finger(trigger_, aiming, raise_, dt);
        const Grip& off = weapon_ == 1 ? grips::SHOTGUN_RIGHT_INDEXED : grips::PISTOL_RIGHT_INDEXED;
        const Grip& on = weapon_ == 1 ? grips::SHOTGUN_RIGHT : grips::PISTOL_RIGHT;
        const float b = ready::blend(trigger_);
        for (int j = 0; j < 3; ++j) {   // (the forefinger's three joints; the rest of the hand doesn't move on the gun)
            const int f = F_INDEX * 3 + j;
            ang_[J_THUMB1_R + f] = slerp_angles(off.fingers[f], on.fingers[f], b);
        }
    }
    if (want_support_) support_ = want_support_;   // (letting go, the hand eases off the grip it had)
    support_w_ = Lerp(support_w_, want_support_ ? 1.0f : 0.0f, change_ < 1 ? smoothing(want_support_ ? 13.0f : 22.0f, dt) : k);
    const bool out = reloading.on && reloading.kind == reload::Kind::Magazine && reloading.t >= reload::DRIVE_OUT;   // (targets(): pushed back out)
    close_w_ = Lerp(close_w_, pose == Pose::Reload && weapon_ == 0 && kind == Kind::Survivor && !out ? 1.0f : 0.0f, k);

    // Twitches: the Drowned's nerves still fire. A joint snaps, then drifts back.
    const float decay = std::exp(-dt * 6.0f);
    for (auto& tw : twitch_) tw = Vector3Scale(tw, decay);
    if (kind == Kind::Drowned && pose != Pose::Dead) {
        twitch_in_ -= dt;
        if (twitch_in_ <= 0) {
            twitch_in_ = 1.2f + frand(rng_) * 3.0f;
            const float sgn = frand(rng_) < 0.5f ? -1.0f : 1.0f, r = frand(rng_);
            if (r < 0.55f) twitch_[J_HEAD] = Vector3Add(twitch_[J_HEAD], {0.25f * (frand(rng_) - 0.3f), 0.3f * sgn, 0.55f * sgn});
            else if (r < 0.8f) twitch_[J_NECK] = Vector3Add(twitch_[J_NECK], {-0.3f, 0.0f, 0.3f * sgn});
            else twitch_[sgn < 0 ? J_SHO_L : J_SHO_R] = Vector3Add(twitch_[sgn < 0 ? J_SHO_L : J_SHO_R], {0.5f, 0, 0.3f * sgn});
            twitch_[J_JAW].x -= 0.25f * frand(rng_);
        }
    }

    // Root: stand, lie on the back (knocked down / dead) or go prone (crawling).
    const bool prone_pose = pose == Pose::Crawl || pose == Pose::CrawlWindup || pose == Pose::CrawlStrike;
    int mode = prone_pose ? PRONE : (pose == Pose::Floored || pose == Pose::Dead) ? BACK : STAND;
    if (pose == Pose::Dead && root_mode_ == PRONE) mode = PRONE;   // a crawler dies face-down
    if (pose == Pose::Dead && sit) mode = SIT;                       // (slumped against a wall where it died)
    if (mode != root_mode_) {
        root_mode_ = mode;
        from_pitch_ = pitch_; from_pivot_ = pivot_; from_lift_ = lift_;
        root_k_ = 0;
    }
    float tp = 0, tv = 0, tl = 0;
    if (mode == BACK) { tp = kPi / 2; tv = 0; tl = thickness_; }
    if (mode == SIT) { tp = 0.25f; tv = pelvis_h_; tl = -(pelvis_h_ - 0.12f); }   // sat on the ground, leaning back on the wall
    if (mode == PRONE) {   // (crawling, the chest held up off the floor; dead, flat on it)
        const bool flat = pose == Pose::Dead;
        tp = -kPi / 2 + (flat ? 0.02f : 0.12f); tv = pelvis_h_; tl = -(pelvis_h_ - thickness_ - (flat ? 0.0f : 0.04f));
    }
    root_k_ = std::min(1.0f, root_k_ + dt * (mode == STAND ? 1.25f : 2.1f));
    const float e = mode == STAND ? root_k_ * root_k_ * (3 - 2 * root_k_) : std::pow(root_k_, 2.2f);   // falls accelerate
    pitch_ = Lerp(from_pitch_, tp, e);
    pivot_ = Lerp(from_pivot_, tv, e);
    lift_ = Lerp(from_lift_, tl, e);

    fk();
    if (kind == Kind::Survivor || pose == Pose::Grapple) feet(pose, dt);
    hands(dt);
    for (int j = 0; j < J_COUNT; ++j)   // skinning: rest-pose vertex -> joint space -> where the joint is now
        bones_[j] = MatrixMultiply(MatrixTranslate(-rest_[j].x, -rest_[j].y, -rest_[j].z), W_[j]);
    // A forearm turns the hand by twisting along its length (the radius rolling round the ulna);
    // this rig has no joint for it, so the wrist does the turning. The forearm's skin takes half the
    // wrist's twist about its bone, so the skin wrings by half at the wrist and half at the elbow
    // instead of all of it at the wrist (a shotgun's grip turns the palm a long way).
    for (int side = 0; side < 2; ++side) {
        const int elbow = side ? J_ELB_R : J_ELB_L, wrist = side ? J_WRI_R : J_WRI_L;
        const float twist = ik_[side] ? ik_wrist_[side].y : ang_[wrist].y + twitch_[wrist].y;
        if (std::fabs(twist) < 1e-3f) continue;
        bones_[elbow] = MatrixMultiply(MatrixMultiply(MatrixTranslate(-rest_[elbow].x, -rest_[elbow].y, -rest_[elbow].z),
                                                      MatrixRotate(Vector3Normalize(off_[wrist]), 0.5f * twist)),
                                       W_[elbow]);
    }
    for (auto& s : skinned_) std::memcpy(s.mesh.boneMatrices, bones_, sizeof(bones_));
    const Vector3 right{std::cos(yaw_), 0, -std::sin(yaw_)};
    for (auto& d : dyn_) {
        std::vector<Vector3> pts;
        pts.reserve(d.pts.size());
        for (const auto& p : d.pts) pts.push_back(Vector3Transform(p.off, W_[p.joint]));
        d.sweep.build(pts, right);
        refresh(d.mesh, d.sweep.data);
    }
    step_dangles(dt);
    step_strands(dt);
    step_drips(dt);
}

void Character::add_drip_source(int joint, Vector3 off, bool blood, int region) {
    if (drip_mesh_.vertexCount == 0) {   // one small drop of each, shared by every drip this character sheds
        MeshData d;
        MeshBuilder(d).material(MAT_WATER).color(Color{120, 128, 130, 255}).ellipsoid({}, {0.003f, 0.0045f, 0.003f}, 8, 6);
        drip_mesh_ = upload(d);
        d = {};
        MeshBuilder(d).material(MAT_WATER).color(Color{96, 10, 10, 255}).ellipsoid({}, {0.0032f, 0.0048f, 0.0032f}, 8, 6);
        blood_drip_mesh_ = upload(d);
    }
    if (drip_src_.size() < 40) drip_src_.push_back({joint, off, 0.3f + 1.5f * frand(rng_), blood, region});
}

void Character::step_drips(float dt) {
    if (drip_src_.empty()) return;
    const float h = std::clamp(dt, 0.0f, 0.05f);
    for (auto& d : drips_) {
        d.v.y -= 9.8f * h;
        d.p = Vector3Add(d.p, Vector3Scale(d.v, h));
    }
    drips_.erase(std::remove_if(drips_.begin(), drips_.end(), [](const Drip& d) { return d.p.y < 0.003f; }), drips_.end());
    for (auto& src : drip_src_) {
        if ((src.next -= dt) > 0 || severed(src.region)) continue;
        src.next = (src.blood ? 0.2f : 0.35f) + 1.6f * frand(rng_);   // a drop gathers, falls; the next one takes a while
        Vector3 at;
        if (src.joint >= 0) {
            at = Vector3Transform(src.off, W_[src.joint]);
        } else {
            const Strands& st = strands_.front();
            const size_t k = size_t(src.off.x);
            if (!st.live || (k + 1) * size_t(st.n) > st.p.size()) continue;
            at = st.p[(k + 1) * size_t(st.n) - 1];
        }
        if (drips_.size() < 64) drips_.push_back({at, {0, -0.25f, 0}, src.blood});
    }
}

void Character::step_dangles(float dt) {
    const float h = std::clamp(dt, 1e-4f, 1.0f / 20.0f);
    const Vector3 grav{0, -9.8f * h * h, 0};
    const float beats = h * 60, pace = strand::pace(h, dangle_h_);      // (the same at any frame rate, as the locs)
    dangle_h_ = h;
    struct Seg { Vector3 a, b; float r; };
    std::vector<Seg> caps;
    caps.reserve(colliders_.size());
    for (const auto& c : colliders_)
        caps.push_back({Vector3Transform(c.oa, W_[c.a]), Vector3Transform(c.ob, W_[c.b]), c.r});
    for (auto& d : dangles_) {
        const Matrix& W = W_[d.joint];
        const bool pinned = d.pin_joint >= 0;
        if (!d.live) {   // first frame: lay the strand out along its rest direction (or straight to its pin)
            Vector3 a = Vector3Transform(d.anchor, W);
            Vector3 b = pinned ? Vector3Transform(d.pin, W_[d.pin_joint]) : Vector3Transform(Vector3Add(d.anchor, Vector3Scale(d.rest, d.seg * (d.n - 1))), W);
            if (pinned) d.seg = Vector3Distance(a, b) * 1.12f / float(d.n - 1);   // a little slack: it sags
            for (int i = 0; i < d.n; ++i) d.p[i] = d.prev[i] = Vector3Lerp(a, b, float(i) / float(d.n - 1));
            d.live = true;
        }
        d.p[0] = d.prev[0] = Vector3Transform(d.anchor, W);
        const int last = pinned ? d.n - 1 : d.n;
        for (int i = 1; i < last; ++i) {
            Vector3 v = Vector3Scale(Vector3Subtract(d.p[i], d.prev[i]), std::pow(d.drag, beats) * pace);
            d.prev[i] = d.p[i];
            d.p[i] = Vector3Add(d.p[i], Vector3Add(v, grav));
            if (d.stiff > 0) {   // some strands hold a shape (hair plastered down, a stiff tongue)
                Vector3 rest = Vector3Transform(Vector3Add(d.anchor, Vector3Scale(d.rest, d.seg * i)), W);
                d.p[i] = Vector3Lerp(d.p[i], rest, 1 - std::pow(1 - std::min(d.stiff, 0.999f), beats));
            }
        }
        if (pinned) d.p[d.n - 1] = d.prev[d.n - 1] = Vector3Transform(d.pin, W_[d.pin_joint]);
        for (int it = 0; it < 4; ++it) {
            for (int i = 0; i + 1 < d.n; ++i) {
                Vector3 dd = Vector3Subtract(d.p[i + 1], d.p[i]);
                float L = Vector3Length(dd);
                if (L < 1e-6f) continue;
                Vector3 corr = Vector3Scale(dd, (L - d.seg) / L);
                const bool fa = i == 0, fb = pinned && i + 1 == d.n - 1;
                if (fa && fb) continue;
                if (fa) d.p[i + 1] = Vector3Subtract(d.p[i + 1], corr);
                else if (fb) d.p[i] = Vector3Add(d.p[i], corr);
                else {
                    d.p[i] = Vector3Add(d.p[i], Vector3Scale(corr, 0.5f));
                    d.p[i + 1] = Vector3Subtract(d.p[i + 1], Vector3Scale(corr, 0.5f));
                }
            }
            for (int i = 1; i < last; ++i)
                for (const auto& c : caps) {
                    Vector3 q = closest_on_segment(d.p[i], c.a, c.b), off = Vector3Subtract(d.p[i], q);
                    float l = Vector3Length(off);
                    if (l < c.r && l > 1e-6f) d.p[i] = Vector3Add(q, Vector3Scale(off, c.r / l));
                }
            for (int i = 1; i < last; ++i) d.p[i].y = std::max(d.p[i].y, 0.004f);   // the floor
        }
        d.sweep.build(d.p, {W.m0, W.m1, W.m2});
        refresh(d.mesh, d.sweep.data);
    }
}

void Character::targets(Pose pose, float speed, float dt, float ap, Vector3* T, float& bob) {
    const bool drowned = kind == Kind::Drowned;
    for (float s : {-1.0f, 1.0f}) {   // relaxed baseline
        T[s < 0 ? J_SHO_L : J_SHO_R] = {0.05f, 0, -0.1f * s};
        T[s < 0 ? J_ELB_L : J_ELB_R] = {0.2f, 0, 0};
        T[s < 0 ? J_HIP_L : J_HIP_R] = {0.03f, 0, 0.02f * s};
        T[s < 0 ? J_KNE_L : J_KNE_R] = {-0.07f, 0, 0};
    }
    for (bool right : {false, true}) {   // hands: fingers loosely curled toward the palm (palms face the body)
        for (int f = F_INDEX; f <= F_LITTLE; ++f) {
            const float more = 0.05f * float(f - F_INDEX);   // the little finger curls furthest
            curl(T, right, f, (drowned ? 0.5f : 0.25f) + more, (drowned ? 0.8f : 0.35f) + more, drowned ? 0.45f : 0.2f);
        }
        curl(T, right, F_THUMB, 0, 0.15f, 0.1f);
    }
    if (!drowned && weapon_ >= 0) {   // the right hand round whichever gun is in it (--fitgrips)
        const Grip& g = weapon_ == 1 ? grips::SHOTGUN_RIGHT : grips::PISTOL_RIGHT;
        for (int k = 0; k < 15; ++k) T[J_THUMB1_R + k] = g.fingers[k];
    }
    T[J_SPINE] = {-0.02f + std::sin(t_ * 1.6f) * 0.012f, 0, 0};
    T[J_CHEST] = {std::sin(t_ * 1.6f + 0.5f) * 0.01f, 0, 0};
    T[J_NECK] = {-0.05f, 0, 0};
    T[J_PELVIS] = {0, 0, std::sin(t_ * 0.5f) * 0.02f};
    if (drowned) {
        // Wrong even at rest: hunched, the neck juts forward then bends the face up at you, the head
        // hangs off to one side and the dislocated jaw hangs open, working slowly as if gasping.
        const float gasp = std::sin(t_ * 1.15f), sway = std::sin(t_ * 0.7f);
        T[J_SPINE] = {-0.3f + gasp * 0.015f, 0.04f, 0.08f};
        T[J_CHEST] = {-0.1f - gasp * 0.03f, 0.05f, 0};
        T[J_NECK] = {0.02f, 0, 0.14f};
        T[J_HEAD] = {0.3f - 0.95f * bow_ + sway * 0.05f, 0.12f, (0.42f + sway * 0.08f) * (1.0f - 0.6f * bow_)};
        T[J_JAW] = {-0.95f + gasp * 0.12f, 0.2f, 0.09f};   // crooked: it hangs off to one side
        T[J_SHO_R] = {0.3f, 0, -0.06f};
        T[J_ELB_R] = {0.3f, 0, 0};
        T[J_SHO_L] = {0.12f, 0, 0.12f};
        T[J_ELB_L] = {0.4f, 0, 0};
        T[J_HIP_L] = {0.1f, 0, -0.03f};
        T[J_KNE_L] = {-0.16f, 0, 0};
        T[J_HIP_R] = {-0.04f, 0, 0.04f};
    }
    // The pistol's magazine in: the gun pushed back out to the aim, the support hand joining it on
    // the way (its wrist sits easy there, not bent round a gun held in at the chest).
    const bool driving_out = !drowned && weapon_ == 0 && pose == Pose::Reload && reloading.on && reloading.kind == reload::Kind::Magazine &&
                             reloading.t >= reload::DRIVE_OUT;
    // Standing, sneaking, walking, running: his legs, hips and spine as a real person's at his speed
    // (motion capture, mocap.hpp); the stride's phase moves on as far as his feet carry him, so they
    // plant. His arms are the game's own (below), and what the stride does to them is dw/stride.hpp's.
    mocap_feet_ = false;
    sway_t_ = {};
    lift_gun_ = Vector3Scale(lift_gun_, 1 - smoothing(9.0f, dt)), raise_gun_ -= raise_gun_ * smoothing(9.0f, dt), flare_ -= flare_ * smoothing(9.0f, dt);
    if (!drowned && (pose == Pose::Idle || pose == Pose::Walk || pose == Pose::Run)) {
        const float scale = pelvis_h_ / mocap::WALK.hip_height;
        const mocap::Pace p = pace_ = mocap::pace(speed, scale, SNEAK_SPEED, WALK_SPEED, RUN_SPEED), hurt = mocap::pace(mocap::LIMP, speed, scale);
        const float lame = std::clamp(limp, 0.0f, 1.0f);         // (hurt, his steps turn into a real limp's: the right leg spared)
        loco_ += dt * speed / std::max(Lerp(p.stride, hurt.stride, lame), 0.2f);
        loco_ -= std::floor(loco_);
        idle_ += dt / mocap::IDLE.time;
        idle_ -= std::floor(idle_);
        // Setting off, the stride begins where the feet are together, the nearer time; stopping, he finishes the step he's in.
        const float still = 1.0f - std::clamp((speed - 0.05f) / 0.45f, 0.0f, 1.0f);
        if (still < 0.5f && still_w_ > 0.96f) loco_ = loco_ > 0.2f && loco_ <= 0.7f ? TOGETHER : TOGETHER + 0.5f;
        if (still > 0.5f && still_w_ < 0.96f) {
            const float to_go = std::fmod(TOGETHER + 1.0f - loco_, 0.5f);
            if (to_go < 0.49f) loco_ += std::min(to_go, dt * 1.35f);
        }
        still_w_ += (still - still_w_) * smoothing(still > still_w_ ? 7.5f : 20.0f, dt);
        mocap::Frame f = mocap::at(p, loco_, still_w_, idle_);
        if (lame > 0.01f) f = mocap::mix(f, mocap::at(hurt, loco_, still_w_, idle_), lame);
        static constexpr int JM[mocap::NJ] = {J_PELVIS, J_SPINE, J_CHEST, J_NECK, J_HEAD, J_HIP_L, J_KNE_L, J_ANK_L, J_HIP_R, J_KNE_R, J_ANK_R};
        for (int k = 0; k < mocap::NJ; ++k) T[JM[k]] = f.ang[k];
        bob = f.off.y * scale - pelvis_h_;
        sway_t_ = {f.off.x * scale, f.off.z * scale};
        phase_ = loco_ * 2 * kPi;   // (the limp keys off his step)
        mocap_feet_ = true;
    }
    switch (driving_out ? Pose::Aim : pose) {
        case Pose::Walk:
        case Pose::Run: {
            if (mocap_feet_) break;   // (his: the motion capture, above; this is the Drowned's)
            const bool run = pose == Pose::Run;
            // Sneaking (his walk at a sneak's pace, about 0.8 m/s): shorter steps placed carefully,
            // knees bent, a little hunched, arms drawn in, the head kept up. Eased in by the speed.
            const float sn = !drowned && !run ? std::clamp((1.15f - speed) / 0.3f, 0.0f, 1.0f) : 0.0f;
            phase_ += dt * std::max(speed, 0.4f) / (run ? 1.9f : 1.3f - 0.4f * sn) * 2 * kPi;
            float s = std::sin(phase_), c = std::cos(phase_), amp = run ? 0.62f : 0.42f - 0.12f * sn;
            const float knee = run ? 1.3f : 0.8f - 0.1f * sn, swing = amp * 0.7f * (1.0f - 0.5f * sn);
            T[J_HIP_L] = {s * amp + 0.12f * sn, 0, -0.02f};
            T[J_HIP_R] = {-s * amp + 0.12f * sn, 0, 0.02f};
            T[J_KNE_L] = {-0.1f - 0.25f * sn - std::max(0.0f, c) * knee, 0, 0};   // flex on the swing-through
            T[J_KNE_R] = {-0.1f - 0.25f * sn - std::max(0.0f, -c) * knee, 0, 0};
            T[J_SHO_L] = {-s * swing, 0, 0.12f};
            T[J_SHO_R] = {s * swing, 0, -0.12f};
            T[J_ELB_L] = {(run ? 1.3f : 0.3f + 0.4f * sn) + std::max(0.0f, -s) * 0.3f, 0, 0};
            T[J_ELB_R] = {(run ? 1.3f : 0.3f + 0.4f * sn) + std::max(0.0f, s) * 0.3f, 0, 0};
            T[J_SPINE] = {run ? -0.22f : -0.05f - 0.15f * sn, s * 0.1f, 0};
            T[J_CHEST] = {0, -s * 0.06f, 0};
            T[J_PELVIS] = {0, -s * 0.08f, 0};
            T[J_NECK].x += 0.1f * sn;
            bob = -std::fabs(s) * (run ? 0.045f : 0.022f - 0.01f * sn) - 0.013f * sn;
            break;
        }
        case Pose::Shamble: {   // the reach: both arms up at you, one leg dragging, the head rolling
            phase_ += dt * std::max(speed, 0.3f) / 0.95f * 2 * kPi;
            float s = std::sin(phase_), c = std::cos(phase_);
            T[J_HIP_L] = {s * 0.26f, 0, -0.03f};
            T[J_KNE_L] = {-0.1f - std::max(0.0f, c) * 0.55f, 0, 0};
            T[J_HIP_R] = {-s * 0.3f, 0, 0.05f};
            T[J_KNE_R] = {-0.12f - std::max(0.0f, -c) * 0.25f, 0, 0};   // the stiff, dragged leg
            T[J_SHO_R] = {1.3f + std::sin(t_ * 1.3f) * 0.12f, 0, -0.12f};
            T[J_ELB_R] = {0.3f, 0, 0};
            T[J_SHO_L] = {1.05f + s * 0.15f, 0, 0.16f};
            T[J_ELB_L] = {0.45f, 0, 0};
            T[J_SPINE] = {-0.34f + s * 0.05f, s * 0.12f, 0.1f};
            T[J_CHEST] = {-0.08f, -s * 0.08f, 0};
            T[J_HEAD] = {0.34f + c * 0.06f, 0.1f - s * 0.1f, 0.38f + s * 0.1f};
            T[J_PELVIS] = {0, 0, s * 0.06f};   // lurching from hip to hip
            bob = -std::fabs(s) * 0.035f;
            {   // its legs, hips and spine: a real person's dragging, staggering or lurching walk (mocap.hpp);
                // the reaching arms, the lolling head and the jaw stay as above
                static const mocap::Clip* const GAITS[3] = {&mocap::DRAG, &mocap::DRUNK, &mocap::LURCH};
                const mocap::Clip& g = *GAITS[((gait_ % 3) + 3) % 3];
                const float scale = pelvis_h_ / g.hip_height;
                const mocap::Pace p = mocap::pace(g, speed, scale);
                loco_ += dt * std::max(speed, 0.1f) / std::max(p.stride, 0.2f);
                loco_ -= std::floor(loco_);
                const mocap::Frame f = mocap::at(p, loco_, 0, 0);
                for (int j : {J_PELVIS, J_SPINE, J_CHEST}) T[j] = f.ang[j == J_PELVIS ? mocap::PELVIS : j == J_SPINE ? mocap::SPINE : mocap::CHEST];
                T[J_HIP_L] = f.ang[mocap::HIP_L];
                T[J_KNE_L] = f.ang[mocap::KNE_L];
                T[J_ANK_L] = f.ang[mocap::ANK_L];
                T[J_HIP_R] = f.ang[mocap::HIP_R];
                T[J_KNE_R] = f.ang[mocap::KNE_R];
                T[J_ANK_R] = f.ang[mocap::ANK_R];
                bob = f.off.y * scale - pelvis_h_;
                sway_t_ = {f.off.x * scale, f.off.z * scale};
                phase_ = loco_ * 2 * kPi;
                mocap_feet_ = true;
            }
            break;
        }
        case Pose::Aim: {   // both hands on the gun, elbows down: the pistol in the modern isosceles, or the shotgun shouldered
            if (weapon_ == 1) {   // the shotgun at the shoulder: bladed, the head down, the cheek on the comb
                // (fitted with --fit870: the butt in the shoulder pocket against his coat, not
                // through it, the bore level, the right eye over it just above the receiver; run
                // with DW_FIT_QUICK=1 DW_FIT_ONLY=aim, whose search found a better hold than the
                // full one's restarts did). The elbows down, the modern way: the right one dropped
                // under the stock, the hand wrapped round the stock's wrist and the wrist cocked; the
                // left hand stays on the fore-end by hands(). He aims up or down from the
                // waist, all of a piece.
                T[J_SHO_R] = {0.723f, 1.071f, 0.763f};
                T[J_ELB_R] = {1.680f, 0, 0};
                T[J_WRI_R] = {-0.850f, -0.843f, 0.090f};
                T[J_SHO_L] = {2.913f, -1.175f, -1.129f};
                T[J_ELB_L] = {0.000f, 0, 0};
                T[J_WRI_L] = {-0.267f, 0.039f, -0.084f};
                T[J_NECK] = {-0.685f, 0.182f, -0.450f};
                T[J_HEAD] = {0.350f, 0.500f, 0.261f};
                T[J_SPINE] = pitched({-0.08f, -0.485f, 0}, ap);
                T[J_CHEST] = {-0.196f, -0.289f, 0};
                T[J_HIP_L] = {0.25f, 0, -0.05f};
                T[J_KNE_L] = {-0.22f, 0, 0};
                T[J_HIP_R] = {-0.2f, 0, 0.06f};
                T[J_KNE_R] = {-0.1f, 0, 0};
                bob = -0.025f;
                break;
            }
            // The modern isosceles, thumbs forward (--fitpistol): both arms out but bent, the elbows
            // hanging down under the gun, the strong wrist tipped toward the little finger, the support
            // wrist cammed down; the gun brought up to the eye, the right eye on the sights; the
            // shoulders squared to the target, the chest leaning in.
            // Aiming up or down, the arms swing at the shoulders and the head goes with them, and he
            // bends a little at the waist; the left hand stays on the gun by hands().
            const float arms = 0.6f * ap, waist = 0.4f * ap;
            T[J_SHO_R] = pitched({1.433f, 0.853f, 0.469f}, arms);
            T[J_ELB_R] = {0.759f, 0, 0};
            T[J_WRI_R] = {-0.591f, -0.211f, 0.564f};
            T[J_SHO_L] = pitched({0.979f, -1.670f, -1.382f}, arms);
            T[J_ELB_L] = {0.691f, 0, 0};
            T[J_WRI_L] = {-0.572f, 0.204f, -0.177f};
            T[J_SPINE] = pitched({-0.06f, 0.289f, 0}, waist);
            T[J_CHEST] = {0.050f, -0.255f, 0};
            T[J_NECK] = pitched({-0.302f, -0.033f, -0.116f}, 0.5f * arms);
            T[J_HEAD] = pitched({0.107f, 0.039f, -0.011f}, 0.5f * arms);
            T[J_HIP_L] = {0.22f, 0, -0.04f};
            T[J_KNE_L] = {-0.2f, 0, 0};
            T[J_HIP_R] = {-0.2f, 0, 0.06f};
            T[J_KNE_R] = {-0.1f, 0, 0};
            bob = -0.02f;
            break;
        }
        case Pose::Kick:
        case Pose::Dodge: {   // movements in time (dw/moves.hpp), his feet with them (feet())
            const moves::Body m = pose == Pose::Kick ? moves::kick(pose_t_) : moves::dodge(pose_t_, way);
            const Vector3 gone = pose == Pose::Kick ? Vector3{0, 0, -moves::kick_travel(pose_t_)} : Vector3Scale({way.x, 0, -way.y}, moves::dodge_travel(pose_t_));
            play(m, T, bob);
            step_to_[0] = Vector3Subtract(Vector3Add(rest_[J_ANK_L], m.foot_l), gone), step_to_[1] = Vector3Subtract(Vector3Add(rest_[J_ANK_R], m.foot_r), gone);
            step_toe_[0] = m.toe_l, step_toe_[1] = m.toe_r;
            break;
        }
        case Pose::Reload: {   // head down over the gun; the hands do the work (hands(), reload.hpp)
            T[J_NECK] = {-0.3f, 0, 0};
            T[J_SPINE] = {-0.08f, 0, 0};
            if (weapon_ == 1) {   // under the arm, the left hand at the loading port (--fit870); an empty gun is racked right
                                  // there, the hand sliding forward from the port onto the fore-end (no turning away to rack it)
                T[J_SHO_R] = {-0.179f, 0.944f, 0.262f};
                T[J_ELB_R] = {1.754f, 0, 0};
                T[J_WRI_R] = {0.164f, 0.008f, 0.232f};
                T[J_SHO_L] = {0.576f, 0.094f, 0.392f};
                T[J_ELB_L] = {1.249f, 0, 0};
                T[J_WRI_L] = {1.200f, 0.000f, 1.200f};
                T[J_SPINE].y = -0.500f;
                T[J_CHEST].y = 0.353f;
            } else {   // the pistol in close (where hands() takes it), the left hand low, toward the pocket
                T[J_SHO_R] = {0.6f, 0, -0.08f};
                T[J_ELB_R] = {1.35f, 0, 0};
                T[J_SHO_L] = {0.3f, 0, 0.12f};
                T[J_ELB_L] = {0.7f, 0, 0};
                T[J_NECK] = {-0.42f, 0, 0};   // eyes down on the magazine well
            }
            break;
        }
        case Pose::Grapple: {   // a grab: the shape the two of them make (dw/grab.hpp); the palms go on by hands()
            const grab::Shape& g = held.shape;
            play(g.body, T, bob);
            T[J_NECK] = Vector3Add(T[J_NECK], g.neck), T[J_HEAD] = Vector3Add(T[J_HEAD], g.head);
            T[J_JAW] = {-g.jaw, 0, 0};
            // The knees give as far as his hips come down, the feet fore and aft and flat.
            const float fold = std::acos(std::clamp(1 + bob / 0.87f, -1.0f, 1.0f));
            for (int side = 0; side < 2; ++side) {
                const float ahead = (side ? -1.0f : 1.0f) * g.split, tip = g.body.pelvis.x;
                T[side ? J_HIP_R : J_HIP_L] = {fold + ahead - tip, 0, side ? 0.09f : -0.09f};
                T[side ? J_KNE_R : J_KNE_L] = {-2 * fold - 0.25f * std::max(0.0f, -ahead), 0, 0};
                T[side ? J_ANK_R : J_ANK_L] = {fold - ahead + 0.25f * std::max(0.0f, -ahead), 0, side ? -0.09f : 0.09f};
            }
            for (int side = 0; side < 2; ++side)
                if (kind == Kind::Drowned || (weapon_ != 1 && (side == 0 || weapon_ < 0)))
                    for (int f = F_THUMB; f <= F_LITTLE; ++f) {
                        const float c = g.fist, more = 0.06f * float(f);
                        if (f == F_THUMB) curl(T, side == 1, f, 0.15f * c, 0.35f * c, 0.30f * c);
                        else curl(T, side == 1, f, 0.10f + 0.45f * c + more * c, 0.18f + 0.95f * c, 0.10f + 0.55f * c, 0.35f);
                    }
            break;
        }
        case Pose::Windup: {   // the readable tell: arms flung up and wide, spine arched, jaw gaping
            const float shiver = std::sin(t_ * 38.0f) * 0.035f;
            T[J_SHO_L] = {2.5f + shiver, 0, -0.38f};
            T[J_SHO_R] = {2.6f - shiver, 0, 0.38f};
            T[J_ELB_L] = T[J_ELB_R] = {0.4f, 0, 0};
            T[J_SPINE] = {0.18f, 0, 0};
            T[J_CHEST] = {0.14f, 0, 0};
            T[J_NECK] = {0.12f, 0, 0};
            T[J_HEAD] = {0.3f + shiver, 0, 0.12f};
            T[J_JAW] = {-1.35f + shiver * 2.0f, 0, 0.05f};
            T[J_HIP_L] = {0.25f, 0, 0};
            T[J_KNE_L] = {-0.35f, 0, 0};
            T[J_HIP_R] = {-0.22f, 0, 0};
            break;
        }
        case Pose::Strike: {   // lunge and bite: arms clamp down, the jaw snaps shut
            T[J_SHO_L] = T[J_SHO_R] = {1.15f, 0, 0};
            T[J_SHO_L].z = 0.25f; T[J_SHO_R].z = -0.25f;
            T[J_ELB_L] = T[J_ELB_R] = {0.25f, 0, 0};
            T[J_SPINE] = {-0.5f, 0, 0};
            T[J_CHEST] = {-0.15f, 0, 0};
            T[J_HEAD] = {0.1f, 0, 0};
            T[J_JAW] = {-0.3f, 0, 0};
            T[J_HIP_L] = {0.55f, 0, 0};
            T[J_KNE_L] = {-0.45f, 0, 0};
            T[J_HIP_R] = {-0.35f, 0, 0};
            bob = -0.06f;
            break;
        }
        case Pose::Hurt:
        case Pose::Stagger: {
            if (!drowned) { play(moves::blow(pose_t_), T, bob); break; }
            T[J_SPINE] = {0.32f, 0, 0.1f};
            T[J_CHEST] = {0.15f, 0, 0};
            T[J_NECK] = {0.3f, 0, 0};
            T[J_HEAD] = {drowned ? 0.4f : 0.1f, 0, drowned ? -0.3f : 0.0f};
            T[J_JAW] = {-1.2f, 0, 0};
            T[J_SHO_L] = {0.5f, 0, -0.5f};
            T[J_SHO_R] = {0.4f, 0, 0.5f};
            T[J_HIP_R] = {-0.3f, 0, 0};
            T[J_KNE_R] = {-0.25f, 0, 0};
            break;
        }
        case Pose::Floored:
        case Pose::Dead: {   // on its back: arms flung out, knees fallen apart, head rolled to one side
            if (pose == Pose::Dead && sit) {   // sat against a wall or a car where it died: slumped, the head
                T[J_SPINE] = {-0.08f, 0.05f, 0.06f};   // fallen forward and aside, one hand in its lap, the
                T[J_CHEST] = {-0.18f, 0.06f, 0};       // other on the street, one leg out, the knee of
                T[J_NECK] = {-0.35f, 0.15f, 0.1f};     // the other drawn up
                T[J_HEAD] = {-0.45f, 0.3f, 0.35f};
                T[J_JAW] = {-0.4f, 0, 0};
                T[J_SHO_L] = {0.3f, 0, -0.18f};
                T[J_ELB_L] = {0.35f, 0, 0};
                T[J_SHO_R] = {0.65f, 0, 0.1f};
                T[J_ELB_R] = {1.2f, 0, 0};
                T[J_HIP_L] = {1.3f, 0, -0.12f};
                T[J_KNE_L] = {-0.12f, 0, 0};
                T[J_HIP_R] = {1.9f, 0, 0.15f};
                T[J_KNE_R] = {-1.7f, 0, 0};
                if (mirror) mirror_targets(T);
                break;
            }
            if (pose == Pose::Dead && root_mode_ == PRONE) {   // face down where it fell crawling: flat on its
                T[J_SPINE] = {-0.04f, 0.1f, 0.05f};             // front, one arm reaching on along the ground,
                T[J_CHEST] = {-0.02f, 0.08f, 0};                // the other along its side, the face turned
                T[J_NECK] = {0, 0.35f, 0};                      // to the side, cheek to the street
                T[J_HEAD] = {0.05f, 1.0f, 0.1f};
                T[J_JAW] = {-0.35f, 0, 0};
                T[J_SHO_L] = {2.95f, 0, -0.35f};
                T[J_ELB_L] = {0.15f, 0, 0};
                T[J_SHO_R] = {0.12f, 0, 0.18f};
                T[J_ELB_R] = {0.1f, 0, 0};
                T[J_HIP_L] = {0.04f, 0, -0.14f};
                T[J_HIP_R] = {0.02f, 0, 0.1f};
                T[J_KNE_L] = {-0.2f, 0, 0};
                T[J_KNE_R] = {-0.45f, 0, 0};
                if (mirror) mirror_targets(T);
                break;
            }
            const float writhe = pose == Pose::Floored ? std::sin(t_ * 5.0f) : 0.0f;
            T[J_SPINE] = {0.05f, 0, 0.05f};
            T[J_CHEST] = {0.05f, 0, 0};
            T[J_NECK] = {0.1f, 0, 0};
            T[J_HEAD] = {0.2f, 0.7f, 0.2f};
            T[J_JAW] = {-1.3f, 0.1f, 0};
            T[J_SHO_L] = {0.6f + writhe * 0.3f, 0, -1.2f};
            T[J_SHO_R] = {0.4f - writhe * 0.2f, 0, 1.0f};
            T[J_ELB_L] = {0.8f, 0, 0};
            T[J_ELB_R] = {0.5f + writhe * 0.3f, 0, 0};
            T[J_HIP_L] = {0.15f, 0, -0.25f};
            T[J_HIP_R] = {0.25f + writhe * 0.15f, 0, 0.2f};
            T[J_KNE_L] = {-0.35f, 0, 0};
            T[J_KNE_R] = {-0.6f, 0, 0};
            if (pose == Pose::Dead && mirror) mirror_targets(T);
            break;
        }
        case Pose::Crawl:
        case Pose::CrawlWindup:
        case Pose::CrawlStrike: {   // prone: arms overhead are arms reaching along the floor
            phase_ += dt * std::max(speed, 0.2f) / 0.55f * 2 * kPi;
            float s = std::sin(phase_);
            T[J_SPINE] = {0.18f, 0, s * 0.08f};
            T[J_CHEST] = {0.12f, s * 0.1f, 0};
            T[J_NECK] = {0.35f, 0, 0};
            T[J_HEAD] = {0.45f, 0, 0.3f};
            T[J_SHO_L] = {2.6f + s * 0.45f, 0, -0.35f};
            T[J_SHO_R] = {2.6f - s * 0.45f, 0, 0.35f};
            T[J_ELB_L] = {0.3f + std::max(0.0f, s) * 0.9f, 0, 0};
            T[J_ELB_R] = {0.3f + std::max(0.0f, -s) * 0.9f, 0, 0};
            T[J_HIP_L] = T[J_HIP_R] = {-0.05f, 0, 0};
            T[J_KNE_L] = {-0.2f - std::max(0.0f, s) * 0.3f, 0, 0};
            T[J_KNE_R] = {-0.2f - std::max(0.0f, -s) * 0.3f, 0, 0};
            if (pose == Pose::CrawlWindup) {   // rears up on its arms, head back, jaw wide
                T[J_SPINE] = {0.45f, 0, 0};
                T[J_CHEST] = {0.3f, 0, 0};
                T[J_SHO_L] = T[J_SHO_R] = {1.9f, 0, 0};
                T[J_ELB_L] = T[J_ELB_R] = {0.1f, 0, 0};
                T[J_JAW] = {-1.4f, 0, 0};
            } else if (pose == Pose::CrawlStrike) {
                T[J_SPINE] = {0.1f, 0, 0};
                T[J_SHO_L] = T[J_SHO_R] = {2.9f, 0, 0};
                T[J_JAW] = {-0.3f, 0, 0};
            }
            break;
        }
        default: break;
    }
    // Holding a gun without aiming it (standing, walking, running, knocked back, ducking away, kicking): carried at the
    // ready in both hands, the trigger finger along the frame (animate()), ready to come up.
    const bool carried = pose == Pose::Idle || pose == Pose::Walk || pose == Pose::Run || pose == Pose::Hurt || pose == Pose::Dodge || pose == Pose::Kick ||
                         (pose == Pose::Grapple && weapon_ == 1);      // (the shotgun he keeps in both hands, between them)
    if (!drowned && weapon_ == 0 && carried) {
        // The pistol in both hands, always, drawn in to him: his elbows bent nearly square and in at his ribs, the muzzle at the floor ahead
        // (--fitcarry). Running and sneaking it's up at the bottom of his ribs; standing and walking a hand lower.
        const bool high = pose == Pose::Run || pose == Pose::Dodge || pose == Pose::Kick || (pose == Pose::Walk && speed < 1.2f);
        if (high) {
            T[J_SHO_R] = {0.094f, 0.868f, 0.121f}, T[J_ELB_R] = {1.496f, 0, 0}, T[J_WRI_R] = {-0.267f, -0.612f, 0.892f};
            T[J_SHO_L] = {-0.007f, -0.696f, -0.009f}, T[J_ELB_L] = {1.642f, 0, 0}, T[J_WRI_L] = {-0.646f, -0.049f, -0.438f};
        } else {
            T[J_SHO_R] = {0.074f, 0.821f, 0.093f}, T[J_ELB_R] = {1.283f, 0, 0}, T[J_WRI_R] = {-0.322f, -0.392f, 0.682f};
            T[J_SHO_L] = {0.012f, -0.836f, -0.039f}, T[J_ELB_L] = {1.310f, 0, 0}, T[J_WRI_L] = {-0.193f, 0.314f, -0.674f};
        }
    }
    if (!drowned && weapon_ == 1 && carried) {
        if (pose == Pose::Kick) {
            // Kicking, up across his chest, out of the leg's way (--fitcarry).
            T[J_SHO_R] = {-0.127f, 0.405f, 0.224f}, T[J_ELB_R] = {1.759f, 0, 0}, T[J_WRI_R] = {0.305f, -0.448f, -0.644f};
            T[J_SHO_L] = {0.843f, -0.663f, -0.471f}, T[J_ELB_L] = {1.346f, 0, 0}, T[J_WRI_L] = {0.100f, 0.974f, -0.319f};
        } else {
            // The shotgun across him, muzzle down (--fitcarry): the stock up by his right shoulder, that hand at the middle of his chest and
            // its elbow out, the left hand low on the other side, the muzzle at the ground ahead of him and off to his left, past his feet.
            T[J_SHO_R] = {-0.568f, 0.871f, 0.379f}, T[J_ELB_R] = {2.209f, 0, 0}, T[J_WRI_R] = {-0.650f, -1.464f, 0.318f};
            T[J_SHO_L] = {-0.158f, -0.226f, -0.202f}, T[J_ELB_L] = {1.387f, 0, 0}, T[J_WRI_L] = {0.141f, 1.653f, -0.607f};
        }
        T[J_CHEST].y -= 0.08f;
    }
    if (!drowned && weapon_ < 0) {
        // Nothing in them: his arms hang and swing (dw/stride.hpp, in live()), the hands loose; the faster he goes, the more they close.
        const float shut = pose == Pose::Run || pose == Pose::Kick ? 1.0f : pose == Pose::Walk ? 0.18f : pose == Pose::Dodge || pose == Pose::Hurt ? 0.25f : 0.0f;
        for (bool right : {false, true}) {
            for (int f = F_INDEX; f <= F_LITTLE; ++f) {
                const float little = float(f - F_INDEX) / 3;      // (at rest each finger curls a little more than the one before it)
                curl(T, right, f, 0.06f + 0.12f * little + 0.95f * shut, 0.30f + 0.18f * little + 1.0f * shut, 0.18f + 0.10f * little + 0.45f * shut, 0.45f);
            }
            curl(T, right, F_THUMB, 0.10f + 0.65f * shut, 0.12f + 0.75f * shut, 0.12f + 0.65f * shut, 0.62f - 0.25f * shut);
        }
    }
    // Both hands on the gun: the left one round the 870's fore-end, or over the right on the
    // pistol's grip (--fitgrips), hands() bending the arm to put it there; reloading, it goes
    // through the reload's steps from there (reload.hpp).
    want_support_ = nullptr;
    steps_ = false;
    if (!drowned && weapon_ == 1 && (pose == Pose::Aim || pose == Pose::Reload || carried)) want_support_ = &grips::SHOTGUN_LEFT;
    if (!drowned && weapon_ == 0 && (pose == Pose::Aim || pose == Pose::Reload || carried)) want_support_ = &grips::PISTOL_LEFT;
    if (change_ < 0.7f) want_support_ = nullptr;      // (he lets go of it with the left as the right puts it away)
    if (!drowned && pose == Pose::Reload && reloading.on) steps_ = true;
    if (!drowned && limp > 0 && pose != Pose::Dead) {
        // Hurt: he spares the right leg (a captured limp, above) and hunches over. (Both hands stay on the gun however bad it is: he has no free hand to
        // hold his ribs with.)
        const float s = std::sin(phase_), moving = (pose == Pose::Walk || pose == Pose::Run) ? 1.0f : 0.0f;
        T[J_SPINE] = Vector3Add(T[J_SPINE], {-0.07f * limp, 0, 0.05f * limp * std::max(0.0f, -s) * moving});
    }
    for (float s : {-1.0f, 1.0f}) {   // keep the soles flat (the motion capture's feet roll heel to toe on their own)
        if (mocap_feet_) break;
        int hp = s < 0 ? J_HIP_L : J_HIP_R, kn = s < 0 ? J_KNE_L : J_KNE_R;
        T[s < 0 ? J_ANK_L : J_ANK_R] = {-(T[hp].x + T[kn].x) * 0.9f, 0, 0};
    }
    if (grip_view >= 0) {   // debugging a grip: that hand on its gun, held out in front, clear of the body
        for (int j : {J_SHO_L, J_ELB_L, J_WRI_L, J_SHO_R, J_ELB_R, J_WRI_R}) T[j] = {};
        const bool left = r_gun_on_left();
        T[left ? J_SHO_L : J_SHO_R] = {1.4f, 0, left ? 0.35f : -0.35f};
        for (int k = 0; k < 15; ++k) T[(left ? J_THUMB1_L : J_THUMB1_R) + k] = view_grip().fingers[k];
        want_support_ = nullptr;
        steps_ = false;
        if (grip_view == 3) {   // the left hand reaching across onto the pistol (hands())
            T[J_SHO_L] = {1.3f, 0, 0.6f};
            T[J_ELB_L] = {0.5f, 0, 0};
            want_support_ = &grips::PISTOL_LEFT;
        }
    }
    // Walking with the gun up, or while he loads it: his chest stays on what he aims at, and he steps the way he goes as people do with a gun
    // up: ahead, to the side, backward, or between two of them (captured: mocap::toward).
    legs_walk_ = false;
    if (!drowned && (pose == Pose::Aim || pose == Pose::Reload)) {
        const float go = std::hypot(stepping.x, stepping.y);
        stepped_ += (std::clamp(go / 0.4f, 0.0f, 1.0f) - stepped_) * smoothing(12.0f, dt);
        if (go > 0.05f) way_now_ = Vector2Add(way_now_, Vector2Scale(Vector2Subtract(stepping, way_now_), smoothing(10.0f, dt)));
        if (stepped_ > 0.01f) {
            const float scale = pelvis_h_ / mocap::ASIDE.hip_height;
            const mocap::Pace p = mocap::toward(way_now_.x, way_now_.y, scale);
            loco_ += dt * go / std::max(p.stride, 0.2f);
            loco_ -= std::floor(loco_);
            const mocap::Frame f = mocap::at(p, loco_, 0, 0);
            const std::pair<int, int> legs[] = {{J_HIP_L, mocap::HIP_L}, {J_KNE_L, mocap::KNE_L}, {J_ANK_L, mocap::ANK_L}, {J_HIP_R, mocap::HIP_R}, {J_KNE_R, mocap::KNE_R}, {J_ANK_R, mocap::ANK_R}};
            for (const auto& [j, m] : legs) T[j] = Vector3Lerp(T[j], f.ang[m], stepped_);
            const Vector3 hips = Vector3Scale(f.ang[mocap::PELVIS], stepped_);
            T[J_PELVIS] = Vector3Add(Vector3Scale(T[J_PELVIS], 1 - stepped_), hips);
            T[J_SPINE] = Vector3Subtract(T[J_SPINE], Vector3Scale(hips, 0.6f)), T[J_CHEST] = Vector3Subtract(T[J_CHEST], Vector3Scale(hips, 0.4f));   // (which his back takes up)
            bob = Lerp(bob, (f.off.y * scale - pelvis_h_), stepped_);
            sway_t_ = {f.off.x * scale * stepped_, f.off.z * scale * stepped_};
            legs_walk_ = mocap_feet_ = true;
        }
    } else {
        stepped_ = 0;
    }
    if (want_support_)
        for (int k = 0; k < 15; ++k) T[J_THUMB1_L + k] = want_support_->fingers[k];
    if (steps_) {   // the fingers as the reload's steps have them, from one step's to the next
        reload::Step st[reload::MAX_STEPS];
        const int n = reload::steps(reloading.kind, reloading.from_grip, st);
        float f = 0;
        const int i = reload::segment(st, n, reloading.t, f);
        Vector3 a[15], b[15];
        reload_fingers(st[i].hand, a);
        reload_fingers(st[std::min(i + 1, n - 1)].hand, b);
        const float k = f * f * (3 - 2 * f);
        for (int j = 0; j < 15; ++j) T[J_THUMB1_L + j] = slerp_angles(a[j], b[j], k);
    }
}

const Grip& Character::view_grip() const {
    static const Grip* const g[6] = {&grips::PISTOL_RIGHT, &grips::SHOTGUN_RIGHT, &grips::SHOTGUN_LEFT, &grips::PISTOL_RIGHT,
                                     &grips::MAG_LEFT, &grips::SHELL_LEFT};
    return *g[std::clamp(grip_view, 0, 5)];
}

void Character::draw(const Material& m, bool shadow_caster) const {
    static unsigned shader = 0;
    static int skin_loc = -1, hidden_loc = -1, drowned_loc = -1, rope_loc = -1, lay_loc = -1;
    if (shader != m.shader.id) {
        shader = m.shader.id;
        skin_loc = GetShaderLocation(m.shader, "u_skin");
        hidden_loc = GetShaderLocation(m.shader, "u_hidden");
        drowned_loc = GetShaderLocation(m.shader, "u_drowned");
        rope_loc = GetShaderLocation(m.shader, "u_rope");
        lay_loc = GetShaderLocation(m.shader, "u_lay");
    }
    const int hidden = int(hidden_), none = 0;
    const float drowned = kind == Kind::Drowned ? 1.0f : 0.0f;   // everything they wear came out of the canal
    SetShaderValue(m.shader, drowned_loc, &drowned, SHADER_UNIFORM_FLOAT);
    if (!skinned_.empty()) {
        const int on = 1, off = 0;
        SetShaderValue(m.shader, skin_loc, &on, SHADER_UNIFORM_INT);
        SetShaderValue(m.shader, hidden_loc, &hidden, SHADER_UNIFORM_INT);
        for (size_t i = 0; i < skinned_.size(); ++i) {
            const auto& maps = skinned_[i].mesh.texcoords[0] == 101.0f ? head_maps_ : maps_;   // (colour, facing, surface)
            for (size_t k = 0; k < 3; ++k) m.maps[3 + k].texture = maps[k];
            face_uniforms(m.shader, i);
            DrawMesh(skinned_[i].mesh, m, MatrixIdentity());
        }
        face_uniforms(m.shader, skinned_.size());
        SetShaderValue(m.shader, hidden_loc, &none, SHADER_UNIFORM_INT);
        SetShaderValue(m.shader, skin_loc, &off, SHADER_UNIFORM_INT);
    }
    // (Debugging a left-hand grip: the gun, built into the right hand's grip, moved to the left's.)
    const bool on_left = r_gun_on_left();
    const Matrix to_left = on_left ? MatrixMultiply(MatrixMultiply(MatrixInvert(weapon_ == 1 ? shotgun_hold() : pistol_hold()),
                                                                   view_grip().hold), W_[J_WRI_L])
                                   : MatrixIdentity();
    const Matrix hold = weapon_ == 1 ? shotgun_hold() : pistol_hold();
    bool laid = false;
    for (const auto& r : rigid_) {
        if (r.maps[0].id != 0) {
            for (size_t k = 0; k < 3; ++k) m.maps[3 + k].texture = r.maps[k];
            SetShaderValueMatrix(m.shader, lay_loc, r.lay);
            laid = true;
        }
        if (severed(r.region) || (r.tag != 0 && r.tag != weapon_ + 1)) continue;
        if (grip_view >= 4 && r.tag != 0 && r.drive != 3) continue;   // (a magazine or a shell in the hand: just that)
        if (r.drive == 3) {   // what it's loaded with: in the gun, in the left hand, on its way in, or nowhere
            Matrix at = W_[r.joint];
            if (grip_view >= 4) at = to_left;
            else if (load_at_ == 1) continue;
            else if (load_at_ == 2)
                at = MatrixMultiply(MatrixMultiply(MatrixInvert(hold), (weapon_ == 1 ? grips::SHELL_LEFT : grips::MAG_LEFT).hold), W_[J_WRI_L]);
            else if (load_at_ == 3)
                at = MatrixMultiply(MatrixMultiply(MatrixMultiply(MatrixInvert(hold), cast::shell_in(load_along_)), hold), W_[r.joint]);
            DrawMesh(r.mesh, m, at);
            continue;
        }
        const float k = r.drive == 1 ? slide : r.drive == 2 ? pump : 0.0f;   // the slide or the fore-end, worked back
        const Matrix at = r.tag != 0 && on_left ? to_left : W_[r.joint];
        DrawMesh(r.mesh, m, k > 0 ? MatrixMultiply(MatrixTranslate(r.travel.x * k, r.travel.y * k, r.travel.z * k), at) : at);
    }
    if (laid) SetShaderValueMatrix(m.shader, lay_loc, MatrixIdentity());
    for (const auto& d : dyn_) DrawMesh(d.mesh, m, MatrixIdentity());
    for (const auto& d : dangles_)
        if (!severed(d.region)) DrawMesh(d.mesh, m, MatrixIdentity());
    // Hair lets light through. Locs cast a half shadow (the shader thins them out in the shadow
    // map); long wet hair casts none: it would black out the face it hangs over.
    if (!severed(R_HEAD))
        for (const auto& s : strands_) {
            if (shadow_caster && s.mat != MAT_LOCS) continue;
            const int rope = s.mat == MAT_LOCS && rope_[0].id != 0;
            for (size_t k = 0; k < 3 && rope; ++k) m.maps[3 + k].texture = rope_[k];
            SetShaderValue(m.shader, rope_loc, &rope, SHADER_UNIFORM_INT);
            DrawMesh(s.mesh, m, MatrixIdentity());
        }
    if (shadow_caster) return;
    for (const auto& d : drips_)   // stretched by their fall
        DrawMesh(d.blood ? blood_drip_mesh_ : drip_mesh_, m,
                 MatrixMultiply(MatrixScale(1, 1 + 0.5f * std::fabs(d.v.y), 1), MatrixTranslate(d.p.x, d.p.y, d.p.z)));
}

void Character::unload() {
    for (auto& r : rigid_) UnloadMesh(r.mesh);
    for (auto& d : dyn_) UnloadMesh(d.mesh);
    for (auto& d : dangles_) UnloadMesh(d.mesh);
    for (auto& s : skinned_) UnloadMesh(s.mesh);
    for (auto& s : strands_) UnloadMesh(s.mesh);
    if (drip_mesh_.vertexCount) UnloadMesh(drip_mesh_);
    if (blood_drip_mesh_.vertexCount) UnloadMesh(blood_drip_mesh_);
    drip_mesh_ = blood_drip_mesh_ = {};
    hidden_ = 0;
    wounds_ = 0;
    drip_src_.clear();
    drips_.clear();
    skinned_.clear();
    strands_.clear();
    rigid_.clear();
    dyn_.clear();
    dangles_.clear();
}

}  // namespace dw
