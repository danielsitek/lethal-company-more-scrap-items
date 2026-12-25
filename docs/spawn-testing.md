# Jak vytvořit předměty u postavy

- V r2modman otevři profil **MoreScrapItems-Dev** a soubor `BepInEx/config/danielsitek.more-scrap-items.cfg`.
- V části `[Development]` nastav `SpawnInShipForTesting = true` a `RunHoldingTest = false`.
- Spusť hru přes **Start modded** a zvol **LAN → Host → Local-only**. Použij prázdnou testovací pozici. Po několika sekundách se všech sedm předmětů objeví u postavy, každá tramvaj dvakrát: v běžné i vánoční podobě. Celkem jde o deset objektů.
- V `BepInEx/LogOutput.log` zkontroluj pro každý předmět záznamy `TEST_SPAWN_COMPLETE` a `TEST_SCAN_NODE`. Druhý záznam potvrzuje, že zásah na vrstvě `ScanNode` vede ke správnému názvu a hodnotě. Pro kontrolu popisků ve hře odstup několik metrů, podívej se na předměty a stiskni pravé tlačítko myši.
- U tří rámečků zkontroluj `TEST_FRAME_VARIANT` s `valid=True`. Záznam uvádí materiál zobrazeného obrázku.
- Hlášení `Ship save and late-join searches cannot find` znamená, že hra předmět při ukládání a připojení dalšího hráče nenajde. Zkontroluj, zda instance nezdědila příznak `HideAndDontSave` z LethalLib.

## Automatický test úchopu

Před spuštěním hry zapni také `RunHoldingTest = true`. Tramvaje kontroluj po jedné: nastav `HoldingTestItem` na `Ringhoffer240`, `Ringhoffer2172` nebo `Mazacka`, po dokončení testu hru ukonči a s další hodnotou ji spusť znovu na prázdné testovací pozici. S prázdnou hodnotou proběhne test všech předmětů. Během testu nech hráče stát a neměň aktivní slot.

Hra předmět zvedne, 45 sekund ho drží a poté odloží. Během držení se každou sekundu znovu načítá nastavení `[Holding]`. U soupravy zkontroluj, že ruka drží motorový vůz zespodu s palcem na bližším boku a vlečný vůz se houpe za spřáhlo. U Mazačky má ruka držet vůz zespodu mezi podvozky ([náhled](images/mazacka-grip.jpg)). Vůz 240 má ruka držet zespodu uprostřed ([náhled](images/ringhoffer240-grip.jpg)). Porovnej soupravu s náhledy z Blenderu: [pohled hráče](images/ringhoffer2172-grip-first-person.jpg) a [obě strany](images/ringhoffer2172-grip-both-sides.jpg). Úchop můžeš ladit za běhu klíči `Ringhoffer2172GripPosition`, `Ringhoffer2172GripRotation`, `Ringhoffer2172HandRotation` a `Ringhoffer2172FingerCurl` (palec, klouby, konečky prstů ve stupních). Starší klíče `Ringhoffer2172Position` a `Ringhoffer2172Rotation` se už nepoužívají. V logu hledej `TRAM_STATE` s `valid=True` při držení i po odložení, `HOLD_TEST` s `held=True`, `DROP_TEST` s `released=True`, přehrání zvonku v `TRAM_DROP_AUDIO` a nulovou mezeru nad podlahou v `TRAM_FLOOR`.

U tramvají nech vedle aktivního slotu alespoň jeden volný slot. Po 45 sekundách na něj test přepne, za sekundu se vrátí a po dalších dvou sekundách tramvaj odloží. Přepnutí se přenáší i na ostatní hráče. Všechny čtyři řádky `TRAM_STATE` mají mít `valid=True`.

| Stav | Rozsvícená světla (`lit`) | Viditelné vozy (`visible`) | Úchop (`grip`) | Vlečný vůz |
| --- | --- | --- | --- | --- |
| `held` | 3 | 2 | True | visí |
| `pocketed` | 0 | 0 | False | skrytý a narovnaný |
| `reequipped` | 3 | 2 | True | visí |
| `placed` | 3 | 2 | False | narovnaný |

