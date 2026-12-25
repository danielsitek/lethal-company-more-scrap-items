"""Build the three Sirius picture frames: meshes, 1024 px atlases and inventory icons.

  blender --background --python-exit-code 1 --python scripts/Create-SiriusFrames.py -- --project-root .

--id MoonFrame   only one frame
--textures-only  keep the saved meshes; read the pictures again, rewrite the atlases, pack them and render the icons
--skip-icon      skip the icon render, still write the atlases and Blender files
--pictures DIR   preview other pictures in a new Builds/SiriusPreview-* directory

Each frame is described once as a relief: height above the picture as a function of (x, z).
The mesh samples its coarse form and the atlas is shaded from its fine form, so both always agree.
Metres, Z up, front towards -Y, origin in the centre of the outline.
"""
import argparse
import json
import math
from pathlib import Path
import shutil
import struct
import sys
import tempfile
import zlib

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

IDS = ('MoonFrame', 'SiriusUpright', 'LordSirius')
parser = argparse.ArgumentParser()
parser.add_argument('--project-root', type=Path, required=True)
parser.add_argument('--id', choices=IDS)
parser.add_argument('--skip-icon', action='store_true')
parser.add_argument('--textures-only', action='store_true')
parser.add_argument('--pictures', type=Path)
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
root = args.project_root.resolve()
selected_frames = [args.id] if args.id else IDS
pictures = (args.pictures or root / 'Art/Source/SiriusFrames').resolve()
if args.pictures:
    # Keep the relative paths inside preview .blend files identical to a normal build.
    builds = root / 'Builds'
    builds.mkdir(exist_ok=True)
    preview = Path(tempfile.mkdtemp(prefix='SiriusPreview-', dir=builds))
    print(f'Preview output: {preview}')
    (preview / 'Art').mkdir()
    for folder in ('Models', 'Textures'):
        (preview / 'Assets/MoreScrapItems' / folder).mkdir(parents=True)
    if args.textures_only:
        for frame in selected_frames:
            for stem in (frame, frame + 'Placed'):
                shutil.copyfile(root / 'Art' / f'{stem}.blend', preview / 'Art' / f'{stem}.blend')
    root = preview
art = root / 'Art'
models = root / 'Assets/MoreScrapItems/Models'
textures = root / 'Assets/MoreScrapItems/Textures'
report_path = art / 'optimization-report.json'

ATLAS = 1024
SUPER = 2            # atlas paint is computed at twice the size
PAD = 7              # painted bleed around every island, in atlas pixels
PICTURE_Y = .002     # plane of the picture; the highest relief is .0185 in front of it
BACK_Y = .0155
STAND_Y = (.016, .030)
TILT = math.radians(15)
TOP = .0185

FRAMES = {
    'MoonFrame': dict(half=(.186, .140), opening=(.141, .094), picture=(1536, 1024), variants=3, hinge=.055, foot=-.135),
    'SiriusUpright': dict(half=(.145, .186), opening=(.0975, .130), picture=(1152, 1536), variants=3, hinge=.080, foot=-.180),
    'LordSirius': dict(half=(.145, .190), opening=(.093, .124), picture=(1152, 1536), variants=1, hinge=.080, foot=-.184),
}


# ---------------------------------------------------------------- small numpy helpers

def step(lo, hi, v):
    t = np.clip((v - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    t = np.asarray(t)[..., None]
    return a * (1 - t) + np.asarray(b) * t


def rgb(r, g, b):
    return np.array((r, g, b)) / 255


def blur(a, sigma):
    """Separable Gaussian blur with replicated borders."""
    r = max(1, int(sigma * 3))
    k = np.exp(-.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    for axis in (0, 1):
        p = np.pad(a, [(r, r) if i == axis else (0, 0) for i in range(2)], mode='edge')
        out = np.zeros_like(a)
        for i, w in enumerate(k):
            out += w * (p[i:i + a.shape[0]] if axis == 0 else p[:, i:i + a.shape[1]])
        a = out
    return a


def noise(u, v, seed, octaves=4):
    """Value noise in 0..1, one lattice cell per unit."""
    total = np.zeros(np.broadcast(u, v).shape)
    weight = 0
    for o in range(octaves):
        a, b = u * 2 ** o + 17.3 * o, v * 2 ** o + 5.1 * o
        i, j = np.floor(a).astype(np.int64), np.floor(b).astype(np.int64)
        fa, fb = a - i, b - j
        fa, fb = fa * fa * (3 - 2 * fa), fb * fb * (3 - 2 * fb)

        def corner(i, j):
            h = (i * 374761393 + j * 668265263 + (seed + o) * 1274126177) & 0xffffffff
            h = ((h ^ (h >> 13)) * 1103515245) & 0xffffffff
            return ((h ^ (h >> 16)) & 0xffff) / 65535
        total += .5 ** o * ((corner(i, j) * (1 - fa) + corner(i + 1, j) * fa) * (1 - fb)
                            + (corner(i, j + 1) * (1 - fa) + corner(i + 1, j + 1) * fa) * fb)
        weight += .5 ** o
    return total / weight


# ---------------------------------------------------------------- carved ornaments

def curve(points, n=72):
    """Catmull-Rom spline through the points, resampled evenly."""
    p = np.array(points, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(p) - 2):
        t = np.linspace(0, 1, 40)[:, None]
        a, b, c, d = p[i - 1:i + 3]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    out = np.vstack(out)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(out, axis=0), axis=1))]
    q = np.linspace(0, s[-1], n)
    return np.c_[np.interp(q, s, out[:, 0]), np.interp(q, s, out[:, 1])]


def spiral(cx, cz, radius, start, turns, inner=.22):
    """Volute from the outside to its eye; a positive number of turns is counter-clockwise."""
    t = np.linspace(0, 1, 90)
    r = radius * (1 - (1 - inner) * t ** .8)
    a = math.radians(start) + t * turns * 2 * math.pi
    return np.c_[cx + r * np.cos(a), cz + r * np.sin(a)]


class Ribbon:
    """Carved leaf or scroll that follows a spine; heights are absolute, above the picture."""

    def __init__(self, spine, width, low, high, lobes=0, tip=.12, root_width=.55, vein=.0012):
        self.spine, self.width, self.low, self.high = np.asarray(spine), width, low, high
        self.lobes, self.tip, self.root_width, self.vein = lobes, tip, root_width, vein

    def __call__(self, x, z, fine):
        out = np.zeros(x.shape)
        lo, hi = self.spine.min(0) - self.width, self.spine.max(0) + self.width
        near = (x > lo[0]) & (x < hi[0]) & (z > lo[1]) & (z < hi[1])
        if not near.any():
            return out
        px, pz = x[near], z[near]
        best = np.full(px.shape, 1e9)
        index = np.zeros(px.shape, int)
        for i, (sx, sz) in enumerate(self.spine):
            d = (px - sx) ** 2 + (pz - sz) ** 2
            closer = d < best
            best[closer], index[closer] = d[closer], i
        # Project onto the tangent, otherwise the lobes show the steps of the sampled spine.
        tangent = np.gradient(self.spine, axis=0)
        length = np.hypot(*tangent.T)
        run = ((px - self.spine[index, 0]) * tangent[index, 0] + (pz - self.spine[index, 1]) * tangent[index, 1]) / length[index] ** 2
        across = np.abs((px - self.spine[index, 0]) * tangent[index, 1] - (pz - self.spine[index, 1]) * tangent[index, 0]) / length[index]
        dist = np.where(np.abs(run) < .75, across, np.sqrt(best))
        t = np.clip((index + np.clip(run, -.6, .6)) / (len(self.spine) - 1), 0, 1)
        if self.lobes:
            # Acanthus: swelling outline, cut into lobes that point towards the tip.
            w = self.width * (self.root_width + (1 - self.root_width) * np.sin(np.pi * np.minimum(t * 1.25 + .12, 1) ** .8))
            w = np.maximum(w, self.width * self.tip) * np.minimum(1, (1.02 - t) / .16) ** .6
            if fine:
                phase = (t * self.lobes - dist / self.width * .55) % 1
                w = w * (.80 + .20 * np.sin(np.pi * phase) ** .6)
        else:
            w = self.width * (1 - (1 - self.tip) * t)
        w = np.maximum(w, 1e-6)
        q = dist / w
        inside = q < 1
        h = self.low + (self.high - self.low) * np.sqrt(np.clip(1 - q ** 2.4, 0, 1))
        if fine:
            if self.lobes:
                h -= self.vein * np.exp(-(dist / .0008) ** 2)
                h -= self.vein * .8 * (1 - np.sin(np.pi * ((t * self.lobes - q * .55) % 1)) ** .5) * step(.08, .35, q)
            else:
                h -= self.vein * np.exp(-((q - .62) / .13) ** 2)
        out[near] = np.where(inside, h, 0)
        return out


