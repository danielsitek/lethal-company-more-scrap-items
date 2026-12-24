namespace Dan.MoreScrapItems;

internal static class Season
{
    // Both months are inclusive; first > last means the season runs over New Year.
    public static bool Contains(int month, int first, int last) =>
        first <= last ? month >= first && month <= last : month >= first || month <= last;
}
