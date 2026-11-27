# -*- coding: utf-8 -*-
"""主构建：伴奏 + TTS人声 → 混音母带 → MP3 + LRC"""
import asyncio, os, sys, time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from spec import SR, SECTIONS, SONG_TITLE, VOICES
from instrumental import build_instrumental, fftconv, lowpass, highpass, bandpass
from vocals import build_all_vocals, CLIP_DIR

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = ROOT
HP_K = None


def vocal_chain(pcm, gain=1.0):
    """人声链路：高通 → 存在感 → 软压缩"""
    x = np.asarray(pcm, dtype=np.float64)
    x = highpass(x, 95)
    x = x + 0.18 * (x - lowpass(x, 3200))  # 高频存在感
    x = np.tanh(x * 1.35) / 1.35           # 软压缩
    return x * gain


STYLE_GAIN = {"rap": 1.38, "rap2": 1.28, "chorus": 1.05, "chorus2": 0.98,
              "hook": 1.12, "eng": 0.72, "tag": 0.9}
STYLE_SEND = {"rap": 0.10, "rap2": 0.12, "chorus": 0.26, "chorus2": 0.30,
              "hook": 0.34, "eng": 0.16, "tag": 0.30}


def build_vocal_stereo(sections, vocal_map, total_len):
    """立体声人声：主唱居中 + 和声变体 L/R 展开"""
    vl = np.zeros(total_len)
    vr = np.zeros(total_len)
    send = np.zeros(total_len)
    for sec in sections:
        for i, (off, text, style) in enumerate(sec["lines"]):
            takes = vocal_map.get((sec["name"], i), {})
            if not takes:
                continue
            t0 = sec["start"] + off
            lead_pcm, _ = takes.get(0, (None, 0))
            if lead_pcm is None:
                continue
            g = STYLE_GAIN[style]
            lead = vocal_chain(lead_pcm, g)
            i0 = int(t0 * SR)
            n = min(len(lead), len(vl) - i0)
            if n <= 0:
                continue
            vl[i0: i0 + n] += lead[:n] * 0.72
            vr[i0: i0 + n] += lead[:n] * 0.72
            send[i0: i0 + n] += lead[:n] * STYLE_SEND[style]
            # 和声变体：左右展开
            for var, (pan, dly_ms, gg) in {1: (-0.85, 16, 0.36), -1: (0.85, 24, 0.36)}.items():
                if var in takes:
                    pcmv, _ = takes[var]
                    v = vocal_chain(pcmv, g * gg)
                    tv = int((t0 + dly_ms / 1000.0) * SR)
                    nv = min(len(v), len(vl) - tv)
                    if nv <= 0:
                        continue
                    # pan: -0.85 → 左声道重
                    wl = (1 - pan) / 2 * 1.8
                    wr = (1 + pan) / 2 * 1.8
                    vl[tv: tv + nv] += v[:nv] * wl
                    vr[tv: tv + nv] += v[:nv] * wr
                    send[tv: tv + nv] += v[:nv] * 0.5
            # 说唱句的立体声双影（延迟拷贝）
            if style in ("rap", "rap2"):
                tv = int((t0 + 0.019) * SR)
                nd = min(len(lead), len(vl) - tv)
                if nd > 0:
                    vl[tv: tv + nd] += lead[:nd] * 0.20
                    vr[tv: tv + nd] += lead[:nd] * 0.12
    return vl, vr, send


def make_reverb_ir(dur=2.2, decay=0.24, tone=5200, seed=7):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    ir = rng.standard_normal(n) * np.exp(-np.arange(n) / (decay * SR))
    ir = lowpass(ir, tone)
    ir[: int(0.02 * SR)] *= np.linspace(0, 1, int(0.02 * SR))
    return ir / (np.sqrt(np.sum(ir ** 2)) + 1e-12)  # 能量归一化


def master(mixl, mixr, fade_out=2.5):
    peak = max(np.abs(mixl).max(), np.abs(mixr).max())
    if peak > 0:
        mixl, mixr = mixl / peak * 0.95, mixr / peak * 0.95
    mixl, mixr = np.tanh(mixl * 1.25) / 1.25, np.tanh(mixr * 1.25) / 1.25
    nf = int(fade_out * SR)
    mixl[-nf:] *= np.linspace(1, 0, nf) ** 1.5
    mixr[-nf:] *= np.linspace(1, 0, nf) ** 1.5
    return mixl, mixr


