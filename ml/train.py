"""Train a location-grouped classifier for observed earthquake magnitude bands."""
from __future__ import annotations
import json
from pathlib import Path
import joblib, pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, confusion_matrix, classification_report
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.ensemble import RandomForestClassifier

ROOT=Path(__file__).resolve().parents[1]
FEATURES=["latitude","longitude","depth_km","month","hour","mag_type"]
LABELS=["Low Risk","Moderate Risk","High Risk","Critical Risk"]

def train(csv_path:Path, model_path:Path|None=None):
    d=pd.read_csv(csv_path)
    d["time"]=pd.to_datetime(d["time"],unit="ms",errors="coerce",utc=True)
    d["month"]=d.time.dt.month; d["hour"]=d.time.dt.hour
    d["risk_category"]=pd.cut(pd.to_numeric(d.magnitude,errors="coerce"),[-float("inf"),4,5,6,float("inf")],labels=LABELS,right=False)
    d=d.dropna(subset=["risk_category","latitude","longitude"])
    # Hold out complete coarse geographic cells to reduce spatial leakage.
    groups=(d.latitude.round().astype(str)+":"+d.longitude.round().astype(str))
    X=d[FEATURES]; y=d.risk_category.astype(str)
    split=GroupShuffleSplit(n_splits=1,test_size=.25,random_state=42)
    train_idx,test_idx=next(split.split(X,y,groups=groups))
    numeric=["latitude","longitude","depth_km","month","hour"]; categorical=["mag_type"]
    prep=ColumnTransformer([("num",Pipeline([("impute",SimpleImputer(strategy="median")),("scale",StandardScaler())]),numeric),
      ("cat",Pipeline([("impute",SimpleImputer(strategy="most_frequent")),("encode",OneHotEncoder(handle_unknown="ignore"))]),categorical)])
    pipe=Pipeline([("preprocess",prep),("classifier",RandomForestClassifier(n_estimators=180,max_depth=22,min_samples_leaf=8,class_weight="balanced_subsample",random_state=42,n_jobs=-1))])
    pipe.fit(X.iloc[train_idx],y.iloc[train_idx]); pred=pipe.predict(X.iloc[test_idx]); labels=[x for x in LABELS if x in y.iloc[test_idx].unique() or x in pred]
    precision,recall,f1,_=precision_recall_fscore_support(y.iloc[test_idx],pred,average="weighted",zero_division=0)
    importances=pipe.named_steps["classifier"].feature_importances_
    feature_names=pipe.named_steps["preprocess"].get_feature_names_out()
    top_features=sorted(({"feature":str(name),"importance":float(value)} for name,value in zip(feature_names,importances)),key=lambda x:x["importance"],reverse=True)[:20]
    result={"target":"Observed earthquake magnitude band (not a future event probability)","source":"USGS FDSN Event Web Service","validation":"25% geographic-cell holdout; cells rounded to 1 degree","records":len(d),"train_records":len(train_idx),"test_records":len(test_idx),"classes":LABELS,"accuracy":accuracy_score(y.iloc[test_idx],pred),"precision_weighted":precision,"recall_weighted":recall,"f1_weighted":f1,"confusion_labels":labels,"confusion_matrix":confusion_matrix(y.iloc[test_idx],pred,labels=labels).tolist(),"feature_importance":top_features,"classification_report":classification_report(y.iloc[test_idx],pred,labels=labels,output_dict=True,zero_division=0),"limitations":"This model classifies severity among earthquake records using location, depth and origin-time features. It does not predict whether/when an earthquake will occur, is not calibrated, and is not an emergency warning."}
    model_path=model_path or ROOT/"ml/models/earthquake_severity.joblib"; model_path.parent.mkdir(parents=True,exist_ok=True); joblib.dump({"pipeline":pipe,"features":FEATURES,"classes":LABELS},model_path)
    out=ROOT/"outputs/metrics/model_metrics.json"; out.parent.mkdir(parents=True,exist_ok=True); out.write_text(json.dumps(result,indent=2),encoding="utf-8")
    report=ROOT/"outputs/reports/model_evaluation.md"; report.parent.mkdir(parents=True,exist_ok=True)
    matrix="\n".join("| "+str(label)+" | "+" | ".join(str(v) for v in row)+" |" for label,row in zip(labels,result["confusion_matrix"]))
    report_text=("# Earthquake severity model evaluation\n\n"
      f"- Source: {result['source']}\n- Records: {len(d):,} (train {len(train_idx):,}; test {len(test_idx):,})\n"
      f"- Validation: {result['validation']}\n- Target: {result['target']}\n\n"
      "| Metric | Score |\n|---|---:|\n"
      f"| Accuracy | {result['accuracy']:.4f} |\n| Weighted precision | {precision:.4f} |\n| Weighted recall | {recall:.4f} |\n| Weighted F1 | {f1:.4f} |\n\n"
      "## Confusion matrix\n\nRows are observed classes; columns are predicted in the same order.\n\n"
      "| Observed \\ Predicted | "+" | ".join(labels)+" |\n|---|"+"---:|"*len(labels)+"\n"+matrix+"\n\n"
      "## Leading feature importances\n\n| Feature | Importance |\n|---|---:|\n"+
      "\n".join(f"| {x['feature']} | {x['importance']:.4f} |" for x in top_features[:10])+"\n\n"
      f"## Limitations\n\n{result['limitations']}\n")
    report.write_text(report_text,encoding="utf-8")
    print(json.dumps({k:result[k] for k in ("records","train_records","test_records","accuracy","precision_weighted","recall_weighted","f1_weighted")},indent=2)); return result

if __name__=="__main__":
    import argparse
    ap=argparse.ArgumentParser(); ap.add_argument("--data",default=str(ROOT/"data/raw/usgs_earthquakes.csv")); a=ap.parse_args(); train(Path(a.data))
