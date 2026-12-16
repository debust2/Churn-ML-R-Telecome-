import argparse
import json
import os
from pathlib import Path
import pandas as pd
from cleaning.bronze import clean_activity
from cleaning.silver import build_features, FEATURES
from loader.s3 import read_objects
from ml.experiment import experiment
from ml.predict import predict_snapshots
from dashboard.report import render

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--local", action="store_true")
    args = parser.parse_args()
    folder = Path(os.getenv("INPUT_DIR", "data/demo"))
    out = Path(os.getenv("OUTPUT_DIR", "results"))
    out.mkdir(parents=True, exist_ok=True)
    cutoff = pd.Timestamp(os.getenv("OBSERVED_THROUGH", "2026-04-05"))
    capacity = int(os.getenv("WEEKLY_CONTACTS", "25"))
    lead = int(os.getenv("MIN_LEAD_DAYS", "31"))
    if capacity < 1 or not 1 <= lead <= 90:
        raise ValueError("Проверьте параметры кампании")
    customers, activity = ([pd.read_parquet(folder / f"{n}.parquet") for n in ["customers", "activity"]]
                           if args.local else read_objects(folder))
    warehouse = Path(os.getenv("WAREHOUSE_DIR", "data"))
    for directory in [warehouse / "bronze", warehouse / "silver", out / "analytics", out / "ml", out / "site"]:
        directory.mkdir(parents=True, exist_ok=True)
    bronze = clean_activity(customers, activity, cutoff)
    bronze.to_parquet(warehouse / "bronze/activity.parquet", index=False)
    x = build_features(bronze)
    x.to_parquet(warehouse / "silver/features.parquet", index=False)
    report, models = experiment(x, cutoff, capacity, lead)
    report.update(customers=customers.customer_id.nunique(), raw=len(activity), clean=len(x),
                  cutoff=str(cutoff.date()), dataset=os.getenv("DATASET_LABEL", "Синтетические данные"))
    for name, obj in [("analytics/report", report), ("ml/models", dict(features=FEATURES, models=models))]:
        target = out / f"{name}.json"
        tmp = target.with_suffix(".tmp")
        tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
        tmp.replace(target)
    start, end, _ = report["periods"]["test"]
    predictions = predict_snapshots(x[x.week_end.between(start, end)], models)
    predictions.to_parquet(out / "ml/predictions.parquet", index=False)
    render(report, out / "site/index.html", predictions)
    print(json.dumps({k:report[k] for k in ["winner","valid","test","periods"]}, ensure_ascii=True))

if __name__ == "__main__":
    main()
