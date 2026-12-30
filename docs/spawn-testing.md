# Test item spawning and grip

## Spawn items on the ship

When running multiple local clients, back up `%USERPROFILE%\AppData\LocalLow\ZeekerssRBLX\Lethal Company\LCGeneralSaveData` with the game closed. Separate profiles and save slots share this settings file. Quit one instance at a time and wait for it to exit before closing the next.

1. Open the **MoreScrapItems-Dev** profile in r2modman. Edit `BepInEx/config/danielsitek.more-scrap-items.cfg`.
2. Under `[Development]`, set `SpawnInShipForTesting = true` and `RunHoldingTest = false`.
3. Select **Start modded → LAN → Host → Local-only**. Use an empty save slot. After a few seconds, expect 10 objects near the host. Each of the seven items spawns once, with a second copy of each tram for its Christmas look.
4. Check `BepInEx/LogOutput.log` for `TEST_SPAWN_COMPLETE` and `TEST_SCAN_NODE` for every object. The latter confirms that a raycast on the `ScanNode` layer reaches the correct name and value. To verify the on-screen labels, step back a few metres, face the items, and right-click.
5. Check all three `TEST_FRAME_VARIANT` entries for `valid=True` and the displayed picture material.

| Item | Test value |
| --- | ---: |
| Full mug | 80 |
| Each rectangular frame | 135 |
| Oval frame | 310 |
| Each tram, either look | 165 |

If the log says `Ship save and late-join searches cannot find`, the game cannot find the item when saving the ship or syncing a late joiner. Check whether the instance inherited `HideAndDontSave` from LethalLib.

## Check placement and round transitions

1. Face the open aisle during test spawning. Check that the mug, frames and trams all rest on the floor, clear of the walls and ship equipment. If the log reports `No clear ship floor`, restart with more space in front of the host.
2. Pick up each item and drop it on clear floor. Turn and repeat. The mug should stay upright. Pictures should face you with the stand behind them. Each tram should show its right side, with the headlight to your right. In the automated test, expect `DROP_FACING` with `upright=True` and an angle close to zero for frames and trams.
3. Save in orbit. Disable `SpawnInShipForTesting` and `RunHoldingTest` before restarting. The development option creates **new** copies on every game launch. Verify the original items are still aboard.
4. On Experimentation, inspect newly generated items near walls, shelves and stairs. Check both ends of the 2172 and the back of each frame. Raise spawn weights temporarily for a larger sample. Drop the 2172 with a wall about 50 cm to your left, then to your right. It should shift away from the wall. Drop a 240 across a gentle slope and check that its uphill end clears the floor.
5. Leave some ship items outside, keeping one as a control aboard. Return alive and depart. Wait for the ship to reach orbit, then check the cargo before and after a restart. Only the retained item should remain from the test set.
6. Repeat with a fresh set at the Company Building. Wait for the sale and the credit increase before departing. Check the ship in orbit and after reloading. Sold items must stay gone.

## Run the automated grip test

Keep `SpawnInShipForTesting = true` and set `RunHoldingTest = true` before launch. Set `HoldingTestItem` to one ID below or leave it empty to test all items. Restart the game with an empty save slot for each new ID.

Stand still and keep the active slot unchanged unless testing an interruption. The test picks up the item, holds it for 45 seconds, runs the item-specific checks, then drops it. It reloads `[Holding]` every second during the hold. Check `HOLD_TEST` for `held=True` and `DROP_TEST` for `released=True`.

### Trams

Test each tram separately. Leave an adjacent slot empty. After 45 seconds the test switches to that slot, switches back one second later, then drops the tram after two more seconds. Other players should see both switches.

| `HoldingTestItem` | Expected grip | Position and rotation keys |
| --- | --- | --- |
| `Ringhoffer240` | [Support the centre from below](images/ringhoffer240-grip.jpg) | `Ringhoffer240GripPosition`, `Ringhoffer240GripRotation` |
| `Ringhoffer2172` | Support the motor car from below, thumb on the near side. The trailer swings from the coupler. Check [first person](images/ringhoffer2172-grip-first-person.jpg) and [both sides](images/ringhoffer2172-grip-both-sides.jpg). | `Ringhoffer2172GripPosition`, `Ringhoffer2172GripRotation` |
| `Mazacka` | [Support the underside between the bogies](images/mazacka-grip.jpg) | `MazackaPosition`, `MazackaRotation` |

All three trams share `Ringhoffer2172HandRotation` and `Ringhoffer2172FingerCurl` (thumb, knuckles, fingertips in degrees). The plugin ignores `Ringhoffer2172Position` and `Ringhoffer2172Rotation`.

Check four `TRAM_STATE` entries for `Normal`, then four for `Christmas`. Each must report `valid=True` and a `look` matching `requested`. For the 2172, the test checks both cars' materials.

| State | `lit` | `grip` | `visible` for 2172 | `visible` for 240 (normal / Christmas) | `visible` for Mazacka | Trailer |
| --- | ---: | --- | ---: | ---: | ---: | --- |
| `held` | 3 | True | 2 | 1 / 2 | 1 | Hanging |
| `pocketed` | 0 | False | 0 | 0 / 0 | 0 | Hidden and straight |
| `reequipped` | 3 | True | 2 | 1 / 2 | 1 | Hanging |
| `placed` | 3 | False | 2 | 1 / 2 | 1 | Straight |

