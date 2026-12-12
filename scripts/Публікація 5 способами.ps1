param(
    [string]$Rid = "win-x64"
)

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$project = Join-Path $root 'src\OrderLab\OrderLab.csproj'
$publishRoot = Join-Path $root 'artifacts\publish'
New-Item -ItemType Directory -Path $publishRoot -Force | Out-Null

$profiles = @(
    @{ Name='Framework-dependent'; Self='false'; Single='false'; R2R='false'; AOT='false' },
    @{ Name='Self-contained';       Self='true';  Single='false'; R2R='false'; AOT='false' },
    @{ Name='Single-file';          Self='true';  Single='true';  R2R='false'; AOT='false' },
    @{ Name='ReadyToRun';           Self='true';  Single='false'; R2R='true';  AOT='false' },
    @{ Name='Native-AOT';           Self='true';  Single='false'; R2R='false'; AOT='true' }
)

& dotnet --version
if ($LASTEXITCODE -ne 0) { throw 'Install .NET 10 SDK before publishing.' }
foreach ($p in $profiles) {
    $dest = Join-Path $publishRoot $p.Name
    if (Test-Path $dest) { Remove-Item -LiteralPath $dest -Recurse -Force }
    New-Item -ItemType Directory -Path $dest -Force | Out-Null
    Write-Host ('Publishing ' + $p.Name)
    $publishArgs = @('publish', $project, '-c', 'Release', '-r', $Rid,
        '--self-contained', $p.Self, '-o', $dest,
        ('-p:PublishSingleFile=' + $p.Single),
        ('-p:PublishReadyToRun=' + $p.R2R),
        ('-p:PublishAot=' + $p.AOT),
        '-p:DebugType=None', '-p:DebugSymbols=false')
    if ($p.Single -eq 'true') {
        $publishArgs += '-p:IncludeNativeLibrariesForSelfExtract=true'
    }
    if ($p.AOT -eq 'false') {
        $publishArgs += '-p:PublishTrimmed=false'
    }
    & dotnet @publishArgs
    if ($LASTEXITCODE -ne 0) { throw ('Publication failed: ' + $p.Name) }
}
Write-Host ('Published configurations: ' + $publishRoot)
Write-Host 'Native AOT on Windows requires installed MSVC C++ build tools.'
