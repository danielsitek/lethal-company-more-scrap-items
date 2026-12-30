using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using UnityEngine.Experimental.Rendering;
using UnityEngine.Rendering.HighDefinition;

[InitializeOnLoad]
public static class MoreScrapAssetBuilder
{
    const string Root = "Assets/MoreScrapItems";
    const float Ringhoffer240Length = .540f;
    const float Ringhoffer2172Length = 1.094f;
    const float MazackaLength = .6242f;
    const float MugHeight = .190f, MugWidth = .255f, MugDiameter = .190f;
    const string SteamTexture = Root + "/Textures/MugSteam.png", SteamMaterial = Root + "/Materials/MugSteam.mat";

    // The plugin moves the coffee between these and drinks from the last one.
    static readonly string[] MugAnchors = { "CoffeeFull", "CoffeeEmpty", "SteamOrigin", "MouthPoint" };

    // Trams whose FBX carries Light* anchors and whose atlas has an emissive counterpart, with their real length.
    static readonly Dictionary<string, float> LitTramLength = new Dictionary<string, float> {
        { "Ringhoffer240", Ringhoffer240Length }, { "Ringhoffer2172", Ringhoffer2172Length },
        { "Mazacka", MazackaLength }, { "MazackaChristmas", MazackaLength }
    };

    // Both poses of each frame share the same numbered picture atlases.
    static readonly Dictionary<string, int> FrameVariantCount = new Dictionary<string, int> {
        { "MoonFrame", 3 }, { "SiriusUpright", 3 }, { "LordSirius", 1 }
    };

    static MoreScrapAssetBuilder()
    {
        EditorApplication.delayCall += () => {
            if (!File.Exists("build-more-scrap.request")) return;
            File.Delete("build-more-scrap.request");
            Build();
        };
    }

