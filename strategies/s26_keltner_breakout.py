"""Strategy 26: Volatility breakout (Keltner channel). Run this file on its own to backtest it."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from core import *

NAME = "Volatility breakout (Keltner channel)"

def signal(m):
    """Return a DataFrame of -1..+1 positions (same shape as m.close) using data up to each day only."""
    mid, a = ema(m.close, 20), atr(m, 20)
    return state(m.close > mid + 2*a, m.close < mid, m.close < mid - 2*a, m.close > mid)

if __name__ == "__main__":
    run_one(NAME, signal)
