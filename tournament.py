"""Run all 30 strategies over the same 10 years, crown a champion, and check how much to trust it."""
import importlib.util, json
import numpy as np
import pandas as pd
from core import ROOT, START, END, load, backtest, stats

SPLIT = "2023-05-23"    # reality check: what if we had picked a winner here and then traded it?

def load_strategy(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def main():
    m = load().upto(END)
    rows, rets = [], {}
    for p in sorted((ROOT / "strategies").glob("s*.py")):
        mod = load_strategy(p)
        r = backtest(m, mod.signal(m))
        rets[p.stem] = r
        full = stats(r)
        rows.append({"strategy": p.stem, "name": mod.NAME, **full,
                     "years_1_7_sharpe": stats(r, START, SPLIT)["sharpe"],
                     "years_8_10_sharpe": stats(r, SPLIT, END)["sharpe"],
                     "winning_years": int(((1 + r.loc[START:END]).resample("YE").prod() > 1).sum())})
        print(f"{p.stem:32s} sharpe {full['sharpe']:6.2f}")
    t = pd.DataFrame(rows).sort_values("sharpe", ascending=False).reset_index(drop=True)
    t.index += 1
    (ROOT / "results").mkdir(exist_ok=True)
    t.to_csv(ROOT / "results" / "leaderboard.csv", index_label="rank", float_format="%.2f")
    pd.DataFrame(rets).loc[START:END].to_csv(ROOT / "results" / "daily_returns.csv")
    champ = t.iloc[0].strategy
    early = t.sort_values("years_1_7_sharpe", ascending=False).iloc[0]
    late_rank = int((t.years_8_10_sharpe > early.years_8_10_sharpe).sum()) + 1
    info = {"champion": champ, "picked_on_years_1_7": early.strategy, "its_rank_in_years_8_10": late_rank,
            "rank_correlation_early_vs_late": round(float(t.years_1_7_sharpe.rank().corr(t.years_8_10_sharpe.rank())), 2)}
    (ROOT / "results" / "champion.json").write_text(json.dumps(info, indent=2))
    print(t.round(2).to_string()); print(json.dumps(info, indent=2))

if __name__ == "__main__":
    main()
