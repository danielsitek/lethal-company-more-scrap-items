using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Collections;
using System.Reflection;
using BepInEx;
using BepInEx.Configuration;
using LethalLib.Modules;
using UnityEngine;

namespace Dan.MoreScrapItems;

[BepInPlugin(Guid, Name, Version)]
[BepInDependency("evaisa.lethallib", BepInDependency.DependencyFlags.HardDependency)]
public sealed class Plugin : BaseUnityPlugin
{
    public const string Guid = "danielsitek.more-scrap-items";
    public const string Name = "More Scrap Items";
    public const string Version = "0.2.1";
    private AssetBundle? assets;
    private readonly List<Item> registered = new();
    private ConfigEntry<bool>? testSpawn;
    private ConfigEntry<bool>? testHolding;
    private ConfigEntry<string>? holdingTestItem;
    private readonly Dictionary<string, (ConfigEntry<Vector3> position, ConfigEntry<Vector3> rotation)> poses = new();
    private ConfigEntry<Vector3>? handRotation;
    private ConfigEntry<Vector3>? fingerCurl;
    private bool testSpawnDone;
    private ShipItemStore? tramLooks, mugSips;
    private const string ChristmasSuffix = "Christmas";

    private void Awake()
    {
        testSpawn = Config.Bind("Development", "SpawnInShipForTesting", false, "Host only: spawn one of each item (trams in both looks) near the player once per game launch, for local testing.");
        testHolding = Config.Bind("Development", "RunHoldingTest", false, "Local development only: use the game's normal grab and discard routines to inspect all items. Requires SpawnInShipForTesting.");
        holdingTestItem = Config.Bind("Development", "HoldingTestItem", "", "Optional item ID to limit the holding test to one item.");
        var mugRarity = Config.Bind("Spawn", "QuotaMugRarity", 35,
            new ConfigDescription("Relative spawn weight on all moons. Set 0 to disable.", new AcceptableValueRange<int>(0, 1000)));
        var frameRarity = Config.Bind("Spawn", "MoonFrameRarity", 30,
            new ConfigDescription("Relative spawn weight on all moons. Set 0 to disable.", new AcceptableValueRange<int>(0, 1000)));
        var tramRarity = Config.Bind("Spawn", "Ringhoffer240Rarity", 12,
            new ConfigDescription("Relative spawn weight on all moons, both looks together. Set 0 to disable.", new AcceptableValueRange<int>(0, 1000)));
        var tramSetRarity = Config.Bind("Spawn", "Ringhoffer2172Rarity", 12,
            new ConfigDescription("Relative spawn weight on all moons, both looks together. Set 0 to disable.", new AcceptableValueRange<int>(0, 1000)));
        var mazackaRarity = Config.Bind("Spawn", "MazackaRarity", 12,
            new ConfigDescription("Relative spawn weight on all moons, both looks together. Set 0 to disable.", new AcceptableValueRange<int>(0, 1000)));
        var uprightRarity = Config.Bind("Spawn", "SiriusUprightRarity", 25,
            new ConfigDescription("Relative spawn weight on all moons. Set 0 to disable.", new AcceptableValueRange<int>(0, 1000)));
        var lordRarity = Config.Bind("Spawn", "LordSiriusRarity", 15,
            new ConfigDescription("Relative spawn weight on all moons. Set 0 to disable.", new AcceptableValueRange<int>(0, 1000)));
        var tramSeason = BindSeason("Ringhoffer240", "Ringhoffer 240 tram", "the everyday one");
        var tramSetSeason = BindSeason("Ringhoffer2172", "Ringhoffer 2172 tram", "the everyday one");
        var mazackaSeason = BindSeason("Mazacka", "Mazacka", "the orange one");
        SeasonalTramProp.RollChristmas = id => id switch {
            "Ringhoffer240" => tramLooks!.TryTake(out int look) ? look == (int)SeasonalTramProp.Look.Christmas : tramSeason(),
            "Ringhoffer2172" => tramSetSeason(),
            "Mazacka" => mazackaSeason(),
            _ => false
        };
        handRotation = Config.Bind("Holding", "Ringhoffer2172HandRotation", GripProfile.Tram.HandRotation, "Wrist rotation added to the game's one-handed pose, in degrees. Also used by the other trams.");
        fingerCurl = Config.Bind("Holding", "Ringhoffer2172FingerCurl", Vector3.zero, "Extra finger curl in degrees: thumb, knuckles, fingertips. Positive closes the hand. Also used by the other trams.");
        ApplyGripSettings();
        var bundlePath = Path.Combine(Path.GetDirectoryName(Info.Location)!, "morescrapassets");
        assets = AssetBundle.LoadFromFile(bundlePath);
        if (assets == null) throw new InvalidOperationException("Cannot load More Scrap Items asset bundle: " + bundlePath);
        Register("QuotaMug", "Quota mug", 71001, 50, 110, 1.03f, mugRarity.Value);
        Register("MoonFrame", "Sírius frame", 71002, 90, 180, 1.06f, frameRarity.Value);
        Register("Ringhoffer240", "Ringhoffer 240 tram", 71003, 110, 220, 1.08f, tramRarity.Value);
        Register("Ringhoffer2172", "Ringhoffer 2172 tram", 71004, 110, 220, 1.08f, tramSetRarity.Value);
        // Ship saves refer to items by their position in the game's list, so new items go last.
        Register("Mazacka", "Mazacka tram", 71005, 110, 220, 1.08f, mazackaRarity.Value);
        Register("SiriusUpright", "Sírius portrait", 71006, 90, 180, 1.06f, uprightRarity.Value);
        Register("LordSirius", "Lord Sírius", 71007, 220, 400, 1.06f, lordRarity.Value);
        HeadLean.Track();
        DropHeight.Track();
        On.RoundManager.SpawnScrapInLevel += FloorPlacement.SpawnScrap;
        On.RoundManager.DespawnPropsAtEndOfRound += CoffeeMugProp.EndRound;
        On.StartOfRound.SyncShipUnlockablesClientRpc += ShipScrapValues.Sync;
        Logger.LogInfo($"More Scrap Items {Version} registered: {string.Join(", ", registered.Select(item => item.itemName))}.");
        if (testSpawn.Value) On.StartOfRound.Start += StartRoundForTesting;
    }

