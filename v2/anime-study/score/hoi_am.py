"""Hồi âm — original six-second score and Foley for the A/B short. All times in seconds."""
from pathlib import Path
import hashlib
import sys
import time
import wave

import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve

started = time.perf_counter()
out = Path(__file__).resolve().parents[3] / "runs/anime-study/score"
if len(sys.argv) > 1:
    take = sys.argv[1]
    if not take.isalnum():
        raise ValueError("Expected a new take name")
    out = out / take
out.mkdir(parents=True, exist_ok=True)
for stem in ("music", "effects", "mix"):
    if (out / f"{stem}.wav").exists():
        raise FileExistsError(f"Choose another take. {stem}.wav is already here")

rng = np.random.default_rng(12182026)
sr = 48000
N = sr * 6
t = np.arange(N) / sr
tau = 2 * np.pi
keys, bows, rain, radio, cloth, sea = [np.zeros((N, 2)) for _ in range(6)]


def seconds(length):
    return np.arange(round(sr * length)) / sr


def tone(cycles):
    return np.sin(tau * cycles)


def rise(x):
    return np.sin(np.clip(x, 0, 1) * (np.pi / 2))**2


def curve(x, *points):
    return np.interp(x, *zip(*points))


def unit(x):
    return x / np.sqrt(np.mean(x**2))


def band(x, lo, hi, order=2):
    return sosfilt(butter(order, (lo, hi), btype='bandpass', fs=sr, output='sos'), x, axis=0)


def noise(length, lo, hi):
    return unit(band(rng.normal(size=length), lo, hi))


def add(track, start, data, pan=0):
    i = round(start * sr)
    data = data[:N - i]
    j = i + len(data)
    # Equal-power panning, including a time-varying pan on the wind and fabric.
    angle = (np.asarray(pan) + 1) * np.pi / 4
    track[i:j, 0] += data * np.cos(angle)
    track[i:j, 1] += data * np.sin(angle)


def room(source, decay, predelay, width):
    # Two independent diffuse tails. High frequencies die away first.
    h = seconds(decay)
    wet = np.empty_like(source)
    for side in range(2):
        ir = 0
        for low, high, level, speed in [(135, 650, .72, 6), (650, 2800, .78, 7),
                                         (2800, 7300, .39, 9), (7300, 14000, .13, 15)]:
            ir += level * noise(len(h), low, high) * np.exp(-h * speed / decay)
        ir *= rise(h / (predelay * 1.8))
        ir = np.pad(ir / np.linalg.norm(ir), (round(sr * predelay), 0))
        for delay, gain in [(.82, .23), (1.19, -.21), (1.55, .16), (2.39, .12)]:
            ir[round(sr * predelay * delay * (1 + side*.12))] += gain
        x = width * source[:, side] + (1 - width) * source.mean(axis=1)
        wet[:, side] = fftconvolve(x, ir)[:N]
    return wet


def strikes(track, start, duration, hits, surface, gain):
    # Irregular shot noise: water on glass/metal, then bubbles in the wake.
    n = round(sr * duration)
    for _ in range(hits):
        i = rng.integers(n)
        f = rng.uniform(*surface)
        life = rng.uniform(.003, .018)
        x = seconds(life * 4)
        p = rng.uniform(-1, 1)
        glug = tone(f * x * (1 + .17 * x/life)) * np.exp(-x/life)
        tick = rng.normal(size=len(x)) * np.exp(-x/.0015)
        drop = (.6 * glug + tick) * rise(x/.00014)
        add(track, start + i/sr, drop * gain * rng.uniform(.02, 1)**2, p)


# Inside the lantern room, individual drops sit just above the wash on the roof.
for pan in (-.84, .84):
    roof = (.0064 * noise(N, 2600, 10700) + .0059 * noise(N, 600, 1900)
            + .0065 * noise(N, 110, 530) + .005 * noise(N, 52, 105))
    add(rain, 0, roof * (1 + .16 * noise(N, 2, 17)), pan)
strikes(rain, 0, 4.21, 1820, (1700, 6900), .012)
strikes(rain, 0, 4.21, 175, (500, 2400), .026)
for at, hz, pan in [(.086, 980, -.45), (.263, 1620, .71), (.325, 795, -.72),
                    (1.075, 1200, .5), (2.214, 1760, .64), (2.738, 1414, -.61)]:
    x = seconds(.09)
    add(rain, at, .031 * (tone(hz*x) + .55*tone(hz*2.43*x) + .59*noise(len(x), 1600, 8300))
        * rise(x/.0004) * np.exp(-x/.009), pan)
