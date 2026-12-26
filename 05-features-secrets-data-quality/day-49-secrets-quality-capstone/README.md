# Day 49: Secrets + Data-Quality Integration Capstone

**Time:** 70 minutes · **Tools:** Vault, Gitea Actions, Great Expectations, MLflow

## What you will learn

- How several CI jobs form one chain, where each job waits for the one before
- Why a secret that one job has read is not available in the next
- How to read a secret in a script and fail with a clear reason
- Why a green pipeline does not mean that the release is finished

## The problem

The team is ready to release the fraud model for the first time. All the parts from this module exist, but nobody has joined them:

- the MLflow password is supposed to come from Vault
- the data must pass its check
- the model must be registered in MLflow, so that others can use it

There is a workflow with three jobs for this. Two are ready. The first one, which should read the password, contains only a note, "to do", and a command that always fails. So the whole release stops at the first step.

You must:

1. store the password in Vault
2. write the step that reads it, and that stops the release if the password is missing
3. open a pull request, see three green jobs, and merge it
4. mark the new model as the one for production

A **capstone** is the stone at the top of an arch that holds the others in place. This lesson uses everything from Days 44 to 48.

## Theory

### A chain of jobs

On [Day 48](../day-48-blocking-ci-gate/) you had one job. Jobs normally start at the same time. The word `needs` makes one wait for another:

```yaml
jobs:
  fetch-secret:
    runs-on: ubuntu-latest
  data-quality:
    needs: fetch-secret
    runs-on: ubuntu-latest
  register-model:
    needs: data-quality
    runs-on: ubuntu-latest
```

If a job fails, the jobs that need it do not run.

```mermaid
flowchart LR
  A["fetch-secret"] --> B["data-quality"] --> C["register-model"] --> D["merge"] --> E["production alias"]
```

Look at the last two boxes. They are **not** jobs. A person does them. Remember this.

The order has a reason: the cheap checks come first, and the step that changes something for others, registering a model, comes last. If the data is bad, no model is ever registered.

### Every job starts fresh

Each job runs on its own, as if on a new, empty machine. Variables and files from the job before do not come along. That is why each job begins with `checkout`: it has to download the project again.

You can see the idea in your own terminal, with two separate programs:

```bash
bash -c 'PASSWORD=example; echo "job 1 sees: [$PASSWORD]"'
bash -c 'echo "job 2 sees: [$PASSWORD]"'
```

```text
job 1 sees: [example]
job 2 sees: []
```

So **reading a secret in one job does not give it to the next job.** This is important for how we should understand `fetch-secret`: it proves that the password exists and can be read. It does not deliver it.

CI systems can pass files and values between jobs, but you should not do that with a secret. It would be stored in one more place.

### Failing early, with a reason

A script that reads a secret can go wrong in at least three ways:

| Problem | Vault's answer |
|---|---|
| The token has no permission, or is not valid | HTTP 403 |
| The secret does not exist | HTTP 404 |
| The secret exists, but this key is missing | HTTP 200, without the key |

An **HTTP status** is a number that every web answer has. 200 means "fine".

If your script reports "password is empty" for all three, the next person has to guess. A good script tells them apart.

### Registering is not releasing

MLflow's **model registry** keeps numbered versions of a model ([Day 25](../../03-mlflow/day-25-model-registry/)). A new version is only stored there. Nobody uses it yet.

An **alias** is a name that points to one version, like a bookmark. Services ask for "the `production` version of `fraud-detector`" and get whatever the bookmark points to. Moving the bookmark is the real release.

## Step by step

You can do the whole chain on a laptop, one job after the other.

### 1. Prepare

Start Vault, define the `vault` helper, and load the policy and the role as in [Day 45](../day-45-vault-approle/), steps 1 to 4. Then make a folder with today's files. From this lesson's folder:

```bash
mkdir -p ~/release
cp solution/read-mlflow-password.sh ~/release/
cp ../day-46-data-quality-expectations/solution/check_transactions.py ~/release/
python ../../practice/make_data.py ~/release
cd ~/release
pip install mlflow scikit-learn pandas
```

