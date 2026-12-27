"""Strategy 08: Supertrend (ATR bands). Run this file on its own to backtest it."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from core import *

NAME = "Supertrend (ATR bands)"

def signal(m):
    """Return a DataFrame of -1..+1 positions (same shape as m.close) using data up to each day only."""
    a = atr(m, 10); mid = (m.high + m.low) / 2
    up, dn = mid + 3*a, mid - 3*a
    return state(m.close > up.shift(), m.close < dn.shift(), m.close < dn.shift(), m.close > up.shift())

if __name__ == "__main__":
    run_one(NAME, signal)
