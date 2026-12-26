# Day 51: Create Multi-Stage Docker Build for ML Serving

**Time:** 45 minutes · **Tools:** Docker, Flask

## What you will learn

- Why training and serving need different images
- How a multi-stage build uses tools without shipping them
- Why the library versions must match in both stages
- How ports connect a container to your machine, and what `port is already allocated` means

## The problem

The team has a fraud model behind a small web service. Another program sends it a payment, and it answers "fraud" or "not fraud". It runs as a Docker image called `ml-serve:v1`.

The image was built in one go: install everything, train the model, start the service. So the image that runs in production also contains the training script and pandas, which the service never uses.

That has a cost:

- **Size.** Every server must download and store the extra files.
- **Security.** Each extra package may have a security problem that you have to fix.
- **Privacy.** Anyone with the image can read your training code.

You are done when the final image holds the trained model and the service, contains no training script and no pandas, and still answers requests.

## Theory

### Building and running need different things

To bake bread you need flour, an oven and bowls. To sell it you need a shelf. A bakery does not hand the oven to the customer.

| | Training | Serving |
|---|---|---|
| Job | Read data, fit a model, save a file | Load the file, answer requests |
| Needs pandas | Yes, to handle the table | No |
| Needs Flask (a small Python web framework) | No | Yes |
| Runs | Once per model | All day |

Only **one file** has to travel from one side to the other: `model.pkl`, the saved model.

### Why you cannot delete the extras afterwards

A first idea is to add `RUN pip uninstall pandas` at the end. It does not make the image smaller. Remember from [Day 50](../day-50-training-image/) that each step adds a **layer** on top of the others. The earlier layer still contains pandas. The later one only marks it as hidden.

### Multi-stage builds

A Dockerfile may contain more than one `FROM`. Each `FROM` starts a new **stage** with a fresh, separate file system. You can then copy chosen files from an earlier stage:

```mermaid
flowchart LR
  subgraph S1["Stage 1: builder"]
    A["scikit-learn, pandas, train_model.py"] --> M["model.pkl"]
  end
  subgraph S2["Stage 2: the final image"]
    F["scikit-learn, Flask, serve.py"]
    N["model.pkl"]
  end
  M -->|"COPY --from=builder"| N
```

The image that gets the name `ml-serve:v1` is the **last** stage. The builder stage does its work, and nothing from it ships unless you copy it.

Notice that the second stage starts clean. Libraries installed in the first stage are not there. That is the point, and also the reason you must install the serving libraries again.

### A saved model depends on its library

`joblib.dump` saves a Python object to a file with a method called **pickling**. The file does not contain the code of scikit-learn. It contains the internal values of the object, and it expects to be opened by a scikit-learn that arranges those values in the same way.

If training uses one version and serving uses another, one of three things happens: it works, it warns you, or it breaks. I tried it. I trained the model with scikit-learn 1.6.1 and loaded it with 1.10.0:

```text
InconsistentVersionWarning: Trying to unpickle estimator DecisionTreeClassifier from version 1.6.1 when using version 1.10.0. This might lead to breaking code or invalid results.
...
TypeError: __cinit__() takes exactly 4 positional arguments (3 given)
```

The two stages install their libraries separately. If each says only `scikit-learn`, with no version, they can drift apart: one install step may come from an old cache while the other runs today. So both stages must read their versions from **one shared file**.

### Ports

A **port** is a numbered door on a machine. A program *listens* on a port, and others send requests to it. Our service listens on port 8080.

A container has its own network, so its port 8080 is not your laptop's port 8080. To connect them, you **publish** the port:

```text
-p 8090:8080
   |    |
   |    the port inside the container (chosen by the program)
   the port on your machine (your choice)
```

Two programs cannot use the same port on the same address at once. This rule caused my error below.

## Step by step

### 1. Look at the files

```bash
cd 06-docker/day-51-multi-stage-build/solution
ls
```

```text
Dockerfile  requirements-model.txt  serve.py  train_model.py
```

- [`train_model.py`](solution/train_model.py) trains on ten made-up payments and writes `model.pkl`.
- [`serve.py`](solution/serve.py) loads that file. It answers on `/health` and `/predict`.
- [`requirements-model.txt`](solution/requirements-model.txt) fixes the versions of the libraries that touch the model:

```text
joblib==1.5.2
numpy==2.3.3
scikit-learn==1.7.2
```

Both Python files are small stand-ins for the lab's own scripts.

### 2. Stage one: train

```dockerfile
FROM python:3.11-slim AS builder
WORKDIR /app
COPY requirements-model.txt .
RUN pip install --no-cache-dir -r requirements-model.txt pandas
COPY train_model.py .
RUN python3 train_model.py
```

`AS builder` gives the stage a name, so that we can refer to it later. The last line is a `RUN`, so the training happens **during the build**. When it ends, `/app/model.pkl` exists in this stage.

pandas is needed only here, so it is added on the command line and not in the shared file.

