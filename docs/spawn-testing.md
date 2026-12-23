# Jak vytvořit předměty u postavy

- V r2modman otevři profil **MoreScrapItems-Dev** a soubor `BepInEx/config/danielsitek.more-scrap-items.cfg`.
- V části `[Development]` nastav `SpawnInShipForTesting = true` a `RunHoldingTest = false`.
- Spusť hru přes **Start modded** a zvol **LAN → Host → Local-only**. Použij prázdnou testovací pozici. Po několika sekundách se všechny čtyři předměty objeví u postavy.
- V `BepInEx/LogOutput.log` zkontroluj pro každý předmět záznamy `TEST_SPAWN_COMPLETE` a `TEST_SCAN_NODE`. Druhý záznam potvrzuje, že zásah na vrstvě `ScanNode` vede ke správnému názvu a hodnotě. Pro kontrolu popisků ve hře odstup několik metrů, podívej se na předměty a stiskni pravé tlačítko myši.

## Automatický test úchopu

Před spuštěním hry zapni také `RunHoldingTest = true`. Pro samotnou soupravu nastav `HoldingTestItem = Ringhoffer2172`. S prázdnou hodnotou proběhne test všech předmětů. Během testu nech hráče stát a neměň aktivní slot.

Hra předmět zvedne, 45 sekund ho drží a poté odloží. Během držení se každou sekundu znovu načítá nastavení `[Holding]`. U soupravy zkontroluj, že vidíš oba vozy a reflektor svítí dopředu. V logu hledej `HOLD_TEST` s `held=True`, `DROP_TEST` s `released=True`, přehrání zvonku v `TRAM_DROP_AUDIO` a nulovou mezeru nad podlahou v `TRAM_FLOOR`.

Po testu vypni `SpawnInShipForTesting` i `RunHoldingTest` a vymaž hodnotu `HoldingTestItem`.
