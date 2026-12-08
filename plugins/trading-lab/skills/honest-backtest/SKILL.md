---
name: honest-backtest
description: Checks whether a trading backtest can be trusted (lookahead bias, costs, out-of-sample, buy-and-hold baseline). Use when the user writes or shares a trading strategy or backtest, or asks if backtest results are real.
---
# Honest backtest

Never give buy/sell recommendations or predictions. This skill only checks whether a test is honest.

1. Put the strategy in a file with one function, `signals(bars)`, that returns one position per bar (1 long, 0 flat, -1 short). `bars` is a list of dicts with date, open, high, low, close, oldest first. The position at bar t is held from the close of t to the close of t+1.
2. Get a CSV of prices from the user (date, open, high, low, close). Don't invent data.
3. Run:
   `python3 "${CLAUDE_PLUGIN_ROOT}/lab/backtest_checks.py" strategy.py prices.csv --fee-bps 5 --slippage-bps 5`
   Ask the user for their real costs if they know them.
4. Read the report to the user plainly:
   - FAIL (lookahead): the strategy used data it could not have had. Find the line that peeks (usually `t+1`, `shift(-1)`, a full-series mean/max, or a signal based on the same bar's close but filled at that close). Fix it and run again.
   - Costs, out-of-sample and few-trades warnings: explain what each means for trusting the result.
   - Compare to buy-and-hold.
5. End with: "Not investment advice."
