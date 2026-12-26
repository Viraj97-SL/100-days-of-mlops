# Day 52: Fix a Broken Jupyter + MLflow + SeaweedFS Compose Stack

**Time:** 45 minutes · **Tools:** Docker Compose

## What you will learn

- How one file can start several containers together
- How to read a port mapping, and why a swapped one is so confusing
- How containers find each other by name
- The difference between a volume and a bind mount
- When it is acceptable to run a service without a password

## The problem

A data scientist on the team needs three programs on their laptop:

- **Jupyter**, for notebooks
- **MLflow**, a web page that records training runs ([Day 20](../../03-mlflow/day-20-mlflow-server/))
- **SeaweedFS**, a file store that offers the same interface as Amazon S3

A teammate wrote one file that starts all three. It starts without an error, but two things are wrong:

1. The team agreed that the SeaweedFS web page is on port **9001**. Something answers on 9001, but it is not that page.
2. Jupyter stops at a login page and asks for a **token**, a long random password that is printed in its log.

| Service | Address the team expects |
|---|---|
| Jupyter | `http://localhost:8888` |
| MLflow | `http://localhost:5000` |
| SeaweedFS S3 interface, for programs | `http://localhost:9000` |
| SeaweedFS file browser (its "Filer" page) | `http://localhost:9001` |

You are done when each address opens the right service and none of them asks for a login.

## Theory

### Why Compose exists

With what you know so far, you would type three long `docker run` commands, each with its own ports, folders and options. Everyone on the team would have to type the same ones, in every terminal, every morning.

**Docker Compose** moves all of that into one file, usually called `docker-compose.yml` or `compose.yaml`. You then start everything with `docker compose up` and stop it with `docker compose down`. The file lives in Git, so the setup is shared and reviewed like code.

The file is written in **YAML**, a format in which **indentation carries meaning**. Use spaces, never tabs.

Three words to know:

- A **service** is one program in the stack, such as `mlflow`. Compose starts a container for it.
- A **network** connects the containers of the stack.
- A **volume** keeps data after a container is removed.

### Ports, again, and the trap

A port mapping reads **your machine : container**.

```yaml
ports:
  - "9001:8888"   # your machine : container
```

The number on the right is decided by the program. SeaweedFS uses 8333 for its S3 interface and 8888 for its file browser, and you cannot change that by editing this line. The number on the left is your choice.

Now look at what happens when two mappings are swapped:

```mermaid
flowchart LR
  subgraph wrong["Swapped"]
    w1["localhost:9001"] --> w2["8333: S3 interface"]
    w3["localhost:9000"] --> w4["8888: file browser"]
  end
  subgraph right["Correct"]
    r1["localhost:9000"] --> r2["8333: S3 interface"]
    r3["localhost:9001"] --> r4["8888: file browser"]
  end
```

This is worse than a missing port. With a missing port, nothing answers and you know where to look. With swapped ports, **both still answer**, but with the wrong service. Docker cannot warn you, because both mappings are valid.

You may ask: Jupyter also uses 8888 in its container. Is that a conflict? No. Every container has its own network and its own set of ports. Only the numbers on the **left** share one machine, so only those must be different.

### How containers find each other

Compose creates one private network for the stack and connects every service to it. On that network, **the service name works as an address**.

| Where the program runs | Address of MLflow |
|---|---|
| Your browser, on your laptop | `http://localhost:5000` |
| A notebook, inside the Jupyter container | `http://mlflow:5000` |

Why not `localhost` in the notebook? Because `localhost` always means "this machine", and for the notebook, "this machine" is the Jupyter container. MLflow does not run there.

Between containers you use the container's own port, the right-hand number. So a notebook reaches the S3 interface at `http://seaweedfs:8333`, not at port 9000. Published ports are only for traffic from outside.

### Two ways to keep data

Containers lose their files when they are removed. This stack needs to keep its data, and uses two methods:

```yaml
volumes:
  - ./notebooks:/home/jovyan/work   # bind mount
  - mlflow-data:/mlflow             # named volume
```

