"""Generate Prague lubricating tram 5572 "Mazačka" in two looks: meshes, 512 px atlases, .blend files and icons.

  Mazacka           everyday orange service livery with the water tank on the flatbed
  MazackaChristmas  winter market wrap, light nets, and the golden skyline, waves and angel on the flatbed

Run with Blender --background --python scripts/Create-Mazacka.py -- --project-root .
Then export both FBX files with scripts/Export-Edited-Model.py. Use --model <ID> for one look and --skip-icon
for a quicker geometry iteration.

Everything is modelled in real metres (x forwards, y left, z above the rail) and scaled by one fixed factor, so
both looks share the size, the origin and therefore the grip. The vehicle is a Tatra T3 rebuilt as a flatbed:
  body 14.0 x 2.5 m, roof 3.05 m, bogie centres 6.4 m, bogie wheelbase 1.9 m, wheels 0.70 m
Positions of doors, windows, panels and the tank were measured from side photographs.
Paint, metal, bogies, the winter market and the "Veselé Vánoce" lettering are generated images in
Art/Source/Mazacka; stripes, numbers, signs and every bulb are painted here.
Empties named Light* mark where the Unity builder places real lights.
"""
import argparse
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

IDS = ('Mazacka', 'MazackaChristmas')
parser = argparse.ArgumentParser()
parser.add_argument('--project-root', default='.')
parser.add_argument('--model', choices=IDS)
parser.add_argument('--skip-icon', action='store_true')
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
root = Path(args.project_root).resolve()
art = root / 'Art'
source = art / 'Source/Mazacka'
models = root / 'Assets/MoreScrapItems/Models'
textures = root / 'Assets/MoreScrapItems/Textures'

SCALE = .0415         # as wide in the hand as the Ringhoffer 2172, so its finger pose fits
SIZE, SS = 512, 4     # atlas size and supersampling factor
MAX_TRIANGLES = 4500

# --------------------------------------------------------------------------------------------
# Real dimensions.
SIDE_X, TAPER = 6.5, 5.1                 # end of the flat sides, start of the tapered ends
CAB = .84                                # rear wall of the closed part
Z_SKIRT, Z_ARCH, Z_MID, Z_BELT = .36, .62, .80, 1.62
Z_BED, Z_FLOOR, Z_EAVE = 1.80, 1.02, 2.60
FRONT_BOGIE, REAR_BOGIE = 3.75, -2.65
# Rounded end, right-hand half first, from the side to the other side.
NOSE = [(6.5, -1.08), (6.71, -.96), (6.86, -.76), (6.96, -.42), (7.0, 0), (6.96, .42), (6.86, .76), (6.71, .96), (6.5, 1.08)]
SIDE_Z0, SIDE_Z1, UPPER_Z1 = .30, 1.80, 2.66
NOSE_Z0, NOSE_Z1 = .33, 1.72
WIN0, WIN1 = 1.70, 2.50


def path_length(points):
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))


NOSE_LENGTH = path_length(NOSE)
NOSE_S = [path_length(NOSE[:i + 1]) / NOSE_LENGTH for i in range(len(NOSE))]

# --------------------------------------------------------------------------------------------
# Atlas layout in final pixels: x, y from the top-left, width, height. Both looks share it.
regions = {
    'side_r': (4, 4, 504, 60), 'side_l': (4, 72, 504, 60),
    'upper_r': (4, 140, 216, 44), 'upper_l': (4, 192, 216, 44),
    'front': (228, 140, 150, 64), 'rear': (228, 212, 150, 64),
    'roof': (4, 244, 216, 68), 'visor': (228, 284, 150, 28),
    'door': (386, 140, 44, 118), 'msign': (438, 140, 66, 44), 'tank_end': (438, 192, 64, 64),
    'tank': (386, 266, 122, 46),
    'bogie': (4, 320, 150, 38), 'lit_cream': (162, 320, 50, 40), 'lit_floor': (220, 320, 50, 40),
    'seat': (278, 320, 30, 40), 'dark': (316, 320, 24, 40), 'iron': (348, 320, 50, 40),
    'alu': (406, 320, 50, 40), 'mesh': (464, 320, 44, 40),
    'bulkhead': (4, 368, 104, 80), 'bed': (116, 368, 110, 60), 'checker': (234, 368, 60, 40),
    'wheel': (302, 368, 44, 44), 'lens': (354, 368, 36, 36), 'beacon': (398, 368, 24, 30),
    'red': (430, 368, 24, 30), 'rubber': (462, 368, 20, 30), 'yellow': (490, 368, 18, 30),
    'body': (234, 416, 60, 32), 'bumper': (302, 420, 100, 14), 'pane': (410, 406, 98, 42),
    'gold': (4, 456, 40, 50), 'gold_tip': (52, 456, 40, 50), 'angel': (100, 456, 70, 50),
    'garland': (178, 456, 150, 8), 'wave': (178, 472, 150, 8), 'warm': (178, 488, 150, 8),
    'worklamp': (336, 456, 30, 30), 'halo': (374, 456, 40, 12),
}

