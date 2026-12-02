"""Spark batch pipeline: Windows launches this file in WSL with Hadoop's Spark."""
from __future__ import annotations
import argparse, os
from pyspark.sql import SparkSession
from preprocessing import clean_events
from analytics import build_analytics

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--input", required=True); ap.add_argument("--output", required=True); ap.add_argument("--local-output"); a=ap.parse_args()
    spark=(SparkSession.builder.appName("DisasterAnalytics").config("spark.sql.shuffle.partitions","4").getOrCreate())
    spark.sparkContext.setLogLevel("WARN")
    print("SparkSession initialized:", spark.version)
    print("Local Parquet mirror:", a.local_output or "disabled", flush=True)
    raw=spark.read.option("header",True).option("inferSchema",True).csv(a.input)
    print("Input schema:"); raw.printSchema(); before=raw.count(); clean=clean_events(raw).cache(); after=clean.count()
    print(f"Records loaded={before:,}; cleaned={after:,}; removed={before-after:,}")
    clean.write.mode("overwrite").parquet(a.output+"/processed/cleaned/earthquakes")
    if a.local_output: clean.write.mode("overwrite").parquet(a.local_output+"/cleaned")
    for name, table in build_analytics(clean).items():
        path=a.output+"/analytics/"+("regional_statistics" if name=="regional_statistics" else "disaster_trends")+"/"+name
        table.write.mode("overwrite").parquet(path)
        if a.local_output: table.write.mode("overwrite").parquet(a.local_output+"/analytics/"+name)
        print(f"{name}: {table.count():,} rows -> {path}"); table.show(10, truncate=False)
    clean.createOrReplaceTempView("earthquakes")
    print("Spark SQL yearly counts:"); spark.sql("SELECT year, COUNT(*) events FROM earthquakes GROUP BY year ORDER BY year").show(30)
    spark.stop()
if __name__=="__main__": main()
