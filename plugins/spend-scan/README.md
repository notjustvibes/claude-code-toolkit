# spend-scan

Drop your bank or credit card CSV exports in, get a report of where the money went and which subscriptions you're still paying for. **Everything runs locally**, standard library only.

```
$ python3 scan/spend.py jan.csv feb.csv mar.csv --html report.html
212 transactions, 2025-01-01 to 2025-03-31. Spent 9,843.20.
  recurring: NETFLIX.COM 866-579 (monthly) 15.49 -> 185.88/year
  recurring: SPOTIFY P1234 (monthly) 11.99 -> 143.88/year
Report: report.html
```

- **Finds the columns by itself**: skips preamble rows, works with English and Hebrew headers (more are easy to add), one amount column or separate debit/credit, `,` `;` or tab, UTF-8 / Windows-1255 / Latin-1, `1,250.40` and `1.250,40`.
- **Categories**: built-in keyword rules plus your own `rules.json` (`{"Kids": ["toy store"]}`), checked first.
- **Recurring charges**: same merchant, about weekly, monthly or yearly, amount within 20%.
- **Report**: an HTML page with recurring charges, categories, months and top merchants.

The `spend-scan` skill lets you just say "here are my card statements, what am I paying for every month?".

Not financial advice.
