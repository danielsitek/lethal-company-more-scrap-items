using UnityEngine;

namespace Dan.MoreScrapItems;

public struct MugPose
{
    public Vector3 ArmOffset;               // first person: metres in camera space, on top of the grip's own offset
    public Quaternion Wrist;                // first person: local, after the grip's hand rotation
    public float HeadBack;                  // degrees; positive looks up
    public float Reach;                     // third person: weight of the arm, wrist and hand targets
    public Vector3 ThirdPersonHand;         // hand bone from the head bone, in the player's root space
    public Quaternion ThirdPersonWrist;     // hand rotation in the player's root space
}

// The drinking gestures. The keys describe the mug itself: where the rim point at the mouth goes and how far
// the mug tilts and turns. The hand follows from the grip, so the rim cannot slide off the lips.
public static class MugMotion
{
    public const float SipDuration = 2.65f, SipMoment = .94f, SipEnd = 1.6f;
    public const float EmptyDuration = 3.75f, EmptyMoment = 1;

    // The game's one-handed pose, needed to turn mug keys into hand offsets.
    private static readonly Quaternion AnimatedHand = Quaternion.Euler(8.653f, 101.069f, 89.179f);    // camera space
    private static readonly Vector3 AnimatedHandPosition = new(.375f, -.235f, .594f);
    private static readonly Vector3 LocalHolder = new(-.0022f, .0404f, -.046f), ServerHolder = new(.0022f, .0628f, -.0516f);
    private static readonly Quaternion LocalHolderRotation = Quaternion.Euler(-10.521f, -2.32f, .148f);
    private static readonly Quaternion ServerHolderRotation = Quaternion.Euler(-7.004f, 0, -3.11f);

    // Mug measurements, in item space.
    private static readonly Vector3 Lip = new(0, .108f, .09f);      // MouthPoint in the model
    private const float InnerRadius = .08f, InsideBottom = -.092f, FullLevel = .08f, LevelStep = .032f;

    private static readonly Quaternion HoldingHand = AnimatedHand * Quaternion.Euler(MugGrip.Hand.HandRotation);
    private static readonly Quaternion DesignedItem = Quaternion.Euler(MugGrip.ItemRotation);

    // How the mug sits in the hand. The settings can change it, so all of this follows from SetHold.
    private static Vector3 itemPosition, itemRotation;
    private static Vector3 lipFromHand, serverLipFromHand, restLip;
    private static Quaternion handFromMug;
    private static Quaternion? straighten;      // from the mug as held to the mug as designed, in camera space

    // The resting mug leans towards the camera a little and is not quite turned to it.
    private const float RestLean = 2.5f;
    private static readonly Vector3 RestFacing = HoldingHand * LocalHolderRotation * DesignedItem * Vector3.forward;
    private static readonly float TurnToMouth = Mathf.DeltaAngle(Mathf.Atan2(RestFacing.x, RestFacing.z) * Mathf.Rad2Deg, 180);

    // First person, camera space. The mouth is higher than a real one, or the coffee would be out of view.
    private static readonly Vector3 Mouth = new(0, -.072f, .095f);
    // Third person, from the head bone: just outside the mask.
    private static readonly Vector3 MaskMouth = new(0, .05f, .212f);

    // Third person: where the elbow points while the arm is raised, in the player's root space.
    public static readonly Vector3 ElbowHint = new(.65f, -1, -.3f);

    private static Path sipLip = null!;
    private static readonly Track SipTurn = new((0, 0), (.2f, 0), (.8f, 1), (1.82f, 1), (2.42f, 0), (SipDuration, 0));
    // Weight of the tilt that brings the coffee to the rim. The mug is level again before it leaves the mouth.
    private static readonly Track SipPour = new((0, 0), (.42f, .05f), (.8f, .7f), (SipMoment, 1), (SipEnd, 1), (1.85f, .15f), (2.02f, 0), (SipDuration, 0));
    private static readonly Track SipDrain = new((0, 0), (SipMoment, 0), (SipEnd, 1), (SipDuration, 1));
    private static readonly Track SipHead = new((0, 0), (.3f, -.08f), (.6f, 0), (1.1f, .93f), (1.58f, 1), (2.2f, -.05f), (SipDuration, 0));
    private static readonly Track SipReach = new((0, 0), (.12f, 0), (.82f, 1), (1.85f, 1), (2.58f, 0), (SipDuration, 0));

