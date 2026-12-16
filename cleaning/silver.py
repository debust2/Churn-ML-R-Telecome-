import pandas as pd
from cleaning.bronze import SIGNALS

FEATURES = SIGNALS + [c + "_avg4" for c in SIGNALS] + ["traffic_change", "tenure_days"]

def build_features(bronze):
    x = bronze.copy()
    group = x.groupby("customer_id", sort=False)
    for c in SIGNALS:
        x[c + "_avg4"] = group[c].transform(lambda s: s.rolling(4, min_periods=3).mean())
    prior = group["traffic_gb_avg4"].shift(4)
    x["traffic_change"] = (x.traffic_gb_avg4 - prior) / prior.clip(lower=1)
    x["tenure_days"] = (x.week_end - x.activation_date).dt.days
    x["days_left"] = (x.churn_date - x.week_end).dt.days
    # Match calendar windows even if real extracts have missing weeks.
    span = x.week_end - group.week_end.shift(7)
    return x.loc[span.eq(pd.Timedelta(days=49))].copy()

