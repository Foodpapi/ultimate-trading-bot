"""Trade the champion strategy with the money in your account.

  python bot.py --account paper --deposit 10000     put pretend money in
  python bot.py --account paper                     show what it would trade
  python bot.py --account paper --execute           do it
Run once per day after the US close (Task Scheduler on Windows, cron on Mac/Linux).
"""
import argparse, datetime as dt, json
import pandas as pd
from core import ROOT, NO_SHORT, make_market, weights
from brokers import TYPES
from tournament import load_strategy

def plan(broker, m, signal, equity, risk):
    """Return [(asset, units_to_trade, usd_value, target_weight)], sells first."""
    w = weights(m, signal(m)).iloc[-1]
    today = pd.Timestamp.today().normalize()
    orders = []
    for a in broker.assets:
        if a not in m.close.columns:
            continue
        last = m.close[a].last_valid_index()
        if not broker.cfg.get("type") == "paper" and (last is None or (today - last).days > 5):
            print(f"  {a}: price data is stale, leaving it alone")
            continue
        price = broker.price(a)
        target = w.get(a, 0.0)
        if broker.assets[a]["cls"] in NO_SHORT:
            target = max(target, 0.0)
        delta = target * equity / price - broker.position(a)
        usd = delta * price
        if abs(usd) >= max(risk["min_trade_usd"], risk["rebalance_band"] * equity) or (target == 0 and abs(usd) > 5):
            orders.append((a, delta, usd, target))
    return sorted(orders, key=lambda o: o[2])

def flatten(broker, execute):
    for a in broker.assets:
        units = broker.position(a)
        if abs(units) > 1e-9:
            print(f"  close {a}: {-units:.6f}  {broker.order(a, -units) if execute else '(preview)'}")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--account", default="paper", help="a name from config.json")
    ap.add_argument("--execute", action="store_true", help="send the orders (default: preview only)")
    ap.add_argument("--deposit", type=float, help="paper accounts only")
    ap.add_argument("--flatten", action="store_true", help="close every position the bot manages")
    ap.add_argument("--reset", action="store_true", help="clear the safety stop (also use after withdrawing money)")
    args = ap.parse_args()

    cfg = json.loads((ROOT / "config.json").read_text())
    acct, risk = cfg["accounts"][args.account], cfg["risk"]
    state_file = ROOT / f"state_{args.account}.json"
    if args.reset:
        state_file.unlink(missing_ok=True)
        print("safety stop cleared")
        return
    broker = TYPES[acct["type"]](args.account, acct)
    try:
        if args.deposit:
            if acct["type"] != "paper":
                raise SystemExit("Move real money through your broker's website. The bot never moves money.")
            broker.deposit(args.deposit)
            print(f"paper balance: ${broker.equity():,.2f}")
            return
        if args.execute and not broker.is_practice() and not acct.get("allow_real_money"):
            raise SystemExit('This is a REAL money account. Set "allow_real_money": true in config.json first.')
        if args.flatten:
            flatten(broker, args.execute)
            return
        if broker.has_open_orders():
            raise SystemExit("Orders are still open from earlier. Not adding more.")

        equity = broker.equity()
        if equity <= 0:
            raise SystemExit("The account is empty. Add money first.")
        state = json.loads(state_file.read_text()) if state_file.exists() else {"peak": equity, "halted": False}
        state["peak"] = max(state["peak"], equity)
        drawdown = 1 - equity / state["peak"]
        if state["halted"] or drawdown >= risk["max_drawdown_stop"]:
            print(f"SAFETY STOP: down {drawdown:.1%} from the peak. Closing positions and staying out.")
            flatten(broker, args.execute)
            if args.execute:
                state["halted"] = True
                state_file.write_text(json.dumps(state))
            return

        m = make_market(broker.history(list(broker.assets)))
        if acct["type"] == "paper":
            print(f"NOTE: paper prices are from {m.close.index[-1].date()}. Run fetch_data.py to refresh.")
        usable = min(equity, acct.get("capital_cap_usd") or equity)
        signal = load_strategy(ROOT / cfg["strategy"]).signal
        orders = plan(broker, m, signal, usable, risk)
        print(f"{args.account}: equity ${equity:,.2f}, trading with ${usable:,.2f}, {len(orders)} orders")
        for a, units, usd, target in orders:
            result = broker.order(a, units) if args.execute else "(preview)"
            print(f"  {'BUY ' if units > 0 else 'SELL'} {a:7s} ${abs(usd):>10,.2f}  target {target:6.1%}  {result}")
        if args.execute:
            state["last_run"] = dt.datetime.now().isoformat(timespec="seconds")
            state_file.write_text(json.dumps(state))
    finally:
        broker.close()

if __name__ == "__main__":
    main()
