"""ROCKET: a very high risk, one-day-at-a-time crypto momentum script. You can lose most of the money.

Once a day: if Bitcoin is above its 20-day average, put the account into the coin with the biggest
3-day rise. If Bitcoin is below it, or nothing rose, hold cash. Spot only, no borrowing.

  python rocket.py                    backtest
  python rocket.py --signal           what would it hold today (Crypto.com prices, no keys needed)
  python rocket.py --trade            preview orders on your account
  python rocket.py --trade --execute  send them (REAL MONEY)

Use a separate account: it treats every coin in its list as its own and will sell it.
"""
import argparse, json
import pandas as pd
from core import ROOT
from brokers import Crypto

COINS = "BTC ETH LTC XRP ADA DOGE BCH LINK XLM".split()
LOOKBACK, FILTER, FEE = 3, 20, 0.003
STOP = 0.50                    # sell everything and quit after falling this far from the peak
ALLOW_REAL_MONEY = False       # change to True only when you accept that you can lose it

def target(close):
    """close: daily closes, one column per coin. Returns the coin to hold on each day (or None)."""
    mom = close / close.shift(LOOKBACK) - 1
    market_up = close["BTC"] > close["BTC"].rolling(FILTER).mean()
    score = mom.where(mom > 0).where(market_up, axis=0)
    return score.apply(lambda row: row.idxmax() if row.notna().any() else None, axis=1)

def backtest():
    p = pd.read_csv(ROOT / "data" / "prices.csv", parse_dates=["date"])
    c = p[p.cls == "crypto"].pivot_table(index="date", columns="symbol", values="close")
    pick = target(c)
    w = pd.DataFrame({s: (pick == s).astype(float) for s in c.columns}).shift(1).fillna(0)
    r = (w * c.pct_change(fill_method=None).fillna(0)).sum(axis=1) - w.diff().abs().sum(axis=1) * FEE
    for label, start in (("10 years", "2016-05-23"), ("last 3 years", "2023-05-24")):
        e = (1 + r.loc[start:"2026-05-23"]).cumprod()
        print(f"{label:13s} $10,000 -> ${10000 * e.iloc[-1]:,.0f}   worst fall {(e / e.cummax().clip(lower=1) - 1).min():.0%}")

def live(trade, execute):
    ex_cfg = {"type": "ccxt", "exchange": "cryptocom", "assets": {a: {"cls": "crypto", "symbol": f"{a}/USDC"} for a in COINS}}
    b = Crypto("rocket", ex_cfg)
    hist = b.history(list(b.assets))
    close = hist.pivot_table(index="date", columns="symbol", values="close")
    day = close.index[-1]
    if (pd.Timestamp.now(tz="UTC").tz_localize(None).normalize() - day).days > 1:
        raise SystemExit("Price data is stale. Not trading.")
    pick = target(close).iloc[-1]
    print(f"signal from {day.date()} close: hold {pick or 'CASH'}")
    if not trade:
        return
    if execute and not ALLOW_REAL_MONEY:
        raise SystemExit("Set ALLOW_REAL_MONEY = True in rocket.py first.")
    if b.has_open_orders():
        raise SystemExit("Orders are still open. Not adding more.")
    state_file = ROOT / "state_rocket.json"
    state = json.loads(state_file.read_text()) if state_file.exists() else {"peak": 0, "halted": False}
    equity = b.equity()
    state["peak"] = max(state["peak"], equity)
    if state["peak"] and equity <= state["peak"] * (1 - STOP):
        state["halted"] = True
    if state["halted"]:
        print("STOPPED: the loss limit was hit. Delete state_rocket.json to start again.")
        pick = None
    for a in b.assets:                                   # sell everything that is not today's pick
        held = b.position(a)
        if a != pick and held * b.price(a) > 5:
            print(f"SELL {a} {held}", b.order(a, -held) if execute else "(preview)")
    if pick:
        quote = next(iter(b.assets.values()))["symbol"].split("/")[1] if b.assets else "USDC"
        cash = float(b.ex.fetch_balance()["free"].get(quote, 0) or 0)
        spend = min(cash * 0.98, b.equity() - b.position(pick) * b.price(pick))     # leave room for fees
        if spend > 10:
            print(f"BUY {pick} ${spend:,.2f}", b.order(pick, spend / b.price(pick)) if execute else "(preview, after sells)")
    if execute:
        state_file.write_text(json.dumps(state))

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--signal", action="store_true")
    ap.add_argument("--trade", action="store_true")
    ap.add_argument("--execute", action="store_true")
    a = ap.parse_args()
    live(a.trade, a.execute) if a.signal or a.trade else backtest()