### 3. Stage two: serve

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements-model.txt .
RUN pip install --no-cache-dir -r requirements-model.txt flask
COPY --from=builder /app/model.pkl .
COPY serve.py .
EXPOSE 8080
CMD ["python3", "serve.py"]
```

- The second `FROM` starts again from a clean image.
- The same `requirements-model.txt` guarantees the same versions as in stage one.
- `COPY --from=builder` takes the file from the other stage, not from your laptop.
- `EXPOSE 8080` is a note that says which port the program uses. It opens nothing; `-p` does that. [Day 55](../day-55-healthcheck/) explains it.

In `serve.py`, the server listens on `0.0.0.0`, which means "every network address of this machine". With `127.0.0.1` it would accept requests only from inside its own container, and publishing the port would not help.

The complete file is [`solution/Dockerfile`](solution/Dockerfile).

### 4. Build it

```bash
docker build -t ml-serve:v1 .
```

In my lab, the output had these lines. I shortened them:

```text
[builder 3/5] RUN pip install --no-cache-dir scikit-learn pandas numpy joblib         11.0s
[stage-1 3/5] RUN pip install --no-cache-dir flask joblib numpy scikit-learn          10.3s
[builder 5/5] RUN python3 train_model.py                                               1.4s
[stage-1 4/5] COPY --from=builder /app/model.pkl .                                     0.1s
```

`builder` and `stage-1` are the two stages. You can also see the weakness of my lab version: two separate install lines with no versions.

### 5. Check what is inside

```bash
docker run --rm ml-serve:v1 ls
```

```text
model.pkl
requirements-model.txt
serve.py
```

There is no `train_model.py`. Now look for pandas:

```bash
docker run --rm ml-serve:v1 python3 -c "import pandas"
```

This **should fail** with `ModuleNotFoundError`. It proves that the training tools stayed behind.

### 6. Compare the size

```bash
docker images ml-serve:v1
```

| Image | Size on my build |
|---|---|
| Final image | 577 MB |
| The same image with pandas added | 693 MB |

That is 116 MB less, or about 17%. It is honest to say that the image is still large. scikit-learn and the libraries it needs take most of the space, and the service does need them. Your numbers may vary.

### 7. Use it

```bash
docker run -d --rm --name ml-serve -p 8090:8080 ml-serve:v1
curl http://localhost:8090/health
```

```text
{"status":"ok"}
```

`-d` means *detached*: the container runs in the background and you get your terminal back. `--name` gives it a name that you can type later. If `curl` fails at first, wait a second and try again, because the service needs a moment to load the model.

Now ask for a prediction for a large payment at 11 pm:

```bash
curl -X POST http://localhost:8090/predict \
  -H "Content-Type: application/json" \
  -d '{"amount": 3200, "hour": 23}'
```

`-X POST` sends data instead of asking for a page, `-H` says that the data is JSON, and `-d` is the data. The answer should be `{"is_fraud":1}`.

Stop it when you finish:

```bash
docker stop ml-serve
```

The [tests](../../tests/test_docker.py) check the list of files, the failed pandas import and this prediction.

## What went wrong for me

My image was right, `curl` answered, and the lab still marked it as failed:

```text
Bind for 0.0.0.0:8090 failed: port is already allocated
```

The Dockerfile was not the problem. I had started a container with `-d` to test my work, and it was still running in the background, holding port 8090. The lab then tried to start its own container on the same port.

```bash
docker ps
docker stop <container-id>
```

`docker ps` lists running containers and the ports they hold. Run it first whenever you see this message. It is easy to forget something that runs in the background and prints nothing.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| `COPY model.pkl .` without `--from=builder` | Docker looks on your laptop and does not find the file | Add `--from=builder` |
| Forgetting to install libraries in stage two | `ModuleNotFoundError` when the container starts | Each stage starts clean, so install again |
| No fixed versions | The model may fail to load after a later build | Share one requirements file |
| Swapping the numbers in `-p` | The connection is refused or reset | Your machine first, container second |
| Leaving a test container running | `port is already allocated` | `docker ps`, then `docker stop` |

## In real projects

- **Do not train real models inside `docker build`.** It suits a demo. A real training run needs data, may take hours, and should be reviewed before release. Train separately, then copy in an approved version from a registry such as MLflow.
- **Replace Flask's built-in server.** It is made for development. Use Gunicorn, as on [Day 66](../../07-serving/day-66-production-stack/).
- **Only load models you trust.** Opening a pickle file can run code that is hidden in it.
- **Look at the biggest layers first.** `docker history ml-serve:v1` shows where the space goes, so you do not waste time on small savings.

## Check your understanding

<details>
<summary>1. The builder stage contains pandas. Why is it not in the final image?</summary>

The final image is made only from the last stage. That stage started from a clean base image and copied in one file, `model.pkl`.
</details>

<details>
<summary>2. You upgrade scikit-learn only in the serving stage. The build succeeds. What could go wrong?</summary>

The model was saved by another version. Loading it may give a warning, an error, or different results. The build does not notice, because it never loads the model in the second stage.
</details>

<details>
<summary>3. You want the same service on port 9000 of your laptop. What do you change?</summary>

Only the left number: `-p 9000:8080`. The program inside still listens on 8080, so the image does not change.
</details>

## Exercises

1. Build only the first stage with `docker build --target builder -t ml-builder .`, then compare its files and size with the final image.
2. Add a `RUN` line to stage two that loads `model.pkl`. The build will now stop if the model cannot be opened. Test it by giving stage two a different scikit-learn version, and note whether you get a warning, an error or neither.
3. Start two containers from `ml-serve:v1` at the same time, on two different ports of your laptop.

## Summary

A multi-stage build trains in one stage and ships another, so the final image holds only what the service needs. Both stages must use the same library versions, because a saved model depends on the library that made it. When a port is already allocated, look for a forgotten container before you blame your code.

**Next:** [Day 52](../day-52-compose-dev-stack/) runs three programs together.