    // Close enough to look down to the bottom of the mug.
    private static readonly Vector3 LookLip = new(-.005f, -.135f, .215f);
    private static Path emptyLip = null!;
    private static readonly Track EmptyTurn = new((0, 0), (.2f, 0), (.8f, 1), (3, 1), (3.5f, 0), (EmptyDuration, 0));
    // Nothing comes, so it waits, taps twice for the last drop and then looks inside.
    private static readonly Track EmptyTilt = new((0, 0), (.42f, 3), (.8f, 38), (1.08f, 66), (1.35f, 74), (1.6f, 75), (1.71f, 81), (1.81f, 76),
        (1.92f, 80), (2.12f, 66), (2.42f, 52), (3, 50), (3.46f, 0), (EmptyDuration, 0));
    private static readonly Track EmptyShake = new((0, 0), (2.5f, 0), (2.63f, 5), (2.8f, -5), (2.96f, 3), (3.1f, 0), (EmptyDuration, 0));
    private static readonly Track EmptyHead = new((0, 0), (.3f, -1), (.6f, 0), (1.3f, 13), (1.85f, 14), (2.45f, -7), (3, -7), (3.5f, 0), (EmptyDuration, 0));
    private static readonly Track EmptyReach = new((0, 0), (.12f, 0), (.82f, 1), (3, 1), (3.62f, 0), (EmptyDuration, 0));

    static MugMotion() => Measure(MugGrip.ItemPosition, MugGrip.ItemRotation);

    // The offsets with which the game holds the mug: Item.positionOffset and rotationOffset.
    public static void SetHold(Vector3 position, Vector3 rotation)
    {
        if (!position.Equals(itemPosition) || !rotation.Equals(itemRotation)) Measure(position, rotation);
    }

    private static void Measure(Vector3 position, Vector3 rotation)
    {
        itemPosition = position;
        itemRotation = rotation;
        var itemInHand = Quaternion.Euler(rotation);
        lipFromHand = LocalHolder + LocalHolderRotation * (position + itemInHand * Lip);
        serverLipFromHand = ServerHolder + ServerHolderRotation * (position + itemInHand * Lip);
        handFromMug = Quaternion.Inverse(ServerHolderRotation * itemInHand);
        restLip = AnimatedHandPosition + MugGrip.Hand.ArmOffset + HoldingHand * lipFromHand;
        var wrist = HoldingHand * LocalHolderRotation;
        straighten = rotation.Equals(MugGrip.ItemRotation) ? null
            : wrist * DesignedItem * Quaternion.Inverse(wrist * itemInHand);
        sipLip = new(
            (0, restLip), (.2f, restLip + new Vector3(.008f, -.016f, .012f)), (.53f, Vector3.Lerp(restLip, Mouth, .55f) + new Vector3(.012f, -.03f, .02f)),
            (.84f, Mouth), (1.84f, Mouth), (2.14f, Vector3.Lerp(restLip, Mouth, .5f) + new Vector3(.01f, -.035f, .02f)),
            (2.49f, restLip + new Vector3(0, -.007f, -.003f)), (SipDuration, restLip));
        emptyLip = new(
            (0, restLip), (.2f, restLip + new Vector3(.008f, -.016f, .012f)), (.53f, Vector3.Lerp(restLip, Mouth, .55f) + new Vector3(.012f, -.03f, .02f)),
            (.84f, Mouth), (1.98f, Mouth), (2.4f, LookLip), (3.02f, LookLip + new Vector3(0, -.004f, .006f)),
            (3.52f, restLip + new Vector3(0, -.007f, 0)), (EmptyDuration, restLip));
    }

