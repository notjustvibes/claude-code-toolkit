---
name: filings
description: Reads US company filings from SEC EDGAR (10-K, 10-Q, 8-K) and summarizes the facts in them. Use when the user asks what a public company reported, or wants a filing summarized.
---
1. The SEC requires a contact in the User-Agent. If `SEC_USER_AGENT` is not set, ask the user to set it (`"Name email@example.com"`) in their shell before starting Claude Code.
2. `find_company` → `list_filings` (filter forms) → `read_filing` on the document URL.
3. Summarize facts only: what was reported, the numbers with their period, and the section they came from. Quote exact figures. Say clearly when something is not in the filing.
4. No opinions on whether to buy or sell, and no price predictions.
