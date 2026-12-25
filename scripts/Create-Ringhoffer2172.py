"""Generate Prague motor car 2172 with "krasin" trailer 1419: mesh, 512 px atlases, .blend and icon.

Run with Blender --background --python scripts/Create-Ringhoffer2172.py -- --project-root .
Then export the FBX with scripts/Export-Edited-Model.py -- --project-root . --model Ringhoffer2172.
Add --skip-icon for a quicker geometry iteration.
Add --look Christmas to paint the Christmas atlases and icon instead. Both looks share the model, so this
leaves the .blend, the FBX and the everyday atlases alone. The decoration follows photos of the Prague
Christmas fleet: motor cars 2210 and 2272 from 2021-2026 and trailer 1419 itself from December 2026.

Everything is modelled in real metres (x forwards, y left, z above the rail) and scaled once at the end, so
the constants below can be checked against published dimensions of the two car families:
  motor car  body 9.92 x 2.13 m, wheelbase 3.10 m, clerestory top 3.28 m
  trailer    body 10.41 x 2.13 m, wheelbase 3.65 m, roof 2.92 m
Both cars are symmetrical under a half turn, so each half is built once and repeated.
The two cars are separate meshes; the TrailerPivot empty marks the coupler the trailer swings on.
Empties named Light* mark where the Unity builder places the headlight and saloon lights.
Paint, wood, canvas, iron, fleet numbers and the crest come from generated images in
Art/Source/Ringhoffer2172; layout, lining and lettering are painted here.
"""
import argparse
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

parser = argparse.ArgumentParser()
parser.add_argument('--project-root', default='.')
parser.add_argument('--look', choices=('Normal', 'Christmas'), default='Normal')
parser.add_argument('--skip-icon', action='store_true')
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
root = Path(args.project_root).resolve()
art = root / 'Art'
source = art / 'Source/Ringhoffer2172'
models = root / 'Assets/MoreScrapItems/Models'
textures = root / 'Assets/MoreScrapItems/Textures'

ID = 'Ringhoffer2172'
CHRISTMAS = args.look == 'Christmas'
LOOK_ID = ID + ('Christmas' if CHRISTMAS else '')      # names the atlases and the icon
LENGTH = 1.094        # finished length over couplers in metres
SIZE, SS = 512, 4     # atlas size and supersampling factor
MAX_TRIANGLES = 4000

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
for block in (bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.cameras, bpy.data.lights):
    for item in list(block):
        block.remove(item)

# --------------------------------------------------------------------------------------------
# Real dimensions.
M_SALOON, M_DOOR, M_HALF_W = 2.90, 4.05, 1.065      # half length of saloon, end of door, half width
M_SKIRT, M_BAND, M_BELT, M_RAIL = .86, 1.21, 1.69, 1.77
M_WIN0, M_WIN1, M_EAVE, M_ROOF = 1.85, 2.60, 2.66, 2.74
M_FLOOR = .86
# Glazed platform end (five facets) and the smooth dash in front of it, right-hand half from door to centre.
M_GLASS = [(4.05, -1.03), (4.55, -.955), (4.86, -.545)]
M_DASH = [(4.05, -1.03), (4.42, -1.0), (4.72, -.86), (4.89, -.56), (4.955, -.18)]

T_HALF, T_TAPER, T_DOOR, T_END_W = 5.205, 3.87, 1.045, .775
T_SKIRT, T_BELT, T_RAIL = .20, 1.47, 1.53
T_WIN0, T_WIN1, T_EAVE, T_ROOF = 1.58, 2.38, 2.46, 2.54


def mirrored(points):
    return points + [(x, -y) for x, y in reversed(points)]


M_GLASS, M_DASH = mirrored(M_GLASS), mirrored(M_DASH)


def path_length(points):
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))


DASH_LENGTH = path_length(M_DASH)
T_SIDE = math.dist((T_TAPER, -M_HALF_W), (T_HALF, -T_END_W))   # tapered part of the trailer side
T_BAY = T_TAPER - T_DOOR                                       # straight part between taper and doors

# --------------------------------------------------------------------------------------------
# Atlas layout in final pixels: x, y from the top-left, width, height.
regions = {
    'motor_side': (4, 4, 504, 82), 'trailer_side': (4, 93, 504, 82),
    'dash': (4, 182, 270, 74), 'trailer_end': (281, 182, 122, 78), 'door': (410, 182, 46, 150),
    'wheel': (463, 182, 44, 44), 'lens': (463, 233, 44, 44), 'marker': (463, 284, 44, 44),
    'cream': (4, 264, 118, 70), 'wood': (129, 264, 118, 70), 'chrome': (254, 268, 40, 30),
    'lens_off': (254, 305, 26, 26), 'red': (332, 268, 24, 24),
    'orange': (363, 268, 40, 24), 'white': (287, 305, 24, 26),
    'lamp': (349, 300, 24, 30), 'dark': (380, 300, 22, 30),
    'iron': (4, 342, 110, 34), 'truck': (4, 383, 110, 38), 'lit_slats': (121, 342, 90, 50), 'lit_cream': (218, 342, 60, 50),
    'lit_wood': (285, 342, 60, 50), 'lit_floor': (121, 399, 90, 21), 'riser': (218, 399, 60, 21),
    'route': (352, 342, 44, 44), 'plate': (352, 393, 112, 30),
    'flag': (403, 342, 26, 36), 'clerestory': (4, 428, 504, 18), 'eave': (4, 452, 504, 19),
    'roof': (4, 477, 504, 31),
}
# The eave strip unrolls half of a car's roof edge. Its rows, in pixels from the bottom: the trailer's edge board,
# then the motor car's edge board and the first two courses of its roof, wide enough for a garland.
EAVE_TRAILER, EAVE_MOTOR = (0, 4), (5, 8.1, 11.5, 19)

# --------------------------------------------------------------------------------------------
# Painting on supersampled canvases. Values are stored sRGB, as in the other atlases.
base = np.zeros((SIZE * SS, SIZE * SS, 3), np.float32)
glow = np.zeros_like(base)
C = {
    'red': (.72, .085, .065), 'red_dark': (.20, .035, .03), 'gold': (.90, .66, .20), 'cream': (.93, .91, .83),
    'strip': (.12, .10, .09), 'ink': (.22, .20, .18), 'black': (.05, .05, .05),
    'white': (.95, .95, .92), 'flag_gold': (.97, .73, .08), 'flag_red': (.80, .07, .06),
}


def load(name):
    """Return a source image as float RGB, top row first."""
    image = bpy.data.images.load(str(source / f'{name}.png'))
    w, h = image.size
    px = np.empty(w * h * image.channels, np.float32)
    image.pixels.foreach_get(px)
    px = np.flipud(px.reshape(h, w, image.channels))[..., :3].copy()
    bpy.data.images.remove(image)
    return px


def resize(px, w, h):
    """Area-average (or repeat) an image to w x h."""
    def axis(a, n):
        edges = np.linspace(0, a.shape[0], n + 1)
        lo = np.minimum(edges[:-1].astype(int), a.shape[0] - 1)
        hi = np.maximum(np.ceil(edges[1:]).astype(int), lo + 1)
        total = np.concatenate([np.zeros((1, *a.shape[1:]), np.float64), np.cumsum(a, axis=0, dtype=np.float64)])
        return (total[hi] - total[lo]) / (hi - lo).reshape(-1, *[1] * (a.ndim - 1))
    return axis(axis(px, h).swapaxes(0, 1), w).swapaxes(0, 1).astype(np.float32)


def px_box(name, u0=0., v0=0., u1=1., v1=1.):
    x, y, w, h = regions[name]
    return [int(round(v * SS)) for v in (x + u0 * w, y + v0 * h, x + u1 * w, y + v1 * h)]


def rect(x0, y0, x1, y1, color, canvas=base):
    x0, x1, y0, y1 = (int(round(v * SS)) for v in (min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1)))
    canvas[y0:y1, x0:x1] = color


def frame(x0, y0, x1, y1, width, color):
    rect(x0, y0, x1, y0 + width, color)
    rect(x0, y1 - width, x1, y1, color)
    rect(x0, y0, x0 + width, y1, color)
    rect(x1 - width, y0, x1, y1, color)


def circle(cx, cy, r, color, canvas=base):
    x0, x1, y0, y1 = (int(v * SS) for v in (cx - r, cx + r + 1, cy - r, cy + r + 1))
    yy, xx = np.mgrid[y0:y1, x0:x1]
    canvas[y0:y1, x0:x1][((xx + .5) / SS - cx) ** 2 + ((yy + .5) / SS - cy) ** 2 <= r * r] = color


def text(body, cx, cy, width, height, color):
    """Fill text from Blender's built-in font, fitted to a box."""
    curve = bpy.data.curves.new('atlas text', 'FONT')
    curve.body = body
    obj = bpy.data.objects.new('atlas text', curve)
    bpy.context.scene.collection.objects.link(obj)
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    mesh.calc_loop_triangles()
    tris = np.array([[mesh.vertices[i].co.xy[:] for i in t.vertices] for t in mesh.loop_triangles])
    evaluated.to_mesh_clear()
    bpy.data.objects.remove(obj)
    bpy.data.curves.remove(curve)
    lo, hi = tris.reshape(-1, 2).min(axis=0), tris.reshape(-1, 2).max(axis=0)
    mid, (sx, sy) = (lo + hi) / 2, (width / (hi[0] - lo[0]), height / (hi[1] - lo[1]))
    tris = np.stack([cx + (tris[..., 0] - mid[0]) * sx, cy - (tris[..., 1] - mid[1]) * sy], axis=-1) * SS
    for tri in tris:
        x0, y0 = np.floor(tri.min(axis=0)).astype(int)
        x1, y1 = np.ceil(tri.max(axis=0)).astype(int) + 1
        yy, xx = np.mgrid[y0:y1, x0:x1] + .5
        (ax, ay), (bx, by), (ex, ey) = tri
        d = (by - ey) * (ax - ex) + (ex - bx) * (ay - ey)
        if abs(d) < 1e-9:
            continue
        l1 = ((by - ey) * (xx - ex) + (ex - bx) * (yy - ey)) / d
        l2 = ((ey - ay) * (xx - ex) + (ax - ex) * (yy - ey)) / d
        base[y0:y1, x0:x1][(l1 >= 0) & (l2 >= 0) & (l1 + l2 <= 1)] = color


