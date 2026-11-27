# -*- coding: utf-8 -*-
"""TTS 多声部人声生成：自动调速对齐节拍槽位 + 副歌和声双轨"""
import asyncio, os, re
import numpy as np
import edge_tts
import miniaudio
from spec import SR, VOICES

CLIP_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "clips")
os.makedirs(CLIP_DIR, exist_ok=True)
SEM = asyncio.Semaphore(5)


def _clean(text):
    return re.sub(r"\s+", "_", text.strip())[:40]


async def _tts(text, voice, rate, pitch, path, retries=3):
    for attempt in range(retries):
        try:
            async with SEM:
                c = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch)
                await c.save(path)
            if os.path.getsize(path) > 1200:
                return
        except Exception as e:
            if attempt == retries - 1:
                raise
            await asyncio.sleep(1.5 * (attempt + 1))


def _decode(path):
    d = miniaudio.decode_file(path)
    arr = np.array(d.samples, dtype=np.float64)
    if d.nchannels == 2:
        arr = arr.reshape(-1, 2).mean(axis=1)
    sr = d.sample_rate
    if sr != SR:
        n_out = int(len(arr) * SR / sr)
        idx = np.linspace(0, len(arr) - 1, n_out)
        arr = np.interp(idx, np.arange(len(arr)), arr)
    peak = np.abs(arr).max()
    if peak > 0:
        arr = arr / peak * 0.92
    return arr


async def gen_line_clip(text, style, variation=0):
    """合成一句人声，按槽位自动调速。返回 (pcm, duration_s)"""
    voice, base_rate, base_pitch = VOICES[style]
    rate = base_rate
    pitch = base_pitch
    if variation:  # 和声变体：轻微的音高/语速差异
        pitch = _shift_hz(base_pitch, 4 * variation)
        rate = _shift_rate(base_rate, 1.5 * variation)
    key = f"{_clean(text)}__{style}__{rate}__{pitch}__v{variation}"
    path = os.path.join(CLIP_DIR, key + ".mp3")
    if not os.path.exists(path):
        await _tts(text, voice, rate, pitch, path)
    pcm = _decode(path)
    dur = len(pcm) / SR
    return pcm, dur


def _shift_hz(p, delta):
    m = re.match(r"([+-]?\d+)Hz", p)
    return f"{int(m.group(1)) + int(delta):+d}Hz"


def _shift_rate(p, delta_pct):
    m = re.match(r"([+-]?\d+)%", p)
    return f"{int(m.group(1)) + int(round(delta_pct)):+d}%"


async def fit_line(text, style, slot, lead=True):
    """槽位自适应：先按基准语速合成，超时则按比例加速重合成"""
    pcm, d0 = await gen_line_clip(text, style)
    if not lead:
        return pcm, d0
    target = slot * 0.92
    if d0 <= target or slot <= 0:
        return pcm, d0
    base_rate = VOICES[style][1]
    cur_pct = int(re.match(r"([+-]?\d+)%", base_rate).group(1))
    needed = d0 / target
    new_pct = int(np.clip(round(cur_pct + (needed - 1) * 100), -35, 95))
    voice, _, pitch = VOICES[style]
    path = os.path.join(
        CLIP_DIR, f"{_clean(text)}__{style}__{new_pct:+d}%__{pitch}__v0.mp3"
    )
    if not os.path.exists(path):
        await _tts(text, voice, f"{new_pct:+d}%", pitch, path)
    pcm2 = _decode(path)
    return pcm2, len(pcm2) / SR


async def build_all_vocals(sections):
    """为每句生成 {take: pcm}；副歌/钩子句生成 L/R 和声变体"""
    jobs = []  # (sec, idx, text, style, slot, variation, lead)
    for sec in sections:
        lines = sec["lines"]
        for i, (off, text, style) in enumerate(lines):
            slot = lines[i + 1][0] - off if i + 1 < len(lines) else max(1.2, sec["dur"] - off - 0.4)
            harmony = style in ("chorus", "chorus2", "hook")
            jobs.append((sec, i, off, text, style, slot, 0, True))
            if harmony:
                jobs.append((sec, i, off, text, style, slot, +1, False))
                jobs.append((sec, i, off, text, style, slot, -1, False))

    async def run(j):
        sec, i, off, text, style, slot, var, lead = j
        pcm, dur = await fit_line(text, style, slot, lead)
        return (sec["name"], i, var, pcm, dur)

    results = await asyncio.gather(*[run(j) for j in jobs])
    out = {}
    for name, i, var, pcm, dur in results:
        out.setdefault((name, i), {})[var] = (pcm, dur)
    return out
