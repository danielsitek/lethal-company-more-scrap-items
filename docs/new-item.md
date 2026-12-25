# Add a scrap item

Use the same ID in filenames and code. This example uses `CopperBell`.

## 1. Prepare the assets

| Asset | Path |
| --- | --- |
| Blender source | `Art/CopperBell.blend` |
| FBX | `Assets/MoreScrapItems/Models/CopperBell.fbx` |
| 512 × 512 atlas | `Assets/MoreScrapItems/Textures/CopperBellBaseColor.png` |
| Transparent icon | `Assets/MoreScrapItems/Models/CopperBellIcon.png` |

Use one mesh named `CopperBell`, one UV map, and one material. Pack `CopperBellBaseColor.png` into the `.blend` and keep it identical to the external PNG.

From the project root, run the [Blender exporter](asset-workflow.md#editing-an-existing-model) with `--python scripts/Export-Edited-Model.py -- --project-root . --model CopperBell`. The ID must match the `.blend` filename. Commit each Unity `.meta` file with its asset.

## 2. Build the Unity model

Edit `Assets/MoreScrapItems/Editor/MoreScrapAssetBuilder.cs`.

- Add `MakeModel("CopperBell", 1.0f)`. Adjust the scale after checking the model in game.
- In `itemAssets`, add the prefab alongside the other prefabs and the icon alongside the other icons. The builder validates every `.prefab` entry.

## 3. Register the item

Edit `src/MoreScrapItems/Plugin.cs`.

- In `Awake`, bind the spawn weight and append a `Register` call with the ID, display name, unique numeric `itemId`, value range, item weight, and spawn weight. Preserve registration order because ship saves use list positions.
- In `Register`, set the grip, resting pose, and item properties. Registration fails if the ID has no hand position.
- For a simple item, add `"CopperBell" => prefab.AddComponent<PhysicsProp>(),` before the default `FrameProp` case in the `id` switch that creates the prop. The default requires a configured frame grip. Follow `MoonFrame` if the placed model differs from the held model.

## 4. Build and test

1. Close the project in Unity and run [`./scripts/Build-Mod.ps1`](../README.md#build-the-mod). Check the dimensions and triangle count in `Builds/MoreScrapItems/asset-validation.txt`.
2. Import the validated ZIP from `Builds/` into a test profile in r2modman. All players must use matching DLL and AssetBundle versions.
3. Check the texture, icon, scan result, pickup, grip, and floor placement. For [local testing](spawn-testing.md), enable `SpawnInShipForTesting` under `[Development]` and disable it afterwards.

For a public release, follow the [release checklist](release.md). Run `./scripts/Prepare-Release.ps1 -Version X.Y.Z` after testing and commit `release-inputs/` with the sources. Push `vX.Y.Z` only when requested.
