# Validation results

Each entry describes the build tested on that date. Use the [test guide](spawn-testing.md) for current checks and the [release checklist](release.md) to refresh `release-inputs/` before publishing.

## Flat-bottom Quota mug — 2026-12-30

- The [vertical section](images/quota-mug-section.png) cuts the Blender mesh through the handle and axis. The flat base spans 154 mm. The inside bottom lies 5 mm above the underside. The previous renders below predate this change.
- Blender 5.2.1 confirmed that the reimported FBX matched the source vertices to within 0.001 mm. The body and handle were closed, with consistent winding. Intersections were confined to the handle tabs. All 1,416 triangles had nonzero UV area.
- A .NET 8 harness sampled 241,801,560 coffee edge positions across fills, slopes and pours. The minimum radial clearance against the outer bend profile was 2.08 mm. This check used circular sections and did not account for individual wall facets. The empty surface settled horizontally at −91 mm, 4 mm above the underside.
- Unity 2022.3.9f1 rebuilt the bundle with seven BC7 prints. The mug still measured 255 × 190 × 190 mm. The Release plugin compiled without warnings and the ZIP passed validation.
- A local v81 host passed the hold, five sips, empty attempt and drop. All six gestures and seven states were valid. Coffee and steam disappeared after the fifth sip. `MUG_FLOOR` reported a gap of 0.0000 m. The two-player and old-save checks below were not repeated after the base changed.
- The [ship screenshot](images/ship-scrap.jpg) shared by the GitHub and Thunderstore READMEs was retaken in v81 with the flat-bottom mug, print 2, the landscape frame and a Christmas Ringhoffer 240. A temporary plugin arranged the items and camera on the ship.

## 19 cm Quota mug — 2026-12-30

- Blender 5.3.1 validated all 11 models. The reimported mug FBX matched the source vertices, UVs and all four anchors. It measured 255 × 190 × 190 mm with 1,416 triangles. The shorter upper tab preserved the grip. All seven [prints](images/quota-mug.jpg) and both icons were inspected in Blender renders.
- Four triangles on the handle ends had zero UV area. After planar mapping, the smallest UV triangle covered 2.92 square pixels. Both the body and handle were closed, with consistent normals and no self-intersections. They intersected only at the two attachment tabs.
- A geometric simulation sampled the edge of the coffee disc against the reimported 28-sided FBX wall at different fills, slopes and tilt directions. None of the 28,777,728 samples left a gap or crossed the outer wall. The highest point reached 93.24 mm or less above the origin, below the 95 mm rim.
- A local .NET 8 harness ran `MugCoffee` and `MugMotion` with stand-ins for Unity maths. Across 442,200 samples, the surface stayed above the inside bottom until the deliberate sink at the end of the last sip. The hidden level ended at −79 mm, 2 mm below the inside bottom and 12 mm above the underside.
- In the same harness the rim reached both mouth targets. The nearest mug vertex had to stay over 100 mm ahead of the simulated camera. Minimum distances for sips 1–5 and the empty attempt were 104.97, 105.04, 105.02, 104.99, 104.96 and 106.90 mm. The simulation did not include the hand or mask.
- Additional Blender renders show [four sips, two sips and the last sip at 45.34°](images/quota-mug-sips.jpg) and [prints 4–7 in dim light](images/quota-mug-dim.jpg). The smallest lettering was hard to read at the smaller scale. Check print 5 at teammate distance under game lighting.

### Windows build and v81 LAN tests