def decal(name, cx, cy, width, height, decal_tone=.92):
    """Paste a generated decal keyed from its green background, cropped to its content."""
    px = decals[name]
    spill = np.clip((px[..., 1] - np.maximum(px[..., 0], px[..., 2])) * 3, 0, 1)
    alpha = 1 - spill
    ys, xs = np.where(alpha > .6)
    crop = slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1)
    px, alpha = px[crop].copy(), alpha[crop]
    px[..., 1] = np.minimum(px[..., 1], np.maximum(px[..., 0], px[..., 2]))
    w, h = int(width * SS), int(height * SS)
    a = resize(alpha, w, h)[..., None]
    color = resize(px * alpha[..., None], w, h) / np.maximum(a, 1e-3)
    x0, y0 = int((cx - width / 2) * SS), int((cy - height / 2) * SS)
    view = base[y0:y0 + h, x0:x0 + w]
    view[:] = view * (1 - a) + np.clip(color * decal_tone, 0, 1) * a


def eave_rows(low, high):
    """Canvas rows of the eave strip between two heights above its bottom."""
    bottom = px_box('eave')[3]
    return slice(int(round(bottom - high * SS)), int(round(bottom - low * SS)))


def fill(name, tex, tint=None, strength=1., crop=(0, 0, 1, 1), warm=None):
    """Fill a region with a generated material, optionally re-tinted to a livery colour."""
    x0, y0, x1, y1 = px_box(name)
    h, w = tex.shape[:2]
    px = resize(tex[int(crop[1] * h):int(crop[3] * h), int(crop[0] * w):int(crop[2] * w)], x1 - x0, y1 - y0)
    if tint is not None:
        px = np.array(tint) * (1 + (px / px.mean(axis=(0, 1)) - 1) * strength)
    base[y0:y1, x0:x1] = np.clip(px, 0, 1)
    if warm is not None:
        glow[y0:y1, x0:x1] = np.clip(px * np.array(warm), 0, 1)


def weather(name, tex, strength):
    """Multiply the finished paintwork of a region by a material's own wear."""
    x0, y0, x1, y1 = px_box(name)
    px = resize(tex, x1 - x0, y1 - y0).mean(axis=2, keepdims=True)
    base[y0:y1, x0:x1] *= np.clip(1 + (px / px.mean() - 1) * strength, .5, 1.2)


def shade(name, top=1., bottom=1., size=.12):
    """Painted contact shadow along the top and bottom of a panel strip."""
    x0, y0, x1, y1 = px_box(name)
    t = np.linspace(0, 1, y1 - y0)[:, None, None]
    k = 1 - (1 - top) * np.clip(1 - t / size, 0, 1) - (1 - bottom) * np.clip(1 - (1 - t) / size, 0, 1)
    base[y0:y1, x0:x1] *= k


def mapper(name, s1, z0, z1):
    x, y, w, h = regions[name]
    return (lambda s: x + s / s1 * w), (lambda z: y + (z1 - z) / (z1 - z0) * h)


def lined(x0, y0, x1, y1, notch=True):
    """Red panel with a dark edge, a gold line and notched corners."""
    rect(x0, y0, x1, y1, C['red'])
    frame(x0, y0, x1, y1, .7, C['red_dark'])
    frame(x0 + 2, y0 + 2, x1 - 2, y1 - 2, .9, C['gold'])
    if notch:
        for cx, sx in ((x0 + 2, 1), (x1 - 2, -1)):
            for cy, sy in ((y0 + 2, 1), (y1 - 2, -1)):
                rect(cx, cy, cx + sx * 4, cy + sy * 4, C['gold'])
                rect(cx - sx * .2, cy - sy * .2, cx + sx * 3, cy + sy * 3, C['red'])
                rect(cx + sx * 1.2, cy + sy * 1.2, cx + sx * 2.2, cy + sy * 2.2, C['gold'])


tex = {name: load(name) for name in ('paint_red', 'paint_cream', 'roof_canvas', 'wood_oak', 'iron_dark', 'saloon')}
decals = {name: load(name) for name in ('num2172', 'num1419', 'crest')}
base[:] = C['cream']


def bulb(x, y, color, size=.62):
    """One LED: a white-hot core with a small coloured halo baked into both atlases."""
    r = size * 3.
    x0, x1, y0, y1 = (int(v * SS) for v in (x - r, x + r + 1, y - r, y + r + 1))
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d = np.sqrt(((xx + .5) / SS - x) ** 2 + ((yy + .5) / SS - y) ** 2)
    core = np.clip((size - d) * SS * .7, 0, 1)[..., None]
    halo = np.clip(1 - d / r, 0, 1)[..., None] ** 2
    color = np.array(color)
    b, g = base[y0:y1, x0:x1], glow[y0:y1, x0:x1]
    b[:] = np.maximum(b * (1 - core) + core * (color * .5 + .5), b)
    g[:] = np.maximum(g, np.clip(color * halo * .60 + (color * .35 + .65) * core, 0, 1))


def halo(x, y, r, color, strength):
    """Coloured light that a bulb throws on the paint around it."""
    x0, x1, y0, y1 = (int(v * SS) for v in (x - r, x + r + 1, y - r, y + r + 1))
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d = np.sqrt(((xx + .5) / SS - x) ** 2 + ((yy + .5) / SS - y) ** 2)
    lit = np.clip(1 - d / r, 0, 1)[..., None] ** 1.5 * strength * np.array(color) * base[y0:y1, x0:x1]
    glow[y0:y1, x0:x1] = np.clip(glow[y0:y1, x0:x1] + lit, 0, 1)


def string(points, color, step=2.8, jitter=.4, size=.62):
    """Bulbs along a polyline in atlas pixels."""
    rng, carry = np.random.default_rng(int(points[0][0] * 7 + points[0][1] * 13)), 0.
    for a, b in zip(points, points[1:]):
        length, at = math.dist(a, b), carry
        while at < length:
            t = at / length
            jx, jy = rng.uniform(-jitter, jitter, 2)
            bulb(a[0] + (b[0] - a[0]) * t + jx, a[1] + (b[1] - a[1]) * t + jy, color, size * rng.uniform(.8, 1.15))
            at += step
        carry = at - length


def light_up(x0, y0, x1, y1, color, strength, upwards=False):
    """Soft light that a string along the upper (or lower) edge of a box throws on the paint."""
    x0, y0, x1, y1 = (int(round(v * SS)) for v in (x0, y0, x1, y1))
    fade = np.linspace(1, 0, y1 - y0)[::-1 if upwards else 1, None, None] ** 1.5 * strength
    lit = base[y0:y1, x0:x1] * np.array(color) * fade
    glow[y0:y1, x0:x1] = np.maximum(glow[y0:y1, x0:x1], lit)


def cutout(name, trim=.02):
    """A generated ornament keyed from its magenta background, without edge rows covered less than trim."""
    px = load(name)
    spill = np.clip(np.minimum(px[..., 0], px[..., 2]) - px[..., 1], 0, 1)
    alpha = 1 - np.clip(spill * 2.5, 0, 1)
    px[..., 0] -= spill
    px[..., 2] -= spill
    rows, columns = (np.where((alpha > .6).mean(axis=k) > trim)[0] for k in (1, 0))
    crop = slice(rows[0], rows[-1] + 1), slice(columns[0], columns[-1] + 1)
    px, alpha = px[crop], alpha[crop]
    # Stronger colour keeps the needles green and the baubles bright once scaled down.
    grey = px.mean(axis=2, keepdims=True)
    return np.clip(grey + (px - grey) * 1.45, 0, 1), alpha


def paste(ornament, x0, y0, x1, y1, copies=1, light=1., lit=0.):
    """Blend an ornament into a box, repeated side by side; lit is the share of it that glows."""
    px, alpha = ornament
    x0, y0, x1, y1 = (int(round(v * SS)) for v in (x0, y0, x1, y1))
    edges = np.linspace(x0, x1, copies + 1).round().astype(int)
    for a, b in zip(edges, edges[1:]):
        k = resize(alpha, b - a, y1 - y0)[..., None]
        color = resize(px * alpha[..., None], b - a, y1 - y0) / np.maximum(k, 1e-3)
        view = base[y0:y1, a:b]
        view[:] = view * (1 - k) + np.clip(color * light, 0, 1) * k
        view = glow[y0:y1, a:b]
        view[:] = view * (1 - k) + np.clip(color * np.array((1., .80, .55)) * lit, 0, 1) * k


# Motor car side: three lined panels above the ivory company lettering.
X, Z = mapper('motor_side', 2 * M_SALOON, M_SKIRT, M_BELT)
rect(X(0), Z(M_BELT), X(5.8), Z(M_SKIRT), C['strip'])
for s0, s1 in ((.03, 1.13), (1.17, 4.63), (4.67, 5.77)):
    lined(X(s0), Z(M_BELT - .01), X(s1), Z(M_BAND + .015))
rect(X(.03), Z(M_BAND - .015), X(5.77), Z(M_SKIRT + .025), C['cream'])
for s in (.58, 5.22):
    decal('num2172', X(s), Z(1.44), 37, 15)
decal('crest', X(2.9), Z(1.44), 18, 23)
text('ELEKTRICKÉ DRÁHY HLAVNÍHO MĚSTA PRAHY.', X(2.9), Z(1.04), 395, 13, C['ink'])
weather('motor_side', tex['paint_red'], .55)
shade('motor_side', .72, .82, .10)

# Trailer side: tapered bay, straight bay | doors | straight bay, tapered bay.
total = 2 * (T_SIDE + T_BAY)
X, Z = mapper('trailer_side', total, T_SKIRT, T_BELT)
rect(X(0), Z(T_BELT), X(total), Z(T_SKIRT), C['strip'])
for s0, s1 in ((0, T_SIDE), (T_SIDE, total / 2), (total / 2, total - T_SIDE), (total - T_SIDE, total)):
    lined(X(s0) + 1.5, Z(T_BELT - .01), X(s1) - 1.5, Z(.91))
    rect(X(s0) + 1.5, Z(.81), X(s1) - 1.5, Z(T_SKIRT), C['cream'])
