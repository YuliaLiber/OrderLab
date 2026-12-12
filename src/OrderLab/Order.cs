namespace OrderLab;

internal enum OrderStatus : byte { New, Processing, Shipped, Completed }

internal readonly record struct Order(
    int Id, int CustomerId, int DayOffset, OrderStatus Status,
    int Quantity, int UnitPriceCents)
{
    public decimal Total => Quantity * (UnitPriceCents / 100m);
}
