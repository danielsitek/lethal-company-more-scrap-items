using UnityEngine;

namespace Dan.MoreScrapItems;

// A tram with working lights, cradled in a turned hand (HandGrip).
// Follows the game's replicated grab flags, so each client drives its own copy.
public abstract class LitTramProp : PhysicsProp
{
    [SerializeField] private Light[] lights = null!;
    [SerializeField] private HandGrip grip = null!;

    // What the player should see at any moment; used by the holding test.
    public abstract int VisibleParts { get; }
    public bool GripActive => grip.Active;

    protected void Configure(Light[] tramLights, HandGrip handGrip)
    {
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
    }

    // The game hides only the renderers of an item in the inventory.
    private void RefreshLights()
    {
        bool lit = !isPocketed && mainObjectRenderer.enabled;
        foreach (var lamp in lights)
            if (lamp.enabled != lit) lamp.enabled = lit;
    }
}
