using UnityEngine;

namespace Dan.MoreScrapItems;

// Two-bone reach for the arm other players see. Changes rotations only, so bone lengths stay.
public static class ArmReach
{
    // Moves the hand bone towards target. elbowHint is the world direction in which the elbow points
    // away from the line between shoulder and hand. At weight 0 the arm keeps its animated pose.
    // The hand keeps its world rotation; turn it afterwards.
    public static void Solve(Transform upper, Transform lower, Transform hand, Vector3 target, Vector3 elbowHint, float weight)
    {
        if (weight <= 0) return;
        Vector3 shoulder = upper.position, elbow = lower.position, wrist = hand.position;
        var handRotation = hand.rotation;
        float upperLength = Vector3.Distance(shoulder, elbow), lowerLength = Vector3.Distance(elbow, wrist);

        var reach = Vector3.Lerp(wrist, target, weight) - shoulder;
        float distance = reach.magnitude;
        if (distance < 1e-4f || upperLength < 1e-4f || lowerLength < 1e-4f) return;
        var line = reach / distance;
        distance = Mathf.Clamp(distance, Mathf.Abs(upperLength - lowerLength) + .001f, upperLength + lowerLength - .001f);

        // Start from the animated elbow, so that the arm leaves its pose without a jump.
        var animatedLine = (wrist - shoulder).normalized;
        var animatedBend = Vector3.ProjectOnPlane(elbow - shoulder, animatedLine).normalized;
        var bend = Vector3.ProjectOnPlane(Vector3.Lerp(animatedBend, elbowHint.normalized, weight), line).normalized;
        if (bend == Vector3.zero) bend = animatedBend;

        float along = (upperLength * upperLength - lowerLength * lowerLength + distance * distance) / (2 * distance);
        float aside = Mathf.Sqrt(Mathf.Max(0, upperLength * upperLength - along * along));
        var newElbow = shoulder + line * along + bend * aside;

        upper.rotation = Quaternion.FromToRotation(elbow - shoulder, newElbow - shoulder) * upper.rotation;
        lower.rotation = Quaternion.FromToRotation(hand.position - lower.position, shoulder + line * distance - lower.position) * lower.rotation;
        hand.rotation = handRotation;
    }
}
