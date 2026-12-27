"""Strategy 15: Stochastic oscillator. Run this file on its own to backtest it."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from core import *

NAME = "Stochastic oscillator"

def signal(m):
    """Return a DataFrame of -1..+1 positions (same shape as m.close) using data up to each day only."""
    lo, hi = m.low.rolling(14).min(), m.high.rolling(14).max()
    k = 100 * (m.close - lo) / (hi - lo); d = k.rolling(3).mean()
    return state((k < 20) & (k > d), k > 50, (k > 80) & (k < d), k < 50)

if __name__ == "__main__":
    run_one(NAME, signal)
