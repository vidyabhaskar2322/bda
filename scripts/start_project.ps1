param([switch]$Offline)
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
& (Join-Path $PSScriptRoot 'setup.ps1')
& (Join-Path $PSScriptRoot 'start_hadoop.ps1')
$Py = Join-Path $Root '.venv/Scripts/python.exe'
$Data = Join-Path $Root 'data/raw/usgs_earthquakes.csv'
if (-not (Test-Path $Data)) {
    if ($Offline) { $Data = Join-Path $Root 'data/sample/usgs_earthquakes.csv'; if (-not (Test-Path $Data)) { throw 'Offline sample dataset is missing.' } }
    else { & $Py (Join-Path $Root 'spark/ingestion.py') --output $Data --start 2018-01-01 --min-magnitude 2.5; if ($LASTEXITCODE -ne 0) { throw 'USGS ingestion failed.' } }
}
$WslRoot = (wsl -e wslpath -a ($Root -replace '\\','/')).Trim()
$WslData = "$WslRoot/data/raw/usgs_earthquakes.csv"
if ($Offline) { $WslData = "$WslRoot/data/sample/usgs_earthquakes.csv" }
$WslPath = $WslData.Replace("'", "'\''")
wsl -e bash -lc "hdfs dfs -mkdir -p /user/disaster_management/raw/earthquakes /user/disaster_management/raw/rainfall /user/disaster_management/raw/cyclones /user/disaster_management/raw/floods /user/disaster_management/processed/cleaned /user/disaster_management/processed/transformed /user/disaster_management/analytics/regional_statistics /user/disaster_management/analytics/disaster_trends /user/disaster_management/models /user/disaster_management/results; hdfs dfs -put -f '$WslPath' /user/disaster_management/raw/earthquakes/usgs_earthquakes.csv"
if ($LASTEXITCODE -ne 0) { throw 'Uploading input data to HDFS failed.' }
$Pipeline = "$WslRoot/spark/pipeline.py"
$LocalOutput = "file://$WslRoot/data/processed/spark"
wsl -e bash -lc "export PYSPARK_PYTHON=python3; spark-submit '$Pipeline' --input hdfs://localhost:9000/user/disaster_management/raw/earthquakes/usgs_earthquakes.csv --output hdfs://localhost:9000/user/disaster_management --local-output '$LocalOutput'"
if ($LASTEXITCODE -ne 0) { throw 'Spark pipeline failed; inspect the Spark output above.' }
& (Join-Path $PSScriptRoot 'stop_project.ps1')
& $Py (Join-Path $Root 'ml/train.py') --data $Data
if ($LASTEXITCODE -ne 0) { throw 'ML training failed.' }
$status = @{ last_run_utc = [DateTime]::UtcNow.ToString('o'); source = 'USGS FDSN Event Web Service'; dataset = [IO.Path]::GetRelativePath($Root,$Data); records = (Import-Csv $Data | Measure-Object).Count; hdfs = 'hdfs://localhost:9000/user/disaster_management'; hdfs_verified = $true; spark = 'completed' } | ConvertTo-Json
$status | Set-Content (Join-Path $Root 'outputs/metrics/pipeline_status.json') -Encoding utf8
$Streamlit = Join-Path $Root '.venv/Scripts/streamlit.exe'
$listen = Get-NetTCPConnection -LocalPort 8501 -State Listen -ErrorAction SilentlyContinue
if (-not $listen) {
    $outLog=Join-Path $Root 'outputs/streamlit.log'; $errLog=Join-Path $Root 'outputs/streamlit-error.log'
    $proc=Start-Process -FilePath $Streamlit -ArgumentList @('run',(Join-Path $Root 'dashboard/app.py'),'--server.address','127.0.0.1','--server.port','8501','--browser.gatherUsageStats','false') -WorkingDirectory $Root -PassThru -WindowStyle Hidden -RedirectStandardOutput $outLog -RedirectStandardError $errLog
    Set-Content (Join-Path $Root 'outputs/streamlit.pid') $proc.Id
    for ($i=0; $i -lt 30 -and -not (Get-NetTCPConnection -LocalPort 8501 -State Listen -ErrorAction SilentlyContinue); $i++) { Start-Sleep 1 }
}
if (-not (Get-NetTCPConnection -LocalPort 8501 -State Listen -ErrorAction SilentlyContinue)) { throw 'Streamlit did not become available; inspect outputs/streamlit-error.log.' }
Start-Process 'http://localhost:8501'
Write-Host 'Project is ready: http://localhost:8501'
