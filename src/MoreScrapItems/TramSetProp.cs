using UnityEngine;

namespace Dan.MoreScrapItems;

// Ringhoffer 2172 with its trailer and lights. Follows the game's replicated grab flags on each client.
public sealed class TramSetProp : PhysicsProp
{
    [SerializeField] private Light[] lights = null!;

    public void Configure(Light[] tramLights)
    {
        lights = tramLights;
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