Great Expectations and MLflow can live in two separate environments, as in CI, where each job installs its own libraries.

### 2. Store the secret first

```bash
export VAULT_TOKEN=root
vault kv put secret/mlflow mlflow_password=example
```

The order matters. In the lab, opening the pull request starts the workflow. If the secret is not there yet, the first job fails, and you have to start it again.

### 3. Job 1: read the password

[`solution/read-mlflow-password.sh`](solution/read-mlflow-password.sh) has three parts. First, the request:

```bash
BODY=$(mktemp)
trap 'rm -f "$BODY"' EXIT

STATUS=$(curl -sS -o "$BODY" -w '%{http_code}' \
  -H "X-Vault-Token: $VAULT_TOKEN" \
  "$VAULT_ADDR/v1/secret/data/mlflow")
```

- `mktemp` creates a temporary file. `trap ... EXIT` deletes it when the script ends, also after an error. The file holds the password, so it must not stay behind.
- `-o "$BODY"` saves the answer in that file, and `-w '%{http_code}'` prints only the status. So we have both.

Second, the check of the status:

```bash
if [ "$STATUS" != "200" ]; then
  echo "::error::Vault returned HTTP $STATUS for secret/data/mlflow" >&2
  exit 1
fi
```

`::error::` at the start of a line makes GitHub and Gitea show it as an error on the page. `exit 1` is what stops the job. The message alone would not.

Third, the value:

```bash
PASSWORD=$(jq -r '.data.data.mlflow_password // empty' "$BODY")
```

- `.data.data.` is the double wrapper of KV v2 from [Day 44](../day-44-vault-secrets/).
- `// empty` means "if there is nothing, print nothing". Without it, `jq` prints the word `null`, and a script could use "null" as a password.

After that, the script stops if `PASSWORD` is empty, and prints it if not.

Run it as MLflow, not as root:

```bash
ROLE_ID=$(vault read -field=role_id auth/approle/role/mlflow/role-id)
SECRET_ID=$(vault write -f -field=secret_id auth/approle/role/mlflow/secret-id)
export VAULT_TOKEN=$(vault write -field=token auth/approle/login \
  role_id="$ROLE_ID" secret_id="$SECRET_ID")

PASSWORD=$(bash read-mlflow-password.sh) && echo "password received"
```

```text
password received
```

The script prints the password on its output so that another command can take it, as here. **Never run it alone as a CI step**, because then the password is in the log.

### 4. See the different failures

A wrong token:

```bash
VAULT_TOKEN=wrong bash read-mlflow-password.sh
```

```text
::error::Vault returned HTTP 403 for secret/data/mlflow
```

A secret without the right key:

```bash
VAULT_TOKEN=root vault kv put secret/mlflow other=1
bash read-mlflow-password.sh
```

```text
::error::mlflow_password is missing or empty
```

Put the password back before you go on:

```bash
VAULT_TOKEN=root vault kv put secret/mlflow mlflow_password=example
```

The [tests](../../tests/test_docker.py) run this script against a real Vault server: with no secret (404), with the right token, and with a token that has no access (403).

### 5. Job 2: check the data

In the environment that has Great Expectations:

```bash
python check_transactions.py data/train.csv
```

All four rules should pass. If they do not, stop here, as the pipeline would.

### 6. Job 3: register the model

Save this as `register.py`:

```python
import mlflow
import pandas as pd
from sklearn.linear_model import LogisticRegression

mlflow.set_tracking_uri("sqlite:///mlflow.db")
df = pd.read_csv("data/train.csv")
model = LogisticRegression(max_iter=1000)
model.fit(df[["amount", "hour", "num_tx_past_day"]], df["is_fraud"])
with mlflow.start_run():
    mlflow.sklearn.log_model(
        model, name="model", registered_model_name="fraud-detector"
    )
```

This keeps MLflow's records in a local file, so you need no server.

```bash
python register.py
```

```text
Successfully registered model 'fraud-detector'.
Created version '1' of model 'fraud-detector'.
```

### 7. The step after the last job

Save this as `promote.py`:

```python
import sys

import mlflow

mlflow.set_tracking_uri("sqlite:///mlflow.db")
client = mlflow.MlflowClient()
if len(sys.argv) > 1:
    client.set_registered_model_alias("fraud-detector", "production", sys.argv[1])
version = client.get_model_version_by_alias("fraud-detector", "production")
print("production is version", version.version)
```

Without a number, it only asks which version is in production:

```bash
python promote.py
```

```text
mlflow.exceptions.MlflowException: Registered model alias production not found.
```

All three jobs were successful, and a service that asks for the production model gets **nothing**. Now set the alias:

```bash
python promote.py 1
```

```text
production is version 1
```

Now it is released.

### 8. The same thing as a pull request

In the lab, this was the order: store the secret, commit the workflow to a branch, open the pull request into `main`, wait for three green jobs, merge, set the alias. On your own server, you can build the workflow from the three jobs in the theory part, with the commands from steps 3 to 6.

## What went wrong for me

The three jobs were green, and I had merged. I thought I was done. The final check said:

> Alias `production` not set on `fraud-detector`

The pipeline had done everything it was built to do. The missing step was the one that no job was responsible for. I had to set the alias by hand in MLflow, and then the check passed.

I learned not to read "all green" as "finished". It means that what is **in** the pipeline worked. It says nothing about what is not in it.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Opening the pull request before the secret exists | The first job fails | Store the secret first |
| Only one `.data` in the path | The value is empty | `.data.data.mlflow_password` |
| Using `curl` without checking the status | An error answer is treated like a secret | Check for 200 |
| Expecting job 3 to know what job 1 read | The variable is empty | Read the secret in the job that uses it |
| Forgetting the alias | No model in production | A checklist, or a job |

## In real projects

- **Read the secret in the job that needs it.** In this workflow, the first job proved that the password exists, but I saw nothing that passed it on to the job that registers the model. A separate check at the start is still useful, because it fails early.
- **Use a short-lived login.** The lab read a long-lived token from a file on the runner. Anyone who can run a job there can read it. AppRole from Day 45 is better, and an identity from the CI platform itself is better still.
- **Never print a secret.** The lab printed its length as proof. Even that is best avoided, since it helps an attacker to guess. "Password received" is enough.
- **Give every manual step an owner.** Either a written checklist, or a job of its own that waits for a person's approval and then sets the alias.
- **Practise going back.** The alias can point to the old version again in one command. Try that before you need it.

## Check your understanding

<details>
<summary>1. <code>data-quality</code> fails. What happens to <code>register-model</code>, and why?</summary>

It does not run, because it says `needs: data-quality`. So no model trained on bad data is registered.
</details>

<details>
<summary>2. The script reports HTTP 403 today and reported HTTP 404 yesterday. What changed?</summary>

A 404 means that the token was allowed to look, but there was no secret. A 403 means that the token has no permission or is no longer valid. So the problem moved from the secret to the login or the policy.
</details>

<details>
<summary>3. Why not save the password as a file in job 1 and pass it to job 3?</summary>

The file would be stored on the CI server, where others may download it. Each job that needs the password should ask Vault for it.
</details>

<details>
<summary>4. All jobs are green. How do you find out whether the release is really finished?</summary>

Look from the user's side. Ask MLflow for the model with the alias `production`, and check that it is the version you expect.
</details>

## Exercises

1. Write `release.sh`, which runs steps 3, 5 and 6 in order and stops at the first failure. Test it with the wrong token and with `drifted.csv` from Day 47.
2. Register a second version, move the alias to it, and then move it back to version 1.
3. Write the workflow file for your own repository, with three jobs and `needs`. Where would you put the step that sets the alias, and who should be allowed to start it?

## Summary

A release is a chain: the secret can be read, the data is good, the model is registered, and an alias makes it live. Each CI job starts fresh, so a secret must be read where it is used. Green jobs show that the pipeline worked. Check the result itself to know that the release did.

When you have finished, clean up with `docker stop vault`.

**Next:** [Day 50](../../06-docker/day-50-training-image/) starts Module 6: packing a whole training environment into a Docker image.
