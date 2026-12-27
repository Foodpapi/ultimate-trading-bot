"""Strategy 18: Weekly cross-sectional reversal. Run this file on its own to backtest it."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from core import *

NAME = "Weekly cross-sectional reversal"

def signal(m):
    """Return a DataFrame of -1..+1 positions (same shape as m.close) using data up to each day only."""
    return rebalance(-rank_within(m, m.close.pct_change(5, fill_method=None)), 5)

if __name__ == "__main__":
    run_one(NAME, signal)
