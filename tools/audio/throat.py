# damned_waters/tools/audio/throat.py
# Purpose: a throat, as physics: two vocal folds that no longer match (Steinecke and Herzel's two-mass
# model: a healthy pair sings, a swollen, lopsided pair rattles, drops an octave, falls into chaos: the
# sound of a growl), pushed by the lungs through a pipe of flesh whose width changes from the glottis to
# the lips (a Kelly-Lochbaum waveguide: the vowel is the pipe's shape), with water lying in it. The
# water doesn't bubble: it closes the pipe and is blown open again, unevenly, a dozen to thirty times a
# second, which is what a gargle is. No recording, no note, no vibrato.
#
# ELI5: a deflating balloon with its neck pinched crooked, blown through a wet drainpipe that somebody
# keeps squeezing.
from __future__ import annotations

import numpy as np
from numba import njit

import dsp
from dsp import SR, n_of

N = 44   # sections of the pipe, glottis to lips


@njit(cache=True)
def _folds(ps, q, speed, k_scale, rest, seed_x):
    """The folds, one side mistuned by q. Time runs `speed` times as fast (that's the pitch). Returns the flow."""
    m1, m2, r1, r2, k1, k2, kc, d1, L, rho = 0.125, 0.025, 0.02, 0.02, 0.08, 0.008, 0.025, 0.25, 1.4, 0.00113
    c1, c2 = 3 * k1, 3 * k2
    x = np.zeros(8)          # x1l v1l x2l v2l x1r v1r x2r v2r
    x[0] = 0.01 * seed_x
    x[2] = 0.01
    x[4] = 0.012
    x[6] = 0.008
    n = len(ps)
    flow = np.empty(n)
    area = np.empty(n)
    sub = 4
    for i in range(n):
        dt = 1000.0 / 44100.0 * speed[i] / sub
        p = ps[i]
        Q = q[i]
        ks = k_scale[i]
        a0 = rest[i]
        for _ in range(sub):
            a1 = a0 + L * (x[0] + x[4])
            a2 = a0 + L * (x[2] + x[6])
            lo = min(a1, a2)
            amin = lo if lo > 0 else 0.0
            if a1 > 0:
                p1 = p * (1 - (amin / a1) ** 2) if amin > 0 else p
            else:
                p1 = 0.0
            hit1 = -a1 / (2 * L) if a1 < 0 else 0.0
            hit2 = -a2 / (2 * L) if a2 < 0 else 0.0
            for s in range(2):
                o = s * 4
                Qs = 1.0 if s == 0 else Q
                mm1, mm2 = m1 / Qs, m2 / Qs
                kk1, kk2, kkc = k1 * Qs * ks, k2 * Qs * ks, kc * Qs * ks
                f1 = L * d1 * p1 - r1 * x[o + 1] - kk1 * x[o] + c1 * Qs * hit1 - kkc * (x[o] - x[o + 2])
                f2 = -r2 * x[o + 3] - kk2 * x[o + 2] + c2 * Qs * hit2 - kkc * (x[o + 2] - x[o])
                x[o + 1] += dt * f1 / mm1
                x[o + 3] += dt * f2 / mm2
                x[o] += dt * x[o + 1]
                x[o + 2] += dt * x[o + 3]
                for j in (o, o + 2):
                    if x[j] > 1.0:
                        x[j] = 1.0
                    elif x[j] < -1.0:
                        x[j] = -1.0
        a1 = a0 + L * (x[0] + x[4])
        a2 = a0 + L * (x[2] + x[6])
        amin = max(0.0, min(a1, a2))
        area[i] = amin
        flow[i] = np.sqrt(2 * max(p, 0.0) / rho) * amin
    return flow, area


