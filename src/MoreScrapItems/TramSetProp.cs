using UnityEngine;

namespace Dan.MoreScrapItems;

// Ringhoffer 2172 with its trailer. The motor car is held; the trailer hangs from the coupler.
// Everything here follows the game's replicated grab flags, so each client animates its own copy.
public sealed class TramSetProp : PhysicsProp
{
    private const float StraightenSpeed = 540f;     // degrees per second after letting go
    [SerializeField] private Transform coupler = null!;
    [SerializeField] private Light[] lights = null!;
    [SerializeField] private HandGrip grip = null!;
    private readonly TrailerPendulum pendulum = new();
    private bool swinging;
    private bool wasPocketed;

    public float TrailerBend => Quaternion.Angle(Quaternion.identity, coupler.localRotation);

    public void Configure(Transform trailerCoupler, Light[] tramLights, HandGrip handGrip)
    {
        coupler = trailerCoupler;
        lights = tramLights;
        grip = handGrip;
    }

    public override void PocketItem()
    {
        // Release before the next item can read the same arm in its LateUpdate.
        grip.Release();
        base.PocketItem();
    }

    public override void LateUpdate()
    {
        // The item follows an anchor inside the hand, so the hand has to be posed first.
        grip.Refresh(this);
        base.LateUpdate();
        RefreshLights();
        SwingTrailer();
    }

    // The game hides only the renderers of an item in the inventory.
    private void RefreshLights()
    {
        bool lit = !isPocketed && mainObjectRenderer.enabled;
        foreach (var lamp in lights)
            if (lamp.enabled != lit) lamp.enabled = lit;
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
