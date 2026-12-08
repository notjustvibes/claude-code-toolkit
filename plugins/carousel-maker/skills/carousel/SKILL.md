---
name: carousel
description: Turns a topic, notes, or an existing post into a carousel (Instagram, LinkedIn) and renders the slides as PNG. Use when the user asks for a carousel, slides for social media, or "turn this into a post".
---
# Carousel from Markdown

1. Write the slides in a Markdown file. Separate slides with a line that has only `---`.
   - Slide 1 is the hook: one short claim or question, at most 8 words in the title.
   - One idea per slide. At most about 40 words per slide. Code blocks at most 8 lines.
   - The last slide is a clear ask (save, follow, comment a word).
   - Only claim what the user actually did or can show. No invented numbers or results.
2. Show the user the Markdown and wait for their OK or changes before rendering.
3. Render:
   `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/carousel.py" post.md --out slides/ --brand brand.json`
   `brand.json` is optional: `{"handle": "@name", "background": "#0f0f14", "accent": "#a78bfa", "font": "..."}`. Size defaults to 1080x1350 (Instagram portrait).
4. Open 2 or 3 PNGs and check them: no text cut off at the bottom, code readable, right-to-left slides aligned to the right. If something overflows, shorten the text; don't shrink the font.
5. Write the caption separately (first line = the hook, then 2 to 4 short lines, then the ask).

Direction is set per slide automatically: Arabic/Hebrew slides render right-to-left, code always stays left-to-right.
