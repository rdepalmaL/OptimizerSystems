$ErrorActionPreference = "Stop"
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\")).Path
$isccCandidates = @(
    (Join-Path ${env:ProgramFiles(x86)} "Inno Setup 6\ISCC.exe"),
    (Join-Path $env:ProgramFiles "Inno Setup 6\ISCC.exe"),
    (Join-Path $env:LOCALAPPDATA "Programs\Inno Setup 6\ISCC.exe")
)
$iscc = $isccCandidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $iscc) {
    throw "Inno Setup não encontrado."
}

$distExe = Join-Path $projectRoot "dist\OptimizerSystems\OptimizerSystems.exe"
$standbyExe = Join-Path $projectRoot "ArquivosOtimizacao\EmptyStandbyList.exe"
if (-not (Test-Path -LiteralPath $distExe)) {
    throw "Executável compilado não encontrado: $distExe"
}
if (-not (Test-Path -LiteralPath $standbyExe)) {
    throw "EmptyStandbyList.exe não encontrado: $standbyExe"
}

& $iscc (Join-Path $PSScriptRoot "OptimizerSystems-1.0.0.0.iss")
if ($LASTEXITCODE -ne 0) {
    throw "O Inno Setup terminou com código $LASTEXITCODE."
}
