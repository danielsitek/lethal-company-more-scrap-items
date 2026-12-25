using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace Dan.MoreScrapItems;

// Keeps one number for every item of a kind in the ship across saves.
// Version 0.1.0 released some items without a saved value. The game keeps the values of all items in one
// list without IDs, so turning on saveItemVariable would shift the values of other items in those saves.
// The numbers therefore live under a key of their own, in the order in which the save lists the items.
internal sealed class ShipItemStore
{
    private readonly string key;
    private readonly string description;
    private readonly int missing;
    private readonly Item item;
    private readonly Func<GrabbableObject, int> read;
    private readonly Action<string> logError;
    private readonly Queue<int> saved = new();
    private bool loading;

    // missing: the value of an item from a save without this key.
    public ShipItemStore(string name, string description, Item item, Func<GrabbableObject, int> read, int missing, Action<string> errorLog)
    {
        key = "danielsitek.more-scrap-items." + name;
        this.description = description;
        this.item = item;
        this.read = read;
        this.missing = missing;
        logError = errorLog;
        On.GameNetworkManager.SaveItemsInShip += SaveItemsInShip;
        On.StartOfRound.LoadShipGrabbableItems += LoadShipGrabbableItems;
    }

    // True while the ship loads; each item then takes the next saved value.
    public bool TryTake(out int value)
    {
        value = loading && saved.Count > 0 ? saved.Dequeue() : missing;
        return loading;
    }

    private void SaveItemsInShip(On.GameNetworkManager.orig_SaveItemsInShip original, GameNetworkManager manager)
    {
        original(manager);
        // Nothing here may break the game's own save.
        try { Save(manager.currentSaveFileName); }
        catch (Exception e) { logError($"Cannot save {description}: " + e); }
    }

    private void LoadShipGrabbableItems(On.StartOfRound.orig_LoadShipGrabbableItems original, StartOfRound round)
    {
        saved.Clear();
        try { Load(GameNetworkManager.Instance.currentSaveFileName); }
        catch (Exception e) { saved.Clear(); logError($"Cannot load {description}: " + e); }
        loading = true;
        try { original(round); }
        finally { loading = false; saved.Clear(); }
    }

    private void Save(string file)
    {
        if (StartOfRound.Instance.isChallengeFile) return;
        var slots = Slots(file);
        if (slots.Count == 0)
        {
            ES3.DeleteKey(key, file);
            return;
        }
        // Match the game's search and exclusions. Its capacity limit applies before filtering.
        int lastIndex = StartOfRound.Instance.maxShipItemCapacity;
        var items = UnityEngine.Object.FindObjectsByType<GrabbableObject>(FindObjectsInactive.Exclude, FindObjectsSortMode.None)
            .TakeWhile((_, index) => index <= lastIndex)
            .Where(prop => prop.itemProperties == item && !prop.deactivated && !prop.itemUsedUp)
            .ToList();
        var positions = ES3.Load<Vector3[]>("shipGrabbableItemPos", file);
        var prices = ES3.Load<int[]>("shipScrapValues", file);
        var values = SavedSlots.Match(slots, items,
            (prop, index) => (prop.transform.position - positions[index]).sqrMagnitude,
            (prop, index) => index < prices.Length && prop.scrapValue == prices[index], read, missing);
        ES3.Save<int[]>(key, values, file);
    }

    private void Load(string file)
    {
        if (!ES3.KeyExists(key, file)) return;
        var values = ES3.Load<int[]>(key, file);
        // A different count means the ship was saved in between without this version of the mod.
        if (values == null || values.Length != Slots(file).Count) return;
        foreach (int value in values) saved.Enqueue(value);
    }

    private List<(int positionIndex, int valueIndex)> Slots(string file)
    {
        if (!ES3.KeyExists("shipGrabbableItemIDs", file)) return new();
        var items = StartOfRound.Instance.allItemsList.itemsList;
        return SavedSlots.Find(ES3.Load<int[]>("shipGrabbableItemIDs", file),
            id => id >= 0 && id < items.Count && items[id] != null && items[id].isScrap, id => items[id] == item);
    }
}
