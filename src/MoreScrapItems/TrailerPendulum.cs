using UnityEngine;

namespace Dan.MoreScrapItems;

// A damped pendulum hanging from the coupler: gravity and the coupler's own motion move it. The sway
// limit keeps it rocking around the vertical; the joint limits keep it out of the motor car and win
// when both apply. Directions are in the motor car's axes: x towards the trailer, y up, z sideways.
public sealed class TrailerPendulum
{
    public const float MinPitch = -10f, MaxPitch = 85f, MaxYaw = 45f;   // joint limits in degrees
    public const float MaxSway = 35f;        // degrees from the vertical
    private const float Length = .35f;       // of a point pendulum swinging like the 0.53 m trailer
    private const float Damping = 2.5f;      // per second
    // Share of the player's acceleration that reaches the trailer. At 1, every step off would throw it to the limit.
    private const float Inertia = .2f;
    private const float SettleSpeed = 200f;  // degrees per second, from a straight train into the sway limit
    private const float MaxStep = 1f / 240f, MaxFrame = .1f;
    private const float TeleportSpeed = 40f; // metres per second
    // The arm is relative to the coupler: world coordinates are too coarse far from the origin.
    private Vector3 pivot, pivotVelocity, arm, velocity;
    private float sway;

    public Vector3 Direction { get; private set; } = Vector3.right;

    public void Reset(Vector3 coupler, Vector3 right, Vector3 up, Vector3 forward, bool hanging)
    {
        pivot = coupler;
        pivotVelocity = velocity = Vector3.zero;
        Direction = hanging
            ? LimitJoint(new Vector3(-right.y, -up.y, -forward.y))
            : Vector3.right;
        arm = ToWorld(Direction, right, up, forward) * Length;
        sway = Mathf.Max(MaxSway, Mathf.Acos(Mathf.Clamp(-arm.y / Length, -1, 1)) * Mathf.Rad2Deg);
    }

    public void Step(Vector3 coupler, Vector3 right, Vector3 up, Vector3 forward, float time)
    {
        if (time <= 0) return;
        var travel = coupler - pivot;
        pivot = coupler;
        if (travel.magnitude > Mathf.Max(.5f, TeleportSpeed * time))
            travel = pivotVelocity * time;   // teleported: keep swinging as if nothing happened
        var kick = (pivotVelocity - travel / time) * Inertia;
        pivotVelocity = travel / time;
        time = Mathf.Min(time, MaxFrame);
        int steps = Mathf.CeilToInt(time / MaxStep);
        float step = time / steps;
        float keep = Mathf.Exp(-Damping * step);
        for (int i = 0; i < steps; i++)
        {
            velocity = (velocity + kick / steps + Vector3.down * (9.81f * step)) * keep;
            sway = Mathf.Max(MaxSway, sway - SettleSpeed * step);
            var previous = arm;
            var direction = LimitSway((arm + velocity * step).normalized, sway * Mathf.Deg2Rad);
            Direction = LimitJoint(new Vector3(Vector3.Dot(direction, right), Vector3.Dot(direction, up), Vector3.Dot(direction, forward)));
            arm = ToWorld(Direction, right, up, forward) * Length;
            velocity = (arm - previous) / step;
        }
    }

    private static Vector3 ToWorld(Vector3 local, Vector3 right, Vector3 up, Vector3 forward) =>
        right * local.x + up * local.y + forward * local.z;

    private static Vector3 LimitSway(Vector3 direction, float limit)
    {
        if (-direction.y >= Mathf.Cos(limit)) return direction;
        var sideways = new Vector3(direction.x, 0, direction.z).normalized;
        return sideways * Mathf.Sin(limit) + Vector3.down * Mathf.Cos(limit);
    }

    private static Vector3 LimitJoint(Vector3 direction)
    {
        direction = direction.normalized;
        float yaw = Mathf.Clamp(Mathf.Asin(Mathf.Clamp(direction.z, -1, 1)), -MaxYaw * Mathf.Deg2Rad, MaxYaw * Mathf.Deg2Rad);
        float pitch = Mathf.Atan2(-direction.y, direction.x) * Mathf.Rad2Deg;
        // Past the opposite of the middle of the range, the nearer limit is on the other side.
        if (pitch < (MinPitch + MaxPitch) / 2 - 180) pitch += 360;
        pitch = Mathf.Clamp(pitch, MinPitch, MaxPitch) * Mathf.Deg2Rad;
        return new Vector3(Mathf.Cos(pitch) * Mathf.Cos(yaw), -Mathf.Sin(pitch) * Mathf.Cos(yaw), Mathf.Sin(yaw));
    }
}
