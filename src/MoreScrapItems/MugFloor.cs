using GameNetcodeStuff;
using UnityEngine;

namespace Dan.MoreScrapItems;

// The game adds 4 cm to Item.verticalOffset when a player or an enemy puts an item down, but not when it spawns,
// falls or stands on a counter. The mug keeps its true offset and takes the 4 cm off only for those two calculations.
internal static class MugFloor
{
    private const float Lift = .04f;

    public static void Track()
    {
        On.GrabbableObject.GetItemFloorPosition += GetItemFloorPosition;
        On.GrabbableObject.GetPhysicsRegionOfDroppedObject += GetPhysicsRegionOfDroppedObject;
    }

    private static Vector3 GetItemFloorPosition(On.GrabbableObject.orig_GetItemFloorPosition original, GrabbableObject self, Vector3 start)
    {
        if (self is not CoffeeMugProp) return original(self, start);
        float offset = self.itemProperties.verticalOffset;
        self.itemProperties.verticalOffset = offset - Lift;
        try { return original(self, start); }
        finally { self.itemProperties.verticalOffset = offset; }
    }

    private static Unity.Netcode.NetworkObject GetPhysicsRegionOfDroppedObject(
        On.GrabbableObject.orig_GetPhysicsRegionOfDroppedObject original, GrabbableObject self, PlayerControllerB player, out Vector3 hitPoint)
    {
        if (self is not CoffeeMugProp) return original(self, player, out hitPoint);
        float offset = self.itemProperties.verticalOffset;
        self.itemProperties.verticalOffset = offset - Lift;
        try { return original(self, player, out hitPoint); }
        finally { self.itemProperties.verticalOffset = offset; }
    }
}
