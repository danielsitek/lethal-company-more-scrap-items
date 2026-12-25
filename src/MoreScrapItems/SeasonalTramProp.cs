using System;
using Unity.Netcode;
using UnityEngine;

namespace Dan.MoreScrapItems;

// A tram with an everyday and a Christmas look. The host picks one when the item spawns; the choice
// travels in the game's own spawn message, which also reaches late joiners, so no RPC is needed.
// It is saved with the ship; the Ringhoffer 240 does that through Ringhoffer240Looks.
public abstract class SeasonalTramProp : LitTramProp
{
    public enum Look : byte { None, Normal, Christmas }

    // Set by the plugin; only the host calls it, with the item's ID.
    internal static Func<string, bool> RollChristmas = _ => false;

    [SerializeField] private Sprite christmasIcon = null!;
    [SerializeField] private string christmasTitle = "";
    private Look look;

    public Look CurrentLook => look;
    public string Title => look == Look.Christmas ? christmasTitle : itemProperties.itemName;

    protected abstract void ShowLook(bool christmas);

    protected void Configure(Sprite iconForChristmas, string titleForChristmas, Light[] tramLights, HandGrip handGrip)
    {
        Configure(tramLights, handGrip);
        christmasIcon = iconForChristmas;
        christmasTitle = titleForChristmas;
    }

    // Host only, before the item is spawned.
    internal void ForceLook(Look forced) => look = forced;

    private void EnsureLook()
    {
        if (look == Look.None) look = RollChristmas(itemProperties.name) ? Look.Christmas : Look.Normal;
    }

    public override void OnNetworkSpawn()
    {
        if (IsServer) EnsureLook();
        base.OnNetworkSpawn();
        ShowLook(look == Look.Christmas);
        var scan = GetComponentInChildren<ScanNodeProperties>();
        if (scan != null) scan.headerText = Title;
    }

    protected override void OnSynchronize<T>(ref BufferSerializer<T> serializer)
    {
        if (serializer.IsWriter) EnsureLook();
        byte value = (byte)look;
        serializer.SerializeValue(ref value);
        if (serializer.IsReader) look = (Look)value;
        base.OnSynchronize(ref serializer);
    }

    public override int GetItemDataToSave()
    {
        base.GetItemDataToSave();
        return (int)look;
    }

    public override void LoadItemSaveData(int saveData)
    {
        base.LoadItemSaveData(saveData);
        // The host loads before spawning. Later calls on clients pair items by distance and could
        // swap two trams, while the spawn message already carried the right look.
        if (!IsSpawned && saveData is (int)Look.Normal or (int)Look.Christmas) look = (Look)saveData;
    }

    public override void LateUpdate()
    {
        base.LateUpdate();
        if (look == Look.Christmas) ShowChristmasIcon();
    }

    // The game fills the slot with the icon shared by both looks when the item is picked up.
    private void ShowChristmasIcon()
    {
        var player = playerHeldBy;
        var hud = HUDManager.Instance;
        if (player == null || hud == null || player != GameNetworkManager.Instance.localPlayerController) return;
        int slot = Array.IndexOf(player.ItemSlots, this);
        if (slot < 0 || slot >= hud.itemSlotIcons.Length) return;
        var icon = hud.itemSlotIcons[slot];
        if (icon != null && icon.sprite == itemProperties.itemIcon) icon.sprite = christmasIcon;
    }
}
