---
name: rtl-ready
description: Builds or fixes web UI so it works in right-to-left languages (Arabic, Hebrew, Persian, Urdu). Use when the user builds a UI in an RTL language, adds an RTL locale, or reports a mirrored or broken RTL layout.
---
# Making a UI RTL-ready

## Rules while writing code
1. Set direction at the root: `<html lang="ar" dir="rtl">` (or set `dir` from the active locale). Never rely on `text-align: right` to fake RTL.
2. Use logical CSS, never left/right:
   - `margin-inline-start/end`, `padding-inline-start/end`, `inset-inline-start/end`, `border-inline-start/end`, `text-align: start/end`.
   - Tailwind (v3.3+): `ms-* me-* ps-* pe-* start-* end-* border-s border-e rounded-s rounded-e text-start text-end`.
   - Use `gap-*` instead of `space-x-*`.
3. Mixed text: wrap user content, numbers, code, emails and URLs in `<bdi>` or `dir="auto"`, so punctuation and numbers don't jump to the wrong side. Phone numbers and code stay `dir="ltr"`.
4. Icons: mirror only icons that mean direction (back/forward arrows, chevrons, "reply"). Don't mirror logos, play buttons, checkmarks, or clocks. In Tailwind: `rtl:-scale-x-100`.
5. Forms: inputs for email, URL, code and numbers get `dir="ltr"`. Text inputs get `dir="auto"`.
6. Fonts: choose a font that has the script (for example Noto Sans Arabic / Noto Sans Hebrew / Vazirmatn) and raise line-height a little for Arabic script.

## Check before saying it's done
1. Run the linter on the source folder:
   `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/rtl_lint.py" src`
   It exits with 1 and lists file:line for each physical left/right rule. Fix them, or mark a line that must stay physical with a `rtl-ignore` comment and say why.
2. If the project has a test gate (`check.sh`, CI), offer to add the linter to it.
3. Look at the page in both directions. With Chrome installed:
   `google-chrome --headless --screenshot=rtl.png --window-size=1280,900 <url>`
   Then flip `dir` to `ltr`, take a second screenshot, and compare: the layout should mirror, text should read naturally, and numbers should stay readable.
