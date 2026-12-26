# Day 54: Push ML Model Images to Container Registry

**Time:** 35 minutes · **Tools:** Docker, registry:2

## What you will learn

- What a registry is, and how images travel between machines
- How to read a full image name
- What `docker tag`, `docker push` and `docker pull` really do
- Why a tag can change its meaning, and a digest cannot

## The problem

The team has packed the fraud detector into an image, `fraud-detector:v1`. It works on the machine that built it. The servers that should run it cannot find it, because the image exists **only on that one machine**.

The company has its own private registry for this purpose. In this lesson it runs at `localhost:5555`. There is also a script, `push.sh`, but it stops after building the image. Nobody wrote the part that publishes it.

You are done when one run of the script builds the image, publishes it, and the registry itself confirms that it has `fraud-detector` with the tag `v1`.

## Theory

### What a registry does

A **registry** is a server that stores images. If you know Git, the roles are similar:

| Git | Docker |
|---|---|
| Your local repository | The images on your machine |
| GitHub | A registry |
| `git push` | `docker push` |
| `git clone` or `git pull` | `docker pull` |

```mermaid
flowchart LR
  L["Your laptop"] -->|docker push| R[("Registry")]
  R -->|docker pull| S1["Server 1"]
  R -->|docker pull| S2["Server 2"]
```

Docker Hub is a public registry, and the default one. Companies usually have a private one, for example Amazon ECR, Google Artifact Registry, GitHub's registry or Harbor. The registry software is itself available as an image, `registry:2`, so you can run one on your laptop.

### The address is part of the name

Git keeps the remote address in a settings file. Docker does not. **The address of the registry is written into the name of the image.**

```text
localhost:5555/fraud-detector:v1
|              |              |
registry       repository     tag
```

If the first part is missing, Docker assumes Docker Hub. So `python:3.11-slim` is short for `docker.io/library/python:3.11-slim`, which is what you see in the build output of the earlier days.

This explains a common surprise. If you run `docker push fraud-detector:v1`, Docker does not look for your company's registry. It tries Docker Hub and is refused.

### What tagging does

`docker tag` gives an existing image **a second name**. It copies nothing and uploads nothing. Afterwards, `docker images` shows two lines with the same image ID.

Think of a parcel. `docker build` packs it, `docker tag` writes the address on the label, and `docker push` sends it. A parcel with an address on it is still in your hands.

### Push sends layers

An image is a stack of layers ([Day 50](../day-50-training-image/)), and `push` sends each one separately. If the registry already has a layer, Docker does not send it again. This is why the second version of an image uploads much faster than the first: usually only the code layer is new. Pulling works in the same way.

### Tags move, digests do not

A **tag** is a label that somebody chose. Nothing stops them from putting the same label on a different image tomorrow. If you deploy `fraud-detector:v1` today and again next month, you may get two different programs.

A **digest** is calculated from the content of the image. It looks like `sha256:b1f476d8...`. If one byte changes, the digest changes. Nobody chooses it, and it can never point to anything else.

| | Tag | Digest |
|---|---|---|
| Example | `fraud-detector:v1` | `fraud-detector@sha256:b1f4...` |
| Written with | `:` | `@` |
| Easy to read | Yes | No |
| Can point to another image later | **Yes** | No |
| Good for | People | Deployments that must not change |

A tag is like "the current manager". A digest is like a fingerprint.

## Step by step

### 1. Start a registry

```bash
docker run -d --name local-registry -p 5555:5000 registry:2
curl http://localhost:5555/v2/
```

The registry program listens on port 5000 in its container, and we publish it as 5555. `/v2/` is the start of its web interface. An answer of `{}` means that it is ready.

### 2. Read the script

Open [`push.sh`](solution/push.sh). It begins with:

```bash
#!/usr/bin/env bash
set -euo pipefail

REGISTRY="${REGISTRY:-localhost:5555}"
IMAGE="fraud-detector:v1"
```

- The first line says which program should run the file: `bash`.
- `set -euo pipefail` makes the script stop at the first error. [Day 56](../day-56-git-sha-tagging/) explains it letter by letter.
- `${REGISTRY:-localhost:5555}` means: use the variable `REGISTRY` if it has a value, otherwise use `localhost:5555`. The same script can then publish to a real registry without being edited.

Then come the build and the two lines that were missing:

```bash
docker build -t "$IMAGE" "${1:-.}"
docker tag "$IMAGE" "$REGISTRY/$IMAGE" # a second name for the same image
docker push "$REGISTRY/$IMAGE"         # this is what uploads it
```

