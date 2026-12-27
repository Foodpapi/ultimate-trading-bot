"""Strategy 27: Volatility regime switch. Run this file on its own to backtest it."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from core import *

NAME = "Volatility regime switch"

def signal(m):
    """Return a DataFrame of -1..+1 positions (same shape as m.close) using data up to each day only."""
    v = m.ret.rolling(20, min_periods=15).std()
    calm = v < v.rolling(261, min_periods=150).median()
    trend = np.sign(m.close - sma(m.close, 100))
    dip = (-zscore(m.close, 10) / 2).clip(-1, 1)
    return trend.where(calm, dip)

if __name__ == "__main__":
    run_one(NAME, signal)
