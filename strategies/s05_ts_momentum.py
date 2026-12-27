"""Strategy 05: Time-series momentum (12 months, skip 1). Run this file on its own to backtest it."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from core import *

NAME = "Time-series momentum (12 months, skip 1)"

def signal(m):
    """Return a DataFrame of -1..+1 positions (same shape as m.close) using data up to each day only."""
    return np.sign(m.close.shift(21) / m.close.shift(261) - 1)

if __name__ == "__main__":
    run_one(NAME, signal)