# --------------------------------------------------------------------------------------------
# Painting on supersampled canvases. Values are stored sRGB, as in the other atlases.
base = np.zeros((SIZE * SS, SIZE * SS, 3), np.float32)
glow = np.zeros_like(base)
C = {
    'orange': (.92, .315, .085), 'cream': (.93, .90, .81), 'number': (1., .83, .16), 'ink': (.10, .10, .11),
    'blue': (.13, .44, .70), 'black': (.045, .045, .05), 'white': (.93, .95, .97), 'red': (.75, .05, .03),
    'grey': (.60, .61, .61), 'amber': (1., .48, .05), 'seam': (.62, .19, .05),
    'cool': (.80, .95, 1.), 'gold': (1., .74, .22),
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


def bold(body, cx, cy, width, height, color, weight=.35):
    """The built-in font is thin; small numbers need more weight to survive mipmaps."""
    for dx, dy in ((-weight, 0), (weight, 0), (0, -weight), (0, weight)):
        text(body, cx + dx, cy + dy, width, height, color)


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
        px = px.mean(axis=2, keepdims=True)
        px = np.array(tint) * (1 + (px / px.mean() - 1) * strength)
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


def unrolled(name, rows):
    """Mapper for an end of the car: s runs over the unrolled nose, z upwards."""
    return mapper(name, 1., *rows)


def bulb(x, y, color, size=.62, canvas_glow=1.):
    """One LED: a white-hot core with a small coloured halo baked into both atlases."""
    r = size * 3.
    x0, x1, y0, y1 = (int(v * SS) for v in (x - r, x + r + 1, y - r, y + r + 1))
    x0, y0 = max(x0, 0), max(y0, 0)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d = np.sqrt(((xx + .5) / SS - x) ** 2 + ((yy + .5) / SS - y) ** 2)
    core = np.clip((size - d) * SS * .7, 0, 1)[..., None]
    halo = np.clip(1 - d / r, 0, 1)[..., None] ** 2
    color = np.array(color)
    b, g = base[y0:y1, x0:x1], glow[y0:y1, x0:x1]
    core, halo = core[:b.shape[0], :b.shape[1]], halo[:b.shape[0], :b.shape[1]]
    b[:] = np.maximum(b * (1 - core) + core * (color * .5 + .5), b)
    g[:] = np.maximum(g, np.clip(color * halo * .60 + (color * .35 + .65) * core, 0, 1) * canvas_glow)


def string(points, color, step=3.1, jitter=.55, size=.62):
    """Bulbs along a polyline in atlas pixels."""
    rng, carry = np.random.default_rng(int(abs(points[0][0] * 7 + points[0][1] * 13)) + 5), 0.
    for a, b in zip(points, points[1:]):
        length = math.dist(a, b)
        at = carry
        while at < length:
            t = at / max(length, 1e-6)
            jx, jy = rng.uniform(-jitter, jitter, 2)
            bulb(a[0] + (b[0] - a[0]) * t + jx, a[1] + (b[1] - a[1]) * t + jy, color, size * rng.uniform(.8, 1.15))
            at += step
        carry = at - length


def net(x0, y0, x1, y1, color, density):
    """Dense light net, brighter towards the top like the curtain on the roof edge."""
    rng = np.random.default_rng(int(x0 * 3 + y0))
    for _ in range(int((x1 - x0) * (y1 - y0) * density)):
        bulb(rng.uniform(x0 + 1, x1 - 1), rng.uniform(y0 + 1, y1 - 1), color, rng.uniform(.45, .75))


def wash(x0, y0, x1, y1, color, amount):
    """Light spilled by a dense net onto the sheet metal below it."""
    a, b, c, d = (int(round(v * SS)) for v in (y0, y1, x0, x1))
    glow[a:b, c:d] = np.maximum(glow[a:b, c:d], np.array(color) * amount)
    base[a:b, c:d] = base[a:b, c:d] * .45 + np.array(color) * .50


def outline(x0, y0, x1, y1, width, color, canvas=base):
    rect(x0, y0, x1, y0 + width, color, canvas)
    rect(x0, y1 - width, x1, y1, color, canvas)
    rect(x0, y0, x0 + width, y1, color, canvas)
    rect(x1 - width, y0, x1, y1, color, canvas)


def line(points, width, color, canvas=base):
    for a, b in zip(points, points[1:]):
        n = max(int(math.dist(a, b) * 3), 1)
        for t in np.linspace(0, 1, n + 1):
            circle(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, width / 2, color, canvas)


def market(name, x0, y0, x1, y1, copies):
    """Winter market frieze; its night sky is replaced by the pale wrap, lit stall windows glow a little."""
    left, right, top, bottom = (int(round(v * SS)) for v in (x0, x1, y0, y1))
    edges = np.linspace(left, right, copies + 1).astype(int)
    for i, (a, b) in enumerate(zip(edges, edges[1:])):
        px = resize(tex['market'][:, ::-1] if i % 2 else tex['market'], b - a, bottom - top)
        sky = np.clip(1.6 - np.abs(px - np.array((.465, .555, .625))).max(axis=2) * 7, 0, 1)
        t = np.linspace(1, 0, bottom - top)[:, None]
        sky = np.maximum(sky * np.clip(t * 3 - .6, 0, 1), np.clip(t * 14 - 13, 0, 1))[..., None]
        view = base[top:bottom, a:b]
        art_px = np.clip((px - .5) * 1.12 + .5, 0, 1)
        view[:] = art_px * (1 - sky) + view * sky
        lit = np.clip((px[..., 0] - px[..., 2] - .20) * 5, 0, 1)[..., None] * (1 - sky)
        glow[top:bottom, a:b] = np.maximum(glow[top:bottom, a:b], lit * px * np.array((.85, .6, .3)))


def logo(cx, cy, r, color):
    """Prague transport company roundel, reduced to the ring and its S-shaped arrow."""
    for a in np.linspace(0, 2 * math.pi, 60):
        circle(cx + r * math.cos(a), cy + r * math.sin(a), r * .13, color)
    line([(cx - r * .9, cy + r * .25), (cx - r * .2, cy + r * .3), (cx + r * .2, cy - r * .3), (cx + r * .9, cy - r * .25)], r * .28, color)


def paint_body_orange():
    paint = tex['paint_orange']
    for name in ('side_r', 'side_l', 'upper_r', 'upper_l', 'front', 'rear', 'visor', 'body', 'tank', 'tank_end',
                 'bulkhead', 'door'):
        fill(name, paint, C['orange'], .75, crop=(0, 0, 1, .7))
    for name, sign in (('side_r', 1), ('side_l', -1)):
        X0, Z = mapper(name, 2 * SIDE_X, SIDE_Z0, SIDE_Z1)
        X = (lambda x, s=sign: X0(SIDE_X + s * x))      # both sides read left to right from outside
        x, y, w, h = regions[name]
        for z0, z1 in ((1.20, 1.38), (.74, .92)):
            rect(x, Z(z1), x + w, Z(z0), C['cream'])
        # Panel joints of the fold-down flatbed boards and the closed cargo compartment.
        for at in (-5.0, -3.9, -1.0, CAB - .02):
            rect(X(at) - .25, Z(1.8), X(at) + .25, Z(.80), C['seam'])
        rect(X(-5.0), Z(1.12), X(CAB), Z(1.09), C['seam'])
        bold('5572', X(4.35 if sign > 0 else 4.6), Z(1.49), 17, 6.6, C['number'])
        logo(X(4.35 if sign > 0 else 4.6), Z(1.06), 3.6, C['cream'])
        circle(X(-4.45), Z(1.06), 3.4, C['cream'])
        circle(X(-4.45), Z(1.06), 1.8, (.55, .20, .12))
        if sign > 0:
            for at in (1.75, 2.42):
                rect(X(at) - .25, Z(1.8), X(at) + .25, Z(.95), C['seam'])
            rect(X(-5.9), Z(.88), X(-5.35), Z(.42), C['black'])
        else:
            for at in (.1, .55):
                rect(X(at), Z(1.60), X(at + .38), Z(1.18), C['black'])
                for i in range(5):
                    rect(X(at), Z(1.57 - i * .08), X(at + .38), Z(1.54 - i * .08), C['cream'])
        rect(X(-6.42) - 1, Z(1.35), X(-6.42) + 1, Z(1.12), C['red'])
        weather(name, paint, .35)
        shade(name, 1, .72, .16)
    for name in ('upper_r', 'upper_l'):
        x, y, w, h = regions[name]
        rect(x, y, x + w, y + 1.2, (.40, .38, .36))
    X, Z = mapper('upper_r', SIDE_X - CAB, Z_BELT, UPPER_Z1)
    for at in (1.75, 2.42):
        rect(X(at - CAB) - .25, Z(2.56), X(at - CAB) + .25, Z(1.62), C['seam'])
    rect(X(.88), Z(2.52), X(1.58), Z(2.50), C['seam'])
    for name in ('front', 'rear'):
        x, y, w, h = regions[name]
        X, Z = unrolled(name, (NOSE_Z0, NOSE_Z1))
        rect(x, Z(1.38), x + w, Z(1.20), C['cream'])
        rect(x, Z(.92), x + w, Z(.86), C['cream'])
        bold('5572', x + w / 2, Z(1.04), 22, 7.5, C['number'])
        outline(x + w / 2 - 14, Z(1.60), x + w / 2 + 14, Z(1.44), .4, C['seam'])
        paint_signals(name, x, w, Z)
        weather(name, paint, .3)
    paint_door(C['orange'])
    # Tank: white waistline and the two yellow retaining bands.
    x, y, w, h = regions['tank']
    rect(x, y + h * .46, x + w, y + h * .58, C['cream'])
    for u in (.16, .84):
        rect(x + w * u - 2, y, x + w * u + 2, y + h, (.80, .66, .18))
    weather('tank', paint, .4)
    shade('tank', 1.05, .60, .5)
    x, y, w, h = regions['tank_end']
    rect(x, y + h * .47, x + w, y + h * .59, C['cream'])
    shade('tank_end', 1, .7, .5)
    x, y, w, h = regions['bulkhead']
    outline(x + w * .36, y + h * .30, x + w * .64, y + h, .5, C['seam'])
    shade('bulkhead', .9, .62, .4)
    paint_roof(C['orange'])
    x, y, w, h = regions['msign']
    rect(x, y, x + w, y + h, C['blue'])
    outline(x, y, x + w, y + h, 1.2, (.80, .84, .86))
    bold('M', x + w / 2, y + 16, 25, 20, C['white'])
    text('MAZACÍ VŮZ', x + w / 2, y + 35, 52, 8, C['white'])
    glow_from_base('msign', .22)
    bumper((.90, .88, .82), (.35, .13, .08))


def paint_signals(name, x, w, Z):
    """Turn signals on the front corners, tail lights on the rear ones."""
    for s in (.115, .885):
        cx = x + w * s
        if name == 'front':
            rect(cx - 1.7, Z(1.17), cx + 1.7, Z(1.03), C['amber'])
            rect(cx - 1.7, Z(1.03), cx + 1.7, Z(.94), (.95, .93, .82))
            rect(cx - 1.7, Z(1.17), cx + 1.7, Z(1.03), (.55, .22, .02), glow)
        else:
            rect(cx - 1.7, Z(1.34), cx + 1.7, Z(1.19), C['amber'])
            rect(cx - 1.7, Z(1.19), cx + 1.7, Z(1.03), C['red'])
            rect(cx - 1.7, Z(1.19), cx + 1.7, Z(1.03), (1., .06, .02), glow)
    if name == 'rear':
        for s, color in ((.33, (.35, .06, .05)), (.5, (.75, .76, .72)), (.67, (.35, .06, .05))):
            rect(x + w * s - 4, Z(.955), x + w * s + 4, Z(.90), color)


def paint_door(color):
    x, y, w, h = regions['door']
    for leaf in (0, 1):
        x0 = x + leaf * w / 2
        outline(x0, y, x0 + w / 2, y + h, .5, C['seam'] if not christmas else (.55, .58, .62))
        for v0, v1 in ((.05, .43), (.49, .86)):
            rect(x0 + 4.5, y + h * v0, x0 + w / 2 - 4.5, y + h * v1, C['black'])
            rect(x0 + 5.5, y + h * v0 + 1, x0 + w / 2 - 5.5, y + h * v1 - 1, (.17, .16, .14))
            rect(x0 + 5.5, y + h * v0 + 1, x0 + w / 2 - 5.5, y + h * v1 - 1, (.26, .20, .12), glow)
    shade('door', .8, .8, .05)


def paint_roof(front_color):
    """Grey sheet with a painted front cap; v runs from the eave to the ridge."""
    fill('roof', tex['roof_metal'], C['grey'], .55, crop=(0, 0, 1, .55))
    x, y, w, h = regions['roof']
    split = x + w * (5.2 - CAB) / (7.0 - CAB)
    x0, x1, y0, y1 = (int(v * SS) for v in (split, x + w, y, y + h))
    px = resize(tex['paint_orange'], x1 - x0, y1 - y0).mean(axis=2, keepdims=True)
    front = np.array(front_color) * (1 + (px / px.mean() - 1) * .5)
    base[y0:y1, x0:x1] = np.clip(front, 0, 1)
    rect(x, y + h * .86, x + w, y + h, front_color)
    rect(x, y + h * .85, x + w, y + h * .87, tuple(v * .6 for v in front_color))


def bumper(light, dark):
    x, y, w, h = regions['bumper']
    rect(x, y, x + w, y + h, light)
    for v in (.18, .62):
        rect(x, y + h * v, x + w, y + h * (v + .13), dark)


def glow_from_base(name, amount):
    x0, y0, x1, y1 = px_box(name)
    glow[y0:y1, x0:x1] = np.maximum(glow[y0:y1, x0:x1], base[y0:y1, x0:x1] * amount)


def paint_body_christmas():
    wrap, white = tex['snow_white'], (.90, .925, .95)
    for name in ('side_r', 'side_l', 'upper_r', 'upper_l', 'front', 'rear', 'visor', 'body', 'tank', 'tank_end',
                 'bulkhead', 'door'):
        fill(name, wrap, white, 1.)
    cool, warm = C['cool'], C['gold']
    for name, sign in (('side_r', 1), ('side_l', -1)):
        X0, Z = mapper(name, 2 * SIDE_X, SIDE_Z0, SIDE_Z1)
        X = (lambda x, s=sign: X0(SIDE_X + s * x))
        x, y, w, h = regions[name]
        market(name, x, Z(1.70), x + w, Z(.66), 3)
        rng = np.random.default_rng(3)
        for _ in range(26):     # frost ferns on the pale skirt
            cx, cy, r = x + rng.uniform(6, w - 6), Z(rng.uniform(.42, .60)), rng.uniform(1.6, 3)
            for a in range(3):
                dx, dy = r * math.cos(a * math.pi / 3), r * math.sin(a * math.pi / 3)
                line([(cx - dx, cy - dy), (cx + dx, cy + dy)], .45, (.72, .80, .88))
        at = 4.35 if sign > 0 else 4.6
        rect(X(at) - 10, Z(1.62), X(at) + 10, Z(1.40), C['white'])
        bold('5572', X(at), Z(1.51), 17, 6.4, C['ink'])
        rect(X(at) - 5, Z(1.38), X(at) + 5, Z(1.14), C['white'])
        logo(X(at), Z(1.26), 3.5, C['ink'])
        if sign > 0:
            rect(X(-5.9), Z(.88), X(-5.35), Z(.42), C['black'])
        else:
            for a in (.1, .55):
                rect(X(a), Z(1.60), X(a + .38), Z(1.18), (.35, .30, .27))
                for i in range(5):
                    rect(X(a), Z(1.57 - i * .08), X(a + .38), Z(1.54 - i * .08), (.80, .78, .74))
        shade(name, 1, .85, .10)
        string([(X(CAB), Z(1.60)), (X(6.5), Z(1.60))], cool, 2.7)
        string([(X(-6.5), Z(1.76)), (X(CAB), Z(1.76))], cool, 2.5)
        string([(X(-6.4), Z(1.72)), (X(-6.4), Z(.72))], cool, 2.6)
        string([(X(5.98), Z(1.60)), (X(5.98), Z(.74))], cool, 2.6)
    # Light strings around every window and up the posts.
    for name, cells, sign in (('upper_r', RIGHT_CELLS, 1), ('upper_l', LEFT_CELLS, -1)):
        x, y, w, h = regions[name]
        X0, Z = mapper(name, SIDE_X - CAB, Z_BELT, UPPER_Z1)
        X = (lambda v: X0(v - CAB)) if sign > 0 else (lambda v: X0(SIDE_X - v))
        for a, b in cells:
            string([(X(a + .04), Z(1.65)), (X(a + .04), Z(2.56)), (X(b - .04), Z(2.56)), (X(b - .04), Z(1.65))], cool, 2.7)
        string([(X(CAB + .06), Z(1.665)), (X(SIDE_X - .06), Z(1.665))], cool, 2.7)
        string([(X(CAB + .05), Z(1.66)), (X(CAB + .05), Z(2.6))], cool, 2.3)
        if sign > 0:            # snow castle printed on the closed compartment
            towers(X(1.0), Z(1.64), 48, 26)
    for name in ('front', 'rear'):
        x, y, w, h = regions[name]
        X, Z = unrolled(name, (NOSE_Z0, NOSE_Z1))
        market(name, x, Z(1.40), x + w, Z(.74), 1)
        for s in (.20, .80, .13, .87):
            fir(X(s), Z(.76), 15 if s in (.13, .87) else 12, 21 if s in (.20, .80) else 15)
        rect(X(.5) - 24, Z(1.62), X(.5) + 24, Z(1.38), (.88, .90, .92))
        decal('vesele_vanoce', X(.5), Z(1.49), 50, 13, .9)
        rect(X(.5) - 12.5, Z(1.13), X(.5) + 12.5, Z(.93), C['white'])
        bold('5572', X(.5), Z(1.03), 20, 6.6, C['ink'])
        paint_signals(name, x, w, Z)
        s0, s1 = .285, .715
        string([(X(s0), Z(1.65)), (X(s1), Z(1.65)), (X(s1), Z(1.34)), (X(s0), Z(1.34)), (X(s0), Z(1.65))], warm, 2.4)
        string([(X(0), Z(1.65)), (X(s0), Z(1.65))], cool, 2.4)
        string([(X(s1), Z(1.65)), (X(1), Z(1.65))], cool, 2.4)
        string([(X(0) + 1.5, Z(1.65)), (X(0) + 1.5, Z(.70))], cool, 2.4)
        string([(X(1) - 1.5, Z(1.65)), (X(1) - 1.5, Z(.70))], cool, 2.4)
        string([(X(0), Z(.89)), (X(1), Z(.89))], cool, 2.2)
    paint_door(white)
    x, y, w, h = regions['door']
    string([(x + 1.5, y + 2), (x + 1.5, y + h * .9)], cool, 2.7)
    string([(x + w - 1.5, y + 2), (x + w - 1.5, y + h * .9)], cool, 2.7)
    x, y, w, h = regions['bulkhead']
    for cx, cy, r in ((.5, .42, 13), (.3, .72, 7), (.72, .70, 8)):
        snowflake(x + w * cx, y + h * cy, r)
    for u in (.04, .14, .24, .76, .86, .96):
        string([(x + w * u, y + h * .30), (x + w * u, y + h * .98)], cool, 2.7)
    string([(x + 3, y + h * .3), (x + w * .15, y + h * .12), (x + w * .5, y + 3), (x + w * .85, y + h * .12), (x + w - 3, y + h * .3)], cool, 2.)
    paint_roof(white)
    x, y, w, h = regions['roof']
    wash(x, y + h * .42, x + w, y + h, cool, .42)
    net(x, y + h * .42, x + w, y + h, cool, .21)
    x, y, w, h = regions['visor']
    wash(x, y, x + w, y + h, cool, .42)
    net(x, y, x + w, y + h, cool, .24)
    x, y, w, h = regions['msign']
    rect(x, y, x + w, y + h, (.10, .11, .16))
    bold('M', x + w / 2, y + 16, 25, 20, (1., .55, .16))
    text('MAZACÍ VŮZ', x + w / 2, y + 35, 52, 8, (1., .55, .16))
    glow_from_base('msign', .55)
    bumper((.86, .87, .88), (.42, .20, .15))
    x, y, w, h = regions['bumper']
    string([(x, y + h * .3), (x + w, y + h * .3)], cool, 2.1, 1.2)
    string([(x, y + h * .75), (x + w, y + h * .75)], cool, 2.4, 1.2)
    # Frosted panes with snowy towers behind the wrapped windows.
    fill('pane', wrap, (.66, .70, .77), 1.)
    x, y, w, h = regions['pane']
    towers(x + 4, y + h - 1, w * .45, h * .72)
    towers(x + w * .52, y + h - 1, w * .42, h * .58)
    glow_from_base('pane', .34)
    # The wrap is lit by its own light strings, so the printed market stays readable in the dark.
    for name in ('side_r', 'side_l', 'upper_r', 'upper_l', 'front', 'rear', 'bulkhead', 'door', 'visor', 'body'):
        x0, y0, x1, y1 = px_box(name)
        glow[y0:y1, x0:x1] = np.maximum(glow[y0:y1, x0:x1], base[y0:y1, x0:x1] * np.array((.20, .245, .29)))
    paint_golden_lights()


def towers(x, y, w, h):
    """Small snowy Prague towers standing on y, drawn upwards."""
    body, snow = (.34, .33, .42), (.93, .95, .98)
    for u, tall, wide in ((.10, .62, .12), (.34, 1., .17), (.58, .70, .14), (.84, .88, .15)):
        cx, tw, th = x + u * w, wide * w / 2, tall * h
        rect(cx - tw, y - th * .62, cx + tw, y, body)
        for i in range(int(th * .38 * 2)):
            t = i / (th * .38 * 2)
            rect(cx - tw * (1 - t), y - th * (.62 + .38 * t) - .5, cx + tw * (1 - t), y - th * (.62 + .38 * t), body)
        rect(cx - tw * 1.15, y - th * .64, cx + tw * 1.15, y - th * .60, snow)
        rect(cx - .5, y - th * .42, cx + .5, y - th * .28, (.98, .75, .32))
    rect(x, y - 1.5, x + w, y, snow)


def fir(cx, y, w, h):
    for i in range(4):
        top, half = y - h * (1 - i * .20), w * (.22 + .13 * i) / 1.2
        for k in range(14):
            t = k / 13
            yy = top + h * .34 * t
            rect(cx - half * t, yy, cx + half * t, yy + h * .03 + .2, (.13, .30, .38) if t < .75 else (.86, .93, .97))


def snowflake(cx, cy, r):
    ink = (.62, .74, .86)
    for a in range(6):
        dx, dy = math.cos(a * math.pi / 3 + .26), math.sin(a * math.pi / 3 + .26)
        line([(cx, cy), (cx + dx * r, cy + dy * r)], .9, ink)
        for side in (-1, 1):
            bx, by = cx + dx * r * .62, cy + dy * r * .62
            q = a * math.pi / 3 + .26 + side * .8
            line([(bx, by), (bx + math.cos(q) * r * .32, by + math.sin(q) * r * .32)], .8, ink)


def paint_golden_lights():
    """Rope lights: bright outlines over dark lattice, so solid low-poly parts read as wire frames."""
    amber, rope = (.44, .26, .06), (1., .80, .30)
    lit, inner = (1., .66, .17), (.62, .34, .06)

    def rope_line(points, width, strong=True):
        line(points, width + .8, (.85, .52, .12))
        line(points, width, rope if strong else (.90, .60, .18))
        line(points, width + .8, inner, glow)
        line(points, width, lit if strong else inner, glow)

    for name in ('gold', 'gold_tip'):
        x, y, w, h = regions[name]
        rect(x, y, x + w, y + h, amber)
        rect(x, y, x + w, y + h, (.24, .115, .015), glow)
    x, y, w, h = regions['gold']
    for i in range(3):
        a, b = y + h * i / 3, y + h * (i + 1) / 3
        rope_line([(x + 3, a), (x + w - 3, b)], .9, False)
        rope_line([(x + w - 3, a), (x + 3, b)], .9, False)
    rope_line([(x + 2, y + 2), (x + w - 2, y + 2), (x + w - 2, y + h - 2), (x + 2, y + h - 2), (x + 2, y + 2)], 3)
    x, y, w, h = regions['gold_tip']
    rope_line([(x + 6, y + h * .72), (x + w - 6, y + h * .72)], .9, False)
    rope_line([(x + 12, y + h * .45), (x + w - 12, y + h * .45)], .9, False)
    rope_line([(x + 2, y + h - 2), (x + w / 2, y + 2), (x + w - 2, y + h - 2), (x + 2, y + h - 2)], 3.4)
    # Angel: fine golden mesh over a pale dress.
    x, y, w, h = regions['angel']
    rect(x, y, x + w, y + h, (.86, .62, .25))
    rect(x, y, x + w, y + h, (.70, .42, .11), glow)
    for i in range(-10, 24):
        line([(x + max(i * 5, 0), y + max(-i * 5, 0) * 1.), (min(x + i * 5 + h, x + w - .3), y + min(h - .3, w - i * 5 - .3))], .7, (1., .90, .62)) if i * 5 < w - 2 and i * 5 + h > 2 else None
    net(x, y, x + w, y + h, (1., .84, .48), .06)
    for name, color, dark in (('garland', C['cool'], (.55, .68, .76)), ('wave', (.92, .97, 1.), (.72, .80, .88)),
                              ('warm', C['gold'], (.62, .42, .14))):
        x, y, w, h = regions[name]
        rect(x, y, x + w, y + h, dark)
        rect(x, y, x + w, y + h, tuple(v * (.85 if name == 'wave' else .55) for v in color), glow)
        for v in (.3, .7):
            string([(x + 1, y + h * v), (x + w - 1, y + h * v)], color, 2.3, 1.)
    x, y, w, h = regions['halo']
    rect(x, y, x + w, y + h, (1., .93, .70))
    rect(x, y, x + w, y + h, (1., .82, .45), glow)


def paint_common():
    """Everything that does not change with the season."""
    fill('lit_cream', tex['snow_white'], (.91, .87, .76), .4, warm=(.46, .37, .24))
    fill('lit_floor', tex['bed_steel'], (.30, .27, .24), .5, warm=(.25, .20, .13))
    fill('seat', tex['paint_orange'], (.62, .07, .05), .4, warm=(.35, .26, .18))
    fill('dark', tex['bed_steel'], (.06, .055, .052), .5)
    fill('iron', tex['bed_steel'], (.16, .14, .125), .7)
    fill('alu', tex['roof_metal'], (.62, .62, .60), .5, (0, 0, 1, .5))
    fill('checker', tex['checker'], (.62, .63, .64), 1.6, (0, 0, .42, .28))
    fill('bed', tex['bed_steel'], (.50, .50, .49), .8)
    fill('rubber', tex['bed_steel'], (.075, .072, .072), .4)
    fill('yellow', tex['paint_orange'], (.90, .64, .07), .6)
    x, y, w, h = regions['mesh']
    rect(x, y, x + w, y + h, (.05, .048, .045))
    for i in range(11):
        rect(x + i * 4, y, x + i * 4 + 1.2, y + h, (.17, .16, .15))
    outline(x, y, x + w, y + h, 2.4, (.42, .41, .39))
    fill('bogie', tex['bogie'])
    x0, y0, x1, y1 = px_box('bogie')
    base[y0:y1, x0:x1] = np.clip(base[y0:y1, x0:x1] * 1.35, 0, 1)
    x, y, w, h = regions['wheel']
    cx, cy = x + w / 2, y + h / 2
    rect(x, y, x + w, y + h, (.36, .31, .27))
    for r, color in ((20, (.23, .18, .145)), (17.5, (.34, .27, .21)), (10, (.25, .195, .155)), (6, (.40, .33, .27)), (2.5, (.15, .12, .10))):
        circle(cx, cy, r, color)
    for i in range(6):
        circle(cx + 13.5 * math.cos(i * math.pi / 3), cy + 13.5 * math.sin(i * math.pi / 3), 1.5, (.13, .10, .08))
    for name, rings in (('lens', ((17, (.70, .70, .68), (.20, .18, .13)), (14.5, (.86, .84, .74), (.62, .54, .38)),
                                  (9, (1., .98, .88), (1., .94, .76)))),
                        ('worklamp', ((14, (.55, .56, .56), (0, 0, 0)), (11.5, (.80, .81, .80), (.16, .15, .12)),
                                      (4, (.95, .95, .90), (.30, .28, .22))))):
        x, y, w, h = regions[name]
        rect(x, y, x + w, y + h, (.45, .45, .44))
        for r, color, light in rings:
            circle(x + w / 2, y + h / 2, r, color)
            circle(x + w / 2, y + h / 2, r, light, glow)
    for name, color, light in (('beacon', C['amber'], (.95, .36, .03)), ('red', C['red'], (.80, .04, .02))):
        x, y, w, h = regions[name]
        rect(x, y, x + w, y + h, color)
        rect(x + w * .3, y + 2, x + w * .45, y + h - 2, (1., .82, .5) if name == 'beacon' else (1., .4, .3))
        rect(x, y, x + w, y + h, light, glow)


def bleed():
    """Repeat region edges outwards so mipmaps never mix neighbours."""
    for x, y, w, h in regions.values():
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


# --------------------------------------------------------------------------------------------
# Geometry helpers. Faces are wound counter-clockwise seen from outside.
verts, faces, face_uvs = [], [], []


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
    start = len(verts)
    verts.extend(tuple(p) for p in points)
    faces.append(range(start, start + len(points)))
    face_uvs.append(uvs)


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


# --------------------------------------------------------------------------------------------
# Body surface. Everything on the shell goes through shell(), so taper, lean and rake stay consistent.
RIGHT_CELLS = [(2.45, 3.77), (3.77, 5.10), (5.10, 5.95)]
LEFT_CELLS = [(CAB, 2.25), (2.25, 3.67), (3.67, 5.10), (5.10, 6.50)]
HALF = ((.33, 1.17), (.80, 1.245), (1.62, 1.25), (1.80, 1.25), (2.60, 1.175), (2.74, 1.13), (3.05, 1.10))
RAKE_FRONT = ((.33, -.24), (.72, -.03), (1.10, 0), (1.72, -.07), (2.50, -.43), (2.60, -.42), (3.05, -.55))
RAKE_REAR = ((.33, -.24), (.72, -.03), (1.10, 0), (1.80, -.05))


def lerp(table, z):
    return float(np.interp(z, *zip(*table)))


def plan(x):
    """Half width of the side at x, before the vertical profile."""
    return float(np.interp(abs(x), (TAPER, SIDE_X), (1.25, 1.08)))


def shell(x, y, z, d=0.):
    """Point of the body shell; d pushes it inwards."""
    k = min(max((abs(x) - 6.35) / .65, 0), 1)
    rake = lerp(RAKE_FRONT if x > 0 else RAKE_REAR, z) * k
    y *= lerp(HALF, z) / 1.25
    if d:
        n = Vector((max(abs(x) - 6.0, 0) * math.copysign(1, x), y, 0)).normalized()
        x, y = x - n.x * d, y - n.y * d
    return Vector((x + rake * math.copysign(1, x), y, z))


def side(sign, x, z, d=0.):
    """Point on the flat side: sign -1 is the right-hand side with the door, +1 the left."""
    return shell(x, sign * plan(x), z, d)


def side_uv(sign, name, x, z):
    if name.startswith('side'):
        u, v = (x + SIDE_X) / (2 * SIDE_X), (z - SIDE_Z0) / (SIDE_Z1 - SIDE_Z0)
    else:
        u, v = (x - CAB) / (SIDE_X - CAB), (z - Z_BELT) / (UPPER_Z1 - Z_BELT)
    return uv(name, u if sign < 0 else 1 - u, v)


def side_poly(sign, points, skin, d=0., inside=False):
    """Face on a side wall from (x, z) points given counter-clockwise for the right-hand side."""
    region = f'{skin}_{"r" if sign < 0 else "l"}' if skin in ('side', 'upper') else None
    pts = [side(sign, x, z, d) for x, z in points]
    uvs = [side_uv(sign, region, x, z) for x, z in points] if region else None
    if (sign > 0) != inside:
        pts, uvs = pts[::-1], uvs[::-1] if uvs else None
    face(pts, uvs or skin)


def octagon(x0, x1, z0, z1, r):
    return [(x0 + r, z0), (x1 - r, z0), (x1, z0 + r), (x1, z1 - r), (x1 - r, z1), (x0 + r, z1), (x0, z1 - r), (x0, z0 + r)]


def side_window(sign, x0, x1, pane=None, bar=True):
    """Pierced wall bay with rounded rubber-framed opening, lit inner face and sliding-window bars."""
    z0, z1 = Z_BELT, Z_EAVE
    outer = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    hole = octagon(x0 + .085, x1 - .085, WIN0, WIN1, .10)

    def ring(skin, d, inside):
        for i in range(4):
            j = (i + 1) % 4
            side_poly(sign, [outer[i], outer[j], hole[(2 * i + 1) % 8], hole[2 * i]], skin, d, inside)
            side_poly(sign, [outer[j], hole[(2 * i + 2) % 8], hole[(2 * i + 1) % 8]], skin, d, inside)
    ring('upper', 0, False)
    if pane:
        side_poly(sign, octagon(x0 + .04, x1 - .04, WIN0 - .04, WIN1 + .04, .08), 'rubber', .035)
        side_poly(sign, outer, 'lit_cream', .07, inside=True)
        inset = octagon(x0 + .125, x1 - .125, WIN0 + .04, WIN1 - .04, .08)
        pts = [side(sign, x, z, .03) for x, z in inset]
        a, b = pane
        uvs = [uv('pane', a + (b - a) * ((x - x0) / (x1 - x0) if sign < 0 else (x1 - x) / (x1 - x0)),
                  (z - WIN0) / (WIN1 - WIN0)) for x, z in inset]
        face(pts if sign < 0 else pts[::-1], uvs if sign < 0 else uvs[::-1])
    else:
        ring('lit_cream', .07, True)
        for i in range(8):
            a, b = hole[i], hole[(i + 1) % 8]
            quad = [side(sign, *a), side(sign, *b), side(sign, *b, .07), side(sign, *a, .07)]
            face(quad if sign < 0 else quad[::-1], 'rubber')
    if bar:
        mid = (x0 + x1) / 2
        for a, b, c, e in ((x0 + .085, x1 - .085, 2.17, 2.205), (mid - .015, mid + .015, 2.205, WIN1)):
            quad = [(a, c), (b, c), (b, e), (a, e)]
            side_poly(sign, quad, 'alu', .02)
            if not pane:
                side_poly(sign, quad, 'alu', .025, inside=True)


def nose_quad(end, i, z0, z1, name, rows, d=0., inside=False, skin=None, s=None):
    """One facet of a rounded end between two heights; end is +1 for the front and -1 for the rear."""
    a, b = NOSE[i], NOSE[i + 1]
    pts = [shell(end * p[0], end * p[1], z, d) for p, z in ((a, z0), (b, z0), (b, z1), (a, z1))]
    if skin:
        uvs = skin
    else:
        v0, v1 = ((z - rows[0]) / (rows[1] - rows[0]) for z in (z0, z1))
        uvs = [uv(name, NOSE_S[j], v) for j, v in ((i, v0), (i + 1, v0), (i + 1, v1), (i, v1))]
    if inside:
        pts, uvs = pts[::-1], uvs if isinstance(uvs, str) else uvs[::-1]
    face(pts, uvs)


def sides():
    """Both long walls with arched skirts, flatbed boards and the glazed cab."""
    outline_ = [(-SIDE_X, Z_SKIRT), (REAR_BOGIE - 1.75, Z_SKIRT), (REAR_BOGIE - 1.50, Z_ARCH), (REAR_BOGIE + 1.50, Z_ARCH),
                (REAR_BOGIE + 1.75, Z_SKIRT), (FRONT_BOGIE - 1.75, Z_SKIRT), (FRONT_BOGIE - 1.50, Z_ARCH),
                (FRONT_BOGIE + 1.50, Z_ARCH), (FRONT_BOGIE + 1.75, Z_SKIRT), (SIDE_X, Z_SKIRT)]
    for sign in (-1, 1):
        end = 5.95 if sign < 0 else SIDE_X
        cuts = sorted({x for x, _ in outline_ if x < end} | {-TAPER, TAPER, end})
        height = lambda x: float(np.interp(x, *zip(*outline_)))
        for a, b in zip(cuts, cuts[1:]):
            quad = [(a, height(a)), (b, height(b)), (b, Z_MID), (a, Z_MID)]
            side_poly(sign, quad, 'side')
            # The hand looks at the tram from below, so the skirt needs its dark inner face.
            side_poly(sign, quad, 'dark', .02, inside=True)
        for a, b, top in ((-SIDE_X, -TAPER, Z_BED), (-TAPER, CAB, Z_BED), (CAB, TAPER, Z_BELT), (TAPER, end, Z_BELT)):
            side_poly(sign, [(a, Z_MID), (b, Z_MID), (b, top), (a, top)], 'side')
            if top == Z_BED:
                side_poly(sign, [(a, Z_FLOOR), (b, Z_FLOOR), (b, top), (a, top)], 'body', .07, inside=True)
                cap = [side(sign, a, top), side(sign, b, top), side(sign, b, top, .07), side(sign, a, top, .07)]
                face(cap if sign < 0 else cap[::-1], 'body')
            else:
                side_poly(sign, [(a, .95), (b, .95), (b, top), (a, top)], 'lit_cream', .07, inside=True)
    # Closed cargo compartment behind the last window on the right.
    side_poly(-1, [(CAB, Z_BELT), (2.45, Z_BELT), (2.45, Z_EAVE), (CAB, Z_EAVE)], 'upper')
    side_poly(-1, [(CAB, Z_BELT), (2.45, Z_BELT), (2.45, Z_EAVE), (CAB, Z_EAVE)], 'lit_cream', .07, inside=True)
    for i, (a, b) in enumerate(RIGHT_CELLS):
        side_window(-1, a, b, bar=i < 2)
    panes = {0: (.02, .46), 1: (.5, .98), 2: (.02, .46)} if christmas else {}
    for i, (a, b) in enumerate(LEFT_CELLS):
        side_window(1, a, b, panes.get(i))
    # Folding front door, sunk a little between the jambs.
    a, b, d = 5.95, SIDE_X, .04
    for z0, z1 in ((Z_SKIRT, Z_BELT), (Z_BELT, 2.55)):
        v0, v1 = ((z - Z_SKIRT) / (2.55 - Z_SKIRT) for z in (z0, z1))
        face([side(-1, a, z0, d), side(-1, b, z0, d), side(-1, b, z1, d), side(-1, a, z1, d)],
             [uv('door', u, v) for u, v in ((0, v0), (1, v0), (1, v1), (0, v1))])
        face([side(-1, a, z0, 0), side(-1, a, z0, d), side(-1, a, z1, d), side(-1, a, z1, 0)], 'body')
        face([side(-1, b, z0, d), side(-1, b, z0, 0), side(-1, b, z1, 0), side(-1, b, z1, d)], 'body')
        side_poly(-1, [(a, max(z0, .95)), (b, max(z0, .95)), (b, z1), (a, z1)], 'lit_cream', .07, inside=True)
    side_poly(-1, [(a, 2.55), (b, 2.55), (b, Z_EAVE), (a, Z_EAVE)], 'upper')
    face([side(-1, a, Z_SKIRT, .25), side(-1, b, Z_SKIRT, .25), side(-1, b, Z_SKIRT), side(-1, a, Z_SKIRT)], 'dark')


def ends():
    rows = (NOSE_Z0, NOSE_Z1)
    last = len(NOSE) - 2
    for end, name in ((1, 'front'), (-1, 'rear')):
        top = NOSE_Z1 if end > 0 else Z_BED
        for i in range(last + 1):
            for z0, z1 in ((.72, 1.10), (1.10, top)):
                nose_quad(end, i, z0, z1, name, rows)
            if i in (0, last):          # the apron only covers the corners; the coupler swings between them
                nose_quad(end, i, .33, .72, name, rows)
                nose_quad(end, i, .33, .72, name, rows, .02, True, 'dark')
            elif i in (1, last - 1):
                a, b = (Vector(p) for p in ((NOSE[i], NOSE[i + 1]) if i == 1 else (NOSE[i + 1], NOSE[i])))
                cut = [(0, .33), (.55, .36), (.95, .46), (1, .72), (0, .72)]
                for d in (0, .02):
                    pts = [shell(*(end * a.lerp(b, t)), z, d) for t, z in cut]
                    s0, s1 = (NOSE_S[i], NOSE_S[i + 1]) if i == 1 else (NOSE_S[i + 1], NOSE_S[i])
                    uvs = [uv(name, s0 + (s1 - s0) * t, (z - NOSE_Z0) / (NOSE_Z1 - NOSE_Z0)) for t, z in cut]
                    if (i == 1) == bool(d):
                        pts, uvs = pts[::-1], uvs[::-1]
                    face(pts, 'dark' if d else uvs)
            if end < 0:
                nose_quad(end, i, Z_FLOOR, Z_BED, name, rows, .07, True, 'body')
                a, b = NOSE[i], NOSE[i + 1]
                face([shell(-a[0], -a[1], Z_BED), shell(-b[0], -b[1], Z_BED), shell(-b[0], -b[1], Z_BED, .07),
                      shell(-a[0], -a[1], Z_BED, .07)], 'body')
            else:
                nose_quad(end, i, .95, NOSE_Z1, name, rows, .07, True, 'dark')
        # Bumper wrapped round the end, with a light upper lip.
        line_ = [(5.85 if end > 0 else 6.15, -1.155), *NOSE, (5.85 if end > 0 else 6.15, 1.155)]
        pts = {z: [shell(end * x, end * y, z, -.055) for x, y in line_] for z in (.715, .865)}
        back = [shell(end * x, end * y, .79) for x, y in line_]
        total = path_length(line_)
        for i in range(len(line_) - 1):
            u0, u1 = path_length(line_[:i + 1]) / total, path_length(line_[:i + 2]) / total
            face([pts[.715][i], pts[.715][i + 1], pts[.865][i + 1], pts[.865][i]],
                 [uv('bumper', u, v) for u, v in ((u0, 0), (u1, 0), (u1, 1), (u0, 1))])
            face([pts[.865][i], pts[.865][i + 1], back[i + 1], back[i]], 'rubber')
            face([back[i], back[i + 1], pts[.715][i + 1], pts[.715][i]], 'rubber')
        # Dark recess behind the open middle of the apron.
        x = end * 6.25
        recess = [(x, -end * 1.0, .40), (x, end * 1.0, .40), (x, end * 1.0, .72), (x, -end * 1.0, .72)]
        face(recess, 'dark')
        lid = [shell(end * p[0], end * p[1], .72) for p in NOSE] + [Vector((x, end * 1.0, .72)), Vector((x, -end * 1.0, .72))]
        face(lid[::-1], 'dark')
    # Windscreen: one wide opening round the front, rounded into the corner posts, with two thin bars.
    z0, z1, d = 1.74, 2.49, .06
    for i in range(last + 1):
        nose_quad(1, i, NOSE_Z1, z0, '', rows, skin='rubber')
        nose_quad(1, i, z1, Z_EAVE, '', rows, skin='body')
        nose_quad(1, i, z1, Z_EAVE, '', rows, d, True, 'lit_cream')
        a, b = NOSE[i], NOSE[i + 1]
        face([shell(*a, z0), shell(*b, z0), shell(*b, z0, d), shell(*a, z0, d)], 'rubber')
        face([shell(*a, z1, d), shell(*b, z1, d), shell(*b, z1), shell(*a, z1)], 'rubber')
    for i, flip in ((0, False), (last, True)):
        a, b = (Vector(p) for p in ((NOSE[i], NOSE[i + 1]) if not flip else (NOSE[i + 1], NOSE[i])))

        def at(t, z, dd=0.):
            return shell(*a.lerp(b, t), z, dd)
        post = [at(0, z0), at(.95, z0), at(.60, z0 + .16), at(.42, z0 + .34), at(.42, z1 - .22), at(.75, z1), at(0, z1)]
        inner = [at(0, z0, d), at(.95, z0, d), at(.60, z0 + .16, d), at(.42, z0 + .34, d), at(.42, z1 - .22, d), at(.75, z1, d), at(0, z1, d)]
        face(post[::-1] if flip else post, 'body')
        face(inner if flip else inner[::-1], 'lit_cream')
        for p, q, r, s in zip(post[1:5], post[2:6], inner[2:6], inner[1:5]):
            face([s, r, q, p] if flip else [p, q, r, s], 'rubber')
    for i in (3, len(NOSE) - 4):
        tube([shell(*NOSE[i], z0, .01), shell(*NOSE[i], z1, .01)], .022, 'alu', 3)


def cross_section(z_floor):
    """Cab cross-section, from the floor on the right over the roof to the left."""
    half = [(lerp(HALF, z), z) for z in (z_floor, Z_BELT, Z_EAVE)]
    eave = lerp(HALF, Z_EAVE)
    half += [(eave * ys, z) for ys, _, z, _ in ROOF_RINGS[1:-1]]
    return [(-y, z) for y, z in half] + [(0, ROOF_RINGS[-1][2])] + [(y, z) for y, z in reversed(half)]


# Roof profile: y scale, x scale of the front cap, height, texture v.
ROOF_RINGS = [(1, 1, 2.60, 0), (1.0, 1.035, 2.70, .13), (.96, 1.0, 2.85, .32), (.82, .87, 2.97, .55), (.45, .48, 3.035, .80), (0, 0, 3.05, 1)]


def roof():
    spine = 5.2
    eave = [side(-1, x, Z_EAVE) for x in (CAB, TAPER)] + [shell(*p, Z_EAVE) for p in NOSE] + \
           [side(1, x, Z_EAVE) for x in (TAPER, CAB)]

    def at(p, ring):
        ys, xs, z, _ = ring
        return Vector((p.x if p.x <= spine else spine + (p.x - spine) * xs, p.y * ys, z))
    for i in range(len(eave) - 1):
        nose = 2 <= i < 2 + len(NOSE) - 1
        for k, (r0, r1) in enumerate(zip(ROOF_RINGS, ROOF_RINGS[1:])):
            quad = [at(eave[i], r0), at(eave[i + 1], r0), at(eave[i + 1], r1), at(eave[i], r1)]
            if nose and k < 2:
                uvs = [uv('visor', NOSE_S[i - 2 + j], v) for j, v in ((0, k / 2), (1, k / 2), (1, k / 2 + .5), (0, k / 2 + .5))]
            else:
                uvs = [uv('roof', (p.x - CAB) / (7.0 - CAB), r[3]) for p, r in zip(quad, (r0, r0, r1, r1))]
            if (quad[2] - quad[3]).length < 1e-6:
                quad, uvs = quad[:3], uvs[:3]
            face(quad, uvs)
    # Rear wall of the cab, seen above the flatbed, and its lit inner face.
    ring = cross_section(Z_FLOOR)
    face([(CAB, y, z) for y, z in ring], [uv('bulkhead', .5 - y / 2.5, (z - Z_FLOOR) / (3.05 - Z_FLOOR)) for y, z in ring])
    inner = cross_section(.95)
    face([(CAB + .07, y * .97, min(z, 2.58)) for y, z in (inner[:3] + inner[-3:])[::-1]], 'lit_cream')
    # Work lamps over the flatbed.
    for y, z in ((-.80, 2.66), (.80, 2.66), (0, 2.88)):
        r = .115 if y else .08
        lathe((CAB, y, z), (-1, 0, 0), [(r * .7, 0), (r, .10)], 8, 'dark', 'worklamp')


def roof_fittings():
    # Resistor box with mesh ends, small converter box, hatch.
    box(.55, 1.75, -.68, .68, 3.06, 3.40, 'alu', 'z-', {'x-': full('mesh'), 'x+': full('mesh')})
    box(2.62, 2.98, -.30, .30, 3.03, 3.27, 'alu', 'z-')
    box(4.75, 5.45, -.42, .42, 3.02, 3.09, 'alu', 'z-')
    pantograph(3.85, 3.04)
    # Lubrication sign, beacons, mirrors.
    face([(6.68, -.33, 2.62), (6.68, .33, 2.62), (6.62, .33, 3.00), (6.62, -.33, 3.00)], full('msign'))
    face([(6.62, -.33, 3.00), (6.62, .33, 3.00), (6.42, .33, 2.95), (6.42, -.33, 2.95)], 'dark')
    for sy in (-1, 1):
        wing = [(6.68, sy * .33, 2.62), (6.62, sy * .33, 3.00), (6.42, sy * .33, 2.95), (6.42, sy * .33, 2.62)]
        face(wing[::-1] if sy > 0 else wing, 'dark')
    for y in (-.62, 0, .62):
        lathe((6.10 if y else 6.24, y, 2.93), (0, 0, 1), [(.085, 0), (.085, .10), (.075, .24)], 6, ['dark', 'beacon'])
    tube([(6.25, -1.02, 2.78), (6.75, -1.36, 2.70), (6.98, -1.42, 2.25), (6.95, -1.42, 2.12)], .022, 'alu', 3)
    box(6.90, 6.99, -1.52, -1.32, 1.78, 2.14, 'dark')
    tube([shell(6.8, .85, 1.72), (7.0, 1.22, 1.78), (6.96, 1.30, 1.86)], .018, 'dark', 3)
    box(6.90, 6.98, 1.21, 1.38, 1.82, 2.12, 'dark')


def pantograph(cx, z):
    """Yellow diamond collector with a dark twin head."""
    knee, top = z + .92, z + 1.80
    for y in (-.42, .42):
        tube([(cx - .75, y, z + .10), (cx + .75, y, z + .10)], .05, 'yellow', caps=True)
    for sx in (-1, 1):
        tube([(cx + sx * .62, -.50, z + .12), (cx + sx * .62, .50, z + .12)], .05, 'yellow', caps=True)
        for y in (-.36, .36):
            tube([(cx + sx * .30, y, z + .14), (cx + sx * 1.42, y * 1.2, knee)], .042, 'yellow')
            tube([(cx + sx * 1.42, y * 1.2, knee), (cx + sx * .16, y * .95, top - .05)], .026, 'yellow', 3)
        tube([(cx + sx * 1.42, -.50, knee), (cx + sx * 1.42, .50, knee)], .034, 'yellow', caps=True)
        tube([(cx + sx * 1.42, -.42, knee), (cx + sx * .16, .32, top - .05)], .015, 'dark', 3)
        tube([(cx + sx * .16, -.88, top - .18), (cx + sx * .16, -.62, top), (cx + sx * .16, .62, top), (cx + sx * .16, .88, top - .18)], .03, 'dark', 3)
    for y in (-.36, .36):
        tube([(cx - .18, y, top - .05), (cx + .18, y, top - .05)], .024, 'dark', 3)


def interior():
    floor = [side(-1, x, .95, .05) for x in (CAB, TAPER)] + [shell(*p, .95, .05) for p in NOSE] + \
            [side(1, x, .95, .05) for x in (TAPER, CAB)]
    face(floor, 'lit_floor')
    ceiling = [side(-1, x, 2.585, .05) for x in (CAB, TAPER)] + [shell(*p, 2.585, .05) for p in NOSE] + \
              [side(1, x, 2.585, .05) for x in (TAPER, CAB)]
    face(ceiling[::-1], 'lit_cream')
    # Driver's desk and seat, partition behind the driver, crew seats.
    box(6.05, 6.62, -.62, .80, .95, 1.60, 'dark', 'z-')
    seats = [(5.35, .30)] + [(x, y) for x in (4.1, 2.95) for y in (-.78, .62)]
    for x, y in seats:
        box(x - .22, x + .22, y - .20, y + .24, 1.28, 1.40, 'seat', 'z-')
        box(x - .28, x - .20, y - .20, y + .24, 1.38, 1.92, 'seat', 'z-')
        box(x - .06, x + .06, y - .04, y + .08, .95, 1.28, 'dark', 'z- z+')
    box(4.86, 4.91, .15, 1.08, .95, 2.55, 'lit_cream', 'z- z+')


def underside():
    ring = [side(-1, x, Z_ARCH) for x in (-SIDE_X, -TAPER, TAPER, SIDE_X)] + [side(1, x, Z_ARCH) for x in (SIDE_X, TAPER, -TAPER, -SIDE_X)]
    face([(p.x * .985, p.y * .98, Z_ARCH) for p in ring][::-1], 'dark')
    box(-.75, 1.75, -.98, .98, .30, Z_ARCH, 'iron', 'z+')
    box(-6.0, -4.75, -.80, .80, .38, Z_ARCH, 'iron', 'z+')
    for cx in (REAR_BOGIE, FRONT_BOGIE):
        x0, x1, y = cx - 1.24, cx + 1.24, .90
        for sy in (-1, 1):
            quad = [(x0, sy * y, .15), (x1, sy * y, .15), (x1, sy * y, .74), (x0, sy * y, .74)]
            uvs = [uv('bogie', u, v) for u, v in ((.06, .13), (.94, .13), (.94, 1), (.06, 1))]
            face(quad if sy < 0 else quad[::-1], uvs if sy < 0 else [uvs[1], uvs[0], uvs[3], uvs[2]][::-1])
        face([(x0, y, .15), (x1, y, .15), (x1, -y, .15), (x0, -y, .15)], 'dark')
        face([(x0, y, .15), (x0, -y, .15), (x0, -y, .74), (x0, y, .74)], 'dark')
        face([(x1, -y, .15), (x1, y, .15), (x1, y, .74), (x1, -y, .74)], 'dark')
        for wx in (cx - .95, cx + .95):
            for sy in (-1, 1):
                lathe((wx, sy * .88, .35 * math.cos(math.pi / 12)), (0, sy, 0), [(.35, 0), (.35, .13)], 12, 'iron', 'wheel')
    # Folding coupler bars and the headlights.
    tube([(6.0, 0, .56), (7.05, 0, .50), (7.55, 0, .45)], .05, 'iron', 4)
    box(7.45, 7.72, -.09, .09, .37, .53, 'iron')
    tube([(-6.0, 0, .56), (-7.18, 0, .52)], .05, 'iron', 4)
    box(-7.32, -7.12, -.10, .10, .44, .62, 'iron')
    for sy in (-1, 1):
        lathe((6.80, sy * .74, 1.03), (1, sy * .14, 0), [(.135, 0), (.135, .12), (.115, .15)], 10, 'alu', 'lens')


def flatbed():
    floor = [side(1, x, Z_FLOOR, .05) for x in (CAB, -TAPER)] + [shell(-p[0], -p[1], Z_FLOOR, .05) for p in NOSE] + \
            [side(-1, x, Z_FLOOR, .05) for x in (-TAPER, CAB)]
    face(floor, [uv('bed', (p.x + 7) / 7.84, .5 + p.y / 2.5) for p in floor])
    # Beacon and two red lamps on the tailboard.
    lathe((-6.80, 0, 1.80), (0, 0, 1), [(.09, 0), (.09, .07), (.075, .24)], 6, ['dark', 'beacon'])
    for y in (-.62, .62):
        box(-6.86, -6.72, y - .12, y + .12, 1.80, 1.90, 'red', 'z-')


def tank():
    """Water tank with domed ends, manhole, hose, ladder and saddle."""
    cx, cz, r, half, sides_ = -2.25, 2.06, .78, 1.72, 14
    angles = [2 * math.pi * i / sides_ for i in range(sides_)]

    def ring(x, k):
        return [Vector((x, math.sin(a) * r * k, cz - math.cos(a) * r * k)) for a in angles]
    shells = [ring(cx + s * (half + b), k) for s, b, k in ((-1, .13, .62), (-1, 0, 1), (1, 0, 1), (1, .13, .62))]
    for i in range(sides_):
        j = (i + 1) % sides_
        v = [abs((a if a <= math.pi + 1e-6 else 2 * math.pi - a)) / math.pi for a in (angles[i], angles[j] if j else 2 * math.pi)]
        face([shells[1][i], shells[2][i], shells[2][j], shells[1][j]][::-1],
             [uv('tank', 0, v[0]), uv('tank', 1, v[0]), uv('tank', 1, v[1]), uv('tank', 0, v[1])][::-1])
        for a, b, flip in ((shells[0], shells[1], False), (shells[2], shells[3], False)):
            quad = [a[i], b[i], b[j], a[j]][::-1]
            face(quad, [uv('tank_end', .5 + p.y / (2 * r), .5 + (p.z - cz) / (2 * r)) for p in quad])
    for ringed, flip in ((shells[0], False), (shells[3], True)):
        pts = ringed if flip else ringed[::-1]
        face(pts, [uv('tank_end', .5 + p.y / (2 * r), .5 + (p.z - cz) / (2 * r)) for p in pts])
    lathe((-.95, 0, 2.78), (0, 0, 1), [(.27, 0), (.27, .12), (.31, .12), (.31, .16)], 8, 'body')
    tube([(-1.10, -.12, 2.92), (-1.25, -.25, 3.02), (-1.32, -.62, 2.80), (-1.32, -.90, 2.20), (-1.32, -1.02, 1.55)], .055, 'dark', 4)
    for x in (-.72, -.42):
        tube([(x, -.18, 2.90), (x, -.62, 2.62), (x, -.90, 2.05), (x, -.92, 1.30)], .02, 'body', 3)
    for y, z in ((-.70, 2.50), (-.86, 2.20), (-.92, 1.85)):
        tube([(-.72, y, z), (-.42, y, z)], .018, 'body', 3)
    for x in (-3.5, -2.25, -1.0):
        box(x - .12, x + .12, -.72, .72, Z_FLOOR, 1.42, 'body', 'z-')
    # Checker-plate locker behind the tank.
    box(-5.05, -4.45, -.78, .78, Z_FLOOR, 2.08, 'checker', 'z-', {'x-': full('checker')})
    box(-5.45, -5.08, -.42, .10, Z_FLOOR, 1.92, 'body', 'z-')


def tower(x, y, w, z0, z1, tip, d=None):
    """Rope-light tower: four framed faces and a pyramid spire."""
    d = d or w
    p = [(x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2), (x - w / 2, y + d / 2)]
    for i in range(4):
        a, b = p[i], p[(i + 1) % 4]
        face([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], full('gold'))
        face([(*a, z1), (*b, z1), (x, y, tip)], [uv('gold_tip', *c) for c in ((0, 0), (1, 0), (.5, 1))])


def skyline():
    """Golden Prague silhouettes, read from the cab backwards: cathedral spire, gabled hall, towers over a bridge."""
    z = Z_FLOOR + .12
    beam0, beam1 = 1.92, 2.14
    # Bridge: piers, beam and pointed shoulders that turn the gaps into arches.
    piers = [-.95, -1.80, -2.65, -3.50, -4.35]
    for x in piers:
        box(x - .11, x + .11, -.36, .36, z, beam0, 'gold', 'z- z+', {k: full('gold') for k in ('x-', 'x+', 'y-', 'y+')})
    x0, x1 = piers[-1] - .11, piers[0] + .11
    n = 4
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        box(a, b, -.36, .36, beam0, beam1, 'gold', ' '.join(k for k, inner in (('x-', i > 0), ('x+', i < n - 1)) if inner),
            {k: full('gold') for k in ('y-', 'y+', 'z+', 'z-')})
    for a, b in zip(piers, piers[1:]):
        for x, s in ((a - .11, -1), (b + .11, 1)):
            for y, back in ((-.36, False), (.36, True)):
                tri = [(x, y, beam0), (x, y, beam0 - .30), (x + s * .26, y, beam0)]
                flip = (s > 0) == back
                face(tri[::-1] if flip else tri, [uv('gold', *c) for c in (((1, 1), (.5, 1), (.5, 0)) if flip else ((.5, 0), (.5, 1), (1, 1)))])
    # Tall cathedral spire with a crown of pinnacles.
    tower(-.98, 0, .42, beam1, 2.95, 3.78)
    for dx, dy in ((-.27, -.27), (.27, .27), (-.27, .27), (.27, -.27)):
        tower(-.98 + dx, dy, .13, beam1, 2.42, 2.72)
    # Hall with a diamond gable.
    for sy in (-1, 1):
        y = sy * .20
        gable = [(-2.20, beam1), (-1.62, beam1), (-1.58, 2.68), (-1.91, 3.12), (-2.24, 2.68)]
        pts = [(x, y, zz) for x, zz in gable]
        uvs = [uv('gold', (x + 2.24) / .66, (zz - beam1) / .98) for x, zz in gable]
        face(pts if sy < 0 else pts[::-1], uvs if sy < 0 else uvs[::-1])
    for (xa, za), (xb, zb) in (((-1.62, beam1), (-1.58, 2.68)), ((-1.58, 2.68), (-1.91, 3.12)), ((-1.91, 3.12), (-2.24, 2.68)), ((-2.24, 2.68), (-2.20, beam1))):
        face([(xa, -.20, za), (xa, .20, za), (xb, .20, zb), (xb, -.20, zb)], full('gold'))
    # Bridge towers and the twin-spired church at the end.
    tower(-2.72, 0, .36, beam1, 2.96, 3.50)
    tower(-3.36, 0, .30, beam1, 2.74, 3.16)
    for x, w in ((-2.72, .23), (-3.36, .20)):
        for dx in (-w, w):
            for dy in (-w, w):
                tower(x + dx, dy, .10, beam1, 2.46, 2.74)
    for y in (-.22, .22):
        tower(-4.18, y, .27, beam1, 2.78, 3.42)
        for dx in (-.19, .19):
            tower(-4.18 + dx, y * 1.25, .10, beam1, 2.52, 2.78)


def waves():
    """Three rippling light ropes along each side of the skyline, plus their posts."""
    n = 12
    for sy in (-1, 1):
        y = sy * 1.10
        for k in range(3):
            z = [2.27 - k * .16 + .075 * math.sin(i / n * 2 * math.pi * 2.5 + .6) for i in range(n + 1)]
            x = [CAB - .12 - i / n * 5.05 for i in range(n + 1)]
            for i in range(n):
                quad = [(x[i + 1], y, z[i + 1] - .05), (x[i], y, z[i] - .05), (x[i], y, z[i] + .05), (x[i + 1], y, z[i + 1] + .05)]
                uvs = [uv('wave', (i + a) / n, b) for a, b in ((1, 0), (0, 0), (0, 1), (1, 1))]
                back = [Vector(q) + Vector((0, .02, 0)) for q in quad]
                face(quad, uvs)
                face(back[::-1], uvs[::-1])
        for at in (0, .5, 1):
            x = CAB - .12 - at * 5.05
            tube([(x, y + .01, 1.78), (x, y + .01, 2.33)], .022, 'wave', 3)


def angel():
    """Golden trumpeting angel on the tailboard, facing backwards."""
    x, z = -5.72, Z_FLOOR
    lathe((x, 0, z), (0, 0, 1), [(.40, 0), (.40, .02), (.27, .62), (.15, 1.18), (.19, 1.50), (.07, 1.62)], 8, 'angel')
    lathe((x, 0, z + 1.60), (0, 0, 1), [(.075, 0), (.125, .10), (.105, .23), (.05, .29)], 6, 'angel')
    for i in range(8):       # halo
        a, b = (2 * math.pi * k / 8 for k in (i, i + 1))
        c = Vector((x + .02, 0, z + 2.0))
        quad = [c + Vector((math.cos(q) * r, math.sin(q) * r, 0)) for q, r in ((a, .10), (a, .17), (b, .17), (b, .10))]
        face(quad, 'halo')
        face([q - Vector((0, 0, .008)) for q in reversed(quad)], 'halo')
    for sy in (-1, 1):       # feathered wings swept towards the cab
        wing = [(.10, .06, 1.12), (.22, .42, .98), (.36, .80, 1.05), (.40, .92, 1.35), (.30, .62, 1.52), (.10, .10, 1.50)]
        pts = [Vector((x + a, sy * b, z + c)) for a, b, c in wing]
        uvs = [uv('angel', b, c - .75) for _, b, c in wing]
        gap = Vector((.025, 0, 0))
        front, rear = [p - gap for p in pts], pts
        face(front if sy < 0 else front[::-1], uvs if sy < 0 else uvs[::-1])
        face(rear[::-1] if sy < 0 else rear, uvs[::-1] if sy < 0 else uvs)
    # Arms raised to a trumpet pointing up and backwards.
    for sy in (-1, 1):
        tube([(x - .04, sy * .17, z + 1.44), (x - .26, sy * .20, z + 1.40), (x - .34, sy * .03, z + 1.72)], .045, 'angel', 4)
    a, b = Vector((x - .13, 0, z + 1.72)), Vector((x - .78, 0, z + 2.10))
    lathe(a, b - a, [(.024, 0), (.028, .55), (.05, .66), (.15, .80)], 6, 'angel', back=False)


def garlands():
    """Light strings thick enough to break the silhouette: bed rim, bumpers, belt and windscreen."""
    def swag(points, r=.035, skin='garland'):
        points = [Vector(p) for p in points]
        out = []
        for a, b in zip(points, points[1:]):
            n = max(round((b - a).length / 1.3), 1)
            out += [a.lerp(b, i / n) for i in range(n)]
        out.append(points[-1])
        total, s = sum((b - a).length for a, b in zip(out, out[1:])), 0.
        # Three-sided rope with bulbs running along its length.
        rings = []
        for i, p in enumerate(out):
            t = (out[min(i + 1, len(out) - 1)] - out[max(i - 1, 0)]).normalized()
            u = t.cross(Vector((0, 0, 1)) if abs(t.z) < .9 else Vector((1, 0, 0))).normalized()
            v = t.cross(u)
            wob = r * (1.25 if i % 2 else .85)
            rings.append([p + (u * math.cos(q) + v * math.sin(q)) * wob for q in (math.pi / 2, math.pi * 7 / 6, math.pi * 11 / 6)])
        for i, (a, b) in enumerate(zip(rings, rings[1:])):
            step = (out[i + 1] - out[i]).length
            u0, u1 = (s / 4.2) % .6, (s / 4.2) % .6 + step / 4.2
            s += step
            for k in range(3):
                j = (k + 1) % 3
                face([a[k], a[j], b[j], b[k]], [uv(skin, u, v) for u, v in ((u0, 0), (u0, 1), (u1, 1), (u1, 0))])
    rim = [side(-1, x, Z_BED + .02) for x in (CAB - .05, -TAPER)] + [shell(-p[0], -p[1], Z_BED + .02) for p in reversed(NOSE)] + \
          [side(1, x, Z_BED + .02) for x in (-TAPER, CAB - .05)]
    swag(rim)
    for end in (1, -1):
        swag([shell(end * x, end * y, .84, -.07) for x, y in [(6.0, -1.15), *NOSE, (6.0, 1.15)]], .05)
    for i, j in ((0, 0), (-1, 0)):
        swag([shell(*NOSE[i], z, -.02) for z in (.92, 1.72, 2.58)], .035)
    for sign in (-1, 1):
        swag([side(sign, x, Z_EAVE + .02, -.02) for x in (CAB, TAPER)] + [shell(6.5, sign * 1.08, Z_EAVE + .02, -.02)], .045)
    swag([shell(*p, 1.70, -.02) for p in NOSE], .035, 'warm')


def build():
    sides()
    ends()
    roof()
    roof_fittings()
    interior()
    underside()
    flatbed()
    if christmas:
        skyline()
        waves()
        angel()
        garlands()
    else:
        tank()


# --------------------------------------------------------------------------------------------
def to_model(x, y, z):
    return Vector((x, y, z)) * SCALE


LIGHTS = {
    'LightHeadlight': (7.10, 0, 1.03), 'LightHeadlightTarget': (9.10, 0, .70), 'LightSaloon': (4.0, 0, 2.15),
    # Work lamp glow over the everyday flatbed, golden glow of the skyline at Christmas.
    'LightCargo': {'Mazacka': (.55, 0, 2.62), 'MazackaChristmas': (-2.6, 0, 2.45)},
}


def make_model(name):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v * SCALE for v in p) for p in verts], [], [list(f) for f in faces])
    layer = mesh.uv_layers.new(name='UVMap')
    layer.data.foreach_set('uv', [c for uvs in face_uvs for pair in uvs for c in pair])
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.00002)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bm.to_mesh(mesh)
    bm.free()
    mesh.validate()
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=math.radians(38))
    mesh.update()
    return mesh


