import pandas as pd
from ml.model import fit, score
from analytics.behavior import behavior_summary

HORIZONS = [30, 60, 90]

def evaluate(frame, model, h, capacity, min_lead):
    f = frame[["week_end", "customer_id", "days_left"]].copy()
    f["risk"] = score(frame, model)
    y = f.days_left.between(1, h)
    bins = y.groupby(f.risk).agg(["sum", "count"]).sort_index(ascending=False)
    ap = ((bins["sum"].cumsum() / bins["count"].cumsum()) * bins["sum"]).sum() / max(1, y.sum())
    selected = []
    last = {}
    for day, rows in f.groupby("week_end"):
        eligible = rows[rows.customer_id.map(lambda i: i not in last or (day - last[i]).days > 90)]
        batch = eligible.nlargest(capacity, "risk")
        last.update(dict.fromkeys(batch.customer_id, day))
        selected.append(batch)
    calls = pd.concat(selected)
    hits = calls[calls.days_left.between(min_lead, 90)]
    leads = calls.loc[calls.days_left.between(1, 90), "days_left"]
    return dict(h=h, ap=float(ap), prevalence=float(y.mean()), contacts=len(calls),
                timely=int(hits.customer_id.nunique()), median=float(leads.median()) if len(leads) else None,
                precision=float(calls.days_left.between(1, h).mean()))

def experiment(x, cutoff, capacity, min_lead):
    # Three chronological cohorts; leave 90 days for every outcome to mature.
    end = cutoff - pd.Timedelta(days=90)
    test_start = end - pd.Timedelta(weeks=15)
    val_end = test_start - pd.Timedelta(days=91)
    val_start = val_end - pd.Timedelta(weeks=15)
    train = x[x.week_end < val_start - pd.Timedelta(days=90)]
    val = x[x.week_end.between(val_start, val_end)]
    test = x[x.week_end.between(test_start, end)]
    if min(len(train), len(val), len(test)) == 0:
        raise ValueError("Недостаточно истории для разделения train / validation / test")
    models = {h: fit(train, h) for h in HORIZONS}
    valid = [evaluate(val, models[h], h, capacity, min_lead) for h in HORIZONS]
    winner = max(valid, key=lambda r: (r["timely"], -r["h"]))["h"]
    results = [evaluate(test, models[h], h, capacity, min_lead) for h in HORIZONS]
    periods = {k: [str(f.week_end.min().date()), str(f.week_end.max().date()), len(f)]
               for k, f in [("train", train), ("validation", val), ("test", test)]}
    return dict(winner=winner, valid=valid, test=results, periods=periods, patterns=behavior_summary(test),
                capacity=capacity, min_lead=min_lead), models
