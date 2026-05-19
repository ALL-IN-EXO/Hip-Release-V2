Param(
  [string]$PythonExe      = "py",          # system python launcher; override with full path if needed
  [string]$CondaEnv       = "",            # use a conda env instead (e.g. "pyqt"); takes priority over -PythonExe
  [string]$AppName        = "HipExoGUI",
  [string]$SourceDir      = "GUI_RL_update",
  [string]$Entry          = "GUI.py",
  [switch]$SkipDepInstall,
  [switch]$FullBuild
)

$ErrorActionPreference = "Stop"

# ── Paths ──────────────────────────────────────────────────────────────────────
$RootDir   = Split-Path -Parent $MyInvocation.MyCommand.Path   # script lives at repo root
$AppDir    = Join-Path $RootDir $SourceDir
$EntryPath = Join-Path $AppDir $Entry

if (!(Test-Path $EntryPath)) { throw "Entry not found: $EntryPath" }

try   { $GitSha = (git -C $RootDir rev-parse --short HEAD).Trim() }
catch { $GitSha = "nogit" }

$Ts         = Get-Date -Format "yyyyMMdd_HHmmss"
$BuildTag   = "${Ts}_${GitSha}"

# All output goes into GUI_Installer\
$OutDir     = Join-Path $RootDir "GUI_Installer"
$VenvDir    = Join-Path $RootDir ".venv-build-gui"
$DistDir    = Join-Path $OutDir  "dist"
$BuildDir   = Join-Path $OutDir  "build"
$SpecPath   = Join-Path $OutDir  "$AppName.spec"
$ReleaseDir = Join-Path $OutDir  "release\$BuildTag"

Write-Host "==> Root dir:  $RootDir"
Write-Host "==> App dir:   $AppDir"
Write-Host "==> Entry:     $EntryPath"
Write-Host "==> App name:  $AppName"
Write-Host "==> Build tag: $BuildTag"

# ── Resolve Python ─────────────────────────────────────────────────────────────
if ($CondaEnv -ne "") {
  $CondaBase = ""
  try { $CondaBase = (& conda info --base 2>$null).Trim() } catch {}
  if (!$CondaBase) { $CondaBase = "$env:USERPROFILE\anaconda3" }
  $CandidatePy = Join-Path $CondaBase "envs\$CondaEnv\python.exe"
  if (Test-Path $CandidatePy) {
    $EffectivePy = $CandidatePy
    Write-Host "==> Using conda env '$CondaEnv': $EffectivePy"
  } else {
    Write-Host "[warn] conda env '$CondaEnv' not found; falling back to venv"
    $CondaEnv = ""
  }
}

if ($CondaEnv -eq "") {
  # venv path (same approach as build_win.ps1)
  if (!(Test-Path $VenvDir)) {
    Write-Host "==> Creating build venv: $VenvDir"
    & $PythonExe -m venv $VenvDir
  }
  $EffectivePy = Join-Path $VenvDir "Scripts\python.exe"
  if (!(Test-Path $EffectivePy)) { throw "venv python not found: $EffectivePy" }
  Write-Host "==> Using venv python: $EffectivePy"
}

# ── Install dependencies ───────────────────────────────────────────────────────
if (!$SkipDepInstall) {
  Write-Host "==> Installing build/runtime dependencies"
  & $EffectivePy -m pip install --upgrade pip setuptools wheel
  & $EffectivePy -m pip install --upgrade pyinstaller pyqt5 pyqtgraph pyserial numpy scipy
}

# ── Ensure output root exists, clean previous artefacts ───────────────────────
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
Write-Host "==> Cleaning previous build folders"
if (Test-Path $DistDir)  { Remove-Item -Recurse -Force $DistDir }
if (Test-Path $BuildDir) { Remove-Item -Recurse -Force $BuildDir }
if (Test-Path $SpecPath) { Remove-Item -Force $SpecPath }

# ── PyInstaller arguments ──────────────────────────────────────────────────────
$env:QT_API = "pyqt5"

$PyArgs = @(
  "--noconfirm",
  "--clean",
  "--windowed",
  "--name",      $AppName,
  "--distpath",  $DistDir,
  "--workpath",  $BuildDir,
  "--specpath",  $OutDir,
  "--paths",     $AppDir,
  "--add-data",  "$AppDir\assets;assets",
  "--add-data",  "$AppDir\_runtime;_runtime",
  "--hidden-import", "gait_analyzer",
  "--collect-submodules", "_runtime"
)

