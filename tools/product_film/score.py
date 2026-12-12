"""Original 40 s score and foley. Run with Python 3, NumPy and SciPy.

The edit uses seconds at 120 BPM, two bars per four-second shot. All sources
are oscillators, noise, resonators and generated room responses. No samples.
"""
import wave
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.ndimage import maximum_filter1d, uniform_filter1d


SR, LENGTH = 48000, 40
OUT = Path(__file__).resolve().parents[2] / "outputs/drowsy-sponge-film/score.wav"
N = SR * LENGTH
TAU = 2 * np.pi
rand = np.random.default_rng(221)
keys, low, beat, sound, room, echo = np.zeros((6, N, 2), np.float32)
duck = np.ones(N, np.float32)


def clock(seconds):
    return np.arange(round(SR * seconds)) / SR


def filt(x, freq, kind="lowpass", order=2):
    return signal.sosfilt(signal.butter(order, freq, btype=kind, fs=SR, output="sos"), x, axis=0)


def noise(t, lo, hi):
    n = filt(rand.standard_normal(len(t)), [lo, hi], "bandpass")
    return n / (n.std() + 1e-9)


def hz(n):
    return 440 * 2 ** ((n - 69) / 12)


def env(t, attack, hold, release):
    return (1 - np.exp(-t / attack)) * np.exp(-np.maximum(0, t - hold) / release)


def mix(track, start, x, gain, pan=0, wet=0, delay=0):
    a = round(start * SR)
    size = min(len(x), N - a)
    if size <= 0:
        return
    stereo = x[:size, None] * (gain * np.sqrt([1 - pan, 1 + pan]))
    stereo[-24:] *= np.linspace(1, 0, 24)[:, None]
    sl = slice(a, a + size)
    track[sl] += stereo
    if wet:
        room[sl] += wet * stereo
    if delay:
        echo[sl] += delay * stereo


def pluck(time, note, vol, gate=.36, pan=0, lead=False):
    """Pitched rubber mallet, tine and wood. The shorter part plays chords."""
    t = clock(gate + (1.6 if lead else .83))
    f = hz(note) * rand.uniform(.9994, 1.0006)
    p = TAU * f * (t + .000095 * (1 - np.exp(-t * 88)))
    # A percussive edge opens into a softer, nearly sinusoidal sustain.
    index = .16 + 1.2 * np.exp(-t * 14) + .45 * np.exp(-t * 3.5)
    x = .78 * np.sin(p + index * np.sin(p * 1.998)) + .22 * np.sin(2.001 * p + .17)
    x += .19 * np.sin(3.012 * p + .23) * np.exp(-t * 8)
    x += .08 * np.sin(5.034 * p) * np.exp(-t * 22)
    x += .055 * noise(t, 900, 5900) * np.exp(-t * 145)
    if lead:
        x += .27 * np.sin(.997 * p + .55 * np.sin(31 * t)) + .17 * np.sin(p * 2.018) * np.exp(-t * 9)
        x += .14 * np.sin(4.024 * p + .55 * np.sin(2.004 * p)) * np.exp(-t * 7)
    x *= env(t, .0019 if lead else .0045, gate, .205 if lead else .109)
    x *= .73 * np.exp(-t * 4.8) + .36 * np.exp(-t * 1.1)
    mix(keys, time, x, vol, pan, .36 if lead else .23, .28 if lead else 0)


def cloud(time, chord, vol, duration, rise=.22):
    """Layer gently detuned upper voices with an adjustable attack."""
    t = clock(duration + 2.5)
    for i, note in enumerate(chord):
        f = hz(note)
        a = rand.uniform(0, TAU)
        p = TAU * f * t + .38 * np.sin(4.3 * t + a) + a
        y = np.sin(p + .4 * np.sin(p * 1.0002)) + .33 * np.sin(2.003 * p + a)
        y += .46 * np.sin(.994 * p - a) + .33 * np.sin(1.007 * p + .1)
        y += .16 * np.sin(3.008 * p + a) + .056 * np.sin(5.003 * p)
        y *= env(t, rise, duration, .38) * (.9 + .1 * np.sin(5 * t + a))
        mix(keys, time, y, vol, (-1) ** i * (.39 + .12 * i), .31)


