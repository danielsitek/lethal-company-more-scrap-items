using UnityEngine;

namespace Dan.MoreScrapItems;

// The quota mug in the hand: three fingers closed round the strip of the handle, thumb on its flat top.
// Same conventions as FrameGrip.
public static class MugGrip
{
    public static readonly Vector3 ItemPosition = new(-.004f, .152f, -.091f);     // Item.positionOffset
    public static readonly Vector3 ItemRotation = new(49, 176.2f, 89.3f);     // Item.rotationOffset

    public static readonly GripProfile Hand = new(
        handRotation: new(-25.7f, 15, -5.7f),
        thirdPersonHandRotation: new Vector3(-21, 35.2f, -7.1f),
        armOffset: new(.094f, .037f, .025f),
        fingers: new Vector3[]
        {
            new(23.3f, 51, -30.9f), new(-44.2f, 2.5f, -8.5f),   // thumb on the handle, clear of the rolled rim
            new(7.3f, 90, -82.3f), new(-8.9f, -.9f, -106.2f),   // index
            new(3.5f, 90, -87.1f), new(-6.3f, 0, -99.5f),   // middle
            new(-.7f, 90, -95), new(-8.6f, .5f, -77),   // ring
            new(-7.6f, 90, -50.9f), new(-12.9f, 2.7f, -72.2f)    // little
        });

    // The first-person item anchor, seen from the hand bone. The one other players see sits 2 cm elsewhere,
    // which would push the fingers through the thin handle.
    internal static readonly Vector3 Anchor = new(-.0022f, .0404f, -.046f);
    internal static readonly Quaternion AnchorRotation = Quaternion.Euler(-10.521f, -2.32f, .148f);

    // Puts the mug into the hand other players see exactly as the holder sees it in theirs.
    // Call it after the game has placed the item at serverHolder. The offsets are those of the Item.
    public static void SettleInThirdPerson(Transform mug, Transform serverHolder, Vector3 positionOffset, Vector3 rotationOffset)
    {
        var hand = serverHolder.parent;
        if (hand == null) return;
        var anchor = hand.rotation * AnchorRotation;
        mug.SetPositionAndRotation(hand.position + hand.rotation * Anchor + anchor * positionOffset,
            anchor * Quaternion.Euler(rotationOffset));
    }
}
