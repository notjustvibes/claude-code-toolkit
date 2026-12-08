---
name: trade-journal
description: Answers questions about the user's own trading history from broker CSV exports (win rate, P&L by symbol or holding time, open positions). Use when the user shares a broker export or asks about their past trades.
---
1. Import the file with the `import_trades` tool (generic CSV or Interactive Brokers export). Re-importing is safe.
2. If the user wants results in their home currency, ask for a CSV of daily rates (date,rate) and import it with `import_fx_rates`. Don't make up rates.
3. Answer with `journal_stats` (filters: symbol, held days, date range) and `list_round_trips`. Show the numbers and the filter you used.
4. Describe what the numbers show. Don't recommend trades, and don't compute taxes. If asked, say this is not tax advice and suggest an accountant.
