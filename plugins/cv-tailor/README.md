# cv-tailor

Tailor a CV to a job ad with Claude, **without letting it invent anything**.

| Command | What it does |
|---|---|
| `cvtools.py keywords job.txt cv.md` | Top terms from the job ad, which ones your CV has, which are missing |
| `cvtools.py claims cv.md cv-tailored.md` | Every number, year, name or tool in the tailored CV that isn't in your original. Exits 1 if there are any |
| `cvtools.py pdf cv-tailored.md` | A clean one-column A4 PDF via Chrome. Right-to-left CVs (Hebrew, Arabic) are laid out correctly |

```
$ python3 cv/cvtools.py claims cv.md cv-tailored.md
Check these. They are in the tailored CV but not in the original:
  [number] 60%
  [name] Kubernetes
```

The `cv-tailor` skill runs the whole flow: asks you about missing skills instead of guessing, rewrites, runs the honesty check, and makes the PDF.

Standard library only (plus Chrome for the PDF).