decal('num1419', X(T_SIDE + 1.95), Z(1.19), 33, 14)
decal('crest', X(total / 2 + 1.0), Z(1.19), 18, 23)
weather('trailer_side', tex['paint_cream'], .8)
shade('trailer_side', .72, .80, .10)

# Curved dash: plain red, a double gold line under the belt and at the door posts.
X, Z = mapper('dash', DASH_LENGTH, .80, M_BELT)
rect(X(0), Z(M_BELT), X(DASH_LENGTH), Z(.80), C['red'])
rect(X(0), Z(1.632), X(DASH_LENGTH), Z(1.618), C['gold'])
for s in (.05, DASH_LENGTH - .05):
    rect(X(s) - .5, Z(1.62), X(s) + .5, Z(.84), C['gold'])
decal('num2172', X(DASH_LENGTH / 2), Z(1.487), 66, 19)
weather('dash', tex['paint_red'], .6)
shade('dash', .70, .78, .10)

X, Z = mapper('trailer_end', 2 * T_END_W, .46, T_BELT)
rect(X(0), Z(T_BELT), X(2 * T_END_W), Z(.46), C['strip'])
lined(X(.09), Z(T_BELT - .015), X(2 * T_END_W - .09), Z(.49), notch=False)
decal('num1419', X(T_END_W), Z(1.05), 56, 23)
weather('trailer_end', tex['paint_red'], .6)
shade('trailer_end', .72, .80, .10)

# One door leaf, used eight times on each car.
x, y, w, h = regions['door']
rect(x, y, x + w, y + h, C['cream'])
lined(x + 9, y + 82, x + w - 9, y + h - 8, notch=False)
rect(x, y, x + .8, y + h, (.45, .43, .38))
weather('door', tex['paint_cream'], .9)
shade('door', .75, .80, .06)

fill('cream', tex['paint_cream'], C['cream'], .8, (0, 0, 1, .8))
fill('wood', tex['wood_oak'], (.60, .37, .17), 1.)
fill('iron', tex['iron_dark'], (.155, .135, .12), .8)
fill('lit_slats', tex['saloon'], crop=(0, .70, 1, .92), warm=(.42, .32, .22))
fill('lit_cream', tex['paint_cream'], (.95, .87, .70), .5, (0, 0, 1, .6), warm=(.50, .40, .27))
fill('lit_wood', tex['wood_oak'], (.56, .37, .20), 1., warm=(.42, .33, .24))
fill('lit_floor', tex['wood_oak'].swapaxes(0, 1), (.34, .22, .13), 1.2, warm=(.30, .22, .14))
fill('roof', tex['roof_canvas'], (.87, .86, .80), .28, (0, .1, 1, .9))
fill('orange', tex['paint_red'], (.84, .30, .10), .8)
fill('red', tex['paint_red'], C['red'], .6)
fill('white', tex['paint_cream'], (.80, .80, .76), .6)
shade('roof', 1, .80, .16)
# The eave strip: cream edge boards below, canvas shaded like the rest of the roof above.
fill('eave', tex['roof_canvas'], (.87, .86, .80), .28, (0, .1, 1, .5))
x0, y0, x1, y1 = px_box('eave')
above = (y1 - np.arange(y0, y1) - .5) / SS
base[y0:y1, x0:x1] *= np.interp(above, EAVE_MOTOR[1:], (.80, .8625, 1))[:, None, None]
boards = eave_rows(0, EAVE_MOTOR[1])
base[boards, x0:x1] = C['cream']
# Polished metal carries a painted sky, horizon and ground reflection.
for name, tone in (('chrome', (1., 1., 1.02)),):
    x0, y0, x1, y1 = px_box(name)
    level = np.interp(np.linspace(0, 1, y1 - y0), (0, .42, .50, .56, 1), (.95, .74, .60, .22, .62))
    base[y0:y1, x0:x1] = np.clip(level[:, None, None] * np.array(tone), 0, 1)
for name, color in (('dark', (.055, .05, .048)), ('lamp', (1., .93, .74)), ('lens_off', (.62, .64, .62))):
    x, y, w, h = regions[name]
    rect(x, y, x + w, y + h, color)
x, y, w, h = regions['lamp']
rect(x, y, x + w, y + h, (1., .86, .58), glow)

# Clerestory lights: short, four long, two short, four long, short.
x, y, w, h = regions['clerestory']
rect(x, y, x + w, y + h, C['cream'])
widths = [.6, 1, 1, 1, 1, .6, .6, 1, 1, 1, 1, .6]
at = x + 3
for k in widths:
    pane = k * (w - 6) / sum(widths)
    rect(at + 1.5, y + 3, at + pane - 1.5, y + h - 3, (.13, .09, .06))
    rect(at + 3, y + 4.5, at + pane - 3, y + h - 4.5, (.20, .14, .09))
    rect(at + 3, y + 4.5, at + pane - 3, y + h - 4.5, (.42, .28, .13), glow)
    at += pane

x, y, w, h = regions['riser']
rect(x, y, x + w, y + h, (.05, .045, .04))
for i in range(15):
    rect(x + 2 + i * 3.9, y + 4, x + 3.6 + i * 3.9, y + h - 4, (.27, .25, .23))
# Truck side from the car's centre outwards: frame, axlebox, leaf and coil springs, resistor box.
X, Z = mapper('truck', 2.35, .26, .62)
x, y, w, h = regions['truck']
rect(x, y, x + w, y + h, (.045, .04, .038))
steel, edge = (.17, .15, .135), (.27, .24, .21)
rect(X(0), Z(.60), X(2.35), Z(.52), steel)
rect(X(0), Z(.60), X(2.35), Z(.585), edge)
for s0, s1 in ((.0, .30), (.38, .82)):
    rect(X(s0), Z(.48), X(s1), Z(.29), (.12, .105, .095))
    rect(X(s0), Z(.48), X(s1), Z(.465), edge)
for s0 in (1.02, 1.98):
    for i in range(5):
        rect(X(s0), Z(.50 - i * .045), X(s0 + .12), Z(.475 - i * .045), edge)
weather('truck', tex['iron_dark'], .5)

x, y, w, h = regions['route']
rect(x, y, x + w, y + h, (.05, .05, .055))
frame(x, y, x + w, y + h, 1.6, (.20, .20, .20))
text('42', x + w / 2, y + h / 2, 29, 27, C['white'])
glow[tuple(slice(*v) for v in ((px_box('route')[1], px_box('route')[3]), (px_box('route')[0], px_box('route')[2])))] = \
    base[px_box('route')[1]:px_box('route')[3], px_box('route')[0]:px_box('route')[2]] * .35
x, y, w, h = regions['plate']
rect(x, y, x + w, y + h, C['white'])
frame(x + 1, y + 1, x + w - 1, y + h - 1, .9, (.12, .12, .12))
text('42', x + 21, y + h / 2, 23, 18, C['black'])
text('OKRUŽNÍ JÍZDA', x + 73, y + 9.5, 58, 6.5, C['black'])
text('DLABAČOV', x + 73, y + 20.5, 60, 9, C['black'])
x, y, w, h = regions['marker']
rect(x, y, x + w, y + h, C['white'])
frame(x, y, x + w, y + h, 2, C['black'])
circle(x + w / 2, y + h / 2, 9, C['flag_red'])
circle(x + w / 2, y + h / 2, 9, (.45, .02, .01), glow)
x, y, w, h = regions['flag']
rect(x, y, x + w, y + h / 2, C['flag_gold'])
rect(x, y + h / 2, x + w, y + h, C['flag_red'])
x, y, w, h = regions['lens']
rect(x, y, x + w, y + h, (.62, .60, .55))
for r, color, light in ((21, (.50, .48, .43), (.10, .08, .05)), (17, (.70, .65, .52), (.30, .24, .15)),
                        (12, (.92, .84, .62), (.75, .62, .42)), (7, (1., .97, .86), (1., .93, .74))):
    circle(x + w / 2, y + h / 2, r, color)
    circle(x + w / 2, y + h / 2, r, light, glow)
x, y, w, h = regions['wheel']
cx, cy = x + w / 2, y + h / 2
rect(x, y, x + w, y + h, (.30, .28, .26))
circle(cx, cy, 20, (.13, .115, .10))
circle(cx, cy, 16, (.035, .03, .03))
for i in range(8):
    a = math.pi * i / 4
    for t in np.linspace(4, 16.5, 40):
        circle(cx + t * math.cos(a), cy + t * math.sin(a), 1.5, (.15, .13, .115))
circle(cx, cy, 5.5, (.19, .17, .15))
circle(cx, cy, 2.5, (.08, .07, .06))

COOL, WARM = (.62, .80, 1.), (1., .72, .34)      # cold white LED strings, warm fairy lights


