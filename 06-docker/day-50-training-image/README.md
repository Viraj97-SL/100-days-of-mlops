# Day 50: Create Docker Image for ML Training Environment

**Time:** 50 minutes · **Tools:** Docker

## What you will learn

- What a container is, and how it differs from a virtual machine and a virtual environment
- The difference between an image and a container
- What each line of a Dockerfile does
- Why the order of those lines decides whether a rebuild takes seconds or minutes
- What happens to your files when a container is deleted

## The problem

The fraud-detection team has a training script, `train.py`. It needs Python and four libraries: scikit-learn, pandas, NumPy and joblib.

On one laptop it works. The second engineer has a different version of Python. The third uses another operating system, and one library will not install. Each new person loses half a day, and nobody is sure that two people are really training in the same way.

The team wants every engineer to type **one command** and get the same training environment:

```bash
docker run --rm ml-trainer:v1
```

`ml-trainer:v1` does not exist yet. Your job is to write the file that builds it. You are done when that command trains a model on a machine that has Docker and nothing else.

## Theory

### What a container is

A program needs more than its own code. `train.py` needs Python, the libraries, and system files that those libraries use. A **container** is a normal running program that has been given its own private view of the computer: its own files, its own network and its own list of processes.

Inside the container, the program sees the files that you packed for it. It does not see your laptop's Python, your other projects or your home folder.

### Three kinds of isolation

You already know one way to separate projects: the virtual environment from [Day 1](../../01-foundations/day-01-virtual-environments/). A virtual machine is another. A container sits between them.

The important word here is **kernel**. The kernel is the core of an operating system. It controls memory, disks and running programs.

| | Virtual environment | Container | Virtual machine |
|---|---|---|---|
| Isolates | Python libraries | All files, network and processes | A whole computer |
| Includes its own Python | No, it uses the one you have | Yes | Yes |
| Includes system software | No | Yes | Yes |
| Includes its own kernel | No | **No, it shares the host's** | Yes |
| Usually starts in | No start needed | About a second | Longer, because a system must boot |

Think of housing. A virtual environment is your own shelf in a shared kitchen. A container is a flat: your own rooms, but the building's water and foundations are shared. A virtual machine is a separate house.

Because Linux containers share a Linux kernel, Docker Desktop on Windows and macOS quietly runs one small Linux virtual machine, and your containers live inside it.

### Image and container

People mix up these two words all the time.

- An **image** is a package on disk. It never changes after it is built.
- A **container** is what you get when you run an image. You can start many containers from one image.

If you know Python classes, an image is like a class and a container is like an object made from it. Or think of a recipe and the cakes you bake from it: eating one cake does not change the recipe.

```mermaid
flowchart LR
  D["Dockerfile + train.py"] -->|docker build| I["Image ml-trainer:v1"]
  I -->|docker run| C1["Container 1"]
  I -->|docker run| C2["Container 2"]
```

The name `ml-trainer:v1` has two parts. `ml-trainer` is the **repository** (the name) and `v1` is the **tag** (a label, usually a version). If you leave out the tag, Docker uses `latest`.

### Registries, and why you never start from nothing

You do not have to pack Python yourself. Someone has already built an image with Python inside. It is stored in a **registry**, a server that keeps images for others to download. The default one is Docker Hub.

Our starting point is `python:3.11-slim`. It holds a small Debian Linux system and Python 3.11. `slim` means that extras such as compilers were left out. In my build log, its layers came to about 46 MB of downloads. [Day 54](../day-54-push-to-registry/) shows how to run a registry of your own.

### The Dockerfile

A **Dockerfile** is a text file with one instruction per step. Docker reads it from top to bottom. We need five instructions:

| Instruction | What it does | When it runs |
|---|---|---|
| `FROM` | Chooses the image to start from | Build |
| `WORKDIR` | Sets the current folder, and creates it if needed | Build, and also the start folder at run time |
| `RUN` | Runs a command and keeps the files it changed | Build |
| `COPY` | Copies files from your machine into the image | Build |
| `CMD` | Records the default command | **Only stored** at build time; used when a container starts |

`RUN` and `CMD` are easy to confuse. `RUN pip install ...` happens once, when you build. `CMD ["python3", "train.py"]` happens each time somebody starts a container.

### Layers and the build cache

Each `RUN`, `COPY` and `WORKDIR` step stores its file changes as a **layer**. An image is a stack of layers.

