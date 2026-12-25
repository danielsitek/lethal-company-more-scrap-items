using UnityEngine;

namespace Dan.MoreScrapItems;

// Prague lubricating tram 5572. The prefab carries a separate model for each look.
public sealed class MazackaProp : SeasonalTramProp
{
    // Both arrays are ordered [normal, Christmas].
    [SerializeField] private GameObject[] models = null!;
    [SerializeField] private MeshRenderer[] mainRenderers = null!;

    public override int VisibleParts => 1;

    public void Configure(GameObject[] lookModels, MeshRenderer[] lookRenderers, Sprite iconForChristmas,
        string titleForChristmas, Light[] tramLights, HandGrip handGrip)
    {
        Configure(iconForChristmas, titleForChristmas, tramLights, handGrip);
        models = lookModels;
        mainRenderers = lookRenderers;
    }

    protected override void ShowLook(bool christmas)
    {
        int shown = christmas ? 1 : 0;
        for (int i = 0; i < models.Length; i++) models[i].SetActive(i == shown);
        mainObjectRenderer = mainRenderers[shown];
    }
}
