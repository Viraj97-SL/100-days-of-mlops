# Day 80: Wire Repository Secrets into a Gitea Actions Workflow

**Time:** 40 minutes · **Tools:** GitHub Actions or Gitea Actions, MLflow

## What you will learn

- Why a password must never be in a workflow file, even for a minute
- How a secret travels from the server to your program
- What masking protects, and what it does not
- Why pull requests from strangers get no secrets
- How a token can be present and still do nothing

## The problem

The team keeps its trained models in **MLflow**, a tool with a **model registry**: a list of models and their versions. ([Module 3](../../03-mlflow/) explains MLflow.) CI should train the model and register it there.

To do that, the script `src/register.py` needs two values: the address of the MLflow server, and a token. A **token** is a long password for programs. The script reads both from its environment, and they are missing, so the job fails:

```text
Missing environment variables: MLFLOW_TRACKING_URI, MLFLOW_TOKEN
```

The quick fix is to write the values into `ci.yml`. The team refuses, because everyone who can read the project would then have the token.

You are done when:

- both values are stored as **repository secrets**
- the workflow refers to them only by name
- the job is green, and MLflow shows a new version of `fraud-detector`

## Theory

### Why not write it in the file?

Git remembers everything. If you commit a password and delete it in the next commit, it is still in the history, and in every copy that somebody has downloaded. Programs search public repositories for keys all the time.

So the rule is: **a password that was ever pushed is no longer secret**. Deleting it is not enough. You must create a new one and cancel the old one. This is called **rotating** a secret.

### Environment variables

Each running program has a small set of named text values, called **environment variables**. A program can read them without knowing who set them:

```python
import os

os.environ.get("MLFLOW_TRACKING_URI")
```

This separates the code from its settings. The same code can talk to a test server or the real one, and only the environment changes.

### Repository secrets

A **repository secret** is a named value that you type into the website's settings. The server encrypts it. After saving, nobody can read it again on the website, not even you. You can only replace it.

```mermaid
flowchart LR
  S["Secret in the settings"] -->|"secrets.NAME"| W["Workflow"]
  W -->|"env"| P["Program: os.environ"]
```

There are **two** connections, and both must be made. A secret does not reach your program by itself. The workflow must pass it on:

```yaml
env:
  MLFLOW_TOKEN: ${{ secrets.MLFLOW_TOKEN }}
```

The left side is the name that your program sees. The right side is the name in the settings. They are often equal, but they do not have to be.

If the name on the right does not exist, you get **no error**. The variable is created with an empty text. This is why a good script checks for empty values, and not only for missing ones.

### Masking

If a secret appears in the log, the server replaces it with `***`. This is called **masking**. It is a safety net, not a wall:

- It looks for the exact text. If a program prints the secret in another form, such as reversed or Base64, it is not recognised.
- It works on the log only. A secret that is written into an artefact is stored as it is.

Anyone who can change the workflow and run it can get the secret out. Limit who that is.

### Pull requests from forks

In open source, strangers contribute through a **fork**: their own copy of your project. They change something there and open a pull request to yours.

Your CI then runs **their** code. If your secrets were available, their code could send them anywhere. So on GitHub, a workflow started by `pull_request` from a fork gets no secrets, and your `register` job would fail there.

You may read advice to use `pull_request_target` instead, which does have access to secrets. Do not combine it with a checkout of the stranger's code. That opens exactly the hole that the rule closes.

### Secret or variable?

| | Secret | Variable |
|---|---|---|
| Readable after saving | No | Yes |
| Masked in the log | Yes | No |
| Use for | Tokens, passwords | Addresses, names, options |

An address such as `http://localhost:5000` is usually not secret. The lab stored it as a secret too, because the team did not want it in the file. On GitHub, you could use a repository variable and write `${{ vars.NAME }}`.

## Step by step

### 1. Read what the script expects

In the project from Day 76, look at `src/register.py`:

```python
REQUIRED = ("MLFLOW_TRACKING_URI", "MLFLOW_TOKEN")

missing = [name for name in REQUIRED if not os.environ.get(name)]
if missing:
    sys.exit(f"Missing environment variables: {', '.join(missing)}")
```

`not os.environ.get(name)` is true when the variable is missing **or** empty. `sys.exit` with a text prints it and ends with exit code 1, so the job turns red at once, with a clear reason.

### 2. Run it on your own computer

You do not need an MLflow server to practise. MLflow can also use a local database file:

```bash
pip install mlflow
MLFLOW_TRACKING_URI=sqlite:///mlflow.db MLFLOW_TOKEN=anything python3 -m src.register
```

Writing `NAME=value` before a command sets the variable for that one command. The output ends with:

```text
Successfully registered model 'fraud-detector'.
Created version '1' of model 'fraud-detector'.
```

You will also see a warning about pickle. It is the same risk as on [Day 79](../day-79-upload-artifacts/): load model files only from people you trust.

### 3. Store the secrets

On GitHub, open the repository, then **Settings**, **Secrets and variables**, **Actions**, **New repository secret**. In Gitea, it is **Settings**, **Actions**, **Secrets**. Create two:

