"""Strategy 14: Scaled 50-day z-score reversion. Run this file on its own to backtest it."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from core import *

NAME = "Scaled 50-day z-score reversion"

def signal(m):
    """Return a DataFrame of -1..+1 positions (same shape as m.close) using data up to each day only."""
    return (-zscore(m.close, 50) / 2).clip(-1, 1)

if __name__ == "__main__":
    run_one(NAME, signal)
