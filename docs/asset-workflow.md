# Editing and adding items

## Editing an existing model

1. Open the matching `.blend` in `Art/`. It contains the optimized mesh, the UV map, and the packed texture atlas. Keep the model's origin, scale, and axes.
2. Keep the UV mapping when editing an atlas in `Assets/MoreScrapItems/Textures`. For textures packed in a model, save the change to both the external PNG and the packed copy. The [Christmas atlases for the 2172](#christmas-look-of-the-2172) are external PNGs only. Keep the everyday `BaseColor` and `Emissive` textures packed in `Ringhoffer2172.blend`.
3. After manually changing a saved `.blend`, run the export command below. It keeps the edited mesh and overwrites the matching FBX in `Assets/MoreScrapItems/Models`; the existing `.meta` is left untouched. The export uses meters, forward `-Z`, and up `Y`.
4. [Rebuild the Unity bundle and installation ZIP](../README.md#build-the-mod).
5. In a clean development profile, [test spawning and grip](spawn-testing.md). Check size, materials, scanning, pickup, and floor placement. Geometry changes may require new `[Holding]` values and resting rotations.

| Atlas filename prefix | Textures | Storage |
| --- | --- | --- |
| `QuotaMug`, `MoonFrame`, `SiriusUpright`, `LordSirius` | `BaseColor.png` | External PNG and packed copy |
| `QuotaMugVariant<n>`, `<frame ID>Variant<n>` | `BaseColor.png` | External PNGs only |
| `MugSteam` | `MugSteam.png` with alpha | External PNG only |
| `Ringhoffer240`, `Ringhoffer2172`, `Mazacka`, `MazackaChristmas` | `BaseColor.png`, `Emissive.png` | External PNGs and packed copies |
| `Ringhoffer240Christmas`, `Ringhoffer2172Christmas` | `BaseColor.png`, `Emissive.png` | External PNGs only |

For an edited mug, run from the project root:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --python scripts/Export-Edited-Model.py -- --project-root . --model QuotaMug
```

For the trams, use `--model Ringhoffer240`, `Ringhoffer2172`, `Mazacka` or `MazackaChristmas`. The script accepts the ID of any `Art/<ID>.blend`, and `--all` exports every model in turn. Each frame `<ID>` shares its atlas with `<ID>Placed`. Use `--all --validate-only` to check the sources without writing any FBX.

Keep one visible, selectable mesh per model. The 2172 (two cars), 240 (car and decoration), and mug (body and coffee) each require two. Give each mesh one UV map and share one material across all parts.

The exporter checks the meshes, packed and external textures, and grip dimensions. For intentional size changes, check grip and collision before using `--allow-bounds-change`. The exporter writes only the **FBX**. Save changed PNGs and the icon separately.

The trams require a second atlas, `<ID>Emissive.png` (512 × 512, same UVs). Pack it in each tram model and keep it identical to the external PNG. The Christmas materials for the two Ringhoffers use external files only. The Unity builder connects these atlases to the tram materials. The mug prints and frame pictures use only the base color map at runtime.

### Ringhoffer 240, everyday and Christmas

**Skip the first two commands after manual edits:** they overwrite the `.blend`, all four atlases and both icons.

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --python-exit-code 1 --python scripts/Create-Ringhoffer240.py -- --project-root .
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --python-exit-code 1 --python scripts/Create-Ringhoffer240.py -- --project-root . --look Christmas
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --python-exit-code 1 --python scripts/Export-Edited-Model.py -- --project-root . --model Ringhoffer240
```

- Both looks share one `.blend`, one FBX and one UV map. `--look Christmas` writes only the Christmas atlases and icon. Run both looks after changing the atlas layout. `--skip-icon` gives a quick preview.
- The FBX has two meshes sharing one material. Keep the names `Ringhoffer240` (2,888 triangles) and `Ringhoffer240Decoration` (1,112). The plugin shows the decoration only at Christmas. Unity sizes the shared collider from both meshes, so the exporter checks that the decoration stays inside the bounds of the car after modifiers are applied.
- Geometry is written in real meters and scaled once to `LENGTH` (0.540 m). After changing the size, update `EXPECTED_SIZE` in the exporter and `Ringhoffer240Length` in `MoreScrapAssetBuilder.cs`.
- The car follows [photos of the real 240](https://commons.wikimedia.org/wiki/Category:Tram_240_(Prague)). No drawing with dimensions was found, so the proportions are measured on a side photo and the metres are estimates.
- No photo of 240 in Christmas decoration was found. **That look is invented**, in the style of the decorated 2172.
- The fleet number, lining, truck, garland and wreath are Gemini images in `Art/Source/Ringhoffer240`; paint, wood and the crest come from `Art/Source/Ringhoffer2172`. The script lays them out and paints the lettering and bulbs itself.
- Keep the empties `LightHeadlight`, `LightHeadlightTarget`, `LightSaloon` and `LightPlatform`.
- The grip is the one of the 2172: [preview](images/ringhoffer240-grip.jpg).
- `Create-Ringhoffer240Gong.py` synthesises its gong from partials measured on an [Edinburgh tram gong](https://freesound.org/s/448366/). No recording of a historic Prague tram was found. The other two trams keep `Ringhoffer240Bell.wav`.
- Keep both short clips in PCM format in Unity. The default Vorbis importer needs `libvorbis64.dll` and can leave a clip out of the bundle if the encoder fails to load. Check both clips in `Builds/MoreScrapItems/asset-validation.txt` after rebuilding.
- The 240 was released without a saved look, so its item must not set `saveItemVariable`: older saves would then load wrong values. `ShipItemStore` keeps the look under a separate key in the save file.

### Ringhoffer 2172 with trailer 1419

Run these commands from the project root. **Skip the first command after manual edits.** It overwrites the `.blend`, both atlases and the icon of motor car 2172 with its "krasin" trailer 1419. The second command validates the saved model and exports the FBX.

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --python-exit-code 1 --python scripts/Create-Ringhoffer2172.py -- --project-root .
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --python-exit-code 1 --python scripts/Export-Edited-Model.py -- --project-root . --model Ringhoffer2172
```

To regenerate only the Christmas atlases and icon, add `--look Christmas` to the first command. For texture or icon changes alone, skip the FBX export and rebuild the Unity bundle and installation ZIP.

The model has 3,992 triangles. The truck mechanics are painted on the atlas to give the tram the appearance of a hand-held toy.

- Geometry is written in real meters and scaled once at the end; `LENGTH` (1.094 m over the couplers) sets the finished size. After changing it or the shape, update `EXPECTED_SIZE` in `Export-Edited-Model.py`, and `Ringhoffer2172Length` in `MoreScrapAssetBuilder.cs` if the length changed.
- Dimensions come from published drawings of sister cars 2051 and 1404. That 1419 is the trailer in the July 2024 line 42 set is likely but not confirmed.
- Paint, wood, canvas, iron, fleet numbers, and the crest are images generated with Gemini, stored in `Art/Source/Ringhoffer2172`. The script tints them and paints the lining, lettering, and layout itself, so it needs no network access.
- The windows are real openings with a modeled interior. The material is single-sided, so every visible surface needs its own outward-facing polygon.
- The cars are two rigid meshes, `Ringhoffer2172` and `Ringhoffer2172Trailer`, sharing one material and the origin of the whole set. Keep both names. The plugin hangs the trailer on the `TrailerPivot` empty between the coupler heads. Keep it within 2 cm of a vertex on each head. No armature is needed.
- `TrailerPendulum` moves the held trailer (gravity, damped inertia). `MaxSway` keeps it within 35° of the vertical; lower it or `Inertia` for a calmer trailer. The joint limits, −10° to 85° in pitch and ±45° sideways, keep the cars from intersecting; check them again after changing the car ends or the coupler.
- `HandGrip` turns the wrist and fingers after the game's one-handed animation. In first person it also moves the right arm 12 cm up and 14 cm forward relative to the camera so the coupler stays in view. Keep this pose and the default `[Holding]` values in sync.
- Keep five visible, selectable empties named `TrailerPivot`, `LightHeadlight`, `LightHeadlightTarget`, `LightMotorSaloon` and `LightTrailerSaloon`. The headlight and target must occupy different positions. The exporter includes them in the FBX, and `AddTramLights` in the Unity builder places HDRP lights there. The Blender lights are only a preview. Tune brightness and range in `AddTramLights`, and the glow in `AddEmission`.

The builder puts the prefab with its lights into the bundle. The game hides only the renderers of a pocketed item, so `LitTramProp` turns the lights off in the inventory and back on when the tram is taken out or dropped.

#### Christmas look of the 2172

Both looks share the model, the UV map and `Ringhoffer2172.fbx`; only the atlases, the glow and the icon differ. There is no separate `.blend`. `--look Christmas` writes `Ringhoffer2172ChristmasBaseColor.png`, `Ringhoffer2172ChristmasEmissive.png` and `Ringhoffer2172ChristmasIcon.png` and leaves the everyday files alone.

- After changing the layout of the atlas, run the generator for both looks and export the FBX again. The two pairs of atlases must match the same UV map.
- The `eave` region unrolls half of a roof edge, so a garland runs round the rounded ends without smearing. Its lowest rows belong to the trailer, the rest to the motor car.
- Cars [2210](https://dopravacek.eu/2021/11/27/i-v-letosnim-roce-vypravil-dpp-do-prazskych-ulic-flotilu-vanocnich-vozu-dohromady-je-zdobi-vice-nez-13-tisic-svetylek/) and [2272](https://mhd86.cz/2026/12/02/vanocni-flotila-dpp-je-v-provozu-do-prazskych-ulic-vyjelo-deset-vozidel-a-souprav/) provided references for garlands, red and gold baubles, warm lights, the illuminated roof crest, and the Prague sightseeing sign. Trailer 1419 ran behind 2272 in December 2026 with cool white lights around the red panels and warm lights along the roof. Keep the original livery on [unwrapped historic cars](https://www.dpp.cz/spolecnost/pro-media/tiskove-zpravy/detail/278_2826-dpp-tuto-sobotu-rozsviti-vanocni-vozy-novinkami-jsou-nazdobena-stanice-metra-krizikova-a-prani-deti-z-detskych-domovu).
- No photo of 2172 with this decoration was found, and the end panel of the trailer was not visible in any. The sprigs there are estimated. The star on the roof and the window stickers are left out because the model has no surface for them.
- The garland and the sprig are Gemini images on a magenta background, `christmas_garland.png` and `christmas_sprig.png` in `Art/Source/Ringhoffer2172`. The script paints every bulb itself.
- The Unity builder makes `Ringhoffer2172ChristmasAtlas.mat` from the two atlases (`MakeChristmasMaterial`), and the plugin puts it on both cars (`TramSetProp`).

### Mazacka 5572, everyday and Christmas

The same two steps generate and export the lubricating tram. **Skip the first command after manual edits:** it overwrites both `.blend` files, all four atlases and both icons.

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --python-exit-code 1 --python scripts/Create-Mazacka.py -- --project-root .
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --python-exit-code 1 --python scripts/Export-Edited-Model.py -- --project-root . --model Mazacka
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --python-exit-code 1 --python scripts/Export-Edited-Model.py -- --project-root . --model MazackaChristmas
```

- Add `--model Mazacka` or `--model MazackaChristmas` to the first command to regenerate one look, and `--skip-icon` for a quick preview.
- Geometry is written in real meters (14 m body, bogies 6.4 m apart) and scaled by `SCALE`. The models have 2,460 and 3,396 triangles. After changing the size, update `EXPECTED_SIZE` in the exporter and `MazackaLength` in `MoreScrapAssetBuilder.cs`.
- Keep both looks aligned to the same origin and outer dimensions. The plugin uses the everyday collider for both. The Unity builder rejects a difference over 2 mm at either the minimum or maximum corner of their local collider bounds.
- The everyday look follows photos of car 5572 from 2021–2022. The Christmas look follows photos from December 2026; its right side and rear were not visible in them and are estimated. Sponsor logos are left out.
- Paint, metal, bogies, the winter market frieze and the greeting are Gemini images stored in `Art/Source/Mazacka`. The script lays them out and paints stripes, numbers, signs and light strings itself.
- Keep the empties `LightHeadlight`, `LightHeadlightTarget`, `LightSaloon` and `LightCargo`. The cargo light is a work lamp behind the cab on the everyday tram and the golden glow of the skyline on the Christmas one.
- The plugin puts both prefabs into one item and shows one of them (`MazackaProp`). The grip is the one of the 2172, held between the bogies: [preview](images/mazacka-grip.jpg).

For manual tram changes, use only `Export-Edited-Model.py`.

## Quota mug

`scripts/Create-QuotaMug.py` builds the mug, its atlases and both icons from the pictures in `Art/Source/QuotaMug` and the labels in `Art/Source/QuotaMugLabels`. It overwrites manual edits in `Art/QuotaMug.blend`. The former mug is still in `Art/Source/QuotaMug.blend`.

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --python scripts/Create-QuotaMug.py -- --project-root .
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --python-exit-code 1 --python scripts/Export-Edited-Model.py -- --project-root . --model QuotaMug
```

The second command writes the FBX. It is needed after every change of the mesh.

To render only the 256 × 256 Thunderstore icon from the saved model and existing textures, run this command. It writes `packaging/icon.png` and leaves the Blender file and Unity assets unchanged.

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --python-exit-code 1 --python scripts/Create-QuotaMug.py -- --project-root . --package-icon-only
```

- `--textures-only` keeps the mesh and rewrites the atlases, the packed copy and the icons. `--skip-icon` leaves out the icons.
- The model has two meshes with one 1024 × 1024 atlas: `QuotaMug` (1,332 triangles) and the coffee surface `QuotaMugCoffee` (84) with its origin in the centre. Prefab scale is 1, so the sizes in Blender are the sizes in the game: 0.255 × 0.190 × 0.190 m (width including the handle × rim diameter × height).
- The [vertical section](images/quota-mug-section.png) shows the flat 154 mm base and the rolled rim. The base and wall are both 5 mm thick. The outer and inner bends share a centre and have nominal radii of 12 and 7 mm.
- `CoffeeFull` and `CoffeeEmpty` mark the nominal coffee levels on the straight wall. At the end of the last sip, the surface levels out and sinks just below the inside bottom. `SteamOrigin` marks the start of the steam and `MouthPoint` marks the drinking point on the rim. Keep the measurements in `MugCoffee.cs` and `MugMotion.cs` in sync with the mesh and FBX empties.
- `MugSteam.png` holds four wisps in a 2 × 2 grid. The builder creates the transparent `MugSteam.mat`; `CoffeeSteam` draws it on four quads and sets the opacity.
- `python scripts/Create-MugSounds.py` regenerates `MugSip1.wav`, `MugSip2.wav` and `MugEmpty.wav` (needs NumPy). Keep them imported as PCM, like the tram gong.

### Prints

The mug has seven looks. To change or add one, put a transparent `Label<n>.png` in `Art/Source/QuotaMugLabels`, set its enamel, rim, handle and speckle colours in the `LOOKS` table of the script and run it. The print faces away from a right-handed holder (+Y). The holder sees plain enamel. The base atlas and inventory icon use variant 1. `PACKAGE_LOOK` selects the Thunderstore icon's print (2 for the Ringhoffer 240, 3 for the Mazacka).

For each `QuotaMugVariant*BaseColor.png` file, the builder creates a `Materials/QuotaMugVariant<n>.mat` material and adds it to the bundle. After spawning, the `MaterialVariant` component picks one based on `NetworkObjectId`. All players therefore see the same variant without a network message. After a saved game is loaded, items get new IDs, so mugs on the ship may change their print.

### Coffee, price and saves

- `CoffeeMugProp` counts the sips. A click travels through the game's own item use, so every client changes the count and the price at once; only the visible level waits for the gesture. Late joiners get the count in the spawn message.
- The mug was released without a saved value, so its item must not set `saveItemVariable`: older saves would then load wrong values. `ShipItemStore` keeps the sips under its own key. A mug from a save without the key is full and keeps its saved price.
- `MugMotion.cs` holds the keys of both gestures and `MugGrip.cs` the hand pose. Compare the [in-game views](spawn-testing.md#coffee-mug) after changing the rim or handle.

## Textures

The builder uses sRGB atlases with BC7 for Windows, mipmaps, and Clamp, and disables the CPU copies (Read/Write) of textures and meshes. The mug and the frames use 1024 × 1024 pixels, the trams 512 × 512. Materials are single-sided. With mipmaps, one 512 × 512 atlas takes roughly 341 KiB and one 1024 × 1024 atlas 1.33 MiB, excluding overhead.

## Sírius frames

| Item ID | Shape | Pictures | Triangles per pose |
| --- | --- | ---: | ---: |
| `MoonFrame` | Landscape, carved walnut | 3 | 830 |
| `SiriusUpright` | Upright, green lacquer | 3 | 798 |
| `LordSirius` | Oval, antique gold | 1 | 1,770 |

One script generates all six `.blend` files, the atlases and the icons. **It overwrites manual edits.** Export the FBX of each changed model afterwards.

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --python-exit-code 1 --python scripts/Create-SiriusFrames.py -- --project-root .
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --python-exit-code 1 --python scripts/Export-Edited-Model.py -- --project-root . --model MoonFrame
```

- **To swap a picture**, replace its PNG in `Art/Source/SiriusFrames` and run the first command with `--textures-only`. Meshes and FBX stay as they are. Landscape pictures are 1536 × 1024, the others 1152 × 1536; the Lord is masked by an oval inscribed in his picture.
- `Art/Source/SiriusFrames/LordSiriusFull.png` is the full Lord Sírius painting (1086 × 1628), including the lower part that the frame crops off. `LordSirius1.png` is its top 1086 × 1448 pixels scaled to 1152 × 1536. The generator does not read the full painting.
- To preview a different set of pictures, add `--pictures <directory>` and optionally `--id MoonFrame` to the first command. Each run writes to a new `Builds/SiriusPreview-*` directory. With `--textures-only`, it repacks copies of the saved models there.
- To add a picture, also raise the counts in `Create-SiriusFrames.py` and in `FrameVariantCount` in `MoreScrapAssetBuilder.cs`. The plugin finds the materials by name.
- The generator copies picture 1 to the default atlas. The Unity builder shares that texture between the default and first variant materials while both PNGs are byte-identical.
- `MaterialVariant` picks the picture from `NetworkObjectId`, as for the mug. Frames must not set `saveItemVariable`, because `MoonFrame` was released without it.
- Paint relief shading, gilding, and wear into the base colour. Use the [texture settings](#textures) for atlas sizes.
- The photos keep the real dog; only the surroundings were cleaned and blurred. The striped socks, the gouache and Lord Sírius were painted by an image model from photos.
- Keep the outer size, and keep the lower side rails plain, because the thumb rests there. The poses are in `FrameGrip.cs`: [preview](images/sirius-frames-grip.jpg).

`<ID>.blend` is upright with a folded stand and is used while held. `<ID>Placed.blend` is tilted 15° backward with an open stand and is used when placed. At runtime, `FramePresentation` switches the mesh in a single MeshFilter based on the game states `isHeld`, `isPocketed`, and `isHeldByEnemy`. The collider and scan box dimensions change at the same time. The in-game resting rotation is zero; the tilt is built into the geometry, and both bottom contact edges sit at the same height. Update the DLL and AssetBundle together.

## Checking the result

The triangle counts and dimensions after a Unity build are in `Builds/MoreScrapItems/asset-validation.txt`. The builder also verifies UVs, one renderer per part, one shared material, the anchors, and a texture with mipmaps.

## New item

A short walkthrough from Blender to an in-game test is in the [guide to adding an item](new-item.md).
