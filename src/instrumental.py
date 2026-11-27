# -*- coding: utf-8 -*-
"""原创风格化伴奏合成引擎（numpy 向量化，无 ffmpeg 依赖）"""
import numpy as np
from spec import BPM, BAR, SR

RNG = np.random.default_rng(20261127)

# ---------------------------------------------------------------- 基础工具
def midi2freq(m):
    return 440.0 * 2 ** ((np.asarray(m, dtype=np.float64) - 69) / 12.0)

def t_axis(dur):
    n = max(1, int(dur * SR))
    return np.arange(n, dtype=np.float64) / SR

def _next_pow2(n):
    p = 1
    while p < n:
        p <<= 1
    return p

def fftconv(x, k, center=True):
    """FFT 线性卷积；center=True 时做零延迟对齐（滤波用）"""
    x = np.asarray(x, dtype=np.float64)
    k = np.asarray(k, dtype=np.float64)
    n = _next_pow2(len(x) + len(k) - 1)
    y = np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(k, n), n)
    y = y[: len(x) + len(k) - 1]
    if center and len(k) > 1:
        c = len(k) // 2
        out = np.zeros_like(x)
        lo, hi = max(0, -c), min(len(x), len(y) - c)
        out[lo:hi] = y[lo + c : hi + c]
        return out
    return y[: len(x)] if len(y) >= len(x) else np.pad(y, (0, len(x) - len(y)))

def _sinc_kernel(fc, klen=1025, kind="lp"):
    fc = min(fc, SR / 2 - 100)
    m = np.arange(klen) - klen // 2
    h = np.sinc(fc / SR * m)
    h *= np.blackman(klen)
    h /= h.sum()
    if kind == "hp":
        d = np.zeros(klen)
        d[klen // 2] = 1.0
        h = d - h
        h /= h.sum() if abs(h.sum()) > 1e-9 else 1.0
    return h

def lowpass(x, fc):
    return fftconv(x, _sinc_kernel(fc, kind="lp"))

def highpass(x, fc):
    return fftconv(x, _sinc_kernel(fc, kind="hp"))

def bandpass(x, lo, hi):
    return highpass(lowpass(x, hi), lo)

def env_exp(dur, tau):
    return np.exp(-t_axis(dur) / tau)

def place(buf, start_s, sig, gain=1.0, pan=0.0):
    """把单声道信号放进立体声缓冲（pan: -1 左 +1 右）"""
    i = int(start_s * SR)
    if i < 0 or i >= len(buf[0]) or sig is None or len(sig) == 0:
        return
    n = min(len(sig), len(buf[0]) - i)
    gl = gain * (0.5 * (1 - pan)) ** 0.5 * 1.414
    gr = gain * (0.5 * (1 + pan)) ** 0.5 * 1.414
    s = np.asarray(sig[:n], dtype=np.float64)
    buf[0][i : i + n] += s * gl
    buf[1][i : i + n] += s * gr

# ---------------------------------------------------------------- 打击乐
def kick():
    t = t_axis(0.32)
    f = 44 + 95 * np.exp(-t / 0.028)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.11)
    click = highpass(RNG.standard_normal(len(t)) * np.exp(-t / 0.004), 2500) * 0.35
    return np.tanh((body * 1.6 + click) * 1.8) * 0.95

def snare():
    t = t_axis(0.22)
    n = bandpass(RNG.standard_normal(len(t)), 200, 6500) * np.exp(-t / 0.09)
    tone = np.sin(2 * np.pi * 190 * t) * np.exp(-t / 0.045) * 0.5
    return np.tanh((n * 1.5 + tone) * 1.6) * 0.8

def clap():
    t = t_axis(0.25)
    sig = np.zeros(len(t))
    for off in (0.0, 0.011, 0.023):
        i = int(off * SR)
        burst = bandpass(RNG.standard_normal(len(t) - i), 800, 5000)
        sig[i:] += burst * np.exp(-t[: len(t) - i] / 0.012)
    sig += bandpass(RNG.standard_normal(len(t)), 900, 4500) * np.exp(-t / 0.10) * 0.8
    return np.tanh(sig * 1.7) * 0.62

def hat(open_=False):
    dur = 0.24 if open_ else 0.05
    t = t_axis(dur)
    n = highpass(RNG.standard_normal(len(t)), 7200) * np.exp(-t / (0.13 if open_ else 0.022))
    return n * (0.5 if open_ else 0.45)