    [MenuItem("Tools/More Scrap Items/Build models and scrap bundle")]
    public static void Build()
    {
        try
        {
            Directory.CreateDirectory(Root + "/Materials");
            Directory.CreateDirectory(Root + "/Prefabs");
            AssetDatabase.Refresh();
            MakeModel("QuotaMug", 1f);
            MakeSteamMaterial();
            foreach (var frame in FrameVariantCount.Keys)
            {
                MakeModel(frame, 1.4f);
                MakeModel(frame + "Placed", 1.4f, frame);
            }
            foreach (var tram in LitTramLength) MakeModel(tram.Key, 1.0f, null, tram.Value);
            ValidateMazackaColliders();
            MakeChristmasMaterial("Ringhoffer240");
            MakeChristmasMaterial("Ringhoffer2172");
            var variants = MakeMaterialVariants("QuotaMug")
                .Concat(FrameVariantCount.Keys.SelectMany(MakeMaterialVariants)).ToArray();
            AssetDatabase.SaveAssets();
            var itemAssets = new[] {
                Root + "/Prefabs/QuotaMug.prefab",
                Root + "/Prefabs/Ringhoffer240.prefab", Root + "/Prefabs/Ringhoffer2172.prefab",
                Root + "/Prefabs/Mazacka.prefab", Root + "/Prefabs/MazackaChristmas.prefab",
                Root + "/Models/QuotaMugIcon.png",
                Root + "/Models/Ringhoffer240Icon.png", Root + "/Models/Ringhoffer2172Icon.png",
                Root + "/Models/Ringhoffer240ChristmasIcon.png", Root + "/Materials/Ringhoffer240ChristmasAtlas.mat",
                Root + "/Models/Ringhoffer2172ChristmasIcon.png", Root + "/Materials/Ringhoffer2172ChristmasAtlas.mat",
                Root + "/Models/MazackaIcon.png", Root + "/Models/MazackaChristmasIcon.png", Root + "/Audio/Ringhoffer240Bell.wav",
                Root + "/Audio/Ringhoffer240Gong.wav",
                Root + "/Audio/MugSip1.wav", Root + "/Audio/MugSip2.wav", Root + "/Audio/MugEmpty.wav"
            }.Concat(FrameVariantCount.Keys.SelectMany(frame => new[] {
                Root + "/Prefabs/" + frame + ".prefab", Root + "/Prefabs/" + frame + "Placed.prefab",
                Root + "/Models/" + frame + "Icon.png"
            })).ToArray();
            var paths = itemAssets.Concat(variants).Concat(new[] { SteamMaterial }).ToArray();
            var report = new List<string> { ValidateSteam() };
            // Unity can silently omit a failed audio import even when StrictMode returns a bundle.
            foreach (var path in itemAssets.Where(asset => asset.EndsWith(".wav")))
            {
                var clip = AssetDatabase.LoadAssetAtPath<AudioClip>(path);
                if (clip == null || clip.samples <= 0)
                    throw new Exception($"Missing or empty audio clip: {path}. Check the audio import log.");
                report.Add($"{clip.name} samples={clip.samples} frequency={clip.frequency} channels={clip.channels}");
            }
            foreach (var path in itemAssets.Where(asset => asset.EndsWith(".prefab")))
            {
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                var meshes = prefab.GetComponentsInChildren<MeshFilter>();
                var renderers = prefab.GetComponentsInChildren<MeshRenderer>();
                var triangles = meshes.Sum(m => m.sharedMesh.triangles.Length / 3);
                // The plugin swings the trailer of the 2172 on the coupler, hides the decoration of the 240 and lowers the coffee.
                var parts = prefab.name == "Ringhoffer2172" ? new[] { prefab.name, prefab.name + "Trailer" }
                    : prefab.name == "Ringhoffer240" ? new[] { prefab.name, prefab.name + "Decoration" }
                    : prefab.name == "QuotaMug" ? new[] { prefab.name, prefab.name + "Coffee" } : null;
                if (triangles == 0 || renderers.Length != (parts?.Length ?? 1) ||
                    renderers.Any(r => r.sharedMaterials.Length != 1 || r.sharedMaterial != renderers[0].sharedMaterial))
                    throw new Exception(prefab.name + ": expected nonempty meshes with one shared material and one renderer per part.");
                if (parts != null && parts.Except(renderers.Select(r => r.name)).Any())
                    throw new Exception(prefab.name + ": expected the parts " + string.Join(", ", parts) + ".");
                if (prefab.name == "Ringhoffer2172")
                {
                    var pivot = prefab.GetComponentsInChildren<Transform>(true).SingleOrDefault(t => t.name == "TrailerPivot");
                    if (pivot == null) throw new Exception(prefab.name + ": expected the TrailerPivot anchor.");
                    if (renderers.Any(r => r.bounds.SqrDistance(pivot.position) > .02f * .02f))
                        throw new Exception(prefab.name + ": TrailerPivot must be within 2 cm of both cars.");
                }
                if (meshes.Any(m => m.sharedMesh.uv.Length != m.sharedMesh.vertexCount))
                    throw new Exception(prefab.name + ": missing texture UVs.");
                var texture = renderers[0].sharedMaterial.GetTexture("_BaseColorMap") as Texture2D;
                ValidateAtlas(prefab.name, texture);
                var bounds = CombinedBounds(renderers);
                if (prefab.name == "QuotaMug") ValidateMug(prefab, bounds);
                if (LitTramLength.TryGetValue(prefab.name, out var length))
                {
                    if (Mathf.Abs(bounds.size.x - length) > .005f)
                        throw new Exception($"{prefab.name} must be {length} m long in Unity; got {bounds.size.x:F4} m.");
                    var lights = prefab.GetComponentsInChildren<HDAdditionalLightData>();
                    if (lights.Length != 3 || lights.Count(l => l.type == HDLightType.Spot) != 1 ||
                        lights.Count(l => l.type == HDLightType.Point) != 2)
                        throw new Exception(prefab.name + ": expected a headlight and two point lights.");
                    ValidateEmission(renderers[0].sharedMaterial);
                }
                report.Add($"{prefab.name} triangles={triangles} renderers={renderers.Length} materials=1 texture={texture.width}x{texture.height} format={texture.format} mipmaps={texture.mipmapCount} bounds={bounds.size:F4}");
            }
            foreach (var path in itemAssets.Where(asset => asset.EndsWith(".mat")).Concat(variants))
            {
                var material = AssetDatabase.LoadAssetAtPath<Material>(path);
                var texture = material.GetTexture("_BaseColorMap") as Texture2D;
                ValidateAtlas(material.name, texture);
                if (!variants.Contains(path)) ValidateEmission(material);
                report.Add($"{material.name} texture={texture.width}x{texture.height} format={texture.format} mipmaps={texture.mipmapCount}");
            }
            Directory.CreateDirectory("Builds/MoreScrapItems");
            var result = BuildPipeline.BuildAssetBundles("Builds/MoreScrapItems",
                new[] { new AssetBundleBuild { assetBundleName = "morescrapassets", assetNames = paths } },
                BuildAssetBundleOptions.ChunkBasedCompression | BuildAssetBundleOptions.StrictMode |
                BuildAssetBundleOptions.ForceRebuildAssetBundle, BuildTarget.StandaloneWindows64);
            if (result == null) throw new Exception("Bundle build failed.");
            File.WriteAllLines("Builds/MoreScrapItems/asset-validation.txt", report);
            if (File.Exists("more-scrap-build-error.txt")) File.Delete("more-scrap-build-error.txt");
            Debug.Log("MORE_SCRAP_BUILD_COMPLETE\n" + string.Join("\n", report));
        }
        catch (Exception e)
        {
            File.WriteAllText("more-scrap-build-error.txt", e.ToString());
            Debug.LogException(e);
            if (Application.isBatchMode) throw;
        }
    }

