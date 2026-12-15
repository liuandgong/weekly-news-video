#!/usr/bin/env python3
"""合成一段原创的快讯节奏 BGM（电子鼓 + 贝斯 + 和弦垫底），numpy 纯代码生成，无版权问题。
用法：python3 bgm.py 输出.wav 秒数 [bpm]
"""
import sys, subprocess
import numpy as np

SR = 44100
out, secs = sys.argv[1], float(sys.argv[2])
bpm = float(sys.argv[3]) if len(sys.argv) > 3 else 120
beat = 60 / bpm
n = int(SR * (secs + 1))
rng = np.random.default_rng(7)
mix = np.zeros((n, 2))


def add(sig, t, gain=1.0, pan=0.0):
    i = int(t * SR)
    if i >= n:
        return
    s = sig[: n - i] * gain
    mix[i:i + len(s), 0] += s * (1 - pan) ** 0.5
    mix[i:i + len(s), 1] += s * (1 + pan) ** 0.5


def env(length, a=0.002, d=0.2):
    t = np.arange(int(length * SR)) / SR
    return np.minimum(t / a, 1) * np.exp(-t / d)


def kick():
    t = np.arange(int(0.35 * SR)) / SR
    f = 50 + 110 * np.exp(-t / 0.035)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.16)


def clap():
    e = env(0.25, 0.001, 0.07)
    noise = rng.standard_normal(len(e))
    b = np.convolve(noise, np.ones(4) / 4, "same") - np.convolve(noise, np.ones(40) / 40, "same")
    return b * e


def hat(open_=False):
    e = env(0.18 if open_ else 0.05, 0.0005, 0.06 if open_ else 0.015)
    noise = rng.standard_normal(len(e))
    return (noise - np.convolve(noise, np.ones(6) / 6, "same")) * e


def tone(freq, length, kind="saw", d=0.25, detune=0.0):
    t = np.arange(int(length * SR)) / SR
    if kind == "saw":
        s = 2 * ((t * freq * (1 + detune)) % 1) - 1
    else:
        s = np.sin(2 * np.pi * freq * t)
    return s * env(length, 0.005, d)


def lowpass(x, k):
    return np.convolve(x, np.ones(k) / k, "same")


# A小调 → F → C → G，每和弦一小节（4拍）
chords = [(57, [57, 60, 64]), (53, [53, 57, 60]), (48, [52, 55, 60]), (55, [55, 59, 62])]
hz = lambda m: 440 * 2 ** ((m - 69) / 12)

K, C, H, HO = kick(), clap(), hat(), hat(True)
bars = int(secs / (4 * beat)) + 1
for b in range(bars):
    t0 = b * 4 * beat
    root, notes = chords[b % 4]
    intro = b < 1
    for q in range(4):
        tq = t0 + q * beat
        add(K, tq, 0.9)
        if q in (1, 3) and not intro:
            add(C, tq, 0.35)
        for e8 in range(2):
            add(H if e8 == 0 else HO * 0.6, tq + e8 * beat / 2, 0.12, pan=0.3)
        # 贝斯：八分音符，反拍跳八度
        for e8 in range(2):
            m = root - 24 + (12 if e8 == 1 else 0)
            bs = lowpass(tone(hz(m), beat / 2 * 0.95, "saw", 0.12), 12)
            add(bs, tq + e8 * beat / 2, 0.28)
    # 和弦垫底：每小节一次，长音
    if not intro:
        for m in notes:
            for dt in (-0.004, 0.004):
                pad = lowpass(tone(hz(m), 4 * beat, "saw", 1.6, dt), 30)
                add(pad, t0, 0.045, pan=dt * 100)
    # 每两小节一个小琶音点缀
    if b % 2 == 1 and not intro:
        for k, m in enumerate(notes + [notes[0] + 12]):
            add(tone(hz(m + 12), beat / 2, "sine", 0.18), t0 + 2 * beat + k * beat / 4, 0.12, pan=0.4 - 0.25 * k)

mix = mix[: int(secs * SR)]
fade = int(1.5 * SR)
mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
mix /= np.abs(mix).max() * 1.05
pcm = (mix * 32767).astype("<i2").tobytes()
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "-", out], input=pcm, check=True)
print("✓", out, secs, "s")
