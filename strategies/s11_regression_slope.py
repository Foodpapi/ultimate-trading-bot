"""Strategy 11: Linear regression slope with fit quality. Run this file on its own to backtest it."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from core import *

NAME = "Linear regression slope with fit quality"

def signal(m):
    """Return a DataFrame of -1..+1 positions (same shape as m.close) using data up to each day only."""
    y = np.log(m.close); t = pd.Series(np.arange(len(y), dtype=float), index=y.index)
    corr = y.rolling(90).corr(t)
    return np.sign(corr).where(corr**2 > 0.5, 0.0)

if __name__ == "__main__":
    run_one(NAME, signal)
