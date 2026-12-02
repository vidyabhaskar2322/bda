$ErrorActionPreference='Continue'
$Root=Split-Path -Parent $PSScriptRoot
Write-Host 'Python / Java / WSL:'
python --version; java -version 2>&1 | Select-Object -First 1; wsl -e bash -lc 'hadoop version 2>&1 | head -1; spark-submit --version 2>&1 | grep version | head -1; hdfs dfsadmin -report'
Write-Host "`nHDFS directory listing:"
wsl -e bash -lc 'hdfs dfs -ls -R /user/disaster_management'
Write-Host "`nSpark output markers:"
wsl -e bash -lc 'for p in /user/disaster_management/processed/cleaned/earthquakes/_SUCCESS /user/disaster_management/analytics/regional_statistics/regional_statistics/_SUCCESS /user/disaster_management/analytics/disaster_trends/disaster_trends/_SUCCESS; do hdfs dfs -test -e "$p" || exit 1; echo "verified $p"; done'
if ($LASTEXITCODE -ne 0) { Write-Error 'Spark output markers are missing.' }
Write-Host "`nLocal data / model / metrics:"
Get-ChildItem (Join-Path $Root 'data/raw'),(Join-Path $Root 'data/sample'),(Join-Path $Root 'ml/models'),(Join-Path $Root 'outputs/metrics') -ErrorAction SilentlyContinue | Select-Object FullName,Length
try { (Invoke-WebRequest 'http://localhost:8501' -TimeoutSec 5).StatusCode } catch { Write-Warning "Dashboard unavailable: $($_.Exception.Message)" }
