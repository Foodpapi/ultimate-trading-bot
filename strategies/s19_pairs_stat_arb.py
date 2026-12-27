"""Strategy 19: Pairs trading (statistical arbitrage). Run this file on its own to backtest it."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from core import *

NAME = "Pairs trading (statistical arbitrage)"

def signal(m):
    """Return a DataFrame of -1..+1 positions (same shape as m.close) using data up to each day only."""
    pairs = [("MSFT","ORCL"),("NVDA","QCOM"),("META","GOOG"),("ADBE","CRM"),("EUR","CHF"),("AUD","NZD"),
             ("NOK","SEK"),("WTI","BRENT"),("BTC","ETH"),("LTC","BCH")]
    out = pd.DataFrame(0.0, index=m.close.index, columns=m.close.columns)
    for a, b in pairs:
        if a not in out or b not in out:
            continue
        spread = np.log(m.close[[a]]).rename(columns={a: "x"}) - np.log(m.close[[b]]).rename(columns={b: "x"})
        z = zscore(spread, 60)
        pos = state(z < -2, z > -0.5, z > 2, z < 0.5)["x"]
        out[a] += pos; out[b] -= pos
    return out

if __name__ == "__main__":
    run_one(NAME, signal)
