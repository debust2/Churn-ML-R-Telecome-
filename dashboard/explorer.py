import json
from pathlib import Path

def explorer(predictions, horizon):
    frame = predictions.copy()
    frame["days_left"] = (frame.churn_date - frame.week_end).dt.days
    frame["days_left"] = frame.days_left.where(frame.days_left.between(1, 90))
    fields = ["customer_id", "risk_30", "risk_60", "risk_90", "traffic_gb", "support_calls", "outage_minutes", "late_payment", "days_left"]
    data = {}
    for date, rows in frame.groupby("week_end"):
        rows = rows.copy()
        rows["customer_id"] = rows.customer_id.astype(str)
        data[str(date.date())] = json.loads(rows[fields].to_json(orient="values", double_precision=8))
    # Keep the portable offline report self-contained.
    payload = json.dumps(data, ensure_ascii=True, separators=(",", ":")).replace("<", chr(92) + "u003c")
    source = Path(__file__).with_name("explorer.html").read_text(encoding="utf-8")
    return source.replace("{{INITIAL_HORIZON}}", str(horizon)).replace("{{PREDICTIONS}}", payload)
