namespace OrderLab;

internal static class OrderGenerator
{
    public static Order[] Create(int count, ulong seed)
    {
        var orders = new Order[count];
        var random = new StableRandom(seed);
        for (int i = 0; i < count; i++)
            orders[i] = new Order(i + 1, 1 + random.Next(50_000),
                random.Next(730), (OrderStatus)random.Next(4),
                1 + random.Next(8), 100 + random.Next(99_901));
        return orders;
    }
}

internal struct StableRandom
{
    private ulong _state;
    public StableRandom(ulong seed) => _state = seed == 0 ? 0x9E3779B97F4A7C15UL : seed;
    public int Next(int exclusiveUpperBound)
    {
        if (exclusiveUpperBound <= 0)
            throw new ArgumentOutOfRangeException(nameof(exclusiveUpperBound));
        ulong x = _state;
        x ^= x >> 12;
        x ^= x << 25;
        x ^= x >> 27;
        _state = x;
        return (int)((x * 0x2545F4914F6CDD1DUL) % (uint)exclusiveUpperBound);
    }
}
