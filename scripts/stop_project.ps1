$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$PidFile = Join-Path $Root 'outputs/streamlit.pid'
if (Test-Path $PidFile) {
    $processId = [int](Get-Content $PidFile)
    $proc = Get-CimInstance Win32_Process -Filter "ProcessId=$processId" -ErrorAction SilentlyContinue
    if ($proc -and $proc.CommandLine -match 'streamlit') { Stop-Process -Id $processId -Force; Remove-Item $PidFile -Force; Write-Host 'Stopped project-owned Streamlit process.' }
    else { Write-Host 'Recorded Streamlit process is no longer running or does not match; left it untouched.' }
} else { Write-Host 'No project-owned Streamlit process is recorded.' }
Write-Host 'HDFS left running so unrelated Hadoop work is not interrupted.'