def bass(time, note, duration, gain, slide=0):
    t = clock(duration + .39)
    frequency = hz(note) * 2 ** ((slide * np.exp(-32 * t) + 1.1 * np.exp(-78 * t)) / 12)
    p = TAU / SR * np.cumsum(frequency)
    pick = np.exp(-t * 10)
    x = np.sin(p + (.09 + .31 * pick) * np.sin(p))
    x += (.16 + .32 * pick) * np.sin(2 * p) + (.085 + .21 * pick) * np.sin(3 * p)
    x += .075 * pick * np.sin(p * 5)
    x = np.tanh(x * 1.6) * env(t, .005, duration, .046) * (.62 + .38 * np.exp(-t * 5))
    mix(low, time, x, gain)


def kick(time, vol):
    t = clock(.49)
    p = TAU * (46 * t + 2.55 * (1 - np.exp(-40 * t)) + .37 * (1 - np.exp(-1100 * t)))
    x = np.sin(p) * np.exp(-t * 10.7) + .09 * np.sin(2 * p) * np.exp(-t * 18)
    x += .22 * noise(t, 1300, 5600) * np.exp(-t * 445)
    mix(beat, time, np.tanh(1.65 * x) * env(t, .00045, .29, .035), vol)
    i = round(time * SR)
    duck[i:i + len(t)] *= 1 - .63 * env(t, .0014, .036, .085)


def snap(time, vol, pan=0):
    t = clock(.33)
    pl = np.zeros_like(t)
    for d in (0, .007, .012, .021):
        pl += np.maximum(0, np.sign(t - d)) * np.exp(-np.maximum(0, t - d) * 335)
    x = (.47 * pl + .38 * np.exp(-t * 23)) * noise(t, 820, 10300)
    x += .74 * np.sin(TAU * (193 * t + .25 * (1 - np.exp(-t * 60)))) * np.exp(-t * 36)
    x += .4 * np.sin(TAU * 493 * t) * np.exp(-t * 68)
    mix(beat, time, np.tanh(x) * env(t, .0006, .15, .03), vol, pan, .32)


def tick(time, vol, pan, ring=1, pitch=1):
    t = clock(.23)
    x = .36 * noise(t, 2900, 12000) * np.exp(-t * 355)
    for f, amp, decay in [(790, .8, 101), (1460, .59, 143), (2461, .38, 92), (3605, .18, 222)]:
        x += amp * np.sin(TAU * f * pitch * t) * np.exp(-t * decay / ring)
    mix(beat, time, x * env(t, .00042, .12, .025), vol, pan, .44, .09)


def sand(time, vol, pan, duration=.018):
    t = clock(duration * 7)
    a = rand.uniform(.0008, .0047)
    x = .6 * noise(t, 6400, 15300) + .15 * noise(t, 3400, 8800)
    mix(beat, time, x * env(t, a, a, duration), vol, pan, .14)


# Each voicing keeps the bottom clear, the ninth or sixth often on top.
B = (54, 58, 61, 63)
CS = (53, 56, 58, 63)
FS = (53, 56, 58, 61)
DS = (54, 58, 61, 65)
GS = (54, 58, 59, 63)
AS = (53, 56, 61, 65)
SUS = (54, 56, 59, 63)
HOME = (54, 58, 61, 68)