def paint_christmas():
    """Decoration over the unchanged livery; bulbs glow through the emissive atlas."""
    # The thin tips of the garland's needles would only blur into a haze at this size.
    garland, sprig = cutout('christmas_garland', .45), cutout('christmas_sprig')

    # Motor car: a garland with fairy lights on the roof edge, continuous round the whole car.
    x, y, w, h = regions['eave']
    bottom = y + h
    paste(garland, x, y + .5, x + w, bottom - EAVE_MOTOR[0], 12, 1.25, .16)
    rng = np.random.default_rng(2172)
    for i in range(130):
        bulb(x + 1 + (i + rng.uniform(.2, .8)) * (w - 2) / 130, bottom - rng.uniform(6, 17), WARM, rng.uniform(.55, .8))
    # Trailer: a single warm string, as on the real 1419.
    string([(x + 1, bottom - 1.9), (x + w - 1, bottom - 1.9)], (1., .86, .62), 2.7, .2, .8)

    # Cold strings under the windows, below the red panels and up their ends.
    X, Z = mapper('motor_side', 2 * M_SALOON, M_SKIRT, M_BELT)
    frame_strings(X(0) + 2.5, X(5.8) - 2.5, Z(M_BELT) + 2.2, Z(M_BAND) + .5)
    lit_panels('motor_side', Z(M_BELT), Z(M_BAND), Z(M_SKIRT))
    X, Z = mapper('trailer_side', total, T_SKIRT, T_BELT)
    for s0, s1 in ((0, total / 2), (total / 2, total)):
        frame_strings(X(s0) + 2.5, X(s1) - 2.5, Z(T_BELT) + 2.2, Z(.86))
    lit_panels('trailer_side', Z(T_BELT), Z(.86), Z(.40))

    # Dash: garland under the windows, a curtain of fairy lights and a cold line above the bumper.
    X, Z = mapper('dash', DASH_LENGTH, .80, M_BELT)
    middle, x0, x1 = DASH_LENGTH / 2, X(0), X(DASH_LENGTH)
    light_up(x0, Z(1.60), x1, Z(.82), WARM, .42)
    drops = 26
    for i in range(drops):
        s = (i + .5) / drops * DASH_LENGTH
        # Strands of uneven length start below the number; the headlight covers the middle.
        z = 1.35 if abs(s - middle) < .40 else 1.53
        s += rng.uniform(-.02, .02)
        while z > (.86, .93, .87, .97)[i % 4]:
            size = rng.uniform(.6, .95)
            halo(X(s), Z(z), 5.5, WARM, .5 * size)
            bulb(X(s) + rng.uniform(-1, 1), Z(z), WARM, size)
            z -= rng.uniform(.05, .10)
    paste(garland, x0, Z(M_BELT), x1, Z(1.545), 8, 1.25, .16)
    for i in range(46):
        bulb(x0 + 1 + (i + rng.uniform(.2, .8)) * (x1 - x0 - 2) / 46, Z(rng.uniform(1.57, 1.67)), WARM, rng.uniform(.55, .8))
    rect(x0, Z(.838), x1, Z(.812), (.80, .90, 1.))
    rect(x0, Z(.838), x1, Z(.812), (.55, .74, 1.), glow)
    light_up(x0, Z(.95), x1, Z(.838), COOL, .35, upwards=True)
    x, y, w, h = regions['plate']      # sign of the sightseeing rides these cars run at Christmas
    rect(x + 36, y + 3, x + w - 3, y + h - 3, C['white'])
    text('VYHLÍDKOVÁ JÍZDA', x + 73, y + 9.5, 66, 6.5, C['black'])
    text('PRAHOU', x + 73, y + 20.5, 48, 9, C['black'])

    # Trailer ends: a framed panel with a sprig in each upper corner.
    X, Z = mapper('trailer_end', 2 * T_END_W, .46, T_BELT)
    lit_panels('trailer_end', Z(T_BELT), Z(.47), Z(.46))
    frame_strings(X(.055), X(2 * T_END_W - .055), Z(T_BELT) + 2.5, Z(.49))
    for s in (.40, 2 * T_END_W - .40):      # clear of the tail lamp
        paste(sprig, X(s) - 11, Z(T_BELT) + 1, X(s) + 11, Z(T_BELT) + 23, 1, 1.15, .16)


    # The lamp box on the roof carries the lit city crest instead of the line number.
    x, y, w, h = regions['route']
    rect(x, y, x + w, y + h, (.12, .10, .09))
    rect(x + 2.5, y + 2.5, x + w - 2.5, y + h - 2.5, (.97, .93, .86))
    circle(x + w / 2, y + h / 2, 17.5, (.66, .06, .05))
    circle(x + w / 2, y + h / 2, 15.5, (.90, .80, .66))
    decal('crest', x + w / 2, y + h / 2, 19, 25)
    x0, y0, x1, y1 = px_box('route')
    glow[y0:y1, x0:x1] = base[y0:y1, x0:x1] * np.array((.62, .56, .46))


def frame_strings(x0, x1, y0, y1):
    """A cold string round a panel: a dense line of bulbs with loose ones beside it, bright enough for mipmaps."""
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
    string(corners, COOL, 2.6, .3, 1.)
    string(corners, COOL, 4.3, 1.3, .7)


def lit_panels(name, top, lower, skirt):
    """Cold light of the strings on the red panels, from above and below, and on the cream band."""
    x, _, w, _ = regions[name]
    light_up(x, top, x + w, top + (lower - top) * .6, COOL, .75)
    light_up(x, lower - (lower - top) * .6, x + w, lower, COOL, .75, upwards=True)
    light_up(x, lower, x + w, skirt, COOL, .45)


if CHRISTMAS:
    paint_christmas()

for x, y, w, h in regions.values():      # repeat edges outwards so mipmaps never mix neighbours
    x0, y0, x1, y1 = (v * SS for v in (x, y, x + w, y + h))
    p = 3 * SS
    for canvas in (base, glow):
        canvas[y0 - p:y0, x0:x1] = canvas[y0, x0:x1]
        canvas[y1:y1 + p, x0:x1] = canvas[y1 - 1, x0:x1]
        canvas[y0 - p:y1 + p, x0 - p:x0] = canvas[y0 - p:y1 + p, x0:x0 + 1]
        canvas[y0 - p:y1 + p, x1:x1 + p] = canvas[y0 - p:y1 + p, x1 - 1:x1]


def save_atlas(canvas, name):
    small = canvas.reshape(SIZE, SS, SIZE, SS, 3).mean(axis=(1, 3))
    rgba = np.concatenate([np.flipud(small), np.ones((SIZE, SIZE, 1), np.float32)], axis=2)
    image = bpy.data.images.new(name, width=SIZE, height=SIZE, alpha=False)
    image.pixels.foreach_set(np.clip(rgba, 0, 1).ravel())
    path = textures / f'{name}.png'
    image.filepath_raw = str(path)
    image.file_format = 'PNG'
    image.save()
    bpy.data.images.remove(image)
    # Pack the file from disk so the packed bytes match the external PNG exactly.
    loaded = bpy.data.images.load(str(path))
    loaded.pack()
    loaded.filepath = f'//../Assets/MoreScrapItems/Textures/{name}.png'
    return loaded


atlas = save_atlas(base, f'{LOOK_ID}BaseColor')
emissive = save_atlas(glow, f'{LOOK_ID}Emissive')

# --------------------------------------------------------------------------------------------
# Geometry helpers. Faces are wound counter-clockwise seen from outside.
verts, faces, face_uvs = [], [], []
place = {'turn': 1, 'dx': 0.}      # half turn and offset of the car being built


def pixel(px, py):
    return px / SIZE, 1 - py / SIZE


def uv(name, u, v):
    """Region coordinates: u to the right, v upwards, both 0..1."""
    x, y, w, h = regions[name]
    return pixel(x + min(max(u, 0), 1) * w, y + (1 - min(max(v, 0), 1)) * h)


def planar(points, name, density=52):
    """Project a face onto its own plane at a constant texel density, shrinking it only if it would not fit."""
    n = sum(((points[i] - points[0]).cross(points[i + 1] - points[0]) for i in range(1, len(points) - 1)), Vector())
    n.normalize()
    across = Vector((0, 0, 1)).cross(n) if abs(n.z) < .8 else Vector((1, 0, 0))
    across.normalize()
    up = n.cross(across)
    s, t = [p.dot(across) for p in points], [p.dot(up) for p in points]
    w, h = max(s) - min(s), max(t) - min(t)
    ku, kv = (min(density / regions[name][i + 2], 1 / max(size, 1e-6)) for i, size in enumerate((w, h)))
    # A repeatable offset stops equal parts from showing the same patch of material.
    seed = math.sin(points[0].x * 12.99 + points[0].y * 78.2 + points[0].z * 37.7) * 4375.5
    ou, ov = (1 - w * ku) * (seed % 1), (1 - h * kv) * (seed * 7.3 % 1)
    return [uv(name, ou + (a - min(s)) * ku, ov + (b - min(t)) * kv) for a, b in zip(s, t)]


def face(points, skin):
    """skin is a region name or a list of UVs."""
    points = [Vector(p) for p in points]
    uvs = planar(points, skin) if isinstance(skin, str) else skin
    start, k = len(verts), place['turn']
    verts.extend((k * p.x + place['dx'], k * p.y, p.z) for p in points)
    faces.append(range(start, start + len(points)))
    face_uvs.append(uvs)


def solid(outline, lo, hi, origin, U, V, skin, caps=(True, True), cap_uv=None):
    """Extrude a counter-clockwise outline in the (U, V) plane along U x V."""
    origin, U, V = Vector(origin), Vector(U).normalized(), Vector(V).normalized()
    W = U.cross(V)
    a = [origin + U * u + V * v + W * lo for u, v in outline]
    b = [origin + U * u + V * v + W * hi for u, v in outline]
    for i in range(len(a)):
        j = (i + 1) % len(a)
        face([a[i], a[j], b[j], b[i]], skin)
    if caps[0]:
        face(a[::-1], skin)
    if caps[1]:
        face(b, cap_uv or skin)