    // The host rolls the look of every seasonal tram it spawns; its own date and settings decide.
    private Func<bool> BindSeason(string section, string tram, string everyday)
    {
        var percent = new AcceptableValueRange<int>(0, 100);
        var month = new AcceptableValueRange<int>(1, 12);
        var inSeason = Config.Bind(section, "ChristmasChanceInSeason", 95,
            new ConfigDescription($"Host only: chance in percent that a spawned {tram} is the Christmas one during the season below; otherwise it is {everyday}.", percent));
        var offSeason = Config.Bind(section, "ChristmasChanceOffSeason", 5,
            new ConfigDescription($"Host only: chance in percent that a spawned {tram} is the Christmas one for the rest of the year.", percent));
        var firstMonth = Config.Bind(section, "SeasonFirstMonth", 11,
            new ConfigDescription("Host only: first month of the Christmas season, 1-12, inclusive.", month));
        var lastMonth = Config.Bind(section, "SeasonLastMonth", 2,
            new ConfigDescription("Host only: last month of the Christmas season, 1-12, inclusive. The season may run over New Year.", month));
        // Not UnityEngine.Random: the game seeds it, and an extra draw could change level generation.
        var random = new System.Random();
        return () => random.Next(100) <
            (Season.Contains(DateTime.Now.Month, firstMonth.Value, lastMonth.Value) ? inSeason : offSeason).Value;
    }

    private void ApplyGripSettings()
    {
        GripProfile.Tram.HandRotation = handRotation!.Value;
        GripProfile.Tram.FingerCurl = fingerCurl!.Value;
    }

