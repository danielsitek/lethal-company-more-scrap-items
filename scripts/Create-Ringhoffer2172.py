"""Generate the Ringhoffer 2172 motor car with its trailer: mesh, 512 px atlases, .blend and icon.

Run with Blender --background --python scripts/Create-Ringhoffer2172.py -- --project-root .
Then export the FBX with scripts/Export-Edited-Model.py -- --project-root . --model Ringhoffer2172.
The model is an original low-poly interpretation of the historic Prague motor car 2172 (Ringhoffer 1929)
and its trailer. Livery, windows and lettering live in the atlas; the emissive atlas lights the
passenger windows and the front headlight.
"""
import argparse
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

parser = argparse.ArgumentParser()
parser.add_argument('--project-root', default='.')
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
root = Path(args.project_root).resolve()
art = root / 'Art'
models = root / 'Assets/MoreScrapItems/Models'
textures = root / 'Assets/MoreScrapItems/Textures'
for path in (art, models, textures):
    path.mkdir(parents=True, exist_ok=True)

ID = 'Ringhoffer2172'
# Uniform scale of the whole set. 1.0 keeps the motor car as long as Ringhoffer240 (0.54 m).
SCALE = 1.0
SIZE, SS = 512, 4  # atlas size and supersampling factor for painting
PX_PER_M = 1000    # texel density of painted body strips

# Heights shared by both cars, in metres above the rail.
Z_FRAME, Z_BODY, Z_BELT, Z_WIN, Z_EAVE = .040, .058, .138, .144, .214
Z_ROOF0, Z_ROOF1, Z_ROOF2, Z_CLER, Z_CLER_TOP = .222, .231, .2365, .252, .256

C = {
    'red': (.70, .05, .045), 'red_dark': (.32, .03, .025), 'gold': (.86, .66, .26),
    'cream': (.93, .90, .80), 'roof': (.90, .89, .85), 'strip': (.93, .87, .62),
    'yellow': (.90, .80, .38), 'ink': (.30, .19, .09), 'wood': (.70, .44, .18),
    'wood_dark': (.50, .29, .11), 'iron': (.09, .075, .065), 'black': (.035, .035, .035),
    'orange': (.95, .36, .07), 'chrome': (.80, .80, .78), 'lens': (1., .97, .86),
    'lens_off': (.50, .50, .46), 'brass': (.80, .62, .25), 'white': (.95, .95, .93),
    'flag_gold': (.98, .76, .10), 'flag_red': (.80, .08, .07), 'grey': (.45, .45, .43),
}

# --------------------------------------------------------------------------------------------
# Car outlines. Each body ring has 12 points (counter-clockwise from above): side -Y, five end
# faces at +X, side +Y and five end faces at -X. a is half of the straight side, b half width,
# e the length of the tapered platform end.

def outline(a, b, e):
    return [(-a, -b), (a, -b), (a + .55 * e, -.85 * b), (a + e, -.42 * b), (a + e, .42 * b),
            (a + .55 * e, .85 * b), (a, b), (-a, b), (-a - .55 * e, .85 * b), (-a - e, .42 * b),
            (-a - e, -.42 * b), (-a - .55 * e, -.85 * b)]


def end_lengths(a, b, e):
    pts = outline(a, b, e)
    return [math.dist(pts[i], pts[i + 1]) for i in range(1, 6)]


MOTOR = dict(a=.205, b=.070, e=.052, wheelbase=.085)
TRAILER = dict(a=.160, b=.068, e=.048, wheelbase=.070)
for car in (MOTOR, TRAILER):
    car['end_len'] = end_lengths(car['a'], car['b'], car['e'])

# --------------------------------------------------------------------------------------------
# Atlas layout in final pixels (x, y from the top-left, width, height).
regions = {}


def region(name, x, y, w, h):
    regions[name] = (x, y, w, h)