- The Christmas 240 has separate car and decoration meshes. Check `TRAM_DROP_AUDIO` for playback and `TRAM_FLOOR` for zero clearance. The 2172 measurement uses the centre of the entire set.
- Pick up another item and verify that the normal hand animation returns.
- Switch directly between two 2172 sets several times. The arm must stay in the same position.
- Join while another player holds a 2172. Their hand must support the motor car before the first slot switch.

### Frames

Test `MoonFrame`, `SiriusUpright`, and `LordSirius` in turn. Compare the [Blender preview](images/sirius-frames-grip.jpg) with the in-game grip. The thumb rests on the front rail, fingers stay behind the frame, and the upright picture leaves the crosshair clear. Adjust `<ID>GripPosition` and `<ID>GripRotation`.

1. Let the test pick up and drop the frame twice. All four `FRAME_STATE` entries must show `valid=True` and the same material. Expect `grip=True` while held and `grip=False` after each drop. Both `FRAME_FLOOR` readings must be within 0.1 mm of zero.
2. Join as a second player while the host holds the landscape frame. Check the grip from the other player's view. After the drop, compare pictures and scan values on both clients. Repeat with a different frame.
3. After the test, switch directly between a frame and a tram in adjacent slots. The hand must return to the same corner of the frame and the pocketed tram's lights must turn off.

### Coffee mug

Set `HoldingTestItem` to `QuotaMug`. After the 45-second hold, the test takes five sips, tries once more with the empty mug, then drops it. Compare the 19 cm mug with the in-game views below. The thumb should rest on the handle and clear the upper tab and rolled rim. Check the thumb rotations in `MugGrip.Hand` before changing `QuotaMugGripPosition` or `QuotaMugGripRotation`. The plugin ignores `QuotaMugPosition` and `QuotaMugRotation`.

| First person | Teammate |
| --- | --- |
| [Holding](images/quota-mug-hold.jpg) | [Holding](images/quota-mug-hold-remote.jpg) |
| [Mid-sip](images/quota-mug-sip.jpg) | [Mid-sip](images/quota-mug-sip-remote.jpg) |

**First run.** Stand still and start with a full mug. Automatic drinking requires all five sips.

- Expect `valid=True` on all six `MUG_GESTURE` and seven `MUG_STATE` entries. The values must follow 80 → 70 → 60 → 51 → 41 → 32 → 32, including the empty attempt.
- No near-plane warning should follow `MUG_CAMERA`. A `MUG_TOTAL` error means the collected scrap total changed unexpectedly. After the drop, `MUG_FLOOR` must show zero clearance.

**Second run.** Switch slots after the first sip and wait a few seconds. The test must stop. Switch back and verify that four sips remain.

**Manual checks**

1. Drink standing, crouching, and looking sharply up and down. The rim must reach the mouth without camera clipping. The visor must tilt with the view, coffee must stay inside the mug, and steam must be faint and dark in unlit areas.
2. Open the menu, try switching slots, and try dropping the mug mid-sip. After the gesture, the view must level out and both controls must work. Repeat after death or teleportation mid-sip.
3. Have a second player check the gesture, sip sound, and readable print. The coffee level and value must match on both clients. Fingers must not clip through the handle. Repeat with the second player joining when the mug is partly empty.
4. Bring a new mug aboard and drink before the first drop. Both players' collected scrap totals must decrease by the same amount as the mug's value. Drop it and have the second player pick it up. The level and value must stay unchanged.
5. In the next round, take the same mug outside, drink, return it to the ship, and drink again. Check after each step that neither player's collected scrap total changed.
6. Save the ship with full, partly empty, and empty mugs and a Christmas 240. Reload and verify each level, value, and the tram's look. A mug from a 0.1.0 save must load full at its saved value.
7. Check floor contact after a moon spawn, a normal drop, death, and teleportation.

## Test seasonal tram selection

Development spawns force both looks. Test selection on newly generated moon scrap. The host's date and settings apply.

1. Under `[Spawn]`, set `Ringhoffer240Rarity`, `Ringhoffer2172Rarity`, and `MazackaRarity` to `1000`.
2. Under each of `[Ringhoffer240]`, `[Ringhoffer2172]`, and `[Mazacka]`, set `ChristmasChanceInSeason` and `ChristmasChanceOffSeason` to `100`. Launch the game. Every new tram on the moon must have the Christmas look.
3. Quit, set all six chances to `0`, and restart. Every new tram on the moon must have the normal look.

### Multiplayer, saves, and icons

- A late joiner with different chances must see the same looks as the host.
- In a new slot, save both looks of all three trams aboard the ship. Disable development spawning and set all six chances to `0` before restarting. Reload the slot. Each type must still have one normal and one Christmas tram. Older development builds omitted the 2172 look, which can shift item values on load.
- Load a 0.1.0 save with a 240 aboard. Expect the normal look and all original item values.
- Each Christmas tram must have its own inventory icon and scan name. Expect `Christmas Mazacka tram`, `Christmas Ringhoffer 2172 tram`, or `Christmas Ringhoffer 240 tram`.

## Restore the profile

Set `SpawnInShipForTesting` and `RunHoldingTest` to `false` and clear `HoldingTestItem`. Restore the original tram settings. For a default profile, use these values.

- `[Spawn]` — `Ringhoffer240Rarity = 12`, `Ringhoffer2172Rarity = 12`, and `MazackaRarity = 12`.
- `[Ringhoffer240]`, `[Ringhoffer2172]`, and `[Mazacka]` — `ChristmasChanceInSeason = 95` and `ChristmasChanceOffSeason = 5` in each section.
