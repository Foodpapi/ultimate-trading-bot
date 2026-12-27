"""Strategy 01: Moving average crossover (50/200). Run this file on its own to backtest it."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from core import *

NAME = "Moving average crossover (50/200)"

def signal(m):
    """Return a DataFrame of -1..+1 positions (same shape as m.close) using data up to each day only."""
    return np.sign(sma(m.close,50) - sma(m.close,200))

if __name__ == "__main__":
    run_one(NAME, signal)
