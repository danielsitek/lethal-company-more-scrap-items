# Editing and adding items

## Editing an existing model

1. Open the matching `.blend` in `Art/`. It contains the optimized mesh, the UV map, and the packed texture atlas. Keep the model's origin, scale, and axes.
2. Textures are in `Assets/MoreScrapItems/Textures`: `QuotaMugBaseColor.png`, `MoonFrameBaseColor.png`, and `Ringhoffer240BaseColor.png`. The frame has a portrait of Sirius in its picture area and color swatches at the bottom; the tram uses an atlas of color fields. When editing an atlas by hand, keep the UV mapping. Save the change both to the external PNG and to the texture packed in the `.blend`.
3. After manually changing a saved `.blend`, run the export command below. It keeps the edited mesh and overwrites the matching FBX in `Assets/MoreScrapItems/Models`; the existing `.meta` is left untouched. The export uses meters, forward `-Z`, and up `Y`.
4. In Unity, rebuild the bundle and then the installation ZIP as described in the main README.
5. In a clean development profile, check size, materials, scanning, pickup, grip, and dropping. A geometry change may require new `[Holding]` values and resting rotations.

For an edited mug, run from the project root:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --python scripts/Export-Edited-Model.py -- --project-root . --model QuotaMug
```

For the tram, change `--model` to `Ringhoffer240`. The script accepts the ID of any `Art/<ID>.blend`, and `--all` exports every model in turn. `MoonFrame` and `MoonFramePlaced` are two separate Blender files for one item; they share an atlas. `--all --validate-only` only validates the sources without writing any FBX.

Before exporting, the script checks for a single mesh, a single UV map and material, that the packed and external textures match, and the known dimensions needed for the in-game grip. If you change the dimensions on purpose, first check the grip and collision, then use `--allow-bounds-change`. The script exports **FBX** only; it does not overwrite the `.blend`, the atlas, or the icon. Save changed PNGs and the icon separately; after exporting, build the Unity bundle and the installation ZIP.

An optional second atlas `<ID>Emissive.png` (512 × 512, same UVs) holds the glowing parts; the exporter accepts it if it is packed and matches the external file. `Ringhoffer2172` uses it for the lit windows and the headlight. The Unity builder does not yet connect it to the material.

`Create-Ringhoffer2172.py` overwrites the `.blend`, both atlases, and the icon of motor car 2172 with its trailer; then export the FBX with `Export-Edited-Model.py --model Ringhoffer2172`. The scale of the whole set is the `SCALE` constant at the top of the script; after changing it, update `EXPECTED_SIZE` in `Export-Edited-Model.py` or export with `--allow-bounds-change`. Like `Ringhoffer240`, the FBX keeps the axis conversion on its root. The 2172 set is not yet in the Unity builder or the plugin, so the bundle does not contain it. Adding it to the builder also requires adding it to the `globalScale` 100 condition in `MakeModel` and connecting the emissive atlas to the material.

`Optimize-Models.py` uses the original files in `Art/Source` and overwrites the optimized mug and frame `.blend` files; do not run it after manual edits. `Create-Ringhoffer240.py` overwrites the tram `.blend`, FBX, atlas, and icon. For manual tram changes, use only `Export-Edited-Model.py`.

## Mug print variants

In the game, instead of QUOTA, the mug carries one of six "ai slop" labels. Each variant is a separate atlas `QuotaMugVariant<n>BaseColor.png` derived from `QuotaMugBaseColor.png`: the QUOTA label is painted over with enamel, the new label is placed in its spot, and the strip of color swatches stays unchanged. The model, UV map, and `.blend` do not change; the base atlas remains the prefab's default material.

The cut-out labels are in `Art/Source/QuotaMugLabels`. Recreate the atlases from them with:

```powershell
python scripts/Create-QuotaMugVariants.py
```

With `--sheet <image>`, the script first cuts the labels out of the supplied 748 × 1090 sheet according to `LABEL_BOXES`. One atlas pixel corresponds to 1.0 mm of circumference horizontally and 0.45 mm of height vertically, so the script stretches labels vertically by 2.25×. The right edge of a label must not go past x ≈ 305 px, or it extends under the handle.

For each `QuotaMugVariant*BaseColor.png` file, the builder creates a `Materials/QuotaMugVariant<n>.mat` material with the same settings as the base atlas and adds it to the bundle. The plugin loads all these materials, and after spawning, the `MaterialVariant` component picks one based on `NetworkObjectId`. All players therefore see the same variant without a network message. After a saved game is loaded, items get new IDs, so mugs on the ship may change their print. To add another variant, put a transparent `Label<n>.png` in `Art/Source/QuotaMugLabels` and run the script; no C# changes are needed.

The mug's inventory icon and the package icon show variant 1. After changing the model or the chosen print, render them again from the actual model with:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --python scripts/Render-QuotaMugIcon.py -- --project-root . --variant 1
```

