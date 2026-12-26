# Day 9: Fix a Broken Cookiecutter Template for ML Projects

**Time:** 40 minutes · **Tools:** Cookiecutter, Jinja2

## What you will learn

- What a project template is, and how Cookiecutter fills one in
- The three basic forms of Jinja, a template language
- How to read a long error message without fear
- Why a template needs tests, like any other code

## The problem

The fraud-detection project now has a good structure. Next week the company starts a second project, about customers who leave. Someone copies the old folder and deletes what they do not need. They forget to change the name in the README, and the old model stays in `models/`. The third project is copied from the second, mistakes included.

The platform team wants a **template** instead: answer a few questions, and get a clean project. A draft exists, but it stops with an error. You are done when:

- the template asks for four things: project name, author, Python version and ML framework
- the framework is a choice of three: `sklearn`, `pytorch` or `tensorflow`
- the new project's `requirements.txt` contains the right library for that choice
- its README shows the project name and the author
- it has the folders `data/`, `models/`, `src/` and `tests/`

## Theory

### Templates

A template is a document with gaps. You know them from letters: "Dear ____, your appointment is on ____". The text stays the same, and only the gaps change.

**Cookiecutter** does this for a whole folder. The gaps can be in the text of a file, and also in the **names** of files and folders. As with a real cookie cutter, you make the shape once and then use it many times.

### The parts of a template

```text
my-template/
├── cookiecutter.json                    the questions and their default answers
└── {{cookiecutter.project_name}}/       the folder that will be created
    ├── README.md
    ├── requirements.txt
    └── data/ models/ src/ tests/
```

The strange folder name is correct. It is a gap. If you answer `churn-model`, the new folder is called `churn-model`.

```mermaid
flowchart LR
  J["cookiecutter.json: questions"] --> A["Your answers"]
  A --> R["Fill the gaps"]
  T["Template folder"] --> R
  R --> P["New project"]
```

### Text or list?

In `cookiecutter.json`, the type of the default value decides what kind of question it is:

```json
{
  "author": "xFusionCorp",
  "ml_framework": ["sklearn", "pytorch", "tensorflow"]
}
```

- A **text** in quotes is a free answer. The text is the default.
- A **list** in square brackets is a choice. The first item is the default, and nothing outside the list is accepted.

### Jinja, the language of the gaps

Cookiecutter uses **Jinja2** to fill the gaps. It reads a text file, looks for special brackets and leaves everything else alone.

| Form | Meaning | Example |
|---|---|---|
| `{{ ... }}` | Print this value here | `# {{ cookiecutter.project_name }}` |
| `{% ... %}` | Do something, print nothing | `{% if ... %}` and `{% endif %}` |
| `{# ... #}` | A note for the author, not in the result | `{# keep this short #}` |

All your answers are inside one object called `cookiecutter`. That is why every name starts with `cookiecutter.`

An `if` block includes text only when a condition is true:

```jinja
{% if cookiecutter.ml_framework == 'sklearn' %}
scikit-learn
{% elif cookiecutter.ml_framework == 'pytorch' %}
torch
{% endif %}
```

`elif` means "otherwise, if". `endif` closes the block. Python uses indentation for this, but a text file can have any indentation, so Jinja needs a clear end.

### One equals sign or two?

In Jinja, as in Python, these are different things:

- `=` **stores** a value: "let `x` be 5"
- `==` **asks** a question: "is `x` equal to 5?"

An `if` needs a question.

### How to read a traceback

A **traceback** is the long text that Python prints when a program crashes. It lists every function that was active, from the first to the last. **Read it from the bottom.** The end says what happened, and usually where. The lines above show how the program got there, and most of them are inside libraries that are not your problem.

## Step by step

### 1. Get the broken template

The files in `start/` are my own practice version. The single `=` is the mistake that I had in the lab. My notes do not record what else was wrong in the original.

```bash
mkdir ~/template-practice
cp -r start ~/template-practice/my-template
cd ~/template-practice
python3 -m venv env && source env/bin/activate
pip install cookiecutter
```

### 2. Generate a project

```bash
cookiecutter my-template/ -o . --no-input project_name=churn-model ml_framework=sklearn
```

- `my-template/` is the template to use. It can also be a GitHub address.
- `-o .` means "put the result here".
- `--no-input` means "do not ask questions, use the defaults".
- The last two parts replace two of the defaults.

You get a long traceback. Go straight to the end:

```text
jinja2.exceptions.TemplateSyntaxError: expected token 'end of statement block', got '='
  File "requirements.txt", line 1
    {% if cookiecutter.ml_framework = 'sklearn' %}
```

These three lines contain everything:

| Question | Answer |
|---|---|
| What happened? | Jinja expected the end of the block, `%}`, and found `=` |
| Where? | `requirements.txt`, line 1 |
| What does it look like? | The line itself is printed |

### 3. Fix the comparison

Open `requirements.txt` in the folder `my-template/{{cookiecutter.project_name}}`. In the terminal, put single quotes around that name, because `{`, `}` and spaces can have a special meaning there:

```bash
nano 'my-template/{{cookiecutter.project_name}}/requirements.txt'
```

Change **all three** conditions from `=` to `==`:

