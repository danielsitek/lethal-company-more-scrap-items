using UnityEngine;

namespace Dan.MoreScrapItems;

internal static class FloorPlacement
{
    // Same solid layers as GrabbableObject.FallToGround in v81.
    private const int FloorMask = 268437760;

    public static bool Fits(Bounds bounds, Vector3 position, Quaternion rotation)
    {
        // Keep the bottom just clear of the supporting collider.
        return !Physics.CheckBox(position + rotation * bounds.center, bounds.extents - Vector3.one * .002f,
            rotation, FloorMask, QueryTriggerInteraction.Ignore);
    }

    // Use a grid large enough for two coupled cars, even if the host turns before the test starts.
    public static bool TryShipSlot(Transform player, Item item, Quaternion rotation, ref int slot, out Vector3 position)
    {
        var box = item.spawnPrefab.GetComponent<BoxCollider>();
        var bounds = new Bounds(box.center, box.size);
        while (slot < 35)
        {
            int row = slot / 7, column = slot++ % 7;
            int side = (column + 1) / 2 * (column % 2 == 0 ? 1 : -1);
            var point = player.position + player.forward * (.65f + row * .36f) + player.right * (side * 1.16f);
            if (!Physics.Raycast(point + Vector3.up * .5f, Vector3.down, out var hit, 2, FloorMask, QueryTriggerInteraction.Ignore)
                || hit.normal.y < .98f || !StartOfRound.Instance.shipInnerRoomBounds.bounds.Contains(hit.point + Vector3.up * .2f))
                continue;
            position = hit.point + Vector3.up * item.verticalOffset;
            if (Fits(bounds, position, rotation)) return true;
        }
        position = default;
        return false;
    }
}
