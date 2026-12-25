# Ověření

## Plecháček s kávou: nový model, pití a sedm vzhledů — 2026-12-25

Ověřeno na macOS, **bez Unity a bez hry**:

- Blender 5.3.1: `Create-QuotaMug.py` vytvořil plecháček (1 332 trojúhelníků) s hladinou kávy (84), osm atlasů 1024 × 1024 a ikonu. `Export-Edited-Model.py --all --validate-only` prošel u všech jedenácti modelů. Zpětný import FBX odpovídá zdroji v poloze, UV i normálách. V renderech ze 12 směrů nejsou vidět odvrácené plochy. Texty na všech sedmi potiscích byly zkontrolovány zrakem.
- Úchop a obě gesta byly navrženy na kopii rigu ([náhled](images/quota-mug-grip.jpg)). Prsty pronikají do ucha nejvýš o 1 mm. Hrnek zůstává při pití alespoň 9,6 cm před kamerou. Měřítko ruky v první osobě a poloha kamery jsou odhad.
- Hladina kávy byla porovnána s exportovaným modelem v 303 936 polohách. Nikde nevzniká mezera u stěny a káva neproniká ven.
- Plugin se přeložil bez chyb a varování proti referenčním knihovnám hry v81. Unity builder prošel jen typovou kontrolou proti náhradám.
- S náhradními třídami hry prošlo 115 kontrol. Pokrývají cenu a doušky, přerušená gesta, pozdní připojení, ukládání, výšku na podlaze a součet sebraného šrotu. Scénář o 22 krocích a 150 náhodných her potvrdily, že se hrnek po odložení, předání jinému hráči, smrti ani pozdním připojení znovu nenaplní.
- Kontrola zvuků na macOS pokryla průběh, spektrum a hlasitost.

Ověření na Windows ve hře v81:

- Při opakovaném testu v LAN přepnutí slotu po prvním doušku ukončilo automatickou sekvenci. V hrnku zůstaly čtyři doušky za 70. Po nasimulování sběru i u později připojeného klienta a dalším napití byla cena i součet na obou stranách 60. Test zvýšil `daysSpent`, zavolal herní `DespawnPropsAtEndOfRound(false)` a vynuloval denní součet. Přes `SetItemInElevator` pak simuloval vynesení a návrat hrnku. Cena po doušku venku klesla na 51 a po doušku uvnitř na 41. Součet zůstal u obou hráčů po celou dobu nového dne nulový.
- [Test úchopu](spawn-testing.md#hrnek-s-kávou) s finálním ZIPem na prázdné pozici prošel. Všech 10 objektů mělo správný `TEST_SCAN_NODE`, všech 6 gest a 7 stavů hrnku mělo `valid=True`. Cena i součet klesaly z 80 na 70, 60, 51, 41 a 32. Prázdný hrnek zůstal za 32, káva a pára zmizely, kamera i ovládání se po každém gestu vrátily do původního stavu. Po odložení hlásil `MUG_FLOOR` mezeru 0,0000 m.
- `Build-Mod.ps1` s Unity 2022.3.9f1 a místními knihovnami profilu `MoreScrapItems-Dev` prošel včetně kontroly ZIPu 0.1.0. Plugin se přeložil bez chyb a varování. Unity vytvořilo materiály, prefab a chybějící soubory `.meta`. Hrnek má 1 416 trojúhelníků, rozměry 0,255 × 0,220 × 0,190 m a sedm variant textury 1024 × 1024. Kontrola balíčku nově vyžaduje i zvuky `MugSip1`, `MugSip2` a `MugEmpty`.
- Testy běžely v kopiích vývojového profilu na samostatných pozicích, část při 1,5 až 2násobné rychlosti. Po úpravě úchopu a dráhy ruky byl okraj u úst přibližně 11 cm před kamerou vestoje a 9 cm v podřepu. Blízká ořezová rovina je 5 cm. Po vypnutí emise materiálu pára při zhasnutí lodi zmizela. Oba doušky i zvuk prázdného hrnku prošly poslechem samostatných WAV. Ve hře se ověřilo přehrávání na obou stranách podle stavu `AudioSource`, nikoli hlasitost v celkovém mixu.
- Druhá místní instance v LAN se připojila během držení hrnku. Oba hráči měli 3 doušky za 60, po napití 2 za 51. Na snímcích druhého hráče je vidět potisk, úchop i přiložení k masce. Odložení, převzetí druhým hráčem a přepnutí slotů zachovaly stav. Vynucené odložení uprostřed pití ukončilo gesto i zvuk a uvolnilo ovládání.
- V81 přičte cenu v `SetItemInElevator` a zavolá `OnBroughtToShip`. Do `scrapDroppedInShip` se hrnek dostane až po odložení. Před opravou po prvním doušku zůstával součet 80 místo 70. Nyní se zaznamená den započítání. Při zkoušce přes herní metodu na obou instancích klesl součet u každé o 9 při změně ceny z 60 na 51. Po testovacím zvýšení `daysSpent` stejně jako v `EndOfGame` zůstal při změně z 51 na 41 u obou beze změny. Test simuloval přechod dne, neproběhly dvě celé mise.
- Po uložení a restartu bez vývojového spawnu se obnovily tři hrnky s 5, 3 a 0 doušky za 90, 68 a 32 i běžná a vánoční 240. Původní DLL a AssetBundle z `release-inputs/` vytvořily pozici bez údajů o doušcích. Testovací nástroj před uložením odstranil z instancí příznak `HideAndDontSave`, jinak je hra ve verzi 0.1.0 vynechala. Hrnek za 73 se načetl plný za 73 a po napití měl cenu 64. Součet nového šrotu zůstal nulový.
- Šest hrnků vygenerovaných na měsíci při váze 1000 mělo mezeru nad podkladem 0,0000 m. Při přerušení doušku přes `DropAllHeldItems` a `TeleportPlayer` byla mezera na lodi 0,0000 m. Po smrti při gestu prázdného hrnku se uvolnilo ovládání a odchylka na odlétající lodi byla menší než 0,3 mm. Test nepoužil skutečný teleportér.
- Při samostatné zkoušce úhlů pohledu došlo k napití před automatickou sekvencí a při prudké změně pohledu nahoru neprošla kontrola náklonu. Zkouška prázdného hrnku při ustáleném pohledu nahoru poté proběhla i s návratem ovládání. Při automatickém testu nech hráče v klidu.
- DLL a AssetBundle v profilu `MoreScrapItems-Dev` se shodují se ZIPem. `QuotaMugRarity` je 35, obě vývojové volby jsou vypnuté a `HoldingTestItem` je prázdné. Po obnovení obecných dat hry se kontrolní součty všech tří původních pozic i obou souborů obecných dat shodovaly se zálohou.

Známé omezení: pokud v uložené hře chybí údaj o doušcích nebo nesouhlasí počet hrnků, načtou se všechny plné a s uloženou cenou. Stane se to třeba po uložení ve verzi modu bez kávy.

Hrnek z dárkové krabice otevřené na lodi hra hostiteli započítá dřív, než mu nastaví cenu. Součet sebraného šrotu se pak u hostitele může lišit. Stejný nesoulad má hra i bez pití; doušky a cena hrnku jsou v pořádku.

## Rámečky se Síriem: tři tvary, sedm obrázků a nový úchop — 2026-12-25

Ověřeno na macOS, **bez Unity a bez hry**:

- Blender 5.3.1: `Create-SiriusFrames.py` vytvořil tři rámečky, každý ve dvou polohách (830, 798 a 1 770 trojúhelníků). `Export-Edited-Model.py --all --validate-only` prošel u všech jedenácti modelů. Zpětný import šesti FBX potvrdil rozměry, UV, normály a uzavřené meshe bez odvrácených ploch. Geometrie, UV a pixely atlasu hrnku zůstaly po oddělení rámečků z `Optimize-Models.py` stejné.
- Fotky ukazují skutečného psa, upravené je jen okolí a jas srsti. `MoonFrame1` vychází z výřezu 366 × 254 px, takže je měkčí než ostatní. Dvě malby a Lord Sírius jsou vygenerované podle fotek a porovnané s nimi.
- Úchop byl navržen na stejné kopii rigu jako u tramvají ([náhled](images/sirius-frames-grip.jpg)). Ruka nezakrývá obrázek a proniká do rámu nejvýš o 3,5 mm. Rámeček nezasahuje do středu obrazovky při poměru 16:9 a svislém zorném úhlu 66°. Měřítko ruky v první osobě a postoj postavy jsou odhad. Ostatní hráči vidí rámeček ve výšce obličeje; rámeček na šířku ho zepředu z velké části zakrývá.
- Plugin se přeložil bez chyb a varování proti referenčním knihovnám hry v81, s náhradou za MMHOOK. Unity builder prošel jen typovou kontrolou proti náhradám. Hodnoty úchopu tramvají zůstaly stejné.

### Windows a Lethal Company v81

- Blender 5.2.1 ověřil všech 11 modelů pomocí `--all --validate-only`. Zdroje z novějšího Blenderu se nepřepisovaly. Dvě sestavení v Unity 2022.3.9f1 přes `Build-Mod.ps1` vytvořila bajtově shodný AssetBundle. Plugin Release se přeložil proti místním knihovnám profilu `MoreScrapItems-Dev` bez varování a ZIP 0.1.0 prošel kontrolou `Validate-Release.py`. V `release-inputs/` zůstala předchozí verze.
- Všech šest FBX importuje normály. Každý prefab má jeden renderer a jeden materiál. Základní atlasy i všech sedm variant mají 1 024 × 1 024 pixelů, formát BC7 a 11 mip úrovní. Rozměry v Unity v pořadí X × Y × Z jsou v metrech.

| Model | V ruce | Na podlaze |
| --- | --- | --- |
| `MoonFrame` | 0,5208 × 0,3920 × 0,0650 | 0,5208 × 0,3873 × 0,1825 |
| `SiriusUpright` | 0,4060 × 0,5208 × 0,0650 | 0,4060 × 0,5108 × 0,2255 |
| `LordSirius` | 0,4060 × 0,5320 × 0,0651 | 0,4060 × 0,5216 × 0,2264 |

- Testy běžely v kopiích vývojového profilu na samostatných pozicích. Všech deset objektů prošlo kontrolou `TEST_SCAN_NODE`. Každý rámeček prošel [testem úchopu](spawn-testing.md#rámečky) včetně druhého zvednutí a odložení. Všech 12 stavů mělo `valid=True`, každý rámeček si ponechal obrázek. Po korekci výšky o 0,1 mm hlásil `FRAME_FLOOR` u portrétů 0,0000 m a u rámečku na šířku 0,0000 až 0,0001 m. Část testů běžela při 2,5násobné rychlosti hry.
- V pohledu hráče při 1 152 × 648 px přesahoval dolní roh rámečku na šířku okraj obrazovky a u oválu mizel nápis. Po posunu paže jsou vidět celé rámečky, palec na liště a tři různé ikony v inventáři. Střed záběru zůstal volný. U druhého hráče drží prsty zadní stranu rámu a rámeček na šířku zakrývá většinu obličeje.
- Při pozdním připojení druhé místní instance v LAN měly rámečky stejné obrázky, ale držený `MoonFrame` měl u klienta cenu 310 místo 135. Hra v81 řadí ceny podle vzdálenosti předmětů od počátku světa. Poloha drženého předmětu se mezi pohledy liší. Pokud je v úplném seznamu alespoň jeden rámeček, hostitel teď k cenám připojí síťová ID. Klient podle nich seřadí ceny pro svou scénu. Při neshodě seznamů použije původní ceny v pořadí hry. Formát uložených pozic se nemění.
- Po opravě se při připojení během držení rámečku shodovaly materiály, názvy a ceny všech deseti objektů. Přepínání mezi rámečkem a vánoční 240 přeneslo úchop i stav světel na druhého hráče. Obě podoby vozu 240 prošly celkem osmi kontrolami `TRAM_STATE`, přehrály gong a dosedly s mezerou 0,0000 m. Současné použití s dalšími mody měnícími synchronizaci cen se nezkoušelo.
- Patnáct kontrol s náhradními třídami ověřilo přiřazení cen včetně 64bitových ID, obráceného pořadí 501 objektů a návratu k původním cenám při chybějících, duplicitních nebo neplatných datech.
- Načtení kopie testovací pozice z tagu `v0.1.0` popsané níže zachovalo hrnek za 80, rámeček na šířku za 135, běžnou 240 za 165 a brokovnici za 129 s jedním nábojem.
- Po úpravě záložního postupu pro neúplná data prošel znovu test pozdního připojení s finálním ZIPem. DLL a AssetBundle v profilu `MoreScrapItems-Dev` se shodují se ZIPem, `MoonFrameRarity` je 30 a vývojové testy jsou vypnuté. Po obnovení obecných dat hry se kontrolní součty obou souborů i všech tří původních pozic shodovaly se zálohou.

### Kontroly po revizi PR #9

- V Blenderu 5.2.1 vytvořil přepínač `--pictures` dva samostatné adresáře v `Builds/`. Zkouška s `--textures-only` vyměnila první fotku v kopiích obou modelů `MoonFrame`. Úplný náhled `LordSirius` vytvořil i ikonu a zprávu o geometrii. Všechny čtyři soubory prošly kontrolou `Export-Edited-Model.py --all --validate-only`. Zdroje, ikony a textury v projektu zůstaly beze změny.
- Samostatná zkouška metody `VariantTextures` přijala šest i sedm atlasů hrnku. Odmítla prázdnou sadu a u rámečku na šířku také chybějící druhý obrázek i nadbytečný čtvrtý. Skutečné sestavení obsahuje šest potisků hrnku a sedm obrázků rámečků.
- První varianta každého rámečku teď odkazuje na stejnou texturu jako výchozí materiál. AssetBundle se zmenšil z 14 308 594 na 11 481 088 bajtů. Seznam zahrnutých materiálů i hodnoty v `asset-validation.txt` zůstaly stejné.
- Při zkoušce s náhradními třídami přijala kontrola `ShowsVariant` pro síťové ID 37 třetí obrázek rámečku na šířku. Odmítla první obrázek, vypnutý renderer, neaktivní objekt a chybějící komponentu `MaterialVariant`.
- Obě nová sestavení přes `Build-Mod.ps1` vytvořila shodné DLL a AssetBundle a oba ZIPy prošly validací. V Lethal Company v81 prošlo všech 12 stavů tří rámečků včetně kontroly konkrétního materiálu. Po připojení druhého klienta během držení rámečku na šířku se shodovalo všech deset předmětů. Hostitel stejně jako při testech PR #8 zaznamenal varování Netcode o chybějícím `OnSpawn` pro klíč 0. Testované předměty měly ID 36 až 45.

### Pozadí obrazu Lorda Síriuse

- Na macOS se po domalování pozadí a posunu postavy o 30 px doleva přegenerovaly atlasy, ikona a oba soubory `.blend`. Meshe a FBX zůstaly beze změny a všech jedenáct modelů prošlo `Export-Edited-Model.py --all --validate-only`.
- Na Windows sestavil `Build-Mod.ps1` v Unity 2022.3.9f1 nový AssetBundle (11 486 965 bajtů). Unity nezměnilo žádné soubory v `Assets/`. Plugin se přeložil bez chyb a varování a ZIP 0.1.0 prošel kontrolou `Validate-Release.py`.
- V Lethal Company v81 při rozlišení 1 920 × 1 080 px bylo v ruce i po odložení vidět souvislé pozadí bez zrcadlených částí nad hlavou a u levého okraje. Inventář při obou zvednutích zobrazil ikonu `LordSiriusIcon`. Všechny čtyři kontroly `FRAME_STATE` potvrdily `valid=True` a materiál `LordSiriusVariant1`. Po obou odloženích hlásil `FRAME_FLOOR` mezeru 0,0000 m.
- Test běžel při 2,5násobné rychlosti hry na samostatné pozici v kopii profilu `MoreScrapItems-Dev`. Po instalaci se DLL a AssetBundle ve vývojovém profilu shodovaly se ZIPem. Vývojové testy zůstaly vypnuté. Po obnovení obecných dat hry se kontrolní součty obou souborů i všech tří původních pozic shodovaly se zálohou.

## Ringhoffer 240: nový model, vánoční podoba a světla — 2026-12-25

Ověřeno na macOS, bez Unity a bez hry:

- Blender 5.3.1: `Create-Ringhoffer240.py` vytvořil vůz (2 888 trojúhelníků), výzdobu (1 112), atlasy 512 × 512 a ikony obou podob. Rozměry jsou 0,540 × 0,1276 × 0,2419 m. Běžná podoba byla porovnána s fotkami skutečného vozu; výkres s rozměry se nenašel. Vánoční podoba nemá doloženou předlohu.
- `Export-Edited-Model.py --all --validate-only` prošel u všech sedmi modelů. Zpětný import FBX potvrdil oba meshe, počty trojúhelníků, rozměry a čtyři kotvy světel. Render bez odvrácených ploch (jako ve hře) potvrdil, že podlaha, podběhy a ochranný rám nemají díry.
- Úchop byl vykreslen v Blenderu na stejném rigu a ve stejné póze ruky jako u 2172 ([náhled](images/ringhoffer240-grip.jpg)). Měřítko ruky v první osobě a poloha kamery jsou odhad.
- Plugin se přeložil bez chyb a varování, ale proti ručně psané náhradě MMHOOK. Unity builder prošel jen typovou kontrolou.
- Ukládání podoby prošlo testem s náhradními třídami hry: uložení a načtení pěti vozů, starší uložená hra bez podoby, neplatný záznam a výjimka při načítání.

### Windows a Lethal Company v81

- Blender 5.2.1 ověřil všech sedm modelů pomocí `--all --validate-only`. Zdroje z novější verze zůstaly beze změny.
- Unity 2022.3.9f1 při prvním sestavení nedokázalo načíst `libvorbis64.dll`. Ohlásilo dokončení, ale gong v balíčku chyběl. Po přepnutí gongu na PCM a přidání kontroly obou zvuků prošlo nové sestavení. Kvůli chybě 4551 při načítání lokální knihovny Burst JIT běželo s volbou `--burst-disable-compilation`. Oba zvuky jsou v manifestu AssetBundle. Gong má 83 790 vzorků při 44 100 Hz, původní zvonek 55 125.
- Unity vytvořilo vánoční materiál a soubory `.meta` a aktualizovalo prefab, měřítko FBX a běžný materiál. `asset-validation.txt` potvrzuje 4 000 trojúhelníků včetně výzdoby, dva renderery a rozměry 0,5400 × 0,2419 × 0,1276 m. Oba barevné atlasy mají 512 × 512 pixelů, formát BC7 a 10 mip úrovní.
- Plugin Release se přeložil proti místním knihovnám hry a profilu `MoreScrapItems-Dev` bez chyb a varování. ZIP 0.1.0 prošel kontrolou `Validate-Release.py`. Testy použily jeho DLL a AssetBundle v kopiích vývojového profilu se samostatnými testovacími pozicemi. `release-inputs/` zůstaly beze změny.
- Všech osm objektů prošlo kontrolou `TEST_SCAN_NODE`. Obě podoby vozu 240 měly správné názvy a rozdílné ikony v inventáři. V pohledu hráče podepírá ruka vůz uprostřed zespodu. Při zhasnutí v lodi je vidět světlo v oknech a u vánočního vozu i svítící výzdoba. Úchop a jas zůstaly na původních hodnotách.
- [Test úchopu](spawn-testing.md) vozu 240 potvrdil `valid=True` ve všech osmi stavech. Běžný vůz měl jeden viditelný díl, vánoční dva. V kapse se díly skryly, všechna tři světla zhasla a ruka povolila. Po odložení byla mezera nad podlahou v obou případech 0,0000 m a hra hlásila `Ringhoffer240Gong` s `playing=True`. Ve zdrojovém WAV jsou slyšet dva údery s dozvukem. Hlasitost ve výsledném mixu hry se neposuzovala.
- Druhá místní instance v LAN se připojila během držení běžného vozu 240. I s opačným nastavením šancí (hostitel 100 %, klient 0 %) souhlasila síťová ID, podoby, materiály, názvy a ceny všech šesti tramvají. Úchop byl aktivní hned po připojení. Klient viděl i změny úchopu a světel při přepínání slotů.
- Před uložením dostala běžná 240 hodnotu 121 a vánoční 213. Obě ležely na stejném místě. Po restartu s vypnutým vývojovým spawnem a všemi šancemi na 0 % zůstala každému vozu správná podoba i cena. V lodi se obnovilo všech osm předmětů včetně obou podob soupravy 2172 a Mazačky.
- Pro zkoušku přechodu z tagu `v0.1.0` bylo nutné v testovací instanci před uložením odstranit z předmětů příznak `HideAndDontSave`. Bez této úpravy je hra při ukládání nenašla. Soubor vytvořila hra s původní DLL a AssetBundle. Po načtení kopie se šancí 100 % zůstala 240 běžná za 165, hrnek za 80, rámeček za 135 a brokovnice za 129 s jedním nábojem.
- Samostatné testy soupravy 2172 a Mazačky při 2,5násobné rychlosti hry potvrdily dalších 16 stavů s `valid=True`. Vlek se při odložení narovnal. Všechny čtyři vozy přehrály původní zvonek a dosedly s mezerou 0,0000 m.
- Po obnovení obecných dat hry se kontrolní součty všech tří původních pozic i obou souborů obecných dat shodovaly se zálohou. DLL a AssetBundle v profilu `MoreScrapItems-Dev` se shodují se ZIPem. Konfigurace profilu zůstala beze změny s vypnutými testy.

### Automatické sestavení na Windows

- V protokolu Code Integrity potvrdily události 3077, že Smart App Control zablokoval nepodepsané knihovny Burst JIT i `libvorbis64.dll`. Nastavení ochrany zůstalo beze změny.
- [`Build-Mod.ps1`](../README.md#build-the-mod) bez parametrů spustil Unity 2022.3.9f1 s vypnutou kompilací Burst, ověřil oba zvuky, sestavil plugin a úspěšně ověřil ZIP. AssetBundle se bajt po bajtu shodoval s herním testem. DLL měla v metadatech novější identifikátor commitu, instrukce IL se shodovaly.
- V izolované zkoušce se simulovanými výstupy Unity skript zastavil balení při chybovém návratovém kódu, prázdném nebo starém balíčku, chybějícím potvrzení dokončení, chybějícím gongu či zvonku a chybách FSBTool nebo Burst. Nezměněný manifest se starším časem zápisu prošel kontrolou obsahu.

### Kontroly po revizi PR #8

- Po přepnutí původního zvonku na PCM potvrdil log Unity nový import `Ringhoffer240Bell.wav`. Oba klipy prošly kontrolou a sestavení v Unity 2022.3.9f1 i ověření ZIPu proběhlo dvakrát. Úplně čistý import celého projektu bez mezipaměti se nezkoušel.
- V PowerShellu 5.1 a 7.6.9 prošla simulace nefunkčního prvního kandidáta na Python. Při automatickém hledání skript pokračoval s funkčním interpretem z PATH, při výslovném zadání nefunkčního přes `-PythonPath` skončil chybou.
- Blender 5.2.1 ověřil všech sedm modelů včetně vyhodnocení modifikátorů. Dočasný modifikátor Array na výzdobě vozu 240 ji protáhl nad střechu. Exportér přesah správně odmítl i s `--validate-only`. Změna se do zdroje neuložila.
- Dva vozy 240 ležely na shodných souřadnicích. Před prvním uložením ve hře v81 dostal vánoční vůz za 213 příznak `deactivated`. Po načtení kopie zůstal jen běžný vůz za 121. Po odstranění příznaku, uložení a restartu se načetly obě podoby se správnými cenami. Kontrolní součty původních pozic a obnovených obecných dat se shodovaly se zálohou.

## Vánoční podoba soupravy Ringhoffer 2172 — 2026-12-25

### Ověřeno na macOS

- Blender 5.3.1: `Create-Ringhoffer2172.py` vytvořil běžné i vánoční atlasy 512 × 512, obě podoby sdílejí jeden model. Geometrie, rozměry (1,094 × 0,1148 × 0,2273 m) a 3 992 trojúhelníků se nezměnily. Hrana střechy dostala v atlasu vlastní pruh, proto se změnila UV mapa, `.blend`, FBX a běžný atlas. Rendery běžné podoby před a po změně se ze čtyř pohledů liší průměrně nejvýš o 1,4 z 255.
- Výzdoba byla porovnána s fotkami vozů 2210, 2272 a 1419 z let 2021–2026 ve dne i v noci. Fotka samotného vozu 2172 s touto výzdobou se nenašla, zadní čelo vleku je odhad.
- `Export-Edited-Model.py --all --validate-only` prošel u všech sedmi modelů.
- Plugin Release se sestavil bez chyb a varování proti referenčním knihovnám hry v81 z NuGet, s náhradou za MMHOOK. Test nad přeloženou DLL a skutečnou konfigurací BepInEx potvrdil sezónu 11–2 a při 200 000 losech podíl 95,0 % v sezóně a 5,0 % mimo ni. Změna sezóny soupravy neovlivnila Mazačku, šance 0 a 100 dávají vždy stejnou podobu.

### Windows a Lethal Company v81

- Blender 5.2.1 ověřil všech sedm modelů pomocí `--all --validate-only`. Zdroje z novější verze zůstaly beze změny.
- Windows při prvním pokusu zablokoval `Bee.TundraBackend.dll` při obnově plánu kompilace. S původním časem změny vstupního souboru v lokální mezipaměti Bee použilo Unity 2022.3.9f1 existující plán, přeložilo upravený editorový skript a znovu sestavilo AssetBundle. Čisté sestavení bez mezipaměti na tomto počítači zůstává neověřené.
- `asset-validation.txt` potvrzuje u soupravy 3 992 trojúhelníků, dva renderery a rozměry 1,0940 × 0,2273 × 0,1148 m. Oba atlasy mají 512 × 512 pixelů, formát BC7 a 10 mip úrovní. Unity vytvořilo vánoční materiál a čtyři soubory `.meta`.
- Plugin Release se sestavil proti místním knihovnám bez chyb a varování. ZIP 0.1.0 prošel kontrolou `Validate-Release.py`. Test proběhl ve dvou místních instancích hry v režimu LAN s kopiemi profilu `MoreScrapItems-Dev` a s DLL a AssetBundle ze ZIPu.
- Vývojový spawn vytvořil sedm objektů. Všech sedm prošlo kontrolou `TEST_SCAN_NODE`. Vánoční souprava měla ve skenu název `Christmas Ringhoffer 2172 tram`, hodnotu 165 a v inventáři vlastní ikonu s větvičkou.
- V pohledu první osoby má běžná souprava souvislou světlou hranu střechy. U vánoční soupravy jsou po zhasnutí v lodi vidět světelné řetězy na čele i podél oken. Za světla zůstává vidět červenobílý nátěr. Intenzita záře se neměnila.
- [Test úchopu](spawn-testing.md) potvrdil `valid=True` ve všech 16 případech (dva typy tramvají × dvě podoby × čtyři stavy). V kapse se modely skryly, světla zhasla a ruka povolila. Po návratu se úchop i světla obnovily. Po odložení se vlek narovnal, u všech čtyř tramvají se přehrál zvonek a mezera nad podlahou byla 0,0000 m.
- Pozdní připojení proběhlo dvakrát, nejdřív při držení běžné soupravy a pak při držení běžné Mazačky. V obou případech se na klientovi rovnou aktivoval úchop. Přes opačné nastavení šancí se u všech čtyř tramvají shodovala síťová ID, materiály, názvy ve skenu a hodnoty.
- Na Experimentation při váze 1 000 pro oba typy a obou šancích hostitele na 100 % vznikly tři vánoční soupravy a jedna vánoční Mazačka. Klient měl všechny šance na 0 % a viděl stejné podoby i hodnoty. Při nulových šancích hostitele byly všechny tři nové soupravy a obě nové Mazačky běžné.
- Na nové testovací pozici hra před přistáním uložila pro každý typ tramvaje hodnoty 1 a 2. Po restartu s vypnutým vývojovým spawnem a všemi šancemi na 0 % zůstala v lodi od každého typu jedna běžná a jedna vánoční tramvaj. Přechod ze starších vývojových pozic se soupravou bez uložené podoby se netestoval.
- Při současném ukončení obou instancí hlásila hra konflikt zápisu do `LCGeneralSaveData.tmp`. Při postupném ukončení se chyba neopakovala. Po obnovení obecných dat se kontrolní součty všech původních souborů včetně tří uložených pozic shodovaly se zálohou.
- DLL a AssetBundle v profilu `MoreScrapItems-Dev` se shodují se soubory ze ZIPu. Vývojové testy jsou vypnuté, `HoldingTestItem` je prázdné a oba typy tramvají mají výchozí váhu 12 a šance 95 a 5 %.

## Mazačka 5572, běžná a vánoční — 2026-12-24

### Ověřeno na macOS

- Blender 5.3.1: `Create-Mazacka.py` vytvořil oba modely (2 460 a 3 396 trojúhelníků, 0,6242 × 0,1203 × 0,2019 m), atlasy 512 × 512 a ikony. Vzhled byl porovnán s dostupnými fotografiemi; pravý bok a zadní část vánoční podoby jsou odhad. `Export-Edited-Model.py --all --validate-only` prošel u všech sedmi modelů. Zpětný import obou FBX potvrdil počty trojúhelníků, rozměry a čtyři kotvy světel.
- Úchop byl vykreslen v Blenderu na stejném rigu a ve stejné póze ruky jako u soupravy 2172 ([náhled](images/mazacka-grip.jpg)). Spodek vozu mezi podvozky je v místě dlaně o 0,8 mm níž než u 2172 a offset to vyrovnává. Měřítko ruky v první osobě a poloha kamery jsou odhad.
- Plugin Release se sestavil bez chyb a varování proti referenčním knihovnám hry v81 z NuGet, s náhradou za MMHOOK. Izolovaný test potvrdil výběr měsíců přes přelom roku a při 200 000 losech podíl 95,1 % v prosinci a 5,0 % v červenci.
- `MoreScrapAssetBuilder.cs` prošel kontrolou syntaxe a typů Unity a HDRP; volání UnityEditoru se tu ověřit nedají.

### Windows a Lethal Company v81

- Blender 5.2.1 ověřil všech sedm modelů přes `--all --validate-only`. Zdroje z novější verze Blenderu zůstaly beze změny.
- Unity 2022.3.9f1 dvakrát vytvořilo shodný AssetBundle. První běh hlásil chybu při načítání lokální knihovny Burst. Druhý s `--burst-disable-compilation` proběhl bez této chyby. Oba prefaby mají rozměry 0,6242 × 0,2019 × 0,1204 m, jeden renderer, jeden materiál, dvě textury 512 × 512 s mipmapami a tři světla. Běžná verze má 2 460 trojúhelníků, vánoční 3 396.
- Po sjednocení popisu v `thunderstore.toml` a `packaging/manifest.json` prošel ZIP 0.1.0 kontrolou `Validate-Release.py`. Plugin Release se sestavil proti místním knihovnám bez chyb a varování.
- V pohledu první osoby ruka podpírá obě varianty zespodu mezi podvozky. Po zhasnutí světel v lodi je na vánočním voze pořád vidět boční potisk, světelné řetězy i zlatá výzdoba. Intenzita záře i poloha ruky zůstaly beze změny.
- První test odhalil, že hra při ukládání ani při synchronizaci držených předmětů nenašla žádný předmět modu. Příčinou byl zděděný příznak `HideAndDontSave` z LethalLib 1.2.0. Po jeho odstranění hostitel našel všechny předměty. Při pozdním připojení ještě Netcode odmítal změny rodiče v `SyncShipUnlockablesClientRpc`. Plugin teď nechává přesun předmětů do lodi na hře.
- Závěrečný test proběhl ve dvou místních instancích hry v režimu LAN na jednom počítači, v kopiích profilu `MoreScrapItems-Dev` se stejnou DLL a AssetBundle ze ZIPu. Vývojový spawn vytvořil šest objektů. `TEST_SCAN_NODE` u obou Mazaček potvrdil hodnotu 165 a názvy `Mazacka tram` a `Christmas Mazacka tram`. V inventáři se zobrazily různé ikony.
- U obou podob prošly všechny čtyři stavy [testu úchopu](spawn-testing.md). Při přepnutí do kapsy zhasla tři světla, model se skryl a úchop se uvolnil. Po návratu se vše obnovilo. Po odložení měly obě tramvaje mezeru nad podlahou 0,0000 m a log potvrdil spuštění zvonku.
- Druhý klient se připojil, když hostitel držel běžnou Mazačku. Už při připojení se shodovaly modely, názvy, hodnoty i úchop. Při následném zvednutí vánoční Mazačky se aktivoval úchop také na klientovi. Chyba `NotServerException` se už neobjevila.
- Na měsíci Experimentation při `MazackaRarity = 1000` a obou šancích hostitele na 100 % bylo všech pět nově vytvořených Mazaček vánočních. Klient měl obě šance na 0 %, přesto se u všech pěti shodovala síťová ID, podoba, název skenu i hodnoty (46, 69, 50, 60 a 54).
- Před přistáním hostitel uložil obě podoby v lodi na stejném místě jako hodnoty 1 a 2. Po restartu s vypnutým vývojovým spawnem a oběma šancemi na 0 % hra načetla všech šest předmětů včetně jedné běžné a jedné vánoční Mazačky. Obě nové Mazačky na Experimentation byly běžné.
- Regresní test soupravy Ringhoffer 2172 potvrdil `valid=True` ve všech čtyřech stavech. Při držení byly vidět oba vozy a svítila tři světla. Po odložení se vlek narovnal a mezera nad podlahou byla 0,0000 m.
- Profil `MoreScrapItems-Dev` obsahuje ověřenou DLL a AssetBundle ze ZIPu. Vývojové testy jsou vypnuté. Kontrolní součty původních tří uložených pozic i obecných dat hry se po testu shodovaly se zálohou.

Test ověřil názvy přes komponenty skeneru a přehrávání zvonku přes stav zdroje zvuku. Ruční zobrazení popisků a slyšitelnost zvonku zůstávají neověřené. Před vydáním je třeba znovu připravit `release-inputs/` podle [návodu](release.md).

### Kontroly po revizi kódu

- V nové verzi testu hostitel kontroluje požadovanou podobu, aktivní model i název skenu. Obě Mazačky prošly všemi čtyřmi stavy. Druhý klient připojený během držení běžné Mazačky u obou vozů zaznamenal zhasnutí všech tří světel a uvolnění úchopu při přepnutí slotu i jejich obnovení po návratu.
- V oddělené testovací kopii pluginu bez volání `ForceLook` se při nulové šanci na vánoční variantu objevily dvě běžné Mazačky. Test správně ohlásil chybnou podobu i nesprávný název skenu druhého vozu.
- Kontrola společného kolizního boxu prošla samostatným testem s daty obou prefabů a typy `Bounds` a `Vector3` z Unity 2022.3.9f1. Přijala původní boxy i posun o 1 mm. Odmítla posun o 3 cm oběma směry i zvětšení nebo zmenšení rozměru o 3 cm.
- Editorový kód se po revizi přeložil přímo proti knihovnám projektu. Nové sestavení přes Unity zastavila zásada řízení aplikací Windows při načítání `Bee.TundraBackend.dll` (`0x800711C7`). Herní test použil novou DLL a dříve ověřený AssetBundle. Modely, textury a prefaby se při revizi nezměnily.

## Ringhoffer 2172: úchop, houpání vlečného vozu a zhasínání — 2026-12-24

### Windows a Lethal Company v81

- Unity 2022.3.9f1 s vypnutou kompilací Burst sestavilo prefab i AssetBundle. Kontrola potvrdila 3 992 trojúhelníků, dva renderery, jeden materiál, tři světla a rozměry 1,0940 × 0,2273 × 0,1148 m.
- Plugin Release se sestavil bez chyb a varování. `Validate-Release.py` ověřil ZIP 0.1.0. Ve vývojovém profilu `MoreScrapItems-Dev` jsou DLL i AssetBundle z tohoto ZIPu. Nová DLL vyžaduje oba vozy v novém balíčku. Před vydáním je třeba znovu připravit `release-inputs/` podle [návodu](release.md).
- V místní hře se vytvořily všechny čtyři předměty. `TEST_SCAN_NODE` potvrdil názvy a hodnoty 80, 135, 165 a 165. Soupravu se podařilo zvednout na první pokus bez varování o neznámé kostře ruky.
- Při původním úchopu byl celý vlečný vůz mimo záběr. Po posunu pravé paže v první osobě o 12 cm nahoru a 14 cm dopředu je vidět motorový vůz, spřáhlo a horní část vlečného vozu. Ruka podpírá vůz zespodu, reflektor míří šikmo nahoru doprava. Při otočení a změně sklonu pohledu se vlečný vůz rozhoupal a zůstal připojený.
- [Test úchopu](spawn-testing.md) potvrdil `valid=True` ve všech čtyřech stavech. Při přepnutí na prázdný slot zhasla všechna tři světla a úchop se uvolnil. Po návratu se světla i úchop obnovily. Po odložení světla zůstala rozsvícená, úchop se uvolnil a souprava se narovnala. Uprostřed celé soupravy naměřil test mezeru nad podlahou 0,0000 m. Log potvrdil spuštění zvonku.
- Po testu byla obnovena původní konfigurace s vypnutými testy. Kontrolní součty všech tří uložených pozic i obecných dat hry se shodují se zálohou.

Ve hře zbývá ověřit delší chůzi a sprint, úchop jiného předmětu po odložení, žebřík, terminál a pohled druhého hráče. Slyšitelnost zvonku a zobrazení popisku soupravy při ručním skenu se v tomto testu nepodařilo potvrdit.

### Kontroly po revizi kódu

- Blender 5.2.1 původně při skrytí vleku klávesou H vyexportoval pouze motorový vůz, přestože hlásil 3 992 trojúhelníků. Po opravě odmítla validace i export skrytý vlek a čep posunutý o 5 m. V obou případech zůstal kontrolní součet cílového FBX beze změny. U platné kopie zpětný import potvrdil oba vozy a čep. Kontrolou `--all --validate-only` prošlo všech pět modelů.
- Unity 2022.3.9f1 znovu sestavilo prefab a AssetBundle s kontrolou vzdálenosti čepu od obou vozů. Obsah balíčku modelů zůstal shodný. Plugin Release prošel bez chyb a varování, instalační ZIP prošel kontrolou `Validate-Release.py`.
- V kódu hry v81 metoda `SyncAlreadyHeldObjectsClientRpc` při připojení předá kotvu ruky, ale nevyplní `playerHeldBy`. Izolovaný test v .NET s náhradami herních objektů ověřil dohledání držitele podle kotvy a návrat paže do původní polohy při 20 přímých přepnutích mezi dvěma soupravami bez zásahu animátoru.
- Herní výsledky výše pocházejí z verze před revizí. Pozdní připojení druhého klienta, přímé přepínání dvou souprav a nová kontrola počtu viditelných vozů v `TRAM_STATE` zatím nebyly ověřeny přímo ve hře.

### Předchozí kontroly na macOS

- Blender 5.3.1: původní generátor vytvořil geometrii i atlasy shodné s uloženým modelem, proto byl model upraven přes něj. Souprava má dva meshe (2 502 + 1 490 = 3 992 trojúhelníků), atlasy beze změny a na přání o desetinu větší rozměry: 1,094 × 0,1148 × 0,2273 m. Zpětný import FBX potvrdil oba meshe, pět kotev a délku 1,094 m. `Export-Edited-Model.py --all --validate-only` prošel u všech pěti modelů.
- Kontrola průniku vozů po 5° (sklon −10° až 85°, do stran až ±45°): dotýkají se jen hlavy spřáhel do 19 mm od čepu. V krajním rohu 85° a od 36° do strany se navíc lehce dotkne několik trojúhelníků u čela vozu.
- `TrailerPendulum` samostatně při 20, 60 a 300 FPS, výsledky se mezi FPS téměř neliší: chůze 4,6 m/s vychýlí vůz nejvýš asi o 20° od svislice, otočka o 180° asi o 24°, sprint 9 m/s dosáhne meze 35°. Po zastavení se ustálí asi za 2 s; teleport ho nerozhoupe. Při pohledu nahoru o 30° a dolů o 45° visí svisle, při 60° se opře o mez kloubu a zůstane o 7° až 11° vychýlený.
- Plugin se přeložil bez chyb a varování proti referenčním knihovnám hry v81 z NuGet, s náhradou za MMHOOK. Změny v `MoreScrapAssetBuilder.cs` prošly jen kontrolou syntaxe.
- Úchop byl navržen a vykreslen v Blenderu na veřejné kopii rigu hráče s herní animací `HoldOneHandedItem`, v pohledu první i třetí osoby. Měřítko ruky v první osobě a poloha kamery jsou odhad.

## Ringhoffer 2172 s vlečným vozem 1419 — 2026-12-23

- Blender 5.2.1 na Windows ověřil všech pět modelů přes `Export-Edited-Model.py --all --validate-only`. Souprava pochází z novější verze Blenderu. Kontrola zdrojový soubor nepřepisovala.
- Na kopii soupravy prošla validace i export. V obou režimech skript odmítl chybějící emisní atlas, chybějící nebo skrytou světelnou kotvu a shodnou polohu reflektoru a jeho cíle. Při každé chybě zůstal původní cílový soubor beze změny.
- Při opakovaném sestavení v Unity zmizel z prefabu vnořený model. Builder teď dokončí import textur před vložením FBX a vnořený objekt pojmenuje `TramSet`. Dvě následná sestavení v Unity 2022.3.9f1 s vypnutou kompilací Burst vytvořila shodný prefab. Obě prošla kontrolou tří světel a emisní textury.
- Souprava má v Unity rozměry 0,9940 × 0,2065 × 0,1043 m, 3 992 trojúhelníků, jeden renderer a jeden materiál. Základní atlas má 512 × 512 pixelů, formát BC7 a 10 mip úrovní. Reflektor má 35 lm, každé světlo v interiéru 8 lm.
- První test ukázal, že s úchopem vozu 240 mířil reflektor k hráči a předek vozu se nevešel do záběru. Pro 2172 je nová výchozí pozice (0,01, 0,43, −0,05) m a rotace (0°, 0°, 270°). Při přepnutí na prázdný slot zůstal světelný kužel viditelný.
- Plugin Release se sestavil bez chyb a varování. `Validate-Release.py` ověřil metadata a obsah instalačního ZIPu 0.1.0. Ve vývojovém profilu `MoreScrapItems-Dev` byly aktualizovány DLL i AssetBundle.
- Lethal Company v81, místní hostitel v režimu Local-only. Všechny čtyři předměty se vytvořily, šly zvednout na první pokus a odložit. Rámeček se při obou zvednutích a odloženích správně přepnul. U obou tramvají log potvrdil přehrávání `Ringhoffer240Bell` a mezeru nad podlahou 0,0000 m. U soupravy byly vidět oba vozy v ruce, ikona v inventáři, osvětlení interiérů i kužel reflektoru před hráčem a po odložení.
- Při prvním testu skener nezobrazil popisky. Po přidání vlastního kinematického tělesa na `ScanNode` našel testovací paprsek přes `RaycastHit.transform` správnou komponentu u všech čtyř předmětů. `TEST_SCAN_NODE` potvrdil názvy a hodnoty 80, 135, 165 a 165. Po odložení soupravy a skenu pravým tlačítkem se na obrazovce zobrazil název `Ringhoffer 2172 tram` a hodnota 165. Popisky ostatních předmětů nebyly samostatně vizuálně ověřeny. Slyšitelnost zvonku a hra s druhým klientem zůstávají neověřené.
- Po testu byly vývojové volby vypnuty a shoda uložených pozic se zálohou ověřena kontrolními součty. Před vydáním znovu připravit `release-inputs/` podle [návodu](release.md).

## Portrét Síriuse — 2026-09-30

- Výřez z dodané fotografie byl vložen do obrazové plochy společného atlasu a do ikony rámečku. Obě PNG byla vizuálně zkontrolována.
- Blender 5.2: oba `.blend` soubory mají zabalený atlas shodný s externím PNG; kontrola `Export-Edited-Model.py --all --validate-only` prošla. Geometrie obou variant zůstala na 40 trojúhelnících.
- Unity 2022.3.9f1: Windows AssetBundle byl znovu sestaven. Obě varianty mají jednu vykreslovací komponentu, jeden materiál, atlas 512 × 512 ve formátu BC7 a 10 mip úrovní.
- Plugin .NET Standard 2.1 a instalační ZIP byly sestaveny bez chyb; zobrazovaný název předmětu je `Sírius frame`, interní ID a konfigurace `MoonFrame` zůstávají stejné.
- Lethal Company v81, místní LAN hra v profilu `MoreScrapItems-Dev`: `TEST_SPAWN_COMPLETE Sírius frame`, první pokus o běžné zvednutí úspěšný (`held=True`) a odložení úspěšné (`released=True`). Při obou zvednutích `FRAME_STATE expected=held; valid=True; mesh=MoonFrame`, při obou odloženích `expected=placed; valid=True; mesh=MoonFramePlaced`. Po položení `FRAME_FLOOR gap=0,0000; rendererCount=1`.
- Vizuálně potvrzeno: portrét se v ruce vykresluje správně orientovaný, bez chybějící textury, a ikona zobrazuje Síriuse. Ve tmavém osvětlení lodi jsou detaily černé srsti méně zřetelné. Přímý pohled na přední stranu položeného rámečku a druhý multiplayer klient nebyly testovány. Testovací volby vývojového profilu byly vráceny na vypnuto. Před vydáním je třeba znovu připravit `release-inputs/` podle README.

## Ringhoffer 240 — 2026-09-30

- Jediný motorový vůz podle přiložených fotografií a [fotografií vozu 240 na Wikimedia Commons](https://commons.wikimedia.org/wiki/Category:Tram_240_(Prague)); jde o stylizovaný herní model, nikoli přesnou historickou repliku.
- Blender 5.2: `Art/Ringhoffer240.blend`, FBX, 512 × 512 atlas a průhledná ikona vytvořeny skriptem `scripts/Create-Ringhoffer240.py`. Zdroj má přesně 0,540 m na délku, jeden mesh, jednu UV mapu a jeden materiál. Zvonek WAV je původní syntéza ze `scripts/Create-RinghofferBell.py`.
- Unity 2022.3.9f1: AssetBundle znovu sestaven. Prefab má 0,54 × 0,31 × 0,20 m oproti délce rámečku 0,52 m, 2 364 importovaných trojúhelníků, jeden renderer a materiál, atlas BC7 s 10 mip úrovněmi. Builder kontroluje novou délku tramvaje.
- Plugin .NET Standard 2.1: Release build bez chyb a varování. Instalační ZIP obsahuje DLL a aktualizovaný AssetBundle. Registrace má samostatné ID 71003, konfigurovatelnou četnost a zvonek jako `dropSFX`.
- Lethal Company v81, místní hostitel v profilu MoreScrapItems-Dev: vývojový spawn, skutečný herní úchop a položení úspěšné (`GRAB_ATTEMPT held=True`, `HOLD_TEST held=True`, `DROP_TEST released=True`). Vizuálně ověřeno držení tramvaje v pravé ruce s offsetem (0,05; 0,20; −0,10), celý vůz zůstává v záběru. Po položení se přehrává `Ringhoffer240Bell` (`playing=True`) a model dosedne na podlahu (`TRAM_FLOOR gap=0,0000`). Akustická slyšitelnost nebyla nezávisle ověřena.
- 2026-10-01: výchozí i testovací pozice tramvaje snížena na (−0,05; 0,20; −0,10); uživatel následně potvrdil, že umístění ve hře sedí.
- Neověřeno: druhý klient multiplayeru. Před vydáním znovu připravit `release-inputs/` postupem v README. Žádný release tag nebyl vytvořen.

More Scrap Items 0.1.0 — ověření 2026-09-29
Blender 5.2.2: oba modely, zdroje BLEND, export FBX, ikony a náhled vytvořeny.
Unity 2022.3.9f1 HDRP: export AssetBundle s typovými informacemi a vestavěnými moduly.
Plugin .NET Standard 2.1: build Release, 0 chyb a 0 varování.
Lethal Company v81 / Unity 2022.3.62f2: čistý profil MoreScrapItems-Dev, místní hostitel.
AssetBundle úspěšně načten a oba předměty zaregistrovány přes LethalLib 1.2.0.
TEST_SPAWN_COMPLETE Quota mug — síťový prefab vytvořen, hodnota scrapu nastavena.
TEST_SPAWN_COMPLETE Moon frame — síťový prefab vytvořen, hodnota scrapu nastavena.
Žádná výjimka při registraci, vytvoření, zvednutí ani odložení obou předmětů.
HOLD_TEST Quota mug: held=True — skutečný herní raycast, síťový úchop, inventář a animace.
DROP_TEST Quota mug: released=True.
HOLD_TEST Moon frame: held=True — skutečný herní raycast, síťový úchop, inventář a animace.
DROP_TEST Moon frame: released=True.
Vizuální kontrola: hrnek má otvor nahoru a ucho u pravé ruky; rámeček má hory a měsíc správně nahoře a drží se u spodního rohu.
Rotace vůči hand anchoru (0,180,90) kompenzuje jeho natočení. Pozice: hrnek (0.015,0.22,-0.02), rámeček (0.18,0.24,0).
Vývojový automatický test používá běžné herní metody zvednutí a odložení; nenahrazuje skutečný test druhého multiplayer klienta.
Autor: danielsitek (https://github.com/danielsitek).
Neověřeno: připojení dalšího klienta, kompletní herní průchod/prodej a kompatibilita se všemi dalšími mody profilu lethal_01.

## Předchozí optimalizace 2026-09-29

- Blender zdroje: QuotaMug 606 trojúhelníků (původně 2 892), MoonFrame 310 (původně 1 868).
- Ověřeno: jeden mesh, jedna UV mapa a jeden materiál na předmět; zabalené textury a relativní existující cesty. Počátek, rotace a měřítko modelu zachované. Šířka/výška zachovaná; u rámu odstraněn přibližně 1 mm vystouplých špendlíků.
- Vizuální kontrola v Blenderu: čitelný QUOTA nápis, otevřený hrnek, správná orientace obrazu, opravené překryvy rámu.
- Unity 2022.3.9f1: úspěšný Windows AssetBundle, QuotaMug 606 / MoonFrame 310 trojúhelníků, každý jeden renderer a jeden materiál, oba atlasy 512 × 512 / BC7 / 10 mip úrovní.
- Plugin a instalační ZIP: úspěšný Release build, 0 chyb a 0 varování.
- Lethal Company v81, čistý vývojový profil: aktualizovaný AssetBundle načten a oba předměty zaregistrovány bez výjimky. Opakovaný místní test po optimalizaci: oba předměty vytvořeny, HOLD_TEST held=True a DROP_TEST released=True pro hrnek i rámeček. Vizuálně potvrzeno: hrnek má otvor nahoru a ucho u ruky; obrázek rámu je nahoře správně a úchop u spodního rohu. Textury zobrazené správně bez chybějících materiálů. Nastavení úchopu v pluginu se nezměnilo. Automatický test úchopu ve vývojovém profilu je po ověření opět vypnutý.
- Nároky: 4 760 → 916 trojúhelníků celkem, 23 → 2 renderery. AssetBundle 942 843 → 1 145 432 bajtů kvůli novým texturám. Změna FPS a celkové paměti nebyla změřena.
- Původní herní ověření výše platí pro původní geometrii. Nejde o nový test druhého multiplayer klienta ani prodeje předmětů.

## Hrnek a dvě polohy rámečku 2026-09-29

- Upravené Blender modely: hrnek 604 trojúhelníků bez cedulky, QUOTA přímo na válcové UV těla; rámeček v ruce 40 trojúhelníků a položený rámeček 40. Třetí mesh sdílí rámovou texturu a materiál. Kontrola všech `.blend`: jeden mesh, jedna UV mapa, jeden materiál, relativní zabalený atlas, nezměněný počátek a osy.
- Vizuální náhled: rám má ostré hrany, pokosové spoje v textuře a varianta položená na zemi má náklon 15° dozadu s vyklopenou zadní podpěrou. Ve hře je celý nápis QUOTA vidět na hrnku při držení.
- Unity 2022.3.9f1: úspěšný Windows AssetBundle se třemi prefaby. Všechny mají jeden renderer a jeden materiál, atlas 512 × 512 v BC7 a 10 mip úrovní. Modely mají 604 / 40 / 40 trojúhelníků. Položená varianta má širší kolizní i skenovací box v hloubce.
- Plugin .NET Standard 2.1 a ZIP: Release build bez chyb a varování. AssetBundle má 1 118 896 bajtů. Instalován DLL i AssetBundle v profilech `lethal_01` a `MoreScrapItems-Dev`.
- Lethal Company v81, čistý místní vývojový profil: oba předměty vytvořeny; jejich běžné herní zvednutí i odložení uspělo. Rámeček se při prvním i druhém zvednutí přepnul na `MoonFrame`, při obou odloženích na `MoonFramePlaced`. V každém stavu zůstal jeden renderer.
- Měření skutečné polohy položeného rámečku proti podlaze po obou odloženích: mezera `0,0000 m` (před úpravou výšky byla `0,0400 m`). Po testu je `RunHoldingTest` opět vypnutý.
- Neověřeno: druhý multiplayer klient, prodej předmětu a kompatibilita s ostatními mody hlavního profilu.

## Ručně upravený hrnek 2026-09-29

- Uložený `Art/QuotaMug.blend` má upravený horní okraj a napojení ucha. Změnilo se 53 vrcholů, ale zůstalo 604 trojúhelníků, jedna UV mapa a materiál, zabalený atlas, počátek, osy a celkové rozměry. Externí PNG a zabalená textura se shodují.
- Upravený mesh byl vyexportován přímo z uloženého `.blend` do `QuotaMug.fbx` pomocí `Export-Edited-Model.py`; generátor z `Art/Source` nebyl spuštěn. Unity 2022.3.9f1 úspěšně sestavilo Windows AssetBundle. Kontrola prefabu: 604 trojúhelníků, jeden renderer, jeden materiál, atlas 512 × 512 / BC7 / 10 mip úrovní. Plugin Release a instalační ZIP sestaveny bez chyb a varování.
- Lethal Company v81, místní vývojový profil: nový hrnek se vytvořil, zvedl běžnou herní metodou (`HOLD_TEST held=True`) a odložil (`DROP_TEST released=True`). Vizuálně má otvor nahoru, ucho napojené na tělo a celý nápis QUOTA je čitelný v ruce. Rámeček zůstal funkční; po dvou odloženích mezera nad podlahou `0,0000 m`.
- DLL a AssetBundle byly aktualizovány v profilech `lethal_01` a `MoreScrapItems-Dev`. Vývojový automatický test byl po kontrole znovu vypnut. Druhý multiplayer klient nebyl testován.

## Varianty potisku hrnku 2026-11-03

- `Create-QuotaMugVariants.py` vytvořil šest atlasů 512 × 512. Oproti `QuotaMugBaseColor.png` se liší jen oblast nápisu; pruh barevných vzorků je beze změny.
- Náhled v Blenderu (Workbench, `Art/QuotaMug.blend` s vyměněným atlasem) ze tří úhlů: nápisy nejsou zdeformované a nezasahují pod ucho.
- Unity 2022.3.9f1 na Windows: AssetBundle sestaven. `asset-validation.txt` potvrzuje pro `QuotaMugVariant1` až `QuotaMugVariant6` textury 512 × 512, BC7 a 10 mip úrovní. Nové materiály a `.meta` soubory vznikly při importu; ostatní sledované materiály se nezměnily.
- Plugin .NET Standard 2.1 a instalační ZIP sestaveny bez chyb a varování. Nová DLL a AssetBundle byly vloženy do vývojového profilu `MoreScrapItems-Dev`.
- Lethal Company v81, místní LAN hostitel: `TEST_SPAWN_COMPLETE Quota mug`; v logu nejsou výjimky ani hlášení `Missing QuotaMug material variants`. Potisk „slop“ byl vidět na hrnku v ruce a uživatel potvrdil, že vizuální kontrola hrnku v místní hře dopadla dobře. Testovací volba `SpawnInShipForTesting` je znovu vypnutá. Uložená pozice použitá pro test byla obnovena ze zálohy.
- Ikona v inventáři i ikona balíčku byly znovu vykresleny z uloženého modelu s atlasem varianty 1 („ai slop“). Na spawnutém předmětu je jedna ze šesti variant; název `Quota mug` zůstává. Po načtení uložené hry se potisk může změnit, protože výběr závisí na novém `NetworkObjectId`.
- Neověřeno: shodný potisk u druhého multiplayer klienta, stálost varianty po načtení uložené hry a aktualizovaná ikona přímo ve hře (po změně ikony byl znovu sestaven bundle i ZIP, ale herní test se na přání uživatele neopakoval).
