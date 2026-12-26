# Day 44: Store MLflow's Admin Password in HashiCorp Vault

**Time:** 45 minutes · **Tools:** HashiCorp Vault, Docker, curl

> My own notes for this day are lost, so I wrote this lesson from scratch.

## What you will learn

- What a secret is, and why it does not belong in code or in a plain file
- What Vault does that a password file cannot
- How to store, read, change and restore a secret
- How a script reads a secret at the moment it needs it

## The problem

Your team has an MLflow server, the tool that keeps track of experiments and models ([Module 3](../../03-mlflow/)). It is protected by an administrator password. The start script looks like this:

```bash
export MLFLOW_ADMIN_PASSWORD="example"
mlflow server --port 5000
```

The script is in Git. This means that:

- everyone who can read the repository knows the password, including people who left the project
- nobody can say who has used it
- when the password changes, somebody must find every copy

One day a colleague makes the repository public by mistake. The password must now be changed, everywhere, at once. Nobody knows where all the copies are.

Your job is to move the password into **Vault**, a program built to look after secrets, and to change the script so that it asks Vault. You are done when no file in the project contains the password and the script can still get it.

## Theory

### What is a secret?

A **secret** is a piece of data that gives access to something. Whoever has it gets in.

| Secrets | Not secrets |
|---|---|
| Passwords | Port numbers |
| API keys and tokens | Server addresses |
| Private keys and certificates | User names (usually) |

A useful test: *if this appeared on a public web page, would I have to change it?* If yes, it is a secret.

### Why not in the code?

Git remembers everything. If you save a password in one version and delete it in the next, it is still in the history. Every copy of the repository contains that history. **Deleting the line does not remove the secret.** The only real repair is to change the password.

### Why not in a `.env` file?

A common next step is a file called `.env`, which is kept out of Git:

```text
MLFLOW_ADMIN_PASSWORD=example
```

This is better, but problems remain:

- The file is plain text. Any program that runs as you can read it.
- Each laptop and each server needs a copy. How do you send it to people? Often by chat, which is one more copy.
- There is no record of who read it, and no way to take it back from one person.

The same is true for an environment variable that is set by hand. It is fine as the **last step**, to hand a secret to one program. It is a poor place to **keep** one.

### What Vault does

**HashiCorp Vault** is a server that stores secrets and answers requests for them over HTTP. Think of a bank vault with a guard at the door:

| At the bank | In Vault |
|---|---|
| You show who you are | **Authentication**: a login, which gives you a token |
| The guard checks which boxes you may open | **Authorisation**: policies |
| You open one box | You read one secret |
| Every visit is written down | An audit log, when it is turned on |
| The boxes are locked at night | Secrets are encrypted when they are stored |

There is one place to change the password, one place to see who has access, and one place to take it away.

A **token** is a string that proves to Vault that you have logged in. You send it with every request. Today you use the **root token**, which may do everything. [Day 45](../day-45-vault-approle/) replaces it with one that may do almost nothing.

### Secrets engines and KV version 2

Vault can do different kinds of work, and each kind is a **secrets engine**. The simplest is **KV**, for "key and value": you store a value under a name and read it back.

An engine is attached at a path, like a drive in a computer. In dev mode, a KV engine is ready at `secret/`. So `secret/mlflow` means "the item `mlflow` in the engine at `secret/`".

One item can hold several keys:

```text
secret/mlflow
├── mlflow_password = example
└── mlflow_user     = admin
```

There are two versions of this engine. **KV v2** keeps **old versions** of each item. If you save a wrong password, you can get the previous one back.

### One path, two spellings

This small detail causes many problems, so meet it now. The command line says `secret/mlflow`. The real address in Vault's HTTP interface is `secret/data/mlflow`.

KV v2 stores the values under `data/`, and information about versions under `metadata/`. The `vault kv` commands add this word for you. When you write a policy or call Vault with `curl`, **you** must add it.

### Dev mode

Vault has a **dev mode** for learning. It starts in one second, needs no setup, and is unsafe on purpose:

| | Dev mode | Production |
|---|---|---|
| Storage | Memory. A restart deletes everything | Disk, encrypted |
| Traffic | Plain HTTP | HTTPS |
| Start | Ready to use | "Sealed": it must be unlocked with keys first |
| Root token | You choose it | Used for setup, then revoked (cancelled) |

Never put a real secret in a dev server.

## Step by step

