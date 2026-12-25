# More Scrap Items 0.1.0

More Scrap Items adds five original scrap finds to **Lethal Company**: a QUOTA mug, a framed portrait of Sírius the dog, a small Ringhoffer 240 tram model, a Ringhoffer 2172 tram with a trailer and working lights, and the Mazacka, Prague's orange lubricating tram. Pick them up, scan them, and bring them back to meet the quota. The picture frame stands at an angle when placed on the floor, with its support leg extended; it folds flat while held. The trams ring when dropped. The 2172 is held by its motor car while the trailer swings from the coupler, and its lights go out in your inventory. From November to February the 2172 and the Mazacka usually appear in their Christmas decoration: the 2172 set with fir garlands, baubles and strings of lights, the Mazacka covered in lights and carrying a golden skyline and an angel. Every mug carries one of six "ai slop" prints, so a haul of mugs can look all different.

## Items

| Item | Base value | Default spawn weight |
| --- | ---: | ---: |
| QUOTA mug | 50–110 | 25 |
| Sírius frame | 90–180 | 18 |
| Ringhoffer 240 tram | 110–220 | 12 |
| Ringhoffer 2172 tram | 110–220 | 12 |
| Mazacka tram | 110–220 | 12 |

The game may adjust scrap values for the current moon. Spawn weights control how often each item is selected relative to other scrap.

## Installation

In **r2modman**, select Lethal Company, search for **MoreScrapItems** by **danielsitek**, and install it. The mod manager will also install the listed BepInEx and LethalLib dependencies. Launch the game with **Start modded**.

For manual installation, install BepInEx and LethalLib first, then extract this package into your game or mod profile folder. The plugin files should end up in `BepInEx/plugins/MoreScrapItems/`. Restart the game after updating the mod. Everyone in a multiplayer lobby should use the same mod version.

## Configuration

After the first launch, edit `BepInEx/config/danielsitek.more-scrap-items.cfg` in your mod profile:

- `[Spawn]` — `QuotaMugRarity`, `MoonFrameRarity`, `Ringhoffer240Rarity`, `Ringhoffer2172Rarity`, and `MazackaRarity` set each item's relative spawn weight. Set a value to `0` to disable that item.
- `[Ringhoffer2172]` and `[Mazacka]` — `ChristmasChanceInSeason` (default 95) and `ChristmasChanceOffSeason` (default 5) are the chances in percent that the tram spawns in its Christmas look. `SeasonFirstMonth` (11) and `SeasonLastMonth` (2) set the season, both months included. The host's settings and computer date apply to everyone.
- `[Holding]` — adjust each item's position and rotation in the player's hand. The default poses are ready to use.

For the new Ringhoffer 2172 grip, use `Ringhoffer2172GripPosition` and `Ringhoffer2172GripRotation`. The old `Ringhoffer2172Position` and `Ringhoffer2172Rotation` entries are ignored.

The `[Development]` options are for local testing and should stay disabled during normal play.
