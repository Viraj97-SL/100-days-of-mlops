# Day 81: Tag a Release and Publish to the Gitea Package Registry

**Time:** 50 minutes · **Tools:** Git, GitHub Actions or Gitea Actions, Docker

## What you will learn

- What tags, semantic versions and releases are
- What a container registry does, and how an image name is built
- How a tag can start a workflow that builds and publishes everything
- Why the order of the steps decides what happens when something fails

## The problem

A customer complains about a decision that the fraud model made last month. Your manager asks three questions:

1. Which version of the model was running?
2. How good was it, according to our tests?
3. Which code produced it?

Someone finds a Docker image called `latest`. Someone else has a `metrics.json` on their laptop. Nobody can connect the two.

The team wants one page per version that answers all three. You are done when creating the version `v0.1.0` automatically gives you:

- a **release** page that belongs to one exact commit
- a Docker image with the same version, `v0.1.0`
- the file `metrics.json` attached to the page

## Theory

### Tags

Every commit has a long identifier, such as `5381e38...`. It is exact, but no human can remember it. A **tag** is a readable name for one commit:

```bash
git tag -a v0.1.0 -m "First release"
git push origin v0.1.0
```

`-a` creates an **annotated** tag, which also stores the author, the date and a message. Tags are not included in a normal `git push`, so you push them by name.

A branch moves forward with every commit. A tag is meant to stay where it is. Git protects you if you try to reuse a name:

```text
fatal: tag 'v0.1.0' already exists
```

You could force it. Do not, once anyone has used the tag. Two people would then have different things under the same name.

### Semantic versions

[Day 3](../../01-foundations/day-03-uv-lockfile/) introduced versions with three numbers: major, minor, patch. For a model, you must decide what the numbers mean. One useful agreement is:

| Change | Example for a model |
|---|---|
| **Major** | The inputs or outputs changed, so callers must change their code |
| **Minor** | A retrained or better model, with the same inputs and outputs |
| **Patch** | A small repair, such as a fixed library version |

A version that starts with `0.` says: "This is young, and anything may change."

### Releases

A **release** is a page on GitHub or Gitea built around a tag. It adds a title, notes and files, which are called **assets**. The tag says *which commit*. The release says *what it means and what belongs to it*.

### Images and container registries

A Docker **image** is a package that contains a program with everything it needs. ([Module 6](../../06-docker/day-50-training-image/) explains this.) A **container registry** is a server that stores images. You **push** an image to it, and other machines **pull** it.

The name of an image is also its address:

```text
localhost:3000 / gitea-admin/fraud-detector : v0.1.0
registry         owner and image name         tag
```

Gitea has a registry built in, on the same address as the website. GitHub's registry is `ghcr.io`.

An image tag, like a Git tag, is a label. Pushing a second image with the same tag moves the label, usually without a warning. Each image also has a **digest**, such as `sha256:24ee...`, which is calculated from its content. A digest can never point to something else.

### The trigger, and the order

```mermaid
flowchart LR
  T["Tag v0.1.0"] --> A["Train"]
  A --> B["Build image"]
  B --> C["Push image"]
  C --> D["Attach metrics.json"]
```

A workflow stops at the first failing step, but it does **not undo** the steps before it. So put everything that can fail safely first, and everything that is visible to others last. This is like checking your suitcase at home and not at the airport.

## Step by step

### 1. Look at the program that goes into the image

In the project from Day 76, `src/predict.py` judges one payment. Try it:

```bash
git switch main && git pull
git switch -c add-release
python3 -m src.train
python3 -m src.predict 3500 23 8
```

```text
fraud
```

The numbers are the amount, the hour and the number of earlier payments that day. The project's [`Dockerfile`](../day-76-lint-and-test/start/Dockerfile) puts this program into an image, with one important line:

```dockerfile
COPY artifacts/model.joblib artifacts/model.joblib
```

The image receives the model file that the workflow trained a moment before. Try it on your own machine:

```bash
docker build -t fraud-detector:test .
docker run --rm fraud-detector:test 3500 23 8
```

It prints `fraud`, like the program outside Docker.

### 2. Say when to run

The lab's finished workflow is [`solution/release.yml`](solution/release.yml). It starts like this:

```yaml
on:
  push:
    tags:
      - "v*"
```

The star means "anything". `v0.1.0` starts the workflow, while a normal push does not. The quotes keep the pattern as plain text.

### 3. Define the names once

```yaml
    env:
      REGISTRY: localhost:3000
      IMAGE: gitea-admin/fraud-detector
      VERSION: ${{ github.ref_name }}
```

`github.ref_name` is the name of whatever started the run. Here it is the tag, `v0.1.0`. Nobody types the version a second time, so the Git tag and the image tag cannot differ.

### 4. Train first

```yaml
      - name: Train the model and write metrics.json
        run: |
          pip install --break-system-packages numpy scikit-learn joblib
          python3 -m src.train
```

The `|` character starts a text of several lines, so this step runs two commands.

### 5. Log in, build, push

