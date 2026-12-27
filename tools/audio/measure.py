# damned_waters/tools/audio/measure.py
# Purpose: nobody who builds these sounds here can hear them, so they are measured: attack, how bright
# and how low from moment to moment, how long they ring, crest, loudness, clipping, DC and loop seams;
# and drawn as spectrograms, side by side, to be looked at.
#   python3 tools/audio/measure.py numbers game/assets/audio/pistol_*.wav
#   python3 tools/audio/measure.py sheet out.png a.wav b.wav ...        (needs matplotlib)
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from scipy import signal

import dsp


def mono(x):
    return x if x.ndim == 1 else x.mean(axis=1)


def centroid(x, sr, a, b):
    """Where the weight of the spectrum sits (Hz) between a and b seconds."""
    s = x[int(a * sr):max(int(a * sr) + 64, int(b * sr))]
    if len(s) < 64 or np.max(np.abs(s)) < 1e-6:
        return 0.0
    p = np.abs(np.fft.rfft(s * np.hanning(len(s)), max(2048, len(s)))) ** 2
    f = np.fft.rfftfreq(max(2048, len(s)), 1 / sr)
    return float((p * f).sum() / (p.sum() + 1e-20))


def share(x, sr, lo, hi):
    """How much of the energy lies between lo and hi Hz (0..1)."""
    p = np.abs(np.fft.rfft(x)) ** 2
    f = np.fft.rfftfreq(len(x), 1 / sr)
    return float(p[(f >= lo) & (f < hi)].sum() / (p.sum() + 1e-20))


def numbers(x, sr=dsp.SR) -> dict:
    """What a sound measures like. Times in ms from the moment it starts, levels in dB."""
    m = mono(np.asarray(x, float))
    a = np.abs(m)
    pk = a.max() + 1e-12
    start = int(np.argmax(a > pk * 0.05))
    top = int(np.argmax(a >= pk * 0.9))
    env = np.sqrt(signal.fftconvolve(m ** 2, np.ones(int(sr * 0.005)) / (sr * 0.005), "same").clip(0))
    k = int(np.argmax(env))
    fall = np.maximum.accumulate(env[k:][::-1])[::-1]

    def drop(db):
        under = np.flatnonzero(fall < env[k] * 10 ** (-db / 20))
        return float((under[0] if len(under) else len(fall)) / sr * 1000)
    t0 = start / sr
    return {"sec": len(m) / sr, "attack": (top - start) / sr * 1000, "t10": drop(10), "t20": drop(20), "t40": drop(40),
            "peak": 20 * np.log10(pk), "lufs": float(dsp.loudness(x)), "crest": 20 * np.log10(pk / (np.sqrt(np.mean(m[start:start + int(sr * 0.1)] ** 2)) + 1e-12)),
            "c0": centroid(m, sr, t0, t0 + 0.005), "c20": centroid(m, sr, t0 + 0.02, t0 + 0.05), "c100": centroid(m, sr, t0 + 0.1, t0 + 0.2),
            "low": share(m, sr, 20, 120), "mid": share(m, sr, 120, 1000), "high": share(m, sr, 1000, 20000),
            "dc": float(np.mean(m)), "clipped": int((a >= 0.9999).sum())}


def on_a_phone(x, sr=dsp.SR, cut=200.0):
    """What a phone's little speaker leaves of a sound: nothing much under `cut` Hz."""
    return signal.sosfilt(signal.butter(4, cut, "high", fs=sr, output="sos"), x, axis=0)


def weight(x, sr=dsp.SR) -> dict:
    """Does it still weigh something on small speakers? lost: loudness gone with the bottom (LU); chest: how much of
    what's left sits in 150-600 Hz, where the ear hears the note that's missing below (0..1)."""
    p = on_a_phone(x, sr)
    return {"lost": float(dsp.loudness(x) - dsp.loudness(p)), "chest": share(mono(p), sr, 150, 600)}


def line(name, n):
    return (f"{name:26s} {n['sec']:5.2f}s atk {n['attack']:6.2f}ms t10/20/40 {n['t10']:5.0f}/{n['t20']:5.0f}/{n['t40']:5.0f} pk {n['peak']:6.1f} lufs {n['lufs']:6.1f} crest {n['crest']:5.1f} "
            f"centroid {n['c0']:5.0f}>{n['c20']:5.0f}>{n['c100']:5.0f} low/mid/high {n['low']:.2f}/{n['mid']:.2f}/{n['high']:.2f}")


def spec(ax, x, sr, title, top=16000, sec=None, span=75):
    x = mono(x)
    n = 512 if len(x) < sr * 1.2 else 1024
    f, t, p = signal.spectrogram(x, sr, nperseg=n, noverlap=n * 7 // 8, window="hann")
    p = 10 * np.log10(p + 1e-14)
    ax.pcolormesh(t, np.maximum(f, 1), p, vmin=p.max() - span, vmax=p.max(), cmap="magma", shading="nearest", rasterized=True)
    ax.set_yscale("symlog", linthresh=500)
    ax.set_ylim(30, top)
    ax.set_yticks([60, 125, 250, 500, 1000, 2000, 4000, 8000, 16000], ["60", "125", "250", "500", "1k", "2k", "4k", "8k", "16k"], fontsize=6)
    ax.tick_params(axis="x", labelsize=6)
    if sec:
        ax.set_xlim(0, sec)
    ax.set_title(title, fontsize=7)


def sheet(out, files, cols=4, sec=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    rows = (len(files) + cols - 1) // cols
    fig, ax = plt.subplots(rows * 2, cols, figsize=(cols * 3.4, rows * 3.0), height_ratios=[3, 1] * rows, squeeze=False)
    for i in range(rows * cols):
        a, b = ax[i // cols * 2][i % cols], ax[i // cols * 2 + 1][i % cols]
        if i >= len(files):
            a.axis("off"), b.axis("off")
            continue
        x, sr = dsp.read_wav(files[i]) if isinstance(files[i], (str, Path)) else files[i][1:]
        name = Path(files[i]).stem if isinstance(files[i], (str, Path)) else files[i][0]
        spec(a, x, sr, name, sec=sec)
        m = mono(x)
        b.plot(np.arange(len(m)) / sr, m, lw=0.4, color="#333")
        b.set_xlim(0, sec or len(m) / sr)
        b.set_ylim(-1, 1)
        b.tick_params(labelsize=5)
    fig.tight_layout(pad=0.4)
    fig.savefig(out, dpi=110)
    plt.close(fig)


def main():
    if sys.argv[1] == "numbers":
        for f in sys.argv[2:]:
            x, sr = dsp.read_wav(f)
            print(line(Path(f).stem, numbers(x, sr)))
    elif sys.argv[1] == "sheet":
        sheet(sys.argv[2], sys.argv[3:])


if __name__ == "__main__":
    main()
