# Jak vytvořit předměty u postavy

- V r2modman otevři profil **MoreScrapItems-Dev** a soubor `BepInEx/config/danielsitek.more-scrap-items.cfg`.
- V části `[Development]` nastav `SpawnInShipForTesting = true` a `RunHoldingTest = false`.
- Spusť hru přes **Start modded** a zvol **LAN → Host → Local-only**. Použij prázdnou testovací pozici. Po několika sekundách se všech pět předmětů objeví u postavy, souprava 2172 a Mazačka dvakrát: v běžné i vánoční podobě.
- V `BepInEx/LogOutput.log` zkontroluj pro každý předmět záznamy `TEST_SPAWN_COMPLETE` a `TEST_SCAN_NODE`. Druhý záznam potvrzuje, že zásah na vrstvě `ScanNode` vede ke správnému názvu a hodnotě. Pro kontrolu popisků ve hře odstup několik metrů, podívej se na předměty a stiskni pravé tlačítko myši.
- Hlášení `Ship save and late-join searches cannot find` znamená, že hra předmět při ukládání a připojení dalšího hráče nenajde. Zkontroluj, zda instance nezdědila příznak `HideAndDontSave` z LethalLib.

## Automatický test úchopu

Před spuštěním hry zapni také `RunHoldingTest = true`. Pro kontrolu obou tramvají spusť hru nejprve s `HoldingTestItem = Ringhoffer2172`. Po dokončení testu hru ukonči, nastav `HoldingTestItem = Mazacka` a spusť ji znovu na prázdné testovací pozici. S prázdnou hodnotou proběhne test všech předmětů. Během testu nech hráče stát a neměň aktivní slot.

Hra předmět zvedne, 45 sekund ho drží a poté odloží. Během držení se každou sekundu znovu načítá nastavení `[Holding]`. U soupravy zkontroluj, že ruka drží motorový vůz zespodu s palcem na bližším boku a vlečný vůz se houpe za spřáhlo. U Mazačky má ruka držet vůz zespodu mezi podvozky ([náhled](images/mazacka-grip.jpg)). Porovnej soupravu s náhledy z Blenderu: [pohled hráče](images/ringhoffer2172-grip-first-person.jpg) a [obě strany](images/ringhoffer2172-grip-both-sides.jpg). Úchop můžeš ladit za běhu klíči `Ringhoffer2172GripPosition`, `Ringhoffer2172GripRotation`, `Ringhoffer2172HandRotation` a `Ringhoffer2172FingerCurl` (palec, klouby, konečky prstů ve stupních). Starší klíče `Ringhoffer2172Position` a `Ringhoffer2172Rotation` se už nepoužívají. V logu hledej `TRAM_STATE` s `valid=True` při držení i po odložení, `HOLD_TEST` s `held=True`, `DROP_TEST` s `released=True`, přehrání zvonku v `TRAM_DROP_AUDIO` a nulovou mezeru nad podlahou v `TRAM_FLOOR`.

U soupravy i Mazačky nech vedle aktivního slotu alespoň jeden volný slot. Po 45 sekundách na něj test přepne, za sekundu se vrátí a po dalších dvou sekundách tramvaj odloží. Přepnutí se přenáší i na ostatní hráče. Všechny čtyři řádky `TRAM_STATE` mají mít `valid=True`.

| Stav | Rozsvícená světla (`lit`) | Viditelné vozy (`visible`) | Úchop (`grip`) | Vlečný vůz |
| --- | --- | --- | --- | --- |
| `held` | 3 | 2 | True | visí |
| `pocketed` | 0 | 0 | False | skrytý a narovnaný |
| `reequipped` | 3 | 2 | True | visí |
| `placed` | 3 | 2 | False | narovnaný |

U každé tramvaje zkontroluj čtyři stavy pro `Normal` a pak stejné čtyři pro `Christmas`. Skutečná podoba (`look`) se musí shodovat s požadovanou (`requested`). U soupravy test kontroluje materiál na obou vozech. Mazačka má tři světla a jeden viditelný model, takže `visible` je 1, v kapse 0. Pozici Mazačky ladí klíče `MazackaPosition` a `MazackaRotation`. Natočení ruky a prstů má společné se soupravou 2172.

`TRAM_FLOOR` měří výšku ve středu celé soupravy. Po testu ještě zvedni jiný předmět a zkontroluj, že ruka používá běžnou herní animaci.

Při ručním testu přepni několikrát přímo mezi dvěma soupravami. Paže se nesmí s každým přepnutím posunout dál. V multiplayeru se připoj až ve chvíli, kdy druhý hráč drží soupravu. Zkontroluj, že jeho ruka podpírá motorový vůz už před prvním přepnutím slotu.

## Podoba soupravy 2172 a Mazačky podle období

Vývojový spawn vytvoří vždy obě podoby bez ohledu na datum. Losování proto ověř na novém šrotu na měsíci. Rozhoduje datum a nastavení hostitele.

1. V části `[Spawn]` nastav `Ringhoffer2172Rarity = 1000` a `MazackaRarity = 1000`.
2. V obou částech `[Ringhoffer2172]` a `[Mazacka]` nastav `ChristmasChanceInSeason` i `ChristmasChanceOffSeason` na 100. Spusť hru a ověř, že všechny nově vygenerované soupravy a Mazačky na měsíci jsou vánoční.
3. Ukonči hru, změň všechny čtyři šance na 0 a spusť ji znovu. Nové tramvaje na měsíci mají mít běžnou podobu.

## Další kontroly

- Druhý hráč vidí stejnou podobu, i když se připojí později a má jiné nastavení šancí.
- Na nové testovací pozici ulož v lodi obě podoby obou tramvají. Před dalším spuštěním vypni vývojový spawn a nastav všechny čtyři šance na 0. Po načtení stejné pozice má v lodi od každé tramvaje zůstat jedna běžná a jedna vánoční. Starší vývojové verze neukládaly podobu soupravy, takže se hodnoty v jejich uložených hrách mohou při načtení posunout.
- Vánoční podoba má v inventáři vlastní ikonu a ve skenu název „Christmas Mazacka tram“ nebo „Christmas Ringhoffer 2172 tram“.

Po testu vypni `SpawnInShipForTesting` i `RunHoldingTest` a vymaž hodnotu `HoldingTestItem`. Vrať původní nastavení obou tramvají. Výchozí hodnoty jsou `Ringhoffer2172Rarity = 12` a `MazackaRarity = 12` v části `[Spawn]` a `ChristmasChanceInSeason = 95` a `ChristmasChanceOffSeason = 5` v každé z částí `[Ringhoffer2172]` a `[Mazacka]`.
