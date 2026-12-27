"""Strategy 28: Turn-of-month seasonality. Run this file on its own to backtest it."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from core import *

NAME = "Turn-of-month seasonality"

def signal(m):
    """Return a DataFrame of -1..+1 positions (same shape as m.close) using data up to each day only."""
    idx = m.close.index
    day = pd.Series(idx.day, index=idx)
    window = (day >= 25) | (day <= 3)
    return m.close.notna().astype(float).mul(window.astype(float), axis=0)

if __name__ == "__main__":
    run_one(NAME, signal)