The script creates `Assets/MoreScrapItems/Models/QuotaMugIcon.png` (512 × 512) and `packaging/icon.png` (256 × 256). Then rebuild the Unity AssetBundle and the installation ZIP.

## Textures and optimization

| Model | Original triangles | Optimized | Renderers | Materials |
| --- | ---: | ---: | ---: | ---: |
| QuotaMug | 2,892 | 604 | 4 → 1 | 1 |
| MoonFrame (held) | 1,868 | 40 | 19 → 1 | 1 |

The mug has a profile with 24 circumferential segments and a simplified handle. The label plate is removed; QUOTA is mapped with cylindrical UVs directly onto the mug body. The frame has a continuous, sharp-edged border without bevels. Sirius's portrait, the pins, and the miter joints are in the texture. The width, height, and origin of the held models are preserved; the frame lost roughly 1 mm of protruding pins.

Both models have one UV map, one mesh, and one HDRP/Lit material. The builder uses a 512 × 512 atlas with sRGB, BC7 for Windows, mipmaps, and Clamp, and disables the CPU copies (Read/Write) of the texture and mesh. Materials are single-sided; the front picture and the mug body have outward-facing normals. This reduces geometry and the renderer count; any change in FPS or total memory use has not been measured. With mipmaps, the two textures take roughly 683 KiB combined, excluding overhead. The placed frame variant adds no extra texture or material.

## Two frame poses

`MoonFrame.blend` is an upright model with a folded stand, used while held. `MoonFramePlaced.blend` is tilted 15° backward with an open stand, used when placed; it also has 40 triangles. Both use `MoonFrameBaseColor.png` and `MoonFrameAtlas.mat`. To change the picture, edit the shared atlas. To change the frame itself, edit both meshes or their shared function in the exporter.

The Sirius cut-out is in `Art/Source/SiriusPortrait.png`. When regenerating the models, `Optimize-Models.py` places it in the atlas's picture area. To recreate the cut-out from the original photo, use `scripts/Set-SiriusPortrait.py` with Python, Pillow, and NumPy. After editing the atlas by hand, run `scripts/Pack-MoonFrameAtlas.py` in Blender so both `.blend` files contain the same texture.

The Unity builder creates a third native prefab, `MoonFramePlaced`. The plugin adds `FramePresentation` only at runtime and, in a single MeshFilter, switches the mesh based on the game states `isHeld`, `isPocketed`, and `isHeldByEnemy`. Only one variant is ever rendered. The collider and scan box dimensions change at the same time. The in-game resting rotation is zero; the tilt is built into the geometry, and both bottom contact edges sit at the same height. Update the DLL and AssetBundle together.

## Regenerating from the original sources

The original models remain in `Art/Source`. To change the text label or the geometric picture, edit these sources and run the exporter:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --python scripts/Optimize-Models.py -- --project-root .
```

The exporter recreates `Art/QuotaMug.blend`, `Art/MoonFrame.blend`, `Art/MoonFramePlaced.blend`, the FBX files, atlases, and `Art/optimization-report.json`. It overwrites manual changes to these derived files. It generates textures by orthographically rendering the original label and picture without lights or shadows. They are not photographs of a lit model. The editable Blender models contain packed textures and paths relative to the repository.

After changing a model's complexity, adjust the profile or the decimation ratio in the exporter and rebuild in Unity. The resulting counts and dimensions are in `Builds/MoreScrapItems/asset-validation.txt`; the builder also verifies the UV map, a single renderer, a single material, and a texture with mipmaps.

## New item

A short walkthrough from Blender to an in-game test is in the [guide to adding an item](new-item.md).
