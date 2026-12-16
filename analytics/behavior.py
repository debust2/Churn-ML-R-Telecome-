import numpy as np

def behavior_summary(test):
    # One snapshot per subscriber for descriptive comparison on holdout.
    snap = test[test.week_end == test.week_end.min()].copy()
    segment = np.select([snap.days_left.between(1, 30), snap.days_left.between(31, 90)],
                        ["Уход за 1–30 дней", "Уход за 31–90 дней"], default="Активны через 90 дней")
    patterns = snap.groupby(segment).agg(n=("customer_id", "size"), traffic=("traffic_change", "median"),
                 calls=("support_calls_avg4", "mean"), outages=("outage_minutes_avg4", "mean"),
                 late=("late_payment_avg4", "mean")).round(4).reset_index(names="segment")
    return patterns.to_dict("records")
