import numpy as np
from cleaning.silver import FEATURES

def fit(train, h):
    a = train[FEATURES].to_numpy(dtype=float)
    med = np.nanmedian(a, axis=0)
    if not np.isfinite(med).all():
        raise ValueError("Полностью пустой обучающий признак")
    a = np.where(np.isnan(a), med, a)
    scale = a.std(axis=0).clip(.0001)
    mean = a.mean(axis=0)
    a = np.column_stack([np.ones(len(a)), (a - mean) / scale])
    y = train.days_left.between(1, h).to_numpy(dtype=float)
    if y.min() == y.max():
        raise ValueError("Для обучения нужны оба класса")
    b = np.zeros(a.shape[1])
    penalty = np.diag([0.] + [1.] * len(FEATURES))
    for _ in range(35):
        p = 1 / (1 + np.exp(-np.clip(a @ b, -35, 35)))
        step = np.linalg.solve((a.T * (p * (1 - p))) @ a + penalty, a.T @ (p - y) + penalty @ b)
        b -= step
        if abs(step).max() < 1e-7:
            break
    return dict(median=med.tolist(), mean=mean.tolist(), scale=scale.tolist(), weights=b.tolist())

def score(frame, model):
    a = frame[FEATURES].to_numpy(dtype=float)
    a = (np.where(np.isnan(a), model["median"], a) - model["mean"]) / model["scale"]
    b = np.array(model["weights"])
    return 1 / (1 + np.exp(-np.clip(b[0] + a @ b[1:], -35, 35)))