`$1` is the first word after the script's name: the folder with the Dockerfile. Without it, the script uses the current folder.

Finally, the script asks the registry:

```bash
curl -fsS "http://$REGISTRY/v2/fraud-detector/tags/list"
```

`-f` makes `curl` fail when the server reports an error. Without it, `curl` prints the error page and still reports success. `-s` hides the progress bar, and `-S` still shows errors.

Why ask at all, if `push` did not fail? Because it checks the goal and not the command. You ask the place that the servers will ask.

### 3. Run it

The script needs a folder with a Dockerfile. We use the image from Day 50:

```bash
cd 06-docker/day-54-push-to-registry/solution
bash push.sh ../../day-50-training-image/solution
```

The last line should be:

```text
{"name":"fraud-detector","tags":["v1"]}
```

You can also list everything in the registry:

```bash
curl http://localhost:5555/v2/_catalog
```

```text
{"repositories":["fraud-detector"]}
```

The [tests](../../tests/test_docker.py) do the same: they start a real registry, run this script and read the tag back.

### 4. Play the part of a server

A list is good evidence. A download is better. Delete your local copies, then get the image back from the registry:

```bash
docker rmi fraud-detector:v1 localhost:5555/fraud-detector:v1
docker run --rm localhost:5555/fraud-detector:v1
```

`docker rmi` removes the local names. When the last name is gone, Docker removes the image too. `docker run` then does not find it, pulls it from the registry, and starts it. It should print the training accuracy from Day 50.

### 5. Find the digest

```bash
docker inspect --format '{{.RepoDigests}}' localhost:5555/fraud-detector:v1
```

This prints the name with `@sha256:` and a long code. If you still have the Day 50 image and nothing in it changed, you may also see `ml-trainer@sha256:` with the same code: two names, one image. `docker push` prints the same digest at the end of its output. You can use the whole text in `docker run` in place of the tag.

## Break it on purpose

Show yourself that a tag can move. Change the printed text in the Day 50 `train.py`, run `push.sh` again and repeat step 5. The tag is still `v1`. The digest is different. The registry replaced the meaning of `v1` without any warning.

Restore `train.py` afterwards.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Running `docker tag` and stopping there | Nothing reaches the registry | `docker push` does the upload |
| Pushing without the address in the name | Docker tries Docker Hub and is refused | Tag it as `address/name:tag` first |
| Using `localhost:5555` on another machine | That machine looks for a registry on itself | Use the real name of the registry server |
| Removing the registry container | The images stored in it are lost | Give it a volume: `-v registry-data:/var/lib/registry` |
| Trusting `latest` to be the newest | It is a normal tag that moves only when someone pushes it | Use clear versions |

## In real projects

- **Deploy by digest when it must not change:** `image@sha256:...`. Many registries can also forbid replacing an existing tag. Switch that on.
- **This registry has no login and no encryption.** That is fine on `localhost` and nowhere else. Anyone who can reach it could replace your model. Docker makes an exception for `localhost`; for other addresses it expects HTTPS.
- **Scan images for known security problems before you publish them**, for example with Trivy. The base image and the libraries can have problems even if your own code is perfect.
- **Never put a password in an image.** Everyone who can pull it can read every layer.

## Check your understanding

<details>
<summary>1. You ran <code>docker tag</code> without an error, but the server still says that the image does not exist. Why?</summary>

`docker tag` only adds a name on your own machine. The upload happens with `docker push`.
</details>

<details>
<summary>2. Two servers run <code>fraud-detector:v1</code> and give different answers. How is that possible?</summary>

Someone may have pushed a new image as `v1` between the two downloads. Compare the digests to be sure.
</details>

<details>
<summary>3. Your image is 692 MB, but pushing a new version takes a few seconds. Why?</summary>

The base and library layers are already in the registry. Only the layers that changed are sent.
</details>

## Exercises

1. Push the same image a second time as `v2`. Read the output: which words does Docker print for layers that the registry already has? Then list the tags.
2. Remove `local-registry` with `docker rm -f`, start it again with a named volume, and push. Remove and start it once more. Is your image still there?
3. Run the script against an address where nothing listens: `REGISTRY=localhost:5999 bash push.sh ../../day-50-training-image/solution`. At which step does it stop, and what is the exit code?

## Summary

A registry stores images so that other machines can download them, and its address is part of the image's name. `docker tag` adds the name, and only `docker push` uploads. Tags are labels that can move, so use a digest when you need to know exactly what runs.

**Next:** [Day 55](../day-55-healthcheck/) teaches Docker to check whether an app really works.
