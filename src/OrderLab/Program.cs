using System.Diagnostics;
using System.Globalization;

namespace OrderLab;

internal static class Program
{
    private static readonly CultureInfo Invariant = CultureInfo.InvariantCulture;

    public static int Main(string[] args)
    {
        try
        {
            if (args.Length == 0 || args[0] is "help" or "--help" or "-h")
            {
                PrintHelp();
                return 0;
            }
            switch (args[0].ToLowerInvariant())
            {
                case "smoke":
                    Console.WriteLine("ok=true");
                    Console.WriteLine("program=OrderLab");
                    return 0;
                case "selftest":
                    SelfTest();
                    Console.WriteLine("selftest=passed");
                    return 0;
                case "benchmark":
                    Benchmark(ReadOptions(args));
                    return 0;
                default:
                    throw new ArgumentException("Unknown command. Use --help.");
            }
        }
        catch (Exception e) when (e is ArgumentException or IOException or UnauthorizedAccessException or InvalidOperationException)
        {
            Console.Error.WriteLine($"error={e.Message}");
            return 2;
        }
    }

    private static Options ReadOptions(string[] args)
    {
        int count = 100_000;
        int queries = 50_000;
        int exportCount = 10_000;
        ulong seed = 2026;
        string output = Path.Combine(Path.GetTempPath(), "orderlab-export.csv");
        for (int i = 1; i < args.Length; i += 2)
        {
            if (i + 1 >= args.Length)
                throw new ArgumentException($"Missing value after {args[i]}");
            string value = args[i + 1];
            switch (args[i])
            {
                case "--count":
                    if (!int.TryParse(value, NumberStyles.None, Invariant, out count))
                        throw new ArgumentException("Invalid --count");
                    break;
                case "--queries":
                    if (!int.TryParse(value, NumberStyles.None, Invariant, out queries))
                        throw new ArgumentException("Invalid --queries");
                    break;
                case "--export-count":
                    if (!int.TryParse(value, NumberStyles.None, Invariant, out exportCount))
                        throw new ArgumentException("Invalid --export-count");
                    break;
                case "--seed":
                    if (!ulong.TryParse(value, NumberStyles.None, Invariant, out seed))
                        throw new ArgumentException("Invalid --seed");
                    break;
                case "--output":
                    output = value;
                    break;
                default:
                    throw new ArgumentException($"Unknown option: {args[i]}");
            }
        }
        if (count is < 1 or > 2_000_000)
            throw new ArgumentException("--count must be between 1 and 2000000");
        if (queries is < 1 or > 5_000_000)
            throw new ArgumentException("--queries must be between 1 and 5000000");
        if (exportCount < 0 || exportCount > count)
            throw new ArgumentException("--export-count must be between 0 and --count");
        if (string.IsNullOrWhiteSpace(output))
            throw new ArgumentException("--output cannot be empty");
        return new Options(count, queries, exportCount, seed, output);
    }

    private static void Benchmark(Options options)
    {
        long start = Stopwatch.GetTimestamp();
        Order[] orders = OrderGenerator.Create(options.Count, options.Seed);
        double generationMs = Stopwatch.GetElapsedTime(start).TotalMilliseconds;

        Order[] byAmount = (Order[])orders.Clone();
        Order[] byDate = (Order[])orders.Clone();
        start = Stopwatch.GetTimestamp();
        OrderOperations.SortByAmount(byAmount);
        double sortAmountMs = Stopwatch.GetElapsedTime(start).TotalMilliseconds;
        start = Stopwatch.GetTimestamp();
        OrderOperations.SortByDate(byDate);
        double sortDateMs = Stopwatch.GetElapsedTime(start).TotalMilliseconds;
        start = Stopwatch.GetTimestamp();
        var (found, searchTotal) = OrderOperations.SearchById(orders, options.Queries);
        double searchMs = Stopwatch.GetElapsedTime(start).TotalMilliseconds;
        start = Stopwatch.GetTimestamp();
        int completed = OrderOperations.FilterByStatus(orders, OrderStatus.Completed);
        double filterMs = Stopwatch.GetElapsedTime(start).TotalMilliseconds;
        start = Stopwatch.GetTimestamp();
        Statistics stats = OrderOperations.CalculateStatistics(orders);
        double statisticsMs = Stopwatch.GetElapsedTime(start).TotalMilliseconds;

        string? directory = Path.GetDirectoryName(Path.GetFullPath(options.Output));
        if (directory is not null)
            Directory.CreateDirectory(directory);
        start = Stopwatch.GetTimestamp();
        long fileBytes = OrderOperations.ExportCsv(orders, options.ExportCount, options.Output);
        double exportMs = Stopwatch.GetElapsedTime(start).TotalMilliseconds;

        if (stats.Count != orders.Length || completed != stats.CompletedCount ||
            stats.NewCount + stats.ProcessingCount + stats.ShippedCount + stats.CompletedCount != orders.Length)
            throw new InvalidOperationException("Statistics consistency check failed.");
        string checksum = Fingerprint.OfOrders(orders);
        using Process process = Process.GetCurrentProcess();
        process.Refresh();
        Write("count", options.Count);
        Write("seed", options.Seed);
        Write("queries", options.Queries);
        Write("export_count", options.ExportCount);
        Write("checksum", checksum);
        Write("sort_amount_first_id", byAmount[0].Id);
        Write("sort_amount_last_id", byAmount[^1].Id);
        Write("sort_date_first_id", byDate[0].Id);
        Write("sort_date_last_id", byDate[^1].Id);
        Write("filter_completed_count", completed);
        Write("search_found", found);
        Write("search_total", searchTotal.ToString("F2", Invariant));
        Write("revenue", stats.Revenue.ToString("F2", Invariant));
        Write("average", stats.Average.ToString("F2", Invariant));
        Write("status_new", stats.NewCount);
        Write("status_processing", stats.ProcessingCount);
        Write("status_shipped", stats.ShippedCount);
        Write("status_completed", stats.CompletedCount);
        Write("csv_bytes", fileBytes);
        Write("generation_ms", generationMs);
        Write("sort_amount_ms", sortAmountMs);
        Write("sort_date_ms", sortDateMs);
        Write("search_ms", searchMs);
        Write("status_filter_ms", filterMs);
        Write("statistics_ms", statisticsMs);
        Write("export_ms", exportMs);
        Write("gc_heap_bytes", GC.GetTotalMemory(false));
        Write("working_set_bytes", process.WorkingSet64);
        Write("peak_working_set_bytes", process.PeakWorkingSet64);
    }

