---
name: cv-tailor
description: Tailors the user's CV/resume to a specific job ad - honest rewording, keyword coverage, and a PDF - without inventing experience. Use when the user shares a CV and a job posting, or asks to adapt their resume for a role.
---
# Tailor a CV, honestly

Hard rule: **never add experience, numbers, employers, titles, dates, degrees or tools the user didn't give you.** You may reorder, cut, and reword.

1. Get the CV (Markdown, text, or a PDF/DOCX you convert to Markdown) and the job ad text. Save them as `cv.md` and `job.txt`.
2. Coverage before: `python3 "${CLAUDE_PLUGIN_ROOT}/cv/cvtools.py" keywords job.txt cv.md`
3. Ask the user about each missing term that matters: "Have you used Kubernetes? Where?" Use only what they confirm.
4. Write `cv-tailored.md`:
   - Summary: 2-3 lines aimed at this role.
   - Order the bullets so the most relevant come first. Cut what doesn't help for this role. One page for under ~10 years of experience.
   - Use the job ad's words for things the user really did ("REST APIs" not "web endpoints").
   - Keep the language the user wants (the ad's language is the default). Right-to-left languages render correctly.
5. Honesty check, must pass: `python3 "${CLAUDE_PLUGIN_ROOT}/cv/cvtools.py" claims cv.md cv-tailored.md`
   Every flagged item must be removed, or confirmed by the user and added to `cv.md` first.
6. Coverage after (step 2 on the new file). Report the before and after numbers.
7. PDF: `python3 "${CLAUDE_PLUGIN_ROOT}/cv/cvtools.py" pdf cv-tailored.md`
