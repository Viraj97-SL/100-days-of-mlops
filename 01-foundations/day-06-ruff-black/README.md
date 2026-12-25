# Day 6: Fix a Broken Ruff and Black Configuration

**Symptom:** `ruff check` and `black --check` both fail.
**Root cause:** incomplete tool settings and unformatted source files.
**Tools:** Ruff, Black

## Problem

Both tools had to use a 120-character line limit. Ruff had to check the `E`, `F`, `W` and `I` rules, configured under `[tool.ruff.lint]`. My notes do not record the original settings.

## Fix

```toml
[tool.black]
line-length = 120

[tool.ruff]
line-length = 120

[tool.ruff.lint]
select = ["E", "F", "W", "I"]
```

```bash
ruff check src/ --fix    # sort imports, remove unused ones
black src/               # reformat
```

Full file: [`solution/pyproject.toml`](solution/pyproject.toml)

## Verify

```bash
ruff check src/
black --check src/
```

The [tests](../../tests/test_foundations.py) apply this config to a deliberately messy file and check that both commands pass.

## Lesson

| Rule | Catches |
|---|---|
| `E`, `W` | Style errors and warnings |
| `F` | Likely bugs, such as unused imports and undefined names |
| `I` | Unsorted imports |

Black changes how code looks. Ruff also finds mistakes. Keep the line limit the same in both.

## Production notes

*Added afterwards; not part of the lab.*

- `ruff format` can replace Black, leaving one tool to install and configure.
- Pin the tool versions. A new release can change its rules and fail CI with no code change.
- Review what `--fix` changed. An import that looks unused may be there for its side effects.