def harmony():
    # (root, voicing, pad level, electric keys level, bass level)
    bars = [
        (35, B, .027, 0, .12), (37, SUS, .029, 0, .11),
        (30, FS, .025, .063, .235), (39, DS, .021, .053, .21),
        (35, B, .017, .048, .174), (37, CS, .018, .048, .18),
        (34, AS, .022, .063, .22), (39, DS, .027, .058, .22),
        (32, GS, .032, .041, .162), (35, B, .025, .052, .165),
        (39, DS, .025, .048, .165), (37, SUS, .032, .036, .16),
        (39, B, .017, .032, .09), (39, B, .016, .031, .082),
        (35, B, .037, .048, .16), (37, CS, .026, .062, .185),
        (30, FS, .03, .063, .234), (37, SUS, .027, .062, .214),
        (30, HOME, .032, .072, .204),
    ]
    for k, (root, chord, pad, piano, gain) in enumerate(bars):
        t = k * 2
        cloud(t, chord, pad, 2.18 if k == 18 else 1.69, .49 if k in (0, 12, 13, 14) else .19)
        if k in (2, 3, 4, 5, 6, 7, 15, 16, 17):
            rhythm = [(0, .57, 0, 1), (.765, .166, 12, .63), (1.25, .318, 0, .96)]
            if k in (2, 5, 6, 16):
                rhythm += [(1.774, .11, 7, .63)]
            keys_at = [(.03, .48, 1), (.766, .137, .74), (1.265, .265, .8)]
        elif k in (12, 13):
            rhythm = [(0, 1.45, 0, 1)]
            keys_at = [(.862, .22, .82)]
        else:
            rhythm = [(0, 2.17 if k == 18 else 1.47, 0, 1)]
            keys_at = [(0, 1.5 if k == 18 else .846, 1)]
        for dt, length, shift, gain_mul in rhythm:
            bass(t + dt, root + shift, length, gain * gain_mul, -2 if shift or k in (2, 16) else 0)
        if piano:
            for dt, dur, level in keys_at:
                for j, n in enumerate(chord):
                    pluck(t + dt + j * (.022 if k in (8, 14, 18) else .007), n, piano * level,
                          dur, (.32, -.38, -.13, .45)[j])


def motif():
    # The falling C#–A#–F# phrase resolves an octave above its last note.
    calls = [
        (1.03, .109, [(0, 73), (.75, 70), (1.5, 66)]),
        (4.24, .153, [(0, 73), (.39, 70), (.765, 66), (1.27, 68), (1.49, 70),
                       (2.01, 73), (2.77, 78), (3.14, 77), (3.39, 73)]),
        (8.25, .106, [(0, 71), (.38, 70), (.77, 66), (1.51, 63), (2.27, 65), (2.77, 68),
                       (3.01, 70), (3.39, 73)]),
        (12.25, .13, [(0, 73), (.39, 68), (.78, 65), (1.5, 68), (1.77, 70),
                       (2.25, 66), (2.78, 73), (3.26, 70)]),
        (16.25, .109, [(0, 71), (.765, 70), (1.51, 68), (2.265, 66), (3.02, 63)]),
        (20.23, .1, [(0, 61), (.76, 58), (1.51, 54), (2.26, 56), (3.01, 61)]),
        (24.86, .082, [(0, 73), (1.01, 70), (2, 66), (2.65, 68)]),
        (28.24, .128, [(0, 63), (.51, 66), (.89, 70), (1.5, 73), (2.01, 75),
                        (2.77, 77), (3.26, 73)]),
        (32.24, .151, [(0, 73), (.39, 70), (.765, 66), (1.27, 68), (1.49, 70),
                        (2.01, 73), (2.76, 75), (3.13, 73), (3.41, 68)]),
        (36.08, .17, [(0, 73), (.4, 70), (.78, 66), (1.28, 68), (1.53, 70), (2, 78)]),
    ]
    for start, level, notes in calls:
        for j, (dt, midi) in enumerate(notes):
            spacing = notes[j + 1][0] - dt if j < len(notes) - 1 else .81
            v = (1, .82, .92, .73, .88, 1, .85, .81, .75)[j]
            pluck(start + dt, midi, level * v, spacing * .77, rand.uniform(-.14, .14), True)
    # Brief, very high particles pass to the other side of the stereo field.
    for start, notes, pan in [(3.42, [66, 70, 73, 78], -.73), (7.93, [78, 82, 85, 87, 85], .68),
                              (11.26, [80, 77, 75, 73], -.6), (15.3, [85, 82, 78, 75], .68),
                              (27.36, [63, 66, 70, 73, 78], -.67), (31.26, [73, 77, 80, 82], .7),
                              (35.4, [68, 73, 80, 85], -.66)]:
        for i, note in enumerate(notes):
            pluck(start + i * .123, note, .046, .146, pan * (1 - .45 * i), True)


