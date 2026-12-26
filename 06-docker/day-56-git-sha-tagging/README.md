# Day 56: Fix a Docker CI Pipeline with Git-SHA Tagging

**Time:** 50 minutes · **Tools:** Bash, Docker, Git

## What you will learn

- What a CI pipeline is, and why its steps have a fixed order
- What a Git SHA is, and why it makes a good image tag
- What each letter in `set -euo pipefail` does
- Why the smallest repair is often the best one

## The problem

It is Friday, and the fraud service starts to give strange answers. You look at the server. It runs `ml-ci-app:latest`. **Which code is that?** Nobody can say. It is whatever was newest when somebody last deployed.

The team wants to end this. A script, `build.sh`, should do four things in order:

1. Run the tests.
2. Build the image.
3. Tag the image with the ID of the current Git commit.
4. Push it to the registry.

With such a tag, you can look at a running service and find the exact commit. But the script does not reach the end.

You are done when one command runs all four steps, and the tag in the registry is the same as the current commit.

## Theory

### What CI is

**Continuous integration** (CI) means that a machine checks every change to the code in the same way. The list of steps is a **pipeline**. Services such as GitHub Actions run pipelines for you, but the core is often a script like this one.

```mermaid
flowchart LR
  T["1. Test"] -->|pass| B["2. Build"] --> G["3. Tag"] --> P["4. Push"]
  T -->|fail| X["Stop"]
```

The order is a safety rule. Tests come first because they are quick and cheap, and code that fails must never reach the registry. This works only if the pipeline **really stops** when a step fails. That is less natural in Bash than you may think.

### The Git SHA

Git gives every commit an ID, calculated from its contents and its history. It is called a **SHA**, after the method that calculates it. The full ID has 40 characters. Git can shorten it, usually to 7:

```bash
git rev-parse --short HEAD
```

```text
55feae4
```

`HEAD` means "the commit I am on now". `rev-parse` turns such a name into the ID.

Compare three ways to tag an image:

| Tag | Tells you which code is inside | Problem |
|---|---|---|
| `latest` | No | It moves with every push |
| `v1.4` | Only if someone wrote it down | A person must choose it, and may use it twice |
| `55feae4` | **Yes**. `git show 55feae4` prints the change | Hard to remember |

You can put several tags on one image, so many teams use a version for people and the SHA for tracing.

### Bash keeps going

Most languages stop when something goes wrong. Bash does not. By default it prints the error and **runs the next line**. In a pipeline, the tests could fail and the broken image would still be published.

One line changes that:

```bash
set -euo pipefail
```

These are three separate switches. I ran a small example of each.

**`-e`: stop when a command fails.** The command `false` does nothing except fail:

```bash
false
echo "still running"
```

Without `-e`, this prints `still running` and ends with exit code 0, as if all went well. With `-e`, it stops at `false` with exit code 1.

**`-u`: stop when a variable has no value.** Look at the two names:

```bash
SHA=55feae4
echo "tag: ml-ci-app:$GIT_SHA"
```

Without `-u`, Bash replaces the unknown variable with **nothing** and continues:

```text
tag: ml-ci-app:
```

With `-u`, it stops and names the culprit and the line:

```text
u.sh: line 2: GIT_SHA: unbound variable
```

**`-o pipefail`: look at the whole pipe.** In `a | b`, the output of `a` goes into `b`. Bash normally looks only at the result of the **last** command:

```bash
grep fraud missing.csv | sort
echo "still running"
```

`grep` fails because the file does not exist, but `sort` is happy to sort nothing. Even with `-e`, the script continues and prints `still running`. With `pipefail`, the failure of `grep` counts, and the script stops with exit code 2.

One limit: `-e` ignores a failure that you are already handling, for example in `if some-command; then` or before `||`. That is intended.

## Step by step

### 1. Prepare a small project

The script expects a Git repository with an app, a test and a Dockerfile. We use the app from Day 55. From the root of this repo:

```bash
mkdir -p ~/ci-practice
cp -r 06-docker/day-55-healthcheck/solution ~/ci-practice/app
cp 06-docker/day-56-git-sha-tagging/solution/build.sh ~/ci-practice/
cd ~/ci-practice
```

Write a test in `app/test_app.py`. It calls the app without starting a server:

```python
from app import app


def test_health():
    assert app.test_client().get("/health").status_code == 200
```

Running tests leaves temporary folders behind. Tell Git to ignore them, then make the first commit:

```bash
printf '__pycache__/\n.pytest_cache/\n' > app/.gitignore
git -C app init
git -C app add .
git -C app commit -m "First version"
```

`git -C app` means "run Git as if I were in the folder `app`".

### 2. Prepare the tools

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install flask pytest
docker run -d --name local-registry -p 5555:5000 registry:2
```

If the registry from [Day 54](../day-54-push-to-registry/) is still running, skip the last line.

### 3. Read the script

This is [`build.sh`](solution/build.sh) in pieces. First, a safety check:

```bash
if [ -n "$(git -C "$APP" status --porcelain)" ]; then
  echo "Uncommitted changes in $APP. Commit them first." >&2
  exit 1