    private void Register(string id, string title, int itemId, int min, int max, float weight, int rarity)
    {
        var model = assets!.LoadAsset<GameObject>($"Assets/MoreScrapItems/Prefabs/{id}.prefab");
        if (model == null) throw new InvalidOperationException("Missing model: " + id);
        var prefab = NetworkPrefabs.CreateNetworkPrefab(Guid + "." + id);
        DontDestroyOnLoad(prefab.transform.root.gameObject);
        // LethalLib keeps the template under an inactive parent. Clones must not inherit
        // HideAndDontSave or the game's ship save and late-join searches skip them.
        prefab.hideFlags = HideFlags.None;
        // The game reparents scrap on each client, including during SyncShipUnlockablesClientRpc.
        // Netcode's default server-only parenting would reject these changes.
        prefab.GetComponent<Unity.Netcode.NetworkObject>().AutoObjectParentSync = false;
        prefab.tag = "PhysicsProp"; prefab.layer = LayerMask.NameToLayer("Props");
        var visual = Instantiate(model, prefab.transform);
        visual.name = "Model";
        var looks = id == "Mazacka" ? new[] { visual, AddChristmasModel(prefab, visual, id) } : null;
        var renderers = prefab.GetComponentsInChildren<MeshRenderer>(true);
        foreach (var renderer in renderers) renderer.gameObject.layer = prefab.layer;
        var modelCollider = visual.GetComponent<BoxCollider>();
        var collider = prefab.AddComponent<BoxCollider>();
        collider.center = modelCollider.center; collider.size = modelCollider.size;
        DestroyImmediate(modelCollider);
        var body = prefab.AddComponent<Rigidbody>(); body.isKinematic = true; body.useGravity = false;
        var audio = prefab.AddComponent<AudioSource>(); audio.playOnAwake = false;
        audio.spatialBlend = 1; audio.volume = .35f; audio.minDistance = 1; audio.maxDistance = 12;
        var item = ScriptableObject.CreateInstance<Item>();
        item.name = id; item.itemName = title; item.itemId = itemId;
        item.isScrap = true; item.minValue = min; item.maxValue = max; item.weight = weight;
        item.requiresBattery = false; item.canBeGrabbedBeforeGameStart = true;
        item.isConductiveMetal = id == "QuotaMug";
        item.spawnPositionTypes = new List<ItemGroup>(); item.toolTips = id == "QuotaMug" ? new[] { "Drink : [LMB]" } : Array.Empty<string>();
        item.meshVariants = Array.Empty<Mesh>(); item.materialVariants = Array.Empty<Material>();
        item.clinkAudios = Array.Empty<AudioClip>();
        var sound = MakeSound(id, id == "QuotaMug" ? 1700f : 650f);
        item.grabSFX = sound; item.dropSFX = sound; item.pocketSFX = sound;
        item.restingRotation = Vector3.zero;
        // In Unity the picture and the right side of each tram (nose along -X) face +Z.
        // v81 adds 90 degrees to the dropper's yaw before applying floorYOffset.
        if (IsFrame(id) || IsTram(id)) item.floorYOffset = 90;
        item.verticalOffset = collider.size.y / 2 - collider.center.y;
        FrameGrip.Poses.TryGetValue(id, out var frameGrip);
        item.positionOffset = frameGrip?.ItemPosition ?? id switch {
            "QuotaMug" => MugGrip.ItemPosition,
            "Ringhoffer240" => new Vector3(.003f,.054f,.022f),
            "Ringhoffer2172" => new Vector3(-.278f,.052f,.034f),
            "Mazacka" => new Vector3(-.02f,.054f,.023f),
            _ => throw new ArgumentException("No hand position for " + id)
        };
        // The game's hand anchor has a quarter-turn roll: compensate so each model stays upright.
        // The 2172 is cradled in a turned hand (HandGrip), nose up, so that its trailer hangs clear of the arm.
        // The single cars sit in the same grip, held by the middle.
        item.rotationOffset = frameGrip?.ItemRotation ?? (id == "QuotaMug" ? MugGrip.ItemRotation : new Vector3(51.2f,-178.1f,-.4f));
        // Both Ringhoffers, the frames and the mug use new keys: values saved for their earlier grip do not fit the turned hand.
        var pose = id is "QuotaMug" or "Ringhoffer240" or "Ringhoffer2172" || IsFrame(id) ? id + "Grip" : id;
        var position = Config.Bind("Holding", pose + "Position", item.positionOffset, "Position relative to the game's hand anchor, in metres.");
        var rotation = Config.Bind("Holding", pose + "Rotation", item.rotationOffset, "Rotation relative to the game's hand anchor, in degrees.");
        poses[id] = (position, rotation);
        item.positionOffset = position.Value; item.rotationOffset = rotation.Value;
        item.itemIcon = assets.LoadAsset<Sprite>($"Assets/MoreScrapItems/Models/{id}Icon.png");
        if (IsTram(id))
        {
            // The 240 has a gong of its own; the bell first made for it stays with the other two.
            var bell = assets.LoadAsset<AudioClip>($"Assets/MoreScrapItems/Audio/Ringhoffer240{(id == "Ringhoffer240" ? "Gong" : "Bell")}.wav");
            if (bell == null) throw new InvalidOperationException("Missing tram bell; update DLL and asset bundle together.");
            item.dropSFX = bell;
            item.clinkAudios = new[] { bell };
        }
        item.spawnPrefab = prefab;
        PhysicsProp prop = id switch {
            "Ringhoffer240" => prefab.AddComponent<Ringhoffer240Prop>(),
            "Ringhoffer2172" => prefab.AddComponent<TramSetProp>(),
            "Mazacka" => prefab.AddComponent<MazackaProp>(),
            "QuotaMug" => prefab.AddComponent<CoffeeMugProp>(),
            _ => prefab.AddComponent<FrameProp>()
        };
        // Multi-part models name the main mesh after the item.
        var mainRenderer = renderers.FirstOrDefault(renderer => renderer.name == id) ?? renderers[0];
        prop.itemProperties = item; prop.grabbable = true; prop.grabbableToEnemies = true;
        // Keep the spawn rotation until a player drops the item and supplies a yaw.
        prop.floorYRot = -1;
        prop.propBody = body; prop.propColliders = new Collider[] { collider }; prop.mainObjectRenderer = mainRenderer;
        var scanner = new GameObject("ScanNode"); scanner.transform.SetParent(prefab.transform, false);
        scanner.layer = LayerMask.NameToLayer("ScanNode"); scanner.transform.localPosition = collider.center;
        // The HUD looks up ScanNodeProperties on RaycastHit.transform, which follows the attached body.
        var scanBody = scanner.AddComponent<Rigidbody>();
        scanBody.isKinematic = true; scanBody.useGravity = false;
        var scanCollider = scanner.AddComponent<BoxCollider>(); scanCollider.size = collider.size;
        var scan = scanner.AddComponent<ScanNodeProperties>();
        scan.headerText = title; scan.subText = "Value: $0"; scan.nodeType = 2;
        scan.maxRange = 13; scan.minRange = 1; scan.requiresLineOfSight = true;
        if (id == "QuotaMug" || IsFrame(id))
            prefab.AddComponent<MaterialVariant>().Configure(prop, mainRenderer, LoadMaterialVariants(id));
        if (prop is CoffeeMugProp mug) ConfigureMug(mug, item, visual);
        if (prop is SeasonalTramProp)
        {
            // Keeps the look across saves. Items already released without it (mug, landscape frame, Ringhoffer 240) must
            // not start using it: the game stores the values in one list without IDs, so saves would shift.
            if (prop is Ringhoffer240Prop) tramLooks = new ShipItemStore("Ringhoffer240Looks", "the looks of Ringhoffer 240 trams", item,
                tram => (int)((SeasonalTramProp)tram).CurrentLook, (int)SeasonalTramProp.Look.Normal, Logger.LogError);
            else item.saveItemVariable = true;
            var christmasIcon = assets.LoadAsset<Sprite>($"Assets/MoreScrapItems/Models/{id}{ChristmasSuffix}Icon.png");
            if (item.itemIcon == null || christmasIcon == null) throw new InvalidOperationException($"Missing {id} icons; update DLL and asset bundle together.");
            var christmasTitle = "Christmas " + title;
            var lights = prefab.GetComponentsInChildren<Light>(true);
            var grip = AddGrip(prefab, id);
            if (prop is Ringhoffer240Prop car)
                car.Configure(mainRenderer, renderers.First(renderer => renderer.name == id + "Decoration"),
                    LoadChristmasMaterial(id), christmasIcon, christmasTitle, lights, grip);
            else if (prop is TramSetProp tram)
                tram.Configure(MakeCoupler(visual), renderers, LoadChristmasMaterial(id), christmasIcon, christmasTitle, lights, grip);
            else if (prop is MazackaProp mazacka)
                mazacka.Configure(looks!,
                    new[] { mainRenderer, renderers.First(renderer => renderer.name == id + ChristmasSuffix) },
                    christmasIcon, christmasTitle, lights, grip);
        }
        if (IsFrame(id))
        {
            var placed = assets.LoadAsset<GameObject>($"Assets/MoreScrapItems/Prefabs/{id}Placed.prefab");
            if (placed == null) throw new InvalidOperationException($"Missing placed model of {id}; update DLL and asset bundle together.");
            var placedBox = placed.GetComponent<BoxCollider>();
            // Leave 0.1 mm clearance for the final rotation of the placed frame in v81.
            item.verticalOffset = placedBox.size.y / 2 - placedBox.center.y + .0001f;
            prefab.AddComponent<FramePresentation>().Configure(prop, visual.GetComponentInChildren<MeshFilter>(),
                model, placed, collider, scanCollider);
            ((FrameProp)prop).Configure(AddGrip(prefab, id));
        }
        Utilities.FixMixerGroups(prefab);
        Items.RegisterScrap(item, rarity, Levels.LevelTypes.All);
        registered.Add(item);
        Logger.LogInfo($"Registered {item.itemName}; value {item.minValue}-{item.maxValue}; rarity {rarity}.");
    }

