using UnityEngine;

namespace Dan.MoreScrapItems;

internal static class FloorPlacement
{
    // Same solid layers as GrabbableObject.FallToGround in v81.
    private const int FloorMask = 268437760;
    private const int DropMask = FloorMask | 1; // GetItemFloorPosition also checks Default.
    private static bool spawningScrap;

    public static void SpawnScrap(On.RoundManager.orig_SpawnScrapInLevel original, RoundManager level)
    {
        spawningScrap = true;
        try { original(level); }
        finally { spawningScrap = false; }
    }

    // The host can adjust a new moon item before Netcode sends its spawn transform.
    // Leave saves, gift boxes, player drops and fixed parent anchors alone.
    public static void CheckSpawn(GrippedProp prop)
    {
        if (!spawningScrap || !prop.IsServer) return;
        var model = prop.transform;
        var start = model.position;
        if (!Physics.Raycast(start, Vector3.down, out var floor, 80, FloorMask, QueryTriggerInteraction.Ignore)) return;
        var box = prop.GetComponent<BoxCollider>();
        var bounds = new Bounds(box.center, box.size);
        var lift = Vector3.up * prop.itemProperties.verticalOffset;
        if (Fits(bounds, floor.point + lift, model.rotation)
            || SlopeLift(bounds, floor.point + lift, model.rotation) > 0) return;
        foreach (var spawn in Object.FindObjectsByType<RandomScrapSpawn>(FindObjectsSortMode.None))
            if (spawn.spawnWithParent != null && spawn.spawnWithParent.position == start) return;

        // Try turning in place, then nearby points on the same level. Never cross a wall
        // or consume a random draw from the level generator.
        var turned = model.rotation * Quaternion.Euler(0, 90, 0);
        if (Fits(bounds, floor.point + lift, turned))
        {
            model.rotation = turned;
            return;
        }
        var origin = floor.point + Vector3.up * .1f;
        for (int step = 1; step <= 6; step++)
        for (int angle = 0; angle < 360; angle += 45)
        {
            var point = origin + Quaternion.Euler(0, angle, 0) * Vector3.forward * (step * .1f);
            if (Physics.Linecast(origin, point, FloorMask, QueryTriggerInteraction.Ignore)
                || !Physics.Raycast(point, Vector3.down, out var hit, .2f, FloorMask, QueryTriggerInteraction.Ignore)) continue;
            var rotation = model.rotation;
            if (!Fits(bounds, hit.point + lift, rotation))
            {
                if (!Fits(bounds, hit.point + lift, turned)) continue;
                rotation = turned;
            }
            model.SetPositionAndRotation(hit.point + lift + Vector3.up * .02f, rotation);
            return;
        }
    }

    private static bool Fits(Bounds bounds, Vector3 position, Quaternion rotation, int mask = FloorMask)
    {
        // Keep the bottom just clear of the supporting collider.
        return !Physics.CheckBox(position + rotation * bounds.center, bounds.extents - Vector3.one * .002f,
            rotation, mask, QueryTriggerInteraction.Ignore);
    }

    // v81 raycasts under the pivot. On a shallow ramp the uphill end can sit below
    // the surface even when the centre is exactly on it. Sweep the whole footprint.
    private static float SlopeLift(Bounds bounds, Vector3 position, Quaternion rotation, int mask = FloorMask)
    {
        const float maxLift = .04f;
        var top = position + Vector3.up * maxLift;
        if (!Fits(bounds, top, rotation, mask)) return 0;
        if (!Physics.BoxCast(top + rotation * bounds.center, bounds.extents, Vector3.down, out var hit,
                rotation, maxLift, mask, QueryTriggerInteraction.Ignore) || hit.normal.y < .95f) return 0;
        float lift = maxLift - hit.distance;
        return Fits(bounds, position + Vector3.up * lift, rotation, mask) ? lift : 0;
    }

    public static Vector3 SpawnTarget(GrippedProp prop, Vector3 target)
    {
        var parent = prop.transform.parent;
        var position = parent == null ? target : parent.TransformPoint(target);
        // Tram pivots sit at wheel height. On reload a ray starting exactly at the
        // saved position can miss the deck. Older saves can start 4 cm below it.
        var start = prop.transform.position;
        float margin = prop.isInShipRoom ? .06f : .02f;
        if (prop is LitTramProp && (position.y < start.y - .02f || prop.isInShipRoom && position == start)
            && Physics.Raycast(start + Vector3.up * margin, Vector3.down, out var deck, margin + .02f,
                FloorMask, QueryTriggerInteraction.Ignore) && deck.normal.y > .95f)
        {
            position = deck.point + Vector3.up * prop.itemProperties.verticalOffset;
            target = parent == null ? position : parent.InverseTransformPoint(position);
        }
        if (prop.isInShipRoom) return target;
        var box = prop.GetComponent<BoxCollider>();
        var bounds = new Bounds(box.center, box.size);
        var rotation = prop.transform.rotation;
        if (Fits(bounds, position, rotation)) return target;
        position += Vector3.up * SlopeLift(bounds, position, rotation);
        return parent == null ? position : parent.InverseTransformPoint(position);
    }

    // The game sends the resulting point and the player's yaw to the other clients.
    public static Vector3 CenterDrop(GrippedProp prop, Transform player, Vector3 target)
    {
        var item = prop.itemProperties;
        var box = item.spawnPrefab.GetComponent<BoxCollider>(); // includes the open stand
        var bounds = new Bounds(box.center, box.size);
        int yaw = (int)player.localEulerAngles.y;
        var rotation = Quaternion.Euler(0, yaw + 90 + item.floorYOffset, 0);
        // Keep the mug's original drop point unless its body would intersect scenery.
        if (prop is CoffeeMugProp && Fits(bounds, target, rotation, DropMask)) return target;
        var heading = Quaternion.Euler(0, yaw, 0);
        var forward = heading * Vector3.forward;
        float distance = Vector3.Dot(target - player.position, forward);
        if (distance < .2f || distance > 1.71f) return target;

        // Stay on the same surface and on the player's side of any wall.
        var origin = player.position;
        origin.y = target.y - item.verticalOffset + .1f;
        // Prefer directly ahead. A broadside tram beside a wall may need a sideways step.
        for (float ahead = distance; ahead >= .2f; ahead -= .1f)
            if (TryDrop(origin + forward * ahead, out var centered)) return centered;
        var right = heading * Vector3.right;
        for (int step = 1; step <= 5; step++)
        {
            var side = right * (step * .1f);
            var center = origin + forward * distance;
            if (TryDrop(center - side, out var shifted) || TryDrop(center + side, out shifted)) return shifted;
        }
        return target;

        bool TryDrop(Vector3 point, out Vector3 position)
        {
            position = default;
            if (Physics.Linecast(origin, point, DropMask, QueryTriggerInteraction.Ignore)
                || !Physics.Raycast(point, Vector3.down, out var hit, .2f, DropMask, QueryTriggerInteraction.Ignore)) return false;
            position = hit.point + Vector3.up * item.verticalOffset;
            if (Fits(bounds, position, rotation, DropMask)) return true;
            // A raised seam on a level deck should move the item back, not lift it into the air.
            if (hit.normal.y > .99999f) return false;
            float lift = SlopeLift(bounds, position, rotation, DropMask);
            position += Vector3.up * lift;
            return lift > 0;
        }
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
