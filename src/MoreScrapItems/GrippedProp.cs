using UnityEngine;

namespace Dan.MoreScrapItems;

// An item held in a posed hand (HandGrip).
public abstract class GrippedProp : PhysicsProp
{
    [SerializeField] private HandGrip grip = null!;

    public bool GripActive => grip.Active;
    protected HandGrip Grip => grip;

    public void Configure(HandGrip handGrip) => grip = handGrip;

    public override void OnNetworkSpawn()
    {
        base.OnNetworkSpawn();
        FloorPlacement.CheckSpawn(this);
    }

    public override void InitializeAfterPositioning()
    {
        base.InitializeAfterPositioning();
        if (floorYRot == -1 && !isInShipRoom && !isHeld && !isHeldByEnemy)
            targetFloorPosition = FloorPlacement.SupportOnSlope(this, targetFloorPosition);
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
    }
}
