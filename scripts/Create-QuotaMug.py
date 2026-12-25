"""Build the coffee mug: mesh, coffee, 1024 px atlases with the six prints, steam and inventory icon.

  blender --background --python-exit-code 1 --python scripts/Create-QuotaMug.py -- --project-root .

--textures-only  keep the saved mesh; read the sources again, rewrite the atlases, pack them and render the icons
--skip-icon      skip the icon render, still write the atlases and the Blender file

Sources: Art/Source/QuotaMug (enamel, rim, coffee, stains, steam) and Art/Source/QuotaMugLabels.
Every Label<n>.png becomes QuotaMugVariant<n>BaseColor.png; QuotaMugBaseColor.png is a copy of print 1.
Metres, Z up, origin on the body axis at half height, handle towards +X, print towards -Y.
"""
import argparse
import json
import math
from pathlib import Path
import struct
import sys
import zlib

import bmesh
import bpy
import numpy as np
from mathutils import Vector

parser = argparse.ArgumentParser()
parser.add_argument('--project-root', type=Path, required=True)
parser.add_argument('--skip-icon', action='store_true')
parser.add_argument('--textures-only', action='store_true')
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
root = args.project_root.resolve()
sources = root / 'Art/Source/QuotaMug'
labels = root / 'Art/Source/QuotaMugLabels'
models = root / 'Assets/MoreScrapItems/Models'
textures = root / 'Assets/MoreScrapItems/Textures'
blend_path = root / 'Art/QuotaMug.blend'
report_path = root / 'Art/optimization-report.json'

ATLAS = 1024
SUPER = 2            # atlas paint is computed at twice the size
PAD = 7              # painted bleed around every island, in atlas pixels
SEGMENTS = 28        # around the body; the coffee has the same corners, so no gap opens at the wall
INNER = .080         # vertical inside wall, radius of the coffee
COFFEE_FULL, COFFEE_EMPTY = .080, -.080
COFFEE_EDGE = INNER + .0004      # reaches into the wall
EMPTIES = {'CoffeeFull': (0, 0, COFFEE_FULL), 'CoffeeEmpty': (0, 0, COFFEE_EMPTY), 'SteamOrigin': (0, 0, .085),
           'MouthPoint': (0, -.090, .108)}
PRINT_WIDTH, PRINT_Z = .162, .008
PRINT_RADIUS = .0925

# Outline of the body as (radius, height), from the middle of the underside over the rim to the inside bottom.
PROFILE = [(0, -.1035), (.0560, -.1045), (.0690, -.1065), (.0720, -.1100), (.0775, -.1100), (.0808, -.1065), (.0805, -.1005),
           (.0880, -.0915), (.0925, -.0710), (.0935, -.0350), (.0915, .0300), (.0885, .0890),
           (.0935, .0920), (.0950, .0985), (.0928, .1068), (.0875, .1100), (.0822, .1070), (INNER, .1000),
           (INNER, -.0700), (.0765, -.0830), (.0670, -.0905), (0, -.0920)]
FOOT, SHOULDER, LIP, FLOOR = 6, 11, 17, 18     # last ring of the underside, the outside, the rim and the inside wall


