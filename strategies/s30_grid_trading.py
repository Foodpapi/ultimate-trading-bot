"""Strategy 30: Grid trading around a moving anchor. Run this file on its own to backtest it."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from core import *

NAME = "Grid trading around a moving anchor"

def signal(m):
    """Return a DataFrame of -1..+1 positions (same shape as m.close) using data up to each day only."""
    anchor = sma(m.close, 100)
    step = m.ret.rolling(60, min_periods=40).std() * np.sqrt(10)
    levels = np.trunc((m.close / anchor - 1) / step)
    return (-levels / 4).clip(-1, 1)

if __name__ == "__main__":
    run_one(NAME, signal)
