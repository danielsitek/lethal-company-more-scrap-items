using System;
using System.Collections.Generic;
using System.Linq;

namespace Dan.MoreScrapItems;

// Finds the items of one kind in the lists of a ship save.
internal static class SavedSlots
{
    // The game saves a position for every item, but a price only for scrap.
    public static List<(int positionIndex, int valueIndex)> Find(int[] ids, Func<int, bool> isScrap, Func<int, bool> isWanted)
    {
        var slots = new List<(int, int)>();
        int valueIndex = 0;
        for (int i = 0; i < ids.Length; i++)
        {
            if (!isScrap(ids[i])) continue;
            if (isWanted(ids[i])) slots.Add((i, valueIndex));
            valueIndex++;
        }
        return slots;
    }

    // Items dropped from the same spot can share coordinates. Keep each value with its price.
    public static int[] Match<T>(List<(int positionIndex, int valueIndex)> slots, List<T> items,
        Func<T, int, float> distance, Func<T, int, bool> samePrice, Func<T, int> value, int missing) where T : class
    {
        var left = new List<T>(items);
        var values = new int[slots.Count];
        for (int i = 0; i < slots.Count; i++)
        {
            var (positionIndex, valueIndex) = slots[i];
            var match = left.OrderBy(item => distance(item, positionIndex))
                .ThenByDescending(item => samePrice(item, valueIndex))
                .FirstOrDefault();
            values[i] = match == null ? missing : value(match);
            left.Remove(match!);
        }
        return values;
    }
}
