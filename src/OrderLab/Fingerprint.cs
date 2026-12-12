namespace OrderLab;

internal static class Fingerprint
{
    public static string OfOrders(ReadOnlySpan<Order> orders)
    {
        ulong hash = 14695981039346656037UL;
        foreach (Order order in orders)
        {
            Mix(ref hash, (ulong)order.Id);
            Mix(ref hash, (ulong)order.CustomerId);
            Mix(ref hash, (ulong)order.DayOffset);
            Mix(ref hash, (ulong)order.Status);
            Mix(ref hash, (ulong)order.Quantity);
            Mix(ref hash, (ulong)order.UnitPriceCents);
        }
        return hash.ToString("X16", System.Globalization.CultureInfo.InvariantCulture);
    }

    private static void Mix(ref ulong hash, ulong value)
    {
        for (int i = 0; i < 8; i++)
        {
            hash ^= (byte)(value & 255);
            hash = unchecked(hash * 1099511628211UL);
            value >>= 8;
        }
    }
}
