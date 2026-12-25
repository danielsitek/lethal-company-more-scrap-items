using UnityEngine;

namespace Dan.MoreScrapItems;

// A tram with working lights, cradled in a turned hand.
// Follows the game's replicated grab flags, so each client drives its own copy.
public abstract class LitTramProp : GrippedProp
{
    [SerializeField] private Light[] lights = null!;

    // What the player should see at any moment; used by the holding test.
    public abstract int VisibleParts { get; }

    protected void Configure(Light[] tramLights, HandGrip handGrip)
    {
        lights = tramLights;
        Configure(handGrip);
    }

    public override void LateUpdate()
    {
        base.LateUpdate();
        RefreshLights();
    }

    // The game hides only the renderers of an item in the inventory.
    private void RefreshLights()
    {
        bool lit = !isPocketed && mainObjectRenderer.enabled;
        foreach (var lamp in lights)
            if (lamp.enabled != lit) lamp.enabled = lit;
    }
}