    public static MugPose Evaluate(bool empty, int sipsBefore, float time)
    {
        Vector3 lip;
        float tilt, turn, roll, head, reach;
        if (empty)
        {
            lip = emptyLip.At(time);
            tilt = EmptyTilt.At(time);
            turn = EmptyTurn.At(time);
            roll = EmptyShake.At(time);
            head = EmptyHead.At(time);
            reach = EmptyReach.At(time);
        }
        else
        {
            lip = sipLip.At(time);
            tilt = SipPour.At(time) * Mathf.Lerp(PourTilt(sipsBefore), PourTilt(sipsBefore - 1), SipDrain.At(time));
            turn = SipTurn.At(time);
            roll = 0;
            head = SipHead.At(time) * (15 - sipsBefore);      // further back for the last sips
            reach = SipReach.At(time);
        }

        // The arms follow the camera, so the head already gives its part of the tilt.
        var turned = Quaternion.Euler(head + turn * RestLean - tilt, 0, roll) * Quaternion.Euler(0, turn * TurnToMouth, 0);
        if (straighten is { } correction) turned *= Quaternion.Slerp(Quaternion.identity, correction, turn);
        MugPose pose;
        pose.Wrist = Quaternion.Inverse(HoldingHand) * turned * HoldingHand;
        pose.ArmOffset = lip - turned * (HoldingHand * lipFromHand) - (restLip - HoldingHand * lipFromHand);
        pose.HeadBack = head;
        pose.Reach = reach;

        var mug = Quaternion.Euler(-tilt, 0, roll) * Quaternion.Euler(0, 180, 0);
        pose.ThirdPersonWrist = mug * handFromMug;
        pose.ThirdPersonHand = Quaternion.Euler(-head, 0, 0) * MaskMouth + (lip - Mouth) - pose.ThirdPersonWrist * serverLipFromHand;
        return pose;
    }

    // World tilt that brings the coffee to the rim. A low level spreads over the bottom first.
    public static float PourTilt(int sipsLeft)
    {
        float level = FullLevel - LevelStep * (5 - sipsLeft);
        return Mathf.Atan(Mathf.Min((Lip.y - level) / InnerRadius, (Lip.y - InsideBottom) / (2 * InnerRadius))) * Mathf.Rad2Deg;
    }

    // Smooth curve through keys. It rests at both ends and never overshoots a key.
    private sealed class Track
    {
        private readonly float[] times, values, slopes;

        public Track(params (float Time, float Value)[] keys)
        {
            int n = keys.Length;
            times = new float[n];
            values = new float[n];
            slopes = new float[n];
            for (int i = 0; i < n; i++) (times[i], values[i]) = keys[i];
            for (int i = 1; i < n - 1; i++)
            {
                float before = times[i] - times[i - 1], after = times[i + 1] - times[i];
                float a = (values[i] - values[i - 1]) / before, b = (values[i + 1] - values[i]) / after;
                if (a * b <= 0) continue;
                float w = 2 * after + before, v = after + 2 * before;
                slopes[i] = (w + v) / (w / a + v / b);
            }
        }

        public float At(float time)
        {
            int last = times.Length - 1;
            if (time <= 0) return values[0];
            if (time >= times[last]) return values[last];
            int i = 0;
            while (time >= times[i + 1]) i++;
            float length = times[i + 1] - times[i], t = (time - times[i]) / length, u = 1 - t;
            return u * u * (1 + 2 * t) * values[i] + t * t * (3 - 2 * t) * values[i + 1]
                + length * t * u * (u * slopes[i] - t * slopes[i + 1]);
        }
    }

    private sealed class Path
    {
        private readonly Track x, y, z;

        public Path(params (float Time, Vector3 Point)[] keys)
        {
            x = new Track(System.Array.ConvertAll(keys, key => (key.Time, key.Point.x)));
            y = new Track(System.Array.ConvertAll(keys, key => (key.Time, key.Point.y)));
            z = new Track(System.Array.ConvertAll(keys, key => (key.Time, key.Point.z)));
        }

        public Vector3 At(float time) => new(x.At(time), y.At(time), z.At(time));
    }
}
