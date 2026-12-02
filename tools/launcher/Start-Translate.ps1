param(
    [switch]$ForceSetup,
    [switch]$SetupOnly
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
Set-Location $root
$stateDir = Join-Path $root '.launcher'
$stateFile = Join-Path $stateDir 'setup-uv.json'
$mainPy = Join-Path $root '.venv\Scripts\python.exe'
$viPy = Join-Path $root '.venv-vietocr\Scripts\python.exe'
$uvExe = Join-Path $stateDir 'bin\uv.exe'
$versionTag = 'uv-launcher-v1'
$uvVersion = '0.13.10'

function Invoke-Checked([string]$Executable, [string[]]$Arguments, [string]$FailureMessage) {
    & $Executable @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$FailureMessage (exit code $LASTEXITCODE)" }
}

function Get-RequirementsHashes {
    $files = @(
        Get-ChildItem -LiteralPath $root -Filter 'requirements*.txt' -File
        $requirementsDir = Join-Path $root 'requirements'
        if (Test-Path -LiteralPath $requirementsDir -PathType Container) {
            Get-ChildItem -LiteralPath $requirementsDir -Filter '*.txt' -File -Recurse
        }
    )
    if ($files.Count -eq 0) { throw 'Missing requirements files in project root.' }
    $results = @{}
    foreach ($file in $files) {
        $relative = $file.FullName.Substring($root.Length + 1).Replace('\', '/')
        $results[$relative] = (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
    }
    return $results
}

function Test-StateCurrent($State, [hashtable]$CurrentHashes) {
    if ($State.version -ne $versionTag -or $null -eq $State.requirements) { return $false }
    $properties = @($State.requirements.PSObject.Properties)
    if ($properties.Count -ne $CurrentHashes.Count) { return $false }
    foreach ($key in $CurrentHashes.Keys) {
        $entry = $State.requirements.PSObject.Properties[$key]
        if ($null -eq $entry -or $entry.Value -ne $CurrentHashes[$key]) { return $false }
    }
    return $true
}

function Get-LocalUv {
    if (Test-Path -LiteralPath $uvExe -PathType Leaf) { return $uvExe }
    if (-not [Environment]::Is64BitOperatingSystem -or $env:PROCESSOR_ARCHITECTURE -eq 'ARM64') {
        throw 'This launcher supports Windows x64 only. ARM64/x86 needs another uv binary.'
    }

    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $uvExe) | Out-Null
    $baseUrl = "https://releases.astral.sh/github/uv/releases/download/$uvVersion"
    $asset = 'uv-x86_64-pc-windows-msvc.zip'
    $workDir = Join-Path $stateDir ('uv-download-' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Force -Path $workDir | Out-Null
    $zipPath = Join-Path $workDir $asset
    $checksumPath = "$zipPath.sha256"
    $extractDir = Join-Path $workDir 'unpacked'

    try {
        Write-Host "[UV] Downloading official uv $uvVersion (Python is NOT required)..." -ForegroundColor Cyan
        Invoke-WebRequest -UseBasicParsing -Uri "$baseUrl/$asset" -OutFile $zipPath
        Invoke-WebRequest -UseBasicParsing -Uri "$baseUrl/$asset.sha256" -OutFile $checksumPath
        $checksumText = Get-Content -LiteralPath $checksumPath -Raw
        $match = [regex]::Match($checksumText, '(?i)\b[0-9a-f]{64}\b')
        if (-not $match.Success) { throw 'Could not read uv SHA256 checksum.' }
        $expectedHash = $match.Value.ToLowerInvariant()
        $actualHash = (Get-FileHash -LiteralPath $zipPath -Algorithm SHA256).Hash.ToLowerInvariant()
        if ($actualHash -ne $expectedHash) { throw 'uv download checksum mismatch. Installation stopped.' }
        Expand-Archive -LiteralPath $zipPath -DestinationPath $extractDir
        $downloadedExe = Get-ChildItem -LiteralPath $extractDir -Filter 'uv.exe' -File -Recurse | Select-Object -First 1
        if ($null -eq $downloadedExe) { throw 'uv.exe not found inside verified archive.' }
        Copy-Item -LiteralPath $downloadedExe.FullName -Destination $uvExe
        Write-Host '[UV] Download verified with SHA256.' -ForegroundColor Green
    } finally {
        if (Test-Path -LiteralPath $workDir) { Remove-Item -LiteralPath $workDir -Force -Recurse }
    }
    return $uvExe
}

function Assert-Python311([string]$PythonExe, [string]$Label) {
    if (-not (Test-Path -LiteralPath $PythonExe -PathType Leaf)) { return }
    Invoke-Checked $PythonExe @('-c', 'import sys; assert sys.version_info[:2] == (3, 11), sys.version') "$Label must be Python 3.11. Existing environment was not deleted."
}

function New-EnvironmentIfMissing([string]$UvPath, [string]$EnvironmentPath, [string]$PythonPath, [string]$Label) {
    if (Test-Path -LiteralPath $PythonPath -PathType Leaf) {
        Assert-Python311 $PythonPath $Label
        Write-Host "[SETUP] Reusing $Label."
        return
    }
    if (Test-Path -LiteralPath $EnvironmentPath) {
        throw "$Label folder exists but Python is missing. Rename that folder manually to preserve data, then retry: $EnvironmentPath"
    }
    Write-Host "[SETUP] Creating $Label with Python 3.11 (uv will download Python if needed)..."
    Invoke-Checked $UvPath @('venv', '--python', '3.11', $EnvironmentPath) "Could not create $Label."
    Assert-Python311 $PythonPath $Label
}

function Ensure-Gitignore {
    $ignoreFile = Join-Path $root '.gitignore'
    if (-not (Test-Path -LiteralPath $ignoreFile -PathType Leaf)) { return }
    $contents = Get-Content -LiteralPath $ignoreFile -Raw
    if ($contents -notmatch '(?m)^\s*\.launcher/?\s*$') {
        Add-Content -LiteralPath $ignoreFile -Encoding Ascii -Value "`n# Local launcher state and downloaded uv executable`n.launcher/"
    }
}

function Setup-App([hashtable]$RequirementsHashes) {
    foreach ($name in @('requirements.txt', 'requirements-vietocr.txt')) {
        if (-not (Test-Path -LiteralPath (Join-Path $root $name) -PathType Leaf)) {
            throw "Missing $name. Place launcher files in project ROOT alongside src/."
        }
    }
    if ($root.Length -gt 85) {
        Write-Warning 'Project path is long. Prefer C:\TP to avoid Windows PySide6 MAX_PATH errors.'
    }
    Write-Host '[SETUP] Initial setup or requirements changed. Internet connection is needed.' -ForegroundColor Cyan
    $uvPath = Get-LocalUv
    Invoke-Checked $uvPath @('--version') 'uv executable failed to run.'

    New-EnvironmentIfMissing $uvPath (Join-Path $root '.venv') $mainPy '.venv'
    New-EnvironmentIfMissing $uvPath (Join-Path $root '.venv-vietocr') $viPy '.venv-vietocr'

    Write-Host '[SETUP] Installing main UI + Backend + English OCR requirements...'
    Invoke-Checked $uvPath @('pip', 'install', '--python', $mainPy, '-r', (Join-Path $root 'requirements.txt')) 'Could not install main requirements.'
    Write-Host '[SETUP] Installing Vietnamese OCR + CPU PyTorch requirements...'
    Invoke-Checked $uvPath @('pip', 'install', '--python', $viPy, '--torch-backend', 'cpu', '-r', (Join-Path $root 'requirements-vietocr.txt')) 'Could not install VietOCR requirements.'

    Write-Host '[SETUP] Verifying main Python packages...'
    Invoke-Checked $mainPy @('-c', 'import PySide6, requests, dotenv, rapidocr, fitz, docx') 'Main Python dependencies failed verification.'
    Write-Host '[SETUP] Verifying Vietnamese OCR Python packages...'
    Invoke-Checked $viPy @('-c', 'import torch, torchvision, vietocr, rapidocr, PIL') 'Vietnamese OCR dependencies failed verification.'

    $configFile = Join-Path $root '.env'
    $exampleFile = Join-Path $root '.env.example'
    if (-not (Test-Path -LiteralPath $configFile) -and (Test-Path -LiteralPath $exampleFile)) {
        Copy-Item -LiteralPath $exampleFile -Destination $configFile
        Write-Warning 'Created .env from .env.example. Enter your Azure API key locally; do not commit .env.'
    }

    Ensure-Gitignore
    # Write state LAST: a failed installation cannot be mistaken for a successful setup.
    @{ version = $versionTag; requirements = $RequirementsHashes } |
        ConvertTo-Json -Compress -Depth 5 |
        Set-Content -LiteralPath $stateFile -Encoding Ascii

    try {
        & (Join-Path $PSScriptRoot 'Create-Desktop-Shortcut.ps1') -Root $root
    } catch {
        Write-Warning "Could not create Desktop shortcut: $_"
    }
    Write-Host '[SETUP] Ready. Future clicks open the app without a terminal.' -ForegroundColor Green
}

try {
    New-Item -ItemType Directory -Force -Path $stateDir | Out-Null
    $currentHashes = Get-RequirementsHashes
    $ready = $false
    if (-not $ForceSetup -and (Test-Path -LiteralPath $stateFile) -and
        (Test-Path -LiteralPath $mainPy) -and (Test-Path -LiteralPath $viPy)) {
        try {
            $state = Get-Content -LiteralPath $stateFile -Raw | ConvertFrom-Json
            $ready = Test-StateCurrent $state $currentHashes
        } catch { $ready = $false }
    }
    if (-not $ready) { Setup-App $currentHashes }
    if (-not $SetupOnly) {
        Write-Host '[APP] Launching TNT Translate...'
        Invoke-Checked $mainPy @('-m', 'src.main') 'Application exited with an error.'
    }
    exit 0
} catch {
    Write-Host "[ERROR] $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}