    private void ConfigureMug(CoffeeMugProp mug, Item item, GameObject visual)
    {
        var parts = visual.GetComponentsInChildren<Transform>(true);
        Transform Part(string name) => parts.FirstOrDefault(part => part.name == name)
            ?? throw new InvalidOperationException($"Missing mug part {name}; update DLL and asset bundle together.");
        AudioClip Clip(string name)
        {
            var clip = assets!.LoadAsset<AudioClip>($"Assets/MoreScrapItems/Audio/{name}.wav");
            return clip != null ? clip : throw new InvalidOperationException($"Missing sound {name}; update DLL and asset bundle together.");
        }
        var steamMaterial = assets!.LoadAsset<Material>("Assets/MoreScrapItems/Materials/MugSteam.mat");
        if (steamMaterial == null) throw new InvalidOperationException("Missing steam material; update DLL and asset bundle together.");

        // One click drinks; the mug never stays switched on.
        item.automaticallySetUsingPower = false;
        MugMotion.SetHold(item.positionOffset, item.rotationOffset);
        var prefab = mug.gameObject;
        var disc = prefab.AddComponent<CoffeeDisc>();
        disc.Configure(Part("QuotaMugCoffee"), Part("CoffeeFull"), Part("CoffeeEmpty"), Part("MouthPoint"));
        var steam = prefab.AddComponent<CoffeeSteam>();
        steam.Configure(Part("SteamOrigin"), steamMaterial);
        var mouth = new GameObject("DrinkingSound");
        mouth.transform.SetParent(prefab.transform, false);
        var voice = mouth.AddComponent<AudioSource>();
        voice.playOnAwake = false; voice.spatialBlend = 1;
        voice.volume = .5f; voice.minDistance = 1; voice.maxDistance = 12;
        mug.Configure(AddGrip(prefab, item.name), disc, steam, voice,
            new[] { Clip("MugSip1"), Clip("MugSip2") }, Clip("MugEmpty"));
        // 0.1.0 released the mug without a saved value; a mug from such a save is full.
        mugSips = new ShipItemStore("QuotaMugSips", "the coffee in Quota mugs", item,
            saved => ((CoffeeMugProp)saved).SipsLeft, MugCoffee.FullSips, Logger.LogError);
        CoffeeMugProp.FirstSips = () => mugSips.TryTake(out int sips) ? sips : MugCoffee.FullSips;
    }

    private static bool IsTram(string id) => id is "Ringhoffer240" or "Ringhoffer2172" or "Mazacka";

    private static bool IsFrame(string id) => FrameGrip.Poses.ContainsKey(id);

    private static HandGrip AddGrip(GameObject prefab, string id)
    {
        var grip = prefab.AddComponent<HandGrip>();
        grip.Configure(id);
        return grip;
    }

    // The Christmas look is a second model in the same prefab. Both have the same outline, so the
    // collider and scan box of the everyday one fit either; it stays hidden until the look is known.
    private GameObject AddChristmasModel(GameObject prefab, GameObject everyday, string id)
    {
        var model = assets!.LoadAsset<GameObject>($"Assets/MoreScrapItems/Prefabs/{id}{ChristmasSuffix}.prefab");
        if (model == null) throw new InvalidOperationException("Missing Christmas model; update DLL and asset bundle together.");
        var christmas = Instantiate(model, prefab.transform);
        christmas.name = "ModelChristmas";
        var box = christmas.GetComponent<BoxCollider>();
        if ((box.size - everyday.GetComponent<BoxCollider>().size).magnitude > .01f)
            Logger.LogWarning("The two Mazacka models differ in size; the collider follows the everyday one.");
        DestroyImmediate(box);
        christmas.SetActive(false);
        return christmas;
    }