    // Both looks use the everyday model's grab and scan boxes in game. A translated
    // mesh can have exactly the right dimensions while missing those boxes.
    static void ValidateMazackaColliders()
    {
        Bounds LocalBounds(string id)
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>($"{Root}/Prefabs/{id}.prefab");
            var box = prefab.GetComponent<BoxCollider>();
            return new Bounds(box.center, box.size);
        }

        var normal = LocalBounds("Mazacka");
        var christmas = LocalBounds("MazackaChristmas");
        const float tolerance = .002f;
        if (Vector3.Distance(normal.min, christmas.min) > tolerance ||
            Vector3.Distance(normal.max, christmas.max) > tolerance)
            throw new Exception($"Mazacka variants must share collider bounds within 2 mm. Normal: {normal}, Christmas: {christmas}.");
    }

    static void ValidateMug(GameObject prefab, Bounds bounds)
    {
        const float tolerance = .005f;
        if (Mathf.Abs(bounds.size.y - MugHeight) > tolerance ||
            Mathf.Abs(bounds.size.x - MugWidth) > tolerance || Mathf.Abs(bounds.size.z - MugDiameter) > tolerance)
            throw new Exception($"QuotaMug must measure ({MugWidth}, {MugHeight}, {MugDiameter}) m in Unity; got {bounds.size:F4}. Check the units of the FBX.");
        var parts = prefab.GetComponentsInChildren<Transform>(true);
        var missing = MugAnchors.Where(name => parts.Count(part => part.name == name) != 1).ToArray();
        if (missing.Length > 0) throw new Exception("QuotaMug: expected exactly one of each anchor: " + string.Join(", ", missing) + ".");
        Vector3 Anchor(string name) => parts.Single(part => part.name == name).position;
        // The drinking pose targets this point on the rim (MugMotion.Lip). CoffeeDisc
        // also needs its horizontal direction from the centre of the coffee surface.
        if (Vector3.Distance(Anchor("CoffeeFull"), new Vector3(0, .065f, 0)) > tolerance)
            throw new Exception("QuotaMug: CoffeeFull must be centred 65 mm above the mug origin.");
        if (Vector3.Distance(Anchor("SteamOrigin"), Anchor("CoffeeFull") + Vector3.up * .005f) > .001f)
            throw new Exception("QuotaMug: SteamOrigin must be 5 mm above CoffeeFull.");
        if (Vector3.Distance(Anchor("MouthPoint"), new Vector3(0, .093f, .090f)) > tolerance)
            throw new Exception("QuotaMug: MouthPoint must match the drinking position on the rim in MugMotion.");
        var depth = Anchor("CoffeeFull") - Anchor("CoffeeEmpty");
        if (Mathf.Abs(depth.y - .130f) > tolerance || new Vector2(depth.x, depth.z).magnitude > tolerance)
            throw new Exception($"QuotaMug: CoffeeFull must be .130 m straight above CoffeeEmpty; got {depth:F4}.");
        if (Vector3.Distance(parts.Single(part => part.name == "QuotaMugCoffee").position, Anchor("CoffeeFull")) > tolerance)
            throw new Exception("QuotaMug: the coffee must be modelled at CoffeeFull, with its origin in the centre.");
        bounds.Expand(.02f);
        var outside = MugAnchors.Where(name => !bounds.Contains(Anchor(name))).ToArray();
        if (outside.Length > 0) throw new Exception("QuotaMug: anchors outside the mug: " + string.Join(", ", outside) + ".");
    }

    // Four wisps in one texture, drawn by quads that the plugin makes. The plugin fades them through _BaseColor.
    static void MakeSteamMaterial()
    {
        var importer = (TextureImporter)AssetImporter.GetAtPath(SteamTexture);
        if (importer == null) throw new Exception("Missing steam texture: " + SteamTexture);
        importer.textureType = TextureImporterType.Default;
        importer.sRGBTexture = true;
        importer.alphaSource = TextureImporterAlphaSource.FromInput;
        importer.alphaIsTransparency = true;
        importer.mipmapEnabled = true;
        importer.isReadable = false;
        importer.maxTextureSize = 512;
        importer.wrapMode = TextureWrapMode.Clamp;
        importer.filterMode = FilterMode.Bilinear;
        importer.textureCompression = TextureImporterCompression.CompressedHQ;
        var standalone = importer.GetPlatformTextureSettings("Standalone");
        standalone.overridden = true;
        standalone.maxTextureSize = 512;
        standalone.format = TextureImporterFormat.BC7;
        importer.SetPlatformTextureSettings(standalone);
        importer.SaveAndReimport();

        var material = CreateMaterial("MugSteam", "MugSteam", AssetDatabase.LoadAssetAtPath<Texture2D>(SteamTexture));
        material.SetFloat("_Metallic", 0);
        material.SetFloat("_Smoothness", .05f);
        material.SetFloat("_SurfaceType", 1);
        material.SetFloat("_BlendMode", 0);                 // alpha
        // Otherwise the highlight would show the whole quad, also where the wisp is transparent.
        material.SetFloat("_EnableBlendModePreserveSpecularLighting", 0);
        material.SetFloat("_SpecularOcclusionMode", 0);
        material.SetFloat("_AlphaCutoffEnable", 0);
        material.SetFloat("_TransparentZWrite", 0);
        material.SetFloat("_ZWrite", 0);
        material.SetFloat("_TransparentDepthPrepassEnable", 0);
        material.SetFloat("_TransparentDepthPostpassEnable", 0);
        material.SetFloat("_TransparentBackfaceEnable", 0);
        material.SetFloat("_ReceivesSSRTransparent", 0);
        material.SetFloat("_DoubleSidedEnable", 1);
        material.SetFloat("_DoubleSidedNormalMode", 2);     // keep the upward normals on both sides
        material.SetFloat("_CullMode", 0);
        material.SetFloat("_CullModeForward", 0);
        // Steam should disappear with the mug when the ship lights go out.
        material.SetFloat("_UseEmissiveIntensity", 0);
        material.SetColor("_EmissiveColor", Color.black);
        material.renderQueue = 3000;
        UnityEditor.Rendering.HighDefinition.HDShaderUtils.ResetMaterialKeywords(material);
        material.SetShaderPassEnabled("ShadowCaster", false);
        EditorUtility.SetDirty(material);
    }

    static string ValidateSteam()
    {
        var material = AssetDatabase.LoadAssetAtPath<Material>(SteamMaterial);
        var texture = material == null ? null : material.GetTexture("_BaseColorMap") as Texture2D;
        if (texture == null || texture.width != 512 || texture.height != 512 || texture.mipmapCount <= 1)
            throw new Exception("MugSteam: expected a 512x512 texture with mipmaps.");
        if (!GraphicsFormatUtility.HasAlphaChannel(texture.graphicsFormat))
            throw new Exception("MugSteam: the texture lost its alpha channel.");
        if (material.GetColor("_EmissiveColor").maxColorComponent > 0)
            throw new Exception("MugSteam: steam must not glow in the dark.");
        if (!material.IsKeywordEnabled("_SURFACE_TYPE_TRANSPARENT") || !material.IsKeywordEnabled("_DOUBLESIDED_ON") ||
            material.GetFloat("_ZWrite") != 0 || material.renderQueue < 2501)
            throw new Exception("MugSteam: expected a transparent, double-sided material without depth write.");
        return $"{material.name} texture={texture.width}x{texture.height} format={texture.format} mipmaps={texture.mipmapCount} queue={material.renderQueue}";
    }

    // expectedLength > 0 derives the import scale from the model's real length instead of a fixed factor.
    static void MakeModel(string id, float scale, string textureId = null, float expectedLength = 0)
    {
        textureId = textureId ?? id;
        var modelPath = Root + "/Models/" + id + ".fbx";
        var modelImporter = (ModelImporter)AssetImporter.GetAtPath(modelPath);
        modelImporter.importAnimation = false;
        modelImporter.importCameras = false;
        modelImporter.importLights = false;
        modelImporter.importBlendShapes = false;
        modelImporter.globalScale = 1f;
        modelImporter.isReadable = false;
        // Keep the mug's empty anchors whatever the importer decides about its hierarchy.
        if (id == "QuotaMug") modelImporter.preserveHierarchy = true;
        modelImporter.SaveAndReimport();
        if (expectedLength > 0)
        {
            var factor = expectedLength / MeasureLength(modelPath);
            if (Mathf.Abs(factor - 1) > .001f)
            {
                modelImporter.globalScale = factor;
                modelImporter.SaveAndReimport();
            }
        }
        var texturePath = Root + "/Textures/" + textureId + "BaseColor.png";
        ConfigureAtlas(texturePath);
        // Finish texture reimports before instantiating the FBX. Reimporting its
        // emissive atlas can otherwise invalidate the instance during a rebuild.
        var material = CreateMaterial(textureId + "Atlas", textureId, AssetDatabase.LoadAssetAtPath<Texture2D>(texturePath));
        AddEmission(material, textureId);

        var root = new GameObject(id);
        try
        {
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(modelPath);
            if (model == null) throw new Exception("Missing model: " + modelPath);
            var visual = (GameObject)PrefabUtility.InstantiatePrefab(model);
            // The main mesh keeps the item ID, so the FBX root around it needs another name.
            if (LitTramLength.ContainsKey(id)) visual.name = "TramSet";
            if (id == "QuotaMug") visual.name = "MugSet";
            visual.transform.SetParent(root.transform, false);
            visual.transform.localScale = Vector3.one * scale;
            var renderers = visual.GetComponentsInChildren<MeshRenderer>();
            foreach (var renderer in renderers) renderer.sharedMaterials = new[] { material };
            if (renderers.Length == 0) throw new Exception(id + ": model has no renderer.");
            var bounds = CombinedBounds(renderers);
            var collider = root.AddComponent<BoxCollider>();
            collider.center = bounds.center;
            collider.size = bounds.size;
            if (LitTramLength.ContainsKey(id)) AddTramLights(root, visual, bounds);
            PrefabUtility.SaveAsPrefabAsset(root, Root + "/Prefabs/" + id + ".prefab");
        }
        finally { UnityEngine.Object.DestroyImmediate(root); }
        if (id == textureId) ConfigureIcon(id);
    }

    // The Christmas look of a tram that keeps its model: a second atlas with its own glow and icon.
    static void MakeChristmasMaterial(string id)
    {
        id += "Christmas";
        var texturePath = Root + "/Textures/" + id + "BaseColor.png";
        ConfigureAtlas(texturePath);
        var material = CreateMaterial(id + "Atlas", id, AssetDatabase.LoadAssetAtPath<Texture2D>(texturePath));
        AddEmission(material, id);
        ConfigureIcon(id);
    }

    // Takes the name of an item or of any asset that starts with it, such as MoonFramePlaced.
    static bool IsFrame(string name) => FrameVariantCount.Keys.Any(frame => name.StartsWith(frame, StringComparison.Ordinal));

    static int AtlasSize(string name) => IsFrame(name) || name.StartsWith("QuotaMug", StringComparison.Ordinal) ? 1024 : 512;

    static void ValidateAtlas(string name, Texture2D texture)
    {
        var size = AtlasSize(name);
        if (texture == null || texture.width != size || texture.height != size || texture.mipmapCount <= 1)
            throw new Exception($"{name}: expected a {size}x{size} atlas with mipmaps, got " +
                (texture == null ? "none." : $"{texture.width}x{texture.height} with {texture.mipmapCount} mip levels."));
    }

    static void ValidateEmission(Material material)
    {
        var emission = material.GetTexture("_EmissiveColorMap") as Texture2D;
        var size = AtlasSize(material.name);
        if (emission == null || emission.width != size || emission.height != size ||
            emission.mipmapCount <= 1 || !material.IsKeywordEnabled("_EMISSIVE_COLOR_MAP"))
            throw new Exception(material.name + $": expected an active {size}x{size} emissive atlas with mipmaps.");
    }

    static void ConfigureIcon(string id)
    {
        var iconImporter = (TextureImporter)AssetImporter.GetAtPath(Root + "/Models/" + id + "Icon.png");
        if (iconImporter == null) throw new Exception("Missing icon: " + id);
        iconImporter.textureType = TextureImporterType.Sprite;
        iconImporter.spriteImportMode = SpriteImportMode.Single;
        iconImporter.alphaIsTransparency = true;
        iconImporter.mipmapEnabled = false;
        iconImporter.SaveAndReimport();
    }

    static Bounds CombinedBounds(MeshRenderer[] renderers)
    {
        var bounds = renderers[0].bounds;
        foreach (var renderer in renderers.Skip(1)) bounds.Encapsulate(renderer.bounds);
        return bounds;
    }

    static float MeasureLength(string modelPath)
    {
        var probe = UnityEngine.Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(modelPath));
        try
        {
            probe.transform.localScale = Vector3.one;
            return CombinedBounds(probe.GetComponentsInChildren<MeshRenderer>()).size.x;
        }
        finally { UnityEngine.Object.DestroyImmediate(probe); }
    }

    // An optional Textures/<id>Emissive.png makes windows, lamps and the headlight lens glow.
    static void AddEmission(Material material, string textureId)
    {
        var path = Root + "/Textures/" + textureId + "Emissive.png";
        if (!File.Exists(path))
        {
            // Materials are reused between builds, so clear the glow left by an atlas that was removed.
            material.SetTexture("_EmissiveColorMap", null);
            material.SetFloat("_UseEmissiveIntensity", 0);
            material.SetColor("_EmissiveColorLDR", Color.black);
            material.SetColor("_EmissiveColor", Color.black);
            UnityEditor.Rendering.HighDefinition.HDShaderUtils.ResetMaterialKeywords(material);
            return;
        }
        ConfigureAtlas(path);
        const float intensity = 4f;
        material.SetTexture("_EmissiveColorMap", AssetDatabase.LoadAssetAtPath<Texture2D>(path));
        material.SetFloat("_UseEmissiveIntensity", 1);
        material.SetFloat("_EmissiveIntensity", intensity);
        material.SetColor("_EmissiveColorLDR", Color.white);
        material.SetColor("_EmissiveColor", Color.white * intensity);
        // Partly ignore exposure so the saloon still reads as lit in dark interiors.
        material.SetFloat("_EmissiveExposureWeight", .6f);
        UnityEditor.Rendering.HighDefinition.HDShaderUtils.ResetMaterialKeywords(material);
        EditorUtility.SetDirty(material);
    }

    // The FBX carries empties named Light*; positions and direction come from them, so no axis is assumed here.
    static void AddTramLights(GameObject root, GameObject visual, Bounds bounds)
    {
        bounds.Expand(.02f);
        Vector3 Anchor(string name)
        {
            var anchor = visual.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == name);
            if (anchor == null) throw new Exception(root.name + ": missing light anchor " + name);
            return anchor.position;
        }
        var lamp = Anchor("LightHeadlight");
        var direction = Anchor("LightHeadlightTarget") - lamp;
        var headlight = AddLight(root, "Headlight", LightType.Spot, lamp, bounds, new Color(1f, .90f, .72f), 35f, 9f);
        headlight.transform.rotation = Quaternion.LookRotation(direction, Vector3.up);
        headlight.SetSpotAngle(70f, 25f);
        if (root.name.StartsWith("Mazacka"))
        {
            AddLight(root, "SaloonLight", LightType.Point, Anchor("LightSaloon"), bounds, new Color(1f, .76f, .46f), 8f, 1.6f);
            var christmas = root.name == "MazackaChristmas";
            AddLight(root, "CargoLight", LightType.Point, Anchor("LightCargo"), bounds,
                christmas ? new Color(1f, .68f, .28f) : new Color(1f, .86f, .66f), christmas ? 16f : 6f, christmas ? 2.4f : 1.4f);
            return;
        }
        if (root.name == "Ringhoffer240")
        {
            AddLight(root, "SaloonLight", LightType.Point, Anchor("LightSaloon"), bounds, new Color(1f, .76f, .46f), 10f, 1.8f);
            AddLight(root, "PlatformLight", LightType.Point, Anchor("LightPlatform"), bounds, new Color(1f, .80f, .52f), 5f, 1.2f);
            return;
        }
        AddLight(root, "MotorSaloonLight", LightType.Point, Anchor("LightMotorSaloon"), bounds, new Color(1f, .76f, .46f), 8f, 1.6f);
        AddLight(root, "TrailerSaloonLight", LightType.Point, Anchor("LightTrailerSaloon"), bounds, new Color(1f, .76f, .46f), 8f, 1.6f);
    }

    static HDAdditionalLightData AddLight(GameObject root, string name, LightType type, Vector3 position, Bounds bounds,
        Color color, float lumens, float range)
    {
        if (!bounds.Contains(position)) throw new Exception($"{root.name}: {name} at {position} lies outside the model.");
        var holder = new GameObject(name);
        holder.transform.SetParent(root.transform, false);
        holder.transform.position = position;
        holder.AddComponent<Light>().type = type;
        var data = holder.AddComponent<HDAdditionalLightData>();
        HDAdditionalLightData.InitDefaultHDAdditionalLightData(data);
        data.EnableColorTemperature(false);
        data.SetColor(color);
        data.SetIntensity(lumens, LightUnit.Lumen);
        data.SetRange(range);
        // Shadowless and out of the fog: several carried trams must stay cheap to render.
        data.EnableShadows(false);
        data.affectsVolumetric = false;
        return data;
    }

    static string[] VariantTextures(string modelId)
    {
        var found = Directory.GetFiles(Root + "/Textures", modelId + "Variant*BaseColor.png")
            .Select(path => path.Replace('\\', '/')).OrderBy(path => path, StringComparer.Ordinal).ToArray();
        if (found.Length == 0) throw new Exception($"Missing texture variants for {modelId}.");
        // The mug generator accepts any set of Label<n>.png files.
        if (!FrameVariantCount.TryGetValue(modelId, out var count)) return found;
        var expected = Enumerable.Range(1, count).Select(n => $"{Root}/Textures/{modelId}Variant{n}BaseColor.png").ToArray();
        var missing = expected.Except(found).ToArray();
        if (missing.Length > 0) throw new Exception($"{modelId}: missing texture variants: {string.Join(", ", missing)}.");
        var extra = found.Except(expected).ToArray();
        if (extra.Length > 0)
            throw new Exception($"{modelId}: unexpected texture variants: {string.Join(", ", extra)}. Update FrameVariantCount to use them.");
        return expected;
    }

    // Each Textures/<modelId>Variant<n>BaseColor.png becomes a material the plugin can swap in at spawn.
    static string[] MakeMaterialVariants(string modelId)
    {
        var paths = new List<string>();
        foreach (var texturePath in VariantTextures(modelId))
        {
            var name = Path.GetFileNameWithoutExtension(texturePath).Replace("BaseColor", "");
            // The frame generator also packs picture 1 as the prefab's default atlas.
            // Reuse it only while both PNGs match, so an edited variant still takes effect.
            var basePath = $"{Root}/Textures/{modelId}BaseColor.png";
            bool useBase = FrameVariantCount.ContainsKey(modelId) && name == modelId + "Variant1"
                && File.ReadAllBytes(basePath).SequenceEqual(File.ReadAllBytes(texturePath));
            if (!useBase) ConfigureAtlas(texturePath);
            var texture = AssetDatabase.LoadAssetAtPath<Texture2D>(useBase ? basePath : texturePath);
            CreateMaterial(name, modelId, texture);
            paths.Add(Root + "/Materials/" + name + ".mat");
        }
        return paths.ToArray();
    }

    static void ConfigureAtlas(string texturePath)
    {
        var textureImporter = (TextureImporter)AssetImporter.GetAtPath(texturePath);
        if (textureImporter == null) throw new Exception("Missing atlas: " + texturePath);
        var size = AtlasSize(Path.GetFileName(texturePath));
        textureImporter.textureType = TextureImporterType.Default;
        textureImporter.sRGBTexture = true;
        textureImporter.alphaSource = TextureImporterAlphaSource.None;
        textureImporter.mipmapEnabled = true;
        textureImporter.isReadable = false;
        textureImporter.maxTextureSize = size;
        textureImporter.wrapMode = TextureWrapMode.Clamp;
        textureImporter.filterMode = FilterMode.Bilinear;
        textureImporter.anisoLevel = 1;
        textureImporter.textureCompression = TextureImporterCompression.CompressedHQ;
        var standalone = textureImporter.GetPlatformTextureSettings("Standalone");
        standalone.overridden = true;
        standalone.maxTextureSize = size;
        standalone.format = TextureImporterFormat.BC7;
        textureImporter.SetPlatformTextureSettings(standalone);
        textureImporter.SaveAndReimport();
    }

    static Material CreateMaterial(string name, string modelId, Texture2D texture)
    {
        var path = Root + "/Materials/" + name + ".mat";
        var shader = Shader.Find("HDRP/Lit");
        if (shader == null) throw new Exception("HDRP/Lit not available.");
        var material = AssetDatabase.LoadAssetAtPath<Material>(path);
        if (material == null)
        {
            material = new Material(shader) { name = name };
            AssetDatabase.CreateAsset(material, path);
        }
        material.SetColor("_BaseColor", Color.white);
        material.SetTexture("_BaseColorMap", texture);
        var tram = modelId.StartsWith("Ringhoffer") || modelId.StartsWith("Mazacka");
        material.SetFloat("_Metallic", modelId == "QuotaMug" ? .12f : tram ? .08f : 0);
        material.SetFloat("_Smoothness", modelId == "QuotaMug" ? .65f : tram ? .4f : IsFrame(modelId) ? .38f : .3f);
        material.SetFloat("_DoubleSidedEnable", 0);
        material.SetFloat("_CullMode", 2);
        material.SetFloat("_CullModeForward", 2);
        UnityEditor.Rendering.HighDefinition.HDShaderUtils.ResetMaterialKeywords(material);
        EditorUtility.SetDirty(material);
        return material;
    }
}