fi
SHA=$(git -C "$APP" rev-parse --short HEAD)
```

- `$( ... )` runs a command and uses its output as text.
- `git status --porcelain` lists changed files in a short form made for scripts. If nothing has changed, it prints nothing.
- `[ -n "..." ]` is true when the text is **not empty**.
- `>&2` sends the message to the error output, where error messages belong.

Why refuse? The image is built from the **files in the folder**, but the SHA describes the **last commit**. If the two differ, the tag is a lie.

Then the four steps:

```bash
python3 -m pytest -q "$APP"
docker build -t ml-ci-app:latest "$APP"
docker tag ml-ci-app:latest "$REGISTRY/ml-ci-app:$SHA"
docker push "$REGISTRY/ml-ci-app:$SHA"
```

If a test fails, pytest returns an exit code that is not 0, and `-e` ends the script there. Nothing is built.

### 4. Run it

```bash
bash build.sh app
```

You should see `1 passed`, then the build, and then the upload. The end of my lab run looked like this (shortened):

```text
=== 4. Push ===
The push refers to repository [localhost:5555/ml-ci-app]
0f752a1982d6: Pushed 
ecc510c1e359: Pushed 
...
55feae4: digest: sha256:b1f476d8fd323e855b4543757933eda76c6475779096e5396bf60113bd60dbdd size: 856
```

Each line is a layer. The last line gives the tag and the digest.

### 5. Compare the registry with Git

```bash
curl http://localhost:5555/v2/ml-ci-app/tags/list
git -C app rev-parse --short HEAD
```

In my lab, the registry answered:

```text
{"name":"ml-ci-app","tags":["55feae4"]}
```

Your tag will be different, but it must be the same as the line that Git prints. The [tests](../../tests/test_docker.py) make this comparison with a real registry.

### 6. Try to cheat

```bash
echo "# a quick change" >> app/app.py
bash build.sh app
```

```text
Uncommitted changes in app. Commit them first.
```

The script stops with exit code 1 before it runs anything. A test covers this too.

## What went wrong for me

The original script saved the commit in a variable named `SHA`, but later used `$GIT_SHA`, a name that nobody had set. My notes do not record the full original script or its error message. When I give Docker a tag that ends in nothing, it says:

```text
error parsing reference: "localhost:5555/ml-ci-app:" is not a valid repository/tag: invalid reference format
```

That message is about the *result* of the mistake. It does not say that a variable was empty.

There were two ways to repair it: change the place where the variable is **used**, or change the place where it is **set**. The code I pasted in did the second, renaming the variable to `GIT_SHA` everywhere. It worked. The image was pushed as `55feae4`.

The lab still rejected it, because its check looked for the name `SHA` in the script. The repair it wanted was this:

```diff
-docker tag ml-ci-app:latest localhost:5555/ml-ci-app:$GIT_SHA
+docker tag ml-ci-app:latest localhost:5555/ml-ci-app:$SHA
```

At first this seems unfair, because my script did the job. But it is a good lesson. In a real company, another script might depend on the name `SHA`. **When you repair someone else's code, make the smallest change that solves the problem.** Do not rename what already works.

## Break it on purpose

Copy `build.sh`, and change `$SHA` to `$GIT_SHA` in the tag line only. Commit your changes in `app`, then run the copy. `-u` stops it with `GIT_SHA: unbound variable` and the line number.

Now remove the `u` from `set -euo pipefail` and run it again. You get the Docker message instead. Which one would you rather see on a Friday evening?

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| No `set -e` | Failed tests do not stop the release | Start with `set -euo pipefail` |
| Deploying `latest` | Nobody knows which code runs | Deploy the SHA tag |
| Building with uncommitted changes | The tag names the wrong code | Check `git status --porcelain` |
| Forgetting `.gitignore` | The test's temporary files count as changes, and the next run refuses to start | Ignore `__pycache__/` and `.pytest_cache/` |
| Running the script with `sh` | `pipefail` may not exist there | Use `bash build.sh` |

## In real projects

- **Test inside the image as well.** This script tests on your machine, not in the image. The two can have different library versions, so the tests can pass while the image is broken.
- **Prepare the environment outside the script.** In the lab, my script installed its own packages with `--break-system-packages` on each run. A virtual environment, or a clean CI machine, is safer.
- **The same SHA does not guarantee the same image.** Our Dockerfile does not fix Flask's version. If you build the same commit next month, you may get another version under the same tag. Pin the versions, build each commit once, and move that one image from test to production.
- **Store the SHA in the image too**, as a label: `--label org.opencontainers.image.revision=$(git rev-parse HEAD)`. It is still there if somebody changes the tag.

## Check your understanding

<details>
<summary>1. A server runs <code>ml-ci-app:55feae4</code>. How do you see the code?</summary>

In the app's repository, `git show 55feae4` shows that change, and `git checkout 55feae4` gives you all the files as they were.
</details>

<details>
<summary>2. A script has <code>set -e</code> but not <code>-u</code>, and misspells a variable. Does it stop at the misspelling?</summary>

No. An unset variable becomes empty text, which is not an error for `-e`. The script stops only if a later command fails because of it, and perhaps none does.
</details>

<details>
<summary>3. Why does the script test before it builds?</summary>

Tests are quick, and they decide whether the rest is worth doing. If they fail, no broken image is built or published.
</details>

## Exercises

1. Make the test fail on purpose, commit it, and run the script. Then remove `-e` and run it again. What was published?
2. Extend the script so that it also pushes the tag `latest`. Then use the digest to show that both tags point to the same image.
3. Add a step after the build that starts the image, requests `/health`, and removes the container. The push should happen only if this works.

## Summary

A pipeline tests, builds, tags and pushes in a fixed order, and must stop at the first failure. `set -euo pipefail` makes Bash do that. Tagging with the Git SHA connects each image to its code, as long as everything is committed.

**Next:** [Day 57](../../07-serving/day-57-flask-api/) begins the serving module with a model behind an API.
