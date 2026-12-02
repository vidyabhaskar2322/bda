from pathlib import Path
import json, sys
import pandas as pd
import plotly.express as px
import streamlit as st
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from ml.predict import MODEL, predict

st.set_page_config(page_title="Disaster Prediction & Management System",page_icon="🌍",layout="wide")
st.title("🌍 DISASTER PREDICTION & MANAGEMENT SYSTEM")
st.caption("Historical event analytics • USGS earthquake catalog • Estimated severity is not an official alert")
spark_root=ROOT/"data/processed/spark"
data_path=spark_root/"cleaned" if (spark_root/"cleaned").exists() else ROOT/"data/raw/usgs_earthquakes.csv"
if not data_path.exists(): data_path=ROOT/"data/sample/usgs_earthquakes.csv"
if not data_path.exists(): st.error("No earthquake dataset found. Run scripts/start_project.ps1 or the ingestion module."); st.stop()
columns=["time","latitude","longitude","magnitude","place"]
df=pd.read_parquet(data_path,columns=columns) if data_path.is_dir() else pd.read_csv(data_path,usecols=lambda name:name in columns)
df["time"]=pd.to_datetime(df.time,unit="ms",errors="coerce",utc=True); df=df.dropna(subset=["time","latitude","longitude"])
df["year"]=df.time.dt.year; df["month"]=df.time.dt.month
analytics_root=spark_root/"analytics"
spark_trends=pd.read_parquet(analytics_root/"disaster_trends") if (analytics_root/"disaster_trends").exists() else None
spark_regions=pd.read_parquet(analytics_root/"regional_statistics") if (analytics_root/"regional_statistics").exists() else None
spark_magnitudes=pd.read_parquet(analytics_root/"magnitude_distribution") if (analytics_root/"magnitude_distribution").exists() else None
with st.sidebar:
    st.header("Navigation")
    section=st.radio("Section",["Overview","Disaster analytics","Geographical analysis","Risk estimate","Model performance","Data management"])
    years=sorted(df.year.dropna().unique().astype(int))
    selected=st.multiselect("Years",years,default=years[-min(5,len(years)):] if years else [])
    if selected: df=df[df.year.isin(selected)]
    if "place" in df.columns:
        locations=["All locations"]+df.place.fillna("Unknown").value_counts().head(100).index.tolist()
        location=st.selectbox("Location",locations)
        if location != "All locations": df=df[df.place.fillna("Unknown")==location]
if section=="Overview":
    a,b,c=st.columns(3); a.metric("Earthquake records",f"{len(df):,}"); b.metric("Mapped locations",f"{df[['latitude','longitude']].drop_duplicates().shape[0]:,}"); c.metric("Highest magnitude",f"{df.magnitude.max():.1f}" if df.magnitude.notna().any() else "N/A")
    st.info("Dataset coverage: earthquake events only. Flood, cyclone, rainfall and temperature datasets are not currently ingested; no statistics for those hazards are inferred.")
    if len(df):
        st.plotly_chart(px.histogram(df,x="year",color_discrete_sequence=["#20c997"],title="Recorded earthquakes by year"),width="stretch")
        st.plotly_chart(px.histogram(df,x="magnitude",nbins=35,title="Observed magnitude distribution"),width="stretch")
        if spark_magnitudes is not None: st.plotly_chart(px.bar(spark_magnitudes,x="risk_category",y="count",title="Spark aggregate: observed magnitude bands"),width="stretch")
elif section=="Disaster analytics":
    st.subheader("Earthquake historical analysis")
    tab1,tab2=st.tabs(["Trends","Regions"])
    with tab1:
        trend=(spark_trends if spark_trends is not None and location=="All locations" else df.groupby(["year","month"],as_index=False).size().rename(columns={"size":"event_count"}))
        if selected: trend=trend[trend.year.isin(selected)]
        st.plotly_chart(px.line(trend,x="year",y="event_count",color="month",title="Monthly event counts (Spark aggregate)"),width="stretch")
    with tab2:
        if spark_regions is not None: top=spark_regions.nlargest(20,"event_count").rename(columns={"event_count":"size"})
        else:
            df["region"]=df.place.fillna("Unknown"); top=df.groupby("region",as_index=False).size().nlargest(20,"size")
        if location != "All locations": top=top[top.region==location]
        st.plotly_chart(px.bar(top,x="size",y="region",orientation="h",title="Most frequent USGS place labels (Spark aggregate)"),width="stretch")
elif section=="Geographical analysis":
    st.subheader("Historical earthquake locations")
    if len(df): st.plotly_chart(px.scatter_geo(df.sample(min(len(df),10000),random_state=42),lat="latitude",lon="longitude",color="magnitude",size="magnitude",hover_name="place",projection="natural earth",title="USGS event catalog (sampled to 10,000 markers)"),width="stretch")
elif section=="Risk estimate":
    st.subheader("Earthquake severity estimate")
    if not MODEL.exists(): st.warning("Model not trained yet. Run the project pipeline.")
    else:
        with st.form("estimate"):
            a,b=st.columns(2); lat=a.number_input("Latitude",-90.0,90.0,20.0); lon=b.number_input("Longitude",-180.0,180.0,78.0); depth=a.number_input("Depth (km)",0.0,700.0,10.0); month=b.selectbox("Month",range(1,13),index=0); hour=a.slider("UTC hour",0,23,12); magtype=b.selectbox("Magnitude type",["unknown","mw","ml","mb","md","mww"]); go=st.form_submit_button("Estimate severity")
        if go:
            out=predict(lat,lon,depth,month,hour,magtype); st.metric("Estimated observed magnitude band",out["category"]); st.caption(f"Uncalibrated model score: {out['uncalibrated_model_score']:.1%}; not an event probability or warning.")
elif section=="Model performance":
    metric=ROOT/"outputs/metrics/model_metrics.json"
    if metric.exists():
        m=json.loads(metric.read_text()); cols=st.columns(4)
        for col,key in zip(cols,["accuracy","precision_weighted","recall_weighted","f1_weighted"]): col.metric(key.replace("_weighted","").title(),f"{m[key]:.3f}")
        labels=m["confusion_labels"]; st.plotly_chart(px.imshow(m["confusion_matrix"],x=labels,y=labels,text_auto=True,labels=dict(x="Predicted",y="Observed",color="Count"),title="Geographic holdout confusion matrix"),width="stretch"); st.caption(m["limitations"])
        if m.get("feature_importance"): st.plotly_chart(px.bar(pd.DataFrame(m["feature_importance"]),x="importance",y="feature",orientation="h",title="Model feature importance"),width="stretch")
    else: st.info("No model metrics yet. Train from scripts/start_project.ps1.")
elif section=="Data management":
    st.subheader("Dataset and processing status")
    st.write({"Input":str(data_path.relative_to(ROOT)),"Records displayed":len(df),"Columns":list(df.columns),"Dataset types present":sorted(df.event_type.dropna().unique().tolist()) if "event_type" in df else []})
    meta=ROOT/"data/raw/usgs_earthquakes.source.json" if data_path.is_dir() else data_path.with_suffix(".source.json")
    if meta.exists(): st.json(json.loads(meta.read_text()))
    status=ROOT/"outputs/metrics/pipeline_status.json"
    if status.exists(): st.json(json.loads(status.read_text()))
    st.caption("HDFS/Spark status is refreshed by the command-line verification script.")
