---
name: price-watch
description: Sets up a watch on a web page - alert when a price drops below a target or when a page changes (new appointments, back in stock, new announcement). Use when the user says "tell me when the price drops", "watch this page", or "let me know when X changes".
---
# price-watch

1. Ask for the URL and what counts as news: a target price ("below 300"), any price drop, or any change on the page.
2. Before adding, check that the site's terms allow automated access. If the site forbids it (many classifieds and ticket sites do), say so and don't add it. The script also obeys robots.txt.
3. Add it (config lives in the current folder unless the user picks another):
   - Price: `python3 "${CLAUDE_PLUGIN_ROOT}/watch/watch.py" add "Kettle" URL --below 300`
   - Change: `python3 "${CLAUDE_PLUGIN_ROOT}/watch/watch.py" add "Clinic slots" URL --change --pattern '(?s)<main.*?</main>'`
   Use `--pattern` (a regex with one group) when the price isn't found automatically, or to watch only part of a page.
4. Run once: `python3 "${CLAUDE_PLUGIN_ROOT}/watch/watch.py" check --force` and show the result. If "price not found", fetch the page, find the price in the HTML, and add a `--pattern`.
5. Scheduling: offer a cron line (`0 */6 * * * cd FOLDER && python3 .../watch.py check`) or a scheduled task. Never check more often than every hour; the default is every 6 hours.
6. Phone notifications: set `NTFY_TOPIC` to a hard-to-guess topic name and install the ntfy app.