    // Hangs the trailer and its saloon light on a joint between the coupler heads.
    private static Transform MakeCoupler(GameObject visual)
    {
        var parts = visual.GetComponentsInChildren<Transform>(true);
        Transform Part(string name) => parts.FirstOrDefault(part => part.name == name)
            ?? throw new InvalidOperationException($"Missing tram part {name}; update DLL and asset bundle together.");
        var coupler = new GameObject("TrailerCoupler").transform;
        coupler.SetParent(visual.transform, false);
        coupler.position = Part("TrailerPivot").position;
        Part("Ringhoffer2172Trailer").SetParent(coupler, true);
        Part("TrailerSaloonLight").SetParent(coupler, true);
        return coupler;
    }

    private Material LoadChristmasMaterial(string id)
    {
        var material = assets!.LoadAsset<Material>($"Assets/MoreScrapItems/Materials/{id}{ChristmasSuffix}Atlas.mat");
        return material != null ? material
            : throw new InvalidOperationException($"Missing Christmas material of {id}; update DLL and asset bundle together.");
    }

    // The asset builder bundles one material per Textures/<id>Variant<n>BaseColor.png.
    private Material[] LoadMaterialVariants(string id)
    {
        var bundle = assets!;
        var prefix = $"assets/morescrapitems/materials/{id}Variant".ToLowerInvariant();
        var variants = bundle.GetAllAssetNames()
            .Where(path => path.StartsWith(prefix, StringComparison.Ordinal))
            .OrderBy(path => path, StringComparer.Ordinal)
            .Select(path => bundle.LoadAsset<Material>(path))
            .ToArray();
        if (variants.Length == 0) throw new InvalidOperationException($"Missing {id} material variants; update DLL and asset bundle together.");
        return variants;
    }

    private void StartRoundForTesting(On.StartOfRound.orig_Start original, StartOfRound round)
    {
        original(round);
        if (!testSpawnDone) round.StartCoroutine(SpawnForTesting());
    }