def make_material(name):
    mat = bpy.data.materials.new(f'{name}Atlas')
    mat.use_nodes = True
    mat.use_backface_culling = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes.get('Principled BSDF')
    for canvas, kind, socket, y in ((base, 'BaseColor', 'Base Color', 200), (glow, 'Emissive', 'Emission Color', -300)):
        node = nodes.new('ShaderNodeTexImage')
        node.image = save_atlas(canvas, f'{name}{kind}')
        node.location = (-300, y)
        links.new(node.outputs['Color'], bsdf.inputs[socket])
    bsdf.inputs['Emission Strength'].default_value = 1.5
    bsdf.inputs['Roughness'].default_value = .45
    return mat


def add_anchors(name):
    """Empties for the Unity builder; the Blender lights placed on them are only a preview."""
    target = to_model(*LIGHTS['LightHeadlightTarget'])
    colors = {'LightHeadlight': (1, .92, .76), 'LightSaloon': (1, .84, .60),
              'LightCargo': (1, .66, .22) if christmas else (1, .55, .15)}
    for key, spot in LIGHTS.items():
        anchor = bpy.data.objects.new(key, None)
        anchor.empty_display_size = .02
        anchor.location = to_model(*(spot[name] if isinstance(spot, dict) else spot))
        bpy.context.scene.collection.objects.link(anchor)
        if key not in colors:
            continue
        head = key == 'LightHeadlight'
        lamp = bpy.data.lights.new(key + 'Preview', 'SPOT' if head else 'POINT')
        lamp.energy, lamp.color, lamp.shadow_soft_size = .3 if head else .03, colors[key], .01
        preview = bpy.data.objects.new(key + 'Preview', lamp)
        preview.location = anchor.location
        if head:
            lamp.spot_size = math.radians(70)
            preview.rotation_euler = (target - anchor.location).to_track_quat('-Z', 'Y').to_euler()
        bpy.context.scene.collection.objects.link(preview)


