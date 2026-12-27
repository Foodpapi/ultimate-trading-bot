"""Strategy 16: Williams %R. Run this file on its own to backtest it."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from core import *

NAME = "Williams %R"

def signal(m):
    """Return a DataFrame of -1..+1 positions (same shape as m.close) using data up to each day only."""
    hi, lo = m.high.rolling(10).max(), m.low.rolling(10).min()
    r = -100 * (hi - m.close) / (hi - lo)
    return state(r < -90, r > -40, r > -10, r < -60)

if __name__ == "__main__":
    run_one(NAME, signal)
