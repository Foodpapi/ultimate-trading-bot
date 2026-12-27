"""Download daily price history from public GitHub datasets into ./data/prices.csv (long format)."""
import io, os, sys, urllib.request
import pandas as pd

STOCKS = "AAPL ACN ADBE CRM DELL GOOG INTU LRCX META MSFT NFLX NVDA ORCL QCOM RMD SAP TSLA TSM UBER".split()
CRYPTO = "btc eth ltc xrp ada doge bch link xlm".split()
FX = {"Australia": "AUD", "Canada": "CAD", "Denmark": "DKK", "Euro": "EUR", "Japan": "JPY", "Mexico": "MXN",
      "New Zealand": "NZD", "Norway": "NOK", "Singapore": "SGD", "South Africa": "ZAR", "Sweden": "SEK",
      "Switzerland": "CHF", "United Kingdom": "GBP"}
USD_PER_UNIT_EXPECTED = {"EUR", "GBP", "AUD", "NZD"}
RAW = "https://raw.githubusercontent.com/"

def get(url):
    with urllib.request.urlopen(url, timeout=120) as r:
        return pd.read_csv(io.BytesIO(r.read()), low_memory=False)

def frame(sym, cls, date, close, high=None, low=None):
    return pd.DataFrame({"date": pd.to_datetime(date).dt.tz_localize(None), "symbol": sym, "cls": cls,
                         "close": close, "high": close if high is None else high,
                         "low": close if low is None else low})

def main():
    out = []
    for s in STOCKS:
        d = get(f"https://media.githubusercontent.com/media/Pubmarks/datasets/main/data/stocks/{s}/ohlcv.csv")
        d.columns = [c.lower().replace(" ", "_") for c in d.columns]
        adj = next((c for c in ("adj_close", "adjclose", "adjusted_close") if c in d), "close")
        k = d[adj] / d["close"]  # apply the same split/dividend adjustment to high and low
        out.append(frame(s, "stock", d["date"], d[adj], d["high"] * k, d["low"] * k))
        print("stock", s, adj, len(d))
    for a in CRYPTO:
        d = get(RAW + f"coinmetrics/data/master/csv/{a}.csv")
        col = "PriceUSD" if "PriceUSD" in d else "ReferenceRateUSD"
        out.append(frame(a.upper(), "crypto", d["time"], d[col]))
        print("crypto", a)
    fx = get(RAW + "datasets/exchange-rates/main/data/daily.csv")
    for country, code in FX.items():
        d = fx[fx.Country == country].reset_index(drop=True)
        rate = d["Exchange rate"].astype(float)
        last = rate.dropna().iloc[-1]
        # Store every currency as USD per 1 unit. Detect the quoting direction of EUR/GBP/AUD/NZD.
        inverted = not (code in USD_PER_UNIT_EXPECTED and (last > 1 if code in ("EUR", "GBP") else last < 1))
        out.append(frame(code, "forex", d["Date"], 1 / rate if inverted else rate))
        print("forex", code, "last raw", last, "inverted" if inverted else "as is")
    for sym, repo, f in [("WTI", "oil-prices", "wti-daily"), ("BRENT", "oil-prices", "brent-daily")
                         ]:
        d = get(RAW + f"datasets/{repo}/main/data/{f}.csv")
        out.append(frame(sym, "commodity", d["Date"], d["Price"]))
    p = pd.concat(out).dropna(subset=["close"])
    p = p[(p.close > 0) & (p.date >= "2012-01-01")]
    os.makedirs("data", exist_ok=True)
    p.to_csv("data/prices.csv", index=False)
    print(p.groupby("symbol").date.agg(["min", "max", "count"]).to_string())

if __name__ == "__main__":
    main()