class Shell:
    """Fan of ribs around a hub, used for the crest and the corner palmettes."""

    def __init__(self, cx, cz, radius, direction, spread, ribs, low, high, depth=.0016):
        self.v = cx, cz, radius, math.radians(direction), math.radians(spread), ribs, low, high, depth

    def __call__(self, x, z, fine):
        cx, cz, radius, direction, spread, ribs, low, high, depth = self.v
        r = np.hypot(x - cx, z - cz)
        a = (np.arctan2(z - cz, x - cx) - direction + math.pi) % (2 * math.pi) - math.pi
        u = a / spread
        rib = np.abs(np.sin(np.pi * ((u + 1) / 2 * ribs)))
        edge = radius * (.90 + .10 * rib ** .6 if fine else 1) * (1 - .10 * np.abs(u) ** 2)
        q = r / edge
        h = low + (high - low) * np.clip(1.15 - .75 * q ** 2, 0, 1) ** .7
        if fine:
            h = h - depth * (1 - rib ** .7) * step(.15, .5, q)
        return np.where((q < 1) & (np.abs(u) < 1), h, 0)


class Dome:
    def __init__(self, cx, cz, radius, low, high):
        self.v = cx, cz, radius, low, high

    def __call__(self, x, z, fine):
        cx, cz, radius, low, high = self.v
        q = np.hypot(x - cx, z - cz) / radius
        return np.where(q < 1, low + (high - low) * np.sqrt(np.clip(1 - q * q, 0, 1)), 0)


def beads(h, along, d, centre, radius, pitch, base):
    """Row of pearls along a moulding; only painted, never modelled."""
    a = (along / pitch + .5) % 1 - .5
    q = np.hypot(a * pitch, d - centre) / radius
    row = np.abs(d - centre) < radius * 1.15
    pearl = base + radius * .9 * np.sqrt(np.clip(1 - q * q, 0, 1))
    return np.where(row, np.where(q < 1, pearl, base - .0012), h)


# ---------------------------------------------------------------- reliefs
# relief(x, z, fine) gives the height and a dict of material masks. Every frame is symmetric in x.

class Rectangle:
    """Mitred moulding around a rectangular picture; `cusp` cuts round notches into the corners."""
    cusp = 0

    def __init__(self, half, opening):
        self.half, self.opening = half, opening
        self.sight = half[0] - opening[0]          # inset of the picture edge on the side rails
        self.extra = half[1] - opening[1] - self.sight  # the mat is a little taller above and below
        self.knots = np.array(self.profile)
        self.ornaments = self.carvings()

    def inset(self, x, z):
        dx, dz = self.half[0] - np.abs(x), self.half[1] - np.abs(z)
        mat = self.mat
        dz = np.where(dz > mat, mat + (dz - mat) * (self.sight - mat) / (self.sight - mat + self.extra), dz)
        d = np.minimum(dx, dz)
        if self.cusp:
            bite = np.hypot(self.half[0] - np.abs(x), self.half[1] - np.abs(z)) - self.cusp
            d = np.where(d < self.mat, np.minimum(d, bite), np.minimum(d, np.maximum(bite, self.mat)))
        return d

    def carve(self, x, z, fine):
        dx, dz = self.half[0] - np.abs(x), self.half[1] - np.abs(z)
        out = np.zeros(x.shape)
        for piece in self.ornaments:
            out = np.maximum(out, piece(dx, dz, fine))
        return out

    def ring(self, d, dense):
        """Closed level line of the moulding, counter-clockwise from the front."""
        hx, hz = self.half
        ex, ez = hx - d, hz - d
        if d > self.mat:
            ez = hz - self.mat - (d - self.mat) * (self.sight - self.mat + self.extra) / (self.sight - self.mat)
        offsets = self.dense if dense else ()
        # The notch narrows with every step inwards and is gone before the mat.
        r = self.cusp + d
        reach = math.sqrt(r * r - d * d)
        if self.cusp and reach > d:
            a0 = math.atan2(d, reach)
            corner = [(hx - r * math.cos(a), hz - r * math.sin(a)) for a in np.linspace(a0, math.pi / 2 - a0, self.arc + 1)]
        else:
            corner = [(ex, ez)]
            reach = d
        side = [(ex, hz - reach - o) for o in offsets if hz - reach - o > .02]
        top = [(hx - reach - o, ez) for o in offsets if hx - reach - o > .02]
        quarter = side[::-1] + corner_order(corner) + top
        right_top = quarter + [(0, ez)]
        left_top = [(-x, z) for x, z in quarter[::-1]]
        upper = right_top + left_top
        lower = [(-x, -z) for x, z in quarter] + [(0, -ez)] + [(x, -z) for x, z in quarter[::-1]]
        return upper + lower


def corner_order(points):
    """Corner points from the side rail to the top rail."""
    return sorted(points, key=lambda p: (p[1], -p[0]))


class Walnut(Rectangle):
    """Stepped walnut moulding, gilded inner lip, ivory mat, carved corners with brass studs."""
    mat = .0325
    dense = (.007, .015, .024, .034, .046)
    profile = [(0, .0105), (.0022, .0140), (.0060, .0158), (.0125, .0158), (.0140, .0128), (.0195, .0122), (.0208, .0092),
               (.0262, .0082), (.0275, .0108), (.0304, .0108), (.0325, .0040), (.0432, .0040), (.0450, 0)]
    rows = [(d, True) for d in (0, .0022, .0060, .0125, .0140, .0195, .0208)] + [
        (d, False) for d in (.0262, .0275, .0304, .0325, .0432, .0450)]

    def carvings(self):
        along = curve([(.0125, .0105), (.022, .0075), (.033, .0125), (.045, .0105), (.054, .0090)])
        pieces = [Ribbon(along, .0072, .0105, .0181, lobes=6), Ribbon(along[:, ::-1], .0072, .0105, .0181, lobes=6),
                  Ribbon(spiral(.0335, .0185, .0046, 100, 1.1), .0021, .0095, .0140, tip=.6),
                  Ribbon(spiral(.0335, .0185, .0046, 100, 1.1)[:, ::-1], .0021, .0095, .0140, tip=.6),
                  Shell(.0225, .0225, .0215, 225, 62, 7, .0120, .0184), Dome(.0215, .0215, .0040, .0120, .0184)]
        return pieces

    def __call__(self, x, z, fine):
        d = self.inset(x, z)
        h = np.interp(d, self.knots[:, 0], self.knots[:, 1])
        leaf = self.carve(x, z, fine)
        carved = leaf > h
        dx, dz = self.half[0] - np.abs(x), self.half[1] - np.abs(z)
        stud = np.zeros(x.shape)
        if fine:
            for a, b in ((.0635, .0095), (.0095, .0635)):
                stud = np.maximum(stud, Dome(a, b, .0030, .0150, .0180)(dx, dz, True))
            # Reeded flute in the flat of the rail.
            h = h - .0007 * np.exp(-((d - .0092) / .0006) ** 2)
        masks = dict(wood=(d < .0266) & ~carved, gold=((d >= .0266) & (d < .0318)) | carved, mat=d >= .0318,
                     brass=stud > h, carved=carved)
        return np.maximum(np.maximum(h, leaf), stud), masks


