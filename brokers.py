"""Broker connectors. Every broker speaks the same language:
  history(assets) -> DataFrame(date,symbol,cls,close,high,low)   prices in USD per unit
  price(asset), position(asset) -> signed units, order(asset, signed_units) -> text
  equity() -> account value in USD, is_practice() -> bool
"""
import json
import math
import os
from pathlib import Path
import pandas as pd
from core import ROOT, COST

def bars(asset, cls, dates, close, high, low):
    return pd.DataFrame({"date": pd.to_datetime(list(dates)), "symbol": asset, "cls": cls,
                         "close": list(close), "high": list(high), "low": list(low)})

class Broker:
    def __init__(self, name, cfg):
        self.name, self.cfg, self.assets = name, cfg, cfg["assets"]   # asset -> {"cls":..., ...}
    def close(self): pass
    def has_open_orders(self): return False

class Paper(Broker):
    """Pretend account. No broker needed; fills at the latest price in data/prices.csv."""
    def __init__(self, name, cfg):
        super().__init__(name, cfg)
        self.file = ROOT / f"paper_{name}.json"
        self.data = pd.read_csv(ROOT / "data" / "prices.csv", parse_dates=["date"])
        self.state = json.loads(self.file.read_text()) if self.file.exists() else {"cash": 0.0, "units": {}}

    def save(self): self.file.write_text(json.dumps(self.state, indent=2))
    def deposit(self, usd):
        self.state["cash"] += usd
        self.save()
    def history(self, assets): return self.data[self.data.symbol.isin(assets)]
    def price(self, a): return float(self.data[self.data.symbol == a].sort_values("date").close.iloc[-1])
    def position(self, a): return self.state["units"].get(a, 0.0)
    def equity(self):
        return self.state["cash"] + sum(u * self.price(a) for a, u in self.state["units"].items())
    def is_practice(self): return True
    def order(self, a, units):
        px = self.price(a)
        self.state["cash"] -= units * px + abs(units * px) * COST[self.assets[a]["cls"]]
        self.state["units"][a] = self.position(a) + units
        self.save()
        return "paper fill"

class MT5(Broker):
    """MetaTrader 5. Windows only: pip install MetaTrader5, keep the terminal open and logged in."""
    def __init__(self, name, cfg):
        super().__init__(name, cfg)
        import MetaTrader5 as mt5
        self.mt5 = mt5
        if not mt5.initialize():
            raise SystemExit(f"MetaTrader 5 did not start: {mt5.last_error()}")
        for a, s in self.assets.items():
            if not mt5.symbol_select(s["symbol"], True):
                raise SystemExit(f"Your MT5 broker has no symbol {s['symbol']} (for {a}). Edit config.json.")

    def close(self): self.mt5.shutdown()

    def _mid(self, symbol):
        t = self.mt5.symbol_info_tick(symbol)
        return (t.bid + t.ask) / 2

    def history(self, assets):
        out = []
        for a in assets:
            s = self.assets[a]
            r = pd.DataFrame(self.mt5.copy_rates_from_pos(s["symbol"], self.mt5.TIMEFRAME_D1, 1, 1000))
            if r.empty:
                continue
            c, h, l = r.close, r.high, r.low
            if s.get("invert"):
                c, h, l = 1 / r.close, 1 / r.low, 1 / r.high
            out.append(bars(a, s["cls"], pd.to_datetime(r.time, unit="s").dt.normalize(), c, h, l))
        return pd.concat(out)

    def price(self, a):
        mid = self._mid(self.assets[a]["symbol"])
        return 1 / mid if self.assets[a].get("invert") else mid

    def position(self, a):
        s = self.assets[a]
        info = self.mt5.symbol_info(s["symbol"])
        lots = sum(p.volume if p.type == self.mt5.POSITION_TYPE_BUY else -p.volume
                   for p in (self.mt5.positions_get(symbol=s["symbol"]) or []))
        units = lots * info.trade_contract_size
        # USDJPY-style: one lot is USD, and buying the pair means selling the foreign currency
        return -units / self.price(a) if s.get("invert") else units

    def equity(self):
        acc = self.mt5.account_info()
        if acc.currency == "USD":
            return acc.equity
        self.mt5.symbol_select("USD" + acc.currency, True)
        return acc.equity / self._mid("USD" + acc.currency)

    def is_practice(self):
        return self.mt5.account_info().trade_mode == self.mt5.ACCOUNT_TRADE_MODE_DEMO

    def order(self, a, units):
        mt5, s = self.mt5, self.assets[a]
        sym = s["symbol"]
        info = mt5.symbol_info(sym)
        if s.get("invert"):
            units = -units * self.price(a)
        buy = units > 0
        step = info.volume_step
        lots = math.floor(abs(units) / info.trade_contract_size / step + 1e-9) * step
        if lots < info.volume_min:
            return "skipped: below broker minimum"
        mode = (mt5.ORDER_FILLING_FOK if info.filling_mode & 1 else
                mt5.ORDER_FILLING_IOC if info.filling_mode & 2 else mt5.ORDER_FILLING_RETURN)

        def send(volume, ticket=None):
            tick = mt5.symbol_info_tick(sym)
            req = {"action": mt5.TRADE_ACTION_DEAL, "symbol": sym, "volume": round(volume, 8),
                   "type": mt5.ORDER_TYPE_BUY if buy else mt5.ORDER_TYPE_SELL,
                   "price": tick.ask if buy else tick.bid, "deviation": 20, "magic": 302230,
                   "type_filling": mode}
            if ticket:
                req["position"] = ticket
            res = mt5.order_send(req)
            return "filled" if res and res.retcode == mt5.TRADE_RETCODE_DONE else f"REJECTED {res}"

        results = []
        opposite = mt5.POSITION_TYPE_SELL if buy else mt5.POSITION_TYPE_BUY
        for p in (mt5.positions_get(symbol=sym) or []):      # close opposite positions first
            if p.type == opposite and lots > 1e-9:
                v = min(lots, p.volume)
                results.append(send(v, p.ticket))
                lots -= v
        if lots >= info.volume_min - 1e-9:
            results.append(send(lots))
        return ", ".join(results)

