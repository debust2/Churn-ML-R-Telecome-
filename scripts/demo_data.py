"""Create the two example source files once, independently of ingestion."""
from pathlib import Path
import numpy as np
import pandas as pd

def main():
    out = Path("data/demo")
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(42)
    n = 5000
    clients = pd.DataFrame({"customer_id": np.arange(n), "plan": rng.choice(["Start", "Home", "Max"], n)})
    clients["activation_date"] = pd.Timestamp("2022-12-31") - pd.to_timedelta(rng.integers(1, 1200, n), unit="D")
    clients["churn_date"] = pd.NaT
    live = np.ones(n, dtype=bool)
    quality = rng.normal(0, .6, n)
    base = rng.uniform(30, 230, n)
    history = []
    for day in pd.date_range("2023-01-01", "2026-03-29", freq="7D"):
        quality = .94 * quality + rng.normal(0, .32, n)
        ids = np.flatnonzero(live)
        history.append(pd.DataFrame({
            "customer_id": ids, "week_end": day,
            "traffic_gb": np.round(base[ids] * np.exp(-.18 * quality[ids] + rng.normal(0, .19, len(ids))), 2),
            "support_calls": rng.poisson(np.exp(-1.6 + .68 * quality[ids])),
            "outage_minutes": rng.poisson(np.exp(1.7 + .45 * quality[ids])),
            "late_payment": rng.binomial(1, 1 / (1 + np.exp(2.6 - .8 * quality[ids]))),
        }))
        leave = live & (rng.random(n) < np.clip(.0025 * np.exp(1.55 * quality), 0, .5))
        clients.loc[leave, "churn_date"] = day + pd.to_timedelta(rng.integers(1, 8, leave.sum()), unit="D")
        live[leave] = False
    clients.to_parquet(out / "customers.parquet", index=False)
    pd.concat(history, ignore_index=True).to_parquet(out / "activity.parquet", index=False)

if __name__ == "__main__":
    main()
