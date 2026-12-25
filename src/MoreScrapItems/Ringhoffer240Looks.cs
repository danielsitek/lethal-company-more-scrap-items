using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace Dan.MoreScrapItems;

// Keeps the look of every Ringhoffer 240 in the ship across saves.
// Version 0.1.0 released this item without a saved value. The game keeps the values of all items in one
// list without IDs, so turning on saveItemVariable would shift the values of other items in those saves.
// The looks therefore live under their own key, in the order in which the save lists the trams.
internal static class Ringhoffer240Looks
{
    private const string Key = "danielsitek.more-scrap-items.Ringhoffer240Looks";
    private static Item tram = null!;
    private static Action<string> logError = null!;
    private static bool loading;
    private static readonly Queue<bool> saved = new();

    public static void Track(Item item, Action<string> errorLog)
    {
        tram = item;
        logError = errorLog;
        On.GameNetworkManager.SaveItemsInShip += SaveItemsInShip;
        On.StartOfRound.LoadShipGrabbableItems += LoadShipGrabbableItems;
    }

    // While the ship loads, each tram takes the next saved look. Trams from saves without looks stay everyday.
    public static bool TryTake(out bool christmas)
    {
        christmas = loading && saved.Count > 0 && saved.Dequeue();
        return loading;
    }

    private static void SaveItemsInShip(On.GameNetworkManager.orig_SaveItemsInShip original, GameNetworkManager manager)
    {
        original(manager);
        // Nothing here may break the game's own save.
        try { SaveLooks(manager.currentSaveFileName); }
        catch (Exception e) { logError("Cannot save the looks of Ringhoffer 240 trams: " + e); }
    }

    private static void LoadShipGrabbableItems(On.StartOfRound.orig_LoadShipGrabbableItems original, StartOfRound round)
    {
        saved.Clear();
        try { LoadLooks(GameNetworkManager.Instance.currentSaveFileName); }
        catch (Exception e) { saved.Clear(); logError("Cannot load the looks of Ringhoffer 240 trams: " + e); }
        loading = true;
        try { original(round); }
        finally { loading = false; saved.Clear(); }
    }

    private static void SaveLooks(string file)
    {
        if (StartOfRound.Instance.isChallengeFile) return;
        var slots = SavedSlots(file);
        if (slots.Count == 0)
        {
            ES3.DeleteKey(Key, file);
            return;
        }
        // Match the game's search and exclusions. Its capacity limit applies before filtering.
        int lastIndex = StartOfRound.Instance.maxShipItemCapacity;
        var trams = UnityEngine.Object.FindObjectsByType<GrabbableObject>(FindObjectsInactive.Exclude, FindObjectsSortMode.None)
            .TakeWhile((_, index) => index <= lastIndex)
            .OfType<Ringhoffer240Prop>()
            .Where(prop => prop.itemProperties == tram && !prop.deactivated && !prop.itemUsedUp)
            .ToList();
        var positions = ES3.Load<Vector3[]>("shipGrabbableItemPos", file);
        var values = ES3.Load<int[]>("shipScrapValues", file);
        var looks = new int[slots.Count];
        for (int i = 0; i < slots.Count; i++)
        {
            // Cars dropped from the same spot can share coordinates. Keep each look with its price.
            var (positionIndex, valueIndex) = slots[i];
            var match = trams.OrderBy(prop => (prop.transform.position - positions[positionIndex]).sqrMagnitude)
                .ThenByDescending(prop => valueIndex < values.Length && prop.scrapValue == values[valueIndex])
                .FirstOrDefault();
            looks[i] = (int)(match == null ? SeasonalTramProp.Look.Normal : match.CurrentLook);
            trams.Remove(match!);
        }
        ES3.Save<int[]>(Key, looks, file);
    }

    private static void LoadLooks(string file)
    {
        if (!ES3.KeyExists(Key, file)) return;
        var looks = ES3.Load<int[]>(Key, file);
        // A different count means the ship was saved in between without this version of the mod.
        if (looks == null || looks.Length != SavedSlots(file).Count) return;
        foreach (int look in looks) saved.Enqueue(look == (int)SeasonalTramProp.Look.Christmas);
    }

    // The game saves a position for every item, but a price only for scrap.
    private static List<(int positionIndex, int valueIndex)> SavedSlots(string file)
    {
        var slots = new List<(int, int)>();
        if (!ES3.KeyExists("shipGrabbableItemIDs", file)) return slots;
        var items = StartOfRound.Instance.allItemsList.itemsList;
        var ids = ES3.Load<int[]>("shipGrabbableItemIDs", file);
        int valueIndex = 0;
        for (int i = 0; i < ids.Length; i++)
        {
            int id = ids[i];
            if (id < 0 || id >= items.Count || items[id] == null || !items[id].isScrap) continue;
            if (items[id] == tram) slots.Add((i, valueIndex));
            valueIndex++;
        }
        return slots;
    }
}
