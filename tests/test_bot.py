"""Exercise the bot and every connector against fake brokers. No network, no real orders."""
import json, shutil, subprocess, sys, tempfile, types
from pathlib import Path
from types import SimpleNamespace as NS
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import brokers

def test_paper():
    d = Path(tempfile.mkdtemp()) / "bot"
    shutil.copytree(ROOT, d, ignore=shutil.ignore_patterns("paper_*", "state_*", "__pycache__"))
    run = lambda *a: subprocess.run([sys.executable, "bot.py", *a], cwd=d, capture_output=True, text=True, check=True).stdout
    run("--deposit", "100000")
    first = run("--execute")
    assert "paper fill" in first
    assert " 0 orders" in run("--execute"), "second run should have nothing to do"
    run("--flatten", "--execute")
    units = json.loads((d / "paper_paper.json").read_text())["units"]
    assert all(abs(u) < 1e-9 for u in units.values())
    print("paper: ok")

def test_mt5():
    sent, open_pos = [], []
    fake = types.ModuleType("MetaTrader5")
    for i, n in enumerate("TIMEFRAME_D1 POSITION_TYPE_BUY POSITION_TYPE_SELL ORDER_FILLING_FOK ORDER_FILLING_IOC ORDER_FILLING_RETURN TRADE_ACTION_DEAL ORDER_TYPE_BUY ORDER_TYPE_SELL TRADE_RETCODE_DONE ACCOUNT_TRADE_MODE_DEMO".split()):
        setattr(fake, n, i)
    fake.POSITION_TYPE_BUY, fake.POSITION_TYPE_SELL = 0, 1
    fake.initialize = fake.symbol_select = lambda *a: True
    fake.symbol_info_tick = lambda s: NS(bid=150.0, ask=150.0)
    fake.symbol_info = lambda s: NS(trade_contract_size=100000, volume_step=0.01, volume_min=0.01, filling_mode=2)
    fake.positions_get = lambda symbol: open_pos
    fake.order_send = lambda r: sent.append(r) or NS(retcode=fake.TRADE_RETCODE_DONE)
    sys.modules["MetaTrader5"] = fake
    b = brokers.MT5("m", {"assets": {"JPY": {"cls": "forex", "symbol": "USDJPY", "invert": True}}})
    b.order("JPY", 1_500_000)                  # buy $10,000 of yen = SELL 0.10 lot USDJPY
    assert sent[-1]["type"] == fake.ORDER_TYPE_SELL and abs(sent[-1]["volume"] - 0.10) < 1e-9
    open_pos.append(NS(type=1, volume=0.10, ticket=7))
    assert abs(b.position("JPY") - 1_500_000) < 1e-6
    b.order("JPY", -1_500_000)                 # must close that ticket, not open a hedge
    assert sent[-1]["position"] == 7 and sent[-1]["type"] == fake.ORDER_TYPE_BUY and len(sent) == 2
    print("mt5: ok")

def test_ibkr():
    placed = []
    values = [NS(tag="NetLiquidation", currency="CAD", value="14000"), NS(tag="ExchangeRate", currency="USD", value="1.4"),
              NS(tag="CashBalance", currency="JPY", value="-5000")]
    class IB:
        def connect(self, *a, **k): pass
        def managedAccounts(self): return ["DU123"]
        def accountValues(self, a): return values
        def positions(self, a): return [NS(position=3, contract=NS(symbol="AAPL", secType="STK"))]
        def qualifyContracts(self, c): pass
        def placeOrder(self, c, o): placed.append(o); return NS(orderStatus=NS(status="Submitted"))
        def sleep(self, s): pass
    fake = types.ModuleType("ib_async")
    fake.IB, fake.Stock, fake.Forex = IB, lambda *a: a, lambda *a: a
    fake.MarketOrder = lambda side, qty, tif: (side, qty)
    sys.modules["ib_async"] = fake
    b = brokers.IBKR("i", {"assets": {"AAPL": {"cls": "stock", "symbol": "AAPL"}, "CAD": {"cls": "forex", "symbol": "USDCAD", "invert": True},
                                      "JPY": {"cls": "forex", "symbol": "USDJPY", "invert": True}}})
    assert "CAD" not in b.assets and abs(b.equity() - 10000) < 1e-9 and b.position("JPY") == -5000 and b.position("AAPL") == 3
    b.order("AAPL", -2.7)
    assert placed == [("SELL", 2)] and b.is_practice()
    print("ibkr: ok")

def test_ccxt():
    sent = []
    class Kraken:
        def __init__(self, c): self.markets = {"BTC/USD": {}}
        def load_markets(self): pass
        def fetch_balance(self): return {"total": {"USD": 1000, "BTC": 0.01}}
        def fetch_ticker(self, s): return {"last": 50000}
        def market(self, s): return {"limits": {"amount": {"min": 0.0001}}}
        def amount_to_precision(self, s, x): return f"{x:.8f}"
        def create_order(self, *a): sent.append(a); return {"id": 1}
    fake = types.ModuleType("ccxt"); fake.kraken = Kraken
    sys.modules["ccxt"] = fake
    b = brokers.Crypto("c", {"assets": {"BTC": {"cls": "crypto", "symbol": "BTC/USD"}}})
    assert b.equity() == 1500 and not b.is_practice()
    b.order("BTC", -5)                         # never sells more than you own
    assert sent[-1][2:] == ("sell", 0.01)
    print("crypto: ok")

if __name__ == "__main__":
    test_paper(); test_mt5(); test_ibkr(); test_ccxt()