def shaker():
    t = t_axis(0.09)
    return bandpass(RNG.standard_normal(len(t)), 3200, 9500) * np.exp(-t / 0.045) * 0.3

def crash():
    t = t_axis(1.6)
    n = highpass(RNG.standard_normal(len(t)), 2600) * np.exp(-t / 0.55)
    shimmer = np.sin(2 * np.pi * 5200 * t) * np.exp(-t / 0.4) * 0.05
    return (n + shimmer) * 0.4

def riser(dur):
    t = t_axis(dur)
    ramp = (t / dur) ** 2
    n = bandpass(RNG.standard_normal(len(t)), 300, 2400) * ramp * 0.5
    f = 220 * 2 ** (t / dur * 2.4)
    sweep = np.sin(2 * np.pi * np.cumsum(f) / SR) * ramp * 0.28
    return (n + sweep) * 0.9

def sub_drop():
    t = t_axis(1.5)
    f = 30 + 28 * np.exp(-t / 0.35)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.75) * 0.5

# ---------------------------------------------------------------- 乐器
CHORD_TONES = {
    "Am": [57, 60, 64], "F": [53, 57, 60], "C": [48, 52, 55], "G": [55, 59, 62],
    "Em": [52, 55, 59],
}

def bass_note(midi, dur, duck=None):
    t = t_axis(dur)
    f = midi2freq(midi)
    sig = np.sin(2 * np.pi * f * t) + 0.45 * np.sin(2 * np.pi * f * 2 * t) * np.exp(-t / 0.08)
    sig += 0.2 * np.sin(2 * np.pi * f * 0.5 * t)
    e = np.minimum(t / 0.008, 1) * np.exp(-t / (dur * 0.9))
    sig = np.tanh(sig * e * 2.4) / 2.4
    if duck is not None:
        sig *= duck[: len(sig)]
    return sig * 0.85

def pluck(midi, dur):
    t = t_axis(dur)
    f = midi2freq(midi)
    sig = np.zeros(len(t))
    for n, amp in enumerate([1.0, 0.55, 0.34, 0.2, 0.13, 0.08, 0.05], start=1):
        if f * n > SR / 2 - 500:
            break
        sig += amp * np.sin(2 * np.pi * f * n * t + n * 1.9) * np.exp(-t * (4.5 + n * 2.2))
    sig *= np.exp(-t * 2.2)
    return sig * 0.6

def piano(midi, dur):
    t = t_axis(dur)
    f = midi2freq(midi)
    sig = np.zeros(len(t))
    for n, amp in enumerate([1.0, 0.45, 0.22, 0.1, 0.05], start=1):
        if f * n > SR / 2 - 500:
            break
        sig += amp * np.sin(2 * np.pi * f * n * t + 0.7 * n) * np.exp(-t * (2.2 + n * 1.4))
    e = np.minimum(t / 0.01, 1) * np.exp(-t / (dur * 0.7))
    return sig * e * 0.5

def pad_chord(midis, dur):
    t = t_axis(dur)
    sig = np.zeros(len(t))
    for m in midis:
        f = midi2freq(m)
        for det in (0.9965, 1.0, 1.0038):
            ph = 2 * np.pi * np.cumsum(f * det) / SR
            sig += (2 * ((ph / (2 * np.pi)) % 1) - 1) * 0.33
    sig = lowpass(sig, 1150)
    a = min(int(0.35 * SR), len(t))
    e = np.ones(len(t))
    e[:a] = np.linspace(0, 1, a) ** 1.5
    e[-int(0.3 * SR):] *= np.linspace(1, 0, int(0.3 * SR))
    return sig * e * 0.34

def strings_chord(midis, dur, gain=0.2):
    t = t_axis(dur)
    sig = np.zeros(len(t))
    for m in midis:
        f = midi2freq(m + 12)
        ph = 2 * np.pi * np.cumsum(f * 1.002) / SR
        sig += (2 * ((ph / (2 * np.pi)) % 1) - 1) * 0.5
        sig += np.sin(2 * np.pi * f * t) * 0.5
    sig = lowpass(sig, 1900)
    a = min(int(0.6 * SR), len(t))
    e = np.ones(len(t))
    e[:a] = np.linspace(0, 1, a) ** 2
    return sig * e * gain