The outputs below come from a real dev server, Vault 2.2.3. I started that one directly and not in Docker. Your times and some lines may differ.

### 1. Start a dev server

```bash
docker run --rm -d --name vault -p 8200:8200 \
  -e VAULT_DEV_ROOT_TOKEN_ID=root hashicorp/vault
```

- `--rm` deletes the container when it stops. In dev mode there is nothing to keep.
- `-d` runs it in the background.
- `--name vault` lets us refer to it by name.
- `-p 8200:8200` makes Vault's port reachable from your computer.
- `-e VAULT_DEV_ROOT_TOKEN_ID=root` sets the root token to the word `root`.

### 2. Make the `vault` command available

The command-line tool is already inside the container. This small shell function lets you type `vault` as if it were installed on your computer:

```bash
export VAULT_ADDR=http://127.0.0.1:8200
export VAULT_TOKEN=root

vault() {
  docker exec -i -e VAULT_ADDR=http://127.0.0.1:8200 \
    -e VAULT_TOKEN="$VAULT_TOKEN" vault vault "$@"
}
```

- `VAULT_ADDR` tells the tool where the server is. Without it, the tool tries HTTPS, and dev mode speaks only HTTP.
- `VAULT_TOKEN` is your proof of login.
- `docker exec -i` runs a command inside the running container. The first `vault` is the container's name, the second is the command.

The function exists only in this terminal. Test it:

```bash
vault status
```

```text
Key             Value
---             -----
Seal Type       shamir
Initialized     true
Sealed          false
```

These are the first lines. `Sealed false` means that the vault is open for work.

### 3. Look for a secret that does not exist

```bash
vault kv get secret/mlflow
```

```text
No value found at secret/data/mlflow
```

Notice the word `data` in the answer. You typed `secret/mlflow`, and the tool looked in `secret/data/mlflow`.

### 4. Store the password

```bash
vault kv put secret/mlflow mlflow_password=example
```

```text
=== Secret Path ===
secret/data/mlflow

======= Metadata =======
Key                Value
---                -----
created_time       2026-12-26T01:24:20.171326321Z
custom_metadata    <nil>
deletion_time      n/a
destroyed          false
version            1
```

Vault does not repeat the value. It tells you that this is version 1.

There is one problem with this command: your shell saves it in its **history file**, password included. For a real password, use `-`, which means "read the value from the input", and let the terminal ask for it without showing it:

```bash
read -rs -p "Password: " PW; echo
printf '%s' "$PW" | vault kv put secret/mlflow mlflow_password=-
unset PW
```

For the next steps, type `example` again when it asks. You now have version 2.

### 5. Read it back

```bash
vault kv get secret/mlflow
```

This prints the metadata, and then:

```text
========= Data =========
Key                Value
---                -----
mlflow_password    example
```

People like tables. Scripts need the value alone:

```bash
vault kv get -field=mlflow_password secret/mlflow
```

```text
example
```

### 6. Change it, and look at an old version

```bash
vault kv put secret/mlflow mlflow_password=example-2
vault kv get -field=mlflow_password secret/mlflow
vault kv get -field=mlflow_password -version=1 secret/mlflow
```

The first `get` prints `example-2`, the second prints `example`. Nothing was lost.

To return to the old value:

```bash
vault kv rollback -version=1 secret/mlflow
```

This does not delete anything. It creates a **new** version with the old contents.

### 7. The trap: `put` replaces the whole item

Add a user name next to the password:

```bash
vault kv put secret/mlflow mlflow_user=admin
vault kv get -field=mlflow_password secret/mlflow
```

The password is gone from the newest version. `put` does not add a key. It writes a new version that contains **only what you gave it**. Go back, and use `patch`, which changes one key and keeps the others:

```bash
vault kv rollback -version=1 secret/mlflow
vault kv patch secret/mlflow mlflow_user=admin
vault kv get secret/mlflow
```

```text
========= Data =========
Key                Value
---                -----
mlflow_password    example
mlflow_user        admin
```

### 8. Read it over HTTP

A program does not need the `vault` tool. Any HTTP client works:

```bash
curl -sS -H "X-Vault-Token: $VAULT_TOKEN" \
  "$VAULT_ADDR/v1/secret/data/mlflow" | jq .data
```

- `-H` adds a header to the request. Vault expects the token in `X-Vault-Token`.
- `/v1/` is the version of Vault's interface. Then comes the full path, **with** `data`.
- `jq .data` shows one part of the JSON answer.