rain *= curve(t, (0, 1.2), (.32, 1.28), (.54, .84), (1, .85), (1.29, .61),
              (3, .68), (3.45, .76), (4.04, .18), (4.23, 0))[:, None]


# A copper relay and its 880 Hz sidetone play two short strokes and a held one.
def relay(at, high, volume):
    x = seconds(.134)
    knock = .33 * noise(len(x), 540, 9640) * np.exp(-x/.0018)
    for hz, level, length in [(340, .54, .013), (762, .52, .008), (1825, .37, .019),
                              (3490, .18, .027), (5260, .09, .028)]:
        knock += level * tone(x * hz * high) * np.exp(-x / length)
    add(radio, at, volume * rise(x/.00019) * knock, -.18)
    add(radio, at+.0082, volume * rise(x/.00019) * knock * .28, -.03)


for at, length, power in [(.5, .071, 1), (.65625, .064, .87), (.8125, .207, .94)]:
    relay(at, .96, .153 * power)
    relay(at+length, 1.26, .085 * power)
    x = seconds(length+.031)
    phi = 880*x - .08 * (1 - np.exp(-x/.003))
    osc = tone(phi) + .135 * tone(2*phi+.05) + .051 * tone(3*phi)
    contact = noise(len(x), 1330, 5200) * (.05 + .23*np.exp(-x/.01))
    add(radio, at+.0045, (osc+contact) * rise(x/.004) * rise((length+.018-x)/.018)
        * (.045+.017*np.exp(-x/.018)) * power, -.09)
radio += .19 * room(radio, .69, .009, .3)


# Loose collar, then the higher delayed swish of hair. Leave air before the cut.
for at, d, lo, hi, level, p0, p1 in [
    (3.05, .28, 340, 1850, .018, -.2, .21), (3.178, .16, 1120, 4200, .009, -.1, .24),
    (3.28, .46, 250, 1320, .021, -.24, .51), (3.409, .285, 1870, 6930, .011, -.34, .73),
    (3.655, .27, 1160, 5200, .008, .61, .07), (3.79, .14, 540, 1560, .008, .6, .22)
]:
    x = seconds(d)
    wrinkle = .69 + .14*noise(len(x), 12, 32) + .075*noise(len(x), 67, 150)
    add(cloth, at, level * noise(len(x), lo, hi) * wrinkle
        * np.sin(np.pi*x/d)**1.65, np.linspace(p0, p1, len(x)))
x = seconds(1.178)
gust = noise(len(x), 92, 357) + .49 * noise(len(x), 510, 1300) + .22*noise(len(x), 2700, 7700)
add(cloth, 3.06, gust * curve(x, (0, 0), (.37, .006), (.72, .022), (.91, .017),
                              (1.06, .001), (1.17, 0)), .89*tone(.61*x-.26))


# The cut opens onto deep water. A pitched impact falls into the low D.
x = seconds(1.75)
phi = 36.71*x + 2.03 * (1-np.exp(-x/.043))
impact = (.17*tone(phi) + .078*tone(2*phi+.02) + .033*tone(3*phi+.14)) * np.exp(-x/.48)
impact += .066*noise(len(x), 42, 198) * np.exp(-x/.25)
add(sea, 4.25, impact * rise(x/.008))
for pan in (-.88, .88):
    surge = .019*noise(len(x), 66, 341) + .009*noise(len(x), 450, 2100)
    spray = .012*noise(len(x), 2500, 12500) + .012*noise(len(x), 811, 4200)
    wake = surge * curve(x, (0, 0), (.06, 1.8), (.48, .92), (1, 1.1), (1.72, .39))
    wake += spray * curve(x, (0, 0), (.21, 1.6), (.58, .45), (.9, .72), (1.49, .25))
    add(sea, 4.25, wake * (1+.16*noise(len(x), 3, 28)), pan)
strikes(sea, 4.26, 1.36, 950, (1120, 4900), .027)


def freq(note):
    return 440 * 2**((note - 69)/12)


