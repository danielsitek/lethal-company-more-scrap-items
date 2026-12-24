# Jak vytvořit předměty u postavy

- V r2modman otevři profil **MoreScrapItems-Dev** a soubor `BepInEx/config/danielsitek.more-scrap-items.cfg`.
- V části `[Development]` nastav `SpawnInShipForTesting = true` a `RunHoldingTest = false`.
- Spusť hru přes **Start modded** a zvol **LAN → Host → Local-only**. Použij prázdnou testovací pozici. Po několika sekundách se všechny čtyři předměty objeví u postavy.
- V `BepInEx/LogOutput.log` zkontroluj pro každý předmět záznamy `TEST_SPAWN_COMPLETE` a `TEST_SCAN_NODE`. Druhý záznam potvrzuje, že zásah na vrstvě `ScanNode` vede ke správnému názvu a hodnotě. Pro kontrolu popisků ve hře odstup několik metrů, podívej se na předměty a stiskni pravé tlačítko myši.

## Automatický test úchopu

Před spuštěním hry zapni také `RunHoldingTest = true`. Pro samotnou soupravu nastav `HoldingTestItem = Ringhoffer2172`. S prázdnou hodnotou proběhne test všech předmětů. Během testu nech hráče stát a neměň aktivní slot.

Hra předmět zvedne, 45 sekund ho drží a poté odloží. Během držení se každou sekundu znovu načítá nastavení `[Holding]`. U soupravy zkontroluj, že ruka drží motorový vůz zespodu s palcem na bližším boku a vlečný vůz se houpe za spřáhlo. Porovnej ho s náhledy z Blenderu: [pohled hráče](images/ringhoffer2172-grip-first-person.jpg) a [obě strany](images/ringhoffer2172-grip-both-sides.jpg). Úchop můžeš ladit za běhu klíči `Ringhoffer2172GripPosition`, `Ringhoffer2172GripRotation`, `Ringhoffer2172HandRotation` a `Ringhoffer2172FingerCurl` (palec, klouby, konečky prstů ve stupních). Starší klíče `Ringhoffer2172Position` a `Ringhoffer2172Rotation` se už nepoužívají. V logu hledej `TRAM_STATE` s `valid=True` při držení i po odložení, `HOLD_TEST` s `held=True`, `DROP_TEST` s `released=True`, přehrání zvonku v `TRAM_DROP_AUDIO` a nulovou mezeru nad podlahou v `TRAM_FLOOR`.

U soupravy nech jeden slot volný. Po 45 sekundách na něj test přepne, za sekundu se vrátí a po dalších dvou sekundách soupravu odloží. Všechny čtyři řádky `TRAM_STATE` mají mít `valid=True`.

| Stav | Rozsvícená světla (`lit`) | Viditelné vozy (`visible`) | Úchop (`grip`) | Vlečný vůz |
| --- | --- | --- | --- | --- |
| `held` | 3 | 2 | True | visí |
| `pocketed` | 0 | 0 | False | skrytý a narovnaný |
| `reequipped` | 3 | 2 | True | visí |
| `placed` | 3 | 2 | False | narovnaný |

`TRAM_FLOOR` měří výšku ve středu celé soupravy. Po testu ještě zvedni jiný předmět a zkontroluj, že ruka používá běžnou herní animaci.

Při ručním testu přepni několikrát přímo mezi dvěma soupravami. Paže se nesmí s každým přepnutím posunout dál. V multiplayeru se připoj až ve chvíli, kdy druhý hráč drží soupravu. Zkontroluj, že jeho ruka podpírá motorový vůz už před prvním přepnutím slotu.

Po testu vypni `SpawnInShipForTesting` i `RunHoldingTest` a vymaž hodnotu `HoldingTestItem`.