def box(x0, x1, y0, y1, z0, z1, skin, skip='', faces_uv=None):
    """Axis-aligned box; skip omits hidden faces ('x-', 'x+', 'y-', 'y+', 'z-', 'z+')."""
    p = [Vector((x, y, z)) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    for key, ids in {'x-': (2, 0, 4, 6), 'x+': (1, 3, 7, 5), 'y-': (0, 1, 5, 4), 'y+': (3, 2, 6, 7),
                     'z-': (2, 3, 1, 0), 'z+': (4, 5, 7, 6)}.items():
        if key not in skip.split():
            face([p[i] for i in ids], (faces_uv or {}).get(key, skin))


FULL = ((0, 0), (1, 0), (1, 1), (0, 1))


def full(name):
    return [uv(name, u, v) for u, v in FULL]


def tube(points, r, skin, sides=4, caps=False):
    """Mitred tube along a polyline."""
    points = [Vector(p) for p in points]
    rings, U = [], None
    for i, p in enumerate(points):
        a = (p - points[i - 1]).normalized() if i else (points[1] - p).normalized()
        b = (points[i + 1] - p).normalized() if i + 1 < len(points) else a
        t = (a + b).normalized()
        if U is None:
            U = t.cross(Vector((0, 0, 1)) if abs(t.z) < .9 else Vector((1, 0, 0))).normalized()
        U = (U - t * U.dot(t)).normalized()
        V, k = t.cross(U), 1 / max(t.dot(a), .5)
        rings.append([p + (U * math.cos(q) + V * math.sin(q)) * r * k
                      for q in (2 * math.pi * (j + .5) / sides for j in range(sides))])
    for a, b in zip(rings, rings[1:]):
        for i in range(sides):
            j = (i + 1) % sides
            face([a[i], a[j], b[j], b[i]], skin)
    if caps:
        face(rings[0][::-1], skin)
        face(rings[-1], skin)


def lathe(origin, axis, profile, sides, skins, disc=None, back=False):
    """Turn a profile of (radius, height) about axis; disc maps a region onto the closing face."""
    W = Vector(axis).normalized()
    U = (Vector((0, 0, 1)).cross(W) if abs(W.z) < .9 else Vector((1, 0, 0))).normalized()
    V, origin = W.cross(U), Vector(origin)
    angles = [2 * math.pi * (i + .5) / sides for i in range(sides)]
    rings = [[origin + (U * math.cos(a) + V * math.sin(a)) * r + W * h for a in angles] for r, h in profile]
    for k, (a, b) in enumerate(zip(rings, rings[1:])):
        skin = skins if isinstance(skins, str) else skins[k]
        for i in range(sides):
            j = (i + 1) % sides
            if skin == 'chrome':      # metal gradient follows the vertical, not each facet
                heights = [.5 + .5 * math.sin(angles[q]) for q in (i, j, j, i)]
                face([a[i], a[j], b[j], b[i]], [uv(skin, .5, h) for h in heights])
            else:
                face([a[i], a[j], b[j], b[i]], skin)
    last = skins if isinstance(skins, str) else skins[-1]
    face(rings[-1], [uv(disc, .5 + .5 * math.cos(a), .5 + .5 * math.sin(a)) for a in angles] if disc else last)
    if back:
        face(rings[0][::-1], last)


class Wall:
    """Vertical wall over a plan segment; s runs left to right seen from outside, d inwards."""

    def __init__(self, a, b):
        self.a, self.length = Vector((*a, 0)), math.dist(a, b)
        self.t = (Vector((*b, 0)) - self.a).normalized()
        self.n = Vector((self.t.y, -self.t.x, 0))

    def at(self, s, z, d=0.):
        return self.a + self.t * s - self.n * d + Vector((0, 0, z))

    def quad(self, s0, s1, z0, z1, skin, d=0., inside=False, d1=None):
        d1 = d if d1 is None else d1
        points = [self.at(s0, z0, d), self.at(s1, z0, d), self.at(s1, z1, d1), self.at(s0, z1, d1)]
        face(points[::-1] if inside else points, skin)

    def ring(self, outer, inner, d0, d1, skin, uvf=None, inside=False):
        """Four quads between two rectangles (s0, s1, z0, z1) at depths d0 and d1."""
        def corners(r, d):
            return [((s, z), self.at(s, z, d)) for s, z in ((r[0], r[2]), (r[1], r[2]), (r[1], r[3]), (r[0], r[3]))]
        a, b = corners(outer, d0), corners(inner, d1)
        for i in range(4):
            j = (i + 1) % 4
            quad = [a[i], a[j], b[j], b[i]]
            if inside:
                quad.reverse()
            face([p for _, p in quad], [uvf(*c) for c, _ in quad] if uvf else skin)

    def window(self, outer, hole, skin='cream', uvf=None, sash=0., inner='lit_cream', depth=.07, d=0.):
        """Pierced bay with real reveals, an optional wooden sash and an inner face."""
        self.ring(outer, hole, d, d, skin, uvf)
        back = d
        if sash:
            glass = (hole[0] + sash, hole[1] - sash, hole[2] + sash, hole[3] - sash)
            self.ring(hole, glass, back, back, 'wood')
            hole, skin = glass, 'wood'
        self.ring(hole, hole, back, d + depth, skin)
        self.ring(outer, hole, d + depth, d + depth, inner, inside=True)

    def rail(self, z0, z1, out, skin, s0=0., s1=None, ends=False):
        """Projecting moulding."""
        s1 = self.length if s1 is None else s1
        self.quad(s0, s1, z0, z1, skin, -out)
        face([self.at(s0, z1, -out), self.at(s1, z1, -out), self.at(s1, z1, 0), self.at(s0, z1, 0)], skin)
        face([self.at(s0, z0, 0), self.at(s1, z0, 0), self.at(s1, z0, -out), self.at(s0, z0, -out)], skin)
        if ends:
            face([self.at(s0, z0, 0), self.at(s0, z0, -out), self.at(s0, z1, -out), self.at(s0, z1, 0)], skin)
            face([self.at(s1, z0, -out), self.at(s1, z0, 0), self.at(s1, z1, 0), self.at(s1, z1, -out)], skin)


def strip(points, z0, z1, skin=None, uv_name=None, points1=None):
    """Smooth vertical band along a plan polyline, unrolled across a region when uv_name is given."""
    top, total, s = points1 or points, path_length(points), 0.
    for i in range(len(points) - 1):
        step = math.dist(points[i], points[i + 1])
        uvs = [uv(uv_name, a / total, b) for a, b in ((s, 0), (s + step, 0), (s + step, 1), (s, 1))] if uv_name else skin
        face([(*points[i], z0), (*points[i + 1], z0), (*top[i + 1], z1), (*top[i], z1)], uvs)
        s += step


def offset(points, d):
    """Offset an open polyline outwards (to its right)."""
    out = []
    for i, p in enumerate(points):
        a, b = Vector(points[max(i - 1, 0)]), Vector(points[min(i + 1, len(points) - 1)])
        t = (b - a).normalized()
        out.append((p[0] + t.y * d, p[1] - t.x * d))
    return out


def half_turn(points):
    return [(-x, -y) for x, y in points]


def both_halves(build):
    for k in (1, -1):
        place['turn'] = k
        build(k > 0)
    place['turn'] = 1


def flat(points, z, skin, down=False):
    ring = [(*p, z) for p in points]
    face(ring[::-1] if down else ring, skin)


def edge_uvs(eave):
    """Horizontal position on the eave strip at both ends of every edge; the strip repeats after a half turn."""
    lengths = [math.dist(eave[i], eave[(i + 1) % len(eave)]) for i in range(len(eave))]
    half, at, spans = sum(lengths) / 2, 0., []
    for length in lengths:
        start = at / half % 1
        start = 0 if start > 1 - 1e-6 else start
        spans.append((start, start + length / half))
        at += length
    return spans


def eave_uvs(span, low, high):
    h = regions['eave'][3]
    return [uv('eave', u, row / h) for u, row in ((span[0], low), (span[1], low), (span[1], high), (span[0], high))]


def roof(eave, spine, z0, height, rings, edge=()):
    """Cambered shell with hipped, rounded ends: each eave point moves in towards the spine as it rises.

    edge lists the rows of the eave strip that the lowest courses use instead of the plain roof."""
    ends = max(p[0] for p in eave)

    def point(p, t, f):
        x = p[0] if abs(p[0]) <= spine else math.copysign(spine + (abs(p[0]) - spine) * (1 - t), p[0])
        return Vector((x, p[1] * (1 - t), z0 + height * f))

    n, spans = len(eave), edge_uvs(eave)
    for course, ((t0, f0), (t1, f1)) in enumerate(zip(rings, rings[1:])):
        for i in range(n):
            p, q = eave[i], eave[(i + 1) % n]
            quad = [point(p, t0, f0), point(q, t0, f0), point(q, t1, f1), point(p, t1, f1)]
            uvs = [uv('roof', .5 + v.x / (2 * ends), t) for v, t in zip(quad, (t0, t0, t1, t1))]
            if course + 1 < len(edge):
                uvs = eave_uvs(spans[i], edge[course], edge[course + 1])
            if t1 >= 1:
                if (quad[2] - quad[3]).length < 1e-6:
                    quad, uvs = quad[:3], uvs[:3]
            face(quad, uvs)


ARCH = [(0, 0), (.05, .26), (.20, .60), (.52, .91), (1, 1)]


def door_leaf(wall, s0, s1, z0, z1, win0, win1, d, flip):
    """Folding door leaf with its window; the painted leaf is mirrored for the second of a pair."""
    def uvf(s, z):
        u = (s - s0) / (s1 - s0)
        return uv('door', 1 - u if flip else u, (z - z0) / (z1 - z0))
    wall.window((s0, s1, z0, z1), (s0 + .11, s1 - .11, win0, win1), uvf=uvf, inner='lit_wood', depth=.05, d=d)


def handrail(wall, s, z0, z1):
    tube([wall.at(s, z0, -.035), wall.at(s, z1, -.035)], .02, 'chrome', 3)


# --------------------------------------------------------------------------------------------
# Motor car 2172.

def motor_half(front):
    # Saloon side with a gentle tuck-under below the lettering.
    side = Wall((-M_SALOON, -M_HALF_W), (M_SALOON, -M_HALF_W))
    length, levels = side.length, ((M_SKIRT, .085), (M_BAND - .10, .02), (M_BELT, 0))
    for (z0, d0), (z1, d1) in zip(levels, levels[1:]):
        v0, v1 = ((z - M_SKIRT) / (M_BELT - M_SKIRT) for z in (z0, z1))
        side.quad(0, length, z0, z1, [uv('motor_side', u, v) for u, v in ((0, v0), (1, v0), (1, v1), (0, v1))], d0, d1=d1)
    face([side.at(0, M_SKIRT, .12), side.at(length, M_SKIRT, .12), side.at(length, M_SKIRT, .085),
          side.at(0, M_SKIRT, .085)], 'iron')
    side.rail(M_BELT, M_RAIL, .025, 'cream', ends=True)
    pitch = length / 5
    for i in range(5):
        side.window((i * pitch, (i + 1) * pitch, M_RAIL, M_EAVE),
                    (i * pitch + .08, (i + 1) * pitch - .08, M_WIN0, M_WIN1))
    side.quad(0, length, M_FLOOR, M_RAIL, 'lit_slats', .115, inside=True, d1=.07)
    # Longitudinal bench and lamps.
    box(-2.82, 2.82, -.99, -.55, 1.26, 1.32, 'lit_slats', 'y- z-')
    box(-2.82, 2.82, -.60, -.56, M_FLOOR, 1.26, 'lit_wood', 'y- z- z+')
    for x in (.75, 2.05):
        flat([(x - .12, -.09), (x + .12, -.09), (x + .12, .09), (x - .12, .09)], 2.635, 'lamp', down=True)
    # Bulkhead between saloon and platform, with a central doorway.
    for y0, y1 in ((-1.0, -.42), (.42, 1.0)):
        box(M_SALOON - .05, M_SALOON, y0, y1, M_FLOOR, 1.78, 'lit_wood', 'z-')
        # Corner posts hide the joints between the walls.
        lo, hi = (-1.0, -.90) if y0 < 0 else (.90, 1.0)
        for x in (M_SALOON - .06, M_DOOR - .05):
            box(x, x + .11, lo, hi, M_FLOOR, 2.65, 'lit_wood', 'z- z+')
    for y in (-.42, .42):
        box(M_SALOON - .05, M_SALOON, y - .03, y + .03, 1.78, 2.65, 'lit_wood', 'z- z+')

    for a, b in (((M_SALOON, -M_HALF_W), M_GLASS[0]), (M_GLASS[-1], (M_SALOON, M_HALF_W))):
        wall = Wall(a, b)
        w, d = wall.length, .055
        for k in range(2):
            door_leaf(wall, .02 + k * (w - .04) / 2, .02 + (k + 1) * (w - .04) / 2, .80, 2.60, 1.80, 2.50, d, k == 1)
        face([wall.at(0, .80, .17), wall.at(w, .80, .17), wall.at(w, .80, 0), wall.at(0, .80, 0)], 'dark')
        wall.quad(0, w, 2.60, M_EAVE, 'cream')
        face([wall.at(0, 2.60, 0), wall.at(0, 2.60, d), wall.at(w, 2.60, d), wall.at(w, 2.60, 0)], 'cream')
        wall.quad(0, w, 2.60, M_EAVE, 'lit_wood', d + .05, inside=True)
        for s, flip in ((0, False), (w, True)):
            jamb = [wall.at(s, .80, 0), wall.at(s, .80, d), wall.at(s, 2.60, d), wall.at(s, 2.60, 0)]
            face(jamb[::-1] if flip else jamb, 'cream')
            if flip == (a[1] > 0):      # saloon side of the door post, exposed by the tuck-under
                k = .003 if flip else -.003
                back = [wall.at(s + k, .80, 0), wall.at(s + k, M_BELT, 0), wall.at(s + k, .80, .09)]
                face(back[::-1] if flip else back, 'cream')
            box_s = (s, s + .02) if not flip else (s - .02, s)
            wall.quad(*box_s, .80, 2.60, 'cream', d)
            wall.quad(*box_s, .80, 2.60, 'lit_wood', d + .05, inside=True)
        for s in (-.05, w + .05):
            handrail(wall, s, 1.12, 2.12)
        # Step: slatted riser, wooden tread and bracket plates.
        sy = -1 if a[1] < 0 else 1
        lo, hi = sorted((sy * .90, sy * 1.17))
        box(2.98, 3.98, lo, hi, .385, .43, 'wood')
        lo, hi = sorted((sy * .80, sy * .93))
        box(2.92, 4.04, lo, hi, .40, .80, 'dark', 'z+',
            {'y-' if sy < 0 else 'y+': full('riser')})

    # Glazed end: five oak-framed windows between ivory posts.
    for i, (a, b) in enumerate(zip(M_GLASS, M_GLASS[1:])):
        wall = Wall(a, b)
        w, post = wall.length, .055 if i != 2 else .045
        wall.window((0, w, M_RAIL, M_EAVE), (post, w - post, M_RAIL + .035, M_WIN1 + .015),
                    sash=.055 if i != 2 else .065, inner='lit_wood')
        wall.quad(0, w, M_FLOOR, M_RAIL, 'lit_wood', .07, inside=True)
    # Smooth dash, ivory ledge and the black buffer band wrapping round it.
    tucked = [M_DASH[0], *offset(M_DASH, -.03)[1:-1], M_DASH[-1]]
    strip(tucked, .80, M_BELT, uv_name='dash', points1=M_DASH)
    ledge = offset(M_DASH, .03)
    strip(M_DASH, M_BELT, M_RAIL, 'cream', points1=ledge)
    face([(*p, M_RAIL) for p in ledge] + [(*p, M_RAIL) for p in reversed(M_GLASS)], 'cream')
    buffer = offset([(3.98, -1.03), *M_DASH[1:-1], (3.98, 1.03)], .055)
    strip(buffer, .70, .825, 'iron')
    face([(*p, .825) for p in buffer] + [(3.98, .9, .825), (3.98, -.9, .825)], 'iron')
    face([(*p, .70) for p in reversed(buffer)], 'iron')
    for sy in (-1, 1):
        p = [(3.98, sy * 1.085, .70), (3.98, sy * .9, .70), (3.98, sy * .9, .825), (3.98, sy * 1.085, .825)]
        face(p if sy > 0 else p[::-1], 'iron')

    # Headlight, marker lamp, destination plate.
    lathe((4.90, 0, 1.13), (1, 0, 0), [(.25, 0), (.25, .14), (.18, .215), (.155, .18)], 12,
          ['chrome', 'chrome', 'chrome'], 'lens' if front else 'lens_off')
    box(4.76, 4.90, -.80, -.66, 1.42, 1.57, 'red', 'x-')
    if front:
        box(4.99, 5.015, -.43, .43, 1.655, 1.885, 'white', faces_uv={'x+': full('plate')})

    # Coupler and lifeguard.
    tube([(4.45, 0, .56), (5.20, 0, .56)], .045, 'iron', 3)
    box(5.18, 5.41, -.11, .11, .49, .63, 'iron')
    for y in (-.66, .66):
        solid([(4.62, .70), (4.72, .12), (4.845, .12), (4.845, .70)], y - .03, y + .03, (0, 0, 0), (1, 0, 0), (0, 0, 1), 'iron')
    box(4.80, 4.86, -.94, .94, .215, .295, 'iron')
    box(4.84, 4.90, -.98, .98, .085, .165, 'iron')


    # Two-axle truck, simplified as on a toy: one block with painted mechanics, real wheels, guard board.
    for x0, x1 in ((-2.35, 0), (0, 2.35)):
        ends = (1, 0) if x0 < 0 else (0, 1)
        face([(x0, -.78, .26), (x1, -.78, .26), (x1, -.78, .62), (x0, -.78, .62)],
             [uv('truck', u, v) for u, v in ((ends[0], 0), (ends[1], 0), (ends[1], 1), (ends[0], 1))])
    face([(-2.35, 0, .26), (2.35, 0, .26), (2.35, -.78, .26), (-2.35, -.78, .26)], 'dark')
    face([(2.35, -.78, .26), (2.35, .78, .26), (2.35, .78, .62), (2.35, -.78, .62)], 'dark')
    for x in (-1.55, 1.55):
        lathe((x, -.79, .43), (0, -1, 0), [(.44, 0), (.44, .12)], 10, 'iron', 'wheel', back=True)
    solid([(-2.95, .32), (-2.55, .13), (2.55, .13), (2.95, .32)], .99, 1.03, (0, 0, 0), (1, 0, 0), (0, 0, 1), 'iron')
    box(-M_SALOON, M_SALOON, -.95, 0, .62, M_SKIRT, 'iron', 'y+ z+ x- x+')
    face([(M_SALOON, -.95, .62), (M_SALOON, .95, .62), (M_SALOON, .95, M_SKIRT), (M_SALOON, -.95, M_SKIRT)], 'iron')

    # Roof fittings: route box on the right-hand corner; the drum and flags lead only at the front.
    zr = M_ROOF + .09
    box(4.32, 4.70, -.90, -.52, zr, zr + .40, 'dark', faces_uv={'x+': full('route'), 'y-': full('route')})
    if front:
        lathe((3.82, .02, 3.09), (0, 1, 0), [(.18, 0), (.18, .46)], 8, 'white', back=True)
        for y, lean in ((-.14, -.10), (.14, .12)):
            foot, top = Vector((4.88, y * .3, 2.80)), Vector((4.80, y + lean * .6, 3.62))
            tube([foot, foot + Vector((0, y * .5, .12)), top], .016, 'chrome', 3)
            # Cloth hangs from the pole in a soft fold; both sides are modelled.
            U = Vector((-.60, .80 if y > 0 else -.80, 0)).normalized()
            fold = Vector((.035, 0, 0))
            cloth = [top - Vector((0, 0, .02)), top - Vector((0, 0, .40)),
                     top + U * .14 - Vector((0, 0, .09)) + fold, top + U * .13 - Vector((0, 0, .47)) + fold,
                     top + U * .27 - Vector((0, 0, .12)), top + U * .25 - Vector((0, 0, .49))]
            at = [uv('flag', u, v) for u, v in ((0, 1), (0, 0), (.5, 1), (.5, 0), (1, 1), (1, 0))]
            for ids in ((0, 1, 3, 2), (2, 3, 5, 4)):
                face([cloth[i] for i in ids], [at[i] for i in ids])
                n = (cloth[ids[1]] - cloth[ids[0]]).cross(cloth[ids[2]] - cloth[ids[0]]).normalized()
                face([cloth[i] - n * .003 for i in reversed(ids)], [at[i] for i in reversed(ids)])

    # Clerestory: glazed walls, raked ends and a slightly arched cap that oversails them.
    cx, cy, z0, z1 = 2.92, .57, 2.88, 3.14
    face([(-cx, -cy, z0), (cx, -cy, z0), (cx, -cy, z1), (-cx, -cy, z1)], full('clerestory'))
    face([(cx + .22, -cy, z0), (cx + .22, cy, z0), (cx, cy, z1), (cx, -cy, z1)], 'cream')
    for sy in (-1, 1):
        wing = [(cx, sy * cy, z0), (cx + .22, sy * cy, z0), (cx, sy * cy, z1)]
        face(wing if sy < 0 else wing[::-1], 'cream')
    cap = [(-.74, 3.13), (-.74, 3.17), (-.42, 3.245), (0, 3.275)]
    x1 = cx + .13
    for (y0, za), (y1, zb) in zip(cap, cap[1:]):
        face([(-x1, y0, za), (x1, y0, za), (x1, y1, zb), (-x1, y1, zb)],
             [uv('roof', u, v) for u, v in ((.1, .35 + abs(y0 + .74)), (.9, .35 + abs(y0 + .74)),
                                            (.9, .35 + abs(y1 + .74)), (.1, .35 + abs(y1 + .74)))])
    face([(x1, -y, z) for y, z in cap] + [(x1, y, z) for y, z in reversed(cap[:-1])], 'cream')
    face([(-x1, 0, 3.13), (x1, 0, 3.13), (x1, -.74, 3.13), (-x1, -.74, 3.13)], 'cream')


def pantograph(z):
    """Diamond collector: thick lower arms, light braced upper frames, one twin-strip head with horns."""
    knee, top, wide = (.92, z + .66), z + 1.30, .42
    box(-.50, .50, -.36, .36, z - .06, z + .08, 'orange', 'z-')
    for sx in (-1, 1):
        tube([(sx * .10, -.35, z + .14), (sx * .10, .35, z + .14)], .045, 'orange', caps=True)
        for y in (-.17, .17):
            tube([(sx * .10, y, z + .14), (sx * knee[0], y, knee[1])], .054, 'orange')
            tube([(sx * knee[0], y * 2.4, knee[1]), (sx * .10, y * 2.0, top - .06)], .024, 'orange', 3)
        tube([(sx * knee[0], -wide - .04, knee[1]), (sx * knee[0], wide + .04, knee[1])], .04, 'orange', caps=True)
        tube([(sx * knee[0], 0, knee[1]), (sx * .10, -.33, top - .08)], .017, 'orange', 3)
        tube([(sx * knee[0], 0, knee[1]), (sx * .10, .33, top - .08)], .017, 'orange', 3)
        tube([(sx * .11, -.86, top - .16), (sx * .11, -.62, top), (sx * .11, .62, top), (sx * .11, .86, top - .16)], .024, 'dark', 3)
    for y in (-.36, .36):
        tube([(-.14, y, top - .05), (.14, y, top - .05)], .022, 'orange', 3)


def motor():
    both_halves(motor_half)
    body = [(-M_SALOON, -M_HALF_W), (M_SALOON, -M_HALF_W), *M_GLASS, (M_SALOON, M_HALF_W), (-M_SALOON, M_HALF_W),
            *half_turn(M_GLASS)]
    flat(body, M_EAVE - .01, 'lit_cream', down=True)
    flat([(x * .985, y * .88) for x, y in body], M_FLOOR, 'lit_floor')
    flat([(x * .985, y * .88) for x, y in body], .80, 'dark', down=True)
    end = offset(M_DASH, .02)
    spine, wide = 2.95, M_HALF_W + .05
    eave = [(-spine, -wide), (spine, -wide), *end, (spine, wide), (-spine, wide), *half_turn(end)]
    for i, span in enumerate(edge_uvs(eave)):
        a, b = eave[i], eave[(i + 1) % len(eave)]
        face([(*a, M_EAVE), (*b, M_EAVE), (*b, M_ROOF), (*a, M_ROOF)], eave_uvs(span, *EAVE_MOTOR[:2]))
    flat(eave, M_EAVE, 'cream', down=True)
    roof(eave, spine, M_ROOF, .26, ARCH, EAVE_MOTOR[1:])
    pantograph(3.30)


# --------------------------------------------------------------------------------------------
# Krasin trailer 1419.

def trailer_half(front):
    total = 2 * (T_SIDE + T_BAY)

    def lower(wall, outline, s_offset):
        face([wall.at(s, z) for s, z in outline],
             [uv('trailer_side', (s + s_offset) / total, (z - T_SKIRT) / (T_BELT - T_SKIRT)) for s, z in outline])
        # The material is single-sided, so the skirt needs its own dark inner face.
        face([wall.at(s, min(z, .60), .003) for s, z in reversed(outline)], 'dark')

    rear_taper = Wall((-T_HALF, -T_END_W), (-T_TAPER, -M_HALF_W))
    side = Wall((-T_TAPER, -M_HALF_W), (T_TAPER, -M_HALF_W))
    front_taper = Wall((T_TAPER, -M_HALF_W), (T_HALF, -T_END_W))
    lower(rear_taper, [(0, .46), (T_SIDE, .445), (T_SIDE, T_BELT), (0, T_BELT)], 0)
    lower(front_taper, [(0, .445), (T_SIDE, .46), (T_SIDE, T_BELT), (0, T_BELT)], total - T_SIDE)
    # The skirt drops to the low entrance and arches over the small wheels.
    skirt = [(0, .20), (.24, .20), (.42, .50), (.52, .56), (1.05, .56), (1.20, .43), (T_BAY, .445)]
    mid = T_TAPER + T_DOOR
    lower(side, [(mid + s, z) for s, z in skirt] + [(mid + T_BAY, T_BELT), (mid, T_BELT)], T_SIDE + T_BAY - mid)
    lower(side, [(T_BAY - s, z) for s, z in reversed(skirt)] + [(T_BAY, T_BELT), (0, T_BELT)], T_SIDE)

    for wall in (rear_taper, front_taper):
        wall.window((0, T_SIDE, T_RAIL, T_EAVE), (.12, T_SIDE - .12, T_WIN0, T_WIN1))
        wall.rail(T_BELT, T_RAIL, .018, 'iron')
        wall.quad(0, T_SIDE, .60, T_RAIL, 'lit_slats', .07, inside=True)
    for start in (0, mid):
        for i in range(2):
            s0 = start + i * T_BAY / 2
            side.window((s0, s0 + T_BAY / 2, T_RAIL, T_EAVE), (s0 + .10, s0 + T_BAY / 2 - .10, T_WIN0, T_WIN1))
        side.rail(T_BELT, T_RAIL, .018, 'iron', start, start + T_BAY, ends=True)
        side.quad(start, start + T_BAY, .60, T_RAIL, 'lit_slats', .07, inside=True)
    for x0, x1 in ((-3.8, -1.15), (1.15, 3.8)):
        box(x0, x1, -.99, -.55, 1.02, 1.08, 'lit_slats', 'y- z-')
        box(x0, x1, -.60, -.56, .60, 1.02, 'lit_wood', 'y- z- z+')

    # Two double folding doors side by side, sunk between a header and the low step.
    d, left, leaf = .05, T_BAY, (2 * T_DOOR - .10) / 4
    for k in range(4):
        s0 = left + .02 + k * leaf + (.06 if k > 1 else 0)
        door_leaf(side, s0, s0 + leaf, .41, 2.40, 1.60, 2.32, d, k % 2 == 1)
    side.quad(left + 2 * leaf + .02, left + 2 * leaf + .08, .41, 2.40, 'cream', d)
    side.quad(left + 2 * leaf + .02, left + 2 * leaf + .08, .41, 2.40, 'lit_wood', d + .05, inside=True)
    side.quad(left, left + 2 * T_DOOR, 2.40, T_EAVE, 'cream')
    side.quad(left, left + 2 * T_DOOR, 2.40, T_EAVE, 'lit_cream', d + .05, inside=True)
    face([side.at(left, 2.40, 0), side.at(left, 2.40, d), side.at(left + 2 * T_DOOR, 2.40, d),
          side.at(left + 2 * T_DOOR, 2.40, 0)], 'cream')
    for s, flip in ((left, False), (left + 2 * T_DOOR, True)):
        jamb = [side.at(s, .41, 0), side.at(s, .41, d), side.at(s, 2.40, d), side.at(s, 2.40, 0)]
        face(jamb[::-1] if flip else jamb, 'cream')
        edge = (s, s + .02) if not flip else (s - .02, s)
        side.quad(*edge, .41, 2.40, 'cream', d)
        side.quad(*edge, .41, 2.40, 'lit_wood', d + .05, inside=True)
    side.quad(left, left + 2 * T_DOOR, .20, .41, 'iron')
    side.quad(left, left + 2 * T_DOOR, .20, .41, 'dark', .003, inside=True)
    side.quad(left, left + 2 * T_DOOR, .41, .60, 'dark', d + .07, inside=True)
    face([side.at(left, .41, d + .07), side.at(left + 2 * T_DOOR, .41, d + .07), side.at(left + 2 * T_DOOR, .41, 0),
          side.at(left, .41, 0)], 'dark')
    face([side.at(left, .41, 0), side.at(left + 2 * T_DOOR, .41, 0), side.at(left + 2 * T_DOOR, .41, d),
          side.at(left, .41, d)], 'iron')
    for s in (left - .05, left + T_DOOR, left + 2 * T_DOOR + .05):
        handrail(side, s, .95, 1.95)

    # Flat end with one wide window.
    end = Wall((T_HALF, -T_END_W), (T_HALF, T_END_W))
    w = end.length
    end.quad(0, w, .46, T_BELT, full('trailer_end'))
    end.quad(0, w, .46, .60, 'dark', .003, inside=True)
    end.rail(T_BELT, T_RAIL, .018, 'iron')
    end.window((0, w, T_RAIL, T_EAVE), (.15, w - .15, T_WIN0, T_WIN1))
    end.quad(0, w, .60, T_RAIL, 'lit_wood', .07, inside=True)
    tube([end.at(.13, 1.95, .03), end.at(w - .13, 1.95, .03)], .02, 'cream', 3)
    box(T_HALF, T_HALF + .09, -.67, -.54, 1.26, 1.40, 'red', 'x-')
    tube([(T_HALF - .10, 0, .48), (T_HALF + .44, 0, .55)], .045, 'iron', 3)
    box(T_HALF + .37, T_HALF + .60, -.09, .09, .47, .61, 'iron')

    # Running gear glimpsed below the skirt.
    for x in (-1.825, 1.825):
        lathe((x, -.66, .29), (0, -1, 0), [(.30, 0), (.30, .22)], 10, 'iron', 'wheel', back=True)
        k = 1 if x > 0 else -1
        lo, hi = sorted((x - k * .36, x + k * 1.05))
        box(lo, hi, -.99, -.94, .07, .18, 'iron')
    box(-4.1, 4.1, -.62, 0, .30, .58, 'dark', 'z+ y+')
    box(4.80, T_HALF - .02, -.12, .12, .37, .58, 'iron', 'z+')
    # Marker box and roof ventilators.
    if front:
        box(4.72, 5.08, -.64, -.28, 2.66, 3.02, 'dark')
    else:       # red disc: end of the train
        box(4.72, 5.08, -.64, -.28, 2.66, 3.02, 'white', faces_uv={'x+': full('marker'), 'y-': full('marker')})
    for x in (2.30, 3.20, 4.02):
        lathe((x, 0, 2.87), (0, 0, 1), [(.10, 0), (.16, .18)], 6, 'white')
    for x in (1.6, 3.2):
        flat([(x - .12, -.09), (x + .12, -.09), (x + .12, .09), (x - .12, .09)], T_EAVE - .025, 'lamp', down=True)


def trailer():
    both_halves(trailer_half)
    half = [(-T_HALF, -T_END_W), (-T_TAPER, -M_HALF_W), (T_TAPER, -M_HALF_W), (T_HALF, -T_END_W)]
    body = half + half_turn(half)
    flat(body, T_EAVE - .01, 'lit_cream', down=True)
    inner = [(x * .985, y * .93) for x, y in body]
    flat(inner, .60, 'lit_floor')
    # The underside meets the skirt but steps in behind the sunken doors.
    notch = [(-T_DOOR, -1.06), (-T_DOOR, -1.013), (T_DOOR, -1.013), (T_DOOR, -1.06)]
    under = [(x * .998, y * .998) for x, y in half]
    under[2:2] = notch
    flat(under + half_turn(under), .58, 'dark', down=True)
    spine = 3.75
    line = [(-spine, -M_HALF_W - .05), (0, -M_HALF_W - .05), (spine, -M_HALF_W - .05), (T_TAPER + .02, -M_HALF_W - .045),
            (T_HALF + .02, -T_END_W - .05), (T_HALF + .06, -T_END_W + .02), (T_HALF + .07, 0),
            (T_HALF + .06, T_END_W - .02), (T_HALF + .02, T_END_W + .05), (T_TAPER + .02, M_HALF_W + .045)]
    eave = line[:1] + line[2:] + half_turn(line[:1] + line[2:])
    for i, span in enumerate(edge_uvs(eave)):
        a, b = eave[i], eave[(i + 1) % len(eave)]
        face([(*a, T_EAVE), (*b, T_EAVE), (*b, T_ROOF), (*a, T_ROOF)], eave_uvs(span, *EAVE_TRAILER))
    flat(eave, T_EAVE, 'cream', down=True)
    roof(eave, spine, T_ROOF, .38, ARCH)


motor()
place['dx'] = -(5.41 + T_HALF + .60 - .14)      # coupler heads overlap where they lock
first = len(verts)
trailer()
# Both cars stand on the same rail although their wheels are different polygons.
drop = min(v[2] for v in verts[:first]) - min(v[2] for v in verts[first:])
verts[first:] = [(x, y, z + drop) for x, y, z in verts[first:]]

# --------------------------------------------------------------------------------------------
co = np.array(verts, np.float32)
low, high = co.min(axis=0), co.max(axis=0)
scale = LENGTH / (high[0] - low[0])
shift = np.array([(low[0] + high[0]) / 2, 0, low[2]])      # centred, wheels on z = 0 like Ringhoffer240


def car_mesh(name, keep):
    """One rigid mesh per car, both in the coordinates of the whole set so they line up when straight."""
    chosen = [(f, uvs) for f, uvs in zip(faces, face_uvs) if keep(f[0])]
    start = chosen[0][0][0]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts[start:chosen[-1][0][-1] + 1], [], [[i - start for i in f] for f, _ in chosen])
    layer = mesh.uv_layers.new(name='UVMap')
    layer.data.foreach_set('uv', [c for _, uvs in chosen for pair in uvs for c in pair])
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0005)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bm.to_mesh(mesh)
    bm.free()
    mesh.validate()
    points = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get('co', points)
    mesh.vertices.foreach_set('co', ((points.reshape(-1, 3) - shift) * scale).ravel())
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=math.radians(33))
    mesh.update()
    return mesh


