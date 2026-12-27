"""Strategy 03: MACD signal-line cross. Run this file on its own to backtest it."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from core import *

NAME = "MACD signal-line cross"

def signal(m):
    """Return a DataFrame of -1..+1 positions (same shape as m.close) using data up to each day only."""
    line = ema(m.close,12) - ema(m.close,26)
    return np.sign(line - line.ewm(span=9, adjust=False).mean())

if __name__ == "__main__":
    run_one(NAME, signal)
