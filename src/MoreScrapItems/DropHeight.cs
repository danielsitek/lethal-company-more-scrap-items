using GameNetcodeStuff;
using UnityEngine;

namespace Dan.MoreScrapItems;

// The game adds 4 cm to Item.verticalOffset when a player or an enemy puts an item down, but not when it spawns,
// falls or stands on a counter. Compensate only while the game computes the drop point.
internal static class DropHeight
{
    private readonly struct DropOffset : System.IDisposable
    {
        private readonly Item? item;
        private readonly float offset;

        public DropOffset(GrabbableObject prop)
        {
            item = prop is GrippedProp ? prop.itemProperties : null;
            offset = item == null ? 0 : item.verticalOffset;
            if (item != null) item.verticalOffset = offset - .04f;
        }

        public void Dispose()
        {
            if (item != null) item.verticalOffset = offset;
        }
    }

    public static void Track()
    {
        On.GrabbableObject.GetItemFloorPosition += GetItemFloorPosition;
        On.GameNetcodeStuff.PlayerControllerB.DropItemAheadOfPlayer += DropItemAheadOfPlayer;
        On.GrabbableObject.GetPhysicsRegionOfDroppedObject += GetPhysicsRegionOfDroppedObject;
        On.GrabbableObject.GetPhysicsRegionOfDroppedObjectSynced += GetPhysicsRegionOfDroppedObjectSynced;
    }

    // Outside the ship v81 chooses an explicit ray origin up to 1.7 m ahead.
    // Adjust the result here so synced death and teleport origins stay untouched.
    private static Vector3 DropItemAheadOfPlayer(On.GameNetcodeStuff.PlayerControllerB.orig_DropItemAheadOfPlayer original,
        PlayerControllerB player)
    {
        var target = original(player);
        return player.currentlyHeldObjectServer is GrippedProp prop
            ? FloorPlacement.CenterDrop(prop, player.transform, target) : target;
    }

    private static Vector3 GetItemFloorPosition(On.GrabbableObject.orig_GetItemFloorPosition original, GrabbableObject self, Vector3 start)
    {
        Vector3 target;
        using (new DropOffset(self)) target = original(self, start);
        // A ray from the right hand can leave a picture more than 20 degrees off centre.
        // Only adjust ordinary drops. Keep explicit origins (e.g. looking straight down).
        if (start == Vector3.zero && self is GrippedProp prop && prop.isHeld && prop.playerHeldBy != null)
            return FloorPlacement.CenterDrop(prop, prop.playerHeldBy.transform, target);
        return target;
    }

    private static Unity.Netcode.NetworkObject GetPhysicsRegionOfDroppedObject(
        On.GrabbableObject.orig_GetPhysicsRegionOfDroppedObject original, GrabbableObject self,
        PlayerControllerB player, out Vector3 hitPoint, bool disallowDroppingAhead)
    {
        using var offset = new DropOffset(self);
        return original(self, player, out hitPoint, disallowDroppingAhead);
    }

    // DropAllHeldItems uses the synced positions on death and teleport.
    private static Unity.Netcode.NetworkObject GetPhysicsRegionOfDroppedObjectSynced(
        On.GrabbableObject.orig_GetPhysicsRegionOfDroppedObjectSynced original, GrabbableObject self,
        PlayerControllerB player, out Vector3 hitPoint, bool disallowDroppingAhead, Vector3 playerPosition,
        Vector3 dropPosition, Vector3 playerCamPosition, Vector3 playerCamRotation)
    {
        using var offset = new DropOffset(self);
        return original(self, player, out hitPoint, disallowDroppingAhead, playerPosition, dropPosition,
            playerCamPosition, playerCamRotation);
    }
}
