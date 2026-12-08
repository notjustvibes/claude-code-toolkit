# carousel-maker

Write a carousel as Markdown, get 1080x1350 PNG slides. Uses the Chrome or Chromium you already have, no other dependencies.

~~~markdown
# Claude Code just overwrote my file.
Here's the 1 hook that makes it undoable →
---
## The hook
```json
{"matcher": "Edit|Write"}
```
~~~

```
python3 scripts/carousel.py post.md --out slides/ --brand brand.json
```

- `---` separates slides. Supports titles, subtitles, lists, **bold**, `inline code`, code blocks and `>` highlight boxes.
- Brand file (optional): handle, colors, fonts, size, base font size.
- Right-to-left slides (Arabic, Hebrew, Persian) are detected automatically. Code stays left-to-right.
- `--html-only` writes the HTML without rendering, if you want to tweak it in a browser.
- Chrome not found? Set `CHROME_PATH`.

The `carousel` skill lets Claude write the slides with you, show them for approval, render and check them.
