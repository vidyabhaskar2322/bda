from pyspark.sql import functions as F

def build_analytics(df):
    outputs = {}
    if "region" in df.columns:
        outputs["regional_statistics"] = df.groupBy("region").agg(F.count("*").alias("event_count"), F.avg("magnitude").alias("mean_magnitude"), F.max("magnitude").alias("max_magnitude")).orderBy(F.desc("event_count"))
    if "year" in df.columns:
        outputs["disaster_trends"] = df.groupBy("year", "month").agg(F.count("*").alias("event_count"), F.avg("magnitude").alias("mean_magnitude")).orderBy("year", "month")
    if "magnitude" in df.columns:
        outputs["magnitude_distribution"] = df.select(F.when(F.col("magnitude") < 4, "Low (<4)").when(F.col("magnitude") < 5, "Moderate (4-5)").when(F.col("magnitude") < 6, "High (5-6)").otherwise("Critical (6+)").alias("risk_category")).groupBy("risk_category").count()
    return outputs