- `Build-Mod.ps1` rebuilt the AssetBundle in Unity 2022.3.9f1. The optional Project Patcher version lookup failed. The bundle, five audio clips and ZIP passed validation. The Release plugin compiled without warnings. Unity regenerated the prefab without a diff.
- The bundle report confirmed 1,416 triangles and seven 1024 × 1024 BC7 prints. In game, the collider measured 255 × 190 × 190 mm, centred at (−32.5, 0, 0) mm. In mug space, `CoffeeFull`, `CoffeeEmpty` and `SteamOrigin` were at Y = 65, −65 and 70 mm. `MouthPoint` was at (0, 93, 90) mm.
- A temporary test plugin drove the game in copies of `MoreScrapItems-Dev` with separate saves. The released 0.2.2 DLL and bundle saved a 22 cm mug after one sip and a drop. Loading a copy with the new build and test spawning off restored four sips worth 70. The bottom of the 19 cm mug touched `ShipInside` with 0.00000 m clearance.
- Before the thumb adjustment, switching slots after the first sip stopped the sequence. Re-equipping and joining from a second local instance both showed four sips worth 70 with the grip active. The hold ran at 2.5× speed for part of this test. The host drank crouched, looking 78° up and 65° down. Both instances showed 3 → 2 → 1 sips and 60 → 51 → 41 credits. The second player picked up the mug and finished it. Both saw 32.
- A drop with a displaced spectator camera measured 15.7 mm below the deck on the client. With the camera reset, a repeat client drop measured 0.00000 m clearance on both instances. The displaced view was only used for testing.
- With ship lights at 20% and the observer camera about 0.9 m from the mug, prints 4–7 were distinguishable. Small lettering on [print 5](images/quota-mug-print5.jpg) was difficult to read. The observer selected each material locally for this check.
- The original thumb intersected the lower rim. After rotating both thumb joints in `MugGrip.Hand`, samples of the posed glove mesh cleared the rolled rim by about 3 mm in [both views](spawn-testing.md#coffee-mug) at rest and during the first sip. The nearest samples above the flat handle were within 0.2 mm of it. These estimates use a circular rim cross-section and the highest-detail player mesh.
- The rebuilt plugin and ZIP passed the full 45-second hold, five sips, empty attempt and drop. All six `MUG_GESTURE` and seven `MUG_STATE` entries reported `valid=True`. Both instances showed 80 → 70 → 60 → 51 → 41 → 32 → 32. Coffee and steam disappeared after the last sip. Controls and camera reset after every gesture. No `MUG_TOTAL` errors or near-plane warnings appeared. `MUG_FLOOR` measured 0.0000 m.
- The final run repeated the standing sequence with a second local client. The old-save, interrupted, crouched, angled and handoff tests preceded the thumb-only change. No remote network, death or teleport test was run for this revision.
- Closing local instances together left `LCGeneralSaveData` incomplete. The test used the pre-run backup to restore settings and closed subsequent instances one at a time. Final hashes matched the backup for both settings files and all three existing saves. Development spawning and holding tests were disabled.

## More Scrap Items 0.2.0 release preparation — 2026-12-25

- Two Unity 2022.3.9f1 builds produced identical AssetBundles. All five audio clips passed the bundle checks. The first ZIP check caught a README edit during packaging. The full rerun passed.
- `Prepare-Release.ps1` built 0.2.0 against the local `MoreScrapItems-Dev` libraries without compiler warnings or errors. `Verify-ReleaseInputs.py` verified both binaries and all 410 tracked build inputs.
- `Validate-Release.py` passed for both the Windows ZIP and the ZIP rebuilt locally with `Package-Release.py`. Both archives contained the exact DLL and AssetBundle from `release-inputs/`. No new in-game tests were run for this release build.

## Floor placement and ship inventory — 2026-12-25

Tests used a local v81 LAN host, copies of `MoreScrapItems-Dev`, separate saves and a temporary test plugin at 2× speed. See the [placement and round checks](spawn-testing.md#check-placement-and-round-transitions).

- The old test row put the landscape frame in `ShipInside` and the mug in `GiantCylinderMagnet`. With floor checks, all 10 test spawns cleared the ship geometry and passed `TEST_SCAN_NODE`.
- The host picked up and discarded each item at one of three headings. All three pictures and the right sides of all six tram variants pointed towards the dropper (horizontal dot product 1.000). The mug stayed upright. Renderer clearance on the ship was within 0.2 mm for all 10 drops.
- At spawn weight 1000 per item, Experimentation seed `15386223` generated nine mod items. A 240 intersected a sloping `StairCollider` before the slope correction. Repeating the seed raised its centre by 11 mm. All nine cleared the scenery with a 2 mm inset on the collision boxes. A separate spawn test placed all seven models 3 cm and 17 cm from a temporary wall. All 14 cleared it.
- The host saved 10 items aboard in each of two slots. At the Company Building the test used the game's counter and server sale methods. The sale removed all 10 and earned 495 credits. On Experimentation the test teleported the player outside with each item and dropped it. All 10 had `isInShipRoom=False`. After each departure the ship was empty in orbit. Restarting with test spawning disabled restored neither set. The item IDs, mug sips and 240 looks keys were absent.
- A separate reload with cargo aboard put one 240 below the deck at Y = −0.905 m. With a short second ray above the wheels, a backup with the same placement restored that tram at Y = 0.241 m. All 10 objects rested on `ShipInside` at the original positions and prices.
- The Release build and ZIP validation passed. Sale and departure tests preceded the final clearance and reload adjustments. No second client, bell interaction, full map survey or test with other gameplay mods was included. Repeated drops can still overlap other scrap. A blocked moon spawn keeps its original point if no nearby position fits.

### PR #13 follow-up

- The test plugin lowered all six saved tram positions by 4 cm to simulate the old floor offset. All six reloaded on the deck at their original prices with zero measured clearance.
- With a temporary wall 50 cm to the player's left or right, the 2172 shifted 10 cm away from the wall and kept its right side facing the player. Without a wall the host dropped it directly ahead. None of the three drops intersected the scenery.
- A 240 dropped across a 2.33° test ramp and across the sloping stair collider on Experimentation cleared both surfaces. The centre was about 11 mm above each surface, consistent with contact at the uphill end.
- Setting the ship flags directly caused five `MUG_TOTAL` errors. Calling `SetItemInElevator` after assigning the test price fixed the totals. A raised seam on the ship initially lifted the mug by 34 mm. After limiting the lift to sloping surfaces, all six gestures and seven states passed, with no total errors and zero floor clearance.

## Quota mug, drinking, and seven prints — 2026-12-25

### macOS without Unity or the game

- Blender 5.3.1 ran `Create-QuotaMug.py` to generate the mug (1,332 triangles), coffee surface (84), eight 1024 × 1024 atlases, and icon. All 11 models passed `Export-Edited-Model.py --all --validate-only`. Reimported FBX positions, UVs, and normals matched the source. Renders from 12 angles showed no exposed backfaces. All seven prints passed visual inspection.
- The [grip and both gestures](images/quota-mug-grip.jpg) used a rig copy with estimated first-person hand scale and camera position. Fingers penetrated the handle by at most 1 mm. The mug stayed at least 9.6 cm ahead of the camera.
- Across 303,936 positions, the coffee surface met the exported walls without gaps or leaks.
- The plugin compiled cleanly against v81 reference libraries. The Unity builder only passed type checks against stubs.
- All 115 checks with game stubs passed, covering values, sips, interruptions, late joins, saves, floor height, and collected scrap totals. A 22-step scenario and 150 random games found no refills after drops, handoffs, death, or late joins.
- Audio checks covered waveforms, spectrum, and loudness.

### Windows and Lethal Company v81

- `Build-Mod.ps1` passed with Unity 2022.3.9f1 and local `MoreScrapItems-Dev` libraries. The plugin compiled without warnings. Unity generated materials, a prefab, and missing `.meta` files. The mug had 1,416 triangles, measured 0.255 × 0.220 × 0.190 m, and had seven 1024 × 1024 variants. ZIP 0.1.0 passed validation, including the new `MugSip1`, `MugSip2`, and `MugEmpty` checks.
- Tests used profile copies and separate saves, some at 1.5–2× speed. The final ZIP passed the [mug test](spawn-testing.md#coffee-mug) on an empty slot. All 10 objects passed `TEST_SCAN_NODE`. All six gestures and seven states reported `valid=True`. Value and total followed 80 → 70 → 60 → 51 → 41 → 32. The empty mug stayed at 32 with no coffee or steam. Camera and controls reset after every gesture. `MUG_FLOOR` measured 0.0000 m.
- After grip and motion adjustments, the rim at the mouth was about 11 cm ahead of the camera standing and 9 cm crouching. The near clip plane was 5 cm. Disabling material emission hid steam in the dark. Both sip WAVs and the empty sound passed listening checks. `AudioSource` confirmed playback on both clients. In-game mix levels were untested.
- A second local LAN instance joined mid-hold. Both players saw three sips worth 60, then two worth 51. Client screenshots showed the print, grip, and rim at the mask. Drops, handoffs, and slot changes preserved state. A forced mid-sip drop stopped motion and sound and restored controls.
- v81 adds value in `SetItemInElevator` and calls `OnBroughtToShip`. The mug enters `scrapDroppedInShip` only after a drop. Before the fix, the first sip left the total at 80 instead of 70. Tracking the collection day fixed this. On both instances, a change from 60 to 51 reduced totals by 9. After incrementing `daysSpent` as in `EndOfGame`, a change from 51 to 41 left totals unchanged. The test simulated a day change without playing two full missions.
- In a repeat LAN test, switching slots after one sip stopped the sequence with four sips worth 70. After simulating collection on both clients, including the late joiner, another sip left both values and totals at 60. The test incremented `daysSpent`, called `DespawnPropsAtEndOfRound(false)`, reset daily totals, and simulated exit and return via `SetItemInElevator`. Sips outside and aboard reduced the value to 51 and 41. Both new-day totals stayed at zero.
- Restarting with development spawning off restored mugs with 5, 3, and 0 sips worth 90, 68, and 32 respectively, plus both 240 looks. The original 0.1.0 DLL and AssetBundle from `release-inputs/` produced a save without sip data. The harness removed `HideAndDontSave` before saving so the game could find the instances. A mug worth 73 loaded full at 73 and dropped to 64 after one sip. New scrap total stayed at zero.
- Six moon spawns at weight 1000 and a ship drop during a sip via `DropAllHeldItems` and `TeleportPlayer` measured 0.0000 m clearance. Death during the empty gesture restored controls. Deviation on the departing ship was under 0.3 mm. The test used no actual teleporter.
- A separate angle test started with a sip before automation. A sharp upward turn failed the tilt check. The empty gesture and control reset passed with a steady upward view. Keep the player still during automation.
- The installed `MoreScrapItems-Dev` DLL and AssetBundle matched the ZIP. `QuotaMugRarity` was 35, both tests were off, and `HoldingTestItem` was empty. After restoration, checksums for three original saves and two general data files matched the backup.

### Known limitations

- Missing sip data or a mismatched mug count restores all mugs full at their saved values.
- The host counts a mug from a gift box opened aboard before the game assigns its value. This can skew the host's collected scrap total even without drinking. Sip counts and mug values remain correct.

## Sírius frames, seven pictures, and grip — 2026-12-25

### macOS without Unity or the game

- In Blender 5.3.1, `Create-SiriusFrames.py` generated three frames in two poses each (830, 798, and 1,770 triangles). All 11 models passed `Export-Edited-Model.py --all --validate-only`. Reimporting six FBXs confirmed dimensions, UVs, normals, and closed meshes without reversed faces. Splitting frame generation out of `Optimize-Models.py` preserved the mug's geometry, UVs, and atlas pixels.
- Photo edits affected only surroundings and fur brightness. The 366 × 254 px crop made `MoonFrame1` softer. Two paintings and Lord Sírius were generated from photos and compared with them.
- The [grip](images/sirius-frames-grip.jpg) used the tram rig copy with estimated first-person hand scale and stance. The hand cleared the picture and penetrated the frame by at most 3.5 mm. The centre stayed clear at 16:9 and 66° vertical FOV. Other players saw the frames at face height. The landscape frame obscured most of the face from the front.
- The plugin compiled cleanly against v81 references with an MMHOOK stub. The Unity builder only passed type checks against stubs. Tram grip settings stayed unchanged.

### Windows and Lethal Company v81

- Blender 5.2.1 validated all 11 models with `--all --validate-only` without rewriting newer sources. Two `Build-Mod.ps1` runs in Unity 2022.3.9f1 produced identical AssetBundles. The Release plugin compiled cleanly against local `MoreScrapItems-Dev` libraries. ZIP 0.1.0 passed `Validate-Release.py`. `release-inputs/` retained the previous version.
- All six FBXs imported normals. Each prefab had one renderer and one material. Base atlases and all seven variants used 1024 × 1024 BC7 textures with 11 mip levels. Unity dimensions below use X × Y × Z.

| Model | Held (m) | Placed (m) |
| --- | --- | --- |
| `MoonFrame` | 0.5208 × 0.3920 × 0.0650 | 0.5208 × 0.3873 × 0.1825 |
| `SiriusUpright` | 0.4060 × 0.5208 × 0.0650 | 0.4060 × 0.5108 × 0.2255 |
| `LordSirius` | 0.4060 × 0.5320 × 0.0651 | 0.4060 × 0.5216 × 0.2264 |

- Tests used profile copies and separate slots, some at 2.5× speed. All 10 objects passed `TEST_SCAN_NODE`. Each frame passed two [pickup and drop cycles](spawn-testing.md#frames). All 12 states reported `valid=True` and retained the picture. After a 0.1 mm height correction, `FRAME_FLOOR` measured 0.0000 m for portraits and 0.0000–0.0001 m for the landscape frame.
- At 1152 × 648 px the landscape corner and oval inscription initially fell outside the view. Moving the arm brought all frames and the thumb on the rail into view, leaving the centre clear. Inventory showed three distinct icons. The second player saw fingers behind the frame and the landscape frame covering most of the face.
- A late LAN joiner saw matching pictures but a held `MoonFrame` worth 310 instead of 135. v81 sorts values by distance from the world origin, and held positions differ between views. When the complete list includes a frame, the host now attaches network IDs. The client reorders values by ID for its scene and falls back to game order on mismatch. The save format is unchanged.
- After the fix, all 10 materials, names, and values matched on a mid-hold join. Switching between a frame and a Christmas 240 synced grip and lights. Both 240 looks passed eight `TRAM_STATE` checks in total, played the gong, and landed with 0.0000 m clearance. Compatibility with other value-sync mods was untested.
- Fifteen stub checks covered 64-bit IDs, 501 objects in reverse order, and fallback for missing, duplicate, or invalid data.
- The `v0.1.0` test save described below retained the mug (80), landscape frame (135), normal 240 (165), and shotgun (129, one shell).
- The final ZIP passed the late-join retest after the incomplete-data fallback changed. Installed `MoreScrapItems-Dev` binaries matched the ZIP. `MoonFrameRarity` was 30 and tests were off. Both restored general files and three original saves matched backup checksums.

### PR #9 follow-up

- Blender 5.2.1 created two separate `Builds/` preview directories with `--pictures`. The `--textures-only` run replaced picture 1 in both `MoonFrame` copies. The full `LordSirius` preview included an icon and geometry report. All four files passed `Export-Edited-Model.py --all --validate-only`. Project sources, icons, and textures stayed unchanged.
- `VariantTextures` accepted six or seven mug atlases. It rejected an empty set, a missing second landscape picture, and an extra fourth one. This build contained six mug prints and seven frame pictures.
- Sharing each frame's default texture with its first variant reduced the AssetBundle from 14,308,594 to 11,481,088 bytes. Bundled materials and `asset-validation.txt` values stayed unchanged.
- With stubs, `ShowsVariant` accepted landscape picture 3 for network ID 37. It rejected picture 1, a disabled renderer, an inactive object, and a missing `MaterialVariant` component.
- Two `Build-Mod.ps1` runs produced identical DLLs and AssetBundles. Both ZIPs passed validation. In v81 all 12 frame states passed exact material checks. All 10 items matched on a mid-hold landscape join. As in PR #8, the host logged a Netcode warning about missing `OnSpawn` for key 0. Tested IDs were 36–45.

### Lord Sírius background

- After extending the background and moving the subject 30 px left on macOS, the generator rebuilt the atlases, icon, and both `.blend` files. Meshes and FBXs stayed unchanged. All 11 models passed `Export-Edited-Model.py --all --validate-only`.
- On Windows, `Build-Mod.ps1` with Unity 2022.3.9f1 produced an 11,486,965-byte AssetBundle without changes under `Assets/`. The plugin compiled cleanly. ZIP 0.1.0 passed `Validate-Release.py`.
- In v81 at 1920 × 1080 px, both poses showed a continuous background without mirrored areas above the head or along the left edge. Both pickups showed `LordSiriusIcon`. All four `FRAME_STATE` checks reported `valid=True` and `LordSiriusVariant1`. Both `FRAME_FLOOR` readings were 0.0000 m.
- The test ran at 2.5× speed in a `MoreScrapItems-Dev` copy with a separate save. Installed binaries matched the ZIP and tests stayed off. Checksums for both restored general files and three original saves matched the backup.

## Ringhoffer 240 model, Christmas look, and lights — 2026-12-25

### macOS without Unity or the game

- In Blender 5.3.1, `Create-Ringhoffer240.py` generated the car (2,888 triangles), decoration (1,112), 512 × 512 atlases, and both icons. Dimensions were 0.540 × 0.1276 × 0.2419 m. The normal model matched photo references. No dimensioned drawing or documented Christmas look was available.
- All seven models passed `Export-Edited-Model.py --all --validate-only`. FBX reimport confirmed both meshes, triangle counts, dimensions, and four light anchors. A render with backface culling showed no holes in the floor, wheel arches, or guard frame.
- The [grip preview](images/ringhoffer240-grip.jpg) used the 2172 rig and hand pose with estimated first-person hand scale and camera position.
- The plugin compiled cleanly with a handwritten MMHOOK stub. The Unity builder only passed type checks.
- Game stubs verified saving and loading five tram looks, a legacy save without looks, an invalid record, and a load exception.

### Windows and Lethal Company v81

- Blender 5.2.1 validated all seven models with `--all --validate-only` without rewriting newer sources.
- Unity 2022.3.9f1 reported success despite failing to load `libvorbis64.dll` and omitting the gong. Switching the gong to PCM and checking both clips fixed the build. Burst JIT load error 4551 required `--burst-disable-compilation`. The AssetBundle manifest included the gong (83,790 samples at 44,100 Hz) and original bell (55,125 samples).
- Unity created the Christmas material and `.meta` files and updated the prefab, FBX scale, and normal material. `asset-validation.txt` confirmed 4,000 triangles including decoration, two renderers, and 0.5400 × 0.2419 × 0.1276 m. Both colour atlases used 512 × 512 BC7 with 10 mip levels.
- The Release plugin compiled cleanly against local game and `MoreScrapItems-Dev` libraries. ZIP 0.1.0 passed `Validate-Release.py`. Tests used its binaries in profile copies with separate saves. `release-inputs/` stayed unchanged.
- All eight objects passed `TEST_SCAN_NODE`. Both 240 looks had correct names and distinct icons. The first-person hand supported the centre from below. Windows and Christmas decorations glowed in the dark ship. Grip and brightness stayed unchanged.
- All eight [grip states](spawn-testing.md#trams) reported `valid=True`. The normal car showed one part, the Christmas car two. Pocketing hid all parts, switched off three lights, and released the grip. Both drops measured 0.0000 m clearance and logged `Ringhoffer240Gong` with `playing=True`. The source WAV had two audible strikes with decay. In-game mix levels were untested.
- A second local LAN instance joined while the host held the normal 240. Network IDs, looks, materials, names, and values matched for all six trams despite opposite chances (host 100%, client 0%). Grip applied immediately. The client saw grip and light changes on slot switches.
- The normal 240 (121) and Christmas 240 (213) shared a position. Restarting with development spawning off and all chances at 0% restored both looks and values and all eight items, including both 2172 and Mazacka looks.
- The `v0.1.0` migration test removed `HideAndDontSave` from test instances so the original DLL and AssetBundle could save them. Loading a copy at 100% Christmas chance retained the normal 240 (165), mug (80), frame (135), and shotgun (129, one shell).
- Separate 2172 and Mazacka runs at 2.5× speed passed 16 more states with `valid=True`. The trailer straightened on drop. All four trams played the original bell and landed with 0.0000 m clearance.
- Three original saves and two restored general files matched backup checksums. The `MoreScrapItems-Dev` DLL and AssetBundle matched the ZIP. Profile settings stayed unchanged with tests off.

### Automated Windows build

- Code Integrity events 3077 confirmed Smart App Control blocked unsigned Burst JIT libraries and `libvorbis64.dll`. Security settings stayed unchanged.
- [`Build-Mod.ps1`](../README.md#build-the-mod) with default arguments ran Unity 2022.3.9f1 with Burst compilation off, verified both clips, built the plugin, and validated the ZIP. The AssetBundle matched the in-game test byte for byte. The DLL had a newer commit ID in metadata and identical IL.
- Simulated Unity output stopped packaging on a nonzero exit, empty or stale bundle, missing completion marker, missing gong or bell, or FSBTool or Burst errors. An unchanged manifest with an older timestamp passed content validation.

### PR #8 follow-up

- Unity logged reimport of `Ringhoffer240Bell.wav` after switching the original bell to PCM. Both clips passed validation. Two Unity 2022.3.9f1 builds and ZIP checks passed. A full uncached import was untested.
- In PowerShell 5.1 and 7.6.9, a simulated broken first Python candidate triggered fallback to a working interpreter on PATH. An explicit broken `-PythonPath` failed.
- Blender 5.2.1 validated all seven models with modifiers applied. A temporary Array modifier extended the 240 decoration above the roof. The exporter rejected it even with `--validate-only`. The source stayed unchanged.
- In v81 two 240s shared coordinates. Marking the Christmas car (213) `deactivated` before saving left only the normal car (121) on reload. Clearing the flag, saving, and restarting restored both looks and values. Original saves and restored general data matched backup checksums.

## Ringhoffer 2172 Christmas look — 2026-12-25

### macOS

- In Blender 5.3.1, `Create-Ringhoffer2172.py` generated normal and Christmas 512 × 512 atlases for one model. Geometry, dimensions (1.094 × 0.1148 × 0.2273 m), and 3,992 triangles stayed unchanged. A dedicated roof-edge strip changed the UVs, `.blend`, FBX, and normal atlas. Across four views, the mean change in normal renders was at most 1.4 out of 255.
- Day and night references covered cars 2210, 2272, and 1419 from 2021–2026. No photo showed 2172 with this decoration. The trailer rear was estimated.
- All seven models passed `Export-Edited-Model.py --all --validate-only`.
- The Release plugin compiled cleanly against v81 NuGet references with an MMHOOK stub. With real BepInEx configuration, the DLL used November–February and selected Christmas on 95.0% of in-season draws and 5.0% off-season across 200,000 draws. Changing the 2172 season left Mazacka unaffected. Chances of 0% and 100% were deterministic.

### Windows and Lethal Company v81

- Blender 5.2.1 validated all seven models with `--all --validate-only` without rewriting newer sources.
- Windows blocked `Bee.TundraBackend.dll` during build plan regeneration. With the original input timestamp in the local Bee cache, Unity 2022.3.9f1 reused the plan, compiled the updated editor script, and rebuilt the AssetBundle. An uncached build remained unverified on this machine.
- `asset-validation.txt` confirmed 3,992 triangles, two renderers, and 1.0940 × 0.2273 × 0.1148 m. Both atlases used 512 × 512 BC7 with 10 mip levels. Unity created the Christmas material and four `.meta` files.
- The Release plugin compiled cleanly against local libraries. ZIP 0.1.0 passed `Validate-Release.py`. Two local LAN instances used `MoreScrapItems-Dev` copies and the ZIP binaries.
- All seven development spawns passed `TEST_SCAN_NODE`. The Christmas set scanned as `Christmas Ringhoffer 2172 tram` worth 165 and had a distinct sprig icon.
- In first person, the normal roof edge was continuous and light. Christmas lights showed on the front and along the windows in the dark ship. Daylight preserved the red and white livery. Glow intensity stayed unchanged.
- All 16 [grip checks](spawn-testing.md#trams) reported `valid=True` across two types, two looks, and four states. Pocketing hid models, extinguished lights, and released the grip. Re-equipping restored lights and grip. The trailer straightened on drop. All four trams played the bell and landed with 0.0000 m clearance.
- Late joins during holds of the normal 2172 and normal Mazacka applied grip immediately. Network IDs, materials, scan names, and values matched on all four trams despite opposite chances.
- On Experimentation, both weights at 1000 and host chances at 100% produced three Christmas sets and one Christmas Mazacka. A client at 0% saw the same looks and values. At 0% host chances, three new sets and two new Mazackas were normal.
- A new pre-landing save stored looks 1 and 2 for each type. Restarting with development spawning off and all chances at 0% retained one of each look per type. Migration from development saves without a stored 2172 look was untested.
- Simultaneous shutdown caused a write conflict on `LCGeneralSaveData.tmp`. Sequential shutdown avoided it. After restoring general data, all original files including three saves matched backup checksums.
- Installed `MoreScrapItems-Dev` binaries matched the ZIP. Tests were off, `HoldingTestItem` was empty, and both types used weight 12 and chances of 95% and 5%.

## Mazacka 5572, normal and Christmas — 2026-12-24

### macOS

- In Blender 5.3.1, `Create-Mazacka.py` generated both models (2,460 and 3,396 triangles, 0.6242 × 0.1203 × 0.2019 m), 512 × 512 atlases, and icons. Photo comparisons excluded the estimated Christmas right side and rear. All seven models passed `Export-Edited-Model.py --all --validate-only`. Both FBX reimports confirmed triangle counts, dimensions, and four light anchors.
- The [grip preview](images/mazacka-grip.jpg) used the 2172 rig and hand pose with estimated first-person hand scale and camera position. The offset compensated for the underside sitting 0.8 mm lower between the bogies at the palm.
- The Release plugin compiled cleanly against v81 NuGet references with an MMHOOK stub. An isolated test confirmed a season spanning New Year. Across 200,000 draws, Christmas rates were 95.1% in December and 5.0% in July.
- `MoreScrapAssetBuilder.cs` passed syntax and Unity/HDRP type checks. UnityEditor calls remained unverified.

### Windows and Lethal Company v81

- Blender 5.2.1 validated all seven models with `--all --validate-only` without rewriting newer sources.
- Unity 2022.3.9f1 produced identical AssetBundles twice. The first run logged a Burst library load error. The second passed with `--burst-disable-compilation`. Each prefab measured 0.6242 × 0.2019 × 0.1204 m and had one renderer, one material, two mipmapped 512 × 512 textures, and three lights. The normal model had 2,460 triangles and the Christmas model 3,396.
- ZIP 0.1.0 passed `Validate-Release.py` after aligning descriptions in `thunderstore.toml` and `packaging/manifest.json`. The Release plugin compiled cleanly against local libraries.
- In first person, the hand supported both looks between the bogies. The Christmas side print, light strings, and gold decoration stayed visible in the dark ship. Glow and grip settings stayed unchanged.
- Ship saves and held-item sync initially missed all mod items. Clearing `HideAndDontSave` inherited from LethalLib 1.2.0 made them discoverable. Netcode still rejected reparenting in `SyncShipUnlockablesClientRpc` on late joins. The plugin now lets the game move items aboard.
- Two local LAN instances used `MoreScrapItems-Dev` copies and identical ZIP binaries. Development spawning created six objects. `TEST_SCAN_NODE` confirmed `Mazacka tram` and `Christmas Mazacka tram`, each worth 165. Inventory icons differed.
- Both looks passed all four [grip states](spawn-testing.md#trams). Pocketing switched off three lights, hid the model, and released the grip. Re-equipping restored all three. Both drops measured 0.0000 m clearance and logged bell playback.
- A client joining while the host held the normal Mazacka immediately matched models, names, values, and grip. Picking up the Christmas tram also activated grip on the client. `NotServerException` did not recur.
- On Experimentation, `MazackaRarity = 1000` and both host chances at 100% produced five Christmas trams. With both chances at 0%, the client saw matching network IDs, looks, scan names, and values (46, 69, 50, 60, 54).
- Before landing, the host saved both looks at the same position as 1 and 2. Restarting with development spawning off and both chances at 0% restored all six items, including both Mazacka looks. Two new Mazackas on Experimentation were normal.
- The 2172 regression test reported `valid=True` in all four states. Both cars and three lights were visible while held. The trailer straightened on drop with 0.0000 m clearance.
- `MoreScrapItems-Dev` contained the verified ZIP binaries with tests off. Three original saves and general data matched backup checksums.
- Scanner components and audio source state confirmed names and playback. On-screen scan labels and bell audibility remained unverified.

### Code review follow-up

- The revised host test checked the requested look, active model, and scan name. Both Mazackas passed all four states. A client joining during a normal hold saw three lights and grip turn off and back on across slot switches for each look.
- A separate plugin copy without `ForceLook` spawned two normal trams at 0% Christmas chance. The test detected the wrong look and scan name on the second tram.
- An isolated shared collider test used both prefabs and Unity 2022.3.9f1 `Bounds` and `Vector3`. It accepted original bounds and a 1 mm shift. It rejected 3 cm shifts in either direction and 3 cm increases or decreases in size.
- Revised editor code compiled against project libraries. Windows application control blocked `Bee.TundraBackend.dll` (`0x800711C7`) during the Unity rebuild. In-game tests used the new DLL and previously validated AssetBundle. Models, textures, and prefabs stayed unchanged.

## Ringhoffer 2172 grip, trailer swing, and lights — 2026-12-24

### Windows and Lethal Company v81

- Unity 2022.3.9f1 with Burst compilation off built the prefab and AssetBundle. Validation confirmed 3,992 triangles, two renderers, one material, three lights, and 1.0940 × 0.2273 × 0.1148 m.
- The Release plugin compiled cleanly. `Validate-Release.py` verified ZIP 0.1.0. `MoreScrapItems-Dev` used both binaries from that ZIP. The new DLL requires both cars in the updated bundle.
- All four items spawned locally. `TEST_SCAN_NODE` confirmed names and values of 80, 135, 165, and 165. The first grab succeeded without an unknown hand rig warning.
- The initial grip hid the entire trailer. Moving the first-person right arm 12 cm up and 14 cm forward exposed the motor car, coupler, and upper trailer. The hand supported the car from below. The headlight pointed up and right. The trailer swung and stayed attached during turns and changes in view pitch.
- All four [grip states](spawn-testing.md#trams) reported `valid=True`. Switching to an empty slot turned off all three lights and released the grip. Switching back restored both. Dropping kept lights on, released the grip, and straightened the set. Centre clearance measured 0.0000 m. The log confirmed bell playback.
- Original settings were restored with tests off. Three saves and general data matched backup checksums.
- This run left extended walking and sprinting, a different grip after dropping, ladder and terminal use, another player's view, bell audibility, and manual scan labels unverified.

### Code review follow-up

- In Blender 5.2.1, hiding the trailer with H initially exported only the motor car despite a 3,992-triangle report. After the fix, validation and export rejected a hidden trailer and a pivot displaced by 5 m. Both errors preserved the target FBX checksum. A valid reimport confirmed both cars and the pivot. All five models passed `--all --validate-only`.
- Unity 2022.3.9f1 rebuilt the prefab and AssetBundle with pivot distance checks for both cars. Bundle contents stayed identical. The Release plugin compiled cleanly and the ZIP passed `Validate-Release.py`.
- In v81, `SyncAlreadyHeldObjectsClientRpc` supplies the hand anchor on join but leaves `playerHeldBy` unset. An isolated .NET test with game stubs resolved the holder via the anchor and restored the arm during 20 direct switches between two sets without animator updates.
- The in-game results above predate review. Late joins, direct switching between sets, and the new `TRAM_STATE` visible car count still required in-game checks at this point.

### Earlier macOS checks

- In Blender 5.3.1, the original generator reproduced the saved geometry and atlases before the 10% size increase. The two meshes had 2,502 + 1,490 = 3,992 triangles and unchanged atlases. Dimensions were 1.094 × 0.1148 × 0.2273 m. FBX reimport confirmed both meshes, five anchors, and 1.094 m length. All five models passed `Export-Edited-Model.py --all --validate-only`.
- Intersection checks at 5° intervals covered −10° to 85° pitch and ±45° sideways. Contact was confined to coupler heads within 19 mm of the pivot, except for slight contact between a few end triangles at 85° pitch and lateral angles of 36° or more.
- Isolated `TrailerPendulum` tests at 20, 60, and 300 FPS gave similar results. Walking at 4.6 m/s produced up to about 20° swing from vertical, a 180° turn about 24°, and a 9 m/s sprint the 35° limit. Swing settled in about 2 s after stopping. Teleporting caused no swing. The trailer hung vertically looking 30° up or 45° down. At 60° the joint limit left a 7–11° tilt.
- The plugin compiled cleanly against v81 NuGet references with an MMHOOK stub. `MoreScrapAssetBuilder.cs` changes only passed syntax checks.
- Blender grip renders used a public player rig copy and `HoldOneHandedItem` in first and third person. First-person hand scale and camera position were estimates.

## Ringhoffer 2172 with trailer 1419 — 2026-12-23

- Blender 5.2.1 on Windows validated all five models with `Export-Edited-Model.py --all --validate-only` without rewriting the newer source.
- Validation and export passed on a copy. Both rejected a missing emissive atlas, missing or hidden light anchor, and coincident headlight and target. Every failure left the target file unchanged.
- A repeat Unity build lost the nested prefab model. The builder now finishes texture import before inserting the FBX and names the nested object `TramSet`. Two subsequent Unity 2022.3.9f1 builds with Burst compilation off produced identical prefabs and passed three-light and emissive texture checks.
- The Unity model measured 0.9940 × 0.2065 × 0.1043 m with 3,992 triangles, one renderer, one material, and a 512 × 512 BC7 base atlas with 10 mip levels. The headlight used 35 lm and each interior light 8 lm.
- The 240 grip pointed the headlight at the player and cropped the front. The 2172 default changed to (0.01, 0.43, −0.05) m and (0°, 0°, 270°). The beam remained visible after switching to an empty slot.
- The Release plugin compiled cleanly. `Validate-Release.py` verified ZIP 0.1.0 metadata and contents. Both binaries were updated in `MoreScrapItems-Dev`.
- In v81 Local-only mode, all four items spawned, succeeded on first pickup, and dropped. The frame switched correctly across two cycles. Both trams logged `Ringhoffer240Bell` playback and 0.0000 m clearance. Both cars were visible in hand, the icon appeared in inventory, and interior lights and the beam were visible while held and after dropping.
- Initial scans lacked labels. Adding a dedicated kinematic body to `ScanNode` let `RaycastHit.transform` find the correct component for every item. `TEST_SCAN_NODE` confirmed names and values of 80, 135, 165, and 165. Right-clicking after the drop displayed `Ringhoffer 2172 tram` worth 165. Other on-screen labels, bell audibility, and a second client remained unverified.
- Development options were disabled after testing. Save checksums matched the backup.

## Sírius portrait — 2026-09-30

- A crop of the supplied photo replaced the picture in the shared atlas and frame icon. Both PNGs passed visual inspection.
- In Blender 5.2, both `.blend` files contained packed atlases identical to the external PNG. `Export-Edited-Model.py --all --validate-only` passed. Each pose retained 40 triangles.
- Unity 2022.3.9f1 rebuilt the Windows AssetBundle. Each pose had one renderer, one material, and a 512 × 512 BC7 atlas with 10 mip levels.
- The .NET Standard 2.1 plugin and ZIP built successfully. The display name became `Sírius frame`. The internal ID and configuration retained `MoonFrame`.
- In v81 LAN mode with `MoreScrapItems-Dev`, the log showed `TEST_SPAWN_COMPLETE Sírius frame`. First pickup and drop succeeded (`held=True`, `released=True`). Both pickups logged `FRAME_STATE expected=held; valid=True; mesh=MoonFrame` and both drops logged `expected=placed; valid=True; mesh=MoonFramePlaced`. The floor check reported `FRAME_FLOOR gap=0,0000; rendererCount=1`.
- The held portrait was upright and textured. The icon showed Sírius. Dark ship lighting obscured some black fur detail. The placed front view and a second client were untested. Development tests were disabled afterwards.

## Ringhoffer 240 — 2026-09-30

- The stylized single motor car used supplied photos and [Wikimedia Commons references](https://commons.wikimedia.org/wiki/Category:Tram_240_(Prague)). Historical accuracy was approximate.
- In Blender 5.2, `scripts/Create-Ringhoffer240.py` generated `Art/Ringhoffer240.blend`, FBX, a 512 × 512 atlas, and transparent icon. The 0.540 m source had one mesh, UV map, and material. `scripts/Create-RinghofferBell.py` synthesized the bell WAV.
- Unity 2022.3.9f1 rebuilt the AssetBundle. The prefab measured 0.54 × 0.31 × 0.20 m against a 0.52 m frame length. It had 2,364 imported triangles, one renderer, one material, and a BC7 atlas with 10 mip levels. The builder checked tram length.
- The .NET Standard 2.1 Release plugin compiled cleanly. The ZIP contained the DLL and updated AssetBundle. Registration used ID 71003, configurable spawn weight, and the bell as `dropSFX`.
- In v81, a local `MoreScrapItems-Dev` host verified spawning, pickup, and drop (`GRAB_ATTEMPT held=True`, `HOLD_TEST held=True`, `DROP_TEST released=True`). The entire car stayed visible in the right hand at offset (0.05, 0.20, −0.10). Dropping logged `Ringhoffer240Bell` with `playing=True` and `TRAM_FLOOR gap=0,0000`. Audibility and a second client were untested.
- On 2026-10-01 the default and test positions changed to (−0.05, 0.20, −0.10). The user confirmed the in-game fit. No release tag was created.

## More Scrap Items 0.1.0 — 2026-09-29

- [danielsitek](https://github.com/danielsitek) created both models, Blender sources, FBXs, icons, and a preview in Blender 5.2.2. Unity 2022.3.9f1 HDRP exported the AssetBundle with type information and built-in modules. The .NET Standard 2.1 Release plugin compiled cleanly.
- A local v81 host (Unity 2022.3.62f2) in a clean `MoreScrapItems-Dev` profile loaded the AssetBundle and registered both items via LethalLib 1.2.0. `TEST_SPAWN_COMPLETE Quota mug` and `TEST_SPAWN_COMPLETE Moon frame` confirmed network prefabs and assigned values. Registration, spawning, pickup, and drop produced no exceptions.
- Both items passed `HOLD_TEST` with `held=True` and `DROP_TEST` with `released=True` using the game's raycast, network grab, inventory, and animation.
- The mug faced up with its handle by the right hand. The mountains and moon were upright on the frame held by its lower corner. Rotation (0, 180, 90) compensated for the hand anchor. Positions were (0.015, 0.22, −0.02) for the mug and (0.18, 0.24, 0) for the frame.
- The automated test covered normal game pickup and drop. A second client, full playthrough, sale, and compatibility with all other `lethal_01` mods were untested.

## Model optimization — 2026-09-29

- Blender triangle counts fell from 2,892 to 606 for `QuotaMug` and 1,868 to 310 for `MoonFrame`. Each item had one mesh, UV map, and material, packed textures, and valid relative paths. Origins, rotations, scale, width, and height stayed unchanged. About 1 mm of protruding pins was removed from the frame.
- Blender previews confirmed legible QUOTA lettering, an open mug, an upright picture, and corrected frame overlaps.
- Unity 2022.3.9f1 built the Windows AssetBundle with 606 and 310 triangles, one renderer and one material each, and 512 × 512 BC7 atlases with 10 mip levels. The Release plugin and ZIP built without errors or warnings.
- In a clean v81 development profile, both items loaded, registered, spawned, and passed `HOLD_TEST held=True` and `DROP_TEST released=True`. The mug opened upward with its handle by the hand. The picture stayed upright with a lower-corner grip. Textures and materials displayed correctly. Grip settings stayed unchanged. Automatic testing was disabled afterwards.
- Total triangles fell from 4,760 to 916 and renderers from 23 to 2. New textures increased the AssetBundle from 942,843 to 1,145,432 bytes. FPS and total memory were unmeasured. The preceding test used the original geometry. This run omitted a second client and sales.

## Mug and two frame poses — 2026-09-29

- The 604-triangle mug used cylindrical body UVs for QUOTA without a separate sign. Both 40-triangle frame poses shared a texture and material. Each `.blend` had one mesh, one UV map, one material, a packed atlas with a relative path, and unchanged origin and axes.
- Previews showed sharp frame edges, textured mitres, and a 15° backward tilt with an open stand when placed. The entire QUOTA label was visible in hand.
- Unity 2022.3.9f1 built three Windows prefabs with 604, 40, and 40 triangles. Each had one renderer, one material, and a 512 × 512 BC7 atlas with 10 mip levels. The placed frame had deeper collision and scan boxes.
- The .NET Standard 2.1 Release plugin and ZIP built cleanly. The DLL and 1,118,896-byte AssetBundle were installed in `lethal_01` and `MoreScrapItems-Dev`.
- In a clean local v81 development profile, both items spawned and passed standard pickup and drop. Both frame cycles switched between `MoonFrame` in hand and `MoonFramePlaced` on the floor with one renderer in every state.
- Height adjustment reduced the gap from 0.0400 m to 0.0000 m on both drops. `RunHoldingTest` was disabled afterwards. A second client, sales, and compatibility with other main-profile mods were untested.

## Hand-edited mug — 2026-09-29

- Rim and handle joint edits in `Art/QuotaMug.blend` moved 53 vertices. The model retained 604 triangles, one UV map, one material, the packed atlas, origin, axes, and dimensions. Packed and external textures matched.
- `Export-Edited-Model.py` exported the saved mesh directly to `QuotaMug.fbx` without regenerating it from `Art/Source`. Unity 2022.3.9f1 built the Windows AssetBundle. The prefab had 604 triangles, one renderer, one material, and a 512 × 512 BC7 atlas with 10 mip levels. The Release plugin and ZIP built cleanly.
- In the local v81 development profile, the mug spawned and passed `HOLD_TEST held=True` and `DROP_TEST released=True`. The opening faced up, the handle joined the body, and QUOTA was fully readable. Both frame drops measured 0.0000 m clearance.
- Both binaries were updated in `lethal_01` and `MoreScrapItems-Dev`. Automatic testing was disabled afterwards. A second client was untested.

## Mug print variants — 2026-11-03

- `Create-QuotaMugVariants.py` generated six 512 × 512 atlases. Only the lettering area differed from `QuotaMugBaseColor.png`. The colour strip stayed unchanged.
- Three Blender Workbench views of `Art/QuotaMug.blend` with swapped atlases showed undistorted lettering clear of the handle.
- Unity 2022.3.9f1 built the Windows AssetBundle. `asset-validation.txt` confirmed 512 × 512 BC7 textures with 10 mip levels for `QuotaMugVariant1` through `QuotaMugVariant6`. Import created materials and `.meta` files without changing other tracked materials.
- The .NET Standard 2.1 plugin and ZIP built cleanly. Both binaries were installed in `MoreScrapItems-Dev`.
- The local v81 LAN host logged `TEST_SPAWN_COMPLETE Quota mug` without exceptions or `Missing QuotaMug material variants`. The user confirmed the held mug showed the "slop" print. `SpawnInShipForTesting` was disabled and the test save restored from backup.
- Inventory and package icons were rendered again from the saved model with variant 1 ("ai slop"). Each spawn kept the name `Quota mug` and selected one of six prints. A new `NetworkObjectId` on reload can change the print.
- A second client's print, persistence across reloads, and the updated in-game icon were unverified. The bundle and ZIP were rebuilt after the icon change. At the user's request, the game test was not repeated.
