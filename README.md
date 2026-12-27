# Ultimate Trading Script

30 strategies, a 10-year tournament, and a bot that trades the winner.

## Read this before using real money
- **The winner is "hold everything, sized by risk".** 29 cleverer ideas did not beat it on return per unit of risk.
- **The test flatters it.** The stock and coin lists were chosen today, so they are known survivors (NVDA, BTC...).
- **Picking a past winner is unreliable.** The best strategy on years 1-7 (turn-of-month) ranked 28th of 30 in years 8-10.
- **Costs left out:** currency interest differences (about 59% of the champion's money is in currencies, on average),
  taxes, currency conversion, data fees. Oil is tested on spot prices, which you cannot buy directly.
- Past results do not predict future ones. You can lose money. This is not financial advice.

## Tournament (23 May 2016 to 23 May 2026, $10,000 start, after trading costs, no leverage)
| Rank | Strategy | Ends with | Per year | Worst fall |
|---|---|---|---|---|
| 1 | Risk parity (champion) | $33,446 | 12.8% | -25.9% |
| 2 | Dual momentum | $24,236 | 9.3% | -13.7% |
| 3 | Machine learning | $22,499 | 8.5% | -23.4% |

All 30: `results/leaderboard.csv`. Without stocks the champion ends at $28,504; on currencies and oil alone, $11,075.
Dual momentum is worth a look if a 26% fall would be too much: set `"strategy": "strategies/s24_dual_momentum.py"` in config.json.

## Start (practice money)
Install Python 3.10+, open a terminal in this folder:

    pip install -r requirements.txt
    python fetch_data.py
    python bot.py --deposit 25000          # pretend money
    python bot.py                          # preview orders
    python bot.py --execute                # place them (pretend)

The free crypto data stops in May 2026, so the pretend account buys no crypto. A real exchange connection has live prices.

## Connect a real broker
No single account trades every market, so there is one connector per platform. Each account is sized on its own.

| Account name | Platform | Trades here | Setup |
|---|---|---|---|
| `metatrader` | MetaTrader 5 (Windows) | currencies, oil | Log the terminal into a **demo** account, enable algo trading. Check symbol names in config.json. |
| `ibkr` | Interactive Brokers | US-listed stocks, currencies, oil ETFs | Run TWS in **paper** mode, enable API (port 7497), use a margin account. |
| `crypto` | Kraken (or another ccxt exchange) | crypto | Create an API key with trading only, **no withdrawals**. Set KRAKEN_KEY and KRAKEN_SECRET. Fund in USD. |

    python bot.py --account ibkr              # preview
    python bot.py --account ibkr --execute    # trade

Kraken has no practice mode here: `--execute` on it needs `"allow_real_money": true`.
Real money on any account needs that setting. To move to real IBKR, also change the port (usually 7496).

**Adding money:** deposit through the broker; the bot sizes to the new balance on its next run.
Do not use one account for other trading: the bot treats holdings in its listed assets as its own
(including foreign cash balances at IBKR).

**Canada:** Interactive Brokers Canada does not allow API orders for Canadian-listed securities. Everything listed here is US-listed.
Check that your MT5 broker and exchange accept residents of your province.

**Size:** IBKR orders are whole shares here, so small accounts will miss expensive stocks. Try the paper account first.

## Run it daily
Windows Task Scheduler or cron, weekdays after 5 pm New York time, with the computer on and the platform logged in:

    python bot.py --account ibkr --execute

## Safety stop
If equity falls 30% from its peak, the bot closes its positions and stays out until `python bot.py --account NAME --reset`.
It checks only when it runs. Also run `--reset` after withdrawing money, or the withdrawal looks like a loss.
`--flatten --execute` closes everything on demand.

## What is tested
`tests/test_no_lookahead.py`: no strategy uses future prices. `tests/test_bot.py`: bot and connectors against
**fake** brokers. None has been run against a real or demo broker account, so do that first and watch it for a few weeks.

## Not covered
Options, futures contracts, bonds, high-frequency, arbitrage, market making and news trading: the free daily
data cannot test them honestly. Natural gas was dropped because its spot spikes create profits nobody could capture.

## Data
US stocks: github.com/Pubmarks/datasets. Crypto: github.com/coinmetrics/data (check its licence for non-personal use).
Currencies and oil: github.com/datasets.
