using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace Dan.MoreScrapItems;

// v81 pairs ship prices by distance from the world origin. A held frame or mug has
// different first- and third-person positions, so it can displace several prices on a late join.
internal static class ShipScrapValues
{
    // The int[] contains N original prices, N pairs of low/high network ID words, N counts of sips left
    // (-1 for anything but a mug), then a negative format marker. An unextended array is still valid input.
    private const int Marker = unchecked((int)0xD51C0002);

    internal static void Sync(On.StartOfRound.orig_SyncShipUnlockablesClientRpc original, StartOfRound round,
        int[] suits, bool lights, Vector3[] positions, Vector3[] rotations, bool[] unlocked, int[] stored,
        int[] prices, int[] itemData, int vehicle)
    {
        bool tagged = prices is { Length: >= 5 } && prices.Length % 4 == 1 && prices[prices.Length - 1] == Marker;
        if (prices is { Length: > 0 } && (tagged || round.IsServer))
        {
            var packet = prices;
            // Strip the extra data even if the local object list is incomplete or invalid.
            if (tagged) prices = packet.Take((packet.Length - 1) / 4).ToArray();
            try
            {
                var scrap = UnityEngine.Object.FindObjectsByType<GrabbableObject>(FindObjectsInactive.Exclude, FindObjectsSortMode.None)
                    .Where(item => item.itemProperties.isScrap)
                    .OrderBy(item => Vector3.Distance(item.transform.position, Vector3.zero))
                    .ToArray();
                if (scrap.Length == prices.Length && scrap.All(item => item.IsSpawned))
                {
                    if (tagged) prices = LocalOrder(packet, prices, scrap);
                    else if (scrap.Any(item => item is FrameProp or CoffeeMugProp) && scrap.Select(item => item.scrapValue).SequenceEqual(prices))
                        prices = WithIds(prices, scrap);
                }
            }
            catch (Exception e)
            {
                Debug.LogWarning("More Scrap Items: using the original ship price order. " + e);
            }
        }
        original(round, suits, lights, positions, rotations, unlocked, stored, prices, itemData, vehicle);
    }

    private static int[] WithIds(int[] prices, GrabbableObject[] scrap)
    {
        var packet = new int[prices.Length * 4 + 1];
        prices.CopyTo(packet, 0);
        for (int i = 0; i < scrap.Length; i++)
        {
            ulong id = scrap[i].NetworkObjectId;
            packet[prices.Length + 2 * i] = (int)id;
            packet[prices.Length + 2 * i + 1] = (int)(id >> 32);
            packet[prices.Length * 3 + i] = scrap[i] is CoffeeMugProp mug ? mug.SipsLeft : -1;
        }
        packet[packet.Length - 1] = Marker;
        return packet;
    }

    private static int[] LocalOrder(int[] packet, int[] prices, GrabbableObject[] scrap)
    {
        int count = prices.Length;
        var values = new Dictionary<ulong, (int price, int sips)>(count);
        for (int i = 0; i < count; i++)
        {
            ulong id = (uint)packet[count + 2 * i] | ((ulong)(uint)packet[count + 2 * i + 1] << 32);
            if (!values.TryAdd(id, (prices[i], packet[count * 3 + i]))) return prices;
        }
        var ordered = new int[count];
        for (int i = 0; i < count; i++)
        {
            if (!values.Remove(scrap[i].NetworkObjectId, out var value)) return prices;
            // A player may have drunk while this price was on its way, and hears nothing more about that sip.
            ordered[i] = scrap[i] is CoffeeMugProp mug ? MugCoffee.CatchUp(value.price, value.sips, mug.SipsLeft) : value.price;
        }
        return ordered;
    }
}
