"""Strategy 06: ADX directional movement. Run this file on its own to backtest it."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from core import *

NAME = "ADX directional movement"

def signal(m):
    """Return a DataFrame of -1..+1 positions (same shape as m.close) using data up to each day only."""
    up, dn = m.high.diff(), -m.low.diff()
    pdm = up.where((up > dn) & (up > 0), 0.0); ndm = dn.where((dn > up) & (dn > 0), 0.0)
    a = atr(m)
    pdi = 100 * pdm.ewm(alpha=1/14, adjust=False).mean() / a
    ndi = 100 * ndm.ewm(alpha=1/14, adjust=False).mean() / a
    adx = (100 * (pdi - ndi).abs() / (pdi + ndi)).ewm(alpha=1/14, adjust=False).mean()
    return np.sign(pdi - ndi).where(adx > 25, 0.0)

if __name__ == "__main__":
    run_one(NAME, signal)
