"""Strategy 23: 52-week high proximity. Run this file on its own to backtest it."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from core import *

NAME = "52-week high proximity"

def signal(m):
    """Return a DataFrame of -1..+1 positions (same shape as m.close) using data up to each day only."""
    near = m.close / m.close.rolling(261, min_periods=200).max()
    return rebalance(rank_within(m, near), 21)

if __name__ == "__main__":
    run_one(NAME, signal)