```yaml
      - name: Log in to the registry
        env:
          REGISTRY_TOKEN: ${{ secrets.REGISTRY_TOKEN }}
        run: echo "$REGISTRY_TOKEN" | docker login "$REGISTRY" -u gitea-admin --password-stdin

      - name: Build image
        run: docker build -t "$REGISTRY/$IMAGE:$VERSION" .

      - name: Push image
        run: docker push "$REGISTRY/$IMAGE:$VERSION"
```

- `--password-stdin` reads the token from the pipe. With `-p`, the token would be visible in the list of running programs.
- `-t` gives the image its full name, including the registry. Docker uses that name to decide where to push.
- The dot at the end of `docker build` means "use this folder". It is easy to miss.

### 6. Attach the metrics

```yaml
      - name: Attach metrics.json to the release
        uses: akkuman/gitea-release-action@v1
        with:
          files: artifacts/metrics.json
          token: ${{ secrets.REGISTRY_TOKEN }}
```

### 7. The version for GitHub

On GitHub, create `.github/workflows/release.yml` from the solution file with three changes. First, give the workflow the rights it needs. Put this above `jobs:`

```yaml
permissions:
  contents: write   # create a release
  packages: write   # push an image
```

In the job, use GitHub's registry:

```yaml
    env:
      REGISTRY: ghcr.io
      IMAGE: YOUR-NAME/fraud-detector   # only lower-case letters
      VERSION: ${{ github.ref_name }}
      GH_TOKEN: ${{ github.token }}
```

`github.token` is a short-lived token that GitHub creates for each run, so you do not need to store a secret. Second, log in with it:

```yaml
        run: echo "$GH_TOKEN" | docker login "$REGISTRY" -u "$GITHUB_ACTOR" --password-stdin
```

Third, replace the last step. GitHub's own command line tool is already on the runner:

```yaml
      - name: Create the release
        run: gh release create "$VERSION" artifacts/metrics.json --title "$VERSION"
```

I checked these GitHub changes with `actionlint`. I have not run them.

### 8. Release

Merge the workflow into `main` first. A tag contains the files of its commit, so an older commit would not have the workflow. Then:

```bash
git switch main && git pull
git tag -a v0.1.0 -m "First release"
git push origin v0.1.0
```

In Gitea, I created the release first, which also created the tag. Then I checked the results instead of trusting the green mark. The release had its file:

```text
tag: v0.1.0 assets: ['metrics.json']
```

The registry had the image. I shortened the digests here:

```text
[('fraud-detector', 'sha256:24ee...'), ('fraud-detector', 'sha256:f6fc...'),
 ('fraud-detector', 'v0.1.0')]
```

## A problem in the lab's order

The lab's workflow trained the model **after** pushing the image. Think about a failed training run: the run turns red, but the image `v0.1.0` is already in the registry, and someone may use it. That is why my version trains first.

There is a second, quieter question. The image was built **before** the training step, so it cannot contain the model from that step. Then which model does `metrics.json` describe? I could not answer this from my notes. In the practice project, the order makes it clear: train, then copy that same model into the image, then publish its metrics.

A release that cannot connect its numbers to its model has not solved the problem at the top of this page.

## Common mistakes

| Mistake | What happens |
|---|---|
| Creating the tag, but not pushing it | The workflow never starts |
| Tagging before the workflow is merged | The tagged commit has no workflow, so nothing runs |
| Only publishing `latest` | You cannot say what is running |
| Moving a tag after a mistake | Two different versions share one name. Release `v0.1.1` instead |

## In real projects

- **Build once, then promote.** Test the image, and give that same image to production. Building again may give you newer libraries.
- **Deploy by digest**, not by tag, when it matters. A digest cannot be moved.
- **Test before you publish.** A tag can be placed on any commit, including one with failing tests. Run the tests in the release workflow too. [Day 82](../day-82-reusable-workflows/) shows how to do that without copying.
- **Protect version tags**, so that only a few people can create them. A tag that starts a release is a powerful button.

## Check your understanding

<details>
<summary>1. What is the difference between a tag and a release?</summary>

A tag is a Git name for one commit. A release is a page on the website built around a tag, with notes and files.
</details>

<details>
<summary>2. The last step, attaching the metrics, fails. What exists now?</summary>

The image is already published, because earlier steps are not undone. You must decide whether to repair the release or to publish a new patch version.
</details>

<details>
<summary>3. Version v1.4.0 needs a new input, "country". What should the next version be?</summary>

v2.0.0. Callers must change their code, so it is a major change.
</details>

## Exercises

1. In a practice repository, tag a commit as `v0.1.0`, add another commit, and try to create the same tag again. Read the message.
2. Add the commit identifier (`${{ github.sha }}`) to `metrics.json`, so that the file itself says where it came from.
3. Change the workflow so that it stops when recall is below 0.5. Where must this step be?

## Summary

A tag names one commit for ever, and a release adds the things that belong to it. Let the tag start a workflow, take the version from the tag, and do the risky work before anything is published. Then one page can answer which model ran, how good it was, and where it came from.

**Next:** [Day 82](../day-82-reusable-workflows/) removes the copied steps from your workflow files.