class IBKR(Broker):
    """Interactive Brokers (stocks, ETFs, currencies). pip install ib_async, run TWS or IB Gateway."""
    def __init__(self, name, cfg):
        super().__init__(name, cfg)
        import ib_async
        self.lib, self.ib = ib_async, ib_async.IB()
        self.ib.connect(cfg.get("host", "127.0.0.1"), cfg.get("port", 7497), clientId=cfg.get("client_id", 17))
        self.account = self.ib.managedAccounts()[0]
        base = [v.currency for v in self.ib.accountValues(self.account) if v.tag == "NetLiquidation"]
        self.base = base[0] if base else "USD"
        if self.base in self.assets:       # your deposit currency is cash, not a trade
            print(f"  {self.base} is your account currency, so it is not traded")
            del self.assets[self.base]
        self.cache = {}

    def close(self): self.ib.disconnect()

    def _contract(self, a):
        if a not in self.cache:
            s = self.assets[a]
            c = (self.lib.Forex(s["symbol"]) if s["cls"] == "forex"
                 else self.lib.Stock(s["symbol"], "SMART", "USD"))
            self.ib.qualifyContracts(c)
            self.cache[a] = c
        return self.cache[a]

    def history(self, assets):
        out = []
        for a in assets:
            s = self.assets[a]
            r = self.ib.reqHistoricalData(self._contract(a), "", "4 Y", "1 day",
                                          "MIDPOINT" if s["cls"] == "forex" else "ADJUSTED_LAST", True)
            if not r:
                print(f"  no history for {a} (check market data permissions)")
                continue
            d = self.lib.util.df(r)
            d = d[pd.to_datetime(d.date) < pd.Timestamp.now().normalize()]
            c, h, l = d.close, d.high, d.low
            if s.get("invert"):
                c, h, l = 1 / d.close, 1 / d.low, 1 / d.high
            out.append(bars(a, s["cls"], d.date, c, h, l))
        return pd.concat(out)

    def price(self, a):
        r = self.ib.reqHistoricalData(self._contract(a), "", "5 D", "1 day",
                                      "MIDPOINT" if self.assets[a]["cls"] == "forex" else "TRADES", False)
        px = r[-1].close
        return 1 / px if self.assets[a].get("invert") else px

    def position(self, a):
        s = self.assets[a]
        if s["cls"] == "forex":            # IBKR reports currency trades as cash balances
            return sum(float(v.value) for v in self.ib.accountValues(self.account)
                       if v.tag == "CashBalance" and v.currency == a)
        return sum(p.position for p in self.ib.positions(self.account)
                   if p.contract.symbol == s["symbol"] and p.contract.secType == "STK")

    def equity(self):
        vals = self.ib.accountValues(self.account)
        net = next(float(v.value) for v in vals if v.tag == "NetLiquidation")
        if self.base == "USD":
            return net
        rate = next(float(v.value) for v in vals if v.tag == "ExchangeRate" and v.currency == "USD")
        return net / rate

    def is_practice(self): return self.account.startswith("D")

    def has_open_orders(self): return bool(self.ib.reqAllOpenOrders())

    def order(self, a, units):
        s = self.assets[a]
        if s.get("invert"):
            units = -units * self.price(a)
        qty = int(abs(units))              # whole units only
        if qty == 0:
            return "skipped: less than one share/unit"
        o = self.lib.MarketOrder("BUY" if units > 0 else "SELL", qty, tif="DAY")
        t = self.ib.placeOrder(self._contract(a), o)
        self.ib.sleep(2)
        return t.orderStatus.status