def write_mp3(path, l, r, bitrate=320):
    import lameenc
    enc = lameenc.Encoder()
    enc.set_bit_rate(bitrate)
    enc.set_in_sample_rate(SR)
    enc.set_channels(2)
    enc.set_quality(2)
    pcm = np.empty(len(l) * 2, dtype=np.int16)
    pcm[0::2] = np.clip(l * 32767, -32768, 32767).astype(np.int16)
    pcm[1::2] = np.clip(r * 32767, -32768, 32767).astype(np.int16)
    data = enc.encode(pcm.tobytes())
    data += enc.flush()
    with open(path, "wb") as f:
        f.write(bytes(data))
    return os.path.getsize(path)


def fmt_lrc_time(t):
    m = int(t // 60)
    s = t - m * 60
    return f"{m:02d}:{s:05.2f}"


def write_lrc(path, sections):
    lines = [f"[ti:{SONG_TITLE}]", "[ar:硬装训练营改编（TTS演绎）]", "[offset:0]"]
    for sec in sections:
        for off, text, _ in sec["lines"]:
            lines.append(f"[{fmt_lrc_time(sec['start'] + off)}]{text}")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


async def main():
    t0 = time.time()
    total_dur = max(s["start"] + s["dur"] for s in SECTIONS) + 2.0
    n_total = int(total_dur * SR)
    print(f"[1/4] 合成原创伴奏 ... 总时长 {total_dur:.1f}s")
    inst_l, inst_r = build_instrumental(SECTIONS, total_dur)
    print(f"      伴奏完成 ({time.time()-t0:.0f}s)")

    print("[2/4] TTS 生成多声部人声（并行 + 自动调速）...")
    vocal_map = await build_all_vocals(SECTIONS)
    n_clips = len(os.listdir(CLIP_DIR))
    print(f"      人声完成：{n_clips} 个片段 ({time.time()-t0:.0f}s)")

    print("[3/4] 混音与母带 ...")
    vl, vr, send = build_vocal_stereo(SECTIONS, vocal_map, n_total)
    reverb = make_reverb_ir()
    rvl = fftconv(send, reverb) * 0.5
    rvr = fftconv(send, np.roll(reverb, 137)) * 0.5

    # ---- stem 电平对齐：伴奏 RMS→0.12，人声比伴奏高约 5.3dB
    def stem_rms(x):
        return float(np.sqrt(np.mean(x ** 2)))
    inst_rms = (stem_rms(inst_l) + stem_rms(inst_r)) / 2
    voc_rms = (stem_rms(vl) + stem_rms(vr)) / 2
    inst_l *= 0.12 / max(inst_rms, 1e-9)
    inst_r *= 0.12 / max(inst_rms, 1e-9)
    vs = 0.22 / max(voc_rms, 1e-9)
    vl *= vs
    vr *= vs
    rvl *= vs
    rvr *= vs
    print(f"      电平对齐：伴奏×{0.12/max(inst_rms,1e-9):.4f}  人声×{vs:.4f}")

    mixl = inst_l[:n_total] + vl + rvl[:n_total]
    mixr = inst_r[:n_total] + vr + rvr[:n_total]
    mixl, mixr = master(mixl, mixr)
    print(f"      混音完成 ({time.time()-t0:.0f}s)")

    print("[4/4] 导出 MP3 / LRC ...")
    mp3 = os.path.join(OUT_DIR, "my_sky_adapted.mp3")
    size = write_mp3(mp3, mixl, mixr)
    write_lrc(os.path.join(OUT_DIR, "my_sky_adapted.lrc"), SECTIONS)
    rms = float(np.sqrt(np.mean(mixl ** 2)))
    print(f"      OK: {mp3} ({size/1e6:.1f} MB, RMS={rms:.3f})")
    print(f"总耗时 {time.time()-t0:.0f}s")


if __name__ == "__main__":
    asyncio.run(main())
