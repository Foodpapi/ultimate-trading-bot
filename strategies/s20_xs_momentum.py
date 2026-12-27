"""Strategy 20: Cross-sectional momentum (6 months). Run this file on its own to backtest it."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from core import *

NAME = "Cross-sectional momentum (6 months)"

def signal(m):
    """Return a DataFrame of -1..+1 positions (same shape as m.close) using data up to each day only."""
    return rebalance(rank_within(m, m.close.shift(5) / m.close.shift(131) - 1), 21)

if __name__ == "__main__":
    run_one(NAME, signal)