class Crypto(Broker):
    """Any exchange supported by ccxt (spot, long only). pip install ccxt. Keys come from environment variables."""
    def __init__(self, name, cfg):
        super().__init__(name, cfg)
        import ccxt
        ex = cfg.get("exchange", "kraken")
        self.ex = getattr(ccxt, ex)({"apiKey": os.environ.get(f"{ex.upper()}_KEY"),
                                     "secret": os.environ.get(f"{ex.upper()}_SECRET"), "enableRateLimit": True})
        if cfg.get("sandbox"):
            self.ex.set_sandbox_mode(True)
        self.ex.load_markets()
        for a in list(self.assets):
            if self.assets[a]["symbol"] not in self.ex.markets:
                print(f"  {ex} has no market {self.assets[a]['symbol']}; skipping {a}")
                del self.assets[a]

    def history(self, assets):
        out = []
        for a in assets:
            d = pd.DataFrame(self.ex.fetch_ohlcv(self.assets[a]["symbol"], "1d", limit=720),
                             columns=["t", "o", "h", "l", "c", "v"])
            dates = pd.to_datetime(d.t, unit="ms")
            d, dates = d[:-1], dates[:-1]          # last candle is still forming
            out.append(bars(a, "crypto", dates, d.c, d.h, d.l))
        return pd.concat(out)

    def price(self, a): return self.ex.fetch_ticker(self.assets[a]["symbol"])["last"]
    def position(self, a):
        return float(self.ex.fetch_balance()["total"].get(self.assets[a]["symbol"].split("/")[0], 0) or 0)
    def equity(self):
        bal = self.ex.fetch_balance()["total"]
        quotes = {s["symbol"].split("/")[1] for s in self.assets.values()} or {"USD"}
        total = sum(float(bal.get(q, 0) or 0) for q in quotes)
        for a, s in self.assets.items():
            units = float(bal.get(s["symbol"].split("/")[0], 0) or 0)
            total += units * self.price(a) if units else 0
        return total
    def is_practice(self): return bool(self.cfg.get("sandbox"))
    def has_open_orders(self):
        return any(self.ex.fetch_open_orders(s["symbol"]) for s in self.assets.values())
    def order(self, a, units):
        sym = self.assets[a]["symbol"]
        if units < 0:
            units = -min(-units, self.position(a))
        m = self.ex.market(sym)
        floor = (m["limits"]["amount"]["min"] or 0)
        if abs(units) <= floor:
            return "skipped: below exchange minimum"
        qty = float(self.ex.amount_to_precision(sym, abs(units)))
        o = self.ex.create_order(sym, "market", "buy" if units > 0 else "sell", qty)
        return f"sent {o.get('id')}"

TYPES = {"paper": Paper, "mt5": MT5, "ibkr": IBKR, "ccxt": Crypto}
