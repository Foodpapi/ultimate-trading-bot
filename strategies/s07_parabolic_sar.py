"""Strategy 07: Parabolic stop-and-reverse. Run this file on its own to backtest it."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from core import *

NAME = "Parabolic stop-and-reverse"

def signal(m):
    """Return a DataFrame of -1..+1 positions (same shape as m.close) using data up to each day only."""
    out = pd.DataFrame(0.0, index=m.close.index, columns=m.close.columns)
    for c in out.columns:
        H, L = m.high[c].to_numpy(), m.low[c].to_numpy()
        side, sar, ep, af = 0, 0.0, 0.0, 0.02
        res = np.zeros(len(H))
        for i in range(1, len(H)):
            if np.isnan(H[i]) or np.isnan(H[i-1]):
                continue
            if side == 0:
                side, sar, ep = 1, L[i-1], H[i-1]
            sar += af * (ep - sar)
            if side == 1:
                if L[i] < sar:
                    side, sar, ep, af = -1, ep, L[i], 0.02
                elif H[i] > ep:
                    ep, af = H[i], min(af + 0.02, 0.2)
            else:
                if H[i] > sar:
                    side, sar, ep, af = 1, ep, H[i], 0.02
                elif L[i] < ep:
                    ep, af = L[i], min(af + 0.02, 0.2)
            res[i] = side
        out[c] = res
    return out

if __name__ == "__main__":
    run_one(NAME, signal)