    private IEnumerator SpawnForTesting()
    {
        yield return new WaitForSeconds(3);
        var playerController = GameNetworkManager.Instance?.localPlayerController;
        if (Unity.Netcode.NetworkManager.Singleton == null || !Unity.Netcode.NetworkManager.Singleton.IsHost || playerController == null) yield break;
        testSpawnDone = true;
        var spawned = new List<(PhysicsProp prop, SeasonalTramProp.Look requestedLook)>();
        var tests = new List<(Item item, SeasonalTramProp.Look look)>();
        foreach (var item in registered)
        {
            bool seasonal = item.spawnPrefab.GetComponent<SeasonalTramProp>() != null;
            tests.Add((item, seasonal ? SeasonalTramProp.Look.Normal : SeasonalTramProp.Look.None));
            if (seasonal) tests.Add((item, SeasonalTramProp.Look.Christmas));
        }
        var player = playerController.transform;
        var rotation = Quaternion.LookRotation(-player.forward);
        int slot = 0;
        foreach (var (item, look) in tests)
        {
            if (!FloorPlacement.TryShipSlot(player, item, rotation, ref slot, out var position))
            {
                Logger.LogError($"No clear ship floor for {item.itemName}. Restart the test facing the open aisle.");
                break;
            }
            var instance = Instantiate(item.spawnPrefab, position + Vector3.up * .1f, rotation, StartOfRound.Instance.elevatorTransform);
            var prop = instance.GetComponent<PhysicsProp>();
            (prop as SeasonalTramProp)?.ForceLook(look);
            instance.GetComponent<Unity.Netcode.NetworkObject>().Spawn();
            prop.SetScrapValue((item.minValue + item.maxValue) / 2);
            // Register the price and collection day together with the ship flags.
            playerController.SetItemInElevator(true, true, prop);
            spawned.Add((prop, look));
            Logger.LogInfo("TEST_SPAWN_COMPLETE " + TitleOf(prop));
        }
        yield return null;      // let MaterialVariant pick; a fixed update can come before the first Update
        yield return new WaitForFixedUpdate();
        var discoverable = UnityEngine.Object.FindObjectsByType<GrabbableObject>(FindObjectsSortMode.None);
        foreach (var (prop, requestedLook) in spawned)
        {
            if (!discoverable.Contains(prop))
                Logger.LogError($"Ship save and late-join searches cannot find {TitleOf(prop)}.");
            if (prop is SeasonalTramProp tram && !MatchesLook(tram, requestedLook))
                Logger.LogError($"Expected {requestedLook} {prop.itemProperties.itemName}, got {tram.CurrentLook} with renderer {tram.mainObjectRenderer?.name} and material {tram.mainObjectRenderer?.sharedMaterial?.name}.");
            var expectedTitle = requestedLook == SeasonalTramProp.Look.Christmas
                ? "Christmas " + prop.itemProperties.itemName : prop.itemProperties.itemName;
            var node = prop.GetComponentInChildren<ScanNodeProperties>();
            if (node == null || node.headerText != expectedTitle || node.scrapValue != prop.scrapValue
                || !ScanRayHitsNode(node))
                Logger.LogError($"Invalid or unreachable scan node for {expectedTitle}.");
            else
                Logger.LogInfo($"TEST_SCAN_NODE {node.headerText}: {node.subText}");
            LogFrameVariant(prop);
        }
        if (!testHolding!.Value) yield break;
        yield return new WaitForSeconds(6);
        var beginGrab = playerController.GetType().GetMethod("BeginGrabObject", BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic)!;
        foreach (var (prop, requestedLook) in spawned)
        {
            if (!string.IsNullOrEmpty(holdingTestItem!.Value) && prop.itemProperties.name != holdingTestItem.Value) continue;
            // Exercise the actual raycast, network RPC, inventory and grab animation.
            var camera = playerController.gameplayCamera.transform;
            bool valid = false;
            for (int attempt = 0; attempt < 5 && !valid; attempt++)
            {
                prop.transform.position = camera.position + camera.forward * (1.0f + attempt * .1f) - prop.GetComponent<BoxCollider>().center;
                prop.fallTime = 1; prop.hasHitGround = true;
                Physics.SyncTransforms();
                beginGrab.Invoke(playerController, null);
                yield return new WaitForSeconds(2);
                valid = playerController.currentlyHeldObjectServer == prop && prop.isHeld && prop.parentObject == playerController.localItemHolder;
                Logger.LogInfo($"GRAB_ATTEMPT {prop.itemProperties.itemName}: attempt={attempt + 1}; held={valid}");
            }
            Logger.LogInfo($"HOLD_TEST {TitleOf(prop)}: held={valid}; hand={prop.parentObject?.eulerAngles}; model={prop.transform.eulerAngles}");
            LogFrameState(prop, "held");
            if (!valid) { Logger.LogError("Normal grab failed in holding test."); yield break; }
            for (int second = 0; second < 45; second++)
            {
                if (prop == null || playerController == null || playerController.isPlayerDead ||
                    playerController.currentlyHeldObjectServer != prop || prop.isPocketed) yield break;
                Config.Reload();
                var pose = poses[prop.itemProperties.name];
                prop.itemProperties.positionOffset = pose.position.Value;
                prop.itemProperties.rotationOffset = pose.rotation.Value;
                ApplyGripSettings();
                if (prop is CoffeeMugProp) MugMotion.SetHold(pose.position.Value, pose.rotation.Value);
                yield return new WaitForSeconds(1);
                if (second == 5) LogTramState(prop, "held", requestedLook);
            }
            if (prop == null || playerController == null || playerController.isPlayerDead) yield break;
            if (prop is LitTramProp tram && playerController.currentlyHeldObjectServer == prop)
                yield return TestTramInventory(playerController, tram, requestedLook);
            if (prop is CoffeeMugProp mug)
            {
                if (!HoldingMug(playerController, mug) || mug.SipsLeft != MugCoffee.FullSips) yield break;
                yield return TestMug(playerController, mug);
                if (!HoldingMug(playerController, mug)) yield break;
            }
            if (playerController.currentlyHeldObjectServer != prop) yield break;
            var dropper = playerController.transform.position;
            playerController.DiscardHeldObject();
            yield return new WaitForSeconds(.7f);
            if (IsTram(prop.itemProperties.name))
                Logger.LogInfo($"TRAM_DROP_AUDIO clip={prop.itemProperties.dropSFX?.name}; playing={prop.GetComponent<AudioSource>().isPlaying}");
            yield return new WaitForSeconds(1.3f);
            Logger.LogInfo($"DROP_TEST {TitleOf(prop)}: released={!prop.isHeld && prop.parentObject == null}");
            LogDropFacing(prop, dropper);
            LogFrameState(prop, "placed");
            LogTramState(prop, "placed", requestedLook);
            if (prop is CoffeeMugProp || IsTram(prop.itemProperties.name))
            {
                string label = prop is CoffeeMugProp ? "MUG_FLOOR" : "TRAM_FLOOR";
                var bounds = prop.mainObjectRenderer.bounds;
                // Include both cars of a tram set, but exclude the mug's moving steam.
                if (prop is not CoffeeMugProp)
                    foreach (var renderer in prop.GetComponentsInChildren<MeshRenderer>())
                        bounds.Encapsulate(renderer.bounds);
                if (Physics.Raycast(bounds.center + Vector3.up * .5f, Vector3.down, out var floor, 2,
                    LayerMask.GetMask("Room", "Colliders"), QueryTriggerInteraction.Ignore))
                    Logger.LogInfo($"{label} gap={bounds.min.y - floor.point.y:F4}; bounds={bounds.size}");
                else
                    Logger.LogWarning($"{label} no floor raycast hit.");
            }
            if (prop.GetComponent<FramePresentation>() != null)
            {
                yield return new WaitForSeconds(8);
                prop.transform.position = camera.position + camera.forward * 1.3f;
                prop.fallTime = 1; prop.hasHitGround = true;
                Physics.SyncTransforms();
                beginGrab.Invoke(playerController, null);
                yield return new WaitForSeconds(2);
                Logger.LogInfo($"REGRAB_TEST {TitleOf(prop)}: held={prop.isHeld && playerController.currentlyHeldObjectServer == prop}");
                LogFrameState(prop, "held");
                yield return new WaitForSeconds(8);
                dropper = playerController.transform.position;
                playerController.DiscardHeldObject();
                yield return new WaitForSeconds(2);
                LogDropFacing(prop, dropper);
                LogFrameState(prop, "placed");
            }
        }
    }

    private static string TitleOf(PhysicsProp prop) => prop is SeasonalTramProp tram ? tram.Title : prop.itemProperties.itemName;

    private void LogDropFacing(PhysicsProp prop, Vector3 dropper)
    {
        if (prop is not (FrameProp or LitTramProp)) return;
        var direction = Vector3.ProjectOnPlane(dropper - prop.transform.position, Vector3.up);
        float angle = Vector3.Angle(prop.transform.forward, direction);
        Logger.LogInfo($"DROP_FACING {TitleOf(prop)}: angle={angle:F1}; upright={Vector3.Dot(prop.transform.up, Vector3.up) > .999f}");
    }

