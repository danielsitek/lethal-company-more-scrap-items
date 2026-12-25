using UnityEngine;

namespace Dan.MoreScrapItems;

// The quota mug in the hand: three fingers through the handle, thumb on its flat top, print towards
// the holder. Same conventions as FrameGrip.
public static class MugGrip
{
    public static readonly Vector3 ItemPosition = new(-.004f, .13f, -.098f);     // Item.positionOffset
    public static readonly Vector3 ItemRotation = new(51.3f, 176.4f, 85.6f);     // Item.rotationOffset

    public static readonly GripProfile Hand = new(
        handRotation: new(-28.3f, 11.2f, -5.8f),
        thirdPersonHandRotation: new Vector3(-27.4f, 30, -3.7f),
        armOffset: new(.16f, -.062f, .043f),
        fingers: new Vector3[]
        {
            new(36.8f, 68.8f, -41), new(-21, -6.5f, -15.2f),   // thumb
            new(8.4f, 90, -77.3f), new(-8.9f, -.9f, -88.8f),   // index
            new(1.5f, 90, -89.3f), new(-6.3f, 0, -89.8f),   // middle
            new(-5.7f, 90, -94.9f), new(-8.6f, .5f, -65.4f),   // ring
            new(-10.5f, 90, -37.1f), new(-12.9f, 2.7f, -59.4f)    // little
        });
}