region('motor_side_lower', 4, 4, round(2 * MOTOR['a'] * PX_PER_M), 80)
region('motor_side_win', 4, 88, round(2 * MOTOR['a'] * PX_PER_M), 70)
region('trailer_side_lower', 4, 162, round(2 * TRAILER['a'] * PX_PER_M), 80)
region('trailer_side_win', 4, 246, round(2 * TRAILER['a'] * PX_PER_M), 70)
region('motor_end_lower', 4, 320, round(sum(MOTOR['end_len']) * PX_PER_M), 80)
region('motor_end_win', 4, 404, round(sum(MOTOR['end_len']) * PX_PER_M), 70)
region('trailer_end_lower', 206, 320, round(sum(TRAILER['end_len']) * PX_PER_M), 80)
region('trailer_end_win', 206, 404, round(sum(TRAILER['end_len']) * PX_PER_M), 70)
region('clerestory', 4, 478, 340, 16)
region('route', 340, 166, 64, 48)
region('flag', 420, 166, 48, 32)
CHIPS = ['iron', 'cream', 'roof', 'black', 'orange', 'chrome', 'lens', 'lens_off', 'red',
         'brass', 'wood', 'yellow', 'grey', 'red_dark', 'wood_dark']
for i, name in enumerate(CHIPS):
    region('chip_' + name, 430 + 26 * (i % 3), 4 + 26 * (i // 3), 20, 20)
assert regions['motor_side_lower'][2] <= 414 and regions['trailer_end_lower'][0] + regions['trailer_end_lower'][2] < 420

# --------------------------------------------------------------------------------------------
# Painting on supersampled numpy canvases. Colours are stored sRGB values, like Ringhoffer240.
base = np.zeros((SIZE * SS, SIZE * SS, 3), np.float32)
glow = np.zeros_like(base)


def _ix(v):
    return int(round(v * SS))


def rect(canvas, x0, y0, x1, y1, color):
    canvas[_ix(min(y0, y1)):_ix(max(y0, y1)), _ix(min(x0, x1)):_ix(max(x0, x1))] = color


def frame(canvas, x0, y0, x1, y1, width, color):
    rect(canvas, x0, y0, x1, y0 + width, color)
    rect(canvas, x0, y1 - width, x1, y1, color)
    rect(canvas, x0, y0, x0 + width, y1, color)
    rect(canvas, x1 - width, y0, x1, y1, color)


def circle(canvas, cx, cy, r, color):
    x0, x1, y0, y1 = _ix(cx - r), _ix(cx + r) + 1, _ix(cy - r), _ix(cy + r) + 1
    yy, xx = np.mgrid[y0:y1, x0:x1]
    mask = ((xx + .5) / SS - cx) ** 2 + ((yy + .5) / SS - cy) ** 2 <= r * r
    canvas[y0:y1, x0:x1][mask] = color


def triangles(canvas, tris, color):
    for tri in tris:
        tri = tri * SS
        x0, y0 = np.floor(tri.min(axis=0)).astype(int)
        x1, y1 = np.ceil(tri.max(axis=0)).astype(int) + 1
        yy, xx = np.mgrid[y0:y1, x0:x1] + .5
        (ax, ay), (bx, by), (cx, cy) = tri
        d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(d) < 1e-9:
            continue
        l1 = ((by - cy) * (xx - cx) + (cx - bx) * (yy - cy)) / d
        l2 = ((cy - ay) * (xx - cx) + (ax - cx) * (yy - cy)) / d
        mask = (l1 >= 0) & (l2 >= 0) & (l1 + l2 <= 1)
        canvas[y0:y1, x0:x1][mask] = color


def text(canvas, body, cx, cy, width, height, color, condense=True):
    """Fill text from Blender's built-in font, fitted to a box; no outline-font geometry ships."""
    curve = bpy.data.curves.new('atlas text', 'FONT')
    curve.body = body
    curve.align_x, curve.align_y = 'CENTER', 'CENTER'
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
    sy = height / (hi[1] - lo[1])
    sx = min(sy, width / (hi[0] - lo[0]))
    if not condense:
        sy = sx
    mid = (lo + hi) / 2
    tris = np.stack([cx + (tris[..., 0] - mid[0]) * sx, cy - (tris[..., 1] - mid[1]) * sy], axis=-1)
    triangles(canvas, tris, color)


def lit_glass(x0, y0, x1, y1, seats=True):
    """Warm, lit saloon seen through a pane: base colour plus a matching emissive pane."""
    rows = _ix(y1) - _ix(y0)
    for r in range(rows):
        t = r / max(rows - 1, 1)
        color = np.array((.99, .90, .66)) * (1 - t) + np.array((.86, .68, .42)) * t
        base[_ix(y0) + r, _ix(x0):_ix(x1)] = color
        glow[_ix(y0) + r, _ix(x0):_ix(x1)] = np.array((1., .78, .45)) * (.62 - .25 * t)
    lamp_x = (x0 + x1) / 2
    rect(base, lamp_x - 2, y0 + 1, lamp_x + 2, y0 + 2.5, C['white'])
    rect(glow, lamp_x - 2, y0 + 1, lamp_x + 2, y0 + 2.5, (1., .92, .70))
    if seats:
        top = y0 + (y1 - y0) * .72
        rect(base, x0, top, x1, y1, (.62, .38, .17))
        rect(base, x0, top, x1, top + 1, (.76, .52, .26))
        rect(glow, x0, top, x1, y1, (.12, .07, .03))


def bleed(name, pad=3):
    """Repeat region edges outwards so mipmaps never mix neighbouring regions."""
    x, y, w, h = regions[name]
    x0, y0, x1, y1 = _ix(x), _ix(y), _ix(x + w), _ix(y + h)
    p = pad * SS
    for canvas in (base, glow):
        canvas[y0 - p:y0, x0:x1] = canvas[y0, x0:x1]
        canvas[y1:y1 + p, x0:x1] = canvas[y1 - 1, x0:x1]
        canvas[y0 - p:y1 + p, x0 - p:x0] = canvas[y0 - p:y1 + p, x0:x0 + 1]
        canvas[y0 - p:y1 + p, x1:x1 + p] = canvas[y0 - p:y1 + p, x1 - 1:x1]


def mapper(name, s_range, z_range):
    """Return functions from strip coordinate s and height z to atlas pixels."""
    x, y, w, h = regions[name]
    (s0, s1), (z0, z1) = s_range, z_range
    return (lambda s: x + (s - s0) / (s1 - s0) * w), (lambda z: y + (z1 - z) / (z1 - z0) * h)


def lined_panel(x0, y0, x1, y1, number=None, crest=False):
    rect(base, x0, y0, x1, y1, C['red'])
    frame(base, x0, y0, x1, y1, 1, C['red_dark'])
    frame(base, x0 + 2.5, y0 + 2.5, x1 - 2.5, y1 - 2.5, 1, C['gold'])
    for cx in (x0 + 5.5, x1 - 5.5):
        for cy in (y0 + 5.5, y1 - 5.5):
            rect(base, cx - 1, cy - 1, cx + 1, cy + 1, C['gold'])
    if number:
        text(base, number, (x0 + x1) / 2 + .6, (y0 + y1) / 2 + .6, (x1 - x0) * .5, (y1 - y0) * .32, C['red_dark'])
        text(base, number, (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) * .5, (y1 - y0) * .32, C['gold'])
    if crest:
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        circle(base, cx, cy, 6.5, C['gold'])
        circle(base, cx, cy, 5, C['red_dark'])
        rect(base, cx - 2.5, cy - 3, cx + 2.5, cy + 2, C['gold'])
        rect(base, cx - 1.5, cy - 2, cx + 1.5, cy + 1, C['red'])
        rect(base, cx - 3, cy - 6, cx + 3, cy - 4.5, C['gold'])


def door_lower(X, Z, x0, x1, z0, z1):
    """Two cream door leaves with red inset panels."""
    rect(base, X(x0), Z(z1), X(x1), Z(z0), C['cream'])
    mid = (x0 + x1) / 2
    for a, b in ((x0, mid), (mid, x1)):
        rect(base, X(a) + 2.5, Z(z1) + 3, X(b) - 2.5, Z(z0) - 3, C['red'])
        frame(base, X(a) + 2.5, Z(z1) + 3, X(b) - 2.5, Z(z0) - 3, .8, C['gold'])
    rect(base, X(mid) - .5, Z(z1), X(mid) + .5, Z(z0), C['wood_dark'])


def window(X, Z, x0, x1, z0, z1, frame_px=1.5, sash=False):
    rect(base, X(x0), Z(z1), X(x1), Z(z0), C['wood'])
    lit_glass(X(x0) + frame_px, Z(z1) + frame_px, X(x1) - frame_px, Z(z0) - frame_px)
    if sash:
        rect(base, X(x0), Z(z1) + (Z(z0) - Z(z1)) * .22, X(x1), Z(z1) + (Z(z0) - Z(z1)) * .22 + 1.2, C['wood'])


def paint_side(car, lower, win, layout, motor):
    a = car['a']
    X, Z = mapper(lower, (-a, a), (Z_BODY, Z_BELT))
    rect(base, X(-a), Z(Z_BELT), X(a), Z(Z_BODY), C['red'])
    plat, door, saloon = layout['platform'], layout['door'], layout['saloon']
    if not motor:
        rect(base, X(-a), Z(.092), X(a), Z(Z_BODY), C['yellow'])
        rect(base, X(-a), Z(.093), X(a), Z(.091), C['red_dark'])
    for side in (-1, 1):
        p0, p1 = sorted((side * plat[0], side * plat[1]))
        lined_panel(X(p0), Z(Z_BELT - .003), X(p1), Z(.064 if motor else .094))
        d0, d1 = sorted((side * door[0], side * door[1]))
        door_lower(X, Z, d0, d1, .062, Z_BELT)
    if motor:
        rect(base, X(-saloon), Z(.085), X(saloon), Z(.063), C['strip'])
        frame(base, X(-saloon), Z(.085), X(saloon), Z(.063), .8, C['gold'])
        text(base, 'ELEKTRICKÉ DRÁHY HLAVNÍHO MĚSTA PRAHY.', X(0), Z(.074),
             X(saloon) - X(-saloon) - 8, 9.5, C['ink'])
        top, bottom = Z(Z_BELT - .003), Z(.087)
    else:
        top, bottom = Z(Z_BELT - .003), Z(.094)
    small = layout['small_panel']
    for side in (-1, 1):
        p0, p1 = sorted((side * small, side * saloon))
        lined_panel(X(p0), top, X(p1), bottom, number='2172' if motor else None)
    lined_panel(X(-small + .002), top, X(small - .002), bottom, crest=True)
    rect(base, X(-a), Z(Z_BODY + .004), X(a), Z(Z_BODY), C['iron'])
    bleed(lower)

    X, Z = mapper(win, (-a, a), (Z_WIN, Z_EAVE))
    rect(base, X(-a), Z(Z_EAVE), X(a), Z(Z_WIN), C['cream'])
    for side in (-1, 1):
        p0, p1 = sorted((side * (plat[0] + .003), side * (plat[1] - .002)))
        window(X, Z, p0, p1, .151, .207, 2)
        d0, d1 = sorted((side * door[0], side * door[1]))
        mid = (d0 + d1) / 2
        for l0, l1 in ((d0, mid), (mid, d1)):
            window(X, Z, l0 + .002, l1 - .002, .150, .209, 1.5)
    pitch = 2 * saloon / layout['windows']
    for i in range(layout['windows']):
        c = -saloon + pitch * (i + .5)
        window(X, Z, c - pitch / 2 + .004, c + pitch / 2 - .004, .150, .207, 1.5, sash=True)
    bleed(win)


def paint_end(car, lower, win, motor):
    lengths = car['end_len']
    total = sum(lengths)
    X, Z = mapper(lower, (0, total), (Z_BODY, Z_BELT))
    rect(base, X(0), Z(Z_BELT), X(total), Z(Z_BODY), C['red'])
    if not motor:
        rect(base, X(0), Z(.092), X(total), Z(Z_BODY), C['yellow'])
        rect(base, X(0), Z(.093), X(total), Z(.091), C['red_dark'])
    rect(base, X(0), Z(Z_BODY + .010), X(total), Z(Z_BODY), C['iron'])
    rect(base, X(0), Z(.133), X(total), Z(.132), C['gold'])
    if motor:
        text(base, '2172', X(total / 2) + .8, Z(.114) + .8, 50, 18, C['red_dark'], condense=False)
        text(base, '2172', X(total / 2), Z(.114), 50, 18, C['gold'], condense=False)
    bleed(lower)

    X, Z = mapper(win, (0, total), (Z_WIN, Z_EAVE))
    rect(base, X(0), Z(Z_EAVE), X(total), Z(Z_WIN), C['cream'])
    s = 0
    for i, length in enumerate(lengths):
        x0, x1 = X(s) + 3, X(s + length) - 3
        rect(base, x0, Z(.209), x1, Z(.150), C['wood'])
        lit_glass(x0 + 2.5, Z(.209) + 2.5, x1 - 2.5, Z(.150) - 2.5, seats=False)
        if i == 2 and motor:
            sign_x = (x0 + x1) / 2
            rect(base, sign_x - 16, Z(.162), sign_x + 16, Z(.151), C['white'])
            frame(base, sign_x - 16, Z(.162), sign_x + 16, Z(.151), .6, C['black'])
            rect(glow, sign_x - 16, Z(.162), sign_x + 16, Z(.151), (0, 0, 0))
            text(base, '42', sign_x - 10, Z(.1565), 9, 7, C['black'], condense=False)
            text(base, 'OKRUŽNÍ JÍZDA', sign_x + 4, Z(.1565), 20, 3.5, C['black'])
        s += length
    bleed(win)


base[:] = C['cream']
paint_side(MOTOR, 'motor_side_lower', 'motor_side_win',
           dict(platform=(.177, .205), door=(.137, .177), saloon=.135, small_panel=.093, windows=5), True)
paint_side(TRAILER, 'trailer_side_lower', 'trailer_side_win',
           dict(platform=(.137, .160), door=(.100, .137), saloon=.098, small_panel=.066, windows=4), False)
paint_end(MOTOR, 'motor_end_lower', 'motor_end_win', True)
paint_end(TRAILER, 'trailer_end_lower', 'trailer_end_win', False)

x, y, w, h = regions['clerestory']
rect(base, x, y, x + w, y + h, C['cream'])
for wx in np.arange(x + 3, x + w - 14, 20):
    rect(base, wx, y + 3, wx + 14, y + h - 3, C['wood'])
    rect(base, wx + 1.2, y + 4.2, wx + 12.8, y + h - 4.2, (.92, .76, .46))
    rect(glow, wx + 1.2, y + 4.2, wx + 12.8, y + h - 4.2, (.55, .40, .20))
bleed('clerestory')

x, y, w, h = regions['route']
rect(base, x, y, x + w, y + h, C['black'])
frame(base, x, y, x + w, y + h, 2, (.18, .18, .18))
text(base, '42', x + w / 2, y + h / 2, w * .7, h * .62, C['white'], condense=False)
bleed('route')
x, y, w, h = regions['flag']
rect(base, x, y, x + w, y + h / 2, C['flag_gold'])
rect(base, x, y + h / 2, x + w, y + h, C['flag_red'])
bleed('flag')
for name in CHIPS:
    x, y, w, h = regions['chip_' + name]
    rect(base, x - 3, y - 3, x + w + 3, y + h + 3, C[name])
x, y, w, h = regions['chip_lens']
rect(glow, x - 3, y - 3, x + w + 3, y + h + 3, (1., .95, .80))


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


bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
for block in (bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.cameras, bpy.data.lights):
    for item in list(block):
        block.remove(item)
atlas = save_atlas(base, f'{ID}BaseColor')
emissive = save_atlas(glow, f'{ID}Emissive')

# --------------------------------------------------------------------------------------------
# Geometry: flat-shaded faces collected into one mesh.
verts, faces, face_uvs = [], [], []


def uv_of(px, py):
    return (px / SIZE, 1 - py / SIZE)


def chip(name):
    x, y, w, h = regions['chip_' + name]
    return uv_of(x + w / 2, y + h / 2)


def add_face(points, uvs):
    start = len(verts)
    verts.extend(Vector(p) for p in points)
    faces.append(list(range(start, start + len(points))))
    face_uvs.append(uvs)


def region_uv(name, s0, s1, t0=0., t1=1.):
    x, y, w, h = regions[name]
    return [uv_of(x + s0 * w, y + h - t0 * h), uv_of(x + s1 * w, y + h - t0 * h),
            uv_of(x + s1 * w, y + h - t1 * h), uv_of(x + s0 * w, y + h - t1 * h)]


def solid(outline2d, w0, w1, origin, U, V, color, caps=(True, True), side_regions=None):
    """Extrude a counter-clockwise outline in the (U, V) plane along W = U x V."""
    origin, U, V = Vector(origin), Vector(U).normalized(), Vector(V).normalized()
    W = U.cross(V)
    lo = [origin + U * u + V * v + W * w0 for u, v in outline2d]
    hi = [origin + U * u + V * v + W * w1 for u, v in outline2d]
    n = len(outline2d)
    for i in range(n):
        j = (i + 1) % n
        uvs = side_regions[i] if side_regions and side_regions.get(i) else [chip(color)] * 4
        add_face([lo[i], lo[j], hi[j], hi[i]], uvs)
    if caps[0]:
        add_face(list(reversed(lo)), [chip(color)] * n)
    if caps[1]:
        add_face(hi, [chip(color)] * n)


def box(center, size, color, caps=(True, True), side_regions=None):
    hx, hy, hz = (s / 2 for s in size)
    cx, cy, cz = center
    solid([(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)], cz - hz, cz + hz, (cx, cy, 0),
          (1, 0, 0), (0, 1, 0), color, caps, side_regions)


def rod(a, b, thickness, color):
    a, b = Vector(a), Vector(b)
    W = (b - a).normalized()
    U = W.cross(Vector((0, 0, 1)) if abs(W.z) < .9 else Vector((1, 0, 0))).normalized()
    V = W.cross(U)
    h = thickness / 2
    solid([(-h, -h), (h, -h), (h, h), (-h, h)], 0, (b - a).length, a, U, V, color, caps=(False, False))


def cylinder(center, axis, radius, depth, sides, color):
    W = Vector(axis).normalized()
    U = W.cross(Vector((0, 0, 1)) if abs(W.z) < .9 else Vector((1, 0, 0))).normalized()
    V = W.cross(U)
    ring = [(radius * math.cos(2 * math.pi * i / sides), radius * math.sin(2 * math.pi * i / sides))
            for i in range(sides)]
    solid(ring, -depth / 2, depth / 2, center, U, V, color)


def body_band(car, dx, z0, z1, side_name, end_name, grow=0., caps=(False, False), color=None):
    a, b, e = car['a'], car['b'] + grow, car['e'] + grow
    pts = [(x + dx, y) for x, y in outline(a, b, e)]
    lengths = car['end_len']
    total = sum(lengths)
    regions_for = {}
    if side_name:
        regions_for[0] = region_uv(side_name, 0, 1)
        regions_for[6] = region_uv(side_name, 0, 1)
        s = 0
        for k, length in enumerate(lengths):
            uvs = region_uv(end_name, s / total, (s + length) / total)
            regions_for[1 + k] = uvs
            regions_for[7 + k] = uvs
            s += length
    solid(pts, z0, z1, (0, 0, 0), (1, 0, 0), (0, 1, 0), color or 'red', caps, regions_for)


def roof(car, dx, cler_half):
    a, b, e = car['a'], car['b'], car['e']
    rings = [(Z_ROOF0, .006, .006), (Z_ROOF1, -.018, -.014), (Z_ROOF2, -.042, -.032)]
    pts = [[Vector((x + dx, y, z)) for x, y in outline(a, b + gb, e + ge)] for z, gb, ge in rings]
    for lower, upper in zip(pts, pts[1:]):
        for i in range(12):
            j = (i + 1) % 12
            add_face([lower[i], lower[j], upper[j], upper[i]], [chip('roof')] * 4)
    add_face(pts[-1], [chip('roof')] * 12)
    # Clerestory with small lit windows on both long sides and a slightly wider cap.
    cw = .030
    length = 2 * cler_half
    strip = region_uv('clerestory', 0, min(1, length * PX_PER_M / regions['clerestory'][2]))
    box((dx, 0, (Z_ROOF2 - .002 + Z_CLER) / 2), (length, 2 * cw, Z_CLER - Z_ROOF2 + .002), 'cream',
        caps=(False, False), side_regions={0: strip, 2: strip})
    box((dx, 0, (Z_CLER + Z_CLER_TOP) / 2), (length + .012, 2 * cw + .010, Z_CLER_TOP - Z_CLER), 'roof')


def underframe(car, dx):
    a, e, wb = car['a'], car['e'], car['wheelbase']
    box((dx, 0, (Z_FRAME + Z_BODY) / 2), (2 * (a + .6 * e), .120, Z_BODY - Z_FRAME), 'iron', caps=(True, False))
    for x in (-wb, wb):
        for y in (-.050, .050):
            cylinder((dx + x, y, .021), (0, 1, 0), .021, .008, 8, 'iron')
        for side in (-1, 1):
            box((dx + x, side * .061, .024), (.016, .007, .016), 'iron')
            box((dx + x, side * .061, .037), (.042, .005, .005), 'grey')
    for side in (-1, 1):
        box((dx, side * .060, .031), (2 * wb + .040, .004, .006), 'iron')


def car_details(car, dx, layout):
    a, b, e = car['a'], car['b'], car['e']
    door = layout['door']
    for sx in (-1, 1):
        for sy in (-1, 1):
            box((dx + sx * (door[0] + door[1]) / 2, sy * (b + .007), .049),
                (door[1] - door[0], .014, .005), 'wood')
            for x in door:
                rod((dx + sx * x, sy * (b + .004), .075), (dx + sx * x, sy * (b + .004), .200), .003, 'brass')
    nose = a + e
    for sx in (-1, 1):
        box((dx + sx * (nose + .003), 0, .056), (.008, .090, .010), 'iron')


def motor_extras(dx):
    a, e = MOTOR['a'], MOTOR['e']
    nose = a + e
    for sx in (-1, 1):
        cylinder((dx + sx * (nose + .004), 0, .088), (sx, 0, 0), .015, .008, 10, 'chrome')
        cylinder((dx + sx * (nose + .0085), 0, .088), (sx, 0, 0), .011, .002, 10,
                 'lens' if sx > 0 else 'lens_off')
        box((dx + sx * (nose + .007), 0, .015), (.010, .100, .006), 'wood')
        for y in (-.040, .040):
            rod((dx + sx * nose, y, Z_FRAME + .004), (dx + sx * (nose + .007), y, .016), .003, 'iron')
    # Route number box "42" above the leading platform.
    route = region_uv('route', 0, 1)
    box((dx + nose - .030, 0, Z_ROOF2 + .012), (.012, .036, .026), 'black', side_regions={1: route})
    # Two Prague flags on short poles at the leading corner.
    for y, yaw in ((.046, .25), (.058, -.20)):
        top = Vector((dx + nose - .016, y, Z_ROOF0 + .042))
        rod((top.x, top.y, Z_ROOF0), top, .0025, 'chrome')
        # The thin edge is the outline, so the two broad faces are side faces with flag UVs.
        U = Vector((-math.cos(yaw), math.sin(yaw), 0))
        V = Vector((0, 0, 1)).cross(U)
        center = top + U * .014
        flag = region_uv('flag', 0, 1)
        solid([(-.013, -.0008), (.013, -.0008), (.013, .0008), (-.013, .0008)], -.016, 0,
              center, U, V, 'red', side_regions={0: flag, 2: flag})
    # Diamond pantograph on the clerestory roof.
    zb = Z_CLER_TOP
    box((dx, 0, zb + .003), (.060, .044, .006), 'iron')
    for y in (-.020, .020):
        b0, l0, t0, r0 = (dx, y, zb + .006), (dx - .042, y, zb + .028), (dx, y, zb + .052), (dx + .042, y, zb + .028)
        for p, q in ((b0, l0), (l0, t0), (t0, r0), (r0, b0)):
            rod(p, q, .0035, 'orange')
    for x, z in ((-.042, .028), (.042, .028)):
        rod((dx + x, -.020, zb + z), (dx + x, .020, zb + z), .003, 'orange')
    rod((dx, -.042, zb + .054), (dx, .042, zb + .054), .004, 'iron')
    for sy in (-1, 1):
        rod((dx, sy * .020, zb + .052), (dx, sy * .020, zb + .054), .003, 'orange')
        rod((dx, sy * .042, zb + .054), (dx + .004, sy * .050, zb + .048), .003, 'iron')


def trailer_extras(dx):
    a, e = TRAILER['a'], TRAILER['e']
    for sx in (-1, 1):
        box((dx + sx * (a + e + .004), 0, .046), (.008, .050, .008), 'iron')


def build_car(car, dx, prefix, layout, cler_half):
    underframe(car, dx)
    body_band(car, dx, Z_BODY, Z_BELT, f'{prefix}_side_lower', f'{prefix}_end_lower', caps=(True, False))
    body_band(car, dx, Z_BELT, Z_WIN, None, None, grow=.003, caps=(True, True), color='cream')
    body_band(car, dx, Z_WIN, Z_EAVE, f'{prefix}_side_win', f'{prefix}_end_win')
    body_band(car, dx, Z_EAVE, Z_ROOF0, None, None, grow=.006, caps=(True, False), color='cream')
    roof(car, dx, cler_half)
    car_details(car, dx, layout)


motor_x = 0.
gap = .030
motor_rear = MOTOR['a'] + MOTOR['e'] + .007
trailer_front = TRAILER['a'] + TRAILER['e'] + .007
trailer_x = -(motor_rear + gap + trailer_front)
build_car(MOTOR, motor_x, 'motor', dict(door=(.137, .177)), .170)
motor_extras(motor_x)
build_car(TRAILER, trailer_x, 'trailer', dict(door=(.100, .137)), .125)
trailer_extras(trailer_x)
# Drawbar between the cars.
box(((-motor_rear + trailer_x + trailer_front) / 2, 0, .052), (gap + .012, .012, .006), 'iron')

mesh = bpy.data.meshes.new(ID)
mesh.from_pydata([tuple(v) for v in verts], [], faces)
uv_layer = mesh.uv_layers.new(name='UVMap')
for poly, uvs in zip(mesh.polygons, face_uvs):
    for loop_index, uv in zip(poly.loop_indices, uvs):
        uv_layer.data[loop_index].uv = uv
mesh.validate()
mesh.update()
for poly in mesh.polygons:
    poly.use_smooth = False

# Centre the set horizontally; the wheels stand on z = 0 like Ringhoffer240.
xs = [v.co.x for v in mesh.vertices]
ys = [v.co.y for v in mesh.vertices]
zmin = min(v.co.z for v in mesh.vertices)
shift = Vector(((max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2, zmin))
for vertex in mesh.vertices:
    vertex.co = (vertex.co - shift) * SCALE

mat = bpy.data.materials.new(f'{ID}Atlas')
mat.use_nodes = True
mat.use_backface_culling = True
nodes, links = mat.node_tree.nodes, mat.node_tree.links
bsdf = nodes.get('Principled BSDF')
tex = nodes.new('ShaderNodeTexImage')
tex.image = atlas
tex.interpolation = 'Linear'
links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
glow_tex = nodes.new('ShaderNodeTexImage')
glow_tex.image = emissive
glow_tex.location = (-300, -300)
links.new(glow_tex.outputs['Color'], bsdf.inputs['Emission Color'])
bsdf.inputs['Emission Strength'].default_value = 2.5
bsdf.inputs['Roughness'].default_value = .45
mesh.materials.append(mat)

tram = bpy.data.objects.new(ID, mesh)
bpy.context.scene.collection.objects.link(tram)
mesh.calc_loop_triangles()
triangle_count = len(mesh.loop_triangles)
dims = tuple(tram.dimensions)
assert len([o for o in bpy.data.objects if o.type == 'MESH']) == 1
assert len(mesh.uv_layers) == 1 and len(mesh.materials) == 1
assert triangle_count < 4000, triangle_count

# Preview lights (not exported): a spot from the headlight and a warm glow in the saloon.
nose_x = (MOTOR['a'] + MOTOR['e'] + .02 - shift.x) * SCALE
bpy.ops.object.light_add(type='SPOT', location=(nose_x, 0, .088 * SCALE), rotation=(0, math.pi / 2, 0))
bpy.context.object.name = 'Headlight preview'
bpy.context.object.data.energy = 6 * SCALE ** 2
bpy.context.object.data.spot_size = math.radians(40)
bpy.context.object.data.color = (1, .93, .78)
for x in (motor_x, trailer_x):
    bpy.ops.object.light_add(type='POINT', location=((x - shift.x) * SCALE, 0, .18 * SCALE))
    bpy.context.object.name = 'Saloon glow preview'
    bpy.context.object.data.energy = .4 * SCALE ** 2
    bpy.context.object.data.color = (1, .78, .45)
    bpy.context.object.data.shadow_soft_size = .05

bpy.ops.wm.save_as_mainfile(filepath=str(art / f'{ID}.blend'))

# Icon from the actual asset, with alpha and no backdrop.
for obj in [o for o in bpy.data.objects if o.type == 'LIGHT']:
    obj.hide_render = True
world = bpy.data.worlds.new('IconWorld')
scene = bpy.context.scene
scene.world = world
world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (.35, .39, .42, 1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value = .65
bpy.ops.object.light_add(type='AREA', location=(-.4, -.8, 1.0))
bpy.context.object.data.energy = 45
bpy.context.object.data.size = .9
bpy.ops.object.camera_add(location=(1.05, -1.25, .80))
camera = bpy.context.object
target = Vector((0, 0, .15 * SCALE))
camera.rotation_euler = (target - camera.location).to_track_quat('-Z', 'Y').to_euler()
camera.data.type = 'ORTHO'
camera.data.ortho_scale = .86 * SCALE
scene.camera = camera
scene.render.engine = 'CYCLES'
scene.cycles.samples = 24
scene.view_settings.view_transform = 'Standard'
scene.render.resolution_x = scene.render.resolution_y = 256
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.render.filepath = str(models / f'{ID}Icon.png')
bpy.ops.render.render(write_still=True)
print('RINGHOFFER2172_COMPLETE tris=', triangle_count, 'dimensions=', dims)
