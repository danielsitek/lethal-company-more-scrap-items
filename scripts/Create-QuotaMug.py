"""Build the enamelled tin mug: mesh, coffee, 1024 px atlases with the seven prints, steam and inventory icon.

  blender --background --python-exit-code 1 --python scripts/Create-QuotaMug.py -- --project-root .

--textures-only  keep the saved mesh; read the sources again, rewrite the atlases, pack them and render the icons
--skip-icon      skip both icon renders, still write the atlases and the Blender file
--package-icon-only  render only packaging/icon.png from the saved model and existing atlas

Sources: Art/Source/QuotaMug (enamel grain, speckles, coffee, stains, steam) and Art/Source/QuotaMugLabels.
LOOKS gives every Label<n>.png its enamel colours; the result is QuotaMugVariant<n>BaseColor.png. QuotaMugBaseColor.png is a copy of look 1.
Metres, Z up, origin on the body axis at half height, handle towards +X.
The print faces +Y, away from a right-handed holder; the side towards the holder (-Y) is plain enamel.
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
mode = parser.add_mutually_exclusive_group()
mode.add_argument('--package-icon-only', action='store_true')
mode.add_argument('--textures-only', action='store_true')
parser.add_argument('--skip-icon', action='store_true')
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
if args.package_icon_only and args.skip_icon:
    parser.error('--package-icon-only cannot be combined with --skip-icon')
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
INNER = .084         # vertical inside wall, radius of the coffee
COFFEE_FULL, COFFEE_EMPTY = .065, -.065
COFFEE_EDGE = INNER + .0004      # reaches into the wall
EMPTIES = {'CoffeeFull': (0, 0, COFFEE_FULL), 'CoffeeEmpty': (0, 0, COFFEE_EMPTY), 'SteamOrigin': (0, 0, COFFEE_FULL + .005),
           'MouthPoint': (0, -.090, .093)}
PRINT_WIDTH, PRINT_HEIGHT, PRINT_Z = .160, .146, -.004     # the print fits into this box, undistorted
BODY = .089          # straight outside wall
BEAD, WIRE = (.090, .090), .005      # wire rolled into the rim: centre (radius, height) and its own radius

# Outline of the body as (radius, height), from the middle of the underside over the rim to the inside bottom.
PROFILE = [(0, -.0910), (.0790, -.0915), (.0825, -.0950), (.0858, -.0950), (.0881, -.0941), (BODY, -.0918), (BODY, .0850),
           *((BEAD[0] + WIRE * math.cos(math.radians(a)), BEAD[1] + WIRE * math.sin(math.radians(a))) for a in (-50, 0, 45, 90, 135, 180)),
           (INNER, .0858), (INNER, -.0550), (.0815, -.0670), (.0740, -.0743), (.0640, -.0768), (0, -.0770)]
FOOT, SHOULDER, LIP, FLOOR = 3, 6, 13, 14     # last ring of the underside, the outside, the rim and the inside wall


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

def handle_stations():
    """(x, z, outward x, outward z, thickness, half width, how far it follows the wall) from the upper to the lower tab.

    One strip of sheet metal, given by its inner face: tab up the wall, flat thumb rest, ear, tab down the wall.
    """
    top, bottom, wall = .0735, -.0505, BODY - .001     # the tabs sink 1 mm into the wall
    upper, lower, lean = .026, .030, 6                             # corner radii, lean of the ear in degrees
    strip, half = .007, .016
    # A shorter upper tab clears the rolled rim without moving the thumb rest.
    bend = .0080
    out = [(wall, top + .0115, 1, 0, .0026, .0105, 1), (wall, top + .0100, 1, 0, .0040, .0155, 1), (wall, top + bend, 1, 0, .0055, half, 1)]
    k = bend * math.sqrt(.5)
    out += [(wall + bend - k, top + bend - k, math.sqrt(.5), math.sqrt(.5), .0065, half, .5), (wall + bend, top, 0, 1, strip, half, 0)]
    ear = []
    x, z = .153 - upper, top - upper
    for a in (90, 70, 52, 34, 17, 0, -lean):
        ear.append((x + upper * math.cos(math.radians(a)), z + upper * math.sin(math.radians(a)), a))
    # The straight side leans in and runs into the lower corner without a kink.
    c, d = math.cos(math.radians(lean)), math.sin(math.radians(lean))
    z = bottom + lower
    x = ear[-1][0] - (ear[-1][1] - (z - lower * d)) * d / c - lower * c
    side = [(x + lower * math.cos(math.radians(a)), z + lower * math.sin(math.radians(a)), a) for a in (-lean, -23, -40, -57, -74, -90)]
    ear += [((ear[-1][0] + side[0][0]) / 2, (ear[-1][1] + side[0][1]) / 2, -lean)] + side
    out += [(x, z, round(math.cos(math.radians(a)), 9), math.sin(math.radians(a)), strip, half, 0) for x, z, a in ear]
    bend = .0100
    k = bend * math.sqrt(.5)
    out += [(wall + bend, bottom, 0, -1, strip, half, 0), (wall + bend - k, bottom - bend + k, math.sqrt(.5), -math.sqrt(.5), .0065, half, .5),
            (wall, bottom - bend, 1, 0, .0055, half, 1), (wall, bottom - .0200, 1, 0, .0040, .0155, 1), (wall, bottom - .0230, 1, 0, .0026, .0105, 1)]
    return out


def section(station):
    """Eight corners of the strip: flat faces, narrow rounded edges."""
    x, z, nx, nz, t, w, follow = station
    corner = BODY * np.array((math.cos(2 * math.pi / SEGMENTS), math.sin(2 * math.pi / SEGMENTS)))
    points = []
    for y, d in ((w, .3), (w, .7), (.87 * w, 1), (-.87 * w, 1), (-w, .7), (-w, .3), (-.87 * w, 0), (.87 * w, 0)):
        # The tabs lie on the two facets of the wall that meet at the handle.
        points.append((x + nx * d * t - follow * (BODY - corner[0]) * abs(y) / corner[1], y, z + nz * d * t))
    return points


def lengths(points):
    p = np.array(points, float)
    return np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]


RUN = lengths(PROFILE)                    # length along the outline
INSIDE = RUN[-1] - RUN                    # the same, from the middle of the inside bottom
STATIONS = handle_stations()
HANDLE_RUN = lengths([np.mean(section(s), axis=0) for s in STATIONS])
GIRTH = lengths([section(STATIONS[8])[i] for i in (7, 0, 1, 2, 3, 4, 5, 6, 7)])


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


# Both halves of the wall, seen from outside. Angles in turns: 0 is the handle, .25 the middle of the print, -.25 the holder.
PRINT_SCALE = 700 / (math.pi * BODY)     # pixels per metre on the print
WALL_HEIGHT = round((RUN[SHOULDER] - RUN[FOOT]) * PRINT_SCALE)
ISLANDS = dict(
    print=Island(10, 10, 700, WALL_HEIGHT, 0, .5, RUN[FOOT], RUN[SHOULDER]),
    plain=Island(726, 10, 288, WALL_HEIGHT, -.5, 0, RUN[FOOT], RUN[SHOULDER], turned=True),
    coffee=disc(10, 555, 400, COFFEE_EDGE),
    inside=Island(426, 555, 434, 190, 0, 1, RUN[LIP], RUN[FLOOR]),
    underside=disc(876, 555, 138, RUN[FOOT] + .0005),
    bottom=disc(426, 761, 180, INSIDE[FLOOR] + .0005),
    handle=Island(622, 761, 392, 194, 0, HANDLE_RUN[-1], 0, GIRTH[-1]),
    rim=Island(10, 974, 1004, 40, 0, 1, RUN[SHOULDER], RUN[LIP]))
for i, (one, a) in enumerate(ISLANDS.items()):
    for other, b in list(ISLANDS.items())[i + 1:]:
        if abs(a.x * 2 + a.w - b.x * 2 - b.w) < a.w + b.w + 4 * PAD and abs(a.y * 2 + a.h - b.y * 2 - b.h) < a.h + b.h + 4 * PAD:
            raise RuntimeError(f'Atlas islands {one} and {other} overlap')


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

STEEL, RUST, GROUND, COFFEE_BROWN = rgb(66, 64, 62), rgb(128, 68, 32), rgb(226, 220, 204), rgb(112, 68, 34)
INSIDE_ENAMEL = rgb(236, 226, 200)       # the same in every mug
BLACK = rgb(32, 33, 37)
# Enamel of the wall, of the rim and of the outer face of the handle; strength of the white speckles.
LOOKS = {
    1: (rgb(236, 222, 186), rgb(32, 48, 102), rgb(32, 48, 102), 0),         # ai slop
    2: (rgb(238, 224, 188), rgb(142, 26, 32), rgb(142, 26, 32), 0),         # Ringhoffer 240
    3: (rgb(212, 211, 204), BLACK, rgb(220, 86, 28), 0),                    # Mazacka
    4: (rgb(30, 70, 50), BLACK, BLACK, .9),                                 # coffee
    5: (rgb(222, 164, 30), BLACK, BLACK, 0),                                # paranoid
    6: (rgb(30, 44, 90), rgb(232, 227, 212), rgb(232, 227, 212), .9),       # company
    7: (rgb(142, 192, 220), rgb(236, 233, 222), rgb(236, 233, 222), 0),     # lazy
}
AROUND = 2 * math.pi * BODY
# Centre and half height of each tab, from its end to the flat strip.
TABS = [((a[1] + b[1]) / 2, abs(a[1] - b[1]) / 2)
        for a, b in ((STATIONS[0], STATIONS[4]), (STATIONS[-1], STATIONS[-5]))]


def coat(grain, colour, u, v):
    """Enamel of one colour with the cloudy grain of the picture."""
    return sample(grain, u, v)[..., :3] * colour


def gleam(c, amount):
    """Light (above 0) or shade; adds a little white, so it also shows on dark enamel."""
    lit, dark = np.clip(amount, 0, 1)[..., None], np.clip(-amount, 0, 1)[..., None]
    return (c + (1 - c) * lit * .7) * (1 - dark)


def spots_field(x, y, spots, wrap=None):
    """Distance to the nearest of `spots` (x, y, radius, stretch along x) in metres, below 0 inside."""
    d = np.full(x.shape, 1.0)
    for cx, cy, radius, stretch in spots:
        dx = x - cx
        if wrap:
            dx = (dx + wrap / 2) % wrap - wrap / 2
        d = np.minimum(d, np.hypot(dx / stretch, y - cy) - radius)
    return d


def scatter(rng, count, length, low, high, big):
    """Damage along an edge: a few larger breaks with splinters around them, small nicks between."""
    spots = []
    for i in range(count):
        x, y = (i + rng.uniform(.1, .9)) * length / count, rng.uniform(low, high)
        size = rng.uniform(.6, 1) * big if i % 3 == 0 else rng.uniform(.0005, .0013)
        spots.append((x, y, size, rng.uniform(1.3, 2.8)))
        for _ in range(3 if i % 3 == 0 else 0):
            spots.append((x + rng.uniform(-4, 4) * size, y + rng.uniform(-1.2, 1.2) * size, rng.uniform(.0004, .0011), rng.uniform(1, 2)))
    return spots


def chips(c, d, x, y, seed):
    """Enamel broken where d < 0: a white rim of ground coat, a rusty line and dark steel in the middle."""
    near = d < .008
    if not near.any():
        return c
    p, q = x[near], y[near]
    fine = noise(p * 700, q * 700, seed, 3) - .5
    d = d[near] + .0042 * (noise(p * 230, q * 230, seed + 5, 4) - .5) + .0010 * fine
    k = c[near]
    k = mix(k, RUST, .42 * np.exp(-np.clip(d, 0, 1) / .0011) * step(.35, .65, noise(p * 90, q * 90, seed + 7, 2)))
    k = mix(k, GROUND, .92 * step(.00022, -.00012, d))
    ground = .00025 + .0022 * step(.42, .80, noise(p * 170, q * 170, seed + 9, 2))
    steel = mix(STEEL * (1.05 + 1.1 * fine[:, None]), RUST * (1 + .8 * fine[:, None]), step(.42, .66, noise(p * 210, q * 210, seed + 11, 3)))
    steel = mix(steel, RUST * .62, .8 * np.exp(-np.clip(-ground - d, 0, 1) / .0004))
    c[near] = mix(k, steel, step(.0002, -.0002, d + ground))
    return c


def dent(c, x, y, cx, cy, w, h, depth):
    """A shallow dent, painted only: shade under its upper edge, light on the lower one."""
    p, q = (x - cx) / w, (y - cy) / h
    p, q = p + .25 * q, q - .18 * p
    fall = np.exp(-(p * p + q * q) ** 1.5)
    crease = np.exp(-((q + .10 * p * p + .52) / .07) ** 2) * step(1.1, .5, np.abs(p))
    return gleam(c, depth * (-1.5 * q * fall + .55 * crease))


CONTACT = .34        # shade at the joints of body and handle


def body_light(z):
    return (.88 + .14 * step(-.090, .06, z))[..., None]


def paint_outside(island, canvas, look, seed, grain, speckles):
    body, _, _, speckled = look
    turn, s, place = island.pixels()
    z = np.interp(s, RUN[FOOT:SHOULDER + 1], [p[1] for p in PROFILE[FOOT:SHOULDER + 1]])
    around = turn * AROUND
    c = coat(grain, body, turn * 2, -s * 2 / AROUND)
    if speckled:
        for repeat, shift in ((1, 0), (1, .43), (2, .71)):
            dots = sample(speckles, turn * repeat + shift, shift - s * repeat / AROUND)
            c = mix(c, dots[..., :3] * .94, np.clip(dots[..., 3] * 1.4, 0, 1) * speckled)
    c = c * body_light(z)
    # Grime climbs from the bottom and hangs below the bead.
    cloud = noise(turn * 24, s * 45, 11, wrap=24)
    c = mix(c, c * rgb(196, 160, 112), .46 * step(-.059, -.093, z + .035 * (cloud - .5)) + .16 * step(.62, .85, cloud))
    c = dent(c, around, z, .238, -.056, .020, .013, .26)
    c = dent(c, around, z, -.188, -.020, .026, .016, .26)
    up, down = RUN[SHOULDER] - s, s - RUN[FOOT]
    c = c * (1 - .46 * np.exp(-np.clip(up, 0, 1) / .0032))[..., None]
    c = gleam(c, .30 * np.exp(-((down - .0052) / .0011) ** 2))      # light on the tight bottom edge
    c = c * (1 - .34 * np.exp(-np.clip(down, 0, 1) / .0020))[..., None]
    # Contact shadow and rust around both tabs of the handle; the rust runs down the wall.
    arc = (around + AROUND / 2) % AROUND - AROUND / 2
    for centre, half in TABS:
        d = np.hypot(np.maximum(np.abs(arc) - .0145, 0), np.maximum(np.abs(z - centre) - half + .0015, 0)) - .0015
        c = c * (1 - CONTACT * np.exp(-np.clip(d, 0, 1) / .0050))[..., None]
        patchy = step(.38, .70, noise(turn * 84, s * 150, 15, 3, wrap=84))
        c = mix(c, RUST, .75 * patchy * np.exp(-np.clip(d, 0, 1) / .0013))
        below = centre - half - z
        run = step(.50, .78, noise(turn * 140, s * 3, 17, 2, wrap=140)) * (np.abs(arc) < .0155)
        c = mix(c, RUST, .34 * run * step(-.001, .001, below) * np.exp(-np.clip(below, 0, 1) / .012))
    rng = np.random.RandomState(100 + seed)
    # The mug stands and knocks on its bottom edge: broken there almost all around.
    height = s - RUN[SHOULDER] + PROFILE[SHOULDER][1]       # goes on evenly around the bottom edge
    field = np.minimum(spots_field(around, height, scatter(rng, 18, AROUND, -.0965, -.0905, .0046), AROUND),
                       spots_field(around, height, [(.238, -.064, .0016, 1.4), (.040, .0805, .0018, 1.5), (.205, .0780, .0012, 1.2), (-.178, -.012, .0017, 1.6),
                                               (-.098, .058, .0012, 1.2), (-.166, .0805, .0026, 1.7), (-.060, -.078, .0014, 1.3)], AROUND))
    canvas[place] = chips(c, field, around, height, 13 + 20 * seed)


def paint_rim(island, canvas, look, seed, grain):
    turn, s, place = island.pixels()
    t = (s - RUN[SHOULDER]) / (RUN[LIP] - RUN[SHOULDER])
    c = coat(grain, look[1], turn * 5, s * 5 / AROUND)
    # Thin wire: a sharp light on the crown, falling off quickly to both sides.
    streak = .55 + .45 * step(.25, .70, noise(turn * 14, t * 2, 21, 2, wrap=14))
    c = c * (.74 + .32 * np.exp(-((t - .52) / .24) ** 2))[..., None]
    c = gleam(c, .34 * streak * np.exp(-((t - .50) / .050) ** 2) + .10 * np.exp(-((t - .34) / .03) ** 2))
    c = c * (1 - .50 * np.exp(-np.clip(t, 0, 1) / .09) - .35 * np.exp(-np.clip(1 - t, 0, 1) / .07))[..., None]
    around, across = turn * AROUND, s - RUN[SHOULDER]
    rng = np.random.RandomState(200 + seed)
    length = RUN[LIP] - RUN[SHOULDER]
    field = spots_field(around, across, scatter(rng, 15, AROUND, .25 * length, .75 * length, .0036), AROUND)
    canvas[place] = chips(c, field, around, across, 23 + 20 * seed)


def stain(c, strength):
    """Coffee film: tints like a glaze instead of covering the enamel."""
    return c * (1 - np.asarray(strength)[..., None] * (1 - mix(np.ones(3), COFFEE_BROWN, .80)))


def paint_inside(island, canvas, grain):
    turn, s, place = island.pixels()
    z = PROFILE[LIP][1] - (s - RUN[LIP])
    c = coat(grain, INSIDE_ENAMEL, turn * 2, s * 2 / AROUND)
    c = c * (.80 + .19 * step(COFFEE_EMPTY, .080, z))[..., None]
    wave = .0022 * (noise(turn * 9, z * 0, 31, 3, wrap=9) - .5)
    film = .10 * step(COFFEE_FULL + .004, COFFEE_FULL - .004, z + wave)
    # Tide lines at the levels the coffee rests at, dried unevenly.
    for i, strength in enumerate((.9, .30, .65, .20, .50)):
        level = COFFEE_FULL - i * (COFFEE_FULL - COFFEE_EMPTY) / 5
        broken = strength * step(.30, .68, noise(turn * 6, z * 0 + i * 7.7, 33, 3, wrap=6))
        d = z + wave * 1.5 - level
        film = film + broken * (.30 * np.exp(-(d / .0009) ** 2) + .16 * np.exp(-np.abs(d + .003) / .0045) * (d < 0))
    c = stain(c, film)
    c = c * (1 - .28 * np.exp(-np.clip(PROFILE[SHOULDER][1] - z, 0, 1) / .005))[..., None]
    canvas[place] = c


def paint_bottom(island, canvas, grain, marks):
    x, y, place = island.pixels()
    r = np.hypot(x, y)
    c = coat(grain, INSIDE_ENAMEL, x * 4 + .3, y * 4 + .6)
    c = c * (1 - .24 * step(.045, .080, r) + .08 * step(.082, .094, r))[..., None]
    film = .08 + .16 * step(.054, .074, r) + .12 * step(.40, .75, noise(x * 45, y * 45, 43))
    c = stain(c, film * step(.094, .080, r))
    # The ring of the last coffee dried where the floor starts to rise.
    size = .073
    mark = sample(marks, .5 + .5 * np.clip(x / size, -1, 1), .5 - .5 * np.clip(y / size, -1, 1), wrap_v=False)
    canvas[place] = mix(c, mark[..., :3] * .82, np.clip(mark[..., 3] * 1.7, 0, .8) * (r < size * 1.02))


def paint_underside(island, canvas, look, seed, grain):
    x, y, place = island.pixels()
    r = np.hypot(x, y)
    c = coat(grain, look[0], x * 4, y * 4) * .82
    c = mix(c, c * rgb(170, 128, 82), .8 * noise(x * 50, y * 50, 51))
    c = c * (1 - .45 * np.exp(-np.abs(r - RUN[1]) / .0022))[..., None]
    # Bare steel where the edge has been set down many times.
    worn = np.abs(r - (RUN[2] + RUN[3]) / 2) - .0036 * step(.30, .62, noise(x * 70, y * 70, 53 + seed, 3))
    worn = np.minimum(worn, spots_field(x, y, [(.021, .034, .0030, 1.4), (-.038, -.020, .0022, 1.2), (.047, -.038, .0018, 1)]))
    canvas[place] = chips(c, worn, x, y, 57 + 20 * seed)


def paint_handle(island, canvas, look, seed, grain):
    body, _, accent, speckled = look
    run, girth, place = island.pixels()
    total, a, b = HANDLE_RUN[-1], HANDLE_RUN, GIRTH
    upper = run < total / 2
    ends = np.clip(np.minimum(run, total - run), 0, 1)

    def from_tab(i):
        return np.where(upper, a[i], total - a[-1 - i])

    middle, half = (b[3] + b[4]) / 2, (b[4] - b[3]) / 2
    across = np.abs(girth - middle)
    # The outer face has the second colour, painted by hand up to the rounded edge.
    wave = .0007 * (noise(run * 110, girth * 0, 61, 3) - .5)
    outer = step(half + .0008, half + .0002, across + wave) * step(-.0005, .0003, ends - from_tab(4) + 4 * wave)
    grained = sample(grain, run * 4, girth * 4)[..., :3]
    c = mix(grained * body, grained * accent, outer)
    inner = step(b[1], b[0], girth) + step(b[6], b[7], girth)
    c = c * ((1 - .20 * inner) * (1 - .12 * step(.45, 1, run / total)))[..., None]
    c = mix(c, c * rgb(196, 160, 112), .5 * step(.45, .80, noise(run * 60, girth * 60, 63)))
    for edge in ((b[2] + b[3]) / 2, (b[4] + b[5]) / 2):
        c = gleam(c, .30 * np.exp(-((girth - edge) / .0007) ** 2))      # rolled edges catch the light
    thumb = np.hypot((run - (a[4] + a[5]) / 2) / .020, (girth - middle) / .013)
    c = gleam(c, .10 * step(1.25, .4, thumb))                      # polished by thumbs
    # The fold at the wall lies in shade and collects rust, so do the edges of the tabs.
    fold = np.abs(ends - from_tab(3))
    c = c * (1 - .34 * np.exp(-(fold / .0042) ** 2) - .22 * np.exp(-ends / .0016))[..., None]
    patchy = step(.40, .70, noise(run * 260, girth * 260, 65, 3))
    joint = np.exp(-ends / .0012) + (ends < from_tab(3)) * np.exp(-np.abs(half + .0014 - across) / .0009) + .5 * np.exp(-(fold / .0022) ** 2)
    c = mix(c, RUST, .62 * patchy * np.clip(joint, 0, 1))
    # Two spot welds on each tab, enamelled over.
    q = (ends - (from_tab(1) + from_tab(2)) / 2) * np.where(upper, 1, -1)
    for side in (-1, 1):
        d = np.hypot(q, girth - middle - side * .0070)
        c = gleam(c, -.30 * np.exp(-((d - .0022) / .0007) ** 2) - .14 * step(.0022, .0010, d) + .30 * np.exp(-((d - .0032) / .0006) ** 2) * (q > 0))
    rng = np.random.RandomState(300 + seed)
    edges = b[2], b[3], b[4], b[5]
    spots = [(a[i] + rng.uniform(-.004, .004), edges[k] + rng.uniform(-.0008, .0008), rng.uniform(.0009, .0030), rng.uniform(1.2, 2.6))
             for i, k in ((4, 3), (6, 2), (7, 0), (8, 3), (10, 1), (14, 2), (15, 0), (16, 3), (18, 1))]
    spots.append((a[8] + rng.uniform(-.006, .006), middle + rng.uniform(-.006, .006), .0024, 1.6))
    canvas[place] = chips(c, spots_field(run, girth, spots), run, girth, 63 + 20 * seed)


def paint_coffee(island, canvas, picture):
    x, y, place = island.pixels()
    # The corners of the picture are not coffee: hold the colour of the crema outside the circle.
    r = np.maximum(np.hypot(x, y) / COFFEE_EDGE, 1e-9)
    keep = np.minimum(r, .975) / r
    c = sample(picture, .5 + .5 * keep * x / COFFEE_EDGE, .5 - .5 * keep * y / COFFEE_EDGE)[..., :3]
    canvas[place] = c * (1 - .30 * np.exp(-np.clip(1 - r, 0, 1) / .02))[..., None]


def add_print(canvas, label, enamel, plain):
    """Lay one label on the print side, undistorted and slightly worn."""
    island = ISLANDS['print']
    solid = np.argwhere(label[..., 3] > .02)
    (y0, x0), (y1, x1) = solid.min(0), solid.max(0) + 1
    label = label[y0:y1, x0:x1]
    scale = min(PRINT_WIDTH / label.shape[1], PRINT_HEIGHT / label.shape[0]) * PRINT_SCALE
    h, w = (round(n * scale) for n in label.shape[:2])
    ink = np.clip(resize(np.dstack([label[..., :3] * label[..., 3:], label[..., 3]]), h, w), 0, 1)
    middle = np.interp(PRINT_Z, [p[1] for p in PROFILE[FOOT:SHOULDER + 1]], RUN[FOOT:SHOULDER + 1])
    x = round(island.x + island.w / 2 - w / 2)
    y = round(island.y + (island.b1 - middle) / (island.b1 - island.b0) * island.h - h / 2)
    place = slice(y, y + h), slice(x, x + w)
    under = canvas[place]
    px, py = np.meshgrid(np.arange(w) / PRINT_SCALE, np.arange(h) / PRINT_SCALE)
    scuffs = step(.70, .80, noise(px * 420 + py * 160, py * 900, 71, 3)) * step(.45, .70, noise(px * 40, py * 40, 73, 2))
    keep = 1 - .45 * scuffs
    out = canvas.copy()
    # The shade of the enamel (grime, dents) also falls on the ink, but the ink covers the speckles.
    shade = np.clip(plain[place].mean(2, keepdims=True) / enamel.mean(), .88, 1.03)
    out[place] = under * (1 - ink[..., 3:] * keep[..., None]) + ink[..., :3] * keep[..., None] * shade
    return out


def shrink(canvas):
    return np.clip(canvas, 0, 1).reshape(ATLAS, SUPER, ATLAS, SUPER, 3).mean((1, 3))


def write_textures():
    grain, speckles = read_png('EnamelPlain.png'), read_png('EnamelSpeckled.png')
    grain = grain[..., :3] / grain[..., :3].mean((0, 1))
    numbers = sorted(int(path.stem.removeprefix('Label')) for path in labels.glob('Label*.png'))
    if numbers != sorted(LOOKS):
        raise RuntimeError(f'Expected the labels {sorted(LOOKS)} in {labels}, found {numbers}')
    shared = np.full((ATLAS * SUPER, ATLAS * SUPER, 3), rgb(120, 116, 108))
    paint_coffee(ISLANDS['coffee'], shared, read_png('Coffee.png'))
    paint_inside(ISLANDS['inside'], shared, grain)
    paint_bottom(ISLANDS['bottom'], shared, grain, read_png('Stain.png'))
    for n, look in LOOKS.items():
        canvas = shared.copy()
        for side in ('print', 'plain'):
            paint_outside(ISLANDS[side], canvas, look, n, grain, speckles)
        paint_underside(ISLANDS['underside'], canvas, look, n, grain)
        paint_handle(ISLANDS['handle'], canvas, look, n, grain)
        paint_rim(ISLANDS['rim'], canvas, look, n, grain)
        plain = canvas
        if look[3]:
            plain = canvas.copy()
            paint_outside(ISLANDS['print'], plain, (*look[:3], 0), n, grain, speckles)
        canvas, plain = shrink(canvas), shrink(plain)
        write_png(textures / f'QuotaMugVariant{n}BaseColor.png', add_print(canvas, read_png(f'Label{n}.png', labels), look[0], plain))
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
        self.patch, self.patches = 0, self.bm.faces.layers.int.new('patch')

    def ring(self, points):
        return [self.bm.verts.new(p) for p in points]

    def circle(self, r, z):
        return self.ring([(r * math.cos(a), r * math.sin(a), z) for a in np.arange(SEGMENTS) * 2 * math.pi / SEGMENTS])

    def face(self, verts, uvs):
        face = self.bm.faces.new(verts)
        face.smooth = True
        face[self.patches] = self.patch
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
        """Normals weighted by area keep the walls straight and round only the bends; patches meet in a crease."""
        self.bm.verts.index_update()
        normals = {}
        for face in self.bm.faces:
            face.normal_update()
            for v in face.verts:
                key = v.index, face[self.patches]
                normals[key] = normals.get(key, Vector()) + face.normal * face.calc_area()
        bmesh.ops.triangulate(self.bm, faces=[f for f in self.bm.faces if len(f.verts) > 3], quad_method='FIXED')
        self.bm.faces.index_update()
        corners = [normals[loop.vert.index, face[self.patches]].normalized() for face in self.bm.faces for loop in face.loops]
        self.bm.faces.layers.int.remove(self.patches)
        mesh = bpy.data.meshes.new(name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        mesh.normals_split_custom_set(corners)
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
        b.patch = (j >= SHOULDER) + (j >= LIP)
        if j < FOOT:
            place = polar('underside', run)
        elif j < SHOULDER:
            def place(column, corner, end):
                far = column < SEGMENTS // 2
                return ISLANDS['print' if far else 'plain'].uv(corner / SEGMENTS - (0 if far else 1), run[end])
        elif j < FLOOR:
            def place(column, corner, end):
                return ISLANDS['rim' if j < LIP else 'inside'].uv(corner / SEGMENTS, run[end])
        else:
            place = polar('bottom', (INSIDE[j], INSIDE[j + 1]))
        b.band(rings[j], rings[j + 1], place)
    b.fan(rings[last - 1], b.bm.verts.new((0, 0, PROFILE[last][1])), True, flat('bottom', INSIDE[last - 1]))

    b.patch = 3
    bars = [b.ring(section(s)) for s in STATIONS]
    for j, (a, c) in enumerate(zip(bars, bars[1:])):
        # The seam runs along the inner face, on the side away from the print.
        b.band(a[7:] + a[:7], c[7:] + c[:7], lambda column, corner, end: ISLANDS['handle'].uv(HANDLE_RUN[j + end], GIRTH[corner]))
    b.patch = 4
    # Project each flat end onto the enamel at its own tab. Unwrapping around
    # the strip here would collapse some cap triangles to lines in UV space.
    middle = (GIRTH[3] + GIRTH[4]) / 2
    for ring, run, inward in ((bars[0], 0, 1), (bars[-1], HANDLE_RUN[-1], -1)):
        cap = ring[::-1] if inward > 0 else ring
        outer = max(v.co.x for v in cap)
        b.face(cap, [ISLANDS['handle'].uv(run + inward * (outer - v.co.x), middle - v.co.y) for v in cap])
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


PACKAGE_LOOK = 2  # Ringhoffer 240


def render_icons():
    """Render the inventory with the packed atlas and the package with a tram print."""
    bpy.ops.wm.open_mainfile(filepath=str(blend_path))
    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new('IconWorld')
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes.get('Background') or scene.world.node_tree.nodes.new('ShaderNodeBackground')
    background.inputs['Color'].default_value = (.80, .85, .92, 1)
    background.inputs['Strength'].default_value = .55
    for location, energy, size in (((.50, .60, .70), 9, .4), ((-.7, .35, .15), 2.5, .4)):
        light = bpy.data.lights.new('IconLight', 'AREA')
        light.energy, light.size, light.shape = energy, size, 'DISK'
        lamp = bpy.data.objects.new('IconLight', light)
        lamp.location = location
        lamp.rotation_euler = (-Vector(location)).to_track_quat('-Z', 'Y').to_euler()
        scene.collection.objects.link(lamp)
    camera = bpy.data.objects.new('IconCamera', bpy.data.cameras.new('IconCamera'))
    scene.collection.objects.link(camera)
    direction = Vector((-.10, 1, .56)).normalized()
    camera.location = direction * 1.5 + Vector((.032, 0, .024))
    camera.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = .306
    scene.camera = camera
    add_steam(scene, camera, [(2, -.028, .127, .110, .120, .95), (3, .030, .119, .095, .105, .80)])
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 64
    scene.view_settings.view_transform = 'Standard'
    scene.render.resolution_x = scene.render.resolution_y = 512
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    if not args.package_icon_only:
        scene.render.filepath = str(models / 'QuotaMugIcon.png')
        bpy.ops.render.render(write_still=True)

    # Change the shared mug and coffee material in memory only, after the inventory render.
    material = scene.objects['QuotaMug'].active_material
    atlas, = (node for node in material.node_tree.nodes if node.type == 'TEX_IMAGE')
    atlas.image = bpy.data.images.load(str(textures / f'QuotaMugVariant{PACKAGE_LOOK}BaseColor.png'))
    scene.render.resolution_x = scene.render.resolution_y = 256
    scene.render.filepath = str(root / 'packaging/icon.png')
    bpy.ops.render.render(write_still=True)


if not args.package_icon_only:
    write_textures()
    if args.textures_only:
        bpy.ops.wm.open_mainfile(filepath=str(blend_path))
        pack_and_save()
    else:
        write_blend()
if not args.skip_icon:
    render_icons()
print('QUOTA_MUG_COMPLETE')
