param(
    [int]$Repetitions = 10,
    [int]$Warmups = 2,
    [int]$Count = 100000,
    [int]$Queries = 50000,
    [int]$ExportCount = 10000,
    [long]$Seed = 2026
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Set-Location $root
& dotnet --info
if ($LASTEXITCODE -ne 0) { throw '.NET SDK is required.' }
& dotnet run --project '.\src\OrderLab\OrderLab.csproj' -c Release -- selftest
if ($LASTEXITCODE -ne 0) { throw 'Source selftest failed.' }
& (Join-Path $PSScriptRoot 'Публікація 5 способами.ps1') -Rid 'win-x64'
if (!$?) { throw 'Publication failed.' }
& (Join-Path $PSScriptRoot 'Вимірювання продуктивності.ps1') `
    -Repetitions $Repetitions -Warmups $Warmups -Count $Count `
    -Queries $Queries -ExportCount $ExportCount -Seed $Seed
if (!$?) { throw 'Benchmark failed.' }
& python (Join-Path $PSScriptRoot 'Аналіз результатів.py') `
    --input '.\artifacts\reports\Вимірювання.csv' --output '.\artifacts\reports\Підсумок'
if ($LASTEXITCODE -ne 0) { throw 'Python summarizer failed: ensure Python 3 is installed.' }
Write-Host 'Experiment finished. See artifacts/reports.'
