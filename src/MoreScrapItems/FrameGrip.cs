using System.Collections.Generic;
using UnityEngine;

namespace Dan.MoreScrapItems;

// Every picture frame with its place in the hand and the pose of that hand: thumb on the front
// moulding of the lower right corner, four fingers behind the back board.
public sealed class FrameGrip
{
    public readonly Vector3 ItemPosition;   // Item.positionOffset
    public readonly Vector3 ItemRotation;   // Item.rotationOffset
    public readonly GripProfile Hand;

    private FrameGrip(Vector3 itemPosition, Vector3 itemRotation, Vector3 handRotation,
        Vector3? thirdPersonHandRotation, Vector3 armOffset, Vector3[] fingers)
    {
        ItemPosition = itemPosition;
        ItemRotation = itemRotation;
        Hand = new GripProfile(handRotation, armOffset, fingers, thirdPersonHandRotation);
    }

    public static readonly IReadOnlyDictionary<string, FrameGrip> Poses = new Dictionary<string, FrameGrip>
    {
        ["MoonFrame"] = new(
            itemPosition: new(-.168f, .251f, -.015f),
            itemRotation: new(-3.8f, 167.9f, 25),
            handRotation: new(-67.4f, -11.8f, -44.9f),
            thirdPersonHandRotation: new Vector3(-67.2f, 18.8f, -53.1f),
            armOffset: new(.244f, -.027f, .147f),
            fingers: new Vector3[]
            {
                new(32.6f, 108, -51.7f), new(-31.5f, 28, -34.7f),   // thumb
                new(13.1f, 90, 6.4f), new(-8.9f, -.9f, -24),   // index
                new(5.7f, 90, 1.8f), new(-6.3f, 0, -25.6f),   // middle
                new(-.3f, 90, -6), new(-8.6f, .5f, -27.7f),   // ring
                new(-1.9f, 90, -16.7f), new(-12.9f, 2.7f, -28.3f)    // little
            }),
        ["SiriusUpright"] = new(
            itemPosition: new(-.095f, .267f, -.017f),
            itemRotation: new(.3f, 168.6f, 20.4f),
            handRotation: new(-68.1f, -19.3f, -41.3f),
            thirdPersonHandRotation: new Vector3(-68.3f, 12.4f, -50.6f),
            armOffset: new(.108f, .001f, .097f),
            fingers: new Vector3[]
            {
                new(49.3f, 116, -41.6f), new(-35.8f, 18.7f, -38.2f),   // thumb
                new(13.1f, 90, -7.4f), new(-8.9f, -.9f, -9.8f),   // index
                new(5.7f, 90, -11.5f), new(-6.3f, 0, -12.1f),   // middle
                new(-.3f, 90, -19.4f), new(-8.6f, .5f, -12.7f),   // ring
                new(-1.9f, 90, -27.7f), new(-12.9f, 2.7f, -16.5f)    // little
            }),
        ["LordSirius"] = new(
            itemPosition: new(-.107f, .181f, -.045f),
            itemRotation: new(6.1f, 157.1f, 19.8f),
            handRotation: new(-61.3f, -12.7f, -47.1f),
            thirdPersonHandRotation: new Vector3(-61.2f, 15.9f, -53.2f),
            armOffset: new(.119f, .022f, .165f),
            fingers: new Vector3[]
            {
                new(25.2f, 115.7f, -45.4f), new(-43.7f, 6.8f, -32.4f),   // thumb
                new(13.1f, 90, 8.9f), new(-8.9f, -.9f, -28.3f),   // index
                new(5.7f, 90, -3.7f), new(-6.3f, 0, -28.3f),   // middle
                new(-.3f, 90, -17.5f), new(-8.6f, .5f, -26.4f),   // ring
                new(-1.9f, 90, -34.2f), new(-12.9f, 2.7f, -26.1f)    // little
            })
    };
}
