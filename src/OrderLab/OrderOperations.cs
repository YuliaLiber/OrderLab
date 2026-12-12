using System.Globalization;
using System.Text;

namespace OrderLab;

internal static class OrderOperations
{
    public static void SortByAmount(Order[] orders) =>
        Array.Sort(orders, static (a, b) =>
        {
            int comparison = a.Total.CompareTo(b.Total);
            return comparison != 0 ? comparison : a.Id.CompareTo(b.Id);
        });

    public static void SortByDate(Order[] orders) =>
        Array.Sort(orders, static (a, b) =>
        {
            int comparison = a.DayOffset.CompareTo(b.DayOffset);
            return comparison != 0 ? comparison : a.Id.CompareTo(b.Id);
        });

    public static (long Found, decimal Total) SearchById(Order[] orders, int queryCount)
    {
        var index = new Dictionary<int, Order>(orders.Length);
        foreach (Order order in orders)
            index.Add(order.Id, order);
        long found = 0;
        decimal total = 0m;
        for (int i = 0; i < queryCount; i++)
        {
            int id = (int)(((long)i * 7919 + 17) % ((long)orders.Length * 2)) + 1;
            if (index.TryGetValue(id, out Order order))
            {
                found++;
                total += order.Total;
            }
        }
        return (found, total);
    }

    public static int FilterByStatus(Order[] orders, OrderStatus status)
    {
        int result = 0;
        foreach (Order order in orders)
            if (order.Status == status) result++;
        return result;
    }

    public static Statistics CalculateStatistics(Order[] orders)
    {
        long[] counts = new long[4];
        decimal revenue = 0m;
        long quantity = 0;
        foreach (Order order in orders)
        {
            counts[(int)order.Status]++;
            revenue += order.Total;
            quantity += order.Quantity;
        }
        return new Statistics(orders.Length, quantity, revenue,
            orders.Length == 0 ? 0m : revenue / orders.Length,
            counts[0], counts[1], counts[2], counts[3]);
    }

    public static long ExportCsv(Order[] orders, int exportCount, string path)
    {
        string? folder = Path.GetDirectoryName(Path.GetFullPath(path));
        if (folder is not null)
            Directory.CreateDirectory(folder);
        using (var stream = new FileStream(path, FileMode.Create, FileAccess.Write,
            FileShare.None, 64 * 1024, FileOptions.SequentialScan))
        using (var writer = new StreamWriter(stream, new UTF8Encoding(false)))
        {
            writer.WriteLine("id,customer_id,date,status,quantity,unit_price,total");
            DateTime epoch = new(2025, 1, 1);
            for (int i = 0; i < Math.Min(exportCount, orders.Length); i++)
            {
                Order o = orders[i];
                writer.Write(o.Id.ToString(CultureInfo.InvariantCulture));
                writer.Write(',');
                writer.Write(o.CustomerId.ToString(CultureInfo.InvariantCulture));
                writer.Write(',');
                writer.Write(epoch.AddDays(o.DayOffset).ToString("yyyy-MM-dd", CultureInfo.InvariantCulture));
                writer.Write(',');
                writer.Write(o.Status.ToString());
                writer.Write(',');
                writer.Write(o.Quantity.ToString(CultureInfo.InvariantCulture));
                writer.Write(',');
                writer.Write((o.UnitPriceCents / 100m).ToString("F2", CultureInfo.InvariantCulture));
                writer.Write(',');
                writer.WriteLine(o.Total.ToString("F2", CultureInfo.InvariantCulture));
            }
        }
        return new FileInfo(path).Length;
    }
}

internal readonly record struct Statistics(int Count, long Quantity, decimal Revenue,
    decimal Average, long NewCount, long ProcessingCount, long ShippedCount, long CompletedCount);
