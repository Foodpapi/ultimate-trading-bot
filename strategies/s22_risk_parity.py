"""Strategy 22: Risk parity (hold everything, equal risk). Run this file on its own to backtest it."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from core import *

NAME = "Risk parity (hold everything, equal risk)"

def signal(m):
    """Return a DataFrame of -1..+1 positions (same shape as m.close) using data up to each day only."""
    return m.close.notna().astype(float)

if __name__ == "__main__":
    run_one(NAME, signal)
