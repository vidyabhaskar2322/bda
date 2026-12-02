# Disaster Prediction and Management Using Big Data Analytics

An end-to-end academic demonstration built around the existing WSL Hadoop HDFS 3.3.6 and Apache Spark 3.5.8 installations, a USGS catalog ingestion job, a PySpark cleaning and aggregation pipeline, a scikit-learn severity classifier, and a Streamlit dashboard.

## Data and scope

The default real dataset is the [USGS FDSN Earthquake Catalog](https://earthquake.usgs.gov/fdsnws/event/1/), queried from 2018 onward for events with magnitude 2.5 or greater. The request is split into monthly calls and the retrieval window/source are recorded beside the CSV. This supports earthquake history and a magnitude-band classification exercise. **It is not an earthquake occurrence forecast, calibrated hazard model, or emergency warning.** The app reports observed historical event severity only. Flood, cyclone, rainfall, and temperature analytics are prepared for in the HDFS layout but are not populated by the current ingestion module; the dashboard labels these coverage gaps.

## Run

Open PowerShell in this folder and run:

```powershell
./scripts/start_project.ps1
```

The script creates `.venv`, installs Python dependencies, starts the pre-existing WSL HDFS daemons without formatting the NameNode, downloads data if needed, uploads the CSV to `/user/disaster_management/raw/earthquakes`, submits Spark, trains/evaluates the model, and launches Streamlit at [http://localhost:8501](http://localhost:8501). For a pre-existing CSV, the download step is skipped. `-Offline` uses the bundled sample. To stop the dashboard started by this project, run `./scripts/stop_project.ps1`; HDFS is deliberately left running.

## Components

- `spark/ingestion.py`: bounded USGS API ingestion, provenance metadata, CSV output.
- `spark/pipeline.py`: Spark reads the HDFS CSV, cleans and writes Parquet, computes regional and monthly aggregates, and executes Spark SQL.
- `ml/train.py`: geographic-cell holdout evaluation, preprocessing, Random Forest, serialized pipeline and metrics.
- `dashboard/app.py`: interactive overview, trend, map, model, prediction and data-management sections.
- `scripts/`: setup, HDFS startup, end-to-end launch, project stop, and verification commands.

HDFS outputs are written under `/user/disaster_management/processed/cleaned/earthquakes` and `/user/disaster_management/analytics/`. Spark also mirrors the cleaned Parquet and summaries to `data/processed/spark/`; the dashboard reads those Spark outputs. The node is single-machine / replication factor 1, for demonstration rather than production availability.

## Validation and demonstration

Run `./scripts/verify_setup.ps1`. Exact faculty demonstration steps, HDFS commands, Spark commands and model caveats are in [DEMO_GUIDE.md](DEMO_GUIDE.md). The project intentionally uses one Big Data stack path (Hadoop HDFS plus Spark); it does not use Hive, Pig, MongoDB, or Docker.