    private static bool ScanRayHitsNode(ScanNodeProperties node)
    {
        var collider = node.GetComponent<BoxCollider>();
        if (collider == null) return false;
        var bounds = collider.bounds;
        var origin = bounds.center + Vector3.up * (bounds.extents.y + .1f);
        return Physics.RaycastAll(origin, Vector3.down, bounds.size.y + .2f, LayerMask.GetMask("ScanNode"))
            .Any(hit => hit.collider == collider && hit.transform.GetComponent<ScanNodeProperties>() == node);
    }

    // The same picture must survive both mesh changes and a second pickup.
    private void LogFrameVariant(PhysicsProp prop)
    {
        if (prop.GetComponent<FramePresentation>() == null) return;
        var material = prop.mainObjectRenderer.sharedMaterial;
        bool valid = ShowsVariant(prop);
        Logger.LogInfo($"TEST_FRAME_VARIANT {TitleOf(prop)}: material={material?.name}; networkId={prop.NetworkObjectId}; valid={valid}");
        if (!valid) Logger.LogError($"{TitleOf(prop)} does not show the picture selected for its network ID.");
    }

    private static bool ShowsVariant(PhysicsProp prop)
    {
        var renderer = prop.mainObjectRenderer;
        return renderer.enabled && renderer.gameObject.activeInHierarchy && renderer.sharedMaterial != null
            && prop.TryGetComponent<MaterialVariant>(out var variant) && renderer.sharedMaterial == variant.ExpectedMaterial;
    }

    private void LogFrameState(PhysicsProp prop, string expected)
    {
        var frame = prop.GetComponent<FramePresentation>();
        if (frame == null) return;
        var mesh = prop.GetComponentInChildren<MeshFilter>().sharedMesh;
        bool held = expected == "held";
        bool grip = prop is GrippedProp { GripActive: true };
        bool valid = frame.ShowingHeld == held && grip == held && ShowsVariant(prop);
        Logger.LogInfo($"FRAME_STATE {TitleOf(prop)} expected={expected}; valid={valid}; grip={grip}; mesh={mesh.name}; material={prop.mainObjectRenderer.sharedMaterial?.name}; floorOffset={prop.itemProperties.verticalOffset:F4}; localBounds={prop.GetComponent<BoxCollider>().size}");
        if (!valid) Logger.LogError("Unexpected frame presentation, grip or picture.");
        if (expected == "placed")
        {
            var bounds = prop.mainObjectRenderer.bounds;
            if (Physics.Raycast(bounds.center + Vector3.up * .5f, Vector3.down, out var hit, 2,
                LayerMask.GetMask("Room", "Colliders"), QueryTriggerInteraction.Ignore))
                Logger.LogInfo($"FRAME_FLOOR gap={bounds.min.y - hit.point.y:F4}; rendererCount={prop.GetComponentsInChildren<MeshRenderer>().Length}");
            else
                Logger.LogWarning("FRAME_FLOOR no floor raycast hit.");
        }
    }

    private IEnumerator TestTramInventory(GameNetcodeStuff.PlayerControllerB player, LitTramProp tram,
        SeasonalTramProp.Look requestedLook)
    {
        // Mirror ScrollMouse_performed: the local slot switch alone never reaches other players.
        const BindingFlags flags = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;
        var type = player.GetType();
        var nextSlot = type.GetMethod("NextItemSlot", flags);
        var switchSlot = type.GetMethod("SwitchToItemSlot", flags);
        var syncSlot = type.GetMethod("SwitchItemSlotsServerRpc", flags);
        if (nextSlot == null || switchSlot == null || syncSlot == null)
        {
            Logger.LogWarning("Skipped tram inventory test: missing slot switch methods.");
            yield break;
        }

        int Adjacent(bool forward) => (int)nextSlot.Invoke(player, new object[] { forward });
        void Scroll(int target, bool forward)
        {
            switchSlot.Invoke(player, new object?[] { target, null });
            syncSlot.Invoke(player, new object[] { forward });
        }

        int slot = player.currentItemSlot;
        int empty = Adjacent(true);
        bool forward = player.ItemSlots[empty] == null;
        if (!forward) empty = Adjacent(false);
        if (player.ItemSlots[empty] != null)
        {
            Logger.LogWarning("Skipped tram inventory test: need an adjacent empty slot.");
            yield break;
        }

        Scroll(empty, forward);
        yield return new WaitForSeconds(1);
        LogTramState(tram, "pocketed", requestedLook);
        if (player.currentItemSlot != empty || player.ItemSlots[slot] != tram) yield break;
        Scroll(slot, !forward);
        yield return new WaitForSeconds(2);
        LogTramState(tram, "reequipped", requestedLook);
    }

    private static bool HoldingMug(GameNetcodeStuff.PlayerControllerB player, CoffeeMugProp mug) =>
        player != null && !player.isPlayerDead && mug != null && mug.isHeld && !mug.isPocketed &&
        player.currentlyHeldObjectServer == mug && mug.parentObject == player.localItemHolder;

