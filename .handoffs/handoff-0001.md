---
handoff: "0001"
title: Verify the shorter Quota mug on Windows
created: 2026-12-30
mode: relevant
status: open
---

<handoff-summary>
Finish the 19 cm Quota mug on Windows. The model, FBX, atlases and plugin sources are on `dsi/quota-mug-19cm`. The Mac has no Unity editor or game. Rebuild the AssetBundle and plugin together, then verify the grip, drinking and floor contact in Lethal Company.
</handoff-summary>

## Context

Start with [README.md](../README.md), [AGENTS.md](../AGENTS.md) and [validation results](../docs/validation.md). The [model preview](../docs/images/quota-mug.jpg) shows the seven current looks. The hand preview and ship screenshot predate the change. The previous release binaries in `release-inputs/` still contain the taller mug.

## Task

1. Use a clean checkout of `dsi/quota-mug-19cm`. Close the Unity project. Run `./scripts/Build-Mod.ps1` from the repository root in PowerShell with Unity 2022.3.9f1, the game and the development profile available. Review `Builds/unity-build.log`, `Builds/MoreScrapItems/asset-validation.txt` and the regenerated prefab diff.
2. Expect 1,416 triangles, seven prints and a 0.255 × 0.190 × 0.190 m collider centred at (−0.0325, 0, 0). Check the Unity anchors in metres. CoffeeFull and CoffeeEmpty are at Y = ±0.065, SteamOrigin at Y = 0.070 and MouthPoint at (0, 0.093, 0.090).
3. Install the newly built ZIP in an isolated profile. Follow the [coffee mug test](../docs/spawn-testing.md#coffee-mug) on an empty slot. Enable `SpawnInShipForTesting` and `RunHoldingTest` with `HoldingTestItem = QuotaMug`. Check six valid gestures, seven valid states, no `MUG_TOTAL` errors and zero `MUG_FLOOR` clearance.
4. Capture the thumb, upper tab and rim at rest and mid-sip in both views. The rim moved down 15 mm while the thumb rest stayed put. Check the hand against the mask and camera. If the thumb clips, tune its rotations in `MugGrip.Hand` first. Existing profiles may override `ItemPosition`.
5. Drink standing, crouched and looking up and down, including the last sip and the empty attempt. Watch for clipping, coffee escaping or disappearing early, and steam after emptying. Check floor contact after dropping and reloading a copy of a save with a 22 cm mug.
6. Verify the grip, sip count and value with a second client if available. Check prints 4–7 from teammate distance in dim light, especially the small lettering on print 5.
7. After the test passes, retake `docs/images/ship-scrap.jpg` with the shorter mug and the same frame and tram for the two READMEs. Update the grip reference if the new captures are suitable.
8. Disable development spawns and holding tests. Record actual results, skipped checks and any fixes in `docs/validation.md`. Commit relevant changes separately. Keep game libraries and local builds out of Git. Leave merging, release preparation and tagging for explicit authorization.

## Conversation

The request was to make the mug look like a shorter Czech enamel camping mug. Preserve the 19 cm rim diameter, 25.5 cm width including the handle and five sips. The game design review precedes the Windows build and in-game acceptance.