# The plugin swings the trailer around the coupler, so each car is its own object.
meshes = [car_mesh(ID, lambda i: i < first), car_mesh(f'{ID}Trailer', lambda i: i >= first)]

mat = bpy.data.materials.new(f'{ID}Atlas')
mat.use_nodes = True
mat.use_backface_culling = True
nodes, links = mat.node_tree.nodes, mat.node_tree.links
bsdf = nodes.get('Principled BSDF')
for image, socket, y in ((atlas, 'Base Color', 200), (emissive, 'Emission Color', -300)):
    node = nodes.new('ShaderNodeTexImage')
    node.image = image
    node.location = (-300, y)
    links.new(node.outputs['Color'], bsdf.inputs[socket])
bsdf.inputs['Emission Strength'].default_value = 1.5
bsdf.inputs['Roughness'].default_value = .45
for mesh in meshes:
    mesh.materials.append(mat)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new(mesh.name, mesh))

# Anchors, exported in the FBX as empties. TrailerPivot is the joint between the coupler heads. The Unity
# builder puts real HDRP lights on the Light* ones; the Blender lights placed here are only a preview. The headlight shines from its anchor to the target.
def to_model(x, y, z):
    return Vector((np.array((x, y, z)) - shift) * scale)


for name, spot, energy in (('LightHeadlight', (5.16, 0, 1.13), .35), ('LightHeadlightTarget', (7.16, 0, .85), 0),
                           ('TrailerPivot', (-5.34, 0, .56), 0),
                           ('LightMotorSaloon', (0, 0, 2.15), .035), ('LightTrailerSaloon', (place['dx'], 0, 1.95), .035)):
    anchor = bpy.data.objects.new(name, None)
    anchor.empty_display_size = .02
    anchor.location = to_model(*spot)
    bpy.context.scene.collection.objects.link(anchor)
    if energy:
        lamp = bpy.data.lights.new(name + 'Preview', 'SPOT' if 'Head' in name else 'POINT')
        lamp.energy, lamp.color, lamp.shadow_soft_size = energy, (1, .78, .48), .01
        preview = bpy.data.objects.new(name + 'Preview', lamp)
        preview.location = anchor.location
        if 'Head' in name:
            lamp.spot_size, lamp.color = math.radians(70), (1, .90, .70)
            preview.rotation_euler = (to_model(7.16, 0, .85) - anchor.location).to_track_quat('-Z', 'Y').to_euler()
        bpy.context.scene.collection.objects.link(preview)

