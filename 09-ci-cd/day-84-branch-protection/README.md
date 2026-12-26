# Day 84: Enforce Branch Protection on the main Branch

**Time:** 45 minutes · **Tools:** GitHub or Gitea, Bash, curl

## What you will learn

- Why a red check does not stop anyone by itself
- What branch protection is, and what each setting prevents
- Why the author of a change should not be the one who approves it
- How to test a rule, and which gaps the lab's rule left open

## The problem

Yesterday's incident has a second half. A pull request had a **red** check, and an administrator merged it anyway. `main` was broken for an hour.

The team looks for the cause and finds two gaps:

1. CI ran only the linter. The tests existed, but no job ran them.
2. The website showed the red mark and still offered the merge button. The checks were only advice.

You are done when CI runs both `lint` and `test`, and when `main` accepts a change only if all of these are true:

- it comes through a pull request
- `lint` and `test` are green
- at least one other person has approved it
- this applies to administrators too

## Theory

### Advice or rule

There are two kinds of protection. A sign that says "Do not enter" is advice. A locked door is a rule. Everything you built since [Day 76](../day-76-lint-and-test/) is a sign. It gives good information, and anyone in a hurry can walk past it.

**Branch protection** is the lock. It is a setting on the server that refuses changes to a branch unless your conditions are met. It must be on the server, because anything on a person's own computer can be skipped by that person.

### Status checks

When a job finishes, the CI system reports a **status check** for that commit: a name and a result. In Gitea, the name looks like this:

```text
CI / lint (pull_request)
```

This is the workflow's name, the job's name and the event. GitHub mostly shows the job's name.

A **required** status check is one that must be green before a merge. The server compares **names**. It does not know what your test does, only that a check with this name reported success. Two rules follow:

1. **Run the check once before you require it.** The website can only offer you names that it has seen. The lab therefore had two parts in a fixed order: first add the `test` job, then create the rule.
2. **Renaming a job breaks the rule.** The server then waits for a name that never arrives, and every pull request is stuck. If you renamed the workflow from `CI` to `Main` on [Day 82](../day-82-reusable-workflows/), a rule for `CI / test*` no longer matches.

The star works as on Day 81: `CI / test*` accepts any ending, so it matches both events and every cell of a matrix.

### Reviews and separation of duties

A machine can say "the tests pass". It cannot say "this is a good idea". That needs a person.

**Separation of duties** means that one person cannot do every part of a sensitive action alone. In a bank, one employee prepares a large payment and another one approves it. This is not about distrust. It protects against honest mistakes, and also against a stolen account.

GitHub and Gitea support this: the author of a pull request cannot give the approval that it needs.

### Stale approvals

Imagine this order of events. You approve a pull request. Then the author pushes another commit. Does your approval still count?

By default, it often does. You would then have approved code that you never saw. The setting **dismiss stale approvals** removes approvals when new commits arrive.

### How each setting closes one path

```mermaid
flowchart TD
  C["Change"] --> P{"Through a pull request?"}
  P -->|no| X["Refused"]
  P -->|yes| K{"lint and test green?"}
  K -->|no| X
  K -->|yes| R{"Approved by someone else?"}
  R -->|no| X
  R -->|yes| M["Merged"]
```

## Step by step

### 1. Make sure that the checks exist

The lab started with only a `lint` job. I added the `test` job, as on Day 76, and pushed it to `main` while direct pushes were still possible. Then I looked at the names:

```text
state: success
[('CI / lint (push)', 'success'), ('CI / test (push)', 'success')]
```

Write down the names in **your** project. You will need them exactly.

### 2. Create the rule on GitHub

Open your repository, then **Settings**, then **Branches**, and add a classic branch protection rule for `main`. GitHub changes its pages from time to time, and also offers the newer "rulesets", which do the same job. Turn on:

| Setting | Closes this gap |
|---|---|
| Require a pull request before merging | Pushing directly to `main` |
| Require approvals: 1 | Merging your own change without a review |
| Dismiss stale approvals when new commits are pushed | Changing the code after the approval |
| Require status checks to pass: `lint`, `test` | Merging a red change |
| Do not allow bypassing the above settings | Administrators walking around all of it |

Use the names exactly as your pull request shows them. After Day 82, a called job has a double name, such as `test / test`, and a matrix from Day 78 has one name per cell, such as `test (train)`.

Two notes. For free accounts, this needs a public repository. And if you work alone, nobody can approve your pull requests, so set the number of approvals to 0 for practice, or invite a second person.

### 3. The same rule as a script

A rule that you click together is hard to repeat for twenty repositories. Gitea and GitHub also accept such settings through their **API**, an address that programs can send requests to. The script [`solution/protect-main.sh`](solution/protect-main.sh) does this for Gitea.

It begins with:

```bash
#!/usr/bin/env bash
set -euo pipefail
```

`-e` stops at the first error, `-u` treats a missing variable as an error, and `pipefail` notices errors inside a pipe. A security script must never continue half-finished.

Then it sends the request:

```bash
curl -fsS -X POST "$GITEA_URL/api/v1/repos/$GITEA_REPO/branch_protections" \
  -H "Authorization: token $GITEA_TOKEN" \
  -H "Content-Type: application/json" \
```

- `-f` makes `curl` return an error code when the server refuses. Without it, a failed request looks like success.
- `-s` hides the progress bar, and `-S` still shows errors.
- The address and the token come from the environment, as on [Day 80](../day-80-repository-secrets/), so there is no password in the file.

The settings follow as JSON:

```json
{
  "rule_name": "main",
  "enable_push": false,
  "enable_status_check": true,
  "status_check_contexts": ["CI / lint*", "CI / test*"],
  "required_approvals": 1,
  "dismiss_stale_approvals": true,
  "block_admin_merge_override": true
}
```

`enable_push: false` refuses direct pushes. A "context" is Gitea's word for the name of a check.

If you have your own Gitea server, run it like this, with a token that may administer the repository:

```bash
export GITEA_URL=http://localhost:3000 GITEA_REPO=owner/fraud-detector
read -rs GITEA_TOKEN && export GITEA_TOKEN
bash protect-main.sh
```

`read -rs` lets you paste the token without showing it, so it does not land in your command history.

### 4. Try to break in

A lock is only proven when it refuses. Try to push to `main`:

```bash
git switch main
git commit --allow-empty -m "Test the lock"
git push
git reset --hard origin/main
```

The push must be **rejected**. The last command removes the test commit from your own copy. It also discards any uncommitted work, so save that first.

Then open a pull request with a failing test and look at the merge button, as an administrator.

For Gitea, this repository has an automatic test for the same questions. It starts a real server, runs the script and tries each path as an administrator:

| Attempt | Result |
|---|---|
| Change `main` directly | Refused |
| Merge before the checks have passed | Refused |
| Force the merge as an administrator | Refused |
| Merge with green checks, but without a review | Refused |
| Merge with green checks and one approval | Accepted |

The last row matters as much as the others. A rule that refuses everything is easy to write and useless.

## What the lab's rule left open

I passed the lab. Later, I read the rule that the server had saved:

```text
"enable_push": false,
"enable_status_check": true,
"required_approvals": 1,
"dismiss_stale_approvals": false,
```

Two things are wrong with it:

1. **Old approvals stay valid.** A change could be approved and then replaced.
2. **An administrator could still force the merge.** That was the original incident! The rule that the lab's Gitea returned had no setting for this at all. Newer versions have `block_admin_merge_override`.

The task's list was complete, but the incident could have happened again the next day. When you repair the cause of an incident, repeat the incident. If it still works, you are not finished. My script adds both settings.

## Common mistakes

| Mistake | What happens |
|---|---|
| Requiring a check that never ran, or a wrong name | Every pull request waits for ever |
| Requiring a workflow that only runs for some files | On GitHub, the check stays "pending" for other changes, and they are stuck |
| Leaving the administrator exception open | The rule disappears exactly when people are in a hurry |
| Requiring five approvals | People approve without reading |

## In real projects

- **Protect the workflow files too.** The server trusts names. Somebody can change `ci.yml` so that the `test` job does nothing, and it stays green. On GitHub, use a `CODEOWNERS` file, so that changes in `.github/` need approval from a specific team.
- **Plan for emergencies.** Decide in advance who may remove the rule, for how long, and where it is written down. Without a plan, people invent one at 3 a.m.
- **Require more than code checks.** For a model, a quality gate such as [Day 70](../../08-monitoring/day-70-quality-gates/) can be a required check too.
- **Look at the rules regularly.** Someone always "turns it off for five minutes".

## Check your understanding

<details>
<summary>1. The pull request shows a red check, but the merge button works. What is missing?</summary>

The check is not required. Running a check and requiring it are two different settings.
</details>

<details>
<summary>2. After you renamed a job, all pull requests wait for a check. Why?</summary>

The rule still asks for the old name, and nothing reports under it any more. Change the name in the rule.
</details>

<details>
<summary>3. Why should the rule also apply to administrators?</summary>

They have the most power, so their mistakes, or a stolen account, do the most damage. In this story, the administrator caused the incident.
</details>

<details>
<summary>4. All checks are green and there is one approval. Is the change safe?</summary>

Safer, but not certainly safe. The checks find only what they look for, and the reviewer can miss something. That is why you still need Day 83.
</details>

## Exercises

1. Protect `main` in your practice project. Then try all five attempts from the table in step 4 and write down the results.
2. Turn on "dismiss stale approvals" with a friend as the reviewer. Get an approval, push another commit, and watch what happens.
3. Repeat the original incident: as the owner, try to merge a red pull request. Which one setting decides whether you can?

## Summary

Checks give information, and branch protection turns them into a rule. Require a pull request, the named checks and another person's approval, and include administrators. Then try to break in yourself, because a lock that nobody has tested is only a sign.

**Next:** [Day 85](../../10-orchestration-k8s/day-85-first-argo-workflow/) starts the last module: running training pipelines on Kubernetes.
