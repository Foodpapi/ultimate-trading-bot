"""Strategy 29: Machine learning (walk-forward logistic regression). Run this file on its own to backtest it."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from core import *

NAME = "Machine learning (walk-forward logistic regression)"

def signal(m):
    """Return a DataFrame of -1..+1 positions (same shape as m.close) using data up to each day only."""
    r = m.ret
    vol = r.rolling(60, min_periods=40).std()
    feats = [m.close.pct_change(n, fill_method=None) / (vol * np.sqrt(n)) for n in (1, 5, 21, 63, 252)]
    feats += [(rsi(m.close) - 50) / 25, zscore(m.close, 20)]
    X = np.stack([f.clip(-4, 4).to_numpy() for f in feats], axis=2)          # days x assets x features
    fwd = (m.close.shift(-5) / m.close - 1).to_numpy()
    prob = np.full(m.close.shape, np.nan)
    for start in range(600, len(prob), 63):                                  # retrain quarterly
        stop = start - 6                                                     # only labels already known
        A = X[max(0, stop - 1300):stop:5].reshape(-1, X.shape[2])
        y = fwd[max(0, stop - 1300):stop:5].reshape(-1)
        ok = ~np.isnan(A).any(1) & ~np.isnan(y)
        if ok.sum() < 500:
            continue
        A = np.c_[np.ones(ok.sum()), A[ok]]; y = (y[ok] > 0).astype(float)
        b = np.zeros(A.shape[1])
        for _ in range(8):                                                   # Newton steps, ridge penalty
            p = 1 / (1 + np.exp(-A @ b))
            H = (A * (p * (1 - p))[:, None]).T @ A + 10 * np.eye(len(b))
            b += np.linalg.solve(H, A.T @ (y - p) - 10 * b)
        T = X[start:start + 63]
        Tb = b[0] + T @ b[1:]
        prob[start:start + 63] = 1 / (1 + np.exp(-Tb))
    sig = pd.DataFrame(((prob - 0.5) * 20).clip(-1, 1), index=m.close.index, columns=m.close.columns)
    return rebalance(sig, 5)

if __name__ == "__main__":
    run_one(NAME, signal)
