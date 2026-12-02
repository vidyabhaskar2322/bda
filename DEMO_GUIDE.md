# Faculty Demonstration Guide

## 1. Start the application

In PowerShell, from the project root:

```powershell
.\scripts\start_project.ps1
```

Allow the first run to install Python packages and retrieve the USGS catalog. The script prints Spark record counts and model evaluation metrics, then opens `http://localhost:8501`.

## 2. Demonstrate Hadoop HDFS

```powershell
wsl -e bash -lc 'hdfs dfs -ls -R /user/disaster_management'
wsl -e bash -lc 'hdfs dfs -du -h /user/disaster_management'
wsl -e bash -lc 'hdfs dfsadmin -report'
```

Show the uploaded raw USGS CSV and the cleaned Parquet and aggregate output directories. This environment is a single local DataNode with replication 1.

## 3. Demonstrate Spark

The end-to-end launch runs `spark-submit` and displays SparkSession version, input schema, before/after record counts, output paths, and sample aggregates. To rerun only Spark after startup:

```powershell
$root = (Get-Location).Path.Replace('\','/')
$wslRoot = (wsl -e wslpath -a $root).Trim()
$localOutput = "file://$wslRoot/data/processed/spark"
wsl -e bash -lc "spark-submit '$wslRoot/spark/pipeline.py' --input hdfs://localhost:9000/user/disaster_management/raw/earthquakes/usgs_earthquakes.csv --output hdfs://localhost:9000/user/disaster_management --local-output '$localOutput'"
```

The pipeline writes cleaned Parquet to `/user/disaster_management/processed/cleaned/earthquakes`, regional counts to `/user/disaster_management/analytics/regional_statistics/regional_statistics`, and month/year counts to `/user/disaster_management/analytics/disaster_trends/disaster_trends`.

## 4. Demonstrate ML

```powershell
.\.venv\Scripts\python.exe .\ml\train.py --data .\data\raw\usgs_earthquakes.csv
Get-Content .\outputs\metrics\model_metrics.json
```

The target is an observed magnitude band. Features deliberately exclude magnitude, felt reports, tsunami flags, and alert values to avoid direct target/post-event leakage. A geographic-cell holdout is used. The metrics measure severity classification for earthquake records; they do not measure the ability to predict earthquake occurrence. The dashboard's model score is uncalibrated.

## 5. Demonstrate dashboard

Visit [http://localhost:8501](http://localhost:8501). Try Overview, Disaster analytics, Geographical analysis, Risk estimate, Model performance, and Data management. The app states that flood, cyclone, rainfall, and temperature source data are not loaded in this release.

## 6. Verify / stop

```powershell
.\scripts\verify_setup.ps1
.\scripts\stop_project.ps1
```

Stopping the project terminates only the Streamlit process recorded by its launcher. It leaves shared Hadoop daemons running.