for mesh in meshes:
    mesh.calc_loop_triangles()
    assert len(mesh.uv_layers) == 1 and len(mesh.materials) == 1
triangle_count = sum(len(mesh.loop_triangles) for mesh in meshes)
dims = tuple(round(float(v), 4) for v in (high - low) * scale)
assert triangle_count < MAX_TRIANGLES, triangle_count
if not CHRISTMAS:
    bpy.ops.wm.save_as_mainfile(filepath=str(art / f'{ID}.blend'))

def add_badge(path):
    """Put the fir sprig into the empty upper right corner of the icon."""
    size, right, top = 92, 8, 8
    ornament, alpha = cutout('christmas_sprig')
    k = resize(alpha, size, size)[..., None]
    color = np.clip(resize(ornament * alpha[..., None], size, size) / np.maximum(k, 1e-3), 0, 1)
    image = bpy.data.images.load(path)
    w, h = image.size
    px = np.empty(w * h * 4, np.float32)
    image.pixels.foreach_get(px)
    px = np.flipud(px.reshape(h, w, 4)).copy()
    view = px[top:top + size, w - right - size:w - right]
    assert view[..., 3].max() == 0, 'The badge would cover the tram.'
    view[:] = np.concatenate([color, k], axis=2)
    image.pixels.foreach_set(np.flipud(px).ravel())
    image.save()