class Lacquer(Rectangle):
    """Bottle-green cushion moulding with notched corners between two rows of gilded pearls."""
    cusp, arc = .0135, 4
    mat = .0365
    dense = (.010, .024)
    profile = [(0, .0080), (.0012, .0108), (.0040, .0108), (.0052, .0088), (.0085, .0128), (.0135, .0158), (.0185, .0164),
               (.0240, .0146), (.0290, .0100), (.0302, .0090), (.0312, .0112), (.0350, .0112), (.0365, .0040), (.0457, .0040), (.0475, 0)]
    rows = [(0, True), (.0012, True), (.0040, True), (.0052, True), (.0135, True), (.0185, True), (.0240, True),
            (.0302, True), (.0312, False), (.0350, False), (.0365, False), (.0457, 'plain'), (.0475, 'plain')]

    def carvings(self):
        along = curve([(.029, .0165), (.038, .0125), (.049, .0190), (.060, .0165)])
        return [Shell(.0325, .0325, .0165, 225, 70, 7, .0125, .0184),
                Ribbon(along, .0058, .0120, .0183, lobes=5), Ribbon(along[:, ::-1], .0058, .0120, .0183, lobes=5),
                Dome(.0315, .0315, .0036, .0110, .0180)]

    def __call__(self, x, z, fine):
        d = self.inset(x, z)
        h = np.interp(d, self.knots[:, 0], self.knots[:, 1])
        leaf = self.carve(x, z, fine)
        carved = leaf > h
        if fine:
            along = np.where(self.half[0] - np.abs(x) < self.half[1] - np.abs(z), z, x)
            corner = np.arctan2(self.half[1] - np.abs(z), self.half[0] - np.abs(x)) * (self.cusp + d)
            notch = np.hypot(self.half[0] - np.abs(x), self.half[1] - np.abs(z)) - self.cusp < d + 1e-6
            along = np.where(notch, corner, along)
            h = beads(h, along, d, .0331, .0017, .0040, .0108)
            h = h + .0005 * np.sin(2 * np.pi * (along / .0042 + d / .0040)) * ((d > .0010) & (d < .0042))
        gold = (d < .0050) | ((d >= .0300) & (d < .0357)) | carved
        return np.maximum(h, leaf), dict(lacquer=~gold & (d < .0357), gold=gold, mat=d >= .0357, carved=carved, brass=np.zeros(x.shape, bool))


class Baroque:
    """Antique gold oval: laurel torus, acanthus scrolls, a shell crest and a scrolled base with a plaque."""
    segments = 96
    plaque = (.0385, -.1712, -.1538)   # half width, bottom, top

    def __init__(self, half, opening):
        self.half, self.opening = half, opening
        c = Ribbon
        self.ornaments = [
            # crest
            Shell(0, .1520, .0380, 90, 78, 9, .0110, .0184, .0020), Dome(0, .1530, .0085, .0130, .0185),
            c(spiral(.0465, .1590, .0125, 215, 1.35), .0054, .0095, .0176, tip=.5),
            c(curve([(.016, .1430), (.030, .1440), (.044, .1465), (.058, .1520)]), .0070, .0100, .0176, lobes=5),
            # shoulder leaves
            c(curve([(.056, .1480), (.076, .1400), (.094, .1240), (.103, .1060), (.118, .0990)]), .0145, .0085, .0178, lobes=8),
            c(curve([(.100, .1060), (.115, .0860), (.122, .0670), (.121, .0520)]), .0105, .0085, .0172, lobes=7),
            # side clasps
            c(spiral(.12947, .0410, .0165, -112, 1.15), .0040, .0085, .0172, tip=.5),
            c(curve([(.1215, .0270), (.1275, .0100), (.1265, -.0080), (.1195, -.0290)]), .0098, .0085, .0170, lobes=6),
            # base scrolls and the leaves climbing from them
            c(spiral(.0905, -.1655, .0150, 80, -1.35), .0064, .0090, .0178, tip=.5),
            c(curve([(.0930, -.1500), (.0965, -.1390), (.1020, -.1250), (.1130, -.1080)]), .0085, .0085, .0172, lobes=6),
            c(curve([(.0740, -.1560), (.0610, -.1500), (.0480, -.1480), (.0330, -.1470)]), .0062, .0095, .0168, lobes=6),
        ]
        self.outline_angles, self.outline_radii = self.trace()

    def oval(self, x, z):
        """Approximate distance outside the picture oval."""
        a, b = self.opening
        f = np.sqrt((x / a) ** 2 + (z / b) ** 2)
        g = np.sqrt((x / a ** 2) ** 2 + (z / b ** 2) ** 2) / np.maximum(f, 1e-9)
        return (f - 1) / np.maximum(g, 1e-9)

    def solid(self, x, z):
        """Whether a point belongs to the silhouette."""
        ax = np.abs(x)
        inside = self.oval(x, z) < .0300
        for piece in self.ornaments:
            inside |= piece(ax, z, False) > 0
        # Web between the side scrolls and the shoulder leaves.
        inside |= (self.oval(x, z) < .0375) & (z > .0200) & (z < .0720)
        # Plinth, and the block between the scrolls that carries the plaque.
        inside |= (z < -.1765) & (ax < .1110)
        inside |= (z < -.1400) & (ax < .0860)
        return inside & (ax <= self.half[0]) & (np.abs(z) <= self.half[1])

    def trace(self):
        """Silhouette radius for every direction (right half), as seen from the centre."""
        angles = np.linspace(-90, 90, 1441)
        radii = np.linspace(.08, .235, 1241)
        c, s = np.cos(np.radians(angles)), np.sin(np.radians(angles))
        hit = self.solid(np.outer(c, radii), np.outer(s, radii))
        r = radii[hit.shape[1] - 1 - np.argmax(hit[:, ::-1], axis=1)]
        # Rays towards the base end exactly on the floor line.
        floor = np.where(s < 0, -self.half[1] / np.minimum(s, -1e-9), 9)
        r = np.where(np.abs(r - floor) < .0004, floor, r)
        side = self.half[0] / np.maximum(c, 1e-9)
        return angles, np.minimum(np.minimum(r, side), np.where(s > 0, self.half[1] / np.maximum(s, 1e-9), 9))

    def radius(self, x, z):
        return np.interp(np.degrees(np.arctan2(z, np.abs(x))), self.outline_angles, self.outline_radii)

    def directions(self):
        """Angles of the mesh columns: greedy refinement of the silhouette, never wider than 9 degrees."""
        a, r = self.outline_angles, self.outline_radii
        px, pz = r * np.cos(np.radians(a)), r * np.sin(np.radians(a))
        floor = np.flatnonzero(pz < -self.half[1] + 1e-6)
        chosen = {0, len(a) - 1, int(floor.max()), int(np.argmax(px))}
        while len(chosen) < self.segments // 2 + 1:
            order = sorted(chosen)
            worst = (-1, None)
            for i, j in zip(order, order[1:]):
                if j - i < 6:
                    continue
                k = np.arange(i + 1, j)
                ex, ez = px[j] - px[i], pz[j] - pz[i]
                error = np.abs((px[k] - px[i]) * ez - (pz[k] - pz[i]) * ex) / math.hypot(ex, ez)
                best = int(np.argmax(error))
                score, at = error[best], int(k[best])
                gap = a[j] - a[i]
                if gap > 9:
                    score, at = 1 + gap, (i + j) // 2
                if score > worst[0]:
                    worst = (score, at)
            chosen.add(worst[1])
        return a[sorted(chosen)]

    def __call__(self, x, z, fine):
        ax = np.abs(x)
        d = self.oval(x, z)
        h = np.interp(d, [0, .0022, .0048, .0052, .0092, .0098, .0135, .0165, .0215, .0265, .0300, .0330],
                      [0, .0042, .0046, .0072, .0072, .0050, .0052, .0110, .0150, .0112, .0066, .0062])
        base = np.where((z < -.1760) & (ax < .125), .0130, 0)
        base = np.maximum(base, np.where((z < -.1440) & (ax < .0480) & (d > .024), .0092, 0))
        leaf = np.zeros(x.shape)
        for piece in self.ornaments:
            leaf = np.maximum(leaf, piece(ax, z, fine))
        w, z0, z1 = self.plaque
        field = (ax < w + .004) & (z > z0 - .003) & (z < z1 + .003)
        leaf = np.where(field, 0, leaf)
        leaf = np.where(d < .0135, 0, leaf)
        h = np.maximum(h, base)
        h = np.where(field, .0100, h)
        carved = leaf > h
        if fine:
            angle = np.arctan2(z / self.opening[1], ax / self.opening[0])
            along = angle * .1125
            h = beads(h, along, d, .0072, .0019, .0046, .0068)
            # Bound laurel on the torus.
            u = (along / .0105 + np.abs(d - .0215) / .0105) % 1
            torus = (d > .0150) & (d < .0285) & ~field & (base == 0)
            h = np.where(torus, h - .0024 * (1 - np.sin(np.pi * u) ** .55) - .0008 * np.exp(-((d - .0215) / .0007) ** 2), h)
            groove = (z < -.1760) & ~field
            gadroon = groove & (z > -.1866) & (z < -.1792)
            h = np.where(gadroon, h - .0012 * (1 - np.abs(np.sin(np.pi * ax / .0070)) ** .6), h)
            h = np.where(groove, h - .0010 * np.exp(-((z + .1790) / .0006) ** 2) - .0010 * np.exp(-((z + .1868) / .0006) ** 2), h)
        gold = np.ones(x.shape, bool)
        return np.maximum(h, leaf), dict(gold=gold, carved=carved, field=field, brass=~gold, mat=~gold)


