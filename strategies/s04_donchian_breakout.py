"""Strategy 04: Donchian channel breakout (Turtle). Run this file on its own to backtest it."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from core import *

NAME = "Donchian channel breakout (Turtle)"

def signal(m):
    """Return a DataFrame of -1..+1 positions (same shape as m.close) using data up to each day only."""
    hi, lo = m.high.rolling(55).max().shift(), m.low.rolling(55).min().shift()
    xh, xl = m.high.rolling(20).max().shift(), m.low.rolling(20).min().shift()
    return state(m.close > hi, m.close < xl, m.close < lo, m.close > xh)

if __name__ == "__main__":
    run_one(NAME, signal)
