"""Shared data loading, indicators, position sizing and backtest. Signals are -1..+1 per asset per day."""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
START, END = "2016-05-23", "2026-05-23"          # the 10-year tournament window
COST = {"stock": 0.0005, "forex": 0.0002, "crypto": 0.0030, "commodity": 0.0010}   # per unit traded
FINANCING = 0.02                                 # yearly charge on short positions
NO_SHORT = {"crypto"}                            # spot crypto accounts cannot short
TARGET_VOL, MAX_ASSET, MAX_GROSS = 0.15, 0.10, 1.0   # no leverage

class Market:
    def __init__(self, close, high, low, cls):
        self.close, self.high, self.low, self.cls = close, high, low, cls
        self.ret = close.pct_change(fill_method=None)

    def classes(self):
        for c in sorted(set(self.cls.values())):
            yield c, [s for s in self.close.columns if self.cls[s] == c]

    def upto(self, date):
        return Market(self.close.loc[:date], self.high.loc[:date], self.low.loc[:date], self.cls)

def make_market(long):
    """long: DataFrame with date,symbol,cls,close,high,low. Uses a weekday calendar."""
    long = long.drop_duplicates(["date", "symbol"], keep="last")
    days = pd.bdate_range(long.date.min(), long.date.max())
    wide = {}
    for f in ("close", "high", "low"):
        w = long.pivot(index="date", columns="symbol", values=f)
        w = w.reindex(w.index.union(days)).ffill(limit=5).reindex(days)
        wide[f] = w
    cls = dict(long[["symbol", "cls"]].drop_duplicates().values)
    return Market(wide["close"], wide["high"], wide["low"], cls)

def load(path=ROOT / "data" / "prices.csv"):
    if not Path(path).exists():
        raise SystemExit("No data yet. Run:  python fetch_data.py")
    return make_market(pd.read_csv(path, parse_dates=["date"]))

# ---------- indicators ----------
def sma(x, n): return x.rolling(n).mean()
def ema(x, n): return x.ewm(span=n, adjust=False, min_periods=n).mean()
def std(x, n): return x.rolling(n).std()
def zscore(x, n): return (x - sma(x, n)) / std(x, n)

def rsi(x, n=14):
    d = x.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    return 100 * up / (up + dn)

def atr(m, n=14):
    pc = m.close.shift()
    tr = np.maximum(m.high - m.low, np.maximum((m.high - pc).abs(), (m.low - pc).abs()))
    return tr.ewm(alpha=1 / n, adjust=False, min_periods=n).mean()

def state(long_in, long_out, short_in=None, short_out=None):
    """Enter and stay in a position until the exit condition fires."""
    def side(enter, leave):
        s = pd.DataFrame(np.nan, index=enter.index, columns=enter.columns)
        s = s.mask(leave, 0.0).mask(enter, 1.0)
        return s.ffill().fillna(0.0)
    out = side(long_in, long_out)
    if short_in is not None:
        out = out - side(short_in, short_out)
    return out

def rank_within(m, score, frac=0.3):
    """Long the top fraction and short the bottom fraction inside each asset class."""
    out = pd.DataFrame(0.0, index=score.index, columns=score.columns)
    for _, cols in m.classes():
        r = score[cols].rank(axis=1, pct=True)
        out[cols] = (r > 1 - frac).astype(float) - (r <= frac).astype(float)
    return out

def rebalance(sig, every):
    keep = pd.Series(np.arange(len(sig)) % every == 0, index=sig.index)
    return sig.where(keep, axis=0).ffill().fillna(0.0)

# ---------- sizing and backtest ----------
def weights(m, sig):
    sig = sig.reindex_like(m.close).fillna(0.0).clip(-1, 1)
    for s in sig.columns:
        if m.cls[s] in NO_SHORT:
            sig[s] = sig[s].clip(lower=0)
    vol = m.ret.rolling(60, min_periods=40).std() * np.sqrt(261)
    listed = (vol.notna() & m.close.notna())
    n = listed.sum(axis=1).clip(lower=1)
    w = (sig * (TARGET_VOL / vol.clip(lower=0.03))).div(n, axis=0) * 3   # x3: not every asset signals at once
    w = w.where(listed, 0.0).fillna(0.0).clip(-MAX_ASSET, MAX_ASSET)
    gross = w.abs().sum(axis=1)
    return w.div((gross / MAX_GROSS).clip(lower=1.0), axis=0)

def backtest(m, sig):
    w = weights(m, sig)
    held = w.shift(2).fillna(0.0)      # decide after today's close, fill at the next close, earn from then on
    cost = pd.Series({s: COST[m.cls[s]] for s in w.columns})
    pnl = (held * m.ret.fillna(0.0)).sum(axis=1)
    fees = (held.diff().abs().fillna(0.0) * cost).sum(axis=1)
    carry = held.clip(upper=0).abs().sum(axis=1) * FINANCING / 261
    return (pnl - fees - carry).rename("ret")

def stats(r, start=START, end=END):
    r = r.loc[start:end]
    eq = (1 + r).cumprod()
    years = len(r) / 261
    cagr = eq.iloc[-1] ** (1 / years) - 1
    vol = r.std() * np.sqrt(261)
    return {"growth_of_10k": 10000 * eq.iloc[-1], "cagr_%": 100 * cagr, "vol_%": 100 * vol,
            "sharpe": r.mean() * 261 / vol if vol > 0 else 0.0,
            "max_drawdown_%": 100 * (eq / eq.cummax().clip(lower=1) - 1).min()}

def run_one(name, signal):
    m = load()
    s = stats(backtest(m, signal(m)))
    print(name)
    for k, v in s.items():
        print(f"  {k:16s}{v:12.2f}")
