"""Strategy 12: RSI(2) pullback in an uptrend. Run this file on its own to backtest it."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from core import *

NAME = "RSI(2) pullback in an uptrend"

def signal(m):
    """Return a DataFrame of -1..+1 positions (same shape as m.close) using data up to each day only."""
    r = rsi(m.close, 2); trend = sma(m.close, 200)
    return state((r < 10) & (m.close > trend), r > 60, (r > 90) & (m.close < trend), r < 40)

if __name__ == "__main__":
    run_one(NAME, signal)
