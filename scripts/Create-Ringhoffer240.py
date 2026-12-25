"""Generate Prague motor car 240 (Ringhoffer, 1908) in two looks: meshes, 512 px atlases, .blend and icons.

Run with Blender --background --python scripts/Create-Ringhoffer240.py -- --project-root .
Then export the FBX with scripts/Export-Edited-Model.py -- --project-root . --model Ringhoffer240.
Add --skip-icon for a quicker geometry iteration.
Add --look Christmas to paint the Christmas atlases and icon instead. Both looks share the car, so this
leaves the .blend, the FBX and the everyday atlases alone. The Christmas look adds the separate mesh
Ringhoffer240Decoration, which is always part of the .blend; the plugin shows it only at Christmas.

Everything is modelled in real metres (x forwards, y left, z above the rail) and scaled once at the end.
The car is symmetrical under a half turn, so each half is built once and repeated.
Empties named Light* mark where the Unity builder places the lights.
Numerals, lining, truck, garland and wreath are generated images in Art/Source/Ringhoffer240; paint, wood,
canvas, iron, crest and saloon come from Art/Source/Ringhoffer2172. Layout and lettering are painted here.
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
models = root / 'Assets/MoreScrapItems/Models'
textures = root / 'Assets/MoreScrapItems/Textures'

ID = 'Ringhoffer240'
CHRISTMAS = args.look == 'Christmas'
LOOK_ID = ID + ('Christmas' if CHRISTMAS else '')      # names the atlases and the icon
LENGTH = .540         # finished length over couplers in metres
SIZE, SS = 512, 4     # atlas size and supersampling factor
MAX_TRIANGLES, MAX_DECORATION = 4000, 1400

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
for block in (bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.cameras, bpy.data.lights):
    for item in list(block):
        block.remove(item)

# --------------------------------------------------------------------------------------------
# No drawing of car 240 was found. Proportions are measured on photos and scaled to a width of 2.10 m and an
# eave height of 2.75 m, which agree with the visible track gauge; the body comes out 9.2 m long.
SALOON, DOOR, HALF_W = 2.85, 3.52, 1.05              # half length of saloon, end of entrance, half width
SKIRT, BAND, BELT, RAIL = .76, 1.11, 1.70, 1.78      # bottom of the yellow board, its top, waist rail
WIN0, WIN1, EAVE, ROOF = 1.83, 2.65, 2.72, 2.79
FLOOR, DASH0, BUFFER0 = .86, .70, .58                # saloon floor, bottom of the dash and of the buffer beam
AXLE, WHEEL = 1.75, .40                              # half wheelbase, wheel radius
CAP, CAP_TOP = 3.17, 3.22                            # top of the low monitor on the roof
LAMP = 1.02                                          # height of the headlight
NOSE = DOOR + 1.08                                   # front of the dash
# Glazed platform end (five facets) and the smooth dash in front of it, right-hand half from entrance to centre.
GLASS = [(DOOR, -1.0), (DOOR + .46, -.97), (DOOR + .95, -.62)]
DASH = [(DOOR, -1.0), (DOOR + .40, -.99), (DOOR + .74, -.88), (DOOR + .99, -.60), (NOSE, -.22)]
TUCK = ((SKIRT, .10), (.95, .055), (BAND, 0), (BELT, 0))      # height and inset of the lower side


def mirrored(points):
    return points + [(x, -y) for x, y in reversed(points)]


GLASS, DASH = mirrored(GLASS), mirrored(DASH)


def path_length(points):
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))


DASH_LENGTH = path_length(DASH)

# --------------------------------------------------------------------------------------------
# Atlas layout in final pixels: x, y from the top-left, width, height.
regions = {
    'side': (4, 4, 504, 90),
    'dash': (4, 101, 300, 84), 'wheel': (311, 101, 44, 44), 'lens': (362, 101, 44, 44), 'disc': (413, 101, 44, 44),
    'marker': (464, 101, 44, 44), 'plate': (311, 152, 100, 33), 'flag': (418, 152, 26, 33),
    'lens_off': (451, 152, 26, 26), 'lamp': (484, 152, 24, 26),
    'board_a': (4, 192, 300, 16), 'chrome': (311, 192, 40, 32), 'red': (358, 192, 24, 32), 'dark': (389, 192, 22, 32),
    'white': (418, 192, 24, 32), 'iron': (449, 192, 59, 32),
    'board_b': (4, 215, 300, 16), 'monitor': (4, 238, 300, 16), 'mesh': (311, 231, 90, 23), 'riser': (408, 231, 60, 23),
    'gold': (475, 231, 33, 23),
    'cream': (4, 261, 110, 60), 'wood': (121, 261, 110, 60), 'oak': (238, 261, 110, 60), 'grille': (355, 261, 40, 28),
    'lit_slats': (402, 261, 106, 50), 'ribbon': (355, 296, 40, 25),
    'lit_cream': (4, 328, 60, 40), 'lit_wood': (71, 328, 70, 40), 'lit_floor': (148, 328, 80, 24),
    'truck': (235, 328, 273, 40),
    'garland': (4, 375, 420, 34), 'wreath': (435, 375, 73, 73), 'needles': (4, 416, 60, 28),
    'eave': (4, 455, 504, 12), 'roof': (4, 474, 504, 34),
}

# --------------------------------------------------------------------------------------------
# Painting on supersampled canvases. Values are stored sRGB, as in the other atlases.
base = np.zeros((SIZE * SS, SIZE * SS, 3), np.float32)
glow = np.zeros_like(base)
C = {
    'red': (.74, .075, .055), 'red_dark': (.20, .035, .03), 'gold': (.95, .72, .16), 'cream': (.94, .92, .85),
    'yellow': (.90, .84, .50), 'strip': (.10, .09, .08), 'ink': (.24, .17, .11), 'black': (.05, .05, .05),
    'white': (.95, .95, .92), 'flag_gold': (.97, .73, .08), 'flag_red': (.80, .07, .06), 'oak': (.72, .43, .13),
}
SHARED = art / 'Source/Ringhoffer2172'
SOURCES = {name: art / 'Source' / ID for name in ('num240', 'lining', 'truck', 'christmas_garland', 'christmas_wreath')}


def load(name):
    """Return a source image as float RGB, top row first."""
    image = bpy.data.images.load(str(SOURCES.get(name, SHARED) / f'{name}.png'))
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


def lined(x0, y0, x1, y1):
    """Red panel with a dark edge and Art Nouveau lining: a scroll at both ends and double lines between them."""
    rect(x0, y0, x1, y1, C['red'])
    frame(x0, y0, x1, y1, .7, C['red_dark'])
    x0, y0, x1, y1 = (int(round(v * SS)) for v in (x0 + 2.2, y0 + 2.2, x1 - 2.2, y1 - 2.2))
    px = lining
    h = y1 - y0
    w = int(h * px.shape[1] / px.shape[0])
    end = np.clip(resize(px, w, h) * 1.75, 0, 1)      # stronger than drawn, or the lines vanish in the mipmaps
    alpha = np.zeros((h, x1 - x0), np.float32)
    alpha[:] = end[:, :1]
    alpha[:, -w:] = end
    alpha[:, :w] = end[:, ::-1]
    view = base[y0:y1, x0:x1]
    view[:] = view * (1 - alpha[..., None]) + np.array(C['gold']) * alpha[..., None]


tex = {name: load(name) for name in ('paint_red', 'paint_cream', 'roof_canvas', 'wood_oak', 'iron_dark', 'saloon', 'truck')}
decals = {name: load(name) for name in ('num240', 'crest')}
decals['num240'] = np.clip(decals['num240'] * np.array((1.35, 1.2, .95)), 0, 1)
px = decals['crest']      # cast bronze on this car, on the same green background
key = (px[..., 1:2] - np.maximum(px[..., :1], px[..., 2:]) > .15)
decals['crest'] = np.where(key, px, np.clip(px.mean(axis=2, keepdims=True) * 1.9, .22, 1) * np.array((.80, .62, .38)))
px = load('lining')      # yellow lines on blue
lining = np.clip((px[..., 0] - px[..., 2] * .5) * 1.6, 0, 1)
ys, xs = np.where(lining > .5)
lining = lining[ys.min():ys.max() + 1, int(lining.shape[1] * .22):xs.max() + 1]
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


# Side: number | crest | number over the pale yellow board with the company lettering.
SIDE = 2 * SALOON
X, Z = mapper('side', SIDE, SKIRT, BELT)
PANELS = ((.02, SIDE / 4 - .015), (SIDE / 4 + .015, SIDE * .75 - .015), (SIDE * .75 + .015, SIDE - .02))
rect(X(0), Z(BELT), X(SIDE), Z(SKIRT), C['strip'])
for s0, s1 in PANELS:
    lined(X(s0), Z(BELT - .015), X(s1), Z(BAND + .03))
rect(X(0), Z(BAND), X(SIDE), Z(SKIRT), C['yellow'])
rect(X(0), Z(BAND - .035), X(SIDE), Z(BAND - .043), C['strip'])
for s, k in ((.06, 1), (SIDE - .06, -1)):      # small scroll closing the thin line at both ends
    rect(X(s), Z(BAND - .035), X(s + k * .008), Z(SKIRT + .05), C['strip'])
    rect(X(s), Z(SKIRT + .05), X(s + k * .06), Z(SKIRT + .058), C['strip'])
for s in (SIDE / 8, SIDE * 7 / 8):
    decal('num240', X(s), Z(1.41), 34, 19)
decal('crest', X(SIDE / 2), Z(1.41), 21, 29)
text('ELEKTRICKÉ DRÁHY KRÁL. HLAV. MĚSTA PRAHY.', X(SIDE / 2), Z(.905), 372, 13.5, C['ink'])
weather('side', tex['paint_red'], .35)
shade('side', .74, .84, .08)

# Dash: plain red, a double line under the ledge and above the buffer beam that turns up at the entrance.
X, Z = mapper('dash', DASH_LENGTH, DASH0, BELT)
x0, x1 = X(0), X(DASH_LENGTH)
rect(x0, Z(BELT), x1, Z(DASH0), C['red'])
for z, width in ((1.625, .9), (1.590, .8), (.785, .8), (.745, 1.2)):
    rect(x0 + 5, Z(z) - width / 2, x1 - 5, Z(z) + width / 2, C['gold'])
for edge, k in ((x0, 1), (x1, -1)):
    rect(edge + k * 5, Z(1.625) - .4, edge + k * 5.9, Z(1.50), C['gold'])
    rect(edge + k * 5, Z(.87), edge + k * 5.9, Z(.745) + .6, C['gold'])
    rect(edge + k * 5, Z(1.50) - .4, edge + k * 9, Z(1.50) + .4, C['gold'])
    rect(edge + k * 5, Z(.87) - .4, edge + k * 9, Z(.87) + .4, C['gold'])
    rect(edge + k * 8.2, Z(1.50) - .4, edge + k * 9.1, Z(.87) + .4, C['gold'])
decal('num240', X(DASH_LENGTH / 2), Z(1.485), 50, 18.5)
weather('dash', tex['paint_red'], .55)
shade('dash', .70, .80, .08)

fill('cream', tex['paint_cream'], C['cream'], .7, (0, 0, 1, .8))
fill('wood', tex['wood_oak'], (.62, .36, .14), 1.)
fill('oak', tex['wood_oak'].swapaxes(0, 1), C['oak'], .9)
fill('iron', tex['iron_dark'], (.150, .140, .135), .8)
fill('truck', tex['truck'], crop=(.10, .28, .97, .70))
x0, y0, x1, y1 = px_box('truck')
base[y0:y1, x0:x1] = np.clip(base[y0:y1, x0:x1].mean(axis=2, keepdims=True) * np.array((1.22, 1.16, 1.10)), 0, 1)
fill('lit_slats', tex['saloon'], crop=(0, .70, 1, .92), warm=(.50, .38, .25))
fill('lit_cream', tex['paint_cream'], (.95, .87, .70), .5, (0, 0, 1, .6), warm=(.58, .46, .30))
fill('lit_wood', tex['wood_oak'], (.60, .38, .18), 1., warm=(.48, .37, .25))
fill('lit_floor', tex['wood_oak'].swapaxes(0, 1), (.34, .22, .13), 1.2, warm=(.34, .25, .15))
fill('roof', tex['roof_canvas'], (.84, .83, .78), .45, (0, .1, 1, .9))
fill('eave', tex['paint_cream'], C['cream'], .6, (0, 0, 1, .3))
fill('red', tex['paint_red'], C['red'], .6)
fill('white', tex['paint_cream'], (.84, .84, .80), .6)
shade('roof', 1, .78, .16)
x, y, w, h = regions['eave']      # dark gutter edge above the cream board
rect(x, y, x + w, y + 3.2, (.36, .31, .27))
x0, y0, x1, y1 = px_box('chrome')      # polished metal carries a painted sky, horizon and ground reflection
level = np.interp(np.linspace(0, 1, y1 - y0), (0, .42, .50, .56, 1), (.95, .74, .60, .22, .62))
base[y0:y1, x0:x1] = np.clip(level[:, None, None] * np.array((1., 1., 1.02)), 0, 1)
x0, y0, x1, y1 = px_box('gold')
base[y0:y1, x0:x1] = (.86, .62, .20)
base[y0:y1, x0:x1] *= np.interp(np.linspace(0, 1, y1 - y0), (0, .35, .55, 1), (1.12, 1.0, .72, .9))[:, None, None]
for name, color in (('dark', (.055, .05, .048)), ('lamp', (1., .93, .74)), ('lens_off', (.62, .64, .62)),
                    ('ribbon', (.66, .035, .045)), ('needles', (.07, .20, .08)), ('garland', (.07, .20, .08)),
                    ('wreath', (.07, .20, .08))):
    x, y, w, h = regions[name]
    rect(x, y, x + w, y + h, color)
x, y, w, h = regions['lamp']
rect(x, y, x + w, y + h, (1., .86, .58), glow)

# Advertising boards of the museum rides, one text for each side.
for name, body, width in (('board_a', 'HISTORICKOU TRAMVAJÍ PRAHOU', 196), ('board_b', 'MUZEUM MĚSTSKÉ HROMADNÉ DOPRAVY V PRAZE', 262)):
    x, y, w, h = regions[name]
    rect(x, y, x + w, y + h, C['white'])
    rect(x + 1.2, y + 1.4, x + w - 1.2, y + h - 1.4, (.70, .10, .10))
    text(body, x + w / 2, y + h / 2, width, 7.6, C['white'])

x, y, w, h = regions['monitor']      # louvred ventilation openings
rect(x, y, x + w, y + h, (.80, .79, .73))
for i in range(12):
    left = x + 4 + i * (w - 8) / 12
    rect(left, y + 4, left + (w - 8) / 12 - 3, y + h - 3, (.15, .13, .11))
    rect(left, y + 7.5, left + (w - 8) / 12 - 3, y + 8.6, (.42, .39, .34))
x, y, w, h = regions['grille']
rect(x, y, x + w, y + h, (.72, .72, .68))
rect(x + 3, y + 5, x + w - 3, y + h - 4, (.10, .10, .10))
for i in range(6):
    rect(x + 3, y + 7 + i * 3, x + w - 3, y + 8.2 + i * 3, (.45, .45, .42))
x, y, w, h = regions['riser']
rect(x, y, x + w, y + h, (.05, .045, .04))
for i in range(15):
    rect(x + 2 + i * 3.9, y + 4, x + 3.6 + i * 3.9, y + h - 4, (.27, .25, .23))
x, y, w, h = regions['mesh']         # wire netting of the lifeguard
rect(x, y, x + w, y + h, (.075, .07, .065))
for i in range(-6, 24):
    for t in np.linspace(0, 1, 50):
        for k in (1, -1):
            px_ = x + i * 6 + (t if k > 0 else 1 - t) * h
            if x + .6 < px_ < x + w - .6:
                circle(px_, y + t * (h - 1) + .5, .42, (.33, .31, .28))
frame(x, y, x + w, y + h, 1.4, (.20, .185, .17))

x, y, w, h = regions['disc']         # line number on the roof
rect(x, y, x + w, y + h, (.04, .04, .045))
circle(x + w / 2, y + h / 2, 21.8, (.75, .75, .73))
circle(x + w / 2, y + h / 2, 19.8, (.04, .04, .045))
text('91', x + w / 2, y + h / 2, 20, 20, C['white'])
area = tuple(slice(*v) for v in ((px_box('disc')[1], px_box('disc')[3]), (px_box('disc')[0], px_box('disc')[2])))
glow[area] = np.where(base[area] > .8, base[area] * np.array((.85, .80, .66)), 0)
x, y, w, h = regions['plate']
rect(x, y, x + w, y + h, C['black'])
rect(x + 7, y, x + w - 7, y + h, C['white'])
frame(x + 9, y + 2, x + w - 9, y + h - 2, .7, (.35, .33, .30))
text('91', x + 23, y + h / 2, 18, 17, C['black'])
text('VOZOVNA', x + 62, y + 11, 42, 7, C['black'])
text('STŘEŠOVICE', x + 62, y + 22, 50, 7.6, C['black'])
x, y, w, h = regions['marker']       # red tail lamp
rect(x, y, x + w, y + h, (.12, .11, .10))
circle(x + w / 2, y + h / 2, 17, (.55, .04, .03))
circle(x + w / 2, y + h / 2, 12, (.90, .12, .08))
circle(x + w / 2, y + h / 2, 17, (.25, .015, .01), glow)
circle(x + w / 2, y + h / 2, 12, (.80, .06, .03), glow)
x, y, w, h = regions['flag']
rect(x, y, x + w, y + h / 2, C['flag_gold'])
rect(x, y + h / 2, x + w, y + h, C['flag_red'])
x, y, w, h = regions['lens']
rect(x, y, x + w, y + h, (.62, .60, .55))
for r, color, light in ((21, (.50, .48, .43), (.12, .10, .06)), (17, (.70, .65, .52), (.40, .33, .20)),
                        (12, (.94, .86, .64), (.85, .72, .50)), (7, (1., .97, .86), (1., .95, .80))):
    circle(x + w / 2, y + h / 2, r, color)
    circle(x + w / 2, y + h / 2, r, light, glow)
x, y, w, h = regions['wheel']
cx, cy = x + w / 2, y + h / 2
rect(x, y, x + w, y + h, (.30, .28, .26))
circle(cx, cy, 20, (.13, .12, .115))
circle(cx, cy, 16, (.035, .03, .03))
for i in range(8):
    a = math.pi * i / 4
    for t in np.linspace(4, 16.5, 40):
        circle(cx + t * math.cos(a), cy + t * math.sin(a), 1.5, (.15, .14, .13))
circle(cx, cy, 5.5, (.19, .18, .17))
circle(cx, cy, 2.5, (.08, .07, .06))

COOL, WARM = (.62, .80, 1.), (1., .72, .34)      # cold white LED strings, warm fairy lights


def outline_strings(x0, x1, y0, y1, color):
    """A string round a panel: a dense line of bulbs with loose ones beside it, bright enough for mipmaps."""
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
    string(corners, color, 2.6, .25, .95)
    string(corners, color, 4.3, 1.1, .6)


def paint_christmas():
    """Lights over the unchanged livery, and the skins of the decoration mesh."""
    rng = np.random.default_rng(240)
    fir, ring = cutout('christmas_garland', .55), cutout('christmas_wreath', .0)
    x, y, w, h = regions['garland']
    paste(fir, x, y, x + w, y + h, 3, 1.25, .16)
    for i in range(150):
        bulb(x + 1 + (i + rng.uniform(.2, .8)) * (w - 2) / 150, y + rng.uniform(3, h - 3), WARM, rng.uniform(.7, 1.1))
    # Only the ring of fir is used from the wreath picture; its bow is modelled.
    x, y, w, h = regions['wreath']
    paste(ring, x, y - h * .015, x + w, y + h * 1.0, 1, 1.25, .18)
    for i in range(40):
        a, r = 2 * math.pi * (i + rng.uniform(.2, .8)) / 40, rng.uniform(.33, .45) * w
        bulb(x + w / 2 + r * math.cos(a), y + h / 2 + r * math.sin(a), WARM, rng.uniform(.8, 1.2))
    fill('ribbon', tex['paint_red'], (.72, .03, .045), .5, warm=(.22, .10, .10))
    x0, y0, x1, y1 = px_box('gold')
    glow[y0:y1, x0:x1] = base[y0:y1, x0:x1] * np.array((.55, .42, .22))

    # Warm strings round the red panels and along the bottom of the yellow board.
    X, Z = mapper('side', SIDE, SKIRT, BELT)
    for s0, s1 in PANELS:
        light_up(X(s0), Z(BELT), X(s1), Z(1.36), WARM, .55)
        light_up(X(s0), Z(1.42), X(s1), Z(BAND), WARM, .55, upwards=True)
        outline_strings(X(s0) + 1.6, X(s1) - 1.6, Z(BELT) + 2.4, Z(BAND) - 3.6, WARM)
    light_up(X(0), Z(BAND), X(SIDE), Z(SKIRT), WARM, .30)
    string([(X(0) + 1, Z(SKIRT) - 1.6), (X(SIDE) - 1, Z(SKIRT) - 1.6)], COOL, 2.6, .2, .9)

    # Dash: light of the wreath on the paint, strings along the lining.
    X, Z = mapper('dash', DASH_LENGTH, DASH0, BELT)
    middle, x0, x1 = X(DASH_LENGTH / 2), X(0), X(DASH_LENGTH)
    light_up(x0, Z(BELT), x1, Z(1.25), WARM, .40)
    halo(middle, Z(LAMP), 44, WARM, .75)
    string([(x0 + 2, Z(BELT) + 2.2), (x1 - 2, Z(BELT) + 2.2)], WARM, 2.6, .3, .95)
    string([(x0 + 2, Z(DASH0) - 2.2), (x1 - 2, Z(DASH0) - 2.2)], COOL, 2.6, .3, .95)

    # Roof edge and boards.
    x, y, w, h = regions['eave']
    string([(x + 1, y + 6), (x + w - 1, y + 6)], WARM, 3.0, .5, .8)
    for name, body, width in (('board_a', 'VESELÉ VÁNOCE', 120), ('board_b', 'ŠŤASTNÝ NOVÝ ROK', 140)):
        x, y, w, h = regions[name]
        rect(x, y, x + w, y + h, (.10, .25, .13))
        text(body, x + w / 2, y + h / 2, width, 8.4, (1., .88, .55))
        x0, y0, x1, y1 = px_box(name)
        view = base[y0:y1, x0:x1]
        glow[y0:y1, x0:x1] = np.where(view[..., :1] > .6, view * np.array((.85, .72, .45)), view * .12)
        outline_strings(x + 1.4, x + w - 1.4, y + 1.4, y + h - 1.4, WARM)
    x, y, w, h = regions['plate']
    rect(x + 11, y + 4, x + w - 11, y + h - 4, C['white'])
    text('VÁNOČNÍ JÍZDA', x + w / 2, y + 11, 64, 7, C['black'])
    text('PRAHOU', x + w / 2, y + 22, 46, 8, C['black'])
    # A lit snowflake replaces the line number.
    x, y, w, h = regions['disc']
    glow[area] = 0
    circle(x + w / 2, y + h / 2, 19.8, (.07, .10, .22))
    circle(x + w / 2, y + h / 2, 19.8, (.03, .05, .13), glow)
    for i in range(6):
        a = math.pi * i / 3 + math.pi / 6
        ends = [((0, 0), (16, 0)), ((8, 0), (12, 4)), ((8, 0), (12, -4))]
        for (ax, ay), (bx, by) in ends:
            for t in np.linspace(0, 1, 30):
                u, v = ax + (bx - ax) * t, ay + (by - ay) * t
                spot = x + w / 2 + u * math.cos(a) - v * math.sin(a), y + h / 2 + u * math.sin(a) + v * math.cos(a)
                circle(*spot, 1.0, (.92, .96, 1.))
                circle(*spot, 1.0, (.80, .90, 1.), glow)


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


def oriented(points, normal, skin):
    """Face wound so that it looks along normal."""
    points = [Vector(p) for p in points]
    n = sum(((points[i] - points[0]).cross(points[i + 1] - points[0]) for i in range(1, len(points) - 1)), Vector())
    if n.dot(Vector(normal)) < 0:
        points.reverse()
        skin = skin if isinstance(skin, str) else skin[::-1]
    face(points, skin)


def arched_window(wall, outer, hole, rise, sash=.055, skin='cream', depth=.075, inner='lit_wood', transom=False):
    """Window in an oak frame whose top edge is a shallow arch: wall, frame, reveals and an inner face."""
    wall.ring(outer, hole, 0, 0, skin)
    s0, s1, z0, z1 = hole
    a0, a1, b0, b1 = s0 + sash, s1 - sash, z0 + sash, z1 - sash
    arch = [(a0 + (a1 - a0) * t, b1 - rise * (2 * t - 1) ** 2) for t in (1, .75, .5, .25, 0)]
    glass = [(a0, b0), (a1, b0), *arch]
    at = lambda points, d: [wall.at(s, z, d) for s, z in points]
    face(at([(s0, z0), (s1, z0), (a1, b0), (a0, b0)], 0), 'wood')
    face(at([(s1, z0), (s1, z1), arch[0], (a1, b0)], 0), 'wood')
    face(at([(s0, z1), (s0, z0), (a0, b0), arch[-1]], 0), 'wood')
    face(at([(s1, z1), (s0, z1), *arch[::-1]], 0), 'wood')
    for p, q in zip(glass, glass[1:] + glass[:1]):
        face([*at([p, q], 0), *at([q, p], depth)], 'wood')
    wall.ring(outer, (a0, a1, b0, b1 - rise), depth, depth, inner, inside=True)
    if transom:
        z = b0 + (b1 - b0) * .56
        wall.quad(a0, a1, z, z + .07, 'wood', .005)
        face(at([(a0, z), (a1, z)], .06) + at([(a1, z), (a0, z)], .005), 'wood')
        wall.quad(a0, a1, z, z + .07, 'lit_wood', .06, inside=True)


def car_half(front):
    # Side: tucked-in yellow board below, red panels above, four oak windows.
    side = Wall((-SALOON, -HALF_W), (SALOON, -HALF_W))
    length = side.length
    for (z0, d0), (z1, d1) in zip(TUCK, TUCK[1:]):
        v0, v1 = ((z - SKIRT) / (BELT - SKIRT) for z in (z0, z1))
        side.quad(0, length, z0, z1, [uv('side', u, v) for u, v in ((0, v0), (1, v0), (1, v1), (0, v1))], d0, d1=d1)
    side.rail(BELT, RAIL, .03, 'cream', ends=True)
    pitch = length / 4
    for i in range(4):
        arched_window(side, (i * pitch, (i + 1) * pitch, RAIL, EAVE), (i * pitch + .045, (i + 1) * pitch - .045, WIN0, WIN1), .06)
    side.quad(0, length, FLOOR, RAIL, 'lit_slats', .13, inside=True, d1=.075)
    # Longitudinal bench, grab rail and ceiling lamps.
    box(-SALOON + .08, SALOON - .08, -.96, -.52, 1.26, 1.32, 'lit_slats', 'y- z- x- x+')
    box(-SALOON + .08, SALOON - .08, -.57, -.53, FLOOR, 1.26, 'lit_wood', 'y- z- z+ x- x+')
    tube([(-SALOON + .06, -.42, 2.48), (SALOON - .06, -.42, 2.48)], .018, 'gold', 3)
    for x in (.72, 2.12):
        lathe((x, 0, EAVE - .02), (0, 0, -1), [(.10, 0), (.10, .05)], 6, 'lamp')

    # Oak bulkhead between saloon and platform, seen through the open entrance.
    for y0, y1 in ((-.98, -.37), (.37, .98)):
        wall = Wall((SALOON, y0), (SALOON, y1))
        wall.window((0, y1 - y0, DASH0, EAVE), (.10, y1 - y0 - .10, 1.80, 2.56), 'oak', inner='lit_wood', depth=.05)
        jamb = -math.copysign(.37, y0) * -1
        oriented([(SALOON, jamb, FLOOR), (SALOON - .05, jamb, FLOOR), (SALOON - .05, jamb, EAVE), (SALOON, jamb, EAVE)],
                 (0, -jamb, 0), 'oak')
    lintel = Wall((SALOON, -.37), (SALOON, .37))
    lintel.quad(0, .74, 2.50, EAVE, 'oak')
    lintel.quad(0, .74, 2.50, EAVE, 'lit_wood', .05, inside=True)
    lintel.quad(0, .74, DASH0, FLOOR, 'iron')

    for sy in (-1, 1):
        # White corner post that follows the tuck of the side.
        post = [(sy * (HALF_W - d), z) for z, d in TUCK[:3]] + [(sy * HALF_W, EAVE), (sy * .95, EAVE), (sy * .95, SKIRT)]
        for x, n in ((SALOON + .05, 1), (SALOON, -1)):
            if n > 0:
                oriented([(x, y, z) for y, z in post], (n, 0, 0), 'cream')
        for (ya, za), (yb, zb) in zip(post[:3], post[1:4]):
            oriented([(SALOON, ya, za), (SALOON + .05, ya, za), (SALOON + .05, yb, zb), (SALOON, yb, zb)], (0, sy, 0), 'cream')
        oriented([(SALOON, sy * .95, SKIRT), (SALOON + .05, sy * .95, SKIRT), (SALOON + .05, sy * .95, EAVE),
                  (SALOON, sy * .95, EAVE)], (0, -sy, 0), 'cream')
        # Entrance: lintel, post of the platform end, brass rails, step and folding gate.
        for y, skin, n in ((sy * 1.0, 'cream', sy), (sy * .94, 'lit_wood', -sy)):
            oriented([(SALOON, y, 2.60), (DOOR, y, 2.60), (DOOR, y, EAVE), (SALOON, y, EAVE)], (0, n, 0), skin)
        oriented([(SALOON, sy * 1.0, 2.60), (DOOR, sy * 1.0, 2.60), (DOOR, sy * .94, 2.60), (SALOON, sy * .94, 2.60)], (0, 0, -1), 'cream')
        for z0, z1, skin in ((DASH0, BELT, 'red'), (BELT, EAVE, 'cream')):
            oriented([(DOOR, sy * 1.0, z0), (DOOR, sy * .925, z0), (DOOR, sy * .925, z1), (DOOR, sy * 1.0, z1)], (-1, 0, 0), skin)
        for x in (SALOON + .10, DOOR - .035):
            tube([(x, sy * 1.03, 1.05), (x, sy * 1.03, 2.05)], .013, 'gold', 3)
        lo, hi = sorted((sy * .93, sy * 1.21))
        box(SALOON + .02, DOOR + .02, lo, hi, .33, .37, 'iron')
        lo, hi = sorted((sy * .60, sy * .97))
        box(SALOON + .05, DOOR, lo, hi, .37, DASH0, 'dark', 'z+ z-', {'y-' if sy < 0 else 'y+': full('riser')})
        closed = sy * place['turn'] > 0      # the gates stand open on the boarding side
        for x in ([SALOON + .12 + .16 * i for i in range(4)] if closed else (DOOR - .15, DOOR - .08)):
            tube([(x, sy * .985, DASH0), (x, sy * .985, 1.55)], .012, 'iron', 3)
        for z in (.80, 1.50):
            tube([(SALOON + .08 if closed else DOOR - .17, sy * .985, z), (DOOR, sy * .985, z)], .014, 'iron', 3)

    # Glazed platform end: five oak windows between white posts, a transom in the middle one.
    for i, (a, b) in enumerate(zip(GLASS, GLASS[1:])):
        wall = Wall(a, b)
        w, edge = wall.length, .035 if i != 2 else .04
        arched_window(wall, (0, w, RAIL, EAVE), (edge, w - edge, WIN0, WIN1), .05 if i != 2 else .035, transom=i == 2)
        wall.quad(0, w, DASH0, RAIL, 'lit_wood', .075, inside=True)
    strip(DASH, DASH0, BELT, uv_name='dash')
    ledge = offset(DASH, .04)
    strip(DASH, BELT, RAIL, 'cream', points1=ledge)
    face([(*p, RAIL) for p in ledge] + [(*p, RAIL) for p in reversed(GLASS)], 'cream')
    beam = offset(DASH, .02)
    strip(beam, BUFFER0, DASH0, 'iron')
    face([(*p, DASH0) for p in beam] + [(*p, DASH0) for p in reversed(DASH)], 'iron')
    flat(beam, BUFFER0, 'dark', down=True)
    flat([(SALOON, -.95), *[(x, y * .93) for x, y in GLASS], (SALOON, .95)], DASH0 + .01, 'lit_floor')
    # Controller stand and brake column behind the front window.
    box(DOOR + .62, DOOR + .86, -.38, -.10, DASH0, 1.72, 'dark', 'z-')
    tube([(DOOR + .72, .26, DASH0), (DOOR + .72, .26, 1.86)], .025, 'gold', 4, caps=True)

    # Headlight in its red collar, socket with a hose, destination plate, tail lamp.
    lathe((NOSE - .03, 0, LAMP), (1, 0, 0), [(.29, 0), (.275, .06), (.25, .06), (.25, .11), (.205, .165), (.17, .14)], 12,
          ['red', 'red', 'chrome', 'chrome', 'chrome'], 'lens' if front else 'lens_off')
    box(DOOR + .84, DOOR + 1.02, -.80, -.66, 1.36, 1.53, 'red', 'x-')
    tube([(NOSE - .06, -.62, 1.50), (NOSE - .04, -.62, .72)], .022, 'iron', 3)
    if front:
        box(NOSE + .035, NOSE + .065, -.36, .36, 1.63, 1.87, 'dark', faces_uv={'x+': full('plate')})
    else:      # red tail lamp
        lathe((NOSE - .20, .70, 1.28), (1, .55, 0), [(.085, 0), (.075, .07)], 8, 'iron', 'marker')

    # Coupler, wire lifeguard and its hangers.
    tube([(DOOR + .60, 0, .50), (NOSE + .34, 0, .50)], .045, 'iron', 4)
    box(NOSE + .32, NOSE + .52, -.10, .10, .43, .58, 'iron')
    for y in (-.62, .62):
        tube([(NOSE - .30, y, BUFFER0), (NOSE - .06, y * .9, .40), (NOSE + .12, y * .8, .36)], .035, 'iron', 3)
    tube([(NOSE + .10, -.55, .37), (NOSE + .10, .55, .37)], .03, 'iron', 3)
    guard = [(NOSE - .35, -.84, .10), (NOSE + .16, -.78, .10), (NOSE + .16, .78, .10), (NOSE - .35, .84, .10)]
    rim = [(NOSE - .30, -.90, .28), (NOSE + .24, -.83, .28), (NOSE + .24, .83, .28), (NOSE - .30, .90, .28)]
    for i, (u0, u1) in enumerate(((0, .22), (.22, .78), (.78, 1))):
        quad = [guard[i], guard[i + 1], rim[i + 1], rim[i]]
        uvs = [uv('mesh', u, v) for u, v in ((u0, 0), (u1, 0), (u1, 1), (u0, 1))]
        face(quad, uvs)
        face(quad[::-1], uvs[::-1])
    face(guard, full('mesh'))
    face(guard[::-1], 'dark')
    tube(rim, .022, 'iron', 3)

    # Two-axle truck: painted springs and equipment, real wheels, guard board.
    end = 2.75
    for x0, x1 in ((-end, 0), (0, end)):
        u0, u1 = (x / end / 2 + .5 for x in (x0, x1))
        face([(x0, -.80, .24), (x1, -.80, .24), (x1, -.80, SKIRT), (x0, -.80, SKIRT)],
             [uv('truck', u, v) for u, v in ((u0, 0), (u1, 0), (u1, 1), (u0, 1))])
    face([(-end, 0, .24), (end, 0, .24), (end, -.80, .24), (-end, -.80, .24)], 'dark')
    face([(end, -.80, .24), (end, .80, .24), (end, .80, SKIRT), (end, -.80, SKIRT)], 'dark')
    for x in (-AXLE, AXLE):
        lathe((x, -.81, WHEEL), (0, -1, 0), [(WHEEL, 0), (WHEEL, .11)], 12, 'iron', 'wheel', back=True)
    solid([(-2.80, .30), (-2.56, .11), (2.56, .11), (2.80, .30)], .97, 1.01, (0, 0, 0), (1, 0, 0), (0, 0, 1), 'iron')
    box(-SALOON, SALOON, -(HALF_W - .10), 0, .66, SKIRT, 'iron', 'y+ z+ x- x+')
    face([(SALOON, -.95, BUFFER0), (SALOON, .95, BUFFER0), (SALOON, .95, SKIRT), (SALOON, -.95, SKIRT)], 'iron')

    # Low monitor along the roof, with ends that sweep out under its cap, and the advertising board.
    mx, my, z0 = 2.30, .50, 2.90
    face([(-mx, -my, z0), (mx, -my, z0), (mx, -my, CAP), (-mx, -my, CAP)], full('monitor'))
    curve = [(mx, z0), (mx + .05, 3.05), (mx + .30, CAP)]
    for (xa, za), (xb, zb) in zip(curve, curve[1:]):
        face([(xa, -my, za), (xa, my, za), (xb, my, zb), (xb, -my, zb)], 'cream')
        for sy in (-1, 1):
            oriented([(mx, sy * my, max(za, z0)), (xa, sy * my, za), (xb, sy * my, zb), (mx, sy * my, zb)][0 if xa > mx else 1:],
                     (0, sy, 0), 'cream')
    x1 = mx + .34
    roof_uv = [uv('roof', u, v) for u, v in ((.1, .45), (.9, .45), (.9, .95), (.1, .95))]
    face([(-x1, -.60, CAP), (x1, -.60, CAP), (x1, 0, CAP_TOP + .02), (-x1, 0, CAP_TOP + .02)], roof_uv)
    face([(-x1, 0, CAP - .03), (x1, 0, CAP - .03), (x1, -.60, CAP - .03), (-x1, -.60, CAP - .03)], 'cream')
    face([(-x1, -.60, CAP - .03), (x1, -.60, CAP - .03), (x1, -.60, CAP), (-x1, -.60, CAP)], 'cream')
    face([(x1, -.60, CAP - .03), (x1, .60, CAP - .03), (x1, .60, CAP), (x1, 0, CAP_TOP + .02), (x1, -.60, CAP)], 'cream')
    box(-2.70, 2.70, -.83, -.80, 2.90, 3.17, 'white', 'z-', {'y-': full('board_a' if front else 'board_b')})

    if front:
        # Resistor boxes, contact hook, line number and flags lead at the front.
        box(2.80, 3.28, -.36, .36, 2.93, 3.27, 'white', 'z-', {'y-': full('grille'), 'y+': full('grille')})
        box(3.42, 3.80, -.20, .20, 2.93, 3.06, 'white', 'z-')
        tube([(3.95, -.52, 2.86), (3.95, -.52, 3.18), (3.95, -.42, 3.22), (3.95, -.38, 3.10)], .018, 'iron', 3)
        lathe((NOSE - .24, 0, 3.08), (1, 0, 0), [(.20, 0), (.235, .02), (.235, .11)], 12, ['iron', 'chrome'], 'disc', back=True)
        box(NOSE - .22, NOSE - .12, -.07, .07, 2.80, 2.90, 'white', 'z-')
        for k in (-1, 1):
            foot, top = Vector((NOSE - .06, k * .06, 2.83)), Vector((NOSE - .10, k * .40, 3.40))
            tube([foot, top], .015, 'wood', 3)
            U = Vector((-.25, k * .95, 0)).normalized()
            fold = Vector((.03, 0, 0))
            cloth = [top - Vector((0, 0, .02)), top - Vector((0, k * .16, .27)),
                     top + U * .15 - Vector((0, 0, .07)) + fold, top + U * .07 - Vector((0, 0, .36)) + fold,
                     top + U * .29 - Vector((0, 0, .13)), top + U * .21 - Vector((0, 0, .42))]
            at = [uv('flag', u, v) for u, v in ((0, 1), (0, 0), (.5, 1), (.5, 0), (1, 1), (1, 0))]
            for ids in ((0, 1, 3, 2), (2, 3, 5, 4)):
                face([cloth[i] for i in ids], [at[i] for i in ids])
                n = (cloth[ids[1]] - cloth[ids[0]]).cross(cloth[ids[2]] - cloth[ids[0]]).normalized()
                face([cloth[i] - n * .003 for i in reversed(ids)], [at[i] for i in reversed(ids)])
    else:
        lathe((3.45, 0, 2.93), (0, 0, 1), [(.10, 0), (.16, .16)], 6, 'white')


def pantograph(z):
    """Black diamond collector: twin lower arms, light upper frames, one head with horns."""
    knee, top, wide = (1.12, z + .62), z + 1.36, .40
    box(-.46, .46, -.32, .32, z - .02, z + .06, 'iron', 'z-')
    for sx in (-1, 1):
        tube([(sx * .12, -.32, z + .11), (sx * .12, .32, z + .11)], .045, 'iron', caps=True)
        for y in (-.15, .15):
            tube([(sx * .12, y, z + .11), (sx * knee[0], y, knee[1])], .05, 'iron')
            tube([(sx * knee[0], y * 2.5, knee[1]), (sx * .10, y * 2.2, top - .05)], .022, 'iron', 3)
        tube([(sx * knee[0], -wide - .04, knee[1]), (sx * knee[0], wide + .04, knee[1])], .035, 'iron', caps=True)
        tube([(sx * knee[0], -.36, knee[1]), (sx * .10, .32, top - .06)], .016, 'iron', 3)
        tube([(sx * .10, -.82, top - .16), (sx * .10, -.58, top), (sx * .10, .58, top), (sx * .10, .82, top - .16)], .024, 'iron', 3)
    for y in (-.34, .34):
        tube([(-.12, y, top - .04), (.12, y, top - .04)], .02, 'iron', 3)


SPINE, WIDE = 3.10, HALF_W + .07
EAVE_END = mirrored([(DOOR + .46, -1.07), (DOOR + .85, -.84), (DOOR + 1.08, -.46)])


def car():
    both_halves(car_half)
    body = [(-SALOON, -HALF_W), (SALOON, -HALF_W), *GLASS, (SALOON, HALF_W), (-SALOON, HALF_W), *half_turn(GLASS)]
    flat(body, EAVE - .01, 'lit_cream', down=True)
    flat([(-SALOON, -.95), (SALOON, -.95), (SALOON, .95), (-SALOON, .95)], FLOOR, 'lit_floor')
    eave = [(-SPINE, -WIDE), (SPINE, -WIDE), *EAVE_END, (SPINE, WIDE), (-SPINE, WIDE), *half_turn(EAVE_END)]
    for i, span in enumerate(edge_uvs(eave)):
        a, b = eave[i], eave[(i + 1) % len(eave)]
        face([(*a, EAVE), (*b, EAVE), (*b, ROOF), (*a, ROOF)], eave_uvs(span, 0, regions['eave'][3]))
    flat(eave, EAVE, 'cream', down=True)
    roof(eave, SPINE, ROOF, .20, ARCH)
    pantograph(CAP_TOP)


# --------------------------------------------------------------------------------------------
# Christmas decoration: a mesh of its own. Solid shapes only, because the material has no transparency.

def rope(points, r, sides=5, start=0.):
    """Fir garland along a polyline; its picture runs along the rope and once round it."""
    points = [Vector(p) for p in points]
    rings, along = [], [start]
    for i, p in enumerate(points):
        a = (p - points[i - 1]).normalized() if i else (points[1] - p).normalized()
        b = (points[i + 1] - p).normalized() if i + 1 < len(points) else a
        t = (a + b).normalized()
        U = Vector((0, 0, 1)) - t * t.z
        U.normalize()
        V, k = t.cross(U), 1 / max(t.dot(a), .6)
        rings.append([p + (U * math.cos(q) + V * math.sin(q)) * r * k for q in (2 * math.pi * j / sides for j in range(sides))])
        if i:
            along.append(along[-1] + (p - points[i - 1]).length / 5.2)
    for i, (a, b) in enumerate(zip(rings, rings[1:])):
        u0 = along[i] % 1
        u1 = u0 + along[i + 1] - along[i]
        if u1 > 1:
            u0, u1 = u0 - (u1 - 1), 1
        for j in range(sides):
            n = (j + 1) % sides
            v0, v1 = j / sides, (j + 1) / sides
            face([a[j], a[n], b[n], b[j]], [uv('garland', u, 1 - v) for u, v in ((u0, v0), (u0, v1), (u1, v1), (u1, v0))])
    for ring, flip in ((rings[0], True), (rings[-1], False)):
        face(ring[::-1] if flip else ring, 'needles')


def bauble(p, r, skin):
    p = Vector(p)
    waist = [p + Vector((r * math.cos(a), r * math.sin(a), 0)) for a in (math.pi * i / 3 for i in range(6))]
    for i in range(6):
        j = (i + 1) % 6
        face([p - Vector((0, 0, r)), waist[j], waist[i]], [uv(skin, .5, .2), uv(skin, .7, .6), uv(skin, .3, .6)])
        face([p + Vector((0, 0, r)), waist[i], waist[j]], [uv(skin, .5, .95), uv(skin, .3, .6), uv(skin, .7, .6)])


def bow(p, normal, size):
    """Ribbon bow: two folded loops, a knot and two tails."""
    p, n = Vector(p), Vector(normal).normalized()
    across = Vector((0, 0, 1)).cross(n).normalized()
    at = lambda u, v, d: p + across * u * size + Vector((0, 0, v * size)) + n * d * size
    for k in (-1, 1):
        tip = [at(k * 1.0, .55, .05), at(k * 1.0, -.45, .05)]
        ridge = at(k * .62, .05, .42)
        root = [at(k * .05, .14, .12), at(k * .05, -.14, .12)]
        for tri in ((root[0], ridge, tip[0]), (tip[0], ridge, tip[1]), (tip[1], ridge, root[1]), (root[1], ridge, root[0])):
            oriented(tri, n, 'ribbon')
        oriented([root[0], tip[0], tip[1], root[1]], -n, 'ribbon')
        tail = [at(k * .02, -.10, .10), at(k * .34, -.14, .10), at(k * .72, -1.25, .10), at(k * .42, -1.10, .10), at(k * .24, -1.35, .10)]
        oriented(tail, n, 'ribbon')
        oriented([q - n * .04 * size for q in tail], -n, 'ribbon')
    for a, b in (((-.16, -.18), (.16, .18)),):
        oriented([at(a[0], a[1], .30), at(b[0], a[1], .30), at(b[0], b[1], .30), at(a[0], b[1], .30)], n, 'ribbon')


def wreath(x, z, inner, outer, sides=14):
    """Ring of fir round the headlight."""
    mid, half = (inner + outer) / 2, (outer - inner) / 2
    profile = [(inner, .00), (mid - half * .3, .085), (mid + half * .5, .075), (outer, .00)]
    angles = [2 * math.pi * i / sides for i in range(sides)]
    pic = lambda r, a: uv('wreath', .5 + .47 * r / outer * math.cos(a), .5 + .47 * r / outer * math.sin(a))
    for (r0, d0), (r1, d1) in zip(profile, profile[1:]):
        for i in range(sides):
            a, b = angles[i], angles[(i + 1) % sides]
            oriented([(x + d0, r0 * math.cos(a), z + r0 * math.sin(a)), (x + d1, r1 * math.cos(a), z + r1 * math.sin(a)),
                      (x + d1, r1 * math.cos(b), z + r1 * math.sin(b)), (x + d0, r0 * math.cos(b), z + r0 * math.sin(b))],
                     (1, 0, 0), [pic(r0, a), pic(r1, a), pic(r1, b), pic(r0, b)])


def star(p, r):
    """Five-pointed star with a raised centre on both sides."""
    p = Vector(p)
    tips = [p + Vector((0, math.sin(a), math.cos(a))) * (r if i % 2 == 0 else r * .42)
            for i, a in enumerate(math.pi * i / 5 for i in range(10))]
    for k in (-1, 1):
        for i in range(10):
            oriented([p + Vector((k * r * .3, 0, 0)), tips[i], tips[(i + 1) % 10]], (k, 0, 0),
                     [uv('gold', .5, .95), uv('gold', .3, .5), uv('gold', .7, .7)])


def decoration_half(front):
    # Garland along the roof edge, hanging in a swag over every window.
    r, y, hung, low = .062, -(HALF_W + .072), EAVE + .03, EAVE - .085
    pitch = 2 * SALOON / 4
    path = [(-SALOON - .30, y, hung - .05)]
    for i in range(5):
        x = -SALOON + i * pitch
        path.append((x, y, hung))
        if i < 4:
            path += [(x + pitch * .3, y, low), (x + pitch * .7, y, low)]
    path.append((SALOON + .38, y, low + .02))
    for p, z in zip([(DOOR + .10, -1.105), *offset(EAVE_END, .055)[:-1]], (hung, low + .03, hung - .01, low + .03, low + .03, hung - .01)):
        path.append((*p, z))
    rope(path, r)
    for i in range(4):
        x = -SALOON + (i + .5) * pitch
        bauble((x, y - .005, low - .075), .066, 'ribbon' if i % 2 else 'gold')
    for i in range(5):
        bow((-SALOON + i * pitch, y - .03, hung - .03), (0, -1, 0), .13)
    for k in (-1, 1):
        bow((DOOR + .92, k * .90, hung - .03), (.62, k * .78, 0), .13)
    # Wreath with a bow round the headlight.
    wreath(NOSE - .005, LAMP, .24, .37)
    bow((NOSE + .075, 0, .72), (1, 0, 0), .15)
    if front:
        star((NOSE - .19, 0, 3.44), .15)


car()
first = len(verts)
both_halves(decoration_half)

# --------------------------------------------------------------------------------------------
co = np.array(verts, np.float32)
low, high = co[:first].min(axis=0), co[:first].max(axis=0)
# The plugin takes the collider and the resting height from the car, so the decoration has to stay inside its box.
excess = np.maximum(low - co[first:].min(axis=0), co[first:].max(axis=0) - high).max()
assert excess < .001, f'The decoration sticks out of the car by {excess:.3f} m.'
scale = LENGTH / (high[0] - low[0])
shift = np.array([(low[0] + high[0]) / 2, 0, low[2]])      # centred, wheels on z = 0


def part_mesh(name, keep):
    """One rigid mesh per part, both in the coordinates of the whole car."""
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
    mesh.set_sharp_from_angle(angle=math.radians(33 if name == ID else 80))
    mesh.update()
    return mesh


meshes = [part_mesh(ID, lambda i: i < first), part_mesh(f'{ID}Decoration', lambda i: i >= first)]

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
objects = []
for mesh in meshes:
    mesh.materials.append(mat)
    objects.append(bpy.data.objects.new(mesh.name, mesh))
    bpy.context.scene.collection.objects.link(objects[-1])


# Anchors, exported in the FBX as empties. The Unity builder puts real HDRP lights there; the Blender lights
# are only a preview. The headlight shines from its anchor to the target.
def to_model(x, y, z):
    return Vector((np.array((x, y, z)) - shift) * scale)


TARGET = (NOSE + 2.2, 0, .85)
for name, spot, energy in (('LightHeadlight', (NOSE + .15, 0, LAMP), .35), ('LightHeadlightTarget', TARGET, 0),
                           ('LightSaloon', (0, 0, 2.20), .035), ('LightPlatform', (DOOR + .35, 0, 2.45), .012)):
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
            preview.rotation_euler = (to_model(*TARGET) - anchor.location).to_track_quat('-Z', 'Y').to_euler()
        bpy.context.scene.collection.objects.link(preview)

counts = []
for mesh in meshes:
    mesh.calc_loop_triangles()
    assert len(mesh.uv_layers) == 1 and len(mesh.materials) == 1
    counts.append(len(mesh.loop_triangles))
dims = tuple(round(float(v), 4) for v in (high - low) * scale)
if not CHRISTMAS:
    # The exporter needs both parts visible; the plugin hides the decoration in the everyday look.
    bpy.ops.wm.save_as_mainfile(filepath=str(art / f'{ID}.blend'))

def add_badge(path):
    """Put the fir sprig into the empty upper right corner of the icon."""
    size, right, top = 78, 8, 8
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
    objects[1].hide_render = not CHRISTMAS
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
    bpy.ops.object.camera_add(location=(1.05, -1.05, .72))
    camera = bpy.context.object
    camera.rotation_euler = (Vector((0, 0, .118)) - camera.location).to_track_quat('-Z', 'Y').to_euler()
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = .50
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
print('RINGHOFFER240_COMPLETE look=', args.look, 'tris=', counts, 'dimensions=', dims, 'scale=', round(scale, 5))
assert counts[0] < MAX_TRIANGLES and counts[1] < MAX_DECORATION, counts