@njit(cache=True)
def _pipe(src, breath, shape_a, shape_b, mix, gate, pop, noise, nose, fade, lip):
    """The pipe: waves going both ways through N sections; `gate` squeezes it where the water lies."""
    n = len(src)
    R = np.zeros(N)
    L = np.zeros(N)
    nR = np.zeros(28)
    nL = np.zeros(28)
    A = np.empty(N)
    nA = np.empty(28)
    for i in range(28):
        t = 2.0 * i / 28
        d = 0.4 + 1.6 * t if t < 1 else 0.5 + 1.5 * (2 - t)
        nA[i] = min(d, 1.9) ** 2
    out = np.empty(n)
    vel = 17          # where the nose joins
    pool = 11         # where the water lies
    lf = 0.0
    prev = 0.0
    for i in range(n):
        m = mix[i]
        for k in range(N):
            A[k] = shape_a[k] * (1 - m) + shape_b[k] * m
        g = gate[i]
        for k in range(pool - 3, pool + 4):
            w = 1 - abs(k - pool) / 4.0
            A[k] = max(0.004, A[k] * (1 - w * g))
        nA[0] = nose[i]
        o = 0.0
        # the hiss at the tightest place, and the pop of the water letting go, go in where they happen
        tight = 4.0 * (1.0 / (1.0 + 6 * A[pool])) * breath[i]
        for step in range(2):
            R[pool + 1] += (noise[2 * i + step] * tight * 0.5 + pop[i] * 0.5)
            L[pool + 1] += (noise[2 * i + step] * tight * 0.5 + pop[i] * 0.5)
            jr = np.empty(N + 1)
            jl = np.empty(N + 1)
            s = prev + (src[i] - prev) * (0.5 if step == 0 else 1.0)
            jr[0] = L[0] * 0.72 + s
            jl[N] = R[N - 1] * lip[i]
            for k in range(1, N):
                r = (A[k - 1] - A[k]) / (A[k - 1] + A[k] + 1e-9)
                w = r * (R[k - 1] + L[k])
                jr[k] = R[k - 1] - w
                jl[k] = L[k] + w
            # three pipes meet: throat, mouth, nose
            tot = A[vel - 1] + A[vel] + nA[0]
            rl = (2 * A[vel - 1] - tot) / tot
            rr = (2 * A[vel] - tot) / tot
            rn = (2 * nA[0] - tot) / tot
            jl[vel] = rl * R[vel - 1] + (1 + rl) * (nL[0] + L[vel])
            jr[vel] = rr * L[vel] + (1 + rr) * (R[vel - 1] + nL[0])
            njr0 = rn * nL[0] + (1 + rn) * (L[vel] + R[vel - 1])
            for k in range(N):
                R[k] = jr[k] * fade
                L[k] = jl[k + 1] * fade
            nlast = nR[27] * -0.9
            prevr = njr0
            newL = np.empty(28)
            newR = np.empty(28)
            newR[0] = prevr
            for k in range(1, 28):
                r = (nA[k - 1] - nA[k]) / (nA[k - 1] + nA[k])
                w = r * (nR[k - 1] + nL[k])
                newR[k] = nR[k - 1] - w
                newL[k - 1] = nL[k] + w
            newL[27] = nlast
            for k in range(28):
                nR[k] = newR[k] * fade
                nL[k] = newL[k] * fade
            o += R[N - 1] + nR[27] * 0.7
        prev = src[i]
        out[i] = o * 0.5
    return out


