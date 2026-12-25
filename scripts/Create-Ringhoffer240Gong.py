"""Synthesise the gong of the Ringhoffer 240 using only Python's standard library.

No usable recording of a Prague historic car was found. Partials and decay times follow a measured strike of an
old tram gong in Edinburgh (https://freesound.org/s/448366/, CC0); no recorded audio is used. The pair at
1447 and 1466 Hz makes the slow beat of a real cast gong.
"""
import math
import random
import struct
import wave
from pathlib import Path

out = Path(__file__).resolve().parents[1] / 'Assets/MoreScrapItems/Audio/Ringhoffer240Gong.wav'
RATE, DURATION = 44100, 1.9
# frequency in Hz, level in dB, seconds to fall by 60 dB
PARTIALS = ((589, -13, 2.0), (1447, 0, 1.9), (1466, -14, 1.6), (1853, -30, .3), (2464, -13, 1.1), (3731, -26, .5))
STRIKES = ((0., 1.), (.26, .82))      # two stamps on the pedal
random.seed(240)
phases = [random.uniform(0, 2 * math.pi) for _ in PARTIALS]
samples = []
for i in range(int(RATE * DURATION)):
    t, value = i / RATE, 0.
    for onset, gain in STRIKES:
        age = t - onset
        if age < 0:
            continue
        attack = 1 - math.exp(-age * 1400)
        tone = sum(10 ** (level / 20) * 10 ** (-3 * age / decay) * math.sin(2 * math.pi * f * age + phase)
                   for (f, level, decay), phase in zip(PARTIALS, phases))
        clapper = .25 * random.uniform(-1, 1) * math.exp(-age * 420)
        value += gain * attack * (tone + clapper)
    samples.append(value * min(1, (DURATION - t) / .25))      # no click at the end
peak = max(abs(v) for v in samples)
with wave.open(str(out), 'wb') as wav:
    wav.setnchannels(1)
    wav.setsampwidth(2)
    wav.setframerate(RATE)
    wav.writeframes(struct.pack(f'<{len(samples)}h', *(int(v / peak * .70 * 32767) for v in samples)))
print(out)