SHAPES = {'MoonFrame': Walnut, 'SiriusUpright': Lacquer, 'LordSirius': Baroque}


# ---------------------------------------------------------------- atlas layout

class Island:
    """Rectangle of the atlas showing the plane (a, b); `turned` lays b along the atlas x axis."""

    def __init__(self, x, y, scale, a0, a1, b0, b1, turned=False):
        self.x, self.y, self.scale, self.a0, self.a1, self.b0, self.b1, self.turned = x, y, scale, a0, a1, b0, b1, turned
        self.w, self.h = ((b1 - b0), (a1 - a0)) if turned else ((a1 - a0), (b1 - b0))
        self.w, self.h = self.w * scale, self.h * scale
        if min(x, y) < PAD or x + self.w > ATLAS - PAD or y + self.h > ATLAS - PAD:
            raise RuntimeError(f'Island leaves the atlas: {x}, {y}, {self.w:.0f} x {self.h:.0f}')

    def uv(self, a, b):
        if self.turned:
            px, py = self.x + (b - self.b0) * self.scale, self.y + (a - self.a0) * self.scale
        else:
            px, py = self.x + (a - self.a0) * self.scale, self.y + (self.b1 - b) * self.scale
        return px / ATLAS, 1 - py / ATLAS

    def pixels(self):
        """Plane coordinates of all supersampled pixels including the bleed, and their place on the canvas."""
        x0, y0 = int(self.x) - PAD, int(self.y) - PAD
        x1, y1 = math.ceil(self.x + self.w) + PAD, math.ceil(self.y + self.h) + PAD
        px = (np.arange(x0 * SUPER, x1 * SUPER) + .5) / SUPER
        py = (np.arange(y0 * SUPER, y1 * SUPER) + .5) / SUPER
        px, py = np.meshgrid(px, py)
        if self.turned:
            a, b = self.a0 + (py - self.y) / self.scale, self.b0 + (px - self.x) / self.scale
        else:
            a, b = self.a0 + (px - self.x) / self.scale, self.b1 - (py - self.y) / self.scale
        return a, b, (slice(y0 * SUPER, y1 * SUPER), slice(x0 * SUPER, x1 * SUPER))


def layout(name, rim):
    """Islands of one frame; `rim` is half the length of its outline."""
    f = FRAMES[name]
    (hx, hz), (ox, oz) = f['half'], f['opening']
    stand = f['hinge'] - f['foot']
    if name == 'MoonFrame':
        return dict(
            picture=Island(8, 8, 768 / (2 * ox), -ox, ox, -oz, oz),
            front=Island(24, 540, 2520, 0, hx, -hz, hz, turned=True),
            back=Island(798, 10, 1100, 0, hx, -hz, hz),
            side=Island(800, 340, 660 / rim, BACK_Y - .034, BACK_Y, 0, rim),
            stand=Island(890, 340, 1050, -.027, .027, 0, stand),
            brass=Island(970, 340, 1000, 0, .034, 0, .034))
    return dict(
        picture=Island(8, 8, 576 / (2 * ox), -ox, ox, -oz, oz),
        front=Island(654, 40, 2440, 0, hx, -hz, hz),
        side=Island(10, 796, 620 / rim, BACK_Y - .034, BACK_Y, 0, rim, turned=True),
        back=Island(10, 846, 750, 0, hx, -hz, hz, turned=True),
        stand=Island(316, 936, 960, -.027, .027, 0, stand, turned=True),
        brass=Island(590, 934, 1100, 0, .034, 0, .034),
        plaque=Island(316, 848, 3900, -.0385, .0385, -.0087, .0087))


# ---------------------------------------------------------------- paint

def pixels_per_metre(island):
    return island.scale * SUPER


def relief_light(h, density):
    """Painted light of a height field: cavity shadow, edge wear and a weak light from above."""
    small = blur(h, .0007 * density)
    wide = blur(h, .0030 * density)
    cavity = np.clip((small - h) / .0010, 0, 1) * .55 + np.clip((wide - h) / .0045, 0, 1) * .75
    wear = np.clip((h - small) / .0006, 0, 1) * .6 + np.clip((h - wide) / .0040, 0, 1) * .4
    return np.clip(cavity, 0, 1), np.clip(wear, 0, 1)


def slope_light(h, z_axis, density, sign):
    dz = np.gradient(blur(h, .0004 * density), axis=z_axis) * density * sign
    return np.clip(-dz, -1.2, 1.2) / 1.2


def paint_gold(x, z, cavity, wear, light, seed, tone=1.):
    """Water gilding over red bole with umber patina in the recesses."""
    cloud = noise(x * 55, z * 55, seed)
    grit = noise(x * 900, z * 900, seed + 5, 2)
    c = mix(np.broadcast_to(rgb(158, 112, 52), x.shape + (3,)), rgb(186, 140, 70), step(.35, .7, cloud))
    c = mix(c, rgb(118, 78, 38), step(.52, .80, noise(x * 130, z * 130, seed + 9)) * .45)
    c = c * (1 + .42 * light[..., None])
    c = mix(c, rgb(246, 216, 146), wear * .80)
    c = mix(c, rgb(52, 30, 16), np.clip(cavity * 1.35, 0, .92))
    rubbed = step(.62, .74, noise(x * 210, z * 210, seed + 21)) * step(.25, .7, wear)
    c = mix(c, rgb(122, 52, 32), rubbed * .55)
    return c * (tone * (.95 + .10 * grit))[..., None] if np.ndim(tone) else c * tone * (.95 + .10 * grit)[..., None]


def paint_walnut(u, v, seed, scale=1.):
    """Grain runs along u."""
    warp = noise(u * 9 * scale, v * 40 * scale, seed, 3)
    rings = .5 + .5 * np.sin((v * 330 * scale + warp * 9 + u * 6 * scale))
    fibre = noise(u * 45 * scale, v * 1300 * scale, seed + 3, 3)
    pore = step(.66, .80, noise(u * 110 * scale, v * 2300 * scale, seed + 7, 2))
    c = mix(np.broadcast_to(rgb(104, 62, 36), u.shape + (3,)), rgb(146, 92, 54), rings * .55 + .45 * warp)
    c = c * (.80 + .40 * fibre)[..., None]
    return mix(c, rgb(54, 30, 18), pore * .5)


