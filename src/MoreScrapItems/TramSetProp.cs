using UnityEngine;

namespace Dan.MoreScrapItems;

// Ringhoffer 2172 with its trailer. The motor car is held; the trailer hangs from the coupler.
public sealed class TramSetProp : LitTramProp
{
    private const float StraightenSpeed = 540f;     // degrees per second after letting go
    [SerializeField] private Transform coupler = null!;
    private readonly TrailerPendulum pendulum = new();
    private bool swinging;
    private bool wasPocketed;

    public override int VisibleParts => 2;
    public float TrailerBend => Quaternion.Angle(Quaternion.identity, coupler.localRotation);

    public void Configure(Transform trailerCoupler, Light[] tramLights, HandGrip handGrip)
    {
        Configure(tramLights, handGrip);
        coupler = trailerCoupler;
    }

    public override void LateUpdate()
    {
        base.LateUpdate();
        SwingTrailer();
    }

    private void SwingTrailer()
    {
        if (isPocketed || !(isHeld || isHeldByEnemy) || parentObject == null)
        {
            swinging = false;
            wasPocketed = isPocketed;
            // The floor offset and collider expect a straight train.
            coupler.localRotation = isPocketed ? Quaternion.identity
                : Quaternion.RotateTowards(coupler.localRotation, Quaternion.identity, StraightenSpeed * Time.deltaTime);
            return;
        }
        var car = transform;
        if (!swinging)
        {
            // Off the floor the trailer drops from straight; out of the pocket it already hangs.
            pendulum.Reset(coupler.position, car.right, car.up, car.forward, wasPocketed);
            swinging = true;
        }
        else pendulum.Step(coupler.position, car.right, car.up, car.forward, Time.deltaTime);
        coupler.localRotation = Quaternion.FromToRotation(Vector3.right, pendulum.Direction);
    }
}
