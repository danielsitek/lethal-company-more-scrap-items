using System;
using Unity.Netcode;
using UnityEngine;

namespace Dan.MoreScrapItems;

// Prague lubricating tram 5572 in its everyday or Christmas look. The prefab carries both models.
// The host picks one when the item spawns; the choice travels in the game's own spawn message, which
// also reaches late joiners, so no RPC is needed. It is saved with the ship.
public sealed class MazackaProp : LitTramProp
{
    public enum Look : byte { None, Normal, Christmas }

    // Set by the plugin; only the host calls it.
    internal static Func<bool> RollChristmas = () => false;

    // Both arrays are ordered [normal, Christmas].
    [SerializeField] private GameObject[] models = null!;
    [SerializeField] private MeshRenderer[] mainRenderers = null!;
    [SerializeField] private Sprite christmasIcon = null!;
    [SerializeField] private string christmasTitle = "";
    private Look look;

    public Look CurrentLook => look;
    public override int VisibleParts => 1;
    public string Title => look == Look.Christmas ? christmasTitle : itemProperties.itemName;

    public void Configure(GameObject[] lookModels, MeshRenderer[] lookRenderers, Sprite iconForChristmas,
        string titleForChristmas, Light[] tramLights, HandGrip handGrip)
    {
        Configure(tramLights, handGrip);
        models = lookModels;
        mainRenderers = lookRenderers;
        christmasIcon = iconForChristmas;
        christmasTitle = titleForChristmas;
    }

    // Host only, before the item is spawned.
    internal void ForceLook(Look forced) => look = forced;

    private void EnsureLook()
    {
        if (look == Look.None) look = RollChristmas() ? Look.Christmas : Look.Normal;
    }

    public override void OnNetworkSpawn()
    {
        if (IsServer) EnsureLook();
        base.OnNetworkSpawn();
        int shown = look == Look.Christmas ? 1 : 0;
        for (int i = 0; i < models.Length; i++) models[i].SetActive(i == shown);
        mainObjectRenderer = mainRenderers[shown];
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