def pipe_shape(kind: str) -> np.ndarray:
    """The width of the throat and mouth, glottis to lips (cm across), for a sound a dead mouth can make."""
    k = np.linspace(0, 1, N)

    def through(*pts):
        x, y = zip(*pts)
        return np.interp(k, x, y)
    d = {   # nothing here needs a tongue that works
        "uh": through((0, 0.6), (0.10, 0.9), (0.30, 1.5), (0.55, 1.7), (0.8, 1.6), (1, 1.4)),
        "aah": through((0, 0.6), (0.08, 0.7), (0.25, 0.8), (0.42, 1.1), (0.62, 2.4), (0.85, 2.8), (1, 2.6)),
        "ooh": through((0, 0.6), (0.12, 1.2), (0.32, 1.9), (0.50, 1.2), (0.68, 1.6), (0.88, 1.5), (1, 0.6)),
        "shut": through((0, 0.6), (0.10, 1.1), (0.35, 1.7), (0.60, 1.6), (0.88, 1.3), (0.97, 0.5), (1, 0.28)),
        "growl": through((0, 0.5), (0.05, 0.45), (0.12, 0.42), (0.25, 0.7), (0.45, 1.3), (0.7, 2.0), (0.9, 2.2), (1, 2.0)),
        "retch": through((0, 0.6), (0.10, 1.4), (0.28, 2.0), (0.42, 0.9), (0.55, 0.8), (0.75, 2.2), (0.9, 2.7), (1, 2.4)),
        "eeh": through((0, 0.6), (0.12, 1.7), (0.35, 2.1), (0.55, 1.1), (0.72, 0.75), (0.88, 1.2), (1, 1.6)),
    }[kind]
    return d ** 2


def water_gate(r, sec, depth, rate, uneven=0.45):
    """The fluid shutting the pipe and being blown open: `depth` (0..1) and `rate` (Hz) may change over time.
    Returns how shut it is, moment to moment, and the little burst each time it goes."""
    n = n_of(sec)
    depth = np.broadcast_to(np.asarray(depth, float), (n,))
    rate = np.broadcast_to(np.asarray(rate, float), (n,))
    g = np.zeros(n)
    pop = np.zeros(n)
    i = int(r.uniform(0, SR / rate[0]))
    while i < n - 8:
        gap = SR / max(rate[i], 2.0) * np.exp(r.normal(0, uneven))
        full = depth[i] * r.uniform(0.35, 1.0)
        shut = int(np.clip(gap * r.uniform(0.35, 0.7), 40, 4000))
        m = min(shut, n - i)
        u = np.arange(m) / shut
        close = np.minimum(1, u / 0.45) ** 1.5                 # it oozes shut and flies open
        g[i:i + m] = np.maximum(g[i:i + m], full * close * (u < 0.94) + full * np.clip((1 - u) / 0.06, 0, 1) * (u >= 0.94))
        b = i + m
        if b < n - 60 and full > 0.12:
            k = min(int(SR * r.uniform(0.0012, 0.0045)), n - b)
            pop[b:b + k] += r.standard_normal(k) * np.exp(-np.arange(k) / (k * 0.3)) * full ** 1.5 * r.uniform(0.3, 1.0)
        i += max(int(gap), 30)
    return np.clip(g, 0, 0.995), pop


def _tracks(n, *vs):
    return [np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(v)), v) if np.ndim(v) else np.full(n, float(v)) for v in vs]