Docker keeps old layers in a **cache**. On the next build it asks, for each step from the top: "Is this the same as last time?"

- For `RUN`, it compares the text of the command.
- For `COPY`, it compares the contents of the files.
- **As soon as one step is different, that step and every step after it run again.** A layer is built on top of the one below, so it cannot be trusted if the one below has changed.

Now compare two orders after you edit one line in `train.py`:

```mermaid
flowchart TB
  subgraph good["Good order: libraries first"]
    direction TB
    a1["FROM python:3.11-slim (reused)"] --> a2["RUN pip install (reused)"] --> a3["COPY train.py (runs again)"]
  end
  subgraph bad["Bad order: code first"]
    direction TB
    b1["FROM python:3.11-slim (reused)"] --> b2["COPY train.py (runs again)"] --> b3["RUN pip install (runs again)"]
  end
```

Both images work. In the bad order, every small edit downloads and installs all the libraries again. The rule: **put what changes rarely at the top, and what changes often at the bottom.**

### The build context and `.dockerignore`

In `docker build -t ml-trainer:v1 .`, the dot at the end is not decoration. It is the **build context**: the folder whose files the build is allowed to use. `COPY` cannot reach anything outside it.

A project folder also contains data, the `.git` folder and perhaps a file of passwords. A line such as `COPY . .` would put all of that into the image, and anyone who has the image can read it. A file named `.dockerignore`, in the context folder, lists what to leave out. It looks like a `.gitignore`:

```text
.git
.env
data/
ml-env/
__pycache__/
```

Our Dockerfile copies one named file, so nothing else can slip in. Add a `.dockerignore` anyway. Someone may write `COPY . .` later.

### What happens to files

A running container can write files. They go into a thin, private layer that belongs to **that container only**. The image does not change. When the container is deleted, the layer goes with it.

This matters for training, because the result **is** a file. To keep it, store it outside the container:

| Method | What it is | Good for |
|---|---|---|
| **Bind mount** | A folder of your machine, shown inside the container | Getting files out; editing code during development |
| **Volume** | Storage that Docker creates and manages | Databases and other data that programs keep |

[Day 52](../day-52-compose-dev-stack/) uses both.

## Step by step

### 1. Look at the two files

From the root of this repo:

```bash
cd 06-docker/day-50-training-image/solution
cat train.py
```

[`train.py`](solution/train.py) trains a small random forest on ten made-up payments, saves it as `model.pkl` and prints the accuracy. It is a small stand-in for the lab's own script.

The [Dockerfile](solution/Dockerfile) is what we build from. Take it in pieces.

### 2. Choose the starting point

```dockerfile
FROM python:3.11-slim

WORKDIR /app
```

We start from a system that already has Python 3.11. Then we create `/app` and work there, so that the later steps do not write into the root folder of the system.

### 3. Install the libraries

```dockerfile
RUN pip install --no-cache-dir scikit-learn pandas numpy joblib
```

We need no virtual environment, because the container is already isolated.

`--no-cache-dir` tells pip not to keep its downloaded files. On a laptop that cache saves time later. In an image it would only take up space forever, because nobody runs pip there again.

### 4. Add the code and the command

```dockerfile
COPY train.py .

CMD ["python3", "train.py"]
```

`.` means the current folder inside the image, which is `/app`. The code comes **after** the libraries, for the reason in the layers section.

The square brackets in `CMD` are the **exec form**: a list of the program and its arguments. Docker starts the program directly, without a shell in between. That lets it receive the stop signal from `docker stop`. Use double quotes, because Docker reads the list as JSON.

### 5. Build the image

```bash
docker build -t ml-trainer:v1 .
docker images ml-trainer:v1
```

`-t` gives the image its name and tag. Without it, you get an image that you can only find by a long ID.

The first build takes the longest, because it downloads the base image and the libraries. My build of this image shows as 692 MB in `docker images`. Yours may differ.

### 6. Run it

```bash
docker run --rm ml-trainer:v1
```

`docker run` creates a container and starts its `CMD`. `--rm` deletes the container when the program ends, so stopped containers do not pile up. The script prints:

```text
training accuracy: 1.0
```

Do not be proud of that score. The model is marked on the same ten rows it learned from. It proves that the setup works, and nothing more.

You can also replace the default command for one run. Whatever you write after the image name is used instead of `CMD`:

```bash
docker run --rm ml-trainer:v1 python3 -c "import sklearn, pandas, numpy, joblib; print('OK')"
```

This checks that every library can be imported inside the image. It should print `OK`.

### 7. See the cache work

Run the same build again. Docker marks the steps as `CACHED`, and it finishes almost at once. Now change the text in the `print` line of `train.py` and build again. The `pip install` step should still be `CACHED`; only the `COPY` step runs.

### 8. Get the model out

`--rm` deleted the container, and `model.pkl` went with it. Run it again with a bind mount:

```bash
mkdir -p out
docker run --rm -v "$PWD/out:/out" -w /out ml-trainer:v1 python3 /app/train.py
ls out
```

- `-v "$PWD/out:/out"` shows your folder `out` inside the container as `/out`. The left side is your machine, the right side is the container.
- `-w /out` starts the program in that folder. The script saves to the current folder, so the model lands there.

You should now see `model.pkl` on your own machine. On Linux it may belong to `root`, because the program runs as root inside the container.

Why not mount to `/app`? Because a mount **covers** what is already in that folder. `train.py` would disappear behind your empty folder, and the run would fail.

The [tests](../../tests/test_docker.py) build this image and run it. I ran the mount in this step by hand, and `model.pkl` appeared in `out`.

## Break it on purpose

Move `COPY train.py .` above the `RUN pip install` line and build. It works, and the output is the same. Now change one character in `train.py` and build once more. Every library is installed again.

This bug never shows an error. You only notice it as a slow day.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Forgetting the final `.` in `docker build` | Docker complains that an argument is missing | Give it the context folder |
| Editing the code and not rebuilding | The container still runs the old code | Build again; an image never changes by itself |
| Copying the code before the libraries | Every edit reinstalls everything | Libraries first, code last |
| Expecting `model.pkl` to survive `--rm` | The model is gone | Mount a folder, or upload the model |
| Installing `sklearn` | That is the import name, not the package name | Install `scikit-learn` |
| Deleting a secret in a later step | It is still stored in the earlier layer | Never copy it in |

## In real projects

- **This image is not reproducible yet.** No versions are pinned, so a build next month may install different libraries. An image that is already built stays fixed, but a rebuild does not. Copy in a lockfile and install from that ([Day 3](../../01-foundations/day-03-uv-lockfile/)).
- **Send the model somewhere safe.** A mounted folder is fine on a laptop. On a server, upload the model to a registry such as MLflow ([Day 25](../../03-mlflow/day-25-model-registry/)).
- **Do not run as root.** A container runs as root unless you say otherwise. If someone breaks into the program, that gives them more power than they need. Create a normal user and switch to it with `USER`.
- **Keep data out of the image.** Data changes more often than code, may be private, and makes every download slow. Mount or download it at run time.

## Check your understanding

<details>
<summary>1. You start three containers from one image, and one of them deletes <code>/app/train.py</code>. What do the others see?</summary>

Their file is still there. Each container writes to its own private layer, and the image does not change.
</details>

<details>
<summary>2. You add one library to the <code>RUN pip install</code> line. Which steps run again?</summary>

That step and everything after it, so `RUN pip install` and `COPY train.py`. `FROM` and `WORKDIR` come before the change and are reused.
</details>

<details>
<summary>3. A colleague says: "We use Docker, so our results are reproducible." Are they right?</summary>

Only partly. Everyone who runs the **same built image** gets the same libraries. But if each person builds it from a Dockerfile without fixed versions, they may get different ones. Data and random seeds matter too.
</details>

<details>
<summary>4. Why can a container start much faster than a virtual machine?</summary>

It uses the kernel that is already running on the host. A virtual machine must boot an operating system of its own.
</details>

## Exercises

1. Write a `requirements.txt` with exact versions, copy it in before the install step, and install from it. Then edit `train.py` and confirm that the install step is still cached.
2. Run `docker history ml-trainer:v1`. Match each line to a line in your Dockerfile, and find the biggest layer.
3. Create a normal user in the Dockerfile and switch to it with `USER`. Run the image, read the error if there is one, and work out which folder that user is not allowed to write to.

## Summary

An image is a fixed package, and a container is a running copy of it. A Dockerfile lists the steps that build the image, and each step is cached as a layer, so libraries go before code. Files written inside a container disappear with it unless you mount a folder or upload them.

**Next:** [Day 51](../day-51-multi-stage-build/) keeps the training tools out of the image you ship.