# ---------------------------------------------------------------- 鼓组模式
def drums_for_style(style, bar_idx, total_bars):
    """返回 [(beat_offset, instrument_fn, gain, pan), ...]"""
    ev = []
    last = bar_idx == total_bars - 1
    if style == "verse":
        ks = [0.0, 2.5] if bar_idx % 4 != 3 else [0.0, 1.5, 2.5]
        ev += [(b, kick, 0.9, 0.0) for b in ks]
        ev += [(1.0, snare, 0.75, 0.05), (3.0, snare, 0.75, -0.05)]
        ev += [(b * 0.5, hat, 0.5 if b % 2 == 0 else 0.32, 0.3) for b in range(8)]
        if bar_idx % 4 == 3:
            ev.append((3.75, hat, 0.55, 0.0))
    elif style == "pop":
        ev += [(b, kick, 0.95, 0.0) for b in range(4)]
        ev += [(1.0, clap, 0.9, 0.1), (3.0, clap, 0.9, -0.1)]
        ev += [(b * 0.5, hat, 0.42, 0.35) for b in range(8)]
        ev += [(0.5, lambda: hat(True), 0.3, -0.25), (2.5, lambda: hat(True), 0.3, -0.25)]
    elif style == "build":
        if bar_idx < 4:
            ev += [(0.0, kick, 0.7, 0.0), (2.0, kick, 0.7, 0.0)]
            ev += [(b * 0.5, hat, 0.3, 0.3) for b in range(8)]
        else:
            ev += [(b, kick, 0.9, 0.0) for b in range(4)]
            ev += [(1.0, clap, 0.8, 0.1), (3.0, clap, 0.8, -0.1)]
            ev += [(b * 0.5, hat, 0.4, 0.35) for b in range(8)]
            if last:
                ev += [(b * 0.25, snare, 0.25 + b * 0.06, 0.0) for b in range(16)]
    elif style == "soft":
        ev += [(1.0, clap, 0.4, 0.1), (3.0, clap, 0.4, -0.1)]
        ev += [(b * 0.25, shaker, 0.5, 0.25) for b in range(16)]
        if last:
            ev += [(3.0, snare, 0.5, 0.0), (3.25, snare, 0.55, 0.0), (3.5, snare, 0.6, 0.0)]
    return ev

# ---------------------------------------------------------------- 全曲渲染
HOOK_RIFF = [  # (二小节内的拍位, midi, 时值拍, 音量) —— A 小调五声，副歌动机
    (0.0, 69, 0.5, 0.5), (0.5, 72, 0.5, 0.5), (1.0, 76, 1.0, 0.6), (2.0, 74, 0.5, 0.45),
    (2.5, 72, 0.5, 0.45), (3.0, 69, 1.0, 0.55), (4.0, 67, 0.5, 0.5), (4.5, 69, 0.5, 0.5),
    (5.0, 72, 1.0, 0.6), (6.0, 69, 0.5, 0.45), (6.5, 67, 0.5, 0.45), (7.0, 64, 1.0, 0.5),
]

def section_bars(sec):
    return max(1, int(np.ceil(sec["dur"] / BAR)))

def section_chords(sec, nbars):
    name = sec["name"]
    base = sec["chords"]
    if name in ("pre1",):
        return (base * 2 + ["C", "G", "Am"])[:nbars]
    if name in ("pre2",):
        return (base * 2 + ["C", "G", "Am", "F", "G"])[:nbars]
    if name == "final":
        return (base * 4 + ["C", "G", "Am", "F"])[:nbars]
    out = []
    while len(out) < nbars:
        out += base
    return out[:nbars]