def groove():
    for k in (2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 15, 16, 17):
        start = k * 2
        weight = .64 if k in (8, 9, 10, 11) else .85 if k in (4, 5, 15) else 1
        strong = (0, .755, 1.254) if k % 2 == 0 else (0, 1, 1.377)
        if k in (8, 9, 10, 11):
            strong = (0, 1.26) if k < 11 else (0,)
        for j, dt in enumerate(strong):
            kick(start + dt, (.365 if j == 0 else .298) * weight)
        if k in (3, 5, 6, 16):
            kick(start + 1.774, .169)
        for dt in (.508, 1.518):
            if k == 11:
                continue
            snap(start + dt, .18 * weight, rand.uniform(-.13, .13))
            tick(start + dt - .012, .078 * weight, .2, .62, .91)
        for j in range(16):
            if k in (10, 11) or (k in (8, 9) and j % 4 != 2) or (k in (7, 17) and j >= 13):
                continue
            dt = j * .125 + (.011 if j % 2 else .003) + rand.uniform(-.005, .005)
            intensity = (.021, .011, .051, .016, .017, .024, .043, .011)[j % 8]
            sand(start + dt, intensity * weight, -.36 if j % 2 else .26, .04 if j == 10 else .016)
    kick(28, .24)
    kick(36, .28)
    # Close mechanical taps as the assembly resolves.
    for dt, pitch, pan in [(0, .78, -.57), (.255, 1, .43), (.751, 1.27, -.31),
                           (1.265, .86, .61), (2, .94, -.53), (2.25, 1.23, .38),
                           (2.64, 1.12, -.52), (3, 1.42, .41), (3.497, .77, 0)]:
        tick(12 + dt, .108, pan, 1.2, pitch)
        tick(12.027 + dt, .045, -pan, .55, pitch * 1.22)
    # The time-lapse accelerates and leaves a gap for the vibration cue.
    for j, dt in enumerate(np.linspace(0, 1, 22)):
        tick(20.018 + 3.653 * (1 - (1 - dt) ** 1.66), .041 + .05 * dt,
             .46 * np.sin(j * .9), .76, .86 + .53 * dt)


def breeze(peak, pre, post, gain, air=False):
    t = clock(pre + post)
    a = np.interp(t, [0, pre, pre + post], [0, 1, 0])
    for side in [-1, 1]:
        x = noise(t, 330, 1710) * .27 + noise(t, 2750, 11700) * (.37 if air else .17)
        x += .58 * noise(t, 100, 550)
        gust = np.sin(TAU * t * 1.86 + side * .71)
        y = filt(x, 1200) * (1 - a) + x * a * a
        y *= a ** 1.43 * (1 + .18 * gust + side * .52 * (t - pre) / max(pre, post))
        mix(sound, peak - pre, y, gain, .84 * side, .37)


def foley():
    for timing in [(3.97, 2.9, .96, .082), (7.975, .61, 1.57, .054),
                   (11.98, .59, .47, .069), (13.97, .34, .19, .046),
                   (15.91, .56, .96, .053), (19.985, .38, .29, .05),
                   (23.8, 1.29, .2, .063), (27.99, .71, 2.58, .099),
                   (31.96, .98, 1.21, .065), (35.964, .82, 1.46, .066)]:
        breeze(*timing, air=timing[0] in (7.975, 27.99, 31.96))
    for start, level in [(0, .19), (4, .17), (8, .093), (16, .106), (20, .114),
                         (28, .16), (32, .15), (36, .18)]:
        t = clock(1.8)
        p = TAU * (39 * t + 9.7 * (1 - np.exp(-t * 6)))
        mix(sound, start, (np.sin(p) + .13 * np.sin(2 * p)) * env(t, .008, .016, .25), level)
    for start in (24.25, 25.25, 26.25):
        t = clock(.5)
        speed = 1 - .62 * np.exp(-t * 39) - .54 * np.exp(-(0.5 - t) * 32)
        p = TAU * np.cumsum(155.56 * speed + 2 * np.sin(TAU * 8 * t)) / SR
        # A lightly loaded eccentric motor, with a dry case rattle.
        x = np.sin(p) + .43 * np.sin(2 * p + .38) + .235 * np.sin(3 * p) + .11 * np.sin(6 * p)
        x += .13 * noise(t, 590, 2700) * np.maximum(np.cos(p), 0)
        x *= (1 - np.exp(-t * 85)) * (1 - np.exp(-(0.5 - t) * 42))
        mix(sound, start, x, .109, 0, .087)
        tick(start, .099, -.1, .78, .7)
        tick(start + .472, .036, .1, .57, .92)
        kick(start, .224)
    for start, duration, pitch in [(1.88, .45, 1.05), (15.19, .29, 1.46),
                                   (17.58, .58, .91), (20.01, .29, .86), (28.28, .65, 1.12)]:
        t = clock(duration)
        a = np.sin(np.pi * t / duration)
        p = TAU * np.cumsum(pitch * (270 + 164 * a + 4 * np.sin(89 * t))) / SR
        x = (.42 * np.sin(p) + .18 * np.sin(3 * p) + .3 * noise(t, 840, 3900)) * a
        mix(sound, start, x, .038, .17, .23)
        tick(start + duration, .07, -.13, .6, .8)