def step(lo, hi, v):
    t = np.clip((v - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    t = np.asarray(t)[..., None]
    return a * (1 - t) + np.asarray(b) * t


def rgb(r, g, b):
    return np.array((r, g, b)) / 255


def noise(u, v, seed, octaves=4, wrap=None):
    """Value noise in 0..1, one lattice cell per unit; repeats after `wrap` units of u."""
    total = np.zeros(np.broadcast(u, v).shape)
    weight = 0
    for o in range(octaves):
        a, b = u * 2 ** o + 17.3 * o, v * 2 ** o + 5.1 * o
        i, j = np.floor(a).astype(np.int64), np.floor(b).astype(np.int64)
        fa, fb = a - i, b - j
        fa, fb = fa * fa * (3 - 2 * fa), fb * fb * (3 - 2 * fb)

        def corner(i, j):
            if wrap:
                i = i % (wrap * 2 ** o)
            h = (i * 374761393 + j * 668265263 + (seed + o) * 1274126177) & 0xffffffff
            h = ((h ^ (h >> 13)) * 1103515245) & 0xffffffff
            return ((h ^ (h >> 16)) & 0xffff) / 65535
        total += .5 ** o * ((corner(i, j) * (1 - fa) + corner(i + 1, j) * fa) * (1 - fb)
                            + (corner(i, j + 1) * (1 - fa) + corner(i + 1, j + 1) * fa) * fb)
        weight += .5 ** o
    return total / weight


# ---------------------------------------------------------------- shape

def outer_radius(z):
    r, h = np.array(PROFILE[FOOT:SHOULDER + 1]).T
    return np.interp(z, h, r)


def handle_stations():
    """(inner x, inner z, outward x, outward z, thickness, half width, flatness) from the upper to the lower root.

    The opening is a superellipse: a soft C that still leaves room for three gloved fingers.
    """
    cx, rx, cz, rz, power = .099, .047, -.001, .0635, 3.0
    turns = [90, 76, 61, 46, 31, 15, 0, -15, -31, -46, -61, -76, -90]
    #         thumb rest: wide and flat    outer bend, then the plain grip
    thick = [.0260, .0245, .0255, .0268, .0268, .0262, .0260, .0260, .0262, .0262, .0258, .0254, .0265]
    width = [.0195, .0192, .0188, .0178, .0168, .0160, .0157, .0156, .0156, .0157, .0160, .0166, .0180]
    flat = [.80, .88, .88, .76, .66, .62, .62, .62, .62, .62, .62, .62, .62]
    out = []
    for degrees, t, w, f in zip(turns, thick, width, flat):
        a = math.radians(degrees)
        nx, nz = max(math.cos(a), 0), math.sin(a)
        if abs(degrees) == 90:
            nx = 0
        x = (nx * rx) ** (1 / (power - 1))
        z = math.copysign((abs(nz) * rz) ** (1 / (power - 1)), nz) if nz else 0
        k = (x ** power + abs(z) ** power) ** (1 / power)
        # The straight ends start a little further out and leave room for the flare.
        out.append((cx + max(rx * x / k, .005), cz + rz * z / k, nx, nz, t, w, f))
    top, bottom = cz + rz, cz - rz
    # The roots flare into the wall; None puts the ring on the body itself.
    return ([(None, top - .0125, 0, 1, .0380, .0275, .60), (.0955, top - .0040, 0, 1, .0302, .0218, .70)] + out
            + [(.0980, bottom + .0040, 0, -1, .0308, .0204, .60), (None, bottom + .0125, 0, -1, .0400, .0265, .60)])


def section(station):
    """Eight corners of the handle bar, a soft rectangle."""
    x, z, nx, nz, t, w, f = station
    points = []
    for y, d in ((w, .30), (w, .45 + .4 * f), (f * w, 1), (-f * w, 1), (-w, .45 + .4 * f), (-w, .30), (-.62 * w, 0), (.62 * w, 0)):
        pz = z + nz * d * t
        # Just below the facets of the body, so the flare runs out without a step.
        px = math.sqrt((outer_radius(pz) - .0009) ** 2 - y * y) if x is None else x + nx * d * t
        points.append((px, y, pz))
    return points


def lengths(points):
    p = np.array(points, float)
    return np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]


RUN = lengths(PROFILE)                    # length along the outline
INSIDE = RUN[-1] - RUN                    # the same, from the middle of the inside bottom
STATIONS = handle_stations()
HANDLE_RUN = lengths([np.mean(section(s), axis=0) for s in STATIONS])
GIRTH = lengths([section(STATIONS[7])[i] for i in (7, 0, 1, 2, 3, 4, 5, 6, 7)])


# ---------------------------------------------------------------- atlas layout

class Island:
    """Rectangle of the atlas showing (a, b); `turned` lays a along the atlas y axis."""

    def __init__(self, x, y, w, h, a0, a1, b0, b1, turned=False):
        self.x, self.y, self.w, self.h, self.a0, self.a1, self.b0, self.b1, self.turned = x, y, w, h, a0, a1, b0, b1, turned
        if min(x, y) < PAD or x + w > ATLAS - PAD or y + h > ATLAS - PAD:
            raise RuntimeError(f'Island leaves the atlas: {x}, {y}, {w} x {h}')

    def uv(self, a, b):
        s, t = (a - self.a0) / (self.a1 - self.a0), (b - self.b0) / (self.b1 - self.b0)
        px, py = (self.x + t * self.w, self.y + s * self.h) if self.turned else (self.x + s * self.w, self.y + (1 - t) * self.h)
        return px / ATLAS, 1 - py / ATLAS

    def pixels(self):
        """(a, b) of all supersampled pixels including the bleed, and their place on the canvas."""
        x0, y0, x1, y1 = self.x - PAD, self.y - PAD, self.x + self.w + PAD, self.y + self.h + PAD
        px, py = np.meshgrid((np.arange(x0 * SUPER, x1 * SUPER) + .5) / SUPER, (np.arange(y0 * SUPER, y1 * SUPER) + .5) / SUPER)
        s, t = (px - self.x) / self.w, 1 - (py - self.y) / self.h
        if self.turned:
            s, t = (py - self.y) / self.h, (px - self.x) / self.w
        return (self.a0 + s * (self.a1 - self.a0), self.b0 + t * (self.b1 - self.b0),
                (slice(y0 * SUPER, y1 * SUPER), slice(x0 * SUPER, x1 * SUPER)))


def disc(x, y, size, radius):
    return Island(x, y, size, size, -radius, radius, -radius, radius)


# The print side gets most of the pixels. Angles in turns; -.25 is the middle of the print, 0 the handle.
FRONT_SCALE = 754 / (math.pi * PRINT_RADIUS)     # pixels per metre on the print
FRONT_HEIGHT = round((RUN[SHOULDER] - RUN[FOOT]) * FRONT_SCALE)
ISLANDS = dict(
    front=Island(10, 10, 754, FRONT_HEIGHT, -.5, 0, RUN[FOOT], RUN[SHOULDER]),
    back=Island(782, 10, 232, 354, 0, .5, RUN[FOOT], RUN[SHOULDER], turned=True),
    underside=disc(782, 382, 128, RUN[FOOT] + .0005),
    coffee=disc(10, 536, 400, COFFEE_EDGE),
    inside=Island(428, 536, 586, 200, 0, 1, RUN[LIP], RUN[FLOOR]),
    bottom=disc(428, 754, 186, INSIDE[FLOOR] + .0005),
    handle=Island(632, 754, 382, 186, 0, HANDLE_RUN[-1], 0, GIRTH[-1]),
    rim=Island(10, 958, 1004, 56, 0, 1, RUN[SHOULDER], RUN[LIP]))


# ---------------------------------------------------------------- pictures

def read_png(name, folder=sources):
    """RGBA rows from the top, straight alpha, display values in 0..1."""
    path = folder / name
    if not path.is_file():
        raise RuntimeError(f'Missing source {path}')
    image = bpy.data.images.load(str(path), check_existing=False)
    image.alpha_mode = 'CHANNEL_PACKED'
    w, h = image.size
    px = np.empty(w * h * 4, np.float32)
    image.pixels.foreach_get(px)
    bpy.data.images.remove(image)
    return px.reshape(h, w, 4)[::-1].astype(float)


def write_png(path, pixels):
    """Plain 8-bit PNG, so the same input always gives the same file."""
    data = np.round(np.clip(pixels, 0, 1) * 255).astype(np.uint8)
    rows = np.vstack([data[:1], data[1:] - data[:-1]]).reshape(len(data), -1)
    raw = np.c_[np.full(len(data), 2, np.uint8), rows].tobytes()

    def chunk(kind, body):
        return struct.pack('>I', len(body)) + kind + body + struct.pack('>I', zlib.crc32(kind + body))
    header = struct.pack('>IIBBBBB', data.shape[1], data.shape[0], 8, 6 if data.shape[2] == 4 else 2, 0, 0, 0)
    path.write_bytes(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', header) + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))


def resize(a, height, width):
    """Lanczos resampling; premultiply before calling."""
    for axis, size in ((0, height), (1, width)):
        n = a.shape[axis]
        scale = max(n / size, 1)
        at = (np.arange(size)[:, None] + .5) * n / size - .5 - np.arange(n)
        w = np.sinc(at / scale) * np.sinc(at / scale / 3) * (np.abs(at) < 3 * scale)
        a = np.moveaxis(np.tensordot(w / w.sum(1, keepdims=True), a, (1, axis)), 0, axis)
    return a


def sample(picture, u, v, wrap_v=True):
    """Bilinear lookup; u and v in 0..1, repeating."""
    h, w = picture.shape[:2]
    x, y = u * w - .5, v * h - .5
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = (x - i)[..., None], (y - j)[..., None]

    def at(i, j):
        return picture[j % h if wrap_v else np.clip(j, 0, h - 1), i % w]
    return (at(i, j) * (1 - fx) + at(i + 1, j) * fx) * (1 - fy) + (at(i, j + 1) * (1 - fx) + at(i + 1, j + 1) * fx) * fy


# ---------------------------------------------------------------- painting

STEEL, RUST, COFFEE_BROWN = rgb(58, 60, 62), rgb(116, 72, 42), rgb(112, 68, 34)
AROUND = 2 * math.pi * PRINT_RADIUS


def chips(c, x, y, spots, seed, wrap=None):
    """Broken enamel at `spots` (x, y, radius in metres): dark steel, a rusty line and a lit lower edge."""
    ragged = noise(x * 430, y * 430, seed, 4) - .5
    for cx, cy, radius in spots:
        dx = x - cx
        if wrap:
            dx = (dx + wrap / 2) % wrap - wrap / 2
        near = (np.abs(dx) < radius * 3) & (np.abs(y - cy) < radius * 3)
        if not near.any():
            continue
        p, q, g = dx[near], y[near] - cy, ragged[near]
        d = np.hypot(p * .70, q) - radius * (.95 + 2.0 * g)
        light = d + .35 * q                  # the broken edge catches light from above
        k = c[near]
        k = mix(k, RUST, .45 * np.exp(-np.clip(d, 0, 1) / (radius * .22)))
        k = mix(k, STEEL * (.85 + .7 * (g[:, None] + .5)), step(.00025, -.00025, d))
        k = mix(k, rgb(246, 238, 216), .55 * np.exp(-((light + .0002) / .00030) ** 2) * (q < 0))
        c[near] = k
    return c


CONTACT = .20        # shade at the joint of body and handle, the same on both sides


def body_light(z):
    return (.86 + .16 * step(-.105, .06, z))[..., None]


def paint_outside(island, canvas, enamel):
    turn, s, place = island.pixels()
    z = np.interp(s, RUN[FOOT:SHOULDER + 1], [p[1] for p in PROFILE[FOOT:SHOULDER + 1]])
    around = turn * AROUND
    c = sample(enamel, turn * 2, -s * 2 / AROUND)[..., :3]
    c = c * body_light(z)
    # Warm grime climbs from the foot and hangs below the rim.
    cloud = noise(turn * 24, s * 45, 11, wrap=24)
    c = mix(c, rgb(176, 138, 92), .34 * step(-.060, -.104, z + .035 * (cloud - .5)) + .10 * step(.62, .85, cloud))
    up, down = RUN[SHOULDER] - s, s - RUN[FOOT]
    c = c * (1 - .40 * np.exp(-np.clip(up, 0, 1) / .0045) - .34 * np.exp(-np.clip(down, 0, 1) / .0045))[..., None]
    # Contact shadow around both roots of the handle.
    arc = (around + AROUND / 2) % AROUND - AROUND / 2
    for centre, half in ((.069, .019), (-.072, .020)):
        d = np.hypot(np.maximum(np.abs(arc) - .010, 0) / .0165, np.maximum(np.abs(z - centre) - .006, 0) / (half - .006)) - 1
        c = c * (1 - CONTACT * np.exp(-np.clip(d, 0, 9) / .55))[..., None]
    spots = [(-.140, -.0905, .0030), (-.215, -.0930, .0022), (-.060, -.0925, .0024), (.055, -.0915, .0032), (.170, -.0925, .0024),
             (.215, -.0900, .0030)]
    canvas[place] = chips(c, around, z, spots, 13, AROUND)


def paint_rim(island, canvas, teal):
    turn, s, place = island.pixels()
    t = (s - RUN[SHOULDER]) / (RUN[LIP] - RUN[SHOULDER])
    c = sample(teal, turn * 3, np.clip(t, 0, 1), wrap_v=False)[..., :3]
    # Light from above: the crown is bright, the underside falls into shadow.
    crown = np.exp(-((t - .60) / .20) ** 2)
    c = c * (.72 + .42 * crown)[..., None]
    streak = noise(turn * 12, t * 2, 21, 2, wrap=12)
    c = mix(c, rgb(150, 206, 200), .34 * np.exp(-((t - .56) / .05) ** 2) * step(.30, .75, streak))
    c = c * (1 - .45 * np.exp(-np.clip(t, 0, 1) / .10) - .30 * np.exp(-np.clip(1 - t, 0, 1) / .08))[..., None]
    around, across = turn * AROUND, s - RUN[SHOULDER]
    spots = [(.905, .55, .0040), (.880, .48, .0022), (.665, .30, .0036), (.36, .62, .0044), (.385, .75, .0020), (.12, .50, .0030),
             (.545, .78, .0024), (.79, .70, .0020), (.23, .28, .0024)]
    length = RUN[LIP] - RUN[SHOULDER]
    canvas[place] = chips(c, around, across, [(a * AROUND, b * length, r) for a, b, r in spots], 23, AROUND)


def stain(c, strength):
    """Coffee film: tints like a glaze instead of covering the enamel."""
    return c * (1 - np.asarray(strength)[..., None] * (1 - mix(np.ones(3), COFFEE_BROWN, .80)))


def paint_inside(island, canvas, enamel):
    turn, s, place = island.pixels()
    z = PROFILE[LIP][1] - (s - RUN[LIP])
    c = sample(enamel, turn * 2, s * 2 / AROUND)[..., :3]
    c = c * (.80 + .19 * step(-.080, .095, z))[..., None]
    wave = .0022 * (noise(turn * 9, z * 0, 31, 3, wrap=9) - .5)
    film = .10 * step(.084, .076, z + wave)
    # Tide lines at the levels the coffee rests at, dried unevenly.
    for i, strength in enumerate((.9, .30, .65, .20, .50)):
        level = COFFEE_FULL - i * (COFFEE_FULL - COFFEE_EMPTY) / 5
        broken = strength * step(.30, .68, noise(turn * 6, z * 0 + i * 7.7, 33, 3, wrap=6))
        d = z + wave * 1.5 - level
        film = film + broken * (.30 * np.exp(-(d / .0009) ** 2) + .16 * np.exp(-np.abs(d + .003) / .0045) * (d < 0))
    c = stain(c, film)
    c = c * (1 - .28 * np.exp(-np.clip(.100 - z, 0, 1) / .005))[..., None]
    canvas[place] = c


def paint_bottom(island, canvas, enamel, marks):
    x, y, place = island.pixels()
    r = np.hypot(x, y)
    c = sample(enamel, x * 4 + .3, y * 4 + .6)[..., :3]
    c = c * (1 - .24 * step(.045, .080, r) + .08 * step(.082, .094, r))[..., None]
    film = .08 + .16 * step(.054, .074, r) + .12 * step(.40, .75, noise(x * 45, y * 45, 43))
    c = stain(c, film * step(.094, .080, r))
    # The ring of the last coffee dried where the floor starts to rise.
    size = .073
    mark = sample(marks, .5 + .5 * np.clip(x / size, -1, 1), .5 - .5 * np.clip(y / size, -1, 1), wrap_v=False)
    canvas[place] = mix(c, mark[..., :3] * .82, np.clip(mark[..., 3] * 1.7, 0, .8) * (r < size * 1.02))


def paint_underside(island, canvas, enamel, teal):
    x, y, place = island.pixels()
    r = np.hypot(x, y)
    turn = np.arctan2(y, x) / (2 * math.pi)
    c = sample(enamel, x * 4, y * 4)[..., :3] * .80
    c = mix(c, rgb(150, 112, 72), .30 * noise(x * 50, y * 50, 51))
    foot = sample(teal, turn * 3, np.full(x.shape, .5))[..., :3]
    c = mix(c, foot, step(RUN[2] - .0012, RUN[2] - .0004, r))
    c = c * (1 - .40 * np.exp(-np.abs(r - RUN[2]) / .004))[..., None]
    # The foot has been set down many times.
    worn = np.exp(-((r - (RUN[3] + RUN[4]) / 2) / .0026) ** 2) * step(.40, .62, noise(x * 130, y * 130, 53, 3))
    canvas[place] = mix(c, STEEL * 1.2, worn * .85)


def paint_handle(island, canvas, enamel):
    run, girth, place = island.pixels()
    around = girth / GIRTH[-1]
    c = sample(enamel, run * 4, around * .45)[..., :3]
    ends = np.clip(np.minimum(run, HANDLE_RUN[-1] - run), 0, 1)
    middle = (GIRTH[3] + GIRTH[4]) / 2
    outer = np.exp(-((girth - middle) / (.24 * GIRTH[-1])) ** 2)
    low = run / HANDLE_RUN[-1]
    # The roots take the colour of the wall and only then turn into the bar.
    own = step(.003, .026, ends)
    light = (.80 + .22 * outer) * (1 - .14 * step(.4, 1, low))
    wall = body_light(np.where(low < .5, .069, -.072))[..., 0]
    c = c * (light * own + wall * (1 - own))[..., None]
    c = mix(c, rgb(176, 138, 92), .22 * own * step(.45, .80, noise(run * 60, around * 5, 61)) * (1 - outer * .6))
    c = c * (1 - CONTACT * np.exp(-np.clip(ends - .003, 0, 1) / .009))[..., None]
    thumb = np.hypot((run - HANDLE_RUN[3] - .002) / .019, (girth - middle) / .013)
    c = mix(c, rgb(252, 247, 232), .38 * step(1.25, .55, thumb))      # polished by thumbs
    a, b = HANDLE_RUN, GIRTH
    spots = [(a[6], b[3], .0036), (a[6] + .009, b[3] + .003, .0018), (a[9], b[4] + .001, .0030), (a[12], b[3], .0040), (a[12] - .010, b[3], .0018),
             (a[4], b[4] + .002, .0022), (a[8], b[2], .0020)]
    canvas[place] = chips(c, run, girth, spots, 63)


def paint_coffee(island, canvas, picture):
    x, y, place = island.pixels()
    # The corners of the picture are not coffee: hold the colour of the crema outside the circle.
    r = np.maximum(np.hypot(x, y) / COFFEE_EDGE, 1e-9)
    keep = np.minimum(r, .975) / r
    c = sample(picture, .5 + .5 * keep * x / COFFEE_EDGE, .5 - .5 * keep * y / COFFEE_EDGE)[..., :3]
    canvas[place] = c * (1 - .30 * np.exp(-np.clip(1 - r, 0, 1) / .02))[..., None]


def add_print(canvas, label):
    """Lay one label on the print side, undistorted and slightly worn."""
    island = ISLANDS['front']
    solid = np.argwhere(label[..., 3] > .02)
    (y0, x0), (y1, x1) = solid.min(0), solid.max(0) + 1
    label = label[y0:y1, x0:x1]
    w = round(PRINT_WIDTH * FRONT_SCALE)
    h = round(w * label.shape[0] / label.shape[1])
    ink = np.clip(resize(np.dstack([label[..., :3] * label[..., 3:], label[..., 3]]), h, w), 0, 1)
    middle = np.interp(PRINT_Z, [p[1] for p in PROFILE[FOOT:SHOULDER + 1]], RUN[FOOT:SHOULDER + 1])
    x = round(island.x + island.w / 2 - w / 2)
    y = round(island.y + (island.b1 - middle) / (island.b1 - island.b0) * island.h - h / 2)
    place = slice(y, y + h), slice(x, x + w)
    under = canvas[place]
    px, py = np.meshgrid(np.arange(w) / FRONT_SCALE, np.arange(h) / FRONT_SCALE)
    scuffs = step(.70, .80, noise(px * 420 + py * 160, py * 900, 71, 3)) * step(.45, .70, noise(px * 40, py * 40, 73, 2))
    keep = 1 - .45 * scuffs
    out = canvas.copy()
    # The shade of the enamel (grime, contact shadows) also falls on the ink.
    shade = np.clip(under.mean(2, keepdims=True) / .88, .75, 1.04)
    out[place] = under * (1 - ink[..., 3:] * keep[..., None]) + ink[..., :3] * keep[..., None] * shade
    return out


def write_textures():
    enamel, teal = read_png('Enamel.png'), read_png('Rim.png')
    canvas = np.full((ATLAS * SUPER, ATLAS * SUPER, 3), rgb(196, 184, 156))
    for side in ('front', 'back'):
        paint_outside(ISLANDS[side], canvas, enamel)
    paint_underside(ISLANDS['underside'], canvas, enamel, teal)
    paint_coffee(ISLANDS['coffee'], canvas, read_png('Coffee.png'))
    paint_inside(ISLANDS['inside'], canvas, enamel)
    paint_bottom(ISLANDS['bottom'], canvas, enamel, read_png('Stain.png'))
    paint_handle(ISLANDS['handle'], canvas, enamel)
    paint_rim(ISLANDS['rim'], canvas, teal)
    canvas = np.clip(canvas, 0, 1).reshape(ATLAS, SUPER, ATLAS, SUPER, 3).mean((1, 3))
    numbers = sorted(int(path.stem.removeprefix('Label')) for path in labels.glob('Label*.png'))
    if not numbers or numbers[0] != 1:
        raise RuntimeError(f'Label1.png is missing in {labels}')
    for n in numbers:
        write_png(textures / f'QuotaMugVariant{n}BaseColor.png', add_print(canvas, read_png(f'Label{n}.png', labels)))
    (textures / 'QuotaMugBaseColor.png').write_bytes((textures / 'QuotaMugVariant1BaseColor.png').read_bytes())
    steam = read_png('MugSteam.png')
    if steam.shape != (512, 512, 4):
        raise RuntimeError(f'MugSteam.png: expected 512x512, got {steam.shape}')
    steam[..., :3] = 1
    edges = [0, 255, 256, 511]
    if steam[edges, :, 3].any() or steam[:, edges, 3].any():
        raise RuntimeError('MugSteam.png: the alpha must be 0 on the edges of all four cells')
    write_png(textures / 'MugSteam.png', steam)


# ---------------------------------------------------------------- meshes

class Builder:
    def __init__(self):
        self.bm = bmesh.new()
        self.layer = self.bm.loops.layers.uv.new('UVMap')
        self.normals = {}

    def ring(self, points):
        return [self.bm.verts.new(p) for p in points]

    def circle(self, r, z):
        return self.ring([(r * math.cos(a), r * math.sin(a), z) for a in np.arange(SEGMENTS) * 2 * math.pi / SEGMENTS])

    def face(self, verts, uvs):
        face = self.bm.faces.new(verts)
        face.smooth = True
        for loop, uv in zip(face.loops, uvs):
            loop[self.layer].uv = uv

    def band(self, a, b, place):
        """Quads between two rings; place(corner, ring) gives the UV, corners run on past the last one."""
        n = len(a)
        for i in range(n):
            k = (i + 1) % n
            self.face((a[i], a[k], b[k], b[i]), (place(i, i, 0), place(i, i + 1, 0), place(i, i + 1, 1), place(i, i, 1)))

    def fan(self, ring, hub, up, place):
        for i in range(len(ring)):
            k = (i + 1) % len(ring)
            verts = (ring[i], ring[k], hub) if up else (ring[k], ring[i], hub)
            self.face(verts, [place(v) for v in verts])

    def mesh(self, name):
        """Normals weighted by area keep the long walls straight and round only the bends."""
        normals = []
        for v in self.bm.verts:
            total = Vector()
            for face in v.link_faces:
                face.normal_update()
                total += face.normal * face.calc_area()
            normals.append(self.normals.get(v, total.normalized()))
        bmesh.ops.triangulate(self.bm, faces=[f for f in self.bm.faces if len(f.verts) > 3], quad_method='FIXED')
        mesh = bpy.data.meshes.new(name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        mesh.normals_split_custom_set_from_vertices(normals)
        return mesh


def polar(island, radius):
    """UV of a ring corner on a disc island, by its length along the outline."""
    def place(corner, r):
        a = 2 * math.pi * corner / SEGMENTS
        return ISLANDS[island].uv(r * math.cos(a), r * math.sin(a))
    return lambda column, corner, end: place(corner, radius[end])


def build_mug():
    b = Builder()
    rings = [None] + [b.circle(r, z) for r, z in PROFILE[1:-1]] + [None]
    last = len(PROFILE) - 1

    def flat(island, r):
        def place(v):
            q = math.hypot(v.co.x, v.co.y)
            return ISLANDS[island].uv(*((v.co.x * r / q, v.co.y * r / q) if q else (0, 0)))
        return place
    b.fan(rings[1], b.bm.verts.new((0, 0, PROFILE[0][1])), False, flat('underside', RUN[1]))
    for j in range(1, last - 1):
        run = RUN[j], RUN[j + 1]
        if j < FOOT:
            place = polar('underside', run)
        elif j < SHOULDER:
            def place(column, corner, end):
                back = column < SEGMENTS // 2
                return ISLANDS['back' if back else 'front'].uv(corner / SEGMENTS - (0 if back else 1), run[end])
        elif j < FLOOR:
            def place(column, corner, end):
                return ISLANDS['rim' if j < LIP else 'inside'].uv(corner / SEGMENTS, run[end])
        else:
            place = polar('bottom', (INSIDE[j], INSIDE[j + 1]))
        b.band(rings[j], rings[j + 1], place)
    b.fan(rings[last - 1], b.bm.verts.new((0, 0, PROFILE[last][1])), True, flat('bottom', INSIDE[last - 1]))

    bars = [b.ring(section(s)) for s in STATIONS]
    for j, (a, c) in enumerate(zip(bars, bars[1:])):
        # The seam runs along the inner face, on the side away from the print.
        b.band(a[7:] + a[:7], c[7:] + c[:7], lambda column, corner, end: ISLANDS['handle'].uv(HANDLE_RUN[j + end], GIRTH[corner]))
    for v in bars[0] + bars[-1]:
        # Shaded like the wall it runs into, so no notch shows at the joint.
        b.normals[v] = Vector((v.co.x, v.co.y, 0)).normalized()
    return b.mesh('QuotaMug')


def build_coffee():
    b = Builder()
    edge, inner = b.circle(COFFEE_EDGE, .0010), b.circle(INNER - .0050, 0)
    b.band(edge, inner, polar('coffee', (COFFEE_EDGE, INNER - .0050)))
    b.fan(inner, b.bm.verts.new((0, 0, 0)), True, lambda v: ISLANDS['coffee'].uv(v.co.x, v.co.y))
    return b.mesh('QuotaMugCoffee')


# ---------------------------------------------------------------- files

def atlas_material():
    material = bpy.data.materials.new('QuotaMugAtlas')
    material.use_nodes = True
    material.use_backface_culling = True
    bsdf = material.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Metallic'].default_value = .12
    bsdf.inputs['Roughness'].default_value = .35
    texture = material.node_tree.nodes.new('ShaderNodeTexImage')
    texture.image = bpy.data.images.load(str(textures / 'QuotaMugBaseColor.png'), check_existing=False)
    material.node_tree.links.new(texture.outputs['Color'], bsdf.inputs['Base Color'])
    return material


def pack_and_save():
    data = (textures / 'QuotaMugBaseColor.png').read_bytes()
    images = [node.image for material in bpy.data.materials if material.node_tree
              for node in material.node_tree.nodes if node.type == 'TEX_IMAGE' and node.image]
    if len(images) != 1:
        raise RuntimeError('Expected exactly one atlas image in QuotaMug.blend')
    images[0].pack(data=data, data_len=len(data))
    images[0].filepath = '//../Assets/MoreScrapItems/Textures/QuotaMugBaseColor.png'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path), relative_remap=False)


def write_blend():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    material = atlas_material()
    corners, triangles = [], 0
    for mesh, z in ((build_mug(), 0), (build_coffee(), COFFEE_FULL)):
        mesh.materials.append(material)
        obj = bpy.data.objects.new(mesh.name, mesh)
        obj.location.z = z
        scene.collection.objects.link(obj)
        corners += [(v.co.x, v.co.y, v.co.z + z) for v in mesh.vertices]
        triangles += len(mesh.polygons)
    for name, location in EMPTIES.items():
        empty = bpy.data.objects.new(name, None)
        empty.location, empty.empty_display_size = location, .02
        scene.collection.objects.link(empty)
    pack_and_save()
    corners = np.array(corners)
    entry = {'triangles': triangles, 'objects': 2, 'materials': 1, 'texture': f'{ATLAS}x{ATLAS}',
             'bounds': [corners.min(0).round(7).tolist(), corners.max(0).round(7).tolist()]}
    report = json.loads(report_path.read_text(encoding='utf-8')) if report_path.is_file() else {}
    report['QuotaMug'] = entry
    report_path.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(f'MUG {triangles} triangles, bounds {entry["bounds"]}')


def add_steam(scene, camera, wisps):
    """Quads with one steam cell each, facing the camera: (cell, x, z, width, height, strength)."""
    image = bpy.data.images.load(str(textures / 'MugSteam.png'), check_existing=False)
    turn = camera.rotation_euler.to_quaternion()
    right, up = turn @ Vector((1, 0, 0)), turn @ Vector((0, 1, 0))
    for n, (cell, x, z, w, h, strength) in enumerate(wisps):
        middle = Vector((0, 0, z)) + right * x
        mesh = bpy.data.meshes.new('Steam')
        mesh.from_pydata([middle + right * a * w / 2 + up * b * h / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(0, 1, 2, 3)])
        layer = mesh.uv_layers.new(name='UVMap')
        for loop, (u, v) in zip(layer.data, ((0, 0), (1, 0), (1, 1), (0, 1))):
            loop.uv = (cell % 2 + u) / 2, (cell // 2 + v) / 2
        material = bpy.data.materials.new(f'Steam{n}')
        material.use_nodes = True
        nodes, links = material.node_tree.nodes, material.node_tree.links
        nodes.clear()
        texture, scale = nodes.new('ShaderNodeTexImage'), nodes.new('ShaderNodeMath')
        texture.image = image
        scale.operation = 'MULTIPLY'
        scale.inputs[1].default_value = strength
        clear, glow, blend, output = (nodes.new(kind) for kind in (
            'ShaderNodeBsdfTransparent', 'ShaderNodeEmission', 'ShaderNodeMixShader', 'ShaderNodeOutputMaterial'))
        glow.inputs['Color'].default_value = (.92, .95, 1, 1)
        links.new(texture.outputs['Alpha'], scale.inputs[0])
        links.new(scale.outputs[0], blend.inputs[0])
        links.new(clear.outputs[0], blend.inputs[1])
        links.new(glow.outputs[0], blend.inputs[2])
        links.new(blend.outputs[0], output.inputs['Surface'])
        mesh.materials.append(material)
        obj = bpy.data.objects.new('Steam', mesh)
        obj.visible_shadow = obj.visible_diffuse = obj.visible_glossy = False
        scene.collection.objects.link(obj)


def render_icon():
    """Three-quarter view of the saved model on a transparent background, for the inventory and the package."""
    bpy.ops.wm.open_mainfile(filepath=str(blend_path))
    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new('IconWorld')
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes.get('Background') or scene.world.node_tree.nodes.new('ShaderNodeBackground')
    background.inputs['Color'].default_value = (.80, .85, .92, 1)
    background.inputs['Strength'].default_value = .55
    for location, energy, size in (((-.50, -.60, .70), 9, .4), ((.7, -.35, .15), 2.5, .4)):
        light = bpy.data.lights.new('IconLight', 'AREA')
        light.energy, light.size, light.shape = energy, size, 'DISK'
        lamp = bpy.data.objects.new('IconLight', light)
        lamp.location = location
        lamp.rotation_euler = (-Vector(location)).to_track_quat('-Z', 'Y').to_euler()
        scene.collection.objects.link(lamp)
    camera = bpy.data.objects.new('IconCamera', bpy.data.cameras.new('IconCamera'))
    scene.collection.objects.link(camera)
    direction = Vector((.16, -1, .58)).normalized()
    camera.location = direction * 1.5 + Vector((.037, 0, .030))
    camera.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = .325
    scene.camera = camera
    add_steam(scene, camera, [(2, -.028, .142, .110, .120, .95), (3, .030, .134, .095, .105, .80)])
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 64
    scene.view_settings.view_transform = 'Standard'
    scene.render.resolution_x = scene.render.resolution_y = 512
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.filepath = str(models / 'QuotaMugIcon.png')
    bpy.ops.render.render(write_still=True)
    icon = bpy.data.images.load(str(models / 'QuotaMugIcon.png'), check_existing=False)
    icon.scale(256, 256)
    icon.filepath_raw = str(root / 'packaging/icon.png')
    icon.file_format = 'PNG'
    icon.save()


write_textures()
if args.textures_only:
    bpy.ops.wm.open_mainfile(filepath=str(blend_path))
    pack_and_save()
else:
    write_blend()
if not args.skip_icon:
    render_icon()
print('QUOTA_MUG_COMPLETE')
