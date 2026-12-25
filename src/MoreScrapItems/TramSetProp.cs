using UnityEngine;

namespace Dan.MoreScrapItems;

// Ringhoffer 2172 with its trailer. The motor car is held; the trailer hangs from the coupler.
// Both looks share the two meshes and differ only in the material.
public sealed class TramSetProp : SeasonalTramProp
{
    private const float StraightenSpeed = 540f;     // degrees per second after letting go
    [SerializeField] private Transform coupler = null!;
    [SerializeField] private MeshRenderer[] cars = null!;
    [SerializeField] private Material[] lookMaterials = null!;     // [normal, Christmas]
    private readonly TrailerPendulum pendulum = new();
    private bool swinging;
    private bool wasPocketed;

    public override int VisibleParts => 2;
    public float TrailerBend => Quaternion.Angle(Quaternion.identity, coupler.localRotation);

    public void Configure(Transform trailerCoupler, MeshRenderer[] carRenderers, Material christmasMaterial,
        Sprite iconForChristmas, string titleForChristmas, Light[] tramLights, HandGrip handGrip)
    {
        Configure(iconForChristmas, titleForChristmas, tramLights, handGrip);
        coupler = trailerCoupler;
        cars = carRenderers;
        lookMaterials = new[] { carRenderers[0].sharedMaterial, christmasMaterial };
    }

    protected override void ShowLook(bool christmas)
    {
        foreach (var car in cars) car.sharedMaterial = lookMaterials[christmas ? 1 : 0];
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
