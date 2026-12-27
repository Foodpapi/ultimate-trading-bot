"""Strategy 25: Long-term reversal (value proxy). Run this file on its own to backtest it."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from core import *

NAME = "Long-term reversal (value proxy)"

def signal(m):
    """Return a DataFrame of -1..+1 positions (same shape as m.close) using data up to each day only."""
    return rebalance(rank_within(m, -(m.close.shift(261) / m.close.shift(783) - 1)), 63)

if __name__ == "__main__":
    run_one(NAME, signal)
