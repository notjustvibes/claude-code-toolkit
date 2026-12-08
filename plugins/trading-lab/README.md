# trading-lab

Tools for people who test trading ideas with Claude Code. **No advice, no predictions, no order execution.** They check your tests and report your own numbers.

| Part | What it does |
|---|---|
| `honest-backtest` skill + `lab/backtest_checks.py` | Catches lookahead bias by re-running the strategy with the future cut off, and shows returns before and after costs, in-sample vs out-of-sample, and vs buy-and-hold. |
| `trade-journal` skill + MCP tools | Imports broker CSVs (generic or Interactive Brokers) into a local SQLite file, matches round trips first-in-first-out, and answers "what's my win rate on trades held less than a day?". Optional home-currency conversion from your own rates file. |
| `filings` skill + MCP tools | Finds a US company on SEC EDGAR, lists its filings, and returns a filing as plain text for a fact-only summary. |

## The lookahead check

```
$ python3 lab/backtest_checks.py peeking_strategy.py prices.csv
honest-backtest: FAIL
  before costs       198.56%
  ...
! LOOKAHEAD: the signal changed at 40 sampled bar(s) when future data was removed. Results are not valid.
```

A strategy is a file with `signals(bars)` returning one position per bar. The checker calls it again on data cut at each sampled bar. If the decision for a past bar changes when the future is removed, the strategy is peeking.

## Setup

```
claude plugin install trading-lab@notjustvibes
export SEC_USER_AGENT="Your Name you@example.com"   # required by the SEC for EDGAR requests
```

The journal is stored in `~/.trading-lab/journal.db` (`TRADING_LAB_DB` to change it). Nothing leaves your machine, except the EDGAR requests.

Not investment or tax advice.