    // Empties a full mug and then tries once more.
    private IEnumerator TestMug(GameNetcodeStuff.PlayerControllerB player, CoffeeMugProp mug)
    {
        var view = player.gameplayCamera;
        Logger.LogInfo($"MUG_CAMERA near={view.nearClipPlane:F3}; fov={view.fieldOfView:F1}");
        if (view.nearClipPlane > .08f) Logger.LogWarning("The camera's near plane may cut the mug at the mouth.");
        // Independent expectations for the test spawn (midpoint of 50–110), including the empty try.
        int[] prices = { 80, 70, 60, 51, 41, 32, 32 };
        LogMugState(player, mug, "held", MugCoffee.FullSips, prices[0]);
        for (int sip = 1; sip <= MugCoffee.FullSips + 1; sip++)
        {
            if (!HoldingMug(player, mug)) yield break;
            int before = MugCoffee.FullSips + 1 - sip;
            bool empty = before == 0;
            int price = prices[sip];
            int expectedTotal = RoundManager.Instance.scrapCollectedInLevel;
            if (mug.isInShipRoom && !mug.scrapPersistedThroughRounds) expectedTotal -= mug.scrapValue - price;
            mug.UseItemOnClient();
            int total = RoundManager.Instance.scrapCollectedInLevel;
            if (total != expectedTotal) Logger.LogError($"MUG_TOTAL {sip}: got {total}, expected {expectedTotal}.");
            bool started = mug.Drinking && player.activatingItem;
            yield return new WaitForSeconds(empty ? MugMotion.EmptyMoment : MugMotion.SipMoment);
            if (!HoldingMug(player, mug)) yield break;
            float lean = HeadLean.Applied;
            started &= mug.GestureShown && lean > 1;
            Logger.LogInfo($"MUG_GESTURE {sip}: empty={empty}; valid={started}; lean={lean:F1}");
            if (!started) Logger.LogError("The drinking gesture did not start.");
            yield return new WaitForSeconds((empty ? MugMotion.EmptyDuration : MugMotion.SipDuration) + .5f);
            if (!HoldingMug(player, mug)) yield break;
            LogMugState(player, mug, "use " + sip, Mathf.Max(0, before - 1), price);
        }
    }

    private void LogMugState(GameNetcodeStuff.PlayerControllerB player, CoffeeMugProp mug, string step, int sips, int price)
    {
        bool released = !player.activatingItem && !mug.Drinking, level = !HeadLean.Active;
        bool valid = mug.SipsLeft == sips && mug.scrapValue == price && mug.CoffeeVisible == sips > 0
            && mug.SteamVisible == sips > 0 && released && level && mug.GripActive && !mug.GestureShown;
        Logger.LogInfo($"MUG_STATE {step}: valid={valid}; sips={mug.SipsLeft}; price={mug.scrapValue}; expectedPrice={price}; coffee={mug.CoffeeVisible}; steam={mug.SteamVisible}; released={released}; cameraLevel={level}; grip={mug.GripActive}");
        if (!valid) Logger.LogError("Mug state did not match the sips taken.");
    }

    // Checks what is on screen, not just the stored choice.
    private static bool MatchesLook(SeasonalTramProp tram, SeasonalTramProp.Look requested)
    {
        string look = tram.itemProperties.name + (requested == SeasonalTramProp.Look.Christmas ? ChristmasSuffix : "");
        var renderer = tram.mainObjectRenderer;
        if (tram.CurrentLook != requested || renderer == null || !renderer.gameObject.activeInHierarchy) return false;
        if (tram is MazackaProp) return renderer.name == look;
        var parts = tram.GetComponentsInChildren<MeshRenderer>();      // without a hidden decoration
        return parts.Length == tram.VisibleParts &&
            parts.All(car => car.sharedMaterial != null && car.sharedMaterial.name == look + "Atlas");
    }

    private void LogTramState(PhysicsProp prop, string expected, SeasonalTramProp.Look requestedLook)
    {
        if (prop is not LitTramProp tram) return;
        bool held = expected is "held" or "reequipped";
        bool pocketed = expected == "pocketed";
        int lit = tram.GetComponentsInChildren<Light>(true).Count(lamp => lamp.isActiveAndEnabled);
        int visible = tram.GetComponentsInChildren<MeshRenderer>(true).Count(part => part.enabled && part.gameObject.activeInHierarchy);
        bool valid = visible == (pocketed ? 0 : tram.VisibleParts) &&
            tram.isPocketed == pocketed && lit == (pocketed ? 0 : 3) && tram.GripActive == held;
        var details = "";
        if (tram is TramSetProp set)
        {
            float bend = set.TrailerBend;
            valid &= held ? bend > 1f : bend < .01f;
            details += $"; trailerBend={bend:F1}";
        }
        if (tram is SeasonalTramProp seasonal)
        {
            valid &= MatchesLook(seasonal, requestedLook) && seasonal.mainObjectRenderer.enabled == !pocketed;
            details += $"; look={seasonal.CurrentLook}; requested={requestedLook}";
        }
        Logger.LogInfo($"TRAM_STATE {TitleOf(prop)} expected={expected}; valid={valid}; lit={lit}; visible={visible}; grip={tram.GripActive}{details}");
        if (!valid) Logger.LogError("Tram presentation did not match the grab state.");
    }

    private static AudioClip MakeSound(string name, float frequency)
    {
        const int rate = 22050;
        var samples = new float[rate / 10];
        for (int i = 0; i < samples.Length; i++)
        {
            float time = i / (float)rate;
            samples[i] = .2f * (float)(Math.Sin(2 * Math.PI * frequency * time) * Math.Exp(-time * 65));
        }
        var clip = AudioClip.Create(name + "Clink", samples.Length, 1, rate, false);
        clip.SetData(samples, 0);
        return clip;
    }
}
