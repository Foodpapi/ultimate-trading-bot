"""THE ULTIMATE TRADING SCRIPT: the tournament champion (strategy 22, risk parity).

It holds every market it is given, long only, sized so calm assets get more money than wild ones.
Run `python ultimate_trading_script.py` to see its 10-year backtest. bot.py trades it.
"""
from core import run_one

NAME = "Risk parity (tournament champion)"

def signal(m):
    return m.close.notna().astype(float)

if __name__ == "__main__":
    run_one(NAME, signal)