    private static void SelfTest()
    {
        Order[] first = OrderGenerator.Create(257, 42);
        Order[] second = OrderGenerator.Create(257, 42);
        if (Fingerprint.OfOrders(first) != Fingerprint.OfOrders(second))
            throw new InvalidOperationException("Generator is not deterministic.");
        for (int i = 0; i < first.Length; i++)
            if (first[i] != second[i] || first[i].Id != i + 1)
                throw new InvalidOperationException("Order data mismatch.");
        Statistics stats = OrderOperations.CalculateStatistics(first);
        if (stats.Count != first.Length || OrderOperations.FilterByStatus(first, OrderStatus.Completed) != stats.CompletedCount ||
            stats.NewCount + stats.ProcessingCount + stats.ShippedCount + stats.CompletedCount != first.Length)
            throw new InvalidOperationException("Invalid status counts.");
        var amount = (Order[])first.Clone();
        OrderOperations.SortByAmount(amount);
        for (int i = 1; i < amount.Length; i++)
            if (amount[i - 1].Total > amount[i].Total)
                throw new InvalidOperationException("Amount sorting failed.");
        var date = (Order[])first.Clone();
        OrderOperations.SortByDate(date);
        for (int i = 1; i < date.Length; i++)
            if (date[i - 1].DayOffset > date[i].DayOffset)
                throw new InvalidOperationException("Date sorting failed.");
        var (found, total) = OrderOperations.SearchById(first, 100);
        if (found is <= 0 or > 100 || total <= 0m)
            throw new InvalidOperationException("ID search failed.");
        string temp = Path.Combine(Path.GetTempPath(), "orderlab-selftest-" + Guid.NewGuid().ToString("N") + ".csv");
        try
        {
            OrderOperations.ExportCsv(first, 12, temp);
            string[] lines = File.ReadAllLines(temp);
            if (lines.Length != 13 || !lines[0].StartsWith("id,", StringComparison.Ordinal))
                throw new InvalidOperationException("CSV export failed.");
        }
        finally
        {
            if (File.Exists(temp)) File.Delete(temp);
        }
    }

    private static void Write(string key, object value)
    {
        string result = value is double d ? d.ToString("F4", Invariant)
            : Convert.ToString(value, Invariant) ?? string.Empty;
        Console.WriteLine($"{key}={result}");
    }

    private static void PrintHelp()
    {
        Console.WriteLine("OrderLab – модель обробки замовлень інтернет-магазину");
        Console.WriteLine("  OrderLab smoke");
        Console.WriteLine("  OrderLab selftest");
        Console.WriteLine("  OrderLab benchmark [--count 100000] [--queries 50000]");
        Console.WriteLine("      [--export-count 10000] [--seed 2026] [--output path.csv]");
        Console.WriteLine("Результати benchmark: key=value (InvariantCulture).");
    }

    private readonly record struct Options(int Count, int Queries, int ExportCount, ulong Seed, string Output);
}