def paint_front(name, shape, island, canvas):
    x, z, place = island.pixels()
    hx, hz = shape.half
    # Continue the paint of the edge into the bleed instead of leaving the outline.
    if name == 'LordSirius':
        limit = shape.radius(x, z) - .0002
        k = np.minimum(1, limit / np.maximum(np.hypot(x, z), 1e-6))
        sx, sz = x * k, z * k
    else:
        sx, sz = np.clip(x, -hx, hx), np.clip(z, -hz, hz)
    h, mask = shape(sx, sz, True)
    density = pixels_per_metre(island)
    cavity, wear = relief_light(h, density)
    light = slope_light(h, 1 if island.turned else 0, density, 1 if island.turned else -1)
    ax = np.abs(sx)
    c = paint_gold(ax, sz, cavity, wear, light, 40 + len(name))
    if name == 'MoonFrame':
        dx, dz = hx - ax, hz - np.abs(sz)
        upright = dx < dz
        wood = np.where(upright[..., None], paint_walnut(sz, ax, 3), paint_walnut(ax, sz + .5, 11))
        wood = wood * (1 + .26 * light - .62 * cavity)[..., None]
        wood = mix(wood, rgb(196, 134, 84), wear * .42)
        joint = np.exp(-((dx - dz) / .00035) ** 2) * .7
        wood = mix(wood, rgb(38, 20, 12), joint)
        # A stain pool around the carving lifts it off the rail.
        glow = blur(mask['carved'].astype(float), .0022 * density)
        wood = wood * (1 - .42 * glow)[..., None]
        c = np.where(mask['wood'][..., None], wood, c)
    if name == 'SiriusUpright':
        d = shape.inset(sx, sz)
        cloud = noise(ax * 40, sz * 40, 77)
        lac = mix(np.broadcast_to(rgb(27, 56, 43), sx.shape + (3,)), rgb(42, 78, 57), cloud)
        sheen = np.exp(-((d - .0150) / .0034) ** 2)
        lac = mix(lac, rgb(118, 158, 124), sheen * .30 * (.6 + .4 * noise(ax * 12, sz * 12, 78)))
        lac = lac * (1 + .30 * light - .60 * cavity)[..., None]
        chip = step(.70, .76, noise(ax * 160, sz * 160, 80)) * step(.0072, .0055, d)
        lac = mix(lac, rgb(120, 64, 40), chip * .8)
        crackle = np.abs(noise(ax * 330, sz * 330, 81, 2) - .5)
        lac = lac * (1 - .22 * np.exp(-(crackle / .012) ** 2))[..., None]
        glow = blur(mask['carved'].astype(float), .0020 * density)
        lac = lac * (1 - .45 * glow)[..., None]
        c = np.where(mask['lacquer'][..., None], lac, c)
    if mask['mat'].any():
        fleck = noise(ax * 700, sz * 700, 60, 2)
        mat = np.broadcast_to(rgb(222, 211, 184), sx.shape + (3,)) * (.95 + .07 * fleck)[..., None]
        mat = mix(mat, rgb(196, 178, 142), step(.5, .8, noise(ax * 30, sz * 30, 61)) * .35)
        d = shape.inset(sx, sz)
        shadow = np.exp(-np.clip(d - shape.mat, 0, 1) / .0016)
        mat = mat * (1 - .52 * shadow)[..., None]
        bevel = d > shape.rows[-2][0]
        top = (hz - np.abs(sz) - shape.extra < hx - ax) & (sz > 0)
        mat = np.where(bevel[..., None], np.where(top[..., None], rgb(178, 164, 136), rgb(244, 237, 218)), mat)
        c = np.where(mask['mat'][..., None], mat, c)
    if mask['brass'].any():
        brass = np.broadcast_to(rgb(192, 152, 78), sx.shape + (3,)) * (1 + .5 * light - .5 * cavity)[..., None]
        c = np.where(mask['brass'][..., None], mix(brass, rgb(250, 228, 168), wear * .6), c)
    if name == 'LordSirius':
        c = np.where(mask['field'][..., None], c * .62, c)
        # Umber patina settles on the ground between the ornaments.
        ground = blur(((h < .0100) & (shape.oval(sx, sz) > .0290)).astype(float), .0006 * density)
        c = mix(c, c * np.array((.50, .42, .36)), ground)
        slip = shape.oval(sx, sz)
        c = c * (1 - .45 * np.exp(-np.clip(slip, 0, 1) / .0012))[..., None]
    canvas[place] = c


def paint_side(name, island, canvas):
    y, s, place = island.pixels()
    edge = np.clip((y - (BACK_Y - .034)) / .034, 0, 1)
    if name == 'MoonFrame':
        c = paint_walnut(s, y + .3, 23) * .92
    elif name == 'SiriusUpright':
        c = mix(np.broadcast_to(rgb(25, 51, 39), y.shape + (3,)), rgb(38, 70, 51), noise(y * 50, s * 50, 31))
        gilt = paint_gold(y, s, np.zeros(y.shape), np.zeros(y.shape), np.zeros(y.shape), 33)
        c = mix(c, gilt, step(-.0010, -.0022, y))
    else:
        flat = np.zeros(y.shape)
        c = paint_gold(y, s, .22 + .30 * edge, .45 * np.exp(-np.clip(y + .008, 0, 1) / .004), flat, 35, .85)
    c = c * (1 - .45 * step(.80, 1., edge))[..., None]
    canvas[place] = c


def paint_back(name, shape, island, canvas):
    x, z, place = island.pixels()
    hx, hz = shape.half
    ax = np.abs(x)
    if name == 'LordSirius':
        rim = shape.radius(x, z) - np.hypot(x, z)
        board = shape.oval(x, z) < .0165
        to_board = np.abs(shape.oval(x, z) - .0165)
    else:
        rim = np.minimum(hx - ax, hz - np.abs(z))
        board = rim > .0230
        to_board = np.abs(rim - .0230)
    wood = paint_walnut(z, ax, 51) if name != 'SiriusUpright' else paint_walnut(z, ax, 53) * np.array((.62, .70, .62))
    wood = wood * .80
    if name == 'LordSirius':
        wood = mix(wood, rgb(126, 98, 62), .35)
    # Brown backing board with taped edge and small glazing pins.
    fleck = noise(ax * 420, z * 420, 57, 3)
    card = np.broadcast_to(rgb(150, 118, 80), x.shape + (3,)) * (.80 + .36 * fleck)[..., None]
    card = mix(card, rgb(104, 78, 50), step(.52, .75, noise(ax * 22, z * 22, 58)) * .12)
    tape = board & (to_board < .0085)
    card = np.where(tape[..., None], mix(card, rgb(186, 160, 116), .55), card)
    c = np.where(board[..., None], card, wood)
    c = c * (1 - .55 * np.exp(-to_board / .0011))[..., None]
    along = np.where(hx - ax < hz - np.abs(z), z, ax) if name != 'LordSirius' else np.arctan2(z, ax) * .115
    pin = (np.abs((along / .056) % 1 - .5) * .056 < .0009) & board & (to_board < .0052)
    c = np.where(pin[..., None], rgb(176, 172, 160), c)
    c = c * (1 - .40 * np.exp(-np.clip(rim, 0, 1) / .0022))[..., None]
    # Contact shadow of the folded stand.
    f = FRAMES[name]
    away = np.hypot(np.maximum(ax - .024, 0), np.maximum(np.maximum(z - f['hinge'], f['foot'] - z), 0))
    canvas[place] = c * (1 - .45 * np.exp(-away / .0040))[..., None]


def paint_stand(name, island, canvas):
    x, s, place = island.pixels()
    c = paint_walnut(s, x, 71) * .95
    if name == 'SiriusUpright':
        c = c * np.array((.66, .74, .66))
    edge = np.minimum(.027 - np.abs(x), np.minimum(s, island.b1 - s))
    c = mix(c, rgb(184, 128, 82), np.exp(-np.clip(edge, 0, 1) / .0009) * .35)
    canvas[place] = c


def paint_brass(island, canvas):
    x, z, place = island.pixels()
    brush = noise(x * 60, z * 1500, 91, 2)
    c = np.broadcast_to(rgb(176, 136, 68), x.shape + (3,)) * (.82 + .34 * brush)[..., None]
    canvas[place] = mix(c, rgb(94, 66, 34), step(.5, .8, noise(x * 160, z * 160, 92)) * .5)