U každé tramvaje zkontroluj čtyři stavy pro `Normal` a pak stejné čtyři pro `Christmas`. Skutečná podoba (`look`) se musí shodovat s požadovanou (`requested`). U soupravy test kontroluje materiál na obou vozech. Mazačka má tři světla a jeden viditelný model, takže `visible` je 1, v kapse 0. Vůz 240 má také tři světla. V běžné podobě je `visible` 1, ve vánoční 2 (vůz a výzdoba), v kapse 0. Jeho pozici ladí klíče `Ringhoffer240GripPosition` a `Ringhoffer240GripRotation`. Pozici Mazačky ladí klíče `MazackaPosition` a `MazackaRotation`. Natočení ruky a prstů mají oba vozy společné se soupravou 2172.

`TRAM_FLOOR` měří výšku ve středu celé soupravy. Po testu ještě zvedni jiný předmět a zkontroluj, že ruka používá běžnou herní animaci.

Při ručním testu přepni několikrát přímo mezi dvěma soupravami. Paže se nesmí s každým přepnutím posunout dál. V multiplayeru se připoj až ve chvíli, kdy druhý hráč drží soupravu. Zkontroluj, že jeho ruka podpírá motorový vůz už před prvním přepnutím slotu.

### Rámečky

Nastav `HoldingTestItem` postupně na `MoonFrame`, `SiriusUpright` a `LordSirius`. Porovnej úchop s [náhledem z Blenderu](images/sirius-frames-grip.jpg). Palec leží vpředu na liště, prsty jsou za rámem, obrázek je vzpřímený a nezakrývá zaměřovač. Pozici ladí klíče `<ID>GripPosition` a `<ID>GripRotation`.

1. Po prvním odložení nech test rámeček znovu zvednout a odložit. Všechny čtyři řádky `FRAME_STATE` mají mít `valid=True` a stejný materiál. Při držení čekej `grip=True`, po odložení `grip=False`. Obě měření `FRAME_FLOOR` mají být nulová s přesností na desetinu milimetru.
2. Připoj druhého hráče v době, kdy hostitel drží rámeček na šířku. Zkontroluj úchop zvenku a po odložení porovnej obrázky i hodnoty ve skenu u obou hráčů. Vývojový spawn dává oběma obdélníkovým rámečkům hodnotu 135, oválnému 310, tramvajím 165 a hrnku 80. Při další zkoušce nech hostitele držet jiný rámeček.
3. Po skončení testu přepínej přímo mezi rámečkem a tramvají v sousedních slotech. Při přepnutí zpět musí ruka držet stejný roh rámečku a světla tramvaje v kapse zhasnout.

### Hrnek s kávou

Nastav `HoldingTestItem` na `QuotaMug`. Test hrnek 45 sekund drží, pak z něj pětkrát upije a pošesté to zkusí s prázdným. Nakonec ho odloží. Porovnej úchop i pohyb s [náhledem z Blenderu](images/quota-mug-grip.jpg). Pozici ladí klíče `QuotaMugGripPosition` a `QuotaMugGripRotation`. Starší `QuotaMugPosition` a `QuotaMugRotation` se nepoužívají.

Při prvním průchodu nech hráče v klidu. Automatické pití začne jen s plným hrnkem. V dalším průchodu přepni po prvním doušku na jiný slot a počkej několik sekund. Test se musí zastavit a po návratu k hrnku musí zbývat čtyři doušky.