def build_instrumental(sections, total_dur):
    nbars_total = int(np.ceil(total_dur / BAR)) + 1
    buf = [np.zeros(int(total_dur * SR) + SR, dtype=np.float64) for _ in range(2)]
    duck_gains = {s["name"]: [] for s in sections}

    for sec in sections:
        nbars = section_bars(sec)
        chords = section_chords(sec, nbars)
        style = sec["drums"]
        name = sec["name"]
        hook_from = {"pre1": 8, "pre2": 8, "final": 16}.get(name, 10 ** 9)
        soft_bars = 4 if name == "bridge" else 0

        for b in range(nbars):
            bar_t = sec["start"] + b * BAR
            ch = chords[b]
            tones = CHORD_TONES.get(ch, CHORDS := CHORD_TONES["Am"])
            root = tones[0]
            is_hook = b >= hook_from
            is_soft = b < soft_bars or style == "soft"

            # ---- 鼓组
            dstyle = "soft" if is_soft else style
            if b == soft_bars and name == "bridge":
                pass
            for beat, fn, g, pan in drums_for_style(dstyle, b, nbars):
                place(buf, bar_t + beat * (BAR / 4), fn(), g, pan)

            # ---- 贝斯（8 分音符律动）
            if not is_soft:
                duck = None
                for k, beat in enumerate(np.arange(0, 4, 0.5)):
                    m = root - 24 if beat % 1 == 0 else root - 24
                    if beat == 2.5:
                        m = root - 17  # 五度
                    g = 0.95 if beat % 1 == 0 else 0.62
                    if is_hook:
                        g *= 1.12
                    place(buf, bar_t + beat * (BAR / 4),
                          bass_note(m, (BAR / 4) * 0.92), g, 0.0)
            else:
                place(buf, bar_t, bass_note(root - 24, BAR * 0.95), 0.7, 0.0)

            # ---- 铺底和弦
            place(buf, bar_t, pad_chord(tones, BAR * 1.02), 0.9 if not is_soft else 1.1, 0.0)
            if is_hook or name in ("intro", "hookA"):
                place(buf, bar_t, strings_chord(tones, BAR * 1.05,
                                                0.16 if is_hook else 0.12), 1.0, 0.0)

            # ---- 拨弦琶音 / 钢琴
            if is_hook:
                for k, beat in enumerate(np.arange(0, 4, 0.25)):
                    m = tones[[0, 1, 2, 1][k % 4]] + (12 if k % 8 >= 4 else 0)
                    place(buf, bar_t + beat * (BAR / 4), pluck(m, 0.28),
                          0.5 if k % 2 else 0.62, 0.4 if k % 2 else -0.4)
                riff_half = HOOK_RIFF if b % 2 == 0 else [(bt - 4, m, d, g) for bt, m, d, g in HOOK_RIFF if bt >= 4]
                for beat, m, durb, g in riff_half:
                    if 0 <= beat < 4:
                        place(buf, bar_t + beat * (BAR / 4), piano(m, durb * (BAR / 4) * 1.3), g, 0.15)
            elif style in ("verse", "build") and not is_soft:
                for beat, idx in [(0.0, 0), (1.5, 2), (2.0, 0), (3.5, 1)]:
                    place(buf, bar_t + beat * (BAR / 4), pluck(tones[idx] + 12, 0.3),
                          0.4, 0.45 if idx % 2 else -0.45)
                if b % 2 == 0:
                    place(buf, bar_t, piano(tones[2] + 12, BAR * 0.8), 0.28, 0.2)
            else:
                for beat, idx in [(0.0, 0), (2.0, 2)]:
                    place(buf, bar_t + beat * (BAR / 4), pluck(tones[idx] + 12, 0.4), 0.35, 0.3)

        # ---- 段落过渡：镲 + 过门
        if sec["name"] in ("hookA", "verse", "pre1", "pre2", "final"):
            place(buf, sec["start"], crash(), 0.85, 0.0)
        if sec["name"] in ("pre1", "pre2", "final", "verse"):
            place(buf, sec["start"] - BAR * 1.0, riser(BAR * 0.98), 0.5, 0.0)
            place(buf, sec["start"] - BAR * 0.5, riser(BAR * 0.49), 0.4, 0.0)
        if sec["name"] in ("intro",):
            place(buf, sec["start"] + BAR * 7, riser(BAR * 0.98), 0.55, 0.0)

    # ---- 副歌钩子句的 sub drop
    for sec in sections:
        for off, text, v in sec["lines"]:
            if v == "hook":
                place(buf, sec["start"] + off, sub_drop(), 0.9, 0.0)
                place(buf, sec["start"] + off - 0.02, crash(), 0.7, 0.0)

    # ---- 轻混响（伴奏总线）
    ir_len = int(1.1 * SR)
    ir = RNG.standard_normal(ir_len) * np.exp(-np.arange(ir_len) / (0.22 * SR))
    ir = lowpass(ir, 4200)
    ir /= np.sqrt(np.sum(ir ** 2)) + 1e-12  # 能量归一化（峰值归一化会带来~16x卷积增益）
    wet = [fftconv(c, ir) for c in buf]
    mix = [buf[c] * 0.92 + wet[c] * 0.16 for c in range(2)]
    return mix
