param(
    [string]$PythonExe = ".\venv\Scripts\python.exe"
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

Write-Host "Limpando build anterior..."
Remove-Item "$ProjectRoot\build\StepShot" -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item "$ProjectRoot\dist\StepShot" -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item "$ProjectRoot\dist\StepShot.exe" -Force -ErrorAction SilentlyContinue

Write-Host "Gerando distribuicao onedir..."
& $PythonExe -m PyInstaller --noconfirm .\StepShot.spec
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller falhou."
}

$distRoot = Join-Path $ProjectRoot "dist\StepShot"
$internalRoot = Join-Path $distRoot "_internal"
$requiredFiles = @(
    "StepShot.exe",
    "_internal\python312.dll",
    "_internal\ffi-8.dll",
    "_internal\libcrypto-3-x64.dll",
    "_internal\libssl-3-x64.dll",
    "_internal\liblzma.dll",
    "_internal\libbz2.dll",
    "_internal\libexpat.dll",
    "_internal\tcl86t.dll",
    "_internal\tk86t.dll",
    "_internal\config\capture_profiles.json",
    "_internal\assets\app_icon.png"
)

Write-Host "Validando artefatos..."
foreach ($relativePath in $requiredFiles) {
    $fullPath = Join-Path $distRoot $relativePath
    if (-not (Test-Path $fullPath)) {
        throw "Artefato ausente: $relativePath"
    }
}

Write-Host "Build concluido em $distRoot"
