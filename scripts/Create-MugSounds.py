"""Generate the original sounds of drinking from the coffee mug.

Run with a Python installation that has NumPy:
  python scripts/Create-MugSounds.py

A sip is air and coffee drawn over the rim: a narrow band of noise that flutters irregularly while its
pitch rises, with small bubbles in it, followed by a soft swallow. An empty mug gives a thin, dry draught
with the last drops crackling in it.
"""
from pathlib import Path
import wave

import numpy as np

RATE = 44100
out = Path(__file__).resolve().parents[1] / 'Assets/MoreScrapItems/Audio'


def smooth_random(rng, count, rate):
    """Random curve between 0 and 1 that changes about `rate` times per second."""
    points = rng.random(int(count / RATE * rate) + 3)
    return np.interp(np.arange(count) / RATE * rate, np.arange(len(points)), points)


def swept_band(noise, centre, q):
    """State-variable band-pass filter whose centre frequency follows a curve."""
    low = band = 0.0
    result = np.empty_like(noise)
    f = 2 * np.sin(np.pi * np.minimum(centre, RATE / 7) / RATE)
    for i, x in enumerate(noise):
        low += f[i] * band
        high = x - low - band / q
        band += f[i] * high
        result[i] = band
    return result / np.sqrt(np.mean(result ** 2))


def envelope(count, attack, release):
    t = np.arange(count) / RATE
    fade_out = np.clip((count / RATE - t) / release, 0, 1)
    return np.sin(np.clip(t / attack, 0, 1) * np.pi / 2) ** 2 * np.sin(fade_out * np.pi / 2) ** 2


def draught(rng, seconds, start, end, flutter):
    count = int(seconds * RATE)
    progress = np.linspace(0, 1, count)
    centre = start * (end / start) ** progress * (.85 + .3 * smooth_random(rng, count, 14))
    noise = rng.normal(size=count)
    air = .75 * swept_band(noise, centre, 2.6) + .3 * swept_band(noise, centre * 2.3, 3.5)
    wobble = smooth_random(rng, count, 34) ** 2.4
    return air * (1 - flutter + flutter * 2.6 * wobble) * envelope(count, .09, .16)


def add_bubbles(rng, signal, amount, first, last, gain):
    for start in np.sort(rng.uniform(first, last, amount)):
        length = rng.uniform(.012, .035)
        t = np.arange(int(length * RATE)) / RATE
        pitch = rng.uniform(480, 1500)
        # A closing bubble rings briefly and rises in pitch.
        ring = np.sin(2 * np.pi * pitch * (t + 9 * t ** 2)) * np.exp(-t * 4.5 / length) * np.minimum(t / .001, 1)
        i = int(start * RATE)
        ring = ring[:len(signal) - i]
        signal[i:i + len(ring)] += ring * gain * rng.uniform(.4, 1)


def add_swallow(rng, signal, start, pitch):
    t = np.arange(int(.17 * RATE)) / RATE
    phase = 2 * np.pi * np.cumsum(pitch * (.55 + .75 * np.exp(-((t - .05) / .03) ** 2))) / RATE
    gulp = (np.sin(phase) + .35 * np.sin(2 * phase)) * np.sin(np.pi * np.minimum(t / .17, 1)) ** 2
    throat = swept_band(rng.normal(size=len(t)), np.full(len(t), 620.0), 1.4) * np.exp(-((t - .06) / .025) ** 2)
    i = int(start * RATE)
    signal[i:i + len(gulp)] += gulp * .42 + throat * .16


def save(name, signal, peak):
    signal = signal - signal.mean()
    signal *= peak / np.abs(signal).max()
    signal[:64] *= np.linspace(0, 1, 64)
    signal[-512:] *= np.linspace(1, 0, 512)
    out.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out / name), 'wb') as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(RATE)
        wav.writeframes((signal * 32767).astype('<i2').tobytes())
    print(f'{name}: {len(signal) / RATE:.2f} s')


def sip(name, seed, seconds, start, end, swallow_pitch):
    rng = np.random.default_rng(seed)
    signal = np.zeros(int((seconds + .42) * RATE))
    air = draught(rng, seconds, start, end, .88)
    signal[:len(air)] += air * .42
    add_bubbles(rng, signal, 26, .08, seconds - .08, .55)
    add_swallow(rng, signal, seconds + .14, swallow_pitch)
    save(name, signal, .6)


def empty(name, seed):
    rng = np.random.default_rng(seed)
    seconds = .55
    signal = np.zeros(int((seconds + .1) * RATE))
    air = draught(rng, seconds, 2300, 3300, .35)
    signal[:len(air)] += air * .3
    add_bubbles(rng, signal, 7, .2, seconds, .5)
    save(name, signal, .38)


sip('MugSip1.wav', 11, .72, 1250, 2700, 190)
sip('MugSip2.wav', 29, .62, 1400, 3100, 175)
empty('MugEmpty.wav', 5)
