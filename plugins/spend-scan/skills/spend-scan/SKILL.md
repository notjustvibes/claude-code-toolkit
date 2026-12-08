---
name: spend-scan
description: Analyzes the user's bank or credit card CSV exports locally - spending by category and month, top merchants, and recurring charges (subscriptions). Use when the user shares a bank/card export or asks where their money goes or what subscriptions they pay for.
---
# spend-scan

Privacy first: this is the user's financial data. Read and process it only on their machine with the script below. Don't paste raw transactions into your answer beyond what's needed, and don't send them to any web service.

1. Run on all the files the user gave you (several months or several cards together is fine):
   `python3 "${CLAUDE_PLUGIN_ROOT}/scan/spend.py" FILE1.csv FILE2.csv --html spend-report.html --json`
   If the bank exports only .xlsx, ask the user to export as CSV.
2. If it fails to find the columns, open the first 15 lines of the file, tell the user what you see, and ask which columns are date, description and amount.
3. Report in this order:
   - Recurring charges, with the yearly total. Ask: "Do you still use all of these?"
   - Top 3 categories and how they changed by month.
   - Anything surprising (a one-time large charge, a duplicate charge on the same day).
4. Many transactions in "Other"? Suggest rules, show them, and after the user agrees, write them to `rules.json` (`{"Category": ["keyword", ...]}`) and run again with `--rules rules.json`.
5. Describe; don't advise on investments, loans, or taxes. Say "not financial advice" if the user asks what they should do with money.
