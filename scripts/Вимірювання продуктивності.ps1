param(
    [int]$Repetitions = 10,
    [int]$Warmups = 2,
    [int]$Count = 100000,
    [int]$Queries = 50000,
    [int]$ExportCount = 10000,
    [long]$Seed = 2026
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
if ($Repetitions -lt 3 -or $Warmups -lt 0 -or $Count -lt 1 -or $Queries -lt 1 -or $ExportCount -lt 0 -or $ExportCount -gt $Count -or $Seed -lt 0) {
    throw 'Invalid experiment parameters.'
}
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$publishRoot = Join-Path $root 'artifacts\publish'
$reportRoot = Join-Path $root 'artifacts\reports'
New-Item -ItemType Directory -Path $reportRoot -Force | Out-Null
$profiles = @('Framework-dependent', 'Self-contained', 'Single-file', 'ReadyToRun', 'Native-AOT')

function Invoke-Process([string]$Path, [string]$Arguments) {
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = $Path
    $psi.Arguments = $Arguments
    $psi.UseShellExecute = $false
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    $psi.CreateNoWindow = $true
    $timer = [System.Diagnostics.Stopwatch]::StartNew()
    $process = [System.Diagnostics.Process]::Start($psi)
    # OrderLab emits only small amounts of standard output and stderr.
    $stdout = $process.StandardOutput.ReadToEnd()
    $stderr = $process.StandardError.ReadToEnd()
    $process.WaitForExit()
    $timer.Stop()
    if ($process.ExitCode -ne 0) {
        throw ('Process failed: ' + $Path + ' ' + $Arguments + "`n" + $stderr)
    }
    return [pscustomobject]@{ Milliseconds = $timer.Elapsed.TotalMilliseconds; Output = $stdout }
}

function Parse-KeyValues([string]$Value) {
    $dictionary = @{}
    foreach ($line in ($Value -split "`r?`n")) {
        if ($line -match '^([a-z0-9_]+)=(.*)$') { $dictionary[$matches[1]] = $matches[2] }
    }
    return $dictionary
}

$executables = @{}
$sizes = @{}
foreach ($profile in $profiles) {
    $folder = Join-Path $publishRoot $profile
    $app = Join-Path $folder 'OrderLab.exe'
    if (!(Test-Path -LiteralPath $app)) { throw ('Missing published executable: ' + $app) }
    $test = Invoke-Process $app 'selftest'
    if ($test.Output -notmatch 'selftest=passed') { throw ('Selftest failed: ' + $profile) }
    $executables[$profile] = $app
    $sizes[$profile] = [long](Get-ChildItem -LiteralPath $folder -Recurse -File | Measure-Object Length -Sum).Sum
}

$meta = [ordered]@{
    experiment_date = (Get-Date).ToString('yyyy-MM-ddTHH:mm:sszzz')
    operating_system = [System.Environment]::OSVersion.VersionString
    logical_processors = [Environment]::ProcessorCount
    runtime_platform = 'win-x64'
    sdk_version = (& dotnet --version | Out-String).Trim()
    repetitions = $Repetitions
    warmups = $Warmups
    count = $Count
    queries = $Queries
    export_count = $ExportCount
    seed = $Seed
    startup_definition = 'elapsed time for new OrderLab smoke process including launch and shutdown'
    benchmark_definition = 'separate benchmark process; internal durations from Stopwatch'
    note = 'Warm OS cache, sequential processes, rotated configuration order across blocks'
}
try {
    $cpu = Get-CimInstance Win32_Processor | Select-Object -First 1
    $meta['cpu_model'] = $cpu.Name.Trim()
    $cs = Get-CimInstance Win32_ComputerSystem
    $meta['physical_memory_bytes'] = [long]$cs.TotalPhysicalMemory
} catch {
    $meta['hardware_information'] = 'CIM information unavailable; enter hardware specifications manually'
}
$meta | ConvertTo-Json -Depth 5 | Set-Content -Path (Join-Path $reportRoot 'Умови експерименту.json') -Encoding UTF8

$rows = New-Object System.Collections.Generic.List[object]
$reference = $null
$signatureFields = @('count', 'seed', 'queries', 'export_count', 'checksum',
    'sort_amount_first_id', 'sort_amount_last_id', 'sort_date_first_id', 'sort_date_last_id',
    'search_found', 'filter_completed_count', 'search_total', 'revenue', 'average',
    'status_new', 'status_processing', 'status_shipped', 'status_completed', 'csv_bytes')
$fileRoot = Join-Path $reportRoot 'files'
New-Item -ItemType Directory -Path $fileRoot -Force | Out-Null
$csvOutput = Join-Path $reportRoot 'Вимірювання.csv'
if (Test-Path $csvOutput) { Remove-Item -LiteralPath $csvOutput -Force }

# The warmup phase does not contribute to the final CSV.
foreach ($profile in $profiles) {
    $app = $executables[$profile]
    $output = Join-Path $fileRoot ($profile + '.csv')
    $arguments = 'benchmark --count ' + $Count + ' --queries ' + $Queries +
        ' --export-count ' + $ExportCount + ' --seed ' + $Seed + ' --output "' + $output + '"'
    for ($w = 0; $w -lt $Warmups; $w++) {
        $null = Invoke-Process $app 'smoke'
        $null = Invoke-Process $app $arguments
    }
}

# Alternate profile order between blocks to reduce systematic thermal/time-order bias.
for ($run = 1; $run -le $Repetitions; $run++) {
    for ($shift = 0; $shift -lt $profiles.Count; $shift++) {
        $index = ($shift + $run - 1) % $profiles.Count
        $profile = $profiles[$index]
        $app = $executables[$profile]
        $output = Join-Path $fileRoot ($profile + '.csv')
        $arguments = 'benchmark --count ' + $Count + ' --queries ' + $Queries +
            ' --export-count ' + $ExportCount + ' --seed ' + $Seed + ' --output "' + $output + '"'
        $startup = Invoke-Process $app 'smoke'
        $benchmark = Invoke-Process $app $arguments
        $m = Parse-KeyValues $benchmark.Output
        foreach ($required in ($signatureFields + @('generation_ms', 'sort_amount_ms',
                'sort_date_ms', 'search_ms', 'statistics_ms', 'status_filter_ms', 'export_ms',
                'gc_heap_bytes', 'working_set_bytes', 'peak_working_set_bytes'))) {
            if (!$m.ContainsKey($required)) { throw ('Missing metric ' + $required + ': ' + $profile) }
        }
        $signature = ($signatureFields | ForEach-Object { $m[$_] }) -join '|'
        if ($null -eq $reference) { $reference = $signature }
        if ($signature -ne $reference) { throw ('Different calculation results: ' + $profile + ', run ' + $run) }
        $rows.Add([pscustomobject]@{
            profile = $profile; run = $run
            startup_ms = [math]::Round($startup.Milliseconds, 4)
            benchmark_process_ms = [math]::Round($benchmark.Milliseconds, 4)
            generation_ms = $m['generation_ms']; sort_amount_ms = $m['sort_amount_ms']
            sort_date_ms = $m['sort_date_ms']; search_ms = $m['search_ms']
            statistics_ms = $m['statistics_ms']; status_filter_ms = $m['status_filter_ms']
            export_ms = $m['export_ms']; gc_heap_bytes = $m['gc_heap_bytes']
            working_set_bytes = $m['working_set_bytes']; peak_working_set_bytes = $m['peak_working_set_bytes']
            publication_bytes = $sizes[$profile]; checksum = $m['checksum']; csv_bytes = $m['csv_bytes']
            count = $m['count']; seed = $m['seed']
        })
        # Save after every successful iteration so partial measurements are not lost on a later error.
        $rows | Export-Csv -LiteralPath $csvOutput -NoTypeInformation -Encoding UTF8
        Write-Host ($profile + ', repetition ' + $run + ': startup ' + [math]::Round($startup.Milliseconds, 2) + ' ms')
    }
}
Write-Host ('Measurement data saved: ' + $csvOutput)
