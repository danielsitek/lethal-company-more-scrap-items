using UnityEngine;

namespace Dan.MoreScrapItems;

// Ringhoffer 240. Both looks share the car and differ in its material; the Christmas one adds
// a separate mesh with the decoration.
public sealed class Ringhoffer240Prop : SeasonalTramProp
{
    [SerializeField] private MeshRenderer car = null!;
    [SerializeField] private MeshRenderer decoration = null!;
    [SerializeField] private Material[] lookMaterials = null!;     // [normal, Christmas]

    public override int VisibleParts => CurrentLook == Look.Christmas ? 2 : 1;

    public void Configure(MeshRenderer carRenderer, MeshRenderer christmasDecoration, Material christmasMaterial,
        Sprite iconForChristmas, string titleForChristmas, Light[] tramLights, HandGrip handGrip)
    {
        Configure(iconForChristmas, titleForChristmas, tramLights, handGrip);
        car = carRenderer;
        decoration = christmasDecoration;
        lookMaterials = new[] { carRenderer.sharedMaterial, christmasMaterial };
        decoration.sharedMaterial = christmasMaterial;
        decoration.gameObject.SetActive(false);
    }

    protected override void ShowLook(bool christmas)
    {
        car.sharedMaterial = lookMaterials[christmas ? 1 : 0];
        decoration.gameObject.SetActive(christmas);
    }
}
