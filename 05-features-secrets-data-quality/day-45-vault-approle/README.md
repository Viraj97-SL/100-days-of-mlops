# Day 45: Authenticate MLflow to Vault via AppRole and Fix Its KV Policy

**Time:** 50 minutes · **Tools:** HashiCorp Vault, Docker

## What you will learn

- The difference between "who are you?" and "what may you do?"
- How to write a Vault policy that allows one thing and nothing else
- How a program logs in with AppRole, without a person
- Why a login can work while every read is refused

## The problem

On [Day 44](../day-44-vault-secrets/) the password moved into Vault. But the start script used the **root token**, which can read, change and delete every secret of every team. The script needed one key to one box, and we gave it the key to the bank.

The team has decided that MLflow must log in as itself and get a token that can read one secret. They changed the start script, and now MLflow does not start at all. There are two reasons:

1. The way of logging in that the script uses, called **AppRole**, is not switched on in Vault.
2. The rule that should let MLflow read its password names the wrong path. So even a good login could not read it.

You are done when the script can log in without a person, read `secret/mlflow`, and read nothing else.

## Theory

### Two different questions

| | Authentication | Authorisation |
|---|---|---|
| Question | Who are you? | What may you do? |
| At a hotel | You show your passport at the desk | Your key card opens room 214 only |
| In Vault | An **auth method**, such as AppRole | A **policy** |
| If it fails | Login refused | Login works, action refused: HTTP 403 |

They are separate steps with separate mistakes. When something is refused, first ask **which** of the two it was.

### Least privilege

**Least privilege** means giving each person and program only the access that their work needs, and no more.

It is not about trust. It is about the day when something goes wrong. If MLflow's token is stolen, how much is lost? With the root token: everything. With a limited token: one password, for one hour.

### Policies

A **policy** is a list of paths and what is allowed there:

```hcl
path "secret/data/mlflow" {
  capabilities = ["read"]
}
```

This format is called HCL. The **capabilities** are the allowed actions, such as `read`, `create`, `update`, `delete` and `list`.

**Everything that is not mentioned is refused.** You never need to write "and nothing else".

### The path that people get wrong

The command line says `secret/mlflow`. KV version 2 serves the values at `secret/data/mlflow`. The `vault kv` commands add `data` for you. **Policies do not.** A policy must use the real path.

A policy for `secret/mlflow` is valid, and it gives permission for an address where there is nothing to read.

### Tokens

A successful login returns a **token**. It carries the names of its policies, and it has a life span (TTL). After that, Vault refuses it. A short life limits the damage if a token leaks.

### AppRole: a login for programs

A person can type a password and look at their phone. A program that starts at 3 a.m. cannot. **AppRole** is Vault's login method for programs. It has two parts:

| Part | Like | Secret? |
|---|---|---|
| `role_id` | A user name | No, but do not advertise it |
| `secret_id` | A password | **Yes** |

A **role** connects a login to policies, and sets how long the tokens live.

```mermaid
flowchart LR
  A["MLflow: role_id + secret_id"] -->|"login"| B["Role 'mlflow'"]
  B -->|"token with policy mlflow-reader, 1 hour"| C["read secret/data/mlflow"]
```

### Is that not a password again?

Yes. The program needs a `secret_id` to get the password. This is sometimes called the "secret zero" problem: some first secret must exist.

But this one is much weaker than what we had. It can be limited in time and number of uses, it leads to only one secret, and it can be replaced without changing the MLflow password.

## Step by step

These outputs come from a real dev server (Vault 2.2.3). IDs and tokens are random, so yours will differ.

### 1. Prepare Vault

If your server from Day 44 is still running, use it. If not:

```bash
docker run --rm -d --name vault -p 8200:8200 \
  -e VAULT_DEV_ROOT_TOKEN_ID=root hashicorp/vault
```

In your terminal, define the helper from Day 44, and store two secrets. The second one belongs to "another team":

```bash
export VAULT_ADDR=http://127.0.0.1:8200
export VAULT_TOKEN=root

vault() {
  docker exec -i -e VAULT_ADDR=http://127.0.0.1:8200 \
    -e VAULT_TOKEN="$VAULT_TOKEN" vault vault "$@"
}

vault kv put secret/mlflow mlflow_password=example
vault kv put secret/other key=value
```

### 2. Write the policy

From this lesson's folder. The file is [`solution/mlflow-reader.hcl`](solution/mlflow-reader.hcl), the same rule as above:

```bash
vault policy write mlflow-reader - < solution/mlflow-reader.hcl
```

```text
Success! Uploaded policy: mlflow-reader
```

- `mlflow-reader` is the policy's name. Remember its exact spelling.
- `-` means "read the policy from the input", and `<` sends the file there.

If a policy with that name exists, it is replaced. That is how the wrong path is repaired.

### 3. Switch on AppRole

```bash
vault auth enable approle
```

```text
Success! Enabled approle auth method at: approle/
```

A new Vault allows only tokens. Every other login method must be switched on.

### 4. Create the role

```bash
vault write auth/approle/role/mlflow \
  token_policies="mlflow-reader" \
  token_ttl=1h \
  token_max_ttl=4h
```

- `mlflow` at the end of the path is the role's name.
- `token_policies` connects it to the policy.
- `token_ttl=1h`: a token lives for one hour. It can be renewed, but never beyond `token_max_ttl`.

Steps 2 to 4 are together in [`solution/setup-approle.sh`](solution/setup-approle.sh). It checks whether AppRole is already on, so it is safe to run twice.

### 5. Log in as MLflow

Collect the two parts, as an administrator would:

```bash
ROLE_ID=$(vault read -field=role_id auth/approle/role/mlflow/role-id)
SECRET_ID=$(vault write -f -field=secret_id auth/approle/role/mlflow/secret-id)
```

`read` for the first, because it already exists. `write -f` for the second, because each call **creates** a new one. (`-f` allows a write with no data.)

Now log in. Any program can do this, and no token is needed first:

```bash
vault write auth/approle/login role_id="$ROLE_ID" secret_id="$SECRET_ID"
```

The answer includes a token, and these lines:

```text
token_duration          1h
token_renewable         true
token_policies          ["default" "mlflow-reader"]
```

`default` is a small policy that nearly every token gets. It lets a token look at itself.

### 6. Prove that it can read one thing only

A permission test has two halves: what must work, and what must **not**.

```bash
export VAULT_TOKEN=$(vault write -field=token auth/approle/login \
  role_id="$ROLE_ID" secret_id="$SECRET_ID")

vault kv get -field=mlflow_password secret/mlflow
vault kv get secret/other
```

```text
example
```

```text
Error reading secret/data/other: Error making API request.

URL: GET http://127.0.0.1:8200/v1/secret/data/other
Code: 403. Errors:

* 1 error occurred:
	* permission denied
```

The second one is a success: the other team's secret is safe. Try to change the password as well. It is also refused, because the policy says `read` and not `update`.

You can ask Vault directly what the current token may do:

```bash
vault token capabilities secret/data/mlflow
vault token capabilities secret/mlflow
```

```text
read
deny
```

There is the `data` detail again.

Go back to being the administrator:

```bash
export VAULT_TOKEN=root
```

## What went wrong for me

I made the policy and the role, and the check still failed:

> AppRole role `mlflow` exists but is not bound to the `mlflow-reader` policy (token_policies=['mlflow_reader']).

Read the two names slowly. I had typed `mlflow_reader`, with an underscore. The policy is called `mlflow-reader`, with a hyphen.

Vault had answered `Success!` when I created the role. I assumed that a success message meant a correct role. I ran the command again with the hyphen, and it worked.

## Break it on purpose

Make my mistake, and see how it looks from the outside:

```bash
vault write auth/approle/role/mlflow token_policies="mlflow_reader"
export VAULT_TOKEN=$(vault write -field=token auth/approle/login \
  role_id="$ROLE_ID" secret_id="$SECRET_ID")
vault kv get secret/mlflow
```

The role is saved: `Success!`. The login works. Then:

```text
Code: 403. Errors:

* preflight capability check returned 403, please ensure client's policies grant access to path "secret/mlflow/"
```

**Vault accepts a policy name that does not exist.** It does not even warn you. Login and policy are separate, so a token can be valid and useless.

The [tests](../../tests/test_docker.py) prove this against a real server:

| Token from | `secret/mlflow` | `secret/other` |
|---|---|---|
| Correct policy | Can read | HTTP 403 |
| `mlflow_reader` (typo) | HTTP 403 | Not tested |

To find it, look at the names inside the token:

```bash
vault token lookup
export VAULT_TOKEN=root
vault policy list
```

Compare the `policies` line with the list. A name that is not in the list gives nothing. Then create the role again with the correct name.

## Common mistakes

| What you see | Likely reason | Look at |
|---|---|---|
| Login fails with `invalid role or secret ID` | Wrong or expired `secret_id` | Create a new one |
| Login fails with `no handler for route` | AppRole is not switched on | `vault auth list` |
| Login works, reading gives 403 | Wrong policy name, or `data` missing in the policy's path | `vault token lookup`, `vault policy read NAME` |
| It worked for an hour, then 403 | The token has expired | Log in again |

## In real projects

- **Give tokens a short life.** The script uses one hour. The program can log in again when it needs to.
- **Treat the `secret_id` as a password.** Limit how long it works (`secret_id_ttl`) and how often (`secret_id_num_uses`). By default both are unlimited. Deliver it by a different route from the `role_id`, so that one leak is not enough.
- **On Kubernetes or a cloud provider, use the platform's own identity.** The platform already knows which program is asking and can prove it to Vault. Then there is no first password to protect.
- **Never use dev mode for real secrets.** It keeps everything in memory, and its root token is known.

## Check your understanding

<details>
<summary>1. A program logs in, then gets a 403 when it reads. Is the problem authentication or authorisation?</summary>

Authorisation. Vault knows who it is, so authentication worked. The token has no permission for that path.
</details>

<details>
<summary>2. The policy says <code>path "secret/mlflow"</code> with <code>read</code>. Why does the read fail?</summary>

KV v2 serves the values at `secret/data/mlflow`. The policy allows a different path, and everything that is not mentioned is refused.
</details>

<details>
<summary>3. Why test that <code>secret/other</code> is refused?</summary>

Because a policy that allows too much also lets MLflow start. Everything would look fine. Only a test of what must fail can show that the limit is real.
</details>

## Exercises

1. Create a second role, `other-app`, that can read only `secret/other`. Prove both halves.
2. Set `secret_id_num_uses=1` on the role, create a new `secret_id`, and log in twice with it. What happens the second time?
3. Put the wrong path in the policy, and compare the error with the one from the wrong policy name.

## Summary

Authentication says who you are, and a policy says what you may do. AppRole lets a program log in and receive a token with a short life and few rights. Vault does not check that a policy name exists, so a working login proves nothing about access. Test the read, and test the refusal.

**Next:** [Day 46](../day-46-data-quality-expectations/) turns to the third problem: data that cannot be trusted.
