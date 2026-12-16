"""Apply the trained horizon models to weekly subscriber snapshots."""
from ml.model import score

def predict_snapshots(frame, models):
    predictions = frame[["week_end", "customer_id", "traffic_gb", "support_calls", "outage_minutes", "late_payment", "churn_date"]].copy()
    for days, model in models.items():
        predictions[f"risk_{days}"] = score(frame, model)
    return predictions
