# Architecture

```mermaid
flowchart LR
  USGS[USGS FDSN API] --> ING[Monthly ingestion and provenance]
  ING --> CSV[Raw earthquake CSV]
  CSV --> HDFS[Hadoop HDFS raw/earthquakes]
  HDFS --> SPARK[Apache Spark cleaning and Spark SQL]
  SPARK --> CLEAN[HDFS cleaned Parquet]
  SPARK --> AGG[HDFS regional and time aggregates]
  CSV --> ML[scikit-learn preprocessing and Random Forest]
  ML --> MODEL[Serialized pipeline and holdout metrics]
  CLEAN --> DASH[Streamlit dashboard]
  AGG --> DASH
  MODEL --> DASH
```

## Pipeline flow

```mermaid
flowchart TD
  A[Fetch paged-by-month public catalog] --> B[Record source and query window]
  B --> C[Upload raw CSV to HDFS]
  C --> D[Read with Spark DataFrame]
  D --> E[Standardize, cast, deduplicate, validate coordinates]
  E --> F[Derive event date, year, month and region]
  F --> G[Write cleaned Parquet]
  F --> H[Compute region and monthly/yearly summaries]
  H --> I[Persist analytics to HDFS]
  E --> J[Create observed magnitude-band label]
  J --> K[Geographic-cell holdout and Random Forest]
  K --> L[Metrics and serialized preprocessing/model pipeline]
  G --> M[Interactive dashboard]
  I --> M
  L --> M
```