1. V logu má mít všech šest řádků `MUG_GESTURE` a všech sedm řádků `MUG_STATE` `valid=True`. Hodnota plného testovacího hrnku je 80 a klesá na 70, 60, 51, 41 a 32. Řádek `MUG_CAMERA` nesmí doprovázet varování o blízké ořezové rovině. Chyba `MUG_TOTAL` znamená, že se součet šrotu nezměnil podle očekávání. Po odložení zkontroluj nulovou mezeru nad podlahou v `MUG_FLOOR`.
2. Při pití sleduj, zda okraj hrnku dosedne k ústům, kamera ho neořízne, hledí helmy se naklání s pohledem a káva neprosakuje stěnou. Napij se i v podřepu a při pohledu hodně nahoru a dolů. Pára má být jemná a ve tmě nesmí svítit.
3. Během pití otevři nabídku, zkus přepnout slot a hrnek odložit. Po skončení gesta musí jít přepínat i odkládat a pohled musí být rovný. Totéž zkontroluj po smrti nebo teleportaci uprostřed doušku.
4. Připoj druhého hráče. Musí vidět gesto, slyšet srkání a mít stejnou hladinu i cenu. Musí přečíst potisk a prsty nesmí procházet uchem. Pak ho připoj až ve chvíli, kdy je hrnek napůl vypitý.
5. Přines nový hrnek do lodi a upij ještě před prvním odložením. Součet sebraného šrotu musí u obou hráčů klesnout o stejnou částku jako cena hrnku. Polož ho a nech ho zvednout druhého hráče. Hladina a cena se nesmí změnit. V dalším kole vynes stejný hrnek ven, upij, vrať ho na loď a znovu upij. Po každém kroku zkontroluj, že se u žádného hráče nezměnil součet sebraného šrotu.
6. Ulož loď s plným, napůl vypitým a prázdným hrnkem a s vozem 240 ve vánoční podobě. Po načtení se nesmí změnit hladina, cena ani podoba vozu. Hrnek z pozice uložené ve verzi 0.1.0 má být plný a mít původní cenu.
7. Zkontroluj, že hrnek stojí na podlaze po vygenerování na měsíci, po běžném odložení, po smrti hráče i po teleportaci.

## Podoba tramvají podle období

Vývojový spawn vytvoří vždy obě podoby bez ohledu na datum. Losování proto ověř na novém šrotu na měsíci. Rozhoduje datum a nastavení hostitele.

1. V části `[Spawn]` nastav `Ringhoffer240Rarity`, `Ringhoffer2172Rarity` a `MazackaRarity` na 1000.
2. V částech `[Ringhoffer240]`, `[Ringhoffer2172]` a `[Mazacka]` nastav `ChristmasChanceInSeason` i `ChristmasChanceOffSeason` na 100. Spusť hru a ověř, že všechny nově vygenerované tramvaje na měsíci jsou vánoční.
3. Ukonči hru, změň všech šest šancí na 0 a spusť ji znovu. Nové tramvaje na měsíci mají mít běžnou podobu.

## Další kontroly

- Druhý hráč vidí stejnou podobu, i když se připojí později a má jiné nastavení šancí.
- Na nové testovací pozici ulož v lodi obě podoby všech tří tramvají. Před dalším spuštěním vypni vývojový spawn a nastav všech šest šancí na 0. Po načtení stejné pozice má v lodi od každé tramvaje zůstat jedna běžná a jedna vánoční. Starší vývojové verze neukládaly podobu soupravy, takže se hodnoty v jejich uložených hrách mohou při načtení posunout.
- Načti pozici uloženou ve verzi 0.1.0 s vozem 240 v lodi. Vůz má mít běžnou podobu a všechny předměty původní hodnotu.
- Vánoční podoba má v inventáři vlastní ikonu a ve skenu název „Christmas Mazacka tram“, „Christmas Ringhoffer 2172 tram“ nebo „Christmas Ringhoffer 240 tram“.

Po testu vypni `SpawnInShipForTesting` i `RunHoldingTest` a vymaž hodnotu `HoldingTestItem`. Vrať původní nastavení tramvají. Výchozí hodnoty jsou `Ringhoffer240Rarity = 12`, `Ringhoffer2172Rarity = 12` a `MazackaRarity = 12` v části `[Spawn]` a `ChristmasChanceInSeason = 95` a `ChristmasChanceOffSeason = 5` v každé z částí `[Ringhoffer240]`, `[Ringhoffer2172]` a `[Mazacka]`.
