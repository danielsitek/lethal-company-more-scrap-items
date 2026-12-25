using UnityEngine;

namespace Dan.MoreScrapItems;

// Moves the coffee between the anchors of the model and keeps its surface level while the mug tilts.
// The anchors give the axis, so nothing here depends on how the FBX import turned the parts.
public sealed class CoffeeDisc : MonoBehaviour
{
    private const float Push = .35f;                // rad/s of surface lean per m/s of change in the mug's speed
    private const float TeleportSpeed = 40f;        // metres per second
    [SerializeField] private Transform coffee = null!;
    [SerializeField] private Transform pivot = null!;
    [SerializeField] private Vector3 axis;          // these are in the axes of the item
    [SerializeField] private Vector3 full;
    [SerializeField] private Vector3 mouth;
    [SerializeField] private float fullLevel;
    [SerializeField] private float emptyLevel;
    [SerializeField] private Quaternion coffeeRest;
    private Vector3 position, velocity;
    private float leanX, speedX, leanZ, speedZ;
    private bool moving;

    public bool Visible => coffee.gameObject.activeSelf;
    // How far the surface is below the full level.
    public Vector3 Sunk { get; private set; }

    public void Configure(Transform disc, Transform fullAnchor, Transform emptyAnchor, Transform mouthPoint)
    {
        var item = transform;
        coffee = disc;
        full = item.InverseTransformPoint(fullAnchor.position);
        var empty = item.InverseTransformPoint(emptyAnchor.position);
        axis = (full - empty).normalized;
        fullLevel = Vector3.Dot(full, axis);
        emptyLevel = Vector3.Dot(empty, axis);
        mouth = Vector3.ProjectOnPlane(item.InverseTransformPoint(mouthPoint.position) - full, axis).normalized;
        coffeeRest = Quaternion.Inverse(item.rotation) * disc.rotation;
        // The disc is stretched along the tilt, which takes a parent of its own.
        pivot = new GameObject("CoffeeSurface").transform;
        pivot.SetParent(item, false);
        pivot.position = disc.position;
        disc.SetParent(pivot, true);
    }

    // fill: 0-1. pour: 0-1 while the player drinks.
    public void Refresh(float fill, float pour, float time)
    {
        bool visible = fill > 0;
        if (coffee.gameObject.activeSelf != visible) coffee.gameObject.SetActive(visible);
        if (!visible)
        {
            moving = false;
            return;
        }
        Slosh(time);

        var up = Quaternion.Inverse(transform.rotation) * new Vector3(leanX, 1, leanZ).normalized;
        float along = Vector3.Dot(up, axis);
        // The surface rises, seen from the mug, on the side the mug leans to.
        var side = axis * along - up;
        float sine = side.magnitude;
        var uphill = sine > 1e-4f ? side / sine : mouth;
        float wanted = along > .01f ? sine / along : 100;
        var (height, slope) = MugCoffee.Surface(Mathf.Lerp(emptyLevel, fullLevel, fill), fill, wanted,
            pour * Mathf.Clamp01(Vector3.Dot(uphill, mouth)));

        float stretch = Mathf.Sqrt(1 + slope * slope);
        var normal = (axis - uphill * slope) / stretch;
        var across = Vector3.Cross(uphill, axis);
        Sunk = axis * (height - fullLevel);
        // Tilting moves the raised edge downhill, away from the wall; move the disc back by as much.
        pivot.localPosition = full + Sunk + uphill * (MugCoffee.Edge * slope / stretch);
        pivot.localRotation = Quaternion.LookRotation(across, normal);
        pivot.localScale = new Vector3(stretch * (1 + MugCoffee.Widening(height, slope) / MugCoffee.Radius), 1, 1);
        // Turn the disc back under the pivot, or its texture would spin with the direction of the tilt.
        coffee.localRotation = Quaternion.Inverse(Quaternion.LookRotation(across, axis)) * coffeeRest;
    }

    private void Slosh(float time)
    {
        if (time <= 0) return;
        var travel = transform.position - position;
        position = transform.position;
        var now = travel / time;
        if (!moving || travel.magnitude > Mathf.Max(.5f, TeleportSpeed * time))
        {
            if (!moving) leanX = leanZ = speedX = speedZ = 0;
            moving = true;
            velocity = Vector3.zero;
            return;
        }
        // The coffee stays behind, so it climbs the far wall and its normal leans into the push.
        var push = (now - velocity) * Push;
        velocity = now;
        MugCoffee.Slosh(ref leanX, ref speedX, push.x, time);
        MugCoffee.Slosh(ref leanZ, ref speedZ, push.z, time);
    }
}