def piano(at, note, gain, hold, pan=0):
    """Felt hammer, stretched partials, two coupled strings and a key thump."""
    x = seconds(min(hold + .53, 6 - at))
    f = freq(note)
    life = .79 * (440/f)**.44
    cents = rng.uniform(.5, 1.9)
    b = .00017 * (f/440)**.92
    partials = np.zeros_like(x)
    for k in range(1, 16):
        fk = f*k*np.sqrt((1+b*k*k)/(1+b))
        if fk > 13000:
            break
        level = np.sin(k*np.pi/8.3) * k**(-1.84)
        level *= rng.uniform(.84, 1.23) * np.exp(-fk/4800)
        level *= (1 + 1.5 * np.exp(-((fk-341)/95)**2)) if f < 210 else 1
        phase = rng.uniform(-.5, .5)
        pair = tone(fk*x + phase) + .72 * tone(fk*(1+cents/1731)*x + phase + .04)
        decay = np.exp(-x*(.81+k*.56)/life) + .56*np.exp(-x*(.62+k*.41)/.041)
        partials += level * pair * decay
    key = noise(len(x), 151, 510) + .34 * noise(len(x), 2311, 7470)
    partials *= rise(x/.0024)
    partials /= np.std(partials[:4800])
    sample = partials + .24 * key * np.exp(-x/.022)
    add(keys, at, gain * sample * rise(x/.0012) * np.exp(-np.maximum(0, x-hold)/.099),
        pan + (note-64)*.011)


# Three-note reply in D major. The first A is exactly one octave below the signal.
for event in [
    (1.112, 47, .029, 1.02), (1.125, 69, .043, .83), (1.154, 54, .015, .87),
    (1.280, 71, .037, .79), (1.448, 73, .049, .81), (1.474, 62, .023, .77),
    (2.036, 78, .033, .62), (2.340, 43, .037, .72), (2.364, 62, .022, .61),
    (2.382, 74, .051, .71), (2.405, 66, .024, .59), (2.696, 69, .033, .51),
    (2.974, 45, .04, .91), (3.014, 71, .044, .58), (3.122, 64, .026, .52),
    (3.606, 73, .043, .37),
    (4.250, 38, .056, 1.75), (4.259, 57, .032, 1.69), (4.265, 62, .038, 1.6),
    (4.276, 74, .056, 1.69), (4.303, 69, .041, 1.6), (4.422, 76, .043, 1.47),
    (4.565, 78, .055, 1.38), (4.884, 81, .044, .92), (5.185, 86, .038, .78)
]:
    piano(*event)


def string_section(start, end, attack, release, part, players=5):
    """Independent bow speeds, staggered entries and partials modulated by vibrato."""
    x = seconds(end - start)
    for note, gain, pan in part:
        f = freq(note)
        for _ in range(players):
            v = rng.uniform(4.45, 6.42)
            vibrato = tone(x*v + rng.random()) * rise(x/.32) * rng.uniform(.002, .006)
            step = rng.normal(1, .0036) - rng.uniform(.004, .014)*np.exp(-x/.12)
            ph = np.cumsum((step + vibrato) * f / sr)
            bow = np.zeros_like(x)
            for k in range(1, min(23, round(8500/f))):
                fk = f*k
                level = (1 + 1.17*np.exp(-((fk-455)/151)**2)
                         + .74*np.exp(-((fk-1010)/155)**2) + 1.4*np.exp(-((fk-2690)/701)**2))
                level *= rng.uniform(.43, 1) * k**(-1.24) * np.exp(-fk/6200)
                bow += level * tone(k*ph + rng.random())
            bow = unit(bow) * (1 + .09*noise(len(x), 1, 8))
            bow += .046 * noise(len(x), 1224, 7500)
            delay = rng.uniform(0, .041)
            amp = rise((x-delay)/attack) * rise((end-start-x)/release)
            add(bows, start, bow * amp * gain/np.sqrt(players),
                np.clip(pan + rng.uniform(-.48,.48), -.95, .95))


# Sustain common notes through the change of expression, lift before the reveal.
string_section(.71, 3.29, .89, .56, [(54, .017, .32), (69, .018, -.46), (62, .017, .11)])
string_section(1.09, 2.55, .68, .43, [(47, .019, -.22), (61, .009, -.54)])
string_section(1.96, 3.31, .59, .52, [(43, .021, .04), (71, .014, -.56), (66, .014, .39)])
string_section(2.8, 4.13, .49, .21, [(45, .024, .14), (52, .021, -.31), (64, .02, .53),
                                      (69, .021, -.61), (71, .015, .48)])
