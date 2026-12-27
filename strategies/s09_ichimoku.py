"""Strategy 09: Ichimoku cloud. Run this file on its own to backtest it."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from core import *

NAME = "Ichimoku cloud"

def signal(m):
    """Return a DataFrame of -1..+1 positions (same shape as m.close) using data up to each day only."""
    mid = lambda n: (m.high.rolling(n).max() + m.low.rolling(n).min()) / 2
    conv, base = mid(9), mid(26)
    a, b = ((conv + base)/2).shift(26), mid(52).shift(26)
    top, bot = np.maximum(a, b), np.minimum(a, b)
    return ((m.close > top) & (conv > base)).astype(float) - ((m.close < bot) & (conv < base)).astype(float)

if __name__ == "__main__":
    run_one(NAME, signal)