def letters(text, height, gap):
    """Roman capitals as signed coverage functions; returns [(x offset, function)] and the total width."""
    def box(x, y, x0, x1, y0, y1):
        return (x >= x0) & (x <= x1) & (y >= y0) & (y <= y1)

    def serif(x, y, cx, base, w=.21):
        t = np.abs(y - base)
        return (np.abs(x - cx) < w - 1.1 * t) & (t < .075) & (y >= 0) & (y <= 1)

    def stem(x, y, cx, half=.075):
        return box(x, y, cx - half, cx + half, 0, 1) | serif(x, y, cx, 0) | serif(x, y, cx, 1)

    def bowl(x, y, x0, y0, y1, rx):
        cy, ry = (y0 + y1) / 2, (y1 - y0) / 2
        outer = ((x - x0) / rx) ** 2 + ((y - cy) / ry) ** 2 < 1
        inner = ((x - x0) / (rx - .15)) ** 2 + ((y - cy) / (ry - .055)) ** 2 < 1
        return outer & ~inner & (x >= x0)

    def stroke(x, y, points, widths):
        p = curve(points, 80)
        w = np.interp(np.linspace(0, 1, 80), np.linspace(0, 1, len(widths)), widths)
        hit = np.zeros(x.shape, bool)
        for (px, py), r in zip(p, w):
            hit |= (x - px) ** 2 + (y - py) ** 2 < r * r
        return hit

    def letter(ch):
        if ch == 'L':
            return .66, lambda x, y: stem(x, y, .20) | box(x, y, .2, .62, 0, .06) | ((x > .54) & (x < .64) & (y > 0) & (y < .26) & (x > .64 - .4 * (.28 - y)))
        if ch == 'O':
            return .92, lambda x, y: (((x - .46) / .45) ** 2 + ((y - .5) / .52) ** 2 < 1) & ~(((x - .46) / .29) ** 2 + ((y - .5) / .455) ** 2 < 1)
        if ch == 'R':
            return .80, lambda x, y: stem(x, y, .20) | bowl(x, y, .28, .47, 1, .38) | box(x, y, .2, .3, .94, 1) | box(x, y, .2, .3, .47, .53) | (
                (np.abs(x - (.40 + (.5 - y) * .66)) < .085) & (y < .5) & (y >= 0)) | serif(x, y, .74, 0, .13)
        if ch == 'D':
            return .86, lambda x, y: stem(x, y, .20) | bowl(x, y, .28, 0, 1, .55) | box(x, y, .2, .3, .945, 1) | box(x, y, .2, .3, 0, .055)
        if ch == 'S':
            return .62, lambda x, y: stroke(x, y, [(.53, .78), (.44, .93), (.27, .95), (.13, .80), (.20, .62), (.42, .43), (.50, .23), (.38, .06), (.20, .05), (.08, .22)],
                                            [.035, .035, .045, .07, .08, .08, .07, .045, .035, .035])
        if ch == 'U':
            return .88, lambda x, y: box(x, y, .13, .28, .3, 1) | box(x, y, .66, .73, .3, 1) | serif(x, y, .205, 1) | serif(x, y, .695, 1, .15) | (
                (y <= .3) & (((x - .43) / .30) ** 2 + ((y - .3) / .32) ** 2 < 1) & ~(((x - .47) / .19) ** 2 + ((y - .3) / .25) ** 2 < 1))
        acute = (lambda x, y: (y > 1.08) & (y < 1.36) & (np.abs(x - .19 - (y - 1.08) * .55) < .035 + (y - 1.08) * .22)) if ch == 'Í' else (lambda x, y: False)
        return .40, lambda x, y: stem(x, y, .20) | acute(x, y)

    out, at = [], 0
    for ch in text:
        if ch == ' ':
            at += height * .42
            continue
        w, shape = letter(ch)
        out.append((at, shape))
        at += w * height + gap
    return out, at - gap


def paint_plaque(island, canvas):
    x, z, place = island.pixels()
    brush = noise(x * 35, z * 1900, 95, 2)
    c = np.broadcast_to(rgb(198, 156, 82), x.shape + (3,)) * (.84 + .28 * brush)[..., None]
    c = mix(c, rgb(120, 82, 40), step(.55, .85, noise(x * 90, z * 90, 96)) * .45)
    edge = np.minimum(island.a1 - np.abs(x), island.b1 - np.abs(z))
    c = mix(c, rgb(240, 210, 146), np.exp(-np.clip(edge, 0, 1) / .0005) * .7)
    c = mix(c, rgb(74, 46, 22), np.exp(-((edge - .0014) / .00022) ** 2) * .85)
    size, gap = .0074, .0011
    glyphs, width = letters('LORD SÍRIUS', size, gap)
    text = np.zeros(x.shape, bool)
    glint = np.zeros(x.shape, bool)
    for at, shape in glyphs:
        gx, gz = (x + width / 2 - at) / size, (z + .0043) / size
        text |= shape(gx, gz)
        glint |= shape(gx, gz + .035)
    c = mix(c, rgb(250, 226, 170), (glint & ~text) * .7)
    canvas[place] = np.where(text[..., None], rgb(44, 25, 13), c)


def read_picture(path, size):
    image = bpy.data.images.load(str(path), check_existing=False)
    if tuple(image.size) != size:
        raise RuntimeError(f'{path}: expected {size[0]}x{size[1]}, got {tuple(image.size)}')
    px = np.empty(size[0] * size[1] * 4, np.float32)
    image.pixels.foreach_get(px)
    bpy.data.images.remove(image)
    return px.reshape(size[1], size[0], 4)[::-1, :, :3].astype(float)


def picture_paths(name):
    expected = [pictures / f'{name}{n}.png' for n in range(1, FRAMES[name]['variants'] + 1)]
    found = sorted(p for p in pictures.glob(f'{name}*.png') if p.stem[len(name):].isdigit())
    if sorted(expected) != found:
        raise RuntimeError(f'{name}: expected exactly {[p.name for p in expected]} in {pictures}, found {[p.name for p in found]}')
    return expected


def write_png(path, pixels):
    """Plain 8-bit RGB PNG, so the same input always gives the same file."""
    data = np.round(np.clip(pixels, 0, 1) * 255).astype(np.uint8)
    # "Up" filter: small enough and trivial to reproduce.
    rows = np.vstack([data[:1], data[1:] - data[:-1]]).reshape(len(data), -1)
    raw = np.c_[np.full(len(data), 2, np.uint8), rows].tobytes()

    def chunk(kind, body):
        return struct.pack('>I', len(body)) + kind + body + struct.pack('>I', zlib.crc32(kind + body))
    path.write_bytes(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', data.shape[1], data.shape[0], 8, 2, 0, 0, 0))
                     + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))


def paint_atlases(name, shape, islands):
    """Write one atlas per picture; the first one is also <Id>BaseColor.png."""
    canvas = np.full((ATLAS * SUPER, ATLAS * SUPER, 3), rgb(70, 52, 36))
    paint_front(name, shape, islands['front'], canvas)
    paint_side(name, islands['side'], canvas)
    paint_back(name, shape, islands['back'], canvas)
    paint_stand(name, islands['stand'], canvas)
    paint_brass(islands['brass'], canvas)
    if 'plaque' in islands:
        paint_plaque(islands['plaque'], canvas)
    canvas = canvas.reshape(ATLAS, SUPER, ATLAS, SUPER, 3).mean((1, 3))
    island = islands['picture']
    x, y, w, h = island.x, island.y, round(island.w), round(island.h)
    px, py = np.meshgrid(np.arange(w) + .5, np.arange(h) + .5)
    if name == 'LordSirius':
        edge = -shape.oval((px / w - .5) * 2 * shape.opening[0], (py / h - .5) * 2 * shape.opening[1]) * island.scale
    else:
        edge = np.minimum(np.minimum(px, w - px), np.minimum(py, h - py))
    shadow = 1 - .30 * np.exp(-np.clip(edge, 0, None) / 4)
    for n, path in enumerate(picture_paths(name), 1):
        picture = read_picture(path, FRAMES[name]['picture'])
        factor = picture.shape[0] // h
        picture = picture.reshape(h, factor, w, factor, 3).mean((1, 3)) * shadow[..., None]
        canvas[y - PAD:y + h + PAD, x - PAD:x + w + PAD] = np.pad(picture, ((PAD, PAD), (PAD, PAD), (0, 0)), mode='edge')
        write_png(textures / f'{name}Variant{n}BaseColor.png', canvas)
    (textures / f'{name}BaseColor.png').write_bytes((textures / f'{name}Variant1BaseColor.png').read_bytes())