```jinja
{% if cookiecutter.ml_framework == 'sklearn' %}
scikit-learn
{% elif cookiecutter.ml_framework == 'pytorch' %}
torch
{% elif cookiecutter.ml_framework == 'tensorflow' %}
tensorflow
{% endif %}
```

### 4. Run it again, and meet the leftovers

Run the same command. When I ran the practice version, I got a new error:

```text
Error: "churn-model" directory already exists
```

The failed run had already created part of the project. Cookiecutter does not overwrite a folder, because it might contain your work. Here it is only a leftover, so look at it, delete it and try again:

```bash
ls churn-model
rm -rf churn-model
cookiecutter my-template/ -o . --no-input project_name=churn-model ml_framework=sklearn
cat churn-model/requirements.txt
```

```text

scikit-learn

```

It works. The empty lines are where the `{% %}` lines were. Jinja removed the tags, but not the line breaks after them. pip ignores empty lines.

### 5. Find the silent mistake

The template runs, but it does not do everything on the list. Make a typing mistake in the framework:

```bash
cookiecutter my-template/ -o . --no-input project_name=oops ml_framework=sklern
cat oops/requirements.txt
```

No error, and a `requirements.txt` with nothing but an empty line. The value matched none of the three conditions, so nothing was printed.

The cause is in `cookiecutter.json`: `"ml_framework": "sklearn"` is a text, so any answer is allowed. Change it to a list:

```json
"ml_framework": ["sklearn", "pytorch", "tensorflow"]
```

Delete `oops` and run the command again:

```text
ValueError: sklern provided for choice variable ml_framework, but the choices are ['sklearn', 'pytorch', 'tensorflow'].
```

Now the mistake is reported at once, and the message lists the correct answers.

### 6. Try it as a user

```bash
cookiecutter my-template/
```

Without `--no-input`, it asks. Press Enter to accept a default:

```text
  [1/4] project_name (my-ml-project):
  [2/4] author (xFusionCorp):
  [3/4] python_version (3.11):
  [4/4] Select ml_framework
    1 - sklearn
    2 - pytorch
    3 - tensorflow
    Choose from [1/2/3] (1):
```

The complete template is in [`solution/`](solution/).

### 7. Why the empty folders contain `.gitkeep`

Git stores files, not folders. An empty `data/` folder would disappear when a colleague clones the template. So each one contains an empty file, by habit called `.gitkeep`. The name has no special meaning for Git; any file would do.

## What went wrong for me

In the lab I created the folders, ran the command and got a traceback of more than 40 lines. Almost all of it was code from inside Cookiecutter, Click and Jinja. The real mistake was one missing `=` in my `requirements.txt`, and only the last three lines said so: the file, the line and the unexpected character. That is where to look first.

## Common mistakes

| Mistake | Result |
|---|---|
| Testing only one choice | A mistake in the text for `pytorch` stays hidden until someone needs it |
| Misspelling a variable, such as `cookiecutter.autor` | The generation stops with `has no attribute 'autor'` |
| A question that no file uses | People answer it, and nothing happens |
| Putting passwords in the template | Every new project contains them |

The third one is in this template: it asks for `python_version`, but no file uses the answer. The task required the question only. Exercise 1 repairs this.

## In real projects

- **Test every choice.** The repo's [tests](../../tests/test_foundations.py) generate a project for all three frameworks and check the contents. The lab generated only the `sklearn` one.
- **Start small.** Each question makes the template harder to test. Add one only when projects really differ.
- **Remember that projects do not follow the template.** If you improve it, the projects that already exist stay as they are. Tools such as Cruft and Copier can bring later changes to them.
- **Remove unwanted empty lines with a minus sign.** `{%- if ... %}` deletes the spaces and line breaks before the tag.

## Check your understanding

<details>
<summary>1. What is the difference between <code>{{ x }}</code> and <code>{% if x %}</code>?</summary>

The first prints the value of `x`. The second makes a decision and prints nothing itself.
</details>

<details>
<summary>2. You run a template and get 60 lines of traceback. Where do you start?</summary>

At the bottom. The last lines say what happened, and often name your file and the line.
</details>

<details>
<summary>3. Why is a list better than a text for <code>ml_framework</code>?</summary>

Cookiecutter then rejects any answer that is not in the list. With a text, a typing mistake produces an empty `requirements.txt` without a warning.
</details>

## Exercises

1. Use `python_version` somewhere, for example in the README as "Requires Python ...". Generate a project with version 3.12 and check it.
2. Add `xgboost` as a fourth framework. Which two files must you change? What happens if you change only `cookiecutter.json`?
3. Add the Makefile from [Day 5](../day-05-makefile/) and the pre-commit configuration from [Day 8](../day-08-pre-commit/) to the template. Generate a project and try both.

## Summary

A template turns a good project structure into something you can repeat in one minute. Jinja prints with `{{ }}` and decides with `{% %}`. Test every choice, and when something breaks, read the traceback from the bottom.

You have finished the Foundations module. Your code can now be installed, checked, built and copied to a new project.

**Next:** [Module 2, Day 10](../../02-dvc/day-10-dvc-init/) applies the same care to data.