string_section(3.39, 4.17, .34, .19, [(73, .024, -.24), (76, .011, .29)])
string_section(4.25, 6.0, .215, .49, [(38, .041, -.12), (45, .029, .16), (54, .022, .48),
                                    (57, .022, .22), (64, .015, -.38), (66, .019, .52),
                                    (69, .025, -.54), (74, .02, -.37)], 7)
string_section(4.25, 4.91, .14, .23, [(78, .026, -.28), (69, .014, .37)])
string_section(4.68, 6.0, .19, .64, [(81, .028, -.37), (71, .02, .37)])


# Tiny high reflections trace the arc of spray after the impact.
for at, note, amp, p in [(4.27, 81, .013, -.39), (4.41, 86, .012, .23),
                         (4.57, 90, .007, .53), (4.81, 93, .005, .69),
                         (5.16, 86, .011, .29), (5.34, 90, .006, -.51)]:
    x = seconds(6-at)
    ring = tone(freq(note)*x) + .22*tone(2.007*freq(note)*x) + .17*tone(3.8*freq(note)*x)
    add(keys, at, ring * amp * rise(x/.0025) * np.exp(-x/.52), p)


# Each wing carries the same ringing A as the receiver. Two narrow pitch
# sweeps converge on the note and widen towards the edges of the stereo field.
for side in (-1, 1):
    x = seconds(1.75)
    f = 440 * (1 - .11*np.exp(-x/.18) + side*.0031 + .002*tone(4.7*x))
    ph = np.cumsum(f / sr)
    breath = .16*noise(len(x), 1880, 5760) * (1+.21*noise(len(x), 12, 26))
    halo = tone(ph) + .51*tone(2*ph) + .32*tone(4*ph + .1) + .12*tone(6*ph) + breath
    bloom = rise(x/.55) * curve(x, (0,.016), (.78,.024), (1.26,.015), (1.75,.008))
    add(keys, 4.25, halo * bloom, side*(.29+.67*rise(x/1.06)))

# A quiet fall of glassy overtones, mostly in the space between the last notes.
for at, midi, volume, pan in [(4.713, 98, .006, -.63), (4.759, 102, .005, -.34),
                               (5.311, 93, .012, .84), (5.437, 98, .009, .28),
                               (5.492, 102, .006, -.18), (5.601, 105, .005, -.69)]:
    x = seconds(6-at)
    sparkle = .81*tone(freq(midi)*x) + .32*tone(freq(midi)*x*1.998)
    add(keys, at, volume * sparkle * rise(x/.005) * np.exp(-x/.24), pan)


music = keys + bows * curve(t, (0,.58), (3,.68), (3.61,.43), (4.25,1.03))[:,None]
music += room(keys+.65*bows, 2.67, .029, .51) * curve(
    t, (0,.162), (3.2,.178), (3.8,.125), (4.24,.133), (4.6,.221))[:,None]
music *= curve(t, (0, 1), (3.23, 1), (3.66,.84), (4.12,.23), (4.24,.19), (4.25, 1))[:,None]
effects = rain + 1.17*radio + cloth + .78*sea
edges = rise(t/.018) * rise((6-t)/.34)
music = band(music, 30, 16500) * edges[:, None]
effects = band(effects, 28, 17300) * edges[:, None]

# Apply the same gain to both stems. Keep the sample peaks below -2 dBFS for AAC.
master = music + effects
gain = .786 / np.max(np.abs(master))
print(f"gain {gain:.3f}")
for name, data in [('music',music), ('effects',effects), ('mix',master)]:
    samples = np.ascontiguousarray(np.rint(data*gain*(2**23-1)), dtype='<i4')
    assert samples.shape == (N, 2) and np.max(np.abs(samples)) < 2**23
    path = out / f"{name}.wav"
    with path.open("xb") as dest, wave.open(dest, 'wb') as f:
        f.setparams((2, 3, sr, N, 'NONE', 'not compressed'))
        f.writeframes(samples.view(np.uint8).reshape(-1,4)[:,:3].tobytes())
    print(name, hashlib.sha256(path.read_bytes()).hexdigest())
    rms = np.sqrt((data.reshape(24,-1)**2).mean(axis=1))
    print("RMS dBFS per .25 s", np.rint(20*np.log10(np.maximum(.00001, rms*gain))).astype(int))
print(f"{time.perf_counter()-started:.2f} s")
