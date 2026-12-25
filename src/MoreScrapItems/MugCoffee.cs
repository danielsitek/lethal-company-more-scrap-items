using System;

namespace Dan.MoreScrapItems;

// What the coffee left in a mug means for its price, and how its surface lies in the mug.
// Plain maths without Unity calls. Heights are metres above the middle of the mug, along its axis.
public static class MugCoffee
{
    public const int FullSips = 5;
    public const float Radius = .084f;          // of the inside wall and of the coffee disc
    public const float Edge = .001f;            // the disc is modelled with its edge raised this much
    private const float Top = .1045f;           // highest edge at Radius; Widening takes the coffee on, close to the lip
    private const float Floor = -.088f;         // lowest edge of a tilted surface
    private const float Sink = .014f;           // takes the last drop below the inside bottom
    private const float LastSip = 1f / FullSips;

    // Target percentages. Each sip rounds the new price to whole credits.
    public static int Weight(int sips) => 40 + 12 * sips;

    // Integers only, so that every client gets the same price.
    public static int PriceAfterSip(int price, int sipsBefore)
    {
        long before = Weight(sipsBefore), after = Weight(sipsBefore - 1);
        return (int)((2L * price * after + before) / (2 * before));
    }

    // fill: 0-1. slope: tangent of the wanted angle between the surface and the disc at rest.
    // pour: 0-1, how much the mug is being emptied over the side the surface rises to.
    // The surface keeps to the inside of the mug. When poured, it runs up to the lip and leaves the opposite bottom edge.
    public static (float height, float slope) Surface(float level, float fill, float slope, float pour)
    {
        float still = Math.Max(0, Math.Min(level - Floor, Top - level) / Radius);
        float poured = (Top - Floor) / (2 * Radius);
        // During the last sip the rest settles on the bottom instead of vanishing from the lip.
        float rest = Clamp(fill / LastSip, 0, 1);
        slope = Clamp(slope, 0, (still + (poured - still) * pour) * rest);
        float height = Clamp(level, Floor + Radius * slope, Top - Radius * slope);
        return (height - Sink * Clamp(1 - rest / .3f, 0, 1), slope);
    }

    // Above the straight wall the inside opens into the rolled rim. How far the disc has to reach beyond
    // Radius to follow it, on the side where the surface rises.
    public static float Widening(float height, float slope)
    {
        float reach = 0;
        // Reaching further along the slope also takes the edge higher; this settles quickly.
        for (int i = 0; i < 4; i++) reach = Opening(height + slope * (Radius + reach) + Edge);
        return reach;
    }

    private static float Opening(float height)
    {
        const float wall = .1008f, bead = .105f, crest = .1085f;
        if (height <= wall) return 0;
        return height <= bead ? (height - wall) / (bead - wall) * .001f
            : .001f + (Math.Min(height, crest) - bead) / (crest - bead) * .0015f;
    }

    // A lazy spring around the level surface, pushed by the motion of the mug. One axis of the horizontal plane.
    public static void Slosh(ref float lean, ref float speed, float push, float time)
    {
        const float stiffness = 90, damping = 5, limit = .12f, maxStep = 1f / 120f;
        speed += push;
        int steps = Math.Max(1, (int)Math.Ceiling(Math.Min(time, .1f) / maxStep));
        float step = Math.Min(time, .1f) / steps;
        for (int i = 0; i < steps; i++)
        {
            speed += (-stiffness * lean - damping * speed) * step;
            lean += speed * step;
            if (Math.Abs(lean) <= limit) continue;
            lean = Clamp(lean, -limit, limit);
            speed = 0;
        }
    }

    // A price from a time when the mug held more sips than it does now.
    public static int CatchUp(int price, int sipsThen, int sipsNow)
    {
        for (int sips = Math.Min(sipsThen, FullSips); sips > sipsNow; sips--) price = PriceAfterSip(price, sips);
        return price;
    }

    private static float Clamp(float value, float min, float max) => Math.Max(min, Math.Min(max, value));
}