# ---------------------------------------------------------------- meshes

class Builder:
    def __init__(self, islands):
        self.bm = bmesh.new()
        self.layer = self.bm.loops.layers.uv.new('UVMap')
        self.islands = islands
        self.level = {}      # moulding ring of each vertex, to tell ridges from cross edges

    def ring(self, points, y):
        """`y` is one depth or one per point."""
        depths = y if hasattr(y, '__len__') else [y] * len(points)
        verts = [self.bm.verts.new((x, d, z)) for (x, z), d in zip(points, depths)]
        self.level.update(dict.fromkeys(verts, len(self.level)))
        return verts

    def face(self, verts, uvs, flat=False):
        face = self.bm.faces.new(verts)
        face.smooth = not flat
        for loop, uv in zip(face.loops, uvs):
            loop[self.layer].uv = uv
        return face

    def planar(self, verts, island, mirror=True, flat=False):
        self.face(verts, [self.islands[island].uv(abs(v.co.x) if mirror else v.co.x, v.co.z) for v in verts], flat)

    def zip(self, outer, inner, paint):
        """Triangles between two closed rings of any size; both start on the right and run counter-clockwise."""
        def places(ring):
            a = np.unwrap([math.atan2(v.co.z / self.aspect, v.co.x) for v in ring])
            return a
        a, b = places(outer), places(inner)
        n, m = len(outer), len(inner)
        i = j = 0
        if n == m:
            for i in range(n):
                k = (i + 1) % n
                quad = outer[i], outer[k], inner[k], inner[i]
                # The shorter diagonal in depth follows ridges instead of cutting them.
                if abs(quad[0].co.y - quad[2].co.y) <= abs(quad[1].co.y - quad[3].co.y):
                    paint((quad[0], quad[1], quad[2]))
                    paint((quad[0], quad[2], quad[3]))
                else:
                    paint((quad[0], quad[1], quad[3]))
                    paint((quad[1], quad[2], quad[3]))
            return
        a, b = np.r_[a, a[0] + 2 * math.pi], np.r_[b, b[0] + 2 * math.pi]
        while i < n or j < m:
            if j == m or (i < n and a[i + 1] - b[j] <= b[j + 1] - a[i]):
                paint((outer[i], outer[(i + 1) % n], inner[j % m]))
                i += 1
            else:
                paint((outer[i % n], inner[(j + 1) % m], inner[j]))
                j += 1


def rings_of(name, shape):
    """Level lines from the outline to the picture edge, each with its depths."""
    result = []
    if name != 'LordSirius':
        for d, dense in shape.rows:
            points = shape.ring(d, dense is True)
            if dense == 'plain':
                ex, ez = max(abs(p[0]) for p in points), max(abs(p[1]) for p in points)
                points = [(ex, ez), (0, ez), (-ex, ez), (-ex, -ez), (0, -ez), (ex, -ez)]
            x, z = np.array(points).T
            h, _ = shape(x, z, False)
            result.append((points, PICTURE_Y - np.minimum(h, TOP)))
        return result
    half = shape.directions()
    angles = np.radians(np.r_[half, 180 - half[-2:0:-1]])
    c, s = np.cos(angles), np.sin(angles)
    r_out = shape.radius(c, s)
    a, b = shape.opening
    r_in = 1 / np.sqrt((c / a) ** 2 + (s / b) ** 2)

    def level(d):
        """Radius where the oval distance equals d."""
        lo, hi = r_in.copy(), r_in + .08
        for _ in range(40):
            mid = (lo + hi) / 2
            above = shape.oval(mid * c, mid * s) > d
            hi, lo = np.where(above, mid, hi), np.where(above, lo, mid)
        return lo
    crest, valley = level(.0215), level(.0135)
    radii = [r_out, r_out - .16 * (r_out - crest), r_out - .55 * (r_out - crest), crest, valley, level(.0050), level(.0022), r_in]
    for i, r in enumerate(radii):
        x, z = r * c, r * s
        if i == 0:
            z = np.where(np.abs(z + shape.half[1]) < 1e-5, -shape.half[1], z)
            x = np.where(np.abs(np.abs(x) - shape.half[0]) < 2e-5, np.sign(x) * shape.half[0], x)
        sample = np.minimum(r, r_out - .0015) / r
        # The coarse mesh follows the average relief; single samples would fall into the gaps between ornaments.
        near = [(0, 0)] + [(q * math.cos(a), q * math.sin(a)) for q in (.0025, .0050) for a in np.arange(8) * math.pi / 4]
        h = shape(x * sample, z * sample, False)[0]
        if i < 4:
            h = np.mean([shape(x * sample + p, z * sample + q, False)[0] for p, q in near], axis=0)
        if i == 0:
            h = h * .55 + .001
        result.append((list(zip(x, z)), PICTURE_Y - np.minimum(h, TOP)))
    return result


def rim_length(name, shape):
    points = np.array(rings_of(name, shape)[0][0])
    return np.linalg.norm(points - np.roll(points, 1, 0), axis=1).sum() / 2


def build_mesh(name, shape, islands, placed):
    f = FRAMES[name]
    b = Builder(islands)
    b.aspect = f['opening'][1] / f['opening'][0]
    rings = [b.ring(points, y) for points, y in rings_of(name, shape)]
    for outer, inner in zip(rings, rings[1:]):
        b.zip(outer, inner, lambda t: b.planar(t, 'front'))
    b.planar(rings[-1], 'picture', mirror=False, flat=True)
    # Outer walls. Both halves share the strip, measured from the bottom centre.
    outline = [(v.co.x, v.co.z) for v in rings[0]]
    back = b.ring(outline, BACK_Y)
    n = len(outline)
    start = min(range(n), key=lambda i: (abs(outline[i][0]) > 1e-6, outline[i][1]))
    s = np.zeros(n)
    order = [(start + i) % n for i in range(n)]
    for p, q in zip(order, order[1:]):
        s[q] = s[p] + math.dist(outline[p], outline[q])
    total = s[order[-1]] + math.dist(outline[order[-1]], outline[start])
    s = np.minimum(s, total - s)
    where = {}
    for i in range(n):
        where[rings[0][i]] = where[back[i]] = s[i]
    for i in range(n):
        k = (i + 1) % n
        quad = back[i], back[k], rings[0][k], rings[0][i]
        b.face(quad, [islands['side'].uv(v.co.y, where[v]) for v in quad])
    # Every outline is star-shaped, so a fan closes the back without overlaps.
    hub = b.bm.verts.new((0, BACK_Y, 0))
    for i in range(n):
        b.planar((back[(i + 1) % n], back[i], hub), 'back', flat=True)
    if name == 'LordSirius':
        w, z0, z1 = shape.plaque
        solid(b, [(-w, z0), (w, z0), (w, z1), (-w, z1)], PICTURE_Y - TOP, PICTURE_Y - .0090, 'plaque', (z0 + z1) / 2, bevel=.0012)
    top = f['hinge']
    solid(b, [(-.0165, top - .004), (.0165, top - .004), (.0165, top + .009), (-.0165, top + .009)], .0150, .0290, 'brass', None)
    body = set(b.bm.verts)
    finish(b, shape, body)
    if placed:
        tilt = Matrix.Rotation(-TILT, 4, 'X')
        for v in b.bm.verts:
            v.co = tilt @ v.co
        floor = -f['half'][1]
        drop = floor - min(v.co.z for v in b.bm.verts)
        for v in b.bm.verts:
            v.co.z += drop
        hinge = tilt @ Vector((0, sum(STAND_Y) / 2, top))
        hinge.z += drop
        height, length = hinge.z - floor, top - f['foot']
        if length <= height:
            raise RuntimeError(f'{name}: the stand is too short to reach the floor')
        foot = hinge.y + math.sqrt(length ** 2 - height ** 2)
        stand(b, (hinge.y, hinge.z), (foot, floor), (STAND_Y[1] - STAND_Y[0]) / 2, length)
    else:
        middle = sum(STAND_Y) / 2
        stand(b, (middle, top), (middle, f['foot']), (STAND_Y[1] - STAND_Y[0]) / 2, top - f['foot'])
    bm = b.bm
    finish(b, shape, set(b.bm.verts) - body)
    mesh = bpy.data.meshes.new(name + ('Placed' if placed else ''))
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def finish(b, shape, verts):
    """Triangulate and choose hard edges: crisp along moulding steps, mitres and boxes, soft across the carving."""
    faces = [face for face in b.bm.faces if len(face.verts) > 3 and face.verts[0] in verts]
    bmesh.ops.triangulate(b.bm, faces=faces, quad_method='FIXED', ngon_method='EAR_CLIP')
    oval = isinstance(shape, Baroque)
    for edge in b.bm.edges:
        if edge.verts[0] not in verts:
            continue
        p, q = (b.level.get(v) for v in edge.verts)
        limit = (75 if oval else 32) if p is not None and p == q else 60
        if not oval and p is not None and q is not None:
            x, z = np.array([(v.co.x, v.co.z) for v in edge.verts]).T
            if (shape.carve(x, z, False) > 0).all():
                limit = 75
        edge.smooth = edge.calc_face_angle(0) < math.radians(limit)


