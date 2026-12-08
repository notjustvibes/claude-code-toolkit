# price-watch

"Tell me when it's under $300." "Tell me when the clinic page shows new slots." One small script, standard library only.

```
python3 watch/watch.py add "Kettle" https://shop.example.com/kettle --below 300
python3 watch/watch.py add "Clinic slots" https://clinic.example.com/book --change
python3 watch/watch.py check
```

- **Price**: finds the price from JSON-LD, `og:price` or `itemprop="price"`, or from your own `--pattern`. Alerts once when it crosses your target, or on any drop if you didn't set a target. Keeps a price history.
- **Change**: hashes the visible text (scripts and styles ignored), or only the part you select with `--pattern`.
- **Notifications**: terminal, desktop (macOS / `notify-send`), and phone through [ntfy](https://ntfy.sh) if `NTFY_TOPIC` is set.
- **Polite**: obeys robots.txt, sends an honest User-Agent, and checks each page at most every 6 hours by default (never less than 1 hour). Only watch sites whose terms allow it.

Run `check` from cron or a scheduled task. The `price-watch` skill sets it all up from one sentence.