```json
{
  "data": {
    "mlflow_password": "example",
    "mlflow_user": "admin"
  },
  "metadata": {
    "...": "..."
  }
}
```

I shortened the metadata. The whole answer has its contents in a field called `data`, and inside it KV v2 has the values in **another** field called `data`. So the full path to the password is `.data.data.mlflow_password`.

### 9. Read it in a Python script

Save this as `read_secret.py`:

```python
import json
import os
from urllib.request import Request, urlopen

url = os.environ["VAULT_ADDR"] + "/v1/secret/data/mlflow"
request = Request(url, headers={"X-Vault-Token": os.environ["VAULT_TOKEN"]})
with urlopen(request) as reply:
    body = json.load(reply)

password = body["data"]["data"]["mlflow_password"]
print("Got the password, version", body["data"]["metadata"]["version"])
```

```bash
python read_secret.py
```

```text
Got the password, version 1
```

Your version number will be higher, because you made more changes. The script never prints the password. If the secret is missing, `urlopen` raises `HTTP Error 404: Not Found`, so the script stops instead of continuing with nothing.

### 10. Repair the start script

```bash
MLFLOW_ADMIN_PASSWORD="$(vault kv get -field=mlflow_password secret/mlflow)"
export MLFLOW_ADMIN_PASSWORD
mlflow server --port 5000
```

The file can now be public. It says **where** the password is, not **what** it is. `MLFLOW_ADMIN_PASSWORD` is an example name for this lesson: your server's documentation tells you how it wants to receive its password.

The value is read on one line and exported on the next for a reason. `export X="$(command)"` hides a failure of the command, because the script sees only the success of `export`.

Leave the server running for Day 45, or stop it with `docker stop vault`. After a stop, everything in it is gone.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Forgetting `VAULT_ADDR` | The tool tries HTTPS and fails | Set it to the `http://` address |
| Leaving out `data` with `curl` | No secret at that address | `/v1/secret/data/mlflow` |
| Using `put` to add a key | The other keys are missing from the new version | Use `patch` |
| Typing the password in the command | It stays in the shell history | Use `-` and standard input |
| Deleting a leaked password from Git | It is still in the history | Change the password |

## In real projects

- **A secret that leaked must be changed**, even if you removed it within a minute. Programs search public repositories all the time.
- **Vault moves the problem, it does not delete it.** The script no longer needs the password, but it now needs a token. That token must be weak and short-lived, which is the subject of Day 45.
- **Never print a secret**, not even to find an error. Logs are copied, searched and kept.
- **Turn on an audit log in production.** Without one, you cannot answer "who read this?".
- Cloud providers have similar services, such as AWS Secrets Manager. The ideas on this page are the same. For the secrets of a CI system, see [Day 80](../../09-ci-cd/day-80-repository-secrets/).

## Check your understanding

<details>
<summary>1. A colleague committed a password, then deleted it in the next commit. Is the problem solved?</summary>

No. The old commit still contains it. The password must be changed.
</details>

<details>
<summary>2. You ran <code>vault kv put secret/mlflow mlflow_user=admin</code>, and MLflow can no longer log in. Why?</summary>

`put` wrote a new version that contains only `mlflow_user`. The password is still in the older version. Use `rollback`, then `patch`.
</details>

<details>
<summary>3. Why does "data" appear twice in <code>.data.data.mlflow_password</code>?</summary>

The first `data` is part of every answer from Vault. The second belongs to KV v2, which returns the values next to their `metadata`.
</details>

<details>
<summary>4. You stopped the dev server and started it again. Where are your secrets?</summary>

Gone. Dev mode keeps everything in memory.
</details>

## Exercises

1. Run `vault kv metadata get secret/mlflow`. How many versions are there, and when was each one made?
2. Delete the secret with `vault kv delete secret/mlflow`, try to read it, and bring it back with `vault kv undelete -versions=N secret/mlflow`. What does this tell you about "delete" in KV v2?
3. Change `read_secret.py` so that it prints a clear message when the secret is missing, and exits with an error code.

## Summary

A secret gives access, so it does not belong in code or in files that are copied around. Vault keeps it in one place, encrypted and with a history, and gives it only to those with a valid token. In KV v2 the real path contains `data`, and `put` replaces the whole item.

**Next:** [Day 45](../day-45-vault-approle/) takes away the root token and gives MLflow its own, limited login.
