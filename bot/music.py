"""Original background music + tap sounds for Tapsolutely Reels.

Everything is synthesized here, so there are no licensing issues.
make_track(seconds, hits, seed, path): upbeat 4-chord loop (drums, bass, chords, pluck)
with a bright "tap" chime at each time in `hits` (slide changes). Writes 44.1 kHz stereo WAV.
"""
import hashlib
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, lfilter

SR = 44100
KEYS = {"C": 60, "D": 62, "Eb": 63, "F": 65, "G": 67, "A": 57}
PROGS = [[0, 7, 9, 5], [9, 5, 0, 7], [0, 9, 5, 7], [5, 0, 7, 9]]  # I-V-vi-IV and friends (root offsets)
MINOR = {9}


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def env(n, a=0.005, d=0.2, s=0.0, r=0.05):
    t = np.arange(n) / SR
    e = np.where(t < a, t / a, np.maximum(s, 1 - (t - a) / d * (1 - s)))
    rel = int(r * SR)
    if rel and n > rel:
        e[-rel:] *= np.linspace(1, 0, rel)
    return np.clip(e, 0, 1)


def lp(x, cut):
    b, a = butter(2, cut / (SR / 2))
    return lfilter(b, a, x)


def hp(x, cut):
    b, a = butter(2, cut / (SR / 2), btype="high")
    return lfilter(b, a, x)


def add(buf, start, sig):
    i = int(start * SR)
    if i >= len(buf):
        return
    j = min(len(buf), i + len(sig))
    buf[i:j] += sig[: j - i]


def saw(f, n, det=0.0):
    t = np.arange(n) / SR
    out = 0
    for d in (-det, 0, det):
        ph = (t * f * (1 + d)) % 1.0
        out = out + (2 * ph - 1)
    return out / 3


def tri(f, n):
    t = np.arange(n) / SR
    return 2 * np.abs(2 * ((t * f) % 1.0) - 1) - 1


def kick(n=int(0.35 * SR)):
    t = np.arange(n) / SR
    f = 50 + 90 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)


def snare(rng, n=int(0.22 * SR)):
    t = np.arange(n) / SR
    noise = lp(hp(rng.standard_normal(n), 1800), 6500) * np.exp(-t * 22)
    body = np.sin(2 * np.pi * 190 * t) * np.exp(-t * 25)
    return 0.6 * noise + 0.5 * body


def hat(rng, n=int(0.06 * SR)):
    t = np.arange(n) / SR
    return hp(rng.standard_normal(n), 7000) * np.exp(-t * 70)


def chime(n=int(0.9 * SR)):
    t = np.arange(n) / SR
    s = 0
    for f, a in ((1568, 1.0), (2093, 0.6), (3136, 0.3)):  # G6 C7 G7: bright "tap-check"
        s = s + a * np.sin(2 * np.pi * f * t) * np.exp(-t * (6 + f / 900))
    click = np.exp(-t * 400) * np.sin(2 * np.pi * 4000 * t)
    return 0.5 * s + 0.3 * click


def make_track(seconds, hits=(), seed="tap", path="music.wav"):
    h = int(hashlib.md5(seed.encode()).hexdigest(), 16)
    rng = np.random.default_rng(h % 2**32)
    key = list(KEYS.values())[h % len(KEYS)]
    prog = PROGS[(h // 7) % len(PROGS)]
    bpm = [104, 110, 116, 120][(h // 13) % 4]
    beat = 60 / bpm
    n = int((seconds + 1.5) * SR)
    drums, bass, pad, pluck, fx = (np.zeros(n) for _ in range(5))

    bars = int(seconds / (4 * beat)) + 2
    for bar in range(bars):
        root = key + prog[bar % 4]
        minor = prog[bar % 4] in MINOR
        triad = [root, root + (3 if minor else 4), root + 7]
        t0 = bar * 4 * beat
        # drums: four-on-the-floor-ish pop groove
        for b in range(4):
            add(drums, t0 + b * beat, kick() * (1.0 if b in (0, 2) else 0.75))
            if b in (1, 3):
                add(drums, t0 + b * beat, snare(rng) * 0.32)
            for e in (0, 0.5):
                add(drums, t0 + (b + e) * beat, hat(rng) * (0.22 if e else 0.14))
        # bass: root eighths with an octave bounce
        for k in range(8):
            m = root - 24 + (12 if k in (3, 7) else 0)
            ln = int(beat * 0.45 * SR)
            add(bass, t0 + k * beat / 2, lp(saw(hz(m), ln, 0.002), 900) * env(ln, 0.003, 0.3, 0.5, 0.03))
        # pad chords: whole bar, soft
        ln = int(4 * beat * SR)
        chord = sum(saw(hz(m), ln, 0.004) for m in triad) / 3
        add(pad, t0, lp(chord, 2200) * env(ln, 0.25, 1.0, 0.7, 0.3))
        # pluck arpeggio, 16ths up/down the triad an octave up
        pattern = [0, 1, 2, 1, 0, 2, 1, 2]
        for k in range(8):
            m = triad[pattern[k]] + 12
            ln = int(0.25 * SR)
            add(pluck, t0 + k * beat / 2, tri(hz(m), ln) * env(ln, 0.002, 0.18, 0.0, 0.02))

    for t in hits:
        add(fx, t, chime())
    add(fx, 0.05, chime() * 0.8)

    def echo(x, d=0.18, fb=0.35, mix=0.25):
        y = x.copy()
        k = int(d * SR)
        for i in range(1, 4):
            y[k * i:] += x[:-k * i] * (fb ** i) * mix / 0.35
        return y

    L = 0.9 * drums + 0.75 * bass + 0.32 * pad + 0.28 * echo(pluck) + 0.85 * echo(fx, 0.12)
    R = 0.9 * drums + 0.75 * bass + 0.32 * pad + 0.28 * echo(pluck, 0.24) + 0.85 * echo(fx, 0.15)
    mix = np.stack([L, R], 1)[: int(seconds * SR)]
    fade = int(min(1.2, seconds / 4) * SR)
    mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
    mix[: int(0.02 * SR)] *= np.linspace(0, 1, int(0.02 * SR))[:, None]
    mix = np.tanh(mix / (np.max(np.abs(mix)) + 1e-9) * 1.2) * 0.89
    wavfile.write(path, SR, (mix * 32767).astype(np.int16))
    return path


if __name__ == "__main__":
    import sys
    make_track(float(sys.argv[1]), [2.2, 4.4, 6.6], sys.argv[2] if len(sys.argv) > 2 else "tap", "music_test.wav")
