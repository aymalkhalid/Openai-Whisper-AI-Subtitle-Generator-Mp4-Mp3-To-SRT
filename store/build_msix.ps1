# Build the Microsoft Store package. See store\README.md.
#
#   .\store\build_msix.ps1              Store package, using store\identity.json
#   .\store\build_msix.ps1 -TestIdentity  Trial package with a throwaway identity
#   Add -SkipAppBuild to repackage the app files from the previous run.

param(
    [switch]$TestIdentity,
    [switch]$SkipAppBuild
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$repoRoot = Split-Path $PSScriptRoot -Parent
$workRoot = Join-Path $repoRoot "build\store"
$appFolder = Join-Path $workRoot "dist\AI-Subtitle-Generator"
# Separate folders, so a Store build leaves the installed trial app alone.
$layout = Join-Path $workRoot $(if ($TestIdentity) { "layout" } else { "store-layout" })
$assetStage = Join-Path $workRoot "asset-stage"
$outputFolder = Join-Path $repoRoot "dist\store"
$sdkVersion = "10.0.26100.9457"

function Invoke-Tool([string]$Tool, [string[]]$Arguments) {
    & $Tool @Arguments | Out-Host
    if ($LASTEXITCODE -ne 0) {
        throw "$(Split-Path $Tool -Leaf) failed with exit code $LASTEXITCODE"
    }
}

function Reset-Folder([string]$Path) {
    if (Test-Path -LiteralPath $Path) {
        Remove-Item -LiteralPath $Path -Recurse -Force
    }
    New-Item -ItemType Directory -Path $Path -Force | Out-Null
}

# Use an installed Windows SDK, or Microsoft's build tools package from NuGet.
function Get-SdkFolder {
    $searchRoots = @(
        (Join-Path ${env:ProgramFiles(x86)} "Windows Kits\10\bin"),
        (Join-Path $workRoot "sdk\bin")
    )
    foreach ($root in $searchRoots) {
        if (-not (Test-Path $root)) { continue }
        $found = Get-ChildItem $root -Directory |
            Where-Object { Test-Path (Join-Path $_.FullName "x64\makeappx.exe") } |
            Sort-Object Name -Descending | Select-Object -First 1
        if ($found) { return Join-Path $found.FullName "x64" }
    }

    Write-Host "Windows SDK not found. Downloading Microsoft.Windows.SDK.BuildTools..." -ForegroundColor Yellow
    Reset-Folder (Join-Path $workRoot "sdk")
    $archive = Join-Path $workRoot "sdk\buildtools.zip"
    $id = "microsoft.windows.sdk.buildtools"
    $previousPreference = $ProgressPreference
    $ProgressPreference = "SilentlyContinue"
    try {
        Invoke-WebRequest -UseBasicParsing -OutFile $archive `
            -Uri "https://api.nuget.org/v3-flatcontainer/$id/$sdkVersion/$id.$sdkVersion.nupkg"
        Expand-Archive -LiteralPath $archive -DestinationPath (Join-Path $workRoot "sdk")
    } finally {
        $ProgressPreference = $previousPreference
    }
    $tool = Get-ChildItem (Join-Path $workRoot "sdk\bin") -Recurse -Filter makeappx.exe |
        Where-Object { $_.Directory.Name -eq "x64" } | Select-Object -First 1
    if (-not $tool) { throw "makeappx.exe was not found in the downloaded build tools" }
    $signature = Get-AuthenticodeSignature $tool.FullName
    if ($signature.Status -ne "Valid" -or $signature.SignerCertificate.Subject -notmatch "O=Microsoft Corporation") {
        throw "The downloaded makeappx.exe is not signed by Microsoft"
    }
    return $tool.Directory.FullName
}

if ($TestIdentity) {
    # Installed by registering the unpacked folder, which needs Developer Mode.
    $identity = [pscustomobject]@{
        IdentityName = "AISubtitleGenerator.LocalTest"
        Publisher = "CN=LocalTest"
        PublisherDisplayName = "Local test"
        DisplayName = "AI Subtitle Generator (test)"
        Version = "1.1.0.0"
    }
} else {
    $identity = Get-Content (Join-Path $PSScriptRoot "identity.json") -Raw -Encoding UTF8 | ConvertFrom-Json
    foreach ($field in "IdentityName", "Publisher", "PublisherDisplayName") {
        if ($identity.$field -like "PASTE*") {
            throw "Fill in $field in store\identity.json first, or use -TestIdentity. See store\README.md."
        }
    }
}
if ($identity.Version -notmatch '^[1-9]\d*\.\d+\.\d+\.0$') {
    throw "Version must look like 1.1.0.0. The Store reserves the last number, so it must be 0."
}

New-Item -ItemType Directory -Path $workRoot, $outputFolder -Force | Out-Null

if (-not $SkipAppBuild) {
    $python = Join-Path $repoRoot "venv\Scripts\python.exe"
    if (-not (Test-Path $python)) { throw "Missing $python. Create the project environment first." }
    $env:AI_SUBTITLE_GENERATOR_ONEDIR = "1"
    Push-Location $repoRoot
    try {
        Invoke-Tool $python @(
            "-m", "PyInstaller", "AI-Subtitle-Generator.spec", "--noconfirm", "--clean",
            "--distpath", "build\store\dist", "--workpath", "build\store\work"
        )
    } finally {
        Pop-Location
        Remove-Item Env:AI_SUBTITLE_GENERATOR_ONEDIR
    }
}
if (-not (Test-Path (Join-Path $appFolder "AI-Subtitle-Generator.exe"))) {
    throw "App files are missing from $appFolder. Run again without -SkipAppBuild."
}

$sdk = Get-SdkFolder
Write-Host "Using Windows SDK tools: $sdk" -ForegroundColor Yellow

Reset-Folder $layout
Copy-Item (Join-Path $appFolder "*") $layout -Recurse
Copy-Item (Join-Path $repoRoot "LICENSE") $layout
Copy-Item (Join-Path $PSScriptRoot "THIRD_PARTY_NOTICES.md") $layout
Copy-Item (Join-Path $repoRoot "vendor\ffmpeg\LICENSE") (Join-Path $layout "FFMPEG_LICENSE_GPLv3.txt")

$manifest = Get-Content (Join-Path $PSScriptRoot "AppxManifest.template.xml") -Raw -Encoding UTF8
foreach ($field in "IdentityName", "Publisher", "PublisherDisplayName", "DisplayName", "Version") {
    $manifest = $manifest.Replace("{{$field}}", [Security.SecurityElement]::Escape($identity.$field))
}
$manifestPath = Join-Path $layout "AppxManifest.xml"
[IO.File]::WriteAllText($manifestPath, $manifest)

# Index the icons on their own so the resource file does not list every app file.
Reset-Folder $assetStage
Copy-Item (Join-Path $PSScriptRoot "assets") (Join-Path $assetStage "Assets") -Recurse
Copy-Item (Join-Path $assetStage "Assets") $layout -Recurse
$priConfig = Join-Path $workRoot "priconfig.xml"
Invoke-Tool (Join-Path $sdk "makepri.exe") @("createconfig", "/cf", $priConfig, "/dq", "en-US", "/o")
# Without this element all icon sizes stay in one resources.pri.
[xml]$config = Get-Content $priConfig -Raw
$packaging = $config.SelectSingleNode("/resources/packaging")
if ($packaging) {
    $packaging.ParentNode.RemoveChild($packaging) | Out-Null
    $config.Save($priConfig)
}
Invoke-Tool (Join-Path $sdk "makepri.exe") @(
    "new", "/pr", $assetStage, "/cf", $priConfig, "/mn", $manifestPath,
    "/of", (Join-Path $layout "resources.pri"), "/o"
)

$suffix = if ($TestIdentity) { "_TEST" } else { "" }
$package = Join-Path $outputFolder "AI-Subtitle-Generator_$($identity.Version)_x64$suffix.msix"
Invoke-Tool (Join-Path $sdk "makeappx.exe") @("pack", "/d", $layout, "/p", $package, "/o")

$hash = (Get-FileHash $package -Algorithm SHA256).Hash
Write-Host "BUILD SUCCESSFUL" -ForegroundColor Green
Write-Host "Package: $package ($([math]::Round((Get-Item $package).Length / 1MB)) MB)" -ForegroundColor Cyan
Write-Host "SHA-256: $hash"
