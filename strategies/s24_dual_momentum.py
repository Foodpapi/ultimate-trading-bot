"""Strategy 24: Dual momentum (relative and absolute). Run this file on its own to backtest it."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from core import *

NAME = "Dual momentum (relative and absolute)"

def signal(m):
    """Return a DataFrame of -1..+1 positions (same shape as m.close) using data up to each day only."""
    mom = m.close / m.close.shift(261) - 1
    r = rank_within(m, mom, 0.4)
    return rebalance(((r > 0) & (mom > 0)).astype(float), 21)

if __name__ == "__main__":
    run_one(NAME, signal)