def solid(b, outline, front, back, island, centre, bevel=0):
    """Box with a front outline (counter-clockwise from the front) and an optional chamfer."""
    ax, az = np.array(outline).mean(0)
    lo_x, lo_z = np.array(outline).min(0)

    def uv(v, spread=1.):
        if centre is None:
            return b.islands[island].uv(min(v.co.x - lo_x, .034), min((v.co.z - lo_z) + (v.co.y - front) * .8, .034))
        return b.islands[island].uv(v.co.x, v.co.z - centre)
    inner = [(x - math.copysign(bevel, x - ax), z - math.copysign(bevel, z - az)) for x, z in outline]
    rings = [b.ring(inner, front)] + ([b.ring(outline, front + bevel)] if bevel else []) + [b.ring(outline, back)]
    b.face(rings[0], [uv(v) for v in rings[0]], True)
    for near, far in zip(rings, rings[1:]):
        for i in range(4):
            k = (i + 1) % 4
            quad = far[i], far[k], near[k], near[i]
            b.face(quad, [uv(v) for v in quad], True)
    b.face(rings[-1][::-1], [uv(v) for v in rings[-1][::-1]], True)


def stand(b, top, foot, thick, length):
    """Tapered strut; both ends are cut level so that the foot rests flat on the floor."""
    rows = [(foot, .027, 0), (top, .019, length)]
    v = [[b.bm.verts.new((x, y + dy, z)) for x, dy in ((-w, -thick), (w, -thick), (w, thick), (-w, thick))] for (y, z), w, _ in rows]
    along = {vert: s for row, (_, _, s) in zip(v, rows) for vert in row}
    lo, hi = v
    for i in range(4):
        k = (i + 1) % 4
        quad = lo[i], lo[k], hi[k], hi[i]
        wide = i in (0, 2)
        b.face(quad, [b.islands['stand'].uv(q.co.x if wide else (q.co.y - top[0]) * .5, along[q]) for q in quad], True)
    b.face(lo[::-1], [b.islands['stand'].uv(q.co.x, .001 + (q.co.y - foot[0] + thick)) for q in lo[::-1]], True)
    b.face(hi, [b.islands['stand'].uv(q.co.x, length - .016 + (q.co.y - top[0] + thick)) for q in hi], True)


# ---------------------------------------------------------------- files

def atlas_material(name):
    material = bpy.data.materials.new(name + 'Atlas')
    material.use_nodes = True
    bsdf = material.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Metallic'].default_value = 0
    bsdf.inputs['Roughness'].default_value = .62
    texture = material.node_tree.nodes.new('ShaderNodeTexImage')
    texture.image = bpy.data.images.load(str(textures / f'{name}BaseColor.png'), check_existing=False)
    material.node_tree.links.new(texture.outputs['Color'], bsdf.inputs['Base Color'])
    material.use_backface_culling = True
    return material


def pack(name):
    """Pack the atlas on disk into the open file and save it."""
    data = (textures / f'{name}BaseColor.png').read_bytes()
    images = [node.image for material in bpy.data.materials if material.node_tree
              for node in material.node_tree.nodes if node.type == 'TEX_IMAGE' and node.image]
    if len(images) != 1:
        raise RuntimeError(f'{name}: expected exactly one atlas image')
    images[0].pack(data=data, data_len=len(data))
    images[0].filepath = f'//../Assets/MoreScrapItems/Textures/{name}BaseColor.png'


def save(path):
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path), relative_remap=False)


def write_blend(name, shape, islands, placed):
    stem = name + ('Placed' if placed else '')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    mesh = build_mesh(name, shape, islands, placed)
    mesh.materials.append(atlas_material(name))
    obj = bpy.data.objects.new(stem, mesh)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    pack(name)
    save(art / f'{stem}.blend')
    v = np.array([p.co for p in mesh.vertices])
    entry = {'triangles': len(mesh.polygons), 'objects': 1, 'materials': 1, 'texture': f'{ATLAS}x{ATLAS}',
             'bounds': [v.min(0).round(7).tolist(), v.max(0).round(7).tolist()]}
    if placed:
        entry.update(backward_tilt_degrees=15, floor_z=-FRAMES[name]['half'][1])
    print(f'FRAME {stem}: {entry["triangles"]} triangles, size {(v.max(0) - v.min(0)).round(4).tolist()}')
    return entry


def render_icon(name):
    """Three-quarter view of the saved held model on a transparent background."""
    bpy.ops.wm.open_mainfile(filepath=str(art / f'{name}.blend'))
    scene = bpy.context.scene
    obj = bpy.data.objects[name]
    scene.world = bpy.data.worlds.new('IconWorld')
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes.get('Background') or scene.world.node_tree.nodes.new('ShaderNodeBackground')
    background.inputs['Color'].default_value = (.80, .84, .90, 1)
    background.inputs['Strength'].default_value = .5
    for location, energy, size in (((-.45, -.75, .65), 8.5, .5), ((.7, -.35, .1), 2.5, .4)):
        light = bpy.data.lights.new('IconLight', 'AREA')
        light.energy, light.size, light.shape = energy, size, 'DISK'
        lamp = bpy.data.objects.new('IconLight', light)
        lamp.location = location
        lamp.rotation_euler = (-Vector(location)).to_track_quat('-Z', 'Y').to_euler()
        scene.collection.objects.link(lamp)
    camera = bpy.data.objects.new('IconCamera', bpy.data.cameras.new('IconCamera'))
    scene.collection.objects.link(camera)
    direction = Vector((.42, -1, .22)).normalized()
    turn = (-direction).to_track_quat('-Z', 'Y')
    seen = np.array([turn.inverted() @ v.co for v in obj.data.vertices])[:, :2]
    middle = (seen.min(0) + seen.max(0)) / 2
    camera.location = direction * 1.5 + turn @ Vector((*middle, 0))
    camera.rotation_euler = turn.to_euler()
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = float((seen.max(0) - seen.min(0)).max()) * 1.06
    scene.camera = camera
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 64
    scene.view_settings.view_transform = 'Standard'
    scene.render.resolution_x = scene.render.resolution_y = 512
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.filepath = str(models / f'{name}Icon.png')
    bpy.ops.render.render(write_still=True)


def create(name):
    f = FRAMES[name]
    shape = SHAPES[name](f['half'], f['opening'])
    islands = layout(name, rim_length(name, shape))
    paint_atlases(name, shape, islands)
    if args.textures_only:
        for stem in (name, name + 'Placed'):
            bpy.ops.wm.open_mainfile(filepath=str(art / f'{stem}.blend'))
            pack(name)
            save(art / f'{stem}.blend')
    else:
        entries = {name + ('Placed' if placed else ''): write_blend(name, shape, islands, placed) for placed in (False, True)}
        # Read as late as possible: the file also holds the entry of the mug.
        report = json.loads(report_path.read_text(encoding='utf-8')) if report_path.is_file() else {}
        report.update(entries)
        report_path.write_text(json.dumps(report, indent=2), encoding='utf-8')
    if not args.skip_icon:
        render_icon(name)
    print(f'SIRIUS_FRAME_COMPLETE {name}')


for frame_name in selected_frames:
    create(frame_name)