# Icon from the actual asset, with alpha and no backdrop.
if not args.skip_icon:
    for obj in [o for o in bpy.data.objects if o.type == 'LIGHT']:
        obj.hide_render = True
    if CHRISTMAS:
        bsdf.inputs['Emission Strength'].default_value = 3
    scene = bpy.context.scene
    world = bpy.data.worlds.new('IconWorld')
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (.35, .39, .42, 1)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value = .65
    bpy.ops.object.light_add(type='AREA', location=(.5, -.8, 1.0))
    bpy.context.object.data.energy = 26
    bpy.context.object.data.size = .9
    bpy.context.object.rotation_euler = Vector((-.5, .8, -1)).to_track_quat('-Z', 'Y').to_euler()
    bpy.ops.object.camera_add(location=(1.25, -1.05, .72))
    camera = bpy.context.object
    camera.rotation_euler = (Vector((0, 0, .095)) - camera.location).to_track_quat('-Z', 'Y').to_euler()
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = .76
    scene.camera = camera
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 48
    scene.view_settings.view_transform = 'Standard'
    scene.render.resolution_x = scene.render.resolution_y = 256
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.filepath = str(models / f'{LOOK_ID}Icon.png')
    bpy.ops.render.render(write_still=True)
    if CHRISTMAS:      # the decoration alone is too fine to tell the two looks apart in an inventory slot
        add_badge(scene.render.filepath)
print('RINGHOFFER2172_COMPLETE look=', args.look, 'tris=', triangle_count, 'dimensions=', dims, 'scale=', round(scale, 5))
