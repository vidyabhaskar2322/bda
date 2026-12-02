param([switch]$SkipPythonInstall)
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$Python = (Get-Command python -ErrorAction Stop).Source
Write-Host "Workspace: $Root"
Write-Host "Python: $(& $Python --version 2>&1)"
Write-Host "Java: $(& java -version 2>&1 | Select-Object -First 1)"
if (-not (Get-Command wsl -ErrorAction SilentlyContinue)) { throw 'WSL is required for the configured Hadoop/Spark deployment.' }
$WslInfo = wsl -e bash -lc 'command -v hadoop; hadoop version 2>&1 | head -1; command -v spark-submit; spark-submit --version 2>&1 | grep version | head -1; java -version 2>&1 | head -1'
Write-Host ($WslInfo -join "`n")
if (($WslInfo -join ' ') -notmatch 'Hadoop 3\.' -or ($WslInfo -join ' ') -notmatch 'version 3\.') { throw 'Compatible Hadoop 3 and Spark 3 were not found in WSL.' }
$Venv = Join-Path $Root '.venv'
if (-not (Test-Path (Join-Path $Venv 'Scripts/python.exe'))) { & $Python -m venv $Venv }
$EnvPython = Join-Path $Venv 'Scripts/python.exe'
if (-not $SkipPythonInstall) {
    & $EnvPython -c 'import pandas, numpy, sklearn, joblib, streamlit, plotly, requests, pyarrow' 2>$null
    if ($LASTEXITCODE -ne 0) { & $EnvPython -m pip install -r (Join-Path $Root 'requirements.txt') }
}
Write-Host "Virtual environment: $Venv"
