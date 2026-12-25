using UnityEngine;

namespace Dan.MoreScrapItems;

// How a hand holds one kind of item. Rotations are local Eulers in degrees.
public sealed class GripProfile
{
    public Vector3 HandRotation;            // added to the animated wrist
    public readonly Vector3? ThirdPersonHandRotation;   // replaces HandRotation on the hand other players see
    public Vector3 FingerCurl;              // extra degrees: thumb, knuckles, fingertips
    public readonly Vector3 ArmOffset;      // first person only, in camera space, in metres
    public readonly Vector3[] Fingers;      // replace the animated rotations, in HandGrip.BoneNames order

    public GripProfile(Vector3 handRotation, Vector3 armOffset, Vector3[] fingers,
        Vector3? thirdPersonHandRotation = null)
    {
        if (fingers.Length != HandGrip.BoneNames.Length)
            throw new System.ArgumentException($"A grip needs {HandGrip.BoneNames.Length} finger rotations, got {fingers.Length}.");
        HandRotation = handRotation;
        ThirdPersonHandRotation = thirdPersonHandRotation;
        ArmOffset = armOffset;
        Fingers = fingers;
    }

    // Cradles a tram from below: fingers behind it, thumb on the near side. All trams share it, and
    // the plugin updates its wrist and curl from the settings. The arm offset keeps the coupler
    // visible below the motor car.
    public static readonly GripProfile Tram = new(new(-38, -77.5f, 42.1f), new(0, .12f, .14f), new Vector3[]
    {
        new(30.7f, 99.3f, -74.6f), new(3.2f, -4.1f, 1.9f), new(13.1f, 90, -22.1f), new(-8.9f, -.9f, -54.4f), new(5.7f, 90, -22.1f),
        new(-6.3f, 0, -54.4f), new(-.3f, 90, -22.1f), new(-8.6f, .5f, -54.4f), new(-1.9f, 90, -22.1f), new(-12.9f, 2.7f, -54.4f)
    });

    public static GripProfile For(string itemId) => itemId switch
    {
        "QuotaMug" => MugGrip.Hand,
        "Ringhoffer240" or "Ringhoffer2172" or "Mazacka" => Tram,
        _ => FrameGrip.Poses.TryGetValue(itemId, out var frame) ? frame.Hand
            : throw new System.ArgumentException("No grip for " + itemId)
    };
}