| | Bind mount | Named volume |
|---|---|---|
| Left side looks like | A path, such as `./notebooks` | A name, such as `mlflow-data` |
| Where the files are | In a folder that you choose | In a place that Docker manages |
| Good for | Files you open and edit yourself | Files that only the program needs |
| Removed by `docker compose down` | No | No |
| Removed by `docker compose down -v` | No | **Yes** |

Notebooks are your own work, so you want them in your project folder. The MLflow database is for MLflow alone, so Docker can look after it.

## Step by step

### 1. Look at the parts of the file

```bash
cd 06-docker/day-52-compose-dev-stack/solution
```

The corrected file is [`docker-compose.yml`](solution/docker-compose.yml). This is the Jupyter part:

```yaml
services:
  jupyter:
    image: jupyter/base-notebook:python-3.11
    container_name: ml-jupyter
    command: start-notebook.sh --NotebookApp.token=''
    ports:
      - "8888:8888"
    volumes:
      - ./notebooks:/home/jovyan/work
```

- `jupyter` is the service name, and so its address inside the stack.
- `image` is what to run. Nothing is built here; all three images are downloaded.
- `container_name` sets the name that you see in `docker ps`.
- `command` replaces the default `CMD` of the image. The option sets the token to an **empty** text, which turns the login off.
- `jovyan` is the name of the normal user in the Jupyter images.

The MLflow part has a longer command:

```yaml
    command: >-
      mlflow server
      --host 0.0.0.0
      --port 5000
      --backend-store-uri sqlite:////mlflow/mlflow.db
```

- `>-` is YAML for "join these lines into one". It keeps a long command readable.
- `--host 0.0.0.0` accepts connections from outside the container.
- `sqlite:////mlflow/mlflow.db` has four slashes. Three belong to the format, and the fourth starts the full path `/mlflow/mlflow.db`, which is inside the volume.

### 2. The two repairs

These were the only lines that had to change:

```diff
 seaweedfs:
   ports:
-    - "9001:8333"
-    - "9000:8888"
+    - "9000:8333"   # S3 API
+    - "9001:8888"   # Filer UI

 jupyter:
+  command: start-notebook.sh --NotebookApp.token=''
```

### 3. Check the file without starting anything

```bash
docker compose config
```

This reads the file and prints Compose's full understanding of it. For SeaweedFS, I got:

```text
    ports:
      - mode: ingress
        target: 8333
        published: "9000"
        protocol: tcp
      - mode: ingress
        target: 8888
        published: "9001"
        protocol: tcp
```

`published` is your machine and `target` is the container. These names are clearer than `9000:8333`. If you often mix up the two sides, read this output.

### 4. Start the stack

```bash
mkdir -p notebooks
docker compose up -d
docker compose ps
```

Create `notebooks` yourself first. On Linux, if the folder is missing, Docker creates it as `root`, and then the `jovyan` user cannot save notebooks in it.

`-d` runs everything in the background. `docker compose ps` lists the services; each should be `Up`. If one is missing, read its messages with `docker compose logs mlflow`.

### 5. Ask each address

```bash
for port in 8888 5000 9001; do
  curl -s -o /dev/null -w "$port %{http_code}\n" "http://localhost:$port/"
done
```

`-o /dev/null` throws away the page, and `-w` prints the status code. You want `200` (here is the page) or `302` (go to another page). Give the programs a few seconds to start.

**Then open all three in a browser.** A good status code tells you that something answered. It does not tell you that the *right* thing answered, and that was exactly the bug.

My notes do not contain the output of this step, and I did not re-run the stack for this lesson. The [tests](../../tests/test_docker.py) only check that the file is valid.

### 6. See the network from inside

```bash
docker compose exec jupyter python -c "import urllib.request; print(urllib.request.urlopen('http://mlflow:5000/health').read())"
```