def render_icon(name):
    """Icon from the actual asset, with alpha and no backdrop."""
    for obj in [o for o in bpy.data.objects if o.type == 'LIGHT']:
        obj.hide_render = True
    scene = bpy.context.scene
    world = bpy.data.worlds.new('IconWorld')
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (.35, .39, .42, 1)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value = .45 if christmas else .65
    bpy.ops.object.light_add(type='AREA', location=(.5, -.8, 1.0))
    bpy.context.object.data.energy = 12 if christmas else 24
    bpy.context.object.data.size = .9
    bpy.context.object.rotation_euler = Vector((-.5, .8, -1)).to_track_quat('-Z', 'Y').to_euler()
    bpy.ops.object.camera_add(location=(.95, -1.15, .62))
    camera = bpy.context.object
    camera.rotation_euler = (Vector((.005, 0, .085)) - camera.location).to_track_quat('-Z', 'Y').to_euler()
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = .52
    scene.camera = camera
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 48
    scene.view_settings.view_transform = 'Standard'
    scene.render.resolution_x = scene.render.resolution_y = 256
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.filepath = str(models / f'{name}Icon.png')
    bpy.ops.render.render(write_still=True)


for ID in [args.model] if args.model else IDS:
    christmas = ID == 'MazackaChristmas'
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tex = {name: load(name) for name in ('paint_orange', 'roof_metal', 'checker', 'snow_white', 'bed_steel', 'bogie', 'market')}
    decals = {'vesele_vanoce': load('vesele_vanoce')}
    base[:], glow[:] = (.30, .30, .30), 0
    paint_common()
    paint_body_christmas() if christmas else paint_body_orange()
    bleed()
    for block in (verts, faces, face_uvs):
        block.clear()
    build()
    low = [min(v[i] for v in verts) for i in range(3)]
    high = [max(v[i] for v in verts) for i in range(3)]
    assert abs(low[2]) < 1e-6, f'wheels must stand on the rail, got {low[2]}'
    model = make_model(ID)
    model.materials.append(make_material(ID))
    bpy.context.scene.collection.objects.link(bpy.data.objects.new(ID, model))
    add_anchors(ID)
    model.calc_loop_triangles()
    count = len(model.loop_triangles)
    assert len(model.uv_layers) == 1 and count < MAX_TRIANGLES, count
    bpy.ops.wm.save_as_mainfile(filepath=str(art / f'{ID}.blend'))
    if not args.skip_icon:
        render_icon(ID)
    print(f'MAZACKA_COMPLETE {ID} tris={count} size={[round((b - a) * SCALE, 4) for a, b in zip(low, high)]} '
          f'x={round(low[0] * SCALE, 4)}..{round(high[0] * SCALE, 4)}')
