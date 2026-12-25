# Day 9: Fix a Broken Cookiecutter Template for ML Projects

**Symptom:** `TemplateSyntaxError: expected token 'end of statement block', got '='`
**Root cause:** one equals sign where a comparison needs two.
**Tools:** Cookiecutter, Jinja2

## Problem

The template had to generate a project whose `requirements.txt` depends on the chosen framework: scikit-learn, PyTorch or TensorFlow.

## Root cause

```text
jinja2.exceptions.TemplateSyntaxError: expected token 'end of statement block', got '='
  File "requirements.txt", line 1
    {% if cookiecutter.ml_framework = 'sklearn' %}
```

In Jinja2, as in Python, `=` assigns and `==` compares.

## Fix

```diff
-{% if cookiecutter.ml_framework = 'sklearn' %}
+{% if cookiecutter.ml_framework == 'sklearn' %}
```

```bash
cookiecutter mlops-template/ -o . --no-input project_name=churn-model ml_framework=sklearn
```

Full template: [`solution/`](solution/)

## Verify

The [tests](../../tests/test_foundations.py) generate a project for all three frameworks and check the files, folders and contents.

## Lesson

Read a long traceback from the bottom. The last lines named the file, the line and the exact character; everything above was library code.

## Production notes

*Added afterwards; not part of the lab.*

- **Empty folders disappear in Git.** I added `.gitkeep` files, because `data/`, `models/`, `src/` and `tests/` would otherwise be missing for anyone who clones the template.
- Test every choice in the template. The lab only generated the `sklearn` version, so a mistake in the others could go unnoticed.
- The generated file has blank lines where the `{% %}` tags were. Use `{%- ... %}` if you want them removed.
- Projects do not update when the template changes. Tools such as Cruft or Copier can help with that.