if ($FullBuild) {
  Write-Host "==> Build mode: FULL (collect-all)"
  $PyArgs += @(
    "--collect-all", "PyQt5",
    "--collect-all", "pyqtgraph"
  )
} else {
  Write-Host "==> Build mode: SLIM (default)"
  $PyArgs += @(
    "--collect-all",       "scipy",
    "--hidden-import",     "pyqtgraph",
    "--hidden-import",     "serial",
    "--hidden-import",     "serial.tools.list_ports",
    "--collect-submodules","pyqtgraph",
    "--exclude-module",    "tkinter",
    "--exclude-module",    "_tkinter",
    "--exclude-module",    "PIL.ImageTk",
    "--exclude-module",    "matplotlib",
    "--exclude-module",    "PyQt5.Qt3DAnimation",
    "--exclude-module",    "PyQt5.Qt3DCore",
    "--exclude-module",    "PyQt5.Qt3DExtras",
    "--exclude-module",    "PyQt5.Qt3DInput",
    "--exclude-module",    "PyQt5.Qt3DLogic",
    "--exclude-module",    "PyQt5.Qt3DRender",
    "--exclude-module",    "PyQt5.QtBluetooth",
    "--exclude-module",    "PyQt5.QtChart",
    "--exclude-module",    "PyQt5.QtDataVisualization",
    "--exclude-module",    "PyQt5.QtDesigner",
    "--exclude-module",    "PyQt5.QtHelp",
    "--exclude-module",    "PyQt5.QtLocation",
    "--exclude-module",    "PyQt5.QtMultimedia",
    "--exclude-module",    "PyQt5.QtMultimediaWidgets",
    "--exclude-module",    "PyQt5.QtNetworkAuth",
    "--exclude-module",    "PyQt5.QtNfc",
    "--exclude-module",    "PyQt5.QtPositioning",
    "--exclude-module",    "PyQt5.QtQml",
    "--exclude-module",    "PyQt5.QtQuick",
    "--exclude-module",    "PyQt5.QtQuick3D",
    "--exclude-module",    "PyQt5.QtQuickWidgets",
    "--exclude-module",    "PyQt5.QtRemoteObjects",
    "--exclude-module",    "PyQt5.QtSensors",
    "--exclude-module",    "PyQt5.QtTextToSpeech",
    "--exclude-module",    "PyQt5.QtWebChannel",
    "--exclude-module",    "PyQt5.QtWebSockets",
    "--exclude-module",    "PyQt5.QtXml",
    "--exclude-module",    "PyQt5.QtXmlPatterns",
    "--exclude-module",    "PyQt5.QtWebEngine",
    "--exclude-module",    "PyQt5.QtWebEngineCore",
    "--exclude-module",    "PyQt5.QtWebEngineWidgets"
  )
}

# ── Run PyInstaller ────────────────────────────────────────────────────────────
Write-Host "==> Running PyInstaller"
& $EffectivePy -m PyInstaller @PyArgs $EntryPath
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed (exit $LASTEXITCODE)" }

# ── Verify output ──────────────────────────────────────────────────────────────
$BuiltExeDir = Join-Path $DistDir $AppName
$BuiltExe    = Join-Path $BuiltExeDir "$AppName.exe"
if (!(Test-Path $BuiltExe)) { throw "Build failed: exe not found at $BuiltExe" }

# ── Copy to timestamped release folder + zip ──────────────────────────────────
New-Item -ItemType Directory -Force -Path $ReleaseDir | Out-Null
Write-Host "==> Copying to release folder"
Copy-Item -Recurse -Force $BuiltExeDir $ReleaseDir

$ZipPath = Join-Path $ReleaseDir "${AppName}_win_${BuildTag}.zip"
Write-Host "==> Creating zip: $ZipPath"
Compress-Archive -Path (Join-Path $ReleaseDir $AppName) -DestinationPath $ZipPath -Force

Write-Host ""
Write-Host "Build complete." -ForegroundColor Green
Write-Host "Executable folder : $(Join-Path $ReleaseDir $AppName)"
Write-Host "Zip file          : $ZipPath"
Write-Host ""
Write-Host "To rebuild: pull latest code and run this script again."
