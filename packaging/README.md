# More Scrap Items 0.1.0

More Scrap Items adds seven original scrap finds to **Lethal Company**: a mug of hot coffee, three decorated picture frames of Sírius the dog, the historic Ringhoffer 240 tram, a Ringhoffer 2172 tram with a trailer, and the Mazacka, Prague's orange lubricating tram. Pick them up, scan them, and bring them back to meet the quota. The walnut frame and the green upright frame each hold one of three photos or paintings of Sírius, and the most valuable find is Lord Sírius himself, an oval portrait in a gilded frame. When you put a frame down, the picture faces you and the support leg unfolds. The leg folds flat while you hold the frame. Trams ring when dropped and land with their right side facing you. Their lights go out in your inventory. The 2172 is held by its motor car while the trailer swings from the coupler. From November to February the trams usually appear in their Christmas decoration: the 240 with garlands, bows and a wreath round its headlight, the 2172 set with fir garlands, baubles and strings of lights, the Mazacka covered in lights and carrying a golden skyline and an angel. The enamelled tin mug comes in seven colours and prints, from "ai slop" and two of the trams to awards for the most paranoid and the laziest employee; the print faces your crew while you hold it. It spawns full of steaming coffee, and you can drink it with the left mouse button. Each of the five sips lowers the coffee level and the price. The value rounds to whole credits after each sip, so an empty mug is worth about 40% of a full one.

## Items

| Item | Base value | Default spawn weight |
| --- | ---: | ---: |
| Quota mug (full) | 50–110 | 35 |
| Sírius frame | 90–180 | 30 |
| Sírius portrait | 90–180 | 25 |
| Lord Sírius | 220–400 | 15 |
| Ringhoffer 240 tram | 110–220 | 12 |
| Ringhoffer 2172 tram | 110–220 | 12 |
| Mazacka tram | 110–220 | 12 |

The game may adjust scrap values for the current moon. Spawn weights control how often each item is selected relative to other scrap.

## Installation

In **r2modman**, select Lethal Company, search for **MoreScrapItems** by **danielsitek**, and install it. The mod manager will also install the listed BepInEx and LethalLib dependencies. Launch the game with **Start modded**.

For manual installation, install BepInEx and LethalLib first, then extract this package into your game or mod profile folder. The plugin files should end up in `BepInEx/plugins/MoreScrapItems/`. Restart the game after updating the mod. Everyone in a multiplayer lobby should use the same mod version.

## Configuration

After the first launch, edit `BepInEx/config/danielsitek.more-scrap-items.cfg` in your mod profile:

- `[Spawn]` — `QuotaMugRarity`, `MoonFrameRarity`, `SiriusUprightRarity`, `LordSiriusRarity`, `Ringhoffer240Rarity`, `Ringhoffer2172Rarity`, and `MazackaRarity` set each item's relative spawn weight. Set a value to `0` to disable that item.
- `[Ringhoffer240]`, `[Ringhoffer2172]` and `[Mazacka]` — `ChristmasChanceInSeason` (default 95) and `ChristmasChanceOffSeason` (default 5) are the chances in percent that the tram spawns in its Christmas look. `SeasonFirstMonth` (11) and `SeasonLastMonth` (2) set the season, both months included. The host's settings and computer date apply to everyone.
- `[Holding]` — adjust each item's position and rotation in the player's hand. The default poses are ready to use.

For the new grips of the Ringhoffer 240 and 2172 of the three frames and of the mug, use the entries with `Grip` in their names, such as `Ringhoffer240GripPosition` or `MoonFrameGripRotation`. The old entries without `Grip` in their names are ignored.

The `[Development]` options are for local testing and should stay disabled during normal play.