def voice(r, sec, f0, push, q=0.62, a="uh", b="aah", open_=0.5, water=0.4, water_rate=17.0, breath=0.35, nose=0.15, size=1.0, tight=1.0, rest=0.05, chest=0.6):
    """One breath through a ruined throat.
    f0: roughly how low (Hz, may change); push: the lungs, 0..1 over time; q: how badly the folds match (1: well,
    0.4: hardly a voice); a, b, open_: two shapes of the pipe and how far it is from one to the other; water, water_rate:
    how much lies in it and how fast it's blown through; breath: the hiss; size: how long the pipe is (1: a man's;
    longer: everything in it lower); chest: what the ribs give off."""
    out = n_of(sec)
    n = int(out / size)                                         # (made short and played slow, or long and played fast)
    push, f0, open_, q, water, water_rate, tight, rest, nose = _tracks(n, push, f0, open_, q, water, water_rate, tight, rest, nose)
    inner = n / SR
    push = push.clip(0)
    f0 = f0 * size * np.exp(dsp.drift(r, inner, 2.5, 0.10)[:n] + dsp.drift(r, inner, 7, 0.06)[:n] + dsp.drift(r, inner, 28, 0.03)[:n])    # nothing about it is steady
    open_ = np.clip(open_ + dsp.drift(r, inner, 3.5, 0.12)[:n], 0, 1)
    q = np.clip(q + dsp.drift(r, inner, 5, 0.06)[:n], 0.32, 1.0)
    flow, area = _folds(0.0165 * push ** 0.8, q, f0 / 118.0, tight, rest, r.uniform(0.5, 1.5))
    top = np.percentile(np.abs(flow), 99) + 1e-9
    d = np.diff(flow, prepend=0) / top
    hiss = r.standard_normal(n) * (area / (np.percentile(area, 99) + 1e-9)).clip(0, 1.5) * push * breath
    src = dsp.lp(d * 5.0, 2600, 1) + dsp.bp(hiss, 350, 3200, 1) * 0.016       # (swollen edges never snap shut: no buzz)
    gate, pop = water_gate(r, inner, water.clip(0, 1) * push.clip(0, 1) ** 0.5, water_rate * size)
    pop = dsp.lp(pop[:n], 2200, 1) * 0.10 * push
    y = _pipe(src, breath * push * 0.012, pipe_shape(a), pipe_shape(b), open_, gate[:n], pop, dsp.lp(r.standard_normal(2 * n), 1800, 1) * 2.2, nose, 0.997, np.full(n, -0.82))
    y = dsp.shelf(dsp.shelf(y, 3200, -6), 210, -7, high=False)
    y = dsp.norm(y) + dsp.norm(dsp.lp(d, 230)) * 0.22 * chest
    y = dsp.pitch(y, 1.0 / size) if size != 1.0 else y
    return np.pad(y, (0, max(0, out - len(y))))[:out] * 0.2


def whisper(r, sec, push, a="uh", b="aah", open_=0.5, water=0.0, water_rate=20.0, lo=350, hi=6500, size=1.0, nose=0.1):
    """Air alone going through it: a gasp, a sigh, the wet drag of a breath in."""
    out = n_of(sec)
    n = int(out / size)
    push, open_, water, water_rate, nose = _tracks(n, push, open_, water, water_rate, nose)
    inner = n / SR
    x = dsp.bp(r.standard_normal(n), lo, hi, 1) * push.clip(0) ** 1.4 * (1 + 0.35 * dsp.drift(r, inner, 40, 1.0)[:n])
    gate, pop = water_gate(r, inner, water * push.clip(0, 1) ** 0.5, water_rate * size)
    y = _pipe(x * 0.2, push.clip(0) * 0.02, pipe_shape(a), pipe_shape(b), np.clip(open_ + dsp.drift(r, inner, 4, 0.1)[:n], 0, 1), gate[:n], dsp.lp(pop[:n], 2500, 1) * 0.12 * push,
              r.standard_normal(2 * n), nose, 0.997, np.full(n, -0.82))
    y = dsp.pitch(y, 1.0 / size) if size != 1.0 else y
    y = dsp.lp(dsp.shelf(y, 2400, -8), 6500, 1)
    return dsp.norm(np.pad(y, (0, max(0, out - len(y))))[:out]) * 0.2


def rattle(r, sec, push, rate=70, lo=170, hi=950):
    """Water low in the lungs: a bed of small wet crackles, thick where the air moves."""
    n = n_of(sec)
    push = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(push)), push).clip(0)
    x = dsp.dust(r, sec, rate * (0.2 + push * 1.2) * (push > 0.02), 0.5)
    y = np.zeros(n)
    for _ in range(3):
        f, d, a = dsp.body(r, 5, lo, hi, 0.0065, 0.0022, -0.3)
        y += dsp.modes(x * (r.random(n) < 0.5), f, d, a)
    return dsp.norm(y) * push ** 0.7 * 0.2
