"""Strategy 17: Commodity Channel Index breakout. Run this file on its own to backtest it."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from core import *

NAME = "Commodity Channel Index breakout"

def signal(m):
    """Return a DataFrame of -1..+1 positions (same shape as m.close) using data up to each day only."""
    tp = (m.high + m.low + m.close) / 3
    dev = (tp - sma(tp, 20)).abs().rolling(20).mean()
    c = (tp - sma(tp, 20)) / (0.015 * dev)
    return state(c > 100, c < 0, c < -100, c > 0)

if __name__ == "__main__":
    run_one(NAME, signal)
