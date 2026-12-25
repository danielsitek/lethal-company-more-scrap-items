# More Scrap Items 0.2.1

More Scrap Items adds seven pieces of scrap to **Lethal Company**. Collect three Prague trams and three portraits of Sírius the dog, or decide how much of your quota you're willing to drink.

## What's new in 0.2.1

The Thunderstore icon now shows the cream mug with the red Ringhoffer 240 tram. The in-game inventory icon and gameplay are unchanged.

## What's new in 0.2.0

- **Coffee you can drink.** The enamel mug comes in seven colours and prints. Left-click to take a sip. Five sips empty the mug, leaving it worth about 40% of its full price.
- **Two more trams.** The Ringhoffer 2172 pulls a swinging trailer. The orange Mazacka is a model of Prague's track-lubricating tram. All three trams have working lights, ring when dropped and usually appear in Christmas decorations from November to February.
- **Two more frames.** The walnut frame and the new upright green frame each display one of three pictures. Look for the rarer Lord Sírius in a gilded oval frame.
- **Improved placement.** Frames unfold their stands and face you when you put them down. Trams land with their right side towards you. Items fit better near walls and on slopes.

Ship saves keep the coffee level and each tram's decorations. Mug prints and frame pictures may change on reload. When you load a 0.1.0 save, mugs start full and the Ringhoffer 240 keeps its original undecorated look. Both keep their saved prices.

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

For the mug, all three frames and both Ringhoffer trams, use the entries with `Grip` in their names, such as `Ringhoffer240GripPosition` or `MoonFrameGripRotation`. The Mazacka uses `MazackaPosition` and `MazackaRotation`.

The `[Development]` options are for local testing and should stay disabled during normal play.
