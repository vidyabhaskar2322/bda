"""Reusable Spark normalization and validation for disaster event tables."""
from pyspark.sql import functions as F

def standardize_columns(df):
    for name in df.columns:
        new = name.strip().lower().replace(" ", "_").replace("-", "_")
        if new != name: df = df.withColumnRenamed(name, new)
    return df

def clean_events(df):
    df = standardize_columns(df).dropDuplicates()
    text_defaults = {name: "Unknown" for name in ("place", "event_type", "mag_type") if name in df.columns}
    if text_defaults: df = df.na.fill(text_defaults)
    for col, typ in (("latitude", "double"), ("longitude", "double"), ("magnitude", "double"), ("depth_km", "double")):
        if col in df.columns: df = df.withColumn(col, F.col(col).cast(typ))
    if "time" in df.columns:
        raw_time = F.col("time")
        df = df.withColumn("event_time", F.when(raw_time.cast("double").isNotNull(), F.to_timestamp(F.from_unixtime(raw_time.cast("double") / 1000))).otherwise(F.to_timestamp(raw_time.cast("string"))))
    if "event_time" in df.columns:
        df = df.filter(F.col("event_time").isNotNull())
        df = df.withColumn("event_date", F.to_date("event_time")).withColumn("year", F.year("event_time")).withColumn("month", F.month("event_time"))
    if "event_type" in df.columns: df = df.withColumn("disaster_type", F.lower(F.trim("event_type")))
    if "latitude" in df.columns and "longitude" in df.columns:
        df = df.filter(F.col("latitude").between(-90,90) & F.col("longitude").between(-180,180))
        df = df.withColumn("region", F.coalesce(F.col("place"), F.concat(F.round("latitude", 1), F.lit(", "), F.round("longitude", 1))))
    return df
