#!/usr/bin/env python3
"""
Synthesize crisp 44.1 kHz 16-bit PCM WAV sound effects & seamless loops for Mulleriya.
"""

import os
import wave
import numpy as np
from scipy.signal import butter, lfilter

SR = 44100


def save_wav(out_dir: str, name: str, samples: np.ndarray, gain: float = 0.85):
    peak = np.max(np.abs(samples)) + 1e-8
    norm = np.clip(samples / peak * gain, -1.0, 1.0)
    pcm = (norm * 32767.0).astype(np.int16)
    with wave.open(os.path.join(out_dir, f"{name}.wav"), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def bp_noise(n: int, lo: float, hi: float, seed: int = 1) -> np.ndarray:
    rng = np.random.default_rng(seed)
    x = rng.normal(0.0, 1.0, n).astype(np.float32)
    b, a = butter(3, [max(0.001, lo / (SR * 0.5)), min(0.99, hi / (SR * 0.5))], btype="band")
    return lfilter(b, a, x)


def lp_noise(n: int, cut: float, seed: int = 1) -> np.ndarray:
    rng = np.random.default_rng(seed)
    x = rng.normal(0.0, 1.0, n).astype(np.float32)
    b, a = butter(3, min(0.99, cut / (SR * 0.5)), btype="low")
    return lfilter(b, a, x)


def gunshot(dur: float, f0: float, f1: float, crack_hi: float, tail_decay: float, seed: int):
    n = int(SR * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    # Ballistic punch sine sweep
    freq = f0 * np.exp(-t * 28.0) + f1
    punch = np.sin(2.0 * np.pi * np.cumsum(freq) / SR) * np.exp(-t * 22.0)
    # Supersonic muzzle blast
    crack = bp_noise(n, 450, crack_hi, seed=seed) * np.exp(-t * 16.0)
    # Distant echo tail
    tail = bp_noise(n, 180, 1800, seed=seed + 10) * np.exp(-t * tail_decay) * 0.45
    # Crisp bolt click at 45ms
    bolt = bp_noise(n, 2500, 6500, seed=seed + 20) * np.exp(-np.abs(t - 0.045) * 180.0) * 0.35
    return punch * 0.8 + crack * 1.1 + tail + bolt


def generate_all(out_dir: str):
    os.makedirs(out_dir, exist_ok=True)

    # Weapons
    save_wav(out_dir, "rifle_shot", gunshot(0.55, 165.0, 48.0, 7500.0, 6.5, 11))
    save_wav(out_dir, "smg_shot", gunshot(0.32, 210.0, 65.0, 8500.0, 11.0, 22))
    save_wav(out_dir, "sniper_shot", gunshot(1.15, 140.0, 34.0, 9000.0, 3.2, 33))
    save_wav(out_dir, "pistol_shot", gunshot(0.36, 230.0, 72.0, 6800.0, 10.0, 44))

    # Reload (mag out + mag in + bolt rack)
    n_rel = int(SR * 1.15)
    t = np.linspace(0, 1.15, n_rel, endpoint=False)
    rel = (
        bp_noise(n_rel, 1200, 4800, 51) * np.exp(-np.abs(t - 0.14) * 90.0) * 0.6
        + bp_noise(n_rel, 900, 3600, 52) * np.exp(-np.abs(t - 0.56) * 85.0) * 0.9
        + bp_noise(n_rel, 1800, 6500, 53) * np.exp(-np.abs(t - 0.88) * 110.0) * 1.0
        + np.sin(2 * np.pi * 320 * t) * np.exp(-np.abs(t - 0.90) * 70.0) * 0.4
    )
    save_wav(out_dir, "reload", rel)

    # Empty click
    n_ec = int(SR * 0.12)
    te = np.linspace(0, 0.12, n_ec, endpoint=False)
    save_wav(out_dir, "empty_click", bp_noise(n_ec, 2200, 7000, 61) * np.exp(-te * 95.0))

    # Hitmarker & Headshot ding
    n_hm = int(SR * 0.10)
    th = np.linspace(0, 0.10, n_hm, endpoint=False)
    save_wav(out_dir, "hitmarker", (np.sin(2 * np.pi * 1650 * th) + bp_noise(n_hm, 3000, 7000, 62) * 0.5) * np.exp(-th * 55.0))

    n_hs = int(SR * 0.24)
    ths = np.linspace(0, 0.24, n_hs, endpoint=False)
    save_wav(out_dir, "headshot", (np.sin(2 * np.pi * 2450 * ths) + 0.6 * np.sin(2 * np.pi * 3680 * ths)) * np.exp(-ths * 18.0))

    # Explosion (grenade / vehicle)
    n_ex = int(SR * 1.45)
    tex = np.linspace(0, 1.45, n_ex, endpoint=False)
    boom = np.sin(2 * np.pi * np.cumsum(90.0 * np.exp(-tex * 6.0) + 26.0) / SR) * np.exp(-tex * 3.8)
    rumble = lp_noise(n_ex, 650, 71) * np.exp(-tex * 2.4)
    debris = bp_noise(n_ex, 900, 4200, 72) * np.exp(-tex * 5.0) * 0.45
    save_wav(out_dir, "explosion", boom * 1.1 + rumble * 1.0 + debris)

    # Footstep on tropical earth
    n_fs = int(SR * 0.16)
    tfs = np.linspace(0, 0.16, n_fs, endpoint=False)
    save_wav(out_dir, "footstep", (lp_noise(n_fs, 480, 81) * 0.8 + bp_noise(n_fs, 900, 3200, 82) * 0.4) * np.exp(-tfs * 34.0))

    # Seamless Loops (2.0s periodic)
    dur_l = 2.0
    nl = int(SR * dur_l)
    tl = np.linspace(0, dur_l, nl, endpoint=False)

    # C-130 Turboprop Engine Loop
    plane = (
        0.55 * np.sin(2 * np.pi * 46.0 * tl)
        + 0.40 * np.sin(2 * np.pi * 92.0 * tl)
        + 0.25 * np.sin(2 * np.pi * 138.0 * tl)
        + lp_noise(nl, 380, 91) * 0.35
    )
    save_wav(out_dir, "plane_engine", plane, gain=0.65)

    # Skydiving Wind Rush
    wind = bp_noise(nl, 240, 1800, 92) * 0.8 + lp_noise(nl, 300, 93) * 0.5
    save_wav(out_dir, "wind_skydive", wind, gain=0.6)

    # Parachute canopy snap
    n_pa = int(SR * 0.65)
    tpa = np.linspace(0, 0.65, n_pa, endpoint=False)
    para = bp_noise(n_pa, 180, 2600, 94) * np.exp(-np.abs(tpa - 0.12) * 14.0) + np.sin(2 * np.pi * 75 * tpa) * np.exp(-tpa * 12.0) * 0.4
    save_wav(out_dir, "parachute_open", para)

    # Tuk-Tuk 2-stroke putter loop & Musical Sri Lankan Horn!
    putter = (
        0.5 * np.sin(2 * np.pi * 34.0 * tl) * (0.6 + 0.4 * np.sin(2 * np.pi * 17.0 * tl))
        + bp_noise(nl, 180, 950, 95) * (0.4 + 0.4 * np.sin(2 * np.pi * 17.0 * tl))
    )
    save_wav(out_dir, "tuktuk_engine", putter, gain=0.6)

    n_hn = int(SR * 0.72)
    thn = np.linspace(0, 0.72, n_hn, endpoint=False)
    env_h = ((thn < 0.14) | ((thn > 0.20) & (thn < 0.34)) | (thn > 0.40)).astype(np.float32)
    horn = (np.sin(2 * np.pi * 523.25 * thn) + 0.8 * np.sin(2 * np.pi * 659.25 * thn) + 0.3 * np.sin(2 * np.pi * 1046.5 * thn)) * env_h
    save_wav(out_dir, "tuktuk_horn", horn, gain=0.75)

    # Bus diesel rumble
    bus = 0.65 * np.sin(2 * np.pi * 28.0 * tl) + 0.4 * np.sin(2 * np.pi * 56.0 * tl) + lp_noise(nl, 260, 96) * 0.45
    save_wav(out_dir, "bus_engine", bus, gain=0.6)

    # Tropical Sri Lankan coastal surf & forest breeze
    surf_mod = 0.55 + 0.45 * np.sin(2 * np.pi * 0.5 * tl)
    amb = lp_noise(nl, 420, 97) * surf_mod * 0.65 + bp_noise(nl, 1800, 4200, 98) * 0.08
    save_wav(out_dir, "tropical_ambience", amb, gain=0.45)

    # UI click, Outpost Capture Fanfare, Invasion Alert
    n_ui = int(SR * 0.06)
    tui = np.linspace(0, 0.06, n_ui, endpoint=False)
    save_wav(out_dir, "ui_click", np.sin(2 * np.pi * 1100 * tui) * np.exp(-tui * 65.0))

    n_cap = int(SR * 1.1)
    tcap = np.linspace(0, 1.1, n_cap, endpoint=False)
    cap = (
        np.sin(2 * np.pi * 523.25 * tcap) * np.exp(-tcap * 2.5)
        + np.sin(2 * np.pi * 659.25 * np.maximum(0, tcap - 0.14)) * (tcap > 0.14) * np.exp(-np.maximum(0, tcap - 0.14) * 2.2)
        + np.sin(2 * np.pi * 783.99 * np.maximum(0, tcap - 0.28)) * (tcap > 0.28) * np.exp(-np.maximum(0, tcap - 0.28) * 1.8)
    )
    save_wav(out_dir, "outpost_capture", cap, gain=0.75)

    n_al = int(SR * 0.85)
    tal = np.linspace(0, 0.85, n_al, endpoint=False)
    al_f = 620.0 + 180.0 * np.sin(2 * np.pi * 6.0 * tal)
    save_wav(out_dir, "alert_raid", np.sin(2 * np.pi * np.cumsum(al_f) / SR) * np.exp(-tal * 1.8), gain=0.7)

    print(f"Generated {len(os.listdir(out_dir))} WAV audio files in {out_dir}")


if __name__ == "__main__":
    generate_all("/www/wwwroot/mulleriya/godot_client/assets/audio")