| Name | Value for practice |
|---|---|
| `MLFLOW_TRACKING_URI` | `sqlite:///mlflow.db` |
| `MLFLOW_TOKEN` | `practice-only` |

The database will be created on the runner and disappear with it. That is enough to see the wiring work. `localhost` would not help on GitHub, because there it means the runner, not your computer.

### 4. Connect them in the workflow

```bash
git switch main && git pull
git switch -c add-registry-push
```

Add the job to `.github/workflows/ci.yml`:

```yaml
  register:
    runs-on: ubuntu-latest
    env:
      MLFLOW_TRACKING_URI: ${{ secrets.MLFLOW_TRACKING_URI }}
      MLFLOW_TOKEN: ${{ secrets.MLFLOW_TOKEN }}
    steps:
      - uses: actions/checkout@v4
      - name: Install dependencies
        run: pip install --break-system-packages mlflow numpy scikit-learn
      - name: Register the model
        run: python3 -m src.register
```

This is the job in [`solution/ci.yml`](solution/ci.yml). Here `env` belongs to the job, so **every** step can read the secrets, including `pip install` and `checkout`. That is easy, but wider than needed. You can move the `env` block into the last step, and then only that step sees them:

```yaml
      - name: Register the model
        env:
          MLFLOW_TRACKING_URI: ${{ secrets.MLFLOW_TRACKING_URI }}
          MLFLOW_TOKEN: ${{ secrets.MLFLOW_TOKEN }}
        run: python3 -m src.register
```

### 5. Push and check both sides

```bash
git add .
git commit -m "Register the model from CI"
git push -u origin add-registry-push
```

Open a pull request. A green job is half of the proof. The other half is the registry itself. In the lab, I asked the MLflow server:

```bash
curl -s "http://localhost:5000/api/2.0/mlflow/registered-models/get?name=fraud-detector"
```

The answer, shortened:

```text
"name": "fraud-detector",
"version": "1",
"status": "READY",
```

## A trap: the token that does nothing

The lab was green. But look at the name `MLFLOW_TOKEN`. I checked MLflow 3.19 afterwards, and MLflow does not know this name. It reads **`MLFLOW_TRACKING_TOKEN`**.

I started a tiny server that prints the login header of each request, and tried both names:

```text
MLFLOW_TOKEN            None
MLFLOW_TRACKING_TOKEN   Bearer example
```

With the lab's name, MLflow sends no token at all. Nobody noticed, for two reasons: our script only checked that the value exists, and the lab's server let everybody in. On a protected server, the job would be refused.

You do not need to rename the secret. Correct the left side:

```yaml
MLFLOW_TRACKING_TOKEN: ${{ secrets.MLFLOW_TOKEN }}
```

If you do this in the practice project, change the name in `REQUIRED` as well.

The lesson is wider than MLflow. "The variable is set" and "the login works" are two different facts. Test a login with a **wrong** token too. If the wrong token also works, nothing is being checked.

## Common mistakes

| Mistake | What happens |
|---|---|
| A typing error in the secret's name | An empty value, without an error |
| Creating the secret, but no `env` | The program never sees it |
| `echo` to check the value | It prints `***`, and you learn little. Print the length instead |
| Writing `${{ secrets.X }}` directly inside a `run` command | Special characters in the value can break the command. Pass it through `env` |
| Using your personal password | It can do everything you can. Create a token with few rights |

## In real projects

- **Do not register a model on every pull request.** The lab did, so the registry fills with versions of unfinished work. Register only after the merge, by adding `if: github.event_name == 'push'` to the job.
- **Prefer no stored secret at all.** Cloud providers can give a workflow a login that lasts for minutes, through a system called OIDC. What does not exist for long cannot leak for long.
- **Use a secrets manager** when many projects share secrets. See [Day 45](../../05-features-secrets-data-quality/day-45-vault-approle/).
- **Rotate tokens** on a schedule, and at once when someone leaves or a leak is possible.

## Check your understanding

<details>
<summary>1. You committed a token and removed it five minutes later. What now?</summary>

Treat it as stolen. Create a new token and cancel the old one. It is still in the Git history.
</details>

<details>
<summary>2. A contributor's pull request from a fork fails with "Missing environment variables". Is your workflow broken?</summary>

No. On GitHub, secrets are not given to pull requests from forks. Run the `register` job only after the merge.
</details>

<details>
<summary>3. Why does the script check for empty values?</summary>

An unknown secret becomes an empty text. The variable then exists, so a test for "does it exist" would pass.
</details>

## Exercises

1. Change `secrets.MLFLOW_TOKEN` to `secrets.MLFLOW_TOKN` in the workflow. Predict the message, then push and compare.
2. Add a step that prints `${#MLFLOW_TOKEN}`, the length of the value. Why is this safer than printing the value?
3. Change the job so that it runs only after a merge into `main`.

## Summary

Secrets live in the settings of the repository, never in Git. The workflow refers to them by name and passes them to the program through environment variables. Give them to as few steps as possible, and prove that the login is really used, because a value can be present and still do nothing.

**Next:** [Day 81](../day-81-release-workflow/) turns a commit into a version that others can use.
