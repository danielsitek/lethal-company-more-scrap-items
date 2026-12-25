using GameNetcodeStuff;
using UnityEngine;

namespace Dan.MoreScrapItems;

// Fits the hand to the item it holds. The game has no such grab animations, so this turns the
// wrist and fingers after the normal one-handed pose is evaluated.
// Works on both player rigs: the hand is the parent of the anchor that carries the item.
public sealed class HandGrip : MonoBehaviour
{
    private const float BlendTime = .15f;
    internal static readonly string[] BoneNames =
    {
        "finger1.R", "finger1.R/finger1.R.001", "finger2.R", "finger2.R/finger2.R.001", "finger3.R",
        "finger3.R/finger3.R.001", "finger4.R", "finger4.R/finger4.R.001", "finger5.R", "finger5.R/finger5.R.001"
    };
    private static bool warned;

    // Unity does not clone a profile with the network prefab, so each copy looks it up by item ID.
    [SerializeField] private string itemId = "";
    private GripProfile? profile;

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

    // A gesture on top of the grip. In third person it also moves these bones: upper arm, lower arm, head.
    private MugPose gesture;
    private float gestureWeight;
    private readonly Transform?[] reaching = new Transform?[3];
    private readonly Quaternion[] reachRest = new Quaternion[3];
    private readonly Quaternion[] reachWritten = new Quaternion[3];

    public bool Active => posed[1];

    public bool GestureActive => gestureWeight > 0 || reaching[0] != null;

    public void Configure(string id)
    {
        GripProfile.For(id);        // an unknown item fails here, not in every frame
        itemId = id;
    }

    // Weight 0 ends the gesture.
    public void SetGesture(in MugPose pose, float weight)
    {
        gesture = pose;
        gestureWeight = weight;
    }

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
        profile ??= GripProfile.For(itemId);
        // Ladders, levers and terminals animate the arm themselves.
        bool busy = player.inSpecialInteractAnimation || player.isClimbingLadder;
        handWeight = Mathf.MoveTowards(handWeight, busy ? 0 : 1, Time.deltaTime / BlendTime);
        // Only the first-person arms sit this close to the camera. Move the entire
        // right arm with the grip to bring the item into view.
        if (anchor == player.localItemHolder && bones[0] != null)
        {
            var arm = bones[0]!.parent.parent;
            if (upperArm == null || !arm.localPosition.Equals(armWritten)) armRest = arm.localPosition;
            upperArm = arm;
            var armOffset = profile.ArmOffset;
            if (gestureWeight > 0) armOffset += gesture.ArmOffset * gestureWeight;
            var offset = player.gameplayCamera.transform.TransformDirection(armOffset);
            arm.localPosition = armRest + arm.parent.InverseTransformVector(offset) * handWeight;
            armWritten = arm.localPosition;
        }
        // The two rigs roll the wrist differently, so an item can ask for its own rotation in third person.
        var handRotation = anchor == player.localItemHolder
            ? profile.HandRotation : profile.ThirdPersonHandRotation ?? profile.HandRotation;
        var wrist = Quaternion.Euler(handRotation);
        bool firstPerson = anchor == player.localItemHolder;
        if (firstPerson && gestureWeight > 0) wrist *= Quaternion.Slerp(Quaternion.identity, gesture.Wrist, gestureWeight);
        ReleaseReach();
        Apply(0, wrist, true, handWeight);
        if (!firstPerson && gestureWeight > 0) Reach(player, handWeight * gestureWeight);
        for (int i = 0; i < BoneNames.Length; i++) Apply(i + 1, FingerRotation(profile, i), false, handWeight);
    }

    // Other players see the whole body, so the arm has to bring the hand to the face.
    private void Reach(PlayerControllerB player, float weight)
    {
        var hand = bones[0];
        if (hand == null) return;
        var lower = hand.parent;
        var upper = lower.parent;
        var head = upper.parent.parent.Find("spine.004");
        if (head == null) return;
        reaching[0] = upper;
        reaching[1] = lower;
        reaching[2] = head;
        for (int i = 0; i < reaching.Length; i++) reachRest[i] = reaching[i]!.localRotation;

        var body = player.transform;
        float reach = gesture.Reach * weight;
        ArmReach.Solve(upper, lower, hand, head.position + body.rotation * gesture.ThirdPersonHand,
            body.rotation * MugMotion.ElbowHint, reach);
        hand.rotation = Quaternion.Slerp(hand.rotation, body.rotation * gesture.ThirdPersonWrist, reach);
        written[0] = hand.localRotation;
        head.rotation = Quaternion.AngleAxis(-gesture.HeadBack * weight, body.right) * head.rotation;
        for (int i = 0; i < reaching.Length; i++) reachWritten[i] = reaching[i]!.localRotation;
    }

    private void ReleaseReach()
    {
        for (int i = 0; i < reaching.Length; i++)
        {
            var bone = reaching[i];
            if (bone != null && bone.localRotation.Equals(reachWritten[i])) bone.localRotation = reachRest[i];
            reaching[i] = null;
        }
    }

    private static Quaternion FingerRotation(GripProfile grip, int index)
    {
        var rotation = Quaternion.Euler(grip.Fingers[index]);
        if (index == 0) return rotation;
        if (index == 1) return Quaternion.AngleAxis(-grip.FingerCurl.x, Vector3.right) * rotation;
        return rotation * Quaternion.Euler(0, 0, index % 2 == 0 ? -grip.FingerCurl.y : -grip.FingerCurl.z);
    }

    private void Attach(Transform itemAnchor)
    {
        anchor = itemAnchor;
        var hand = itemAnchor.parent;
        bones[0] = hand;
        for (int i = 0; i < BoneNames.Length; i++) bones[i + 1] = hand == null ? null : hand.Find(BoneNames[i]);
        if (System.Array.TrueForAll(bones, bone => bone != null)) return;
        System.Array.Clear(bones, 0, bones.Length);
        if (!warned) Debug.LogWarning("More Scrap Items: unknown hand rig, so the hand cannot be posed and the held item may sit wrongly in it.");
        warned = true;
    }

    private void Apply(int index, Quaternion pose, bool additive, float weight)
    {
        var bone = bones[index];
        if (bone == null) return;
        // An animator that skipped this frame leaves the last written pose in place; do not add to it.
        if (!posed[index] || !bone.localRotation.Equals(written[index])) animated[index] = bone.localRotation;
        var target = additive ? animated[index] * pose : pose;
        bone.localRotation = Quaternion.Slerp(animated[index], target, weight);
        written[index] = bone.localRotation;
        posed[index] = true;
    }

    internal void Release()
    {
        gestureWeight = 0;
        ReleaseReach();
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
