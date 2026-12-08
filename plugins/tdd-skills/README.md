# tdd-skills

8 Claude Code skills for working test-first. They all expect a `check.sh` at your project root that runs your tests (see `templates/check.sh` at the repo root).

| Skill | When |
|---|---|
| `test-first` | New feature: 3 red tests, and only then code |
| `bug-hunt` | A bug: a test that reproduces it (red), a small fix, green |
| `edge-cases` | Finds up to 5 untested edge cases, writes tests for them, and doesn't fix without asking |
| `safe-refactor` | Cleaning up code: green before, green after, tests untouched |
| `review-diff` | Reviews changes before saving. Reports, doesn't fix on its own |
| `explain-code` | Explains code in plain language, with a worked example. Doesn't change files |
| `write-readme` | A README built from the code and tests, without inventing features |
| `commit-message` | A commit message, only if the tests are green. Leaves the commit itself to you |

## Install

```
/plugin install tdd-skills --marketplace notjustvibes/claude-code-toolkit
```
