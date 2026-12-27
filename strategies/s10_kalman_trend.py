"""Strategy 10: Kalman filter trend. Run this file on its own to backtest it."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from core import *

NAME = "Kalman filter trend"

def signal(m):
    """Return a DataFrame of -1..+1 positions (same shape as m.close) using data up to each day only."""
    out = pd.DataFrame(0.0, index=m.close.index, columns=m.close.columns)
    Q = np.diag([1e-5, 1e-7])
    F = np.array([[1.0, 1.0], [0.0, 1.0]])
    for c in out.columns:
        y = np.log(m.close[c].to_numpy())
        R = 1e-3
        x, P, res = None, np.eye(2), np.zeros(len(y))
        for i, v in enumerate(y):
            if np.isnan(v):
                continue
            if x is None:
                x = np.array([v, 0.0])
                continue
            x = F @ x; P = F @ P @ F.T + Q
            K = P[:, 0] / (P[0, 0] + R)
            x = x + K * (v - x[0]); P = P - np.outer(K, P[0, :])
            res[i] = np.sign(x[1])
        out[c] = res
    return out

if __name__ == "__main__":
    run_one(NAME, signal)
