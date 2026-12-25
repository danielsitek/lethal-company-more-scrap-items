"""Export saved, manually edited Art/<ItemId>.blend files to Unity FBX models.

Examples:
  blender --background --python scripts/Export-Edited-Model.py -- --project-root . --model Ringhoffer240
  blender --background --python scripts/Export-Edited-Model.py -- --project-root . --all

The script only reads .blend sources. It does not regenerate them or rebuild Unity.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

parser = argparse.ArgumentParser()
parser.add_argument('--project-root', type=Path, required=True)
selection = parser.add_mutually_exclusive_group(required=True)
selection.add_argument('--model', help='Item ID / Art/<ItemId>.blend filename stem')
selection.add_argument('--all', action='store_true', help='Validate and export every Art/*.blend model')
parser.add_argument('--validate-only', action='store_true', help='Check sources without writing FBX files')
parser.add_argument('--allow-bounds-change', action='store_true',
                    help='Accept changed dimensions after reviewing the Unity collider and in-game grip')
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
root = args.project_root.resolve()
art_dir = root / 'Art'
models_dir = root / 'Assets/MoreScrapItems/Models'
textures_dir = root / 'Assets/MoreScrapItems/Textures'
report_path = art_dir / 'optimization-report.json'
report = json.loads(report_path.read_text(encoding='utf-8')) if report_path.is_file() else {}
# Generated models without an optimization-report entry: expected size in metres (x, y, z; None = unchecked).
EXPECTED_SIZE = {'Ringhoffer240': (.540, .1276, .2419), 'Ringhoffer2172': (1.094, .1148, .2273),
                 'Mazacka': (.6242, .1203, .2019), 'MazackaChristmas': (.6242, .1203, .2019)}
# Sirius frames and the mug use a 1024 px atlas, everything else 512. Both poses share the atlas <Id>BaseColor.png.
FRAME_BOUNDS = {   # contract of the grip and the collider: (min, max) in metres; the open stand sets the depth of the placed pose
    'MoonFrame': ((-.186, -.0165, -.140), (.186, .030, .140)),
    'SiriusUpright': ((-.145, -.0165, -.186), (.145, .030, .186)),
    'LordSirius': ((-.145, -.0165, -.190), (.145, .030, .190)),
}
# Z-up trams built like Ringhoffer240 keep the axis conversion on the FBX root instead of baking it.
UNBAKED_AXIS_MODELS = {'Ringhoffer240', 'Ringhoffer2172', 'Mazacka', 'MazackaChristmas'}
# Models made of several rigid meshes; every other model has exactly one, named after the item.
MODEL_PARTS = {'Ringhoffer240': ('Ringhoffer240', 'Ringhoffer240Decoration'),
               'Ringhoffer2172': ('Ringhoffer2172', 'Ringhoffer2172Trailer'),
               'QuotaMug': ('QuotaMug', 'QuotaMugCoffee')}
# Parts with an origin of their own; the plugin lowers and tilts the coffee around the middle of its surface.
PART_LOCATION = {'QuotaMugCoffee': (0, 0, .080)}
# Empties the asset builder and the plugin use as lights, joints and marks. Trams also need an emissive atlas.
MAZACKA_ANCHORS = ('LightHeadlight', 'LightHeadlightTarget', 'LightSaloon', 'LightCargo')
MODEL_ANCHORS = {
    'Ringhoffer240': ('LightHeadlight', 'LightHeadlightTarget', 'LightSaloon', 'LightPlatform'),
    'Ringhoffer2172': ('TrailerPivot', 'LightHeadlight', 'LightHeadlightTarget', 'LightMotorSaloon', 'LightTrailerSaloon'),
    'Mazacka': MAZACKA_ANCHORS, 'MazackaChristmas': MAZACKA_ANCHORS,
    'QuotaMug': ('CoffeeFull', 'CoffeeEmpty', 'SteamOrigin', 'MouthPoint'),
}

if args.model:
    if Path(args.model).name != args.model or args.model in ('.', '..') or not args.model.isidentifier():
        parser.error('--model must be a plain item ID, for example Ringhoffer240')
    names = [args.model]
else:
    names = sorted(path.stem for path in art_dir.glob('*.blend'))
    if not names:
        parser.error(f'No .blend models found in {art_dir}')


def check_and_export(name):
    source = art_dir / f'{name}.blend'
    target = models_dir / f'{name}.fbx'
    if not source.is_file():
        raise RuntimeError(f'{name}: missing Blender source {source}')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == 'MESH']
    parts = MODEL_PARTS.get(name, (name,))
    required_anchors = MODEL_ANCHORS.get(name, ())
    if sorted(obj.name for obj in meshes) != sorted(parts):
        raise RuntimeError(f'{name}: expected exactly these mesh objects: {", ".join(parts)}.')
    meshes.sort(key=lambda obj: parts.index(obj.name))
    # FBX applies modifiers. Validate their result, but select the original objects for export.
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = [obj.evaluated_get(depsgraph) for obj in meshes]
    for obj, result in zip(meshes, evaluated):
        mesh = result.data
        mesh.calc_loop_triangles()
        if not mesh.loop_triangles or len(mesh.uv_layers) != 1 or len(mesh.materials) != 1:
            raise RuntimeError(f'{obj.name}: expected triangles, one UV map, and one material.')
        if not obj.visible_get() or obj.hide_select:
            raise RuntimeError(f'{obj.name}: the mesh must be visible and selectable for export.')
        location = PART_LOCATION.get(obj.name, (0, 0, 0))
        if (obj.hide_render or any(abs(v - w) > 1e-6 for v, w in zip(obj.location, location))
                or any(abs(v) > 1e-6 for v in obj.rotation_euler)
                or any(abs(v-1) > 1e-6 for v in obj.scale)):
            raise RuntimeError(f'{obj.name}: keep the mesh visible at location {location}, without rotation or scale.')
    triangles = sum(len(obj.data.loop_triangles) for obj in evaluated)

    material = evaluated[0].data.materials[0]
    if any(obj.data.materials[0] != material for obj in evaluated):
        raise RuntimeError(f'{name}: all parts must share one material.')
    if not material or not material.use_nodes:
        raise RuntimeError(f'{name}: expected a node-based material with one packed atlas.')
    images = [node.image for node in material.node_tree.nodes
              if node.type == 'TEX_IMAGE' and node.image]
    frame = name.removesuffix('Placed')
    is_frame = frame in FRAME_BOUNDS
    expected_texture_id = frame if is_frame else name
    atlas_size = 1024 if is_frame or name == 'QuotaMug' else 512
    base_texture = (textures_dir / f'{expected_texture_id}BaseColor.png').resolve()
    emissive_texture = (textures_dir / f'{expected_texture_id}Emissive.png').resolve()
    allowed = {base_texture, emissive_texture}
    paths = [Path(bpy.path.abspath(image.filepath)).resolve() for image in images]
    is_tram = 'LightHeadlight' in required_anchors
    if is_tram and emissive_texture not in paths:
        raise RuntimeError(f'{name}: missing required emissive atlas {emissive_texture.name}.')
    if paths.count(base_texture) != 1 or len(set(paths)) != len(paths) or not set(paths) <= allowed:
        raise RuntimeError(f'{name}: expected one packed atlas {base_texture} and at most one matching Emissive atlas, got {paths}.')
    for image, texture in zip(images, paths):
        if image.packed_file is None:
            raise RuntimeError(f'{name}: atlas {texture.name} must be packed into the .blend.')
        if (not texture.is_file() or
                hashlib.sha256(image.packed_file.data).digest() != hashlib.sha256(texture.read_bytes()).digest()):
            raise RuntimeError(f'{name}: packed and external atlas differ; save both as {texture} before exporting.')
        if tuple(image.size) != (atlas_size, atlas_size):
            raise RuntimeError(f'{name}: expected a {atlas_size}x{atlas_size} atlas, got {tuple(image.size)}.')

    anchors = {a.name: a for a in bpy.context.scene.objects if a.type == 'EMPTY' and (a.name.startswith('Light') or a.name in required_anchors)}
    if required_anchors:
        for key in required_anchors:
            if key not in anchors or not anchors[key].visible_get() or anchors[key].hide_select:
                raise RuntimeError(f'{name}: expected a visible, selectable empty named {key}.')
    if is_tram:
        lamp = anchors['LightHeadlight'].matrix_world.translation
        target_pos = anchors['LightHeadlightTarget'].matrix_world.translation
        if (target_pos - lamp).length < 1e-6:
            raise RuntimeError(f'{name}: the headlight and its target must be at different positions.')
    if 'TrailerPivot' in required_anchors:
        pivot = anchors['TrailerPivot'].matrix_world.translation
        for obj in evaluated:
            if not any((obj.matrix_world @ v.co - pivot).length <= .02 for v in obj.data.vertices):
                raise RuntimeError(f'{name}: TrailerPivot must be within 2 cm of both coupler heads.')

    vertices = [obj.matrix_world @ vertex.co for obj in evaluated for vertex in obj.data.vertices]
    low = Vector(min(v[i] for v in vertices) for i in range(3))
    high = Vector(max(v[i] for v in vertices) for i in range(3))
    if name == 'Ringhoffer240':
        # Unity sizes the shared collider from both meshes, even when the decoration is hidden.
        car = [evaluated[0].matrix_world @ vertex.co for vertex in evaluated[0].data.vertices]
        if any(min(v[i] for v in car) > low[i] + .001 or max(v[i] for v in car) < high[i] - .001 for i in range(3)):
            raise RuntimeError(f'{name}: the decoration must stay inside the bounds of the car.')
    if not args.allow_bounds_change:
        if is_frame:
            contract_low, contract_high = FRAME_BOUNDS[frame]
            # Both poses keep the width and stand on the same floor line; the tilt only lowers the top.
            axes = (0,) if name != frame else (0, 1, 2)
            if (any(abs(low[i]-contract_low[i]) > .002 or abs(high[i]-contract_high[i]) > .002 for i in axes)
                    or abs(low.z-contract_low[2]) > .0005 or high.z > contract_high[2] + .0005):
                raise RuntimeError(f'{name}: expected the bounds {FRAME_BOUNDS[frame]}, got {tuple(low)}, {tuple(high)}.')
        if name in report:
            previous = report[name]['bounds']
            if any(abs(low[i]-previous[0][i]) > .002 or abs(high[i]-previous[1][i]) > .002
                   for i in range(3)):
                raise RuntimeError(f'{name}: bounds changed; review held pose and collision, then use --allow-bounds-change.')
        elif name in EXPECTED_SIZE:
            size = high - low
            if any(expected is not None and abs(size[i] - expected) > .002
                   for i, expected in enumerate(EXPECTED_SIZE[name])):
                raise RuntimeError(f'{name}: expected size {EXPECTED_SIZE[name]} m, got {tuple(round(v, 4) for v in size)}; '
                                   'use --allow-bounds-change after reviewing the size.')

    bpy.ops.object.select_all(action='DESELECT')
    for obj in [*meshes, *anchors.values()]:
        obj.select_set(True)
        if (obj.name in parts or obj.name in required_anchors) and obj not in bpy.context.selected_objects:
            raise RuntimeError(f'{name}: could not select {obj.name} for export.')
    if args.validate_only:
        print(f'MANUAL_MODEL_VALID {name}: {triangles} triangles, dimensions={tuple(high-low)}')
        return
    if not target.parent.is_dir():
        raise RuntimeError(f'{name}: missing Unity Models directory {target.parent}')
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.export_scene.fbx(
        filepath=str(target), use_selection=True, object_types={'MESH', 'EMPTY'},
        axis_forward='-Z', axis_up='Y', apply_unit_scale=True,
        bake_space_transform=name not in UNBAKED_AXIS_MODELS, add_leaf_bones=False,
        use_mesh_modifiers=True, mesh_smooth_type='FACE',
        path_mode='STRIP', bake_anim=False,
    )
    print(f'MANUAL_MODEL_EXPORT_COMPLETE {name}: {triangles} triangles -> {target}')


for model_name in names:
    check_and_export(model_name)
