using GameNetcodeStuff;
using UnityEngine;

namespace Dan.MoreScrapItems;

// Cradles a tram (Ringhoffer 2172, Mazacka) from below: fingers behind it, thumb on the near side. The game has no such
// grab animation, so this turns the wrist and fingers after the normal one-handed pose is evaluated.
// Works on both player rigs: the hand is the parent of the anchor that carries the item.
public sealed class HandGrip : MonoBehaviour
{
    public static readonly Vector3 DefaultHandRotation = new(-38, -77.5f, 42.1f);
    // Live settings, shared by all copies of the item.
    public static Vector3 HandRotation = DefaultHandRotation;
    public static Vector3 FingerCurl = Vector3.zero;    // extra degrees: thumb, knuckles, fingertips

    private const float BlendTime = .15f;
    private static readonly string[] BoneNames =
    {
        "finger1.R", "finger1.R/finger1.R.001", "finger2.R", "finger2.R/finger2.R.001", "finger3.R",
        "finger3.R/finger3.R.001", "finger4.R", "finger4.R/finger4.R.001", "finger5.R", "finger5.R/finger5.R.001"
    };
    private static readonly Vector3[] Pose =
    {
        new(30.7f, 99.3f, -74.6f), new(3.2f, -4.1f, 1.9f), new(13.1f, 90, -22.1f), new(-8.9f, -.9f, -54.4f), new(5.7f, 90, -22.1f),
        new(-6.3f, 0, -54.4f), new(-.3f, 90, -22.1f), new(-8.6f, .5f, -54.4f), new(-1.9f, 90, -22.1f), new(-12.9f, 2.7f, -54.4f)
    };
    private static bool warned;

    // The hand first, then the fingers.
    private readonly Transform?[] bones = new Transform?[BoneNames.Length + 1];
    private readonly Quaternion[] animated = new Quaternion[BoneNames.Length + 1];
    private readonly Quaternion[] written = new Quaternion[BoneNames.Length + 1];
    private readonly bool[] posed = new bool[BoneNames.Length + 1];
    private Transform? anchor;
    private PlayerControllerB? holder;
    private float handWeight;
    private Transform? upperArm;
    private Vector3 armRest, armWritten;

    public bool Active => posed[1];

    public void Refresh(GrabbableObject item)
    {
        var target = item.parentObject;
        if (!item.isHeld || item.isPocketed || target == null)
        {
            if (holder != null || anchor != null) Release();
            return;
        }
        if (target != anchor || holder == null)
        {
            Release();
            // v81 syncs the server hand anchor but omits playerHeldBy for late joiners.
            var owner = item.playerHeldBy;
            if (owner == null) owner = target.GetComponentInParent<PlayerControllerB>();
            if (owner == null || (target != owner.localItemHolder && target != owner.serverItemHolder)) return;
            holder = owner;
            Attach(target);
        }
        var player = holder;
        // Ladders, levers and terminals animate the arm themselves.
        bool busy = player.inSpecialInteractAnimation || player.isClimbingLadder;
        handWeight = Mathf.MoveTowards(handWeight, busy ? 0 : 1, Time.deltaTime / BlendTime);
        // Only the first-person arms sit this close to the camera. Move the entire
        // right arm with the grip to keep the coupler visible below the motor car; both trams share the pose.
        if (anchor == player.localItemHolder && bones[0] != null)
        {
            var arm = bones[0]!.parent.parent;
            if (upperArm == null || !arm.localPosition.Equals(armWritten)) armRest = arm.localPosition;
            upperArm = arm;
            var offset = player.gameplayCamera.transform.TransformDirection(0, .12f, .14f);
            arm.localPosition = armRest + arm.parent.InverseTransformVector(offset) * handWeight;
            armWritten = arm.localPosition;
        }
        Apply(0, null, handWeight);
        for (int i = 0; i < Pose.Length; i++) Apply(i + 1, FingerRotation(i), handWeight);
    }

    private static Quaternion FingerRotation(int index)
    {
        var rotation = Quaternion.Euler(Pose[index]);
        if (index == 0) return rotation;
        if (index == 1) return Quaternion.AngleAxis(-FingerCurl.x, Vector3.right) * rotation;
        return rotation * Quaternion.Euler(0, 0, index % 2 == 0 ? -FingerCurl.y : -FingerCurl.z);
    }

    private void Attach(Transform itemAnchor)
    {
        anchor = itemAnchor;
        var hand = itemAnchor.parent;
        bones[0] = hand;
        for (int i = 0; i < BoneNames.Length; i++) bones[i + 1] = hand == null ? null : hand.Find(BoneNames[i]);
        if (System.Array.TrueForAll(bones, bone => bone != null)) return;
        System.Array.Clear(bones, 0, bones.Length);
        if (!warned) Debug.LogWarning("More Scrap Items: unknown hand rig, so the hand holding a tram cannot be posed and the tram may sit wrongly in it.");
        warned = true;
    }

    private void Apply(int index, Quaternion? pose, float weight)
    {
        var bone = bones[index];
        if (bone == null) return;
        // An animator that skipped this frame leaves the last written pose in place; do not add to it.
        if (!posed[index] || !bone.localRotation.Equals(written[index])) animated[index] = bone.localRotation;
        var target = pose ?? animated[index] * Quaternion.Euler(HandRotation);
        bone.localRotation = Quaternion.Slerp(animated[index], target, weight);
        written[index] = bone.localRotation;
        posed[index] = true;
    }

    internal void Release()
    {
        for (int i = 0; i < bones.Length; i++)
        {
            var bone = bones[i];
            if (posed[i] && bone != null && bone.localRotation.Equals(written[i])) bone.localRotation = animated[i];
            bones[i] = null;
            posed[i] = false;
        }
        anchor = null;
        holder = null;
        if (upperArm != null && upperArm.localPosition.Equals(armWritten)) upperArm.localPosition = armRest;
        upperArm = null;
        handWeight = 0;
    }

    private void OnDisable() => Release();
}