`exec` runs a command in a container that is already running. MLflow's `/health` page answers `OK`. Now replace `mlflow` with `localhost` in the address. The connection should be refused, because nothing listens on port 5000 in the Jupyter container.

### 7. Stop it

```bash
docker compose down
```

This removes the containers and the network, and keeps the volumes.

## What went wrong for me

The first instructions I followed were written without looking at my actual file. They guessed at the faults and gave new port lines for all three services, MLflow included. The real file showed that MLflow had been right from the start. The only faults were the two swapped lines and the missing Jupyter setting.

Read the whole file first, and compare it with what you expect, line by line. For ports, write down three columns: my port, the container's port, and what is behind it.

## Break it on purpose

Swap the two left-hand numbers in the SeaweedFS part, and run:

```bash
docker compose config -q
echo $?
```

`-q` prints nothing unless there is a problem, and `$?` is the result of the last command. I tried it, and it prints `0`, which means success. **The broken file is perfectly valid.** Checking the format can never find this mistake.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Swapping the two sides or two lines of `ports` | The wrong service answers, or none | Read it as "my machine : container" |
| Using `localhost` between containers | Connection refused | Use the service name |
| Using the published port between containers | Connection refused | Use the container's port |
| `docker compose down -v` out of habit | The MLflow history is deleted | Leave out `-v` |
| Port 5000 is taken on a Mac | macOS may use it for AirPlay Receiver | Change the left number, for example `5001:5000` |

## In real projects

- **A Jupyter server with no token lets anyone who can reach it run code on it.** By default, a published port listens on every network address of your machine, so others on the same Wi-Fi may reach it. Publish it only to your own machine: `"127.0.0.1:8888:8888"`. The same is sensible for the other ports.
- **MLflow's `--allowed-hosts '*'` and `--cors-allowed-origins '*'` also switch off protection.** They are for a local stack only.
- **The Jupyter project now publishes its images on `quay.io`.** The `jupyter/...` images on Docker Hub are no longer updated, so new work should use `quay.io/jupyter/base-notebook`.
- **SeaweedFS is running here, but MLflow does not use it.** The setting `--default-artifact-root /mlflow/artifacts` is a plain path, and I checked what that means: MLflow tells the **client** to write its files to that path. In this stack the client is the Jupyter container, which does not have the folder. Parameters and metrics work, but saving a model needs more wiring. [Day 29](../../03-mlflow/day-29-remote-artifact-store/) does it properly.
- **"Started" does not mean "ready".** If one service needs another, give it a health check ([Day 55](../day-55-healthcheck/)) and wait for it.

## Check your understanding

<details>
<summary>1. A mapping says <code>"7000:5000"</code>. Which address do you open in your browser?</summary>

`http://localhost:7000`. The left number belongs to your machine. The program itself listens on 5000 in its container.
</details>

<details>
<summary>2. Jupyter and the SeaweedFS file browser both use port 8888 in their containers. Why is that fine?</summary>

Each container has its own network. They only need different ports on your machine, and those are 8888 and 9001.
</details>

<details>
<summary>3. A notebook in this stack cannot connect to <code>http://localhost:5000</code>, but your browser can. Why?</summary>

In the notebook, `localhost` is the Jupyter container. MLflow is in another container, at `http://mlflow:5000`.
</details>

## Exercises

1. Change every port so that it is published only to your own machine. Check the result with `docker compose config`, and look for `host_ip`.
2. Create an experiment on the MLflow page. Run `docker compose down`, then `docker compose up -d`. Is it still there? Predict what `down -v` would do, then try it.
3. Add a fourth service that uses the Day 51 image `ml-serve:v1`. Choose a free port on your machine, then call it from inside the Jupyter container by its service name.

## Summary

Compose describes several containers in one file and gives them a shared network where service names are addresses. A port mapping is "my machine : container", and a swapped pair is hard to spot because both ports still answer. Keep a server without a login on your own machine.

**Next:** [Day 53](../day-53-pytorch-cpu-image/) repairs a PyTorch image that expected a GPU.