def space():
    # Filtered dotted-eighth and quarter-note reflections; diffuse stereo tail.
    taps = filt(echo, [370, 4800], "bandpass")
    for i, (dt, gain) in enumerate([(.375, .74), (.754, .47), (1.13, .18)]):
        delay = round(dt * SR)
        shifted = taps[:-delay, ::-1] * [1.45, .39] if i % 2 else taps[:-delay] * [.44, 1.37]
        keys[delay:] += gain * shifted
        room[delay:] += .76 * gain * shifted
    t = clock(2.6)
    for ch in range(2):
        impulse = noise(t, 230, 4120) * np.exp(-t * 3.65) + .24 * noise(t, 4200, 8300) * np.exp(-t * 8)
        impulse *= env(t, .035, .6, 1.1)
        impulse[t < .023] = 0
        impulse /= np.sqrt(np.sum(impulse ** 2))
        for dt, level in [(.021, .56), (.039, -.39), (.062, .29), (.101, -.2)]:
            impulse[round(SR * dt * rand.uniform(.86, 1.12))] = level
        keys[:, ch] += .63 * signal.oaconvolve(room[:, ch], impulse)[:N]


def loudness(x):
    # BS.1770 K-weighting coefficients for a 48 kHz stereo file.
    weighted = signal.sosfilt([
        [1.53512486, -2.69169619, 1.19839281, 1, -1.69065929, .73248077],
        [1, -2, 1, 1, -1.99004745, .99007225],
    ], x, axis=0)
    energy = (weighted ** 2).sum(axis=1).reshape(-1, SR // 10).mean(axis=1)
    blocks = np.convolve(energy, np.ones(4) / 4, "valid")
    blocks = blocks[blocks > 10 ** ((-70 + .691) / 10)]
    return -.691 + 10 * np.log10(np.mean(blocks[blocks > blocks.mean() / 10]))


def master():
    x = keys * (.52 + .48 * duck[:, None]) + low * duck[:, None] + beat + sound
    x = filt(x, 29, "highpass")
    # Linked gentle bus compression and short lookahead on brief transients.
    level = uniform_filter1d((x * x).mean(axis=1), SR // 5)
    x *= (1 + level[:, None] / .024) ** -.22
    x[:1800] *= np.linspace(0, 1, 1800)[:, None]
    x[-SR:] *= np.cos(np.linspace(0, np.pi / 2, SR))[:, None] ** 2
    x *= 10 ** ((-13.8 - loudness(x)) / 20)
    peak = maximum_filter1d(np.max(np.abs(x), axis=1), 1153)
    x *= uniform_filter1d(np.minimum(1, .813 / (peak + 1e-9)), 637)[:, None]
    return x


def write(x):
    OUT.parent.mkdir(exist_ok=True, parents=True)
    with wave.open(str(OUT), "wb") as file:
        file.setparams((2, 2, SR, N, "NONE", "not compressed"))
        file.writeframes(np.rint(x * 32767).astype("<i2").tobytes())
    # Verify the actual PCM after quantization, oversampling one shot at a time.
    with wave.open(str(OUT), "rb") as file:
        assert file.getnframes() == N and file.getnchannels() == 2 and file.getframerate() == SR
        data = np.frombuffer(file.readframes(N), dtype="<i2").reshape(-1, 2) / 32768
    segments = data.reshape(-1, SR * 4, 2)
    peak = max(np.max(np.abs(signal.resample_poly(part, 4, 1, axis=0))) for part in segments)
    print(f"{OUT} | 40 s, stereo, 48 kHz | {loudness(data):.2f} LUFS, {20*np.log10(peak):.2f} dBTP")
    print("Shot RMS dBFS", np.round(10 * np.log10(np.mean(segments ** 2, axis=(1, 2))), 1))


if __name__ == "__main__":
    harmony()
    motif()
    groove()
    foley()
    space()
    write(master())
