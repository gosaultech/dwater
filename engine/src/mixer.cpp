// damned_waters/engine/src/mixer.cpp
// Purpose: see dw/mixer.hpp: the voices, the room's answer, the ducking and the limiter.
#include "dw/mixer.hpp"

#include <algorithm>
#include <cstdio>
#include <cstring>

namespace dw::mix {
namespace {
constexpr float TAU = 6.2831853f;

inline float pole(float hz) { return 1.0f - std::exp(-TAU * std::min(hz, RATE * 0.45f) / float(RATE)); }

// Between the samples of a recording: a curve through the four round the point (Catmull-Rom).
inline float curve(float a, float b, float c, float d, float t) {
    const float c1 = 0.5f * (c - a), c2 = a - 2.5f * b + 2.0f * c - 0.5f * d, c3 = 0.5f * (d - a) + 1.5f * (b - c);
    return ((c3 * t + c2) * t + c1) * t + b;
}

inline float sample(const Clip& c, double pos, int ch, bool loop) {
    const int n = c.frames(), i = int(pos);
    const float t = float(pos - i);
    auto at = [&](int k) -> float {
        if (loop) k = (k % n + n) % n;
        else if (k < 0 || k >= n) return 0.0f;
        return float(c.pcm[size_t(k) * size_t(c.channels) + size_t(ch)]);
    };
    if (i >= 1 && i + 2 < n) {   // the usual case: no edges to mind
        const int16_t* p = c.pcm.data() + size_t(i - 1) * size_t(c.channels) + size_t(ch);
        const int s = c.channels;
        return curve(p[0], p[s], p[2 * s], p[3 * s], t) * (1.0f / 32768.0f);
    }
    return curve(at(i - 1), at(i), at(i + 1), at(i + 2), t) * (1.0f / 32768.0f);
}

// Steel and powder don't get louder without end: the weapons' own bus leans into this.
inline float warm(float x) {
    x = std::clamp(x, -3.0f, 3.0f);
    return x * (27.0f + x * x) / (27.0f + 9.0f * x * x);
}

constexpr int LINE_LEN[8] = {1031, 1327, 1523, 1871, 2053, 2311, 2539, 2903};   // (primes: no two ring together)
constexpr int AP_LEN[2][2] = {{229, 757}, {263, 821}};

constexpr SpaceSound SPACE_SOUND[SPACES] = {
    // a furnished room: silk, carpet, books: short and close
    {0.26f, 0.46f, 0.30f, 0.004f, 6, {{0.0041f, 0.42f, 0.30f}, {0.0067f, 0.28f, 0.38f}, {0.0098f, 0.27f, 0.20f}, {0.0139f, 0.16f, 0.22f}, {0.0185f, 0.14f, 0.10f}, {0.0242f, 0.07f, 0.10f}}, 5200},
    // marble and plaster, long and high: bright, a second and a half of it
    {0.34f, 1.45f, 0.85f, 0.011f, 6, {{0.0063f, 0.45f, 0.33f}, {0.0104f, 0.30f, 0.42f}, {0.0171f, 0.31f, 0.25f}, {0.0259f, 0.21f, 0.28f}, {0.0382f, 0.20f, 0.15f}, {0.0547f, 0.12f, 0.17f}}, 7500},
    // a church, an exchange, a station: the sound goes away and comes back
    {0.36f, 3.60f, 1.70f, 0.034f, 6, {{0.0212f, 0.26f, 0.18f}, {0.0358f, 0.17f, 0.25f}, {0.0561f, 0.21f, 0.15f}, {0.0823f, 0.14f, 0.20f}, {0.1180f, 0.15f, 0.10f}, {0.1610f, 0.08f, 0.12f}}, 6000},
    // brick and black water: low, dark, hard to place
    {0.42f, 2.10f, 0.62f, 0.008f, 6, {{0.0071f, 0.40f, 0.40f}, {0.0149f, 0.34f, 0.30f}, {0.0223f, 0.26f, 0.29f}, {0.0301f, 0.22f, 0.19f}, {0.0446f, 0.15f, 0.17f}, {0.0602f, 0.11f, 0.10f}}, 3400},
    // between house fronts: nothing at first, then the far side of the water answers
    {0.13f, 1.70f, 0.55f, 0.085f, 6, {{0.0383f, 0.30f, 0.14f}, {0.0617f, 0.12f, 0.27f}, {0.1012f, 0.20f, 0.10f}, {0.1483f, 0.08f, 0.16f}, {0.2115f, 0.10f, 0.05f}, {0.2890f, 0.04f, 0.07f}}, 3000},
};
}  // namespace

const SpaceSound& space_sound(Space s) { return SPACE_SOUND[std::clamp(int(s), 0, SPACES - 1)]; }

Heard heard(Vec at, Vec ear, Vec right, float muffle) {
    const float dx = at.x - ear.x, dy = at.y - ear.y, dz = at.z - ear.z, d = std::sqrt(dx * dx + dy * dy + dz * dz);
    muffle = std::clamp(muffle, 0.0f, 1.0f);
    const float g = distance_gain(d) * (1.0f - 0.55f * muffle);
    // Right on top of him it's in the middle; the further off, the more it sits to one side.
    const float side = d > 1e-3f ? (dx * right.x + dy * right.y + dz * right.z) / d * (d / (d + 0.6f)) : 0.0f;
    const float a = (std::clamp(side * PAN_MOST, -1.0f, 1.0f) + 1.0f) * TAU / 8.0f;
    Heard h;
    h.left = std::cos(a) * g;
    h.right = std::sin(a) * g;
    h.send = std::sqrt(distance_gain(d)) * (1.0f - 0.35f * muffle);   // the room's answer fades less than the sound itself: that's what "far" sounds like
    h.cutoff = std::min(distance_cutoff(d), 20000.0f * std::pow(0.03f, muffle));
    return h;
}

int gives_way(const Standing* v, int n, int priority) {
    int best = -1;
    for (int i = 0; i < n; ++i) {
        if (!v[i].on || v[i].priority > priority) continue;
        if (best < 0 || v[i].priority < v[best].priority || (v[i].priority == v[best].priority && v[i].progress > v[best].progress)) best = i;
    }
    return best;
}

bool load_wav(const char* path, Clip& out) {
    std::FILE* f = std::fopen(path, "rb");
    if (!f) return false;
    out = {};
    unsigned char h[12];
    bool ok = std::fread(h, 1, 12, f) == 12 && !std::memcmp(h, "RIFF", 4) && !std::memcmp(h + 8, "WAVE", 4), fmt = false, data = false;
    while (ok && !data) {
        unsigned char c[8];
        if (std::fread(c, 1, 8, f) != 8) break;
        const uint32_t len = uint32_t(c[4]) | uint32_t(c[5]) << 8 | uint32_t(c[6]) << 16 | uint32_t(c[7]) << 24;
        if (!std::memcmp(c, "fmt ", 4) && len >= 16) {
            unsigned char b[16];
            ok = std::fread(b, 1, 16, f) == 16;
            const int kind = b[0] | b[1] << 8, bits = b[14] | b[15] << 8;
            out.channels = b[2] | b[3] << 8;
            out.rate = b[4] | b[5] << 8 | b[6] << 16 | b[7] << 24;
            fmt = ok = ok && kind == 1 && bits == 16 && (out.channels == 1 || out.channels == 2) && out.rate > 0;
            std::fseek(f, long(len - 16 + (len & 1)), SEEK_CUR);
        } else if (!std::memcmp(c, "data", 4)) {
            out.pcm.resize(len / 2);
            data = fmt && std::fread(out.pcm.data(), 2, len / 2, f) == len / 2;   // (little-endian, as every machine it runs on)
            break;
        } else {
            std::fseek(f, long(len + (len & 1)), SEEK_CUR);
        }
    }
    std::fclose(f);
    if (!ok || !data || out.pcm.empty()) { out = {}; return false; }
    return true;
}

Mixer::Mixer() {
    for (float& b : box_) b = 1;
    share_[int(space_)] = 1;
    tune(space_);
}

bool Mixer::post(const Note& n) {
    const unsigned h = head_.load(std::memory_order_relaxed);
    if (h - tail_.load(std::memory_order_acquire) >= NOTES) { dropped_.fetch_add(1, std::memory_order_relaxed); return false; }   // (never waits)
    notes_[h % NOTES] = n;
    head_.store(h + 1, std::memory_order_release);
    return true;
}

void Mixer::take(const Note& n) {
    switch (n.kind) {
        case Note::PLAY: start(n.play); break;
        case Note::LISTEN: ear_ = n.a; right_ = n.b; break;
        case Note::MOVE:
            for (Voice& v : v_)
                if (v.on && v.p.owner == n.i && v.p.placed) { v.p.at = n.a; v.p.muffle = n.f[0]; }
            break;
        case Note::HUSH:
            for (Voice& v : v_)
                if (v.on && v.p.owner == n.i) let_go(v, n.f[0]);
            break;
        case Note::QUIET:
            for (Voice& v : v_)
                if (v.on) let_go(v, n.f[0]);
            break;
        case Note::SPACE: space_ = Space(std::clamp(n.i, 0, SPACES - 1)); tune(space_); break;
        case Note::AMBIENCE: {
            Deck& was = deck_[on_deck_];
            const float fade = std::max(n.f[1], 0.01f);
            if (was.clip == n.play.clip) { was.target = n.f[0]; was.step = (was.target - was.gain) / (fade * RATE); break; }
            was.target = 0;
            was.step = -was.gain / (fade * RATE);
            on_deck_ ^= 1;
            deck_[on_deck_] = {n.play.clip && n.play.clip->frames() > 4 ? n.play.clip : nullptr, 0, 0, n.f[0], n.f[0] / (fade * RATE)};
            break;
        }
        case Note::DUCK: {
            Duck& d = duck_[std::clamp(n.i, 0, BUSES - 1)];
            d.depth = std::min(d.hold > 0 ? d.depth : 1.0f, db(-std::fabs(n.f[0])));
            d.hold = std::max(d.hold, n.f[1]);
            d.release = std::max(n.f[2], 0.02f);
            break;
        }
    }
}

void Mixer::let_go(Voice& v, float seconds) {
    const float step = -1.0f / (std::max(seconds, 0.002f) * RATE);
    if (v.letting_go && v.fade_step < step) return;   // already going faster
    if (v.wait > 0 && v.fresh) { v.on = false; return; }   // not a sound out of it yet
    v.letting_go = true;
    v.fade_step = step;
}

void Mixer::start(const Play& p) {
    if (!p.clip || p.clip->frames() < 4 || p.gain <= 0) return;
    if (p.throat)   // one throat, one voice
        for (Voice& v : v_)
            if (v.on && !v.letting_go && v.p.throat == p.throat) let_go(v, 0.045f);
    Standing s[VOICES + SPARE];
    int busy = 0, open = -1;
    for (int i = 0; i < VOICES + SPARE; ++i) {
        const Voice& v = v_[size_t(i)];
        if (!v.on) { if (open < 0) open = i; continue; }
        if (v.letting_go) continue;
        ++busy;
        s[i] = {true, v.p.loop ? 99 : v.p.priority, float(v.pos / std::max(v.p.clip->frames(), 1))};
    }
    if (busy >= VOICES) {
        const int k = gives_way(s, VOICES + SPARE, p.priority);
        if (k < 0) return;
        let_go(v_[size_t(k)], 0.006f);
        if (!v_[size_t(k)].on) open = k;
    }
    if (open < 0) {   // every place taken by something fading: the one nearest silence
        float least = 2;
        for (int i = 0; i < VOICES + SPARE; ++i)
            if (v_[size_t(i)].letting_go && v_[size_t(i)].fade < least) { least = v_[size_t(i)].fade; open = i; }
        if (open < 0) return;
    }
    Voice& v = v_[size_t(open)];
    v = {};
    v.p = p;
    v.on = true;
    v.wait = std::max(p.delay, 0);
    v.step = std::clamp(p.rate, 0.25f, 4.0f) * float(p.clip->rate) / float(RATE);
    v.born = ++births_;
    if (p.fade_in > 0) { v.fade = 0; v.fade_step = 1.0f / (p.fade_in * RATE); }
}

void Mixer::render(Voice& v, int n) {
    int from = 0;
    if (v.wait > 0) {
        if (v.wait >= n) { v.wait -= n; return; }
        from = v.wait;
        v.wait = 0;
    }
    const Clip& c = *v.p.clip;
    const bool stereo = c.channels == 2;
    Heard h;
    if (v.p.placed) h = heard(v.p.at, ear_, right_, v.p.muffle);
    else if (stereo) h.left = h.right = 1.0f;
    const float gl = h.left * v.p.gain, gr = h.right * v.p.gain, gs = h.send * v.p.gain * v.p.send;
    if (v.fresh) { v.gl = gl; v.gr = gr; v.gs = gs; v.cut = h.cutoff; v.fresh = false; }
    const float k = 1.0f / float(n), dl = (gl - v.gl) * k, dr = (gr - v.gr) * k, ds = (gs - v.gs) * k;
    v.cut += (h.cutoff - v.cut) * 0.25f;   // (a door swinging open lets the top in over a few ms)
    const bool dull = v.cut < 17000.0f;
    const float a = pole(v.cut), hpa = v.p.lowcut > 0 ? pole(v.p.lowcut) : 0.0f;
    float* bus = bus_[int(v.p.bus)];
    const int frames = c.frames();
    for (int i = from; i < n; ++i) {
        if (v.pos >= frames) {
            if (!v.p.loop) { v.on = false; return; }
            v.pos -= frames;
        }
        float x[2];
        x[0] = sample(c, v.pos, 0, v.p.loop);
        x[1] = stereo ? sample(c, v.pos, 1, v.p.loop) : x[0];
        v.pos += v.step;
        v.fade += v.fade_step;
        if (v.fade <= 0) { v.on = false; return; }
        if (v.fade >= 1 && v.fade_step > 0) { v.fade = 1; v.fade_step = 0; }
        for (int ch = 0; ch < (stereo ? 2 : 1); ++ch) {
            if (hpa > 0) { v.hp[ch] += (x[ch] - v.hp[ch]) * hpa; x[ch] -= v.hp[ch]; }
            if (dull) {
                v.lp1[ch] += (x[ch] - v.lp1[ch]) * a;
                v.lp2[ch] += (v.lp1[ch] - v.lp2[ch]) * a;
                x[ch] = v.lp2[ch];
            } else {
                v.lp1[ch] = v.lp2[ch] = x[ch];
            }
        }
        if (!stereo) x[1] = x[0];
        v.gl += dl;
        v.gr += dr;
        v.gs += ds;
        bus[i * 2] += x[0] * v.gl * v.fade;
        bus[i * 2 + 1] += x[1] * v.gr * v.fade;
        // The room hears where it came from too, a little.
        const float s = v.gs * v.fade, lean = v.p.placed ? (v.gr - v.gl) / std::max(v.gr + v.gl, 1e-6f) * 0.5f : 0.0f;
        send_[i * 2] += x[0] * s * (1.0f - lean);
        send_[i * 2 + 1] += x[1] * s * (1.0f + lean);
    }
}

void Mixer::tune(Space s) {
    const SpaceSound& w = space_sound(s);
    const float c = std::cos(TAU * 5000.0f / RATE);
    for (int i = 0; i < LINES; ++i) {
        const float len = float(LINE_LEN[i]) / RATE;
        keep_[i] = std::pow(10.0f, -3.0f * len / w.t60_low);
        // One pole that passes `r` of 5 kHz each time round: the top dies in t60_high.
        const float r = std::pow(10.0f, -3.0f * len / w.t60_high) / keep_[i], r2 = r * r, q = 1.0f - r2 * c, m = 1.0f - r2;
        damp_[i] = m > 1e-5f ? std::clamp((q - std::sqrt(std::max(q * q - m * m, 0.0f))) / m, 0.0f, 0.98f) : 0.0f;
    }
}

void Mixer::reverb(float* out, int n) {
    for (int s = 0; s < SPACES; ++s) {   // walking into another room takes its echoes a tenth of a second to come up
        const float to = s == int(space_) ? 1.0f : 0.0f, step = float(n) / (0.1f * RATE);
        share_[s] = share_[s] < to ? std::min(to, share_[s] + step) : std::max(to, share_[s] - step);
    }
    float cut = 0;
    for (int s = 0; s < SPACES; ++s) cut += share_[s] * SPACE_SOUND[s].tap_cut;
    const float ta = pole(std::max(cut, 1500.0f));
    for (int i = 0; i < n; ++i, ++at_) {
        for (int ch = 0; ch < 2; ++ch) tape_[ch][at_ % TAP_MAX] = send_[i * 2 + ch];
        float e[2]{}, in[2]{};
        for (int s = 0; s < SPACES; ++s) {
            if (share_[s] <= 0) continue;
            const SpaceSound& w = SPACE_SOUND[s];
            const float g = share_[s] * w.wet;
            for (int t = 0; t < w.taps; ++t) {
                const unsigned back = at_ - unsigned(w.tap[t].s * RATE);
                // each echo mostly keeps its side, and spills some onto the other
                const float l = tape_[0][back % TAP_MAX], r = tape_[1][back % TAP_MAX];
                e[0] += (l * 0.75f + r * 0.25f) * w.tap[t].l * g * 2.0f;
                e[1] += (r * 0.75f + l * 0.25f) * w.tap[t].r * g * 2.0f;
            }
            const unsigned back = at_ - unsigned(w.pre * RATE);
            in[0] += tape_[0][back % TAP_MAX] * g;
            in[1] += tape_[1][back % TAP_MAX] * g;
        }
        for (int ch = 0; ch < 2; ++ch) {
            tap_lp_[ch] += (e[ch] - tap_lp_[ch]) * ta;
            for (int k = 0; k < 2; ++k) {   // smear it, so the wash starts smooth
                float* b = ap_[ch][k];
                const unsigned p = at_ % unsigned(AP_LEN[ch][k]);
                const float d = b[p], y = d - 0.62f * in[ch];
                b[p] = in[ch] + 0.62f * y;
                in[ch] = y;
            }
        }
        float x[LINES], l = 0, r = 0;
        for (int k = 0; k < LINES; ++k) {
            const float y = line_[k][(at_ - unsigned(LINE_LEN[k])) % LINE_MAX];
            lp_[k] = y + (lp_[k] - y) * damp_[k];
            x[k] = lp_[k] * keep_[k];
            (k & 1 ? r : l) += (k & 2) ? -lp_[k] : lp_[k];
        }
        for (int h = 1; h < LINES; h *= 2)   // every line into every other (a Hadamard mix: no energy made or lost)
            for (int a = 0; a < LINES; a += h * 2)
                for (int b = a; b < a + h; ++b) { const float p = x[b], q = x[b + h]; x[b] = p + q; x[b + h] = p - q; }
        for (int k = 0; k < LINES; ++k) line_[k][at_ % LINE_MAX] = x[k] * 0.35355339f + in[k & 1] * 0.5f + 1e-18f;
        out[i * 2] += tap_lp_[0] + l;
        out[i * 2 + 1] += tap_lp_[1] + r;
    }
}

void Mixer::limit(float* out, int n) {
    float sum = 0;
    for (float b : box_) sum += b;
    const float back = 1.0f - std::exp(-1.0f / (0.11f * RATE));
    for (int i = 0; i < n; ++i, ++now_) {
        const float peak = std::max(std::fabs(out[i * 2]), std::fabs(out[i * 2 + 1])), need = peak > CEILING ? CEILING / peak : 1.0f;
        while (low_tail_ != low_head_ && low_[(low_tail_ - 1) % LOOK].g >= need) --low_tail_;
        low_[low_tail_++ % LOOK] = {need, now_};
        while (now_ - low_[low_head_ % LOOK].at >= unsigned(LOOK)) ++low_head_;
        env_ = std::min(low_[low_head_ % LOOK].g, env_ + (1.0f - env_) * back);
        const unsigned k = now_ % LOOK;
        sum += env_ - box_[k];
        box_[k] = env_;
        const float g = sum / float(LOOK);
        worst_gain_ = std::min(worst_gain_, g);
        const float l = out[i * 2], r = out[i * 2 + 1];
        const unsigned old = (now_ + 1) % LOOK;   // (written LOOK - 1 frames ago)
        late_[k][0] = l;
        late_[k][1] = r;
        out[i * 2] = std::clamp(late_[old][0] * g, -CEILING, CEILING);
        out[i * 2 + 1] = std::clamp(late_[old][1] * g, -CEILING, CEILING);
    }
}

void Mixer::mix(float* stereo, int frames) {
    for (unsigned t = tail_.load(std::memory_order_relaxed), h = head_.load(std::memory_order_acquire); t != h; ++t) {
        take(notes_[t % NOTES]);
        tail_.store(t + 1, std::memory_order_release);
    }
    while (frames > 0) {
        const int n = std::min(frames, BLOCK);
        std::memset(bus_, 0, sizeof bus_);
        std::memset(send_, 0, sizeof send_);
        int on = 0;
        for (Voice& v : v_)
            if (v.on) { render(v, n); ++on; }
        playing_.store(on, std::memory_order_relaxed);
        for (Deck& d : deck_) {
            if (!d.clip) continue;
            float* b = bus_[int(Bus::Ambience)];
            const bool two = d.clip->channels == 2;
            const double step = double(d.clip->rate) / RATE;
            for (int i = 0; i < n; ++i) {
                d.gain += d.step;
                if (d.step > 0 ? d.gain >= d.target : d.gain <= d.target) { d.gain = d.target; d.step = 0; }
                const float l = sample(*d.clip, d.pos, 0, true), r = two ? sample(*d.clip, d.pos, 1, true) : l;
                b[i * 2] += l * d.gain;
                b[i * 2 + 1] += r * d.gain;
                if ((d.pos += step) >= d.clip->frames()) d.pos -= d.clip->frames();
            }
            if (d.gain <= 0 && d.target <= 0) d.clip = nullptr;
        }
        for (int b = 0; b < BUSES; ++b) {
            Duck& d = duck_[b];
            const float from = d.now;
            if (d.hold > 0) { d.hold -= float(n) / RATE; d.now = std::min(d.now, d.depth); }
            else if (d.now < 1) { d.now += (1.0f - d.now) * (1.0f - std::exp(-float(n) / (d.release * 0.4f * RATE))); if (d.now > 0.999f) d.now = d.depth = 1; }
            const float step = (d.now - from) / float(n);
            float g = from;
            const bool gun = b == int(Bus::Weapon);
            for (int i = 0; i < n; ++i) {
                g += step;
                const float l = bus_[b][i * 2] * g, r = bus_[b][i * 2 + 1] * g;
                stereo[i * 2] = (b ? stereo[i * 2] : 0.0f) + (gun ? warm(l) : l);
                stereo[i * 2 + 1] = (b ? stereo[i * 2 + 1] : 0.0f) + (gun ? warm(r) : r);
            }
        }
        reverb(stereo, n);
        limit(stereo, n);
        stereo += n * 2;
        frames -= n;
    }
}

}  // namespace dw::mix
