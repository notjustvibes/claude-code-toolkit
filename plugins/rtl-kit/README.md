# rtl-kit

More than 600 million people write right-to-left (Arabic, Hebrew, Persian, Urdu). AI-generated UIs usually break for them: `margin-left` everywhere, arrows pointing the wrong way, numbers and punctuation jumping around.

This plugin has two parts:

- **`rtl-ready` skill**: the rules Claude follows when it builds or fixes an RTL UI (logical CSS, Tailwind logical classes, `<bdi>`, which icons to mirror), plus a check before it says "done".
- **`rtl_lint.py`**: a zero-dependency linter that flags physical CSS and Tailwind classes and suggests the logical replacement.

```
$ python3 scripts/rtl_lint.py src
src/Header.tsx:12: [tailwind] 'ml-4' is physical. Use 'ms-4'
src/styles.css:3: [css] 'text-align: left' is physical. Use 'text-align: start'

2 RTL issue(s)
```

It exits with 1 when it finds problems, so you can add it to CI or a test script. Add `rtl-ignore` on a line to skip it. `--json` gives machine-readable output.

Covers: `.css .scss .sass .less .html .jsx .tsx .js .ts .vue .svelte .astro`. Skips `node_modules`, `dist`, `build` and similar.
