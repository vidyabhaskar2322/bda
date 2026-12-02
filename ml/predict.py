from pathlib import Path
import joblib, pandas as pd
MODEL=Path(__file__).resolve().parent/"models/earthquake_severity.joblib"
def predict(latitude,longitude,depth_km,month,hour,mag_type="unknown"):
    bundle=joblib.load(MODEL); X=pd.DataFrame([dict(latitude=latitude,longitude=longitude,depth_km=depth_km,month=month,hour=hour,mag_type=mag_type)])
    p=bundle["pipeline"].predict_proba(X)[0]; labels=bundle["pipeline"].classes_; i=int(p.argmax())
    return {"category":labels[i],"uncalibrated_model_score":float(p[i]),"scores":dict(zip(labels,map(float,p)))}
