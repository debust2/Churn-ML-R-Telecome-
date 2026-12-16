import numpy as np
import pandas as pd

SIGNALS = ["traffic_gb", "support_calls", "outage_minutes", "late_payment"]
def clean_activity(customers, activity, cutoff):
    customers = customers.drop_duplicates().copy()
    activity = activity.drop_duplicates().copy()
    for frame, keys in [(customers, ["customer_id"]), (activity, ["customer_id", "week_end"])]:
        if frame[keys].isna().any().any() or frame.duplicated(keys).any():
            raise ValueError(f"Пустой или неоднозначный ключ {keys}")
    for col in ["activation_date", "churn_date"]:
        customers[col] = pd.to_datetime(customers[col], errors="raise")
    activity["week_end"] = pd.to_datetime(activity.week_end, errors="raise")
    if customers.activation_date.isna().any() or (customers.churn_date < customers.activation_date).any():
        raise ValueError("Некорректные даты договора")
    if not activity.customer_id.isin(customers.customer_id).all():
        raise ValueError("Найдены неизвестные customer_id")
    x = activity.merge(customers, on="customer_id", validate="many_to_one")
    x = x[(x.week_end <= cutoff) & (x.week_end >= x.activation_date) &
          (x.churn_date.isna() | (x.week_end < x.churn_date))].copy()
    x = x.sort_values(["customer_id", "week_end"]).reset_index(drop=True)
    for c in SIGNALS:
        x[c] = pd.to_numeric(x[c], errors="raise")
        if (x[c].dropna() < 0).any() or np.isinf(x[c]).any():
            raise ValueError(f"Недопустимое значение {c}")
    if not x.late_payment.dropna().isin([0, 1]).all():
        raise ValueError("late_payment должен быть 0/1")
    return x
