using UnityEngine;

namespace Dan.MoreScrapItems;

// A few soft quads rising from the coffee. They live in world space, so they trail behind a moving mug.
public sealed class CoffeeSteam : MonoBehaviour
{
    private const int Puffs = 4;
    private const float Period = 3.2f;              // seconds from the coffee until gone
    private const float Rise = .16f, Sway = .012f;
    private const float StartWidth = .06f, EndWidth = .12f, Aspect = 1.35f;
    private const float Opacity = .22f;
    private const float MaxDistance = 15f, MaxTrail = .1f;
    private static readonly int BaseColor = Shader.PropertyToID("_BaseColor");

    [SerializeField] private Transform[] puffs = null!;
    [SerializeField] private MeshRenderer[] renderers = null!;
    [SerializeField] private Vector3 origin;        // in the axes of the item
    private readonly Vector3[] roots = new Vector3[Puffs];
    private readonly float[] ages = new float[Puffs];
    private MaterialPropertyBlock? block;
    private bool showing;

    public bool Visible => showing;

    public void Configure(Transform steamOrigin, Material material)
    {
        origin = transform.InverseTransformPoint(steamOrigin.position);
        var holder = new GameObject("Steam").transform;
        holder.SetParent(transform, false);
        puffs = new Transform[Puffs];
        renderers = new MeshRenderer[Puffs];
        for (int i = 0; i < Puffs; i++)
        {
            var puff = new GameObject("Steam" + i) { layer = gameObject.layer };
            puff.transform.SetParent(holder, false);
            puff.AddComponent<MeshFilter>().sharedMesh = MakeQuad(i);
            var renderer = puff.AddComponent<MeshRenderer>();
            renderer.sharedMaterial = material;
            renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            renderer.receiveShadows = false;
            renderer.enabled = false;
            puffs[i] = puff.transform;
            renderers[i] = renderer;
        }
    }

    // One cell of the 2x2 texture. The normals point up, so that the light does not change as the quad turns.
    private static Mesh MakeQuad(int cell)
    {
        float u = cell % 2 * .5f, v = cell / 2 * .5f;
        var mesh = new Mesh
        {
            name = "MugSteam" + cell,
            vertices = new Vector3[] { new(-.5f, -.5f), new(.5f, -.5f), new(-.5f, .5f), new(.5f, .5f) },
            uv = new Vector2[] { new(u, v), new(u + .5f, v), new(u, v + .5f), new(u + .5f, v + .5f) },
            normals = new[] { Vector3.up, Vector3.up, Vector3.up, Vector3.up },
            tangents = new Vector4[] { new(1, 0, 0, -1), new(1, 0, 0, -1), new(1, 0, 0, -1), new(1, 0, 0, -1) },
            triangles = new[] { 0, 2, 1, 1, 2, 3 }
        };
        mesh.RecalculateBounds();
        return mesh;
    }

    // Call after the mug and the coffee have moved. strength: 0-1; sunk: the surface below the full level.
    public void Refresh(float strength, Vector3 sunk, float time)
    {
        var round = StartOfRound.Instance;
        var view = round == null ? null : round.activeCamera;
        var source = transform.TransformPoint(origin + sunk);
        if (strength <= 0 || view == null || (view.transform.position - source).sqrMagnitude > MaxDistance * MaxDistance)
        {
            Hide();
            return;
        }
        var eye = view.transform.position;
        block ??= new MaterialPropertyBlock();
        for (int i = 0; i < Puffs; i++)
        {
            float age = showing ? ages[i] + time / Period : (float)i / Puffs;
            if (!showing || age >= 1) roots[i] = source;
            ages[i] = age -= Mathf.Floor(age);

            // The mug drags fresh steam along; older steam is left behind, though never far.
            roots[i] = Vector3.Lerp(source, roots[i], Mathf.Exp(-time * Mathf.Lerp(14, 2, age)));
            roots[i] = source + Vector3.ClampMagnitude(roots[i] - source, MaxTrail);
            float phase = i * 2.4f + Time.time * 1.1f;
            float height = Rise * age * (1.25f - .25f * age);
            var sway = new Vector3(Mathf.Sin(phase + age * 4), 0, Mathf.Cos(phase * .8f + age * 3)) * (Sway * (.3f + age));
            float width = Mathf.Lerp(StartWidth, EndWidth, age);
            var place = roots[i] + sway + Vector3.up * height;

            var away = place - eye;
            float distance = away.magnitude;
            away.y = 0;
            if (away.sqrMagnitude < 1e-6f) away = view.transform.up;
            var puff = puffs[i];
            puff.SetPositionAndRotation(place, Quaternion.LookRotation(away, Vector3.up));
            puff.localScale = new Vector3(width, width * Aspect, 1);

            // Do not fill the view when the mug is at the mouth.
            float alpha = Opacity * strength * Mathf.SmoothStep(0, 1, age / .25f) * Mathf.SmoothStep(0, 1, (1 - age) / .55f)
                * Mathf.SmoothStep(0, 1, (distance - .1f) / .15f);
            var renderer = renderers[i];
            if (renderer == null) continue;         // the game destroys them with a used-up item
            block.SetColor(BaseColor, new Color(1, 1, 1, alpha));
            renderer.SetPropertyBlock(block);
            if (!renderer.enabled) renderer.enabled = true;
        }
        showing = true;
    }

    public void Hide()
    {
        showing = false;
        // Checked every time: the game switches on all renderers of an item that is equipped or dropped.
        foreach (var renderer in renderers)
            if (renderer != null && renderer.enabled) renderer.enabled = false;
    }

    private void OnDisable() => Hide();
}
