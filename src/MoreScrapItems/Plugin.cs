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
    public const string Version = "0.1.0";
    private AssetBundle? assets;
    private readonly List<Item> registered = new();
    private ConfigEntry<bool>? testSpawn;
    private ConfigEntry<bool>? testHolding;
    private ConfigEntry<string>? holdingTestItem;
    private readonly Dictionary<string, (ConfigEntry<Vector3> position, ConfigEntry<Vector3> rotation)> poses = new();
    private ConfigEntry<Vector3>? handRotation;
    private ConfigEntry<Vector3>? fingerCurl;
    private bool testSpawnDone;

    private void Awake()
    {
        testSpawn = Config.Bind("Development", "SpawnInShipForTesting", false, "Host only: spawn one of each item near the player once per game launch, for local testing.");
        testHolding = Config.Bind("Development", "RunHoldingTest", false, "Local development only: use the game's normal grab and discard routines to inspect all items. Requires SpawnInShipForTesting.");
        holdingTestItem = Config.Bind("Development", "HoldingTestItem", "", "Optional item ID to limit the holding test to one item.");
        var mugRarity = Config.Bind("Spawn", "QuotaMugRarity", 25,
            new ConfigDescription("Relative spawn weight on all moons. Set 0 to disable.", new AcceptableValueRange<int>(0, 1000)));
        var frameRarity = Config.Bind("Spawn", "MoonFrameRarity", 18,
            new ConfigDescription("Relative spawn weight on all moons. Set 0 to disable.", new AcceptableValueRange<int>(0, 1000)));
        var tramRarity = Config.Bind("Spawn", "Ringhoffer240Rarity", 12,
            new ConfigDescription("Relative spawn weight on all moons. Set 0 to disable.", new AcceptableValueRange<int>(0, 1000)));
        var tramSetRarity = Config.Bind("Spawn", "Ringhoffer2172Rarity", 12,
            new ConfigDescription("Relative spawn weight on all moons. Set 0 to disable.", new AcceptableValueRange<int>(0, 1000)));
        handRotation = Config.Bind("Holding", "Ringhoffer2172HandRotation", HandGrip.DefaultHandRotation, "Wrist rotation added to the game's one-handed pose, in degrees.");
        fingerCurl = Config.Bind("Holding", "Ringhoffer2172FingerCurl", Vector3.zero, "Extra finger curl in degrees: thumb, knuckles, fingertips. Positive closes the hand.");
        ApplyGripSettings();
        var bundlePath = Path.Combine(Path.GetDirectoryName(Info.Location)!, "morescrapassets");
        assets = AssetBundle.LoadFromFile(bundlePath);
        if (assets == null) throw new InvalidOperationException("Cannot load More Scrap Items asset bundle: " + bundlePath);
        Register("QuotaMug", "Quota mug", 71001, 50, 110, 1.03f, mugRarity.Value);
        Register("MoonFrame", "Sírius frame", 71002, 90, 180, 1.06f, frameRarity.Value);
        Register("Ringhoffer240", "Ringhoffer 240 tram", 71003, 110, 220, 1.08f, tramRarity.Value);
        Register("Ringhoffer2172", "Ringhoffer 2172 tram", 71004, 110, 220, 1.08f, tramSetRarity.Value);
        Logger.LogInfo($"More Scrap Items {Version}: Quota mug, Sírius frame, Ringhoffer 240 tram and Ringhoffer 2172 tram registered.");
        if (testSpawn.Value) On.StartOfRound.Start += StartRoundForTesting;
    }

    private void ApplyGripSettings()
    {
        HandGrip.HandRotation = handRotation!.Value;
        HandGrip.FingerCurl = fingerCurl!.Value;
    }

    private void Register(string id, string title, int itemId, int min, int max, float weight, int rarity)
    {
        var model = assets!.LoadAsset<GameObject>($"Assets/MoreScrapItems/Prefabs/{id}.prefab");
        if (model == null) throw new InvalidOperationException("Missing model: " + id);
        var prefab = NetworkPrefabs.CreateNetworkPrefab(Guid + "." + id);
        DontDestroyOnLoad(prefab.transform.root.gameObject);
        prefab.tag = "PhysicsProp"; prefab.layer = LayerMask.NameToLayer("Props");
        var visual = Instantiate(model, prefab.transform);
        visual.name = "Model";
        var renderers = visual.GetComponentsInChildren<MeshRenderer>(true);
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
        item.spawnPositionTypes = new List<ItemGroup>(); item.toolTips = Array.Empty<string>();
        item.meshVariants = Array.Empty<Mesh>(); item.materialVariants = Array.Empty<Material>();
        item.clinkAudios = Array.Empty<AudioClip>();
        var sound = MakeSound(id, id == "QuotaMug" ? 1700f : 650f);
        item.grabSFX = sound; item.dropSFX = sound; item.pocketSFX = sound;
        item.restingRotation = Vector3.zero;
        item.verticalOffset = collider.size.y / 2;
        item.positionOffset = id switch {
            "QuotaMug" => new Vector3(.015f,.22f,-.02f),
            "Ringhoffer240" => new Vector3(-.05f,.20f,-.10f),
            "Ringhoffer2172" => new Vector3(-.278f,.052f,.034f),
            _ => new Vector3(.18f,.24f,0)
        };
        // The game's hand anchor has a quarter-turn roll: compensate so each model stays upright.
        // The 2172 is cradled in a turned hand (HandGrip), nose up, so that its trailer hangs clear of the arm.
        item.rotationOffset = id == "Ringhoffer2172" ? new Vector3(51.2f,-178.1f,-.4f) : new Vector3(0,180,90);
        // The 2172 uses its own keys: values saved for the earlier level grip do not fit the turned hand.
        var pose = id == "Ringhoffer2172" ? id + "Grip" : id;
        var position = Config.Bind("Holding", pose + "Position", item.positionOffset, "Position relative to the game's hand anchor, in metres.");
        var rotation = Config.Bind("Holding", pose + "Rotation", item.rotationOffset, "Rotation relative to the game's hand anchor, in degrees.");
        poses[id] = (position, rotation);
        item.positionOffset = position.Value; item.rotationOffset = rotation.Value;
        item.itemIcon = assets.LoadAsset<Sprite>($"Assets/MoreScrapItems/Models/{id}Icon.png");
        if (id is "Ringhoffer240" or "Ringhoffer2172")
        {
            var bell = assets.LoadAsset<AudioClip>("Assets/MoreScrapItems/Audio/Ringhoffer240Bell.wav");
            if (bell == null) throw new InvalidOperationException("Missing tram bell; update DLL and asset bundle together.");
            item.dropSFX = bell;
            item.clinkAudios = new[] { bell };
            // The game lifts discarded props approximately 4 cm above their resting offset.
            item.verticalOffset = collider.size.y / 2 - collider.center.y - .04f;
        }
        item.spawnPrefab = prefab;
        var prop = id == "Ringhoffer2172" ? prefab.AddComponent<TramSetProp>() : prefab.AddComponent<PhysicsProp>();
        // Multi-part models name the main mesh after the item.
        var mainRenderer = renderers.FirstOrDefault(renderer => renderer.name == id) ?? renderers[0];
        prop.itemProperties = item; prop.grabbable = true; prop.grabbableToEnemies = true;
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
        if (id == "QuotaMug")
            prefab.AddComponent<MaterialVariant>().Configure(prop, renderers[0], LoadMaterialVariants(id));
        if (prop is TramSetProp tram)
            tram.Configure(MakeCoupler(visual), visual.GetComponentsInChildren<Light>(true), prefab.AddComponent<HandGrip>());
        if (id == "MoonFrame")
        {
            var placed = assets.LoadAsset<GameObject>("Assets/MoreScrapItems/Prefabs/MoonFramePlaced.prefab");
            if (placed == null) throw new InvalidOperationException("Missing placed frame model; update DLL and asset bundle together.");
            var placedBox = placed.GetComponent<BoxCollider>();
            // The game raises a discarded prop by about 4 cm after applying verticalOffset.
            item.verticalOffset = placedBox.size.y / 2 - placedBox.center.y - .04f;
            prefab.AddComponent<FramePresentation>().Configure(prop, visual.GetComponentInChildren<MeshFilter>(),
                model, placed, collider, scanCollider);
        }
        Utilities.FixMixerGroups(prefab);
        Items.RegisterScrap(item, rarity, Levels.LevelTypes.All);
        registered.Add(item);
        Logger.LogInfo($"Registered {item.itemName}; value {item.minValue}-{item.maxValue}; rarity {rarity}.");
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
        var spawned = new List<PhysicsProp>();
        for (int index = 0; index < registered.Count; index++)
        {
            var player = playerController.transform;
            var lateralOffset = (index - (registered.Count - 1) * .5f) * .6f;
            var instance = Instantiate(registered[index].spawnPrefab, player.position + player.forward * 1.5f + player.right * lateralOffset + Vector3.up, Quaternion.identity);
            instance.GetComponent<Unity.Netcode.NetworkObject>().Spawn();
            var prop = instance.GetComponent<PhysicsProp>();
            prop.SetScrapValue((registered[index].minValue + registered[index].maxValue) / 2);
            spawned.Add(prop);
            Logger.LogInfo("TEST_SPAWN_COMPLETE " + registered[index].itemName);
        }
        yield return new WaitForFixedUpdate();
        foreach (var prop in spawned)
        {
            var node = prop.GetComponentInChildren<ScanNodeProperties>();
            if (node == null || node.headerText != prop.itemProperties.itemName || node.scrapValue != prop.scrapValue
                || !ScanRayHitsNode(node))
                Logger.LogError($"Invalid or unreachable scan node for {prop.itemProperties.name}.");
            else
                Logger.LogInfo($"TEST_SCAN_NODE {node.headerText}: {node.subText}");
        }
        if (!testHolding!.Value) yield break;
        yield return new WaitForSeconds(6);
        var beginGrab = playerController.GetType().GetMethod("BeginGrabObject", BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic)!;
        foreach (var prop in spawned)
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
            Logger.LogInfo($"HOLD_TEST {prop.itemProperties.itemName}: held={valid}; hand={prop.parentObject?.eulerAngles}; model={prop.transform.eulerAngles}");
            LogFrameState(prop, "held");
            if (!valid) { Logger.LogError("Normal grab failed in holding test."); yield break; }
            for (int second = 0; second < 45; second++)
            {
                Config.Reload();
                var pose = poses[prop.itemProperties.name];
                prop.itemProperties.positionOffset = pose.position.Value;
                prop.itemProperties.rotationOffset = pose.rotation.Value;
                ApplyGripSettings();
                yield return new WaitForSeconds(1);
                if (second == 5) LogTramState(prop, "held");
            }
            if (prop is TramSetProp && playerController.currentlyHeldObjectServer == prop)
            {
                // Use the game's inventory path so the test covers both PocketItem and EquipItem.
                int slot = playerController.currentItemSlot;
                int empty = Array.FindIndex(playerController.ItemSlots, item => item == null);
                var switchSlot = playerController.GetType().GetMethod("SwitchToItemSlot",
                    BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic);
                if (empty >= 0 && switchSlot != null)
                {
                    switchSlot.Invoke(playerController, new object?[] { empty, null });
                    yield return new WaitForSeconds(1);
                    LogTramState(prop, "pocketed");
                    switchSlot.Invoke(playerController, new object?[] { slot, null });
                    yield return new WaitForSeconds(2);
                    LogTramState(prop, "reequipped");
                }
                else Logger.LogWarning("Skipped tram inventory test: need an empty slot and SwitchToItemSlot.");
            }
            if (playerController.currentlyHeldObjectServer != prop) yield break;
            playerController.DiscardHeldObject();
            yield return new WaitForSeconds(.7f);
            if (prop.itemProperties.name is "Ringhoffer240" or "Ringhoffer2172")
                Logger.LogInfo($"TRAM_DROP_AUDIO clip={prop.itemProperties.dropSFX?.name}; playing={prop.GetComponent<AudioSource>().isPlaying}");
            yield return new WaitForSeconds(1.3f);
            Logger.LogInfo($"DROP_TEST {prop.itemProperties.itemName}: released={!prop.isHeld && prop.parentObject == null}");
            LogFrameState(prop, "placed");
            LogTramState(prop, "placed");
            if (prop.itemProperties.name is "Ringhoffer240" or "Ringhoffer2172")
            {
                var bounds = prop.mainObjectRenderer.bounds;
                // The game places the whole set at the drop point, between the two cars.
                foreach (var renderer in prop.GetComponentsInChildren<MeshRenderer>())
                    bounds.Encapsulate(renderer.bounds);
                if (Physics.Raycast(bounds.center + Vector3.up * .5f, Vector3.down, out var floor, 2,
                    LayerMask.GetMask("Room", "Colliders"), QueryTriggerInteraction.Ignore))
                    Logger.LogInfo($"TRAM_FLOOR gap={bounds.min.y - floor.point.y:F4}; bounds={bounds.size}");
                else
                    Logger.LogWarning("TRAM_FLOOR no floor raycast hit.");
            }
            if (prop.GetComponent<FramePresentation>() != null)
            {
                yield return new WaitForSeconds(8);
                prop.transform.position = camera.position + camera.forward * 1.3f;
                prop.fallTime = 1; prop.hasHitGround = true;
                Physics.SyncTransforms();
                beginGrab.Invoke(playerController, null);
                yield return new WaitForSeconds(2);
                Logger.LogInfo($"REGRAB_TEST Moon frame: held={prop.isHeld && playerController.currentlyHeldObjectServer == prop}");
                LogFrameState(prop, "held");
                yield return new WaitForSeconds(8);
                playerController.DiscardHeldObject();
                yield return new WaitForSeconds(2);
                LogFrameState(prop, "placed");
            }
        }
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

    private void LogFrameState(PhysicsProp prop, string expected)
    {
        var frame = prop.GetComponent<FramePresentation>();
        if (frame == null) return;
        var mesh = prop.GetComponentInChildren<MeshFilter>().sharedMesh;
        bool valid = frame.ShowingHeld == (expected == "held");
        Logger.LogInfo($"FRAME_STATE expected={expected}; valid={valid}; mesh={mesh.name}; floorOffset={prop.itemProperties.verticalOffset:F4}; localBounds={prop.GetComponent<BoxCollider>().size}");
        if (!valid) Logger.LogError("Frame presentation did not match the grab state.");
        if (expected == "placed")
        {
            var bounds = prop.mainObjectRenderer.bounds;
            if (Physics.Raycast(bounds.center + Vector3.up * .5f, Vector3.down, out var hit, 2,
                LayerMask.GetMask("Room", "Colliders"), QueryTriggerInteraction.Ignore))
                Logger.LogInfo($"FRAME_FLOOR gap={bounds.min.y - hit.point.y:F4}; rendererCount={prop.GetComponentsInChildren<MeshRenderer>().Length}");
        }
    }

    private void LogTramState(PhysicsProp prop, string expected)
    {
        if (prop is not TramSetProp tram) return;
        bool held = expected is "held" or "reequipped";
        bool pocketed = expected == "pocketed";
        int lit = tram.GetComponentsInChildren<Light>(true).Count(lamp => lamp.isActiveAndEnabled);
        var cars = tram.GetComponentsInChildren<MeshRenderer>(true);
        int visible = cars.Count(car => car.enabled && car.gameObject.activeInHierarchy);
        bool grip = tram.GetComponent<HandGrip>().Active;
        float bend = tram.TrailerBend;
        bool valid = cars.Length == 2 && visible == (pocketed ? 0 : 2) &&
            tram.isPocketed == pocketed && lit == (pocketed ? 0 : 3) && grip == held &&
            (held ? bend > 1f : bend < .01f);
        Logger.LogInfo($"TRAM_STATE expected={expected}; valid={valid}; lit={lit}; visible={visible}; grip={grip}; trailerBend={bend:F1}");
        if (!valid) Logger.LogError("Tram set presentation did not match the grab state.");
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
