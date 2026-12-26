# Day 55: Fix a Broken Dockerfile HEALTHCHECK and EXPOSE

**Time:** 40 minutes · **Tools:** Docker, Flask

## What you will learn

- Why "running" and "working" are two different things
- How a health check decides, using exit codes
- What the four timing options mean
- Why the check must be written from the container's point of view
- What `EXPOSE` does, and what it does not do

## The problem

The team serves its fraud model with a small web API in a container named `ml-health-api`. You send it a request, and it answers correctly. But Docker says this:

```bash
docker inspect --format '{{.State.Health.Status}}' ml-health-api
```

```text
unhealthy
```

That is a false alarm, and false alarms are dangerous. People learn to ignore them, and then they also ignore the real one. Worse, a tool that trusts this status might take a perfectly good service out of use.

The image also does not say which port it uses. Someone who receives it has to read the source code to find out.

You are done when Docker reports `healthy`, and the image states that it uses port 8085.

## Theory

### Running is not the same as working

Docker always knows whether the main process of a container is alive. That says little. A web service can be alive and useless: stuck in an endless wait, still loading a model, or listening on the wrong port.

A shop with the lights on may still have a locked door. The only way to know is to try the door.

### What a health check is

A **health check** is a small command that Docker runs **inside the container**, again and again. Docker ignores what the command means. It looks only at the **exit code**, the number that every program returns when it ends:

| Exit code | Docker's conclusion |
|---|---|
| `0` | Healthy |
| `1` | Unhealthy |
| `2` | Reserved. Do not use it |

The usual test is to request a page made for this purpose, often called `/health`. The app answers it with a short "ok".

### The three states and the four timings

```mermaid
stateDiagram-v2
  [*] --> starting
  starting --> healthy: one check succeeds
  starting --> unhealthy: 3 failures in a row
  healthy --> unhealthy: 3 failures in a row
  unhealthy --> healthy: one check succeeds
```

| Option | In our file | Meaning |
|---|---|---|
| `--interval` | 5s | Time between checks |
| `--timeout` | 3s | A check that takes longer counts as failed |
| `--start-period` | 10s | Time to start up. Failures in this time do not count |
| `--retries` | 3 | How many failures in a row make it `unhealthy` |

`--retries` stops one slow moment from causing an alarm. `--start-period` is important for machine learning, because loading a large model can take a while. If it is too short, a container that is still loading gets marked as broken.

### Think from inside the container

This is where most health checks go wrong. The command runs in the container, so it sees the container's world:

- **The port is the container's port.** With `-p 9000:8085`, you use 9000 in your browser, but the check must use 8085.
- **`localhost` is the container itself.** Here, that is exactly what we want.
- **Only programs in the image exist.** `python:3.11-slim` has no `curl`. I checked. A check that calls `curl` fails there because the command is missing, although the app is fine.

### `EXPOSE` is a label

```dockerfile
EXPOSE 8085
```

This writes one fact into the image: "the program in here uses port 8085". It is **metadata**, which means information about the image. It does not open a port, and it does not connect anything to your machine. `-p` does that.

| | `EXPOSE 8085` | `-p 8085:8085` |
|---|---|---|
| Written in | The Dockerfile | The `docker run` command |
| Decided by | The author of the image | The person who runs it |
| Lets your browser reach the app | No | Yes |

Then why write it? It documents the image for people, and tools can read it. For example, `docker run -P`, with a capital P, publishes every exposed port on a free port of your machine.

An app without `EXPOSE` still works with `-p`. An app with `EXPOSE` but without `-p` cannot be reached from your browser at `localhost`.

## Step by step

### 1. Read the app

```bash
cd 06-docker/day-55-healthcheck/solution
cat app.py
```

[`app.py`](solution/app.py) is a small stand-in for the lab's API. Two lines matter:

```python
@app.get("/health")
```

```python
app.run(host="0.0.0.0", port=8085)
```

So the correct address, seen from inside, is `http://localhost:8085/health`. My notes do not record the wrong address that the lab's file used.

### 2. Read the check

This is the important part of the [Dockerfile](solution/Dockerfile):

```dockerfile
EXPOSE 8085

HEALTHCHECK --interval=5s --timeout=3s --start-period=10s --retries=3 \
  CMD ["python3", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8085/health', timeout=2)"]

CMD ["python3", "app.py"]
```

- The backslash `\` continues the instruction on the next line.
- There are two `CMD`s, and they are not the same thing. The first belongs to `HEALTHCHECK` and is the test. The second starts the app.
- `urllib.request` is part of Python, so nothing has to be installed.
- `timeout=2` makes Python give up before Docker's limit of 3 seconds. You then get a clear error message, and not a command that was cut off.

There is no `exit 1` in it, and none is needed. If the page cannot be opened, `urlopen` raises an error, and Python ends with exit code 1.

### 3. Test the check without Docker

You do not have to build an image to test this command. In a virtual environment, install Flask and start the app:

```bash
pip install flask
python3 app.py
```

In a second terminal:

```bash
python3 -c "import urllib.request; urllib.request.urlopen('http://localhost:8085/health', timeout=2)"
echo $?
```

I tried three addresses this way (I used another port number on my machine). Only the last line of each error is shown:

| Address | Output | Exit code |
|---|---|---|
| Correct | Nothing | `0` |
| Wrong path | `HTTPError: HTTP Error 404: NOT FOUND` | `1` |
| Wrong port | `URLError: <urlopen error [Errno 111] Connection refused>` | `1` |

The two errors tell you different things. `404` means that you found the server and asked for the wrong page. `Connection refused` means that nothing is listening on that port. Stop the app with Ctrl+C.

### 4. Build and run

```bash
docker build -t ml-health:v1 .
docker run -d --name ml-health-api -p 8085:8085 ml-health:v1
docker ps
```

In the `STATUS` column, `docker ps` shows the health in brackets: first `(health: starting)`, then `(healthy)`. The first check runs after one interval, so wait a few seconds.

```bash
docker inspect --format '{{.State.Health.Status}}' ml-health-api
docker inspect --format '{{.Config.ExposedPorts}}' ml-health:v1
```

```text
healthy
map[8085/tcp:{}]
```

`docker inspect` prints everything that Docker knows about a container or an image, as JSON. `--format` picks out one value. The first command looks at the **container**, because health belongs to something that runs. The second looks at the **image**.

### 5. Learn to investigate

When a container is `unhealthy`, do not guess. Docker keeps the results of the last few checks:

```bash
docker inspect --format '{{json .State.Health}}' ml-health-api
```

The `Output` field holds the error message. You can also run the test yourself, in the same place where Docker runs it:

```bash
docker exec ml-health-api python3 -c "import urllib.request; urllib.request.urlopen('http://localhost:8085/health', timeout=2)"
```

`docker exec` runs a command in a running container.

## What went wrong for me

My lab version passed, but part of it never worked. The code I pasted in tried `curl` first and used Python as a backup:

```dockerfile
CMD curl -f http://localhost:8085/health || python3 -c "..." || exit 1
```

`||` means "if that failed, try this". A `healthy` status looks as if `curl` did the job. I checked later, and the image has no `curl`. The first half failed every time, and only the backup ever ran.

The result was right, but not for the reason the line suggests. The version in `solution/` uses Python alone, so there is only one path and you can see that it works.

## Break it on purpose

Make the app alive but unreachable. This changes the port in the running container and restarts it:

```bash
docker exec ml-health-api sed -i 's/8085/9999/' app.py
docker restart ml-health-api
docker ps
```

`sed -i 's/old/new/'` replaces text in a file. The app now listens on 9999, while the check still asks 8085. The process is running and prints no error. After the start period and three failures, the status becomes `unhealthy`. That is a true alarm.

The [tests](../../tests/test_docker.py) do this too. They wait for `healthy`, move the app, and wait for `unhealthy`. A check that can never fail is worth nothing, so test both directions.

Clean up:

```bash
docker rm -f ml-health-api
```

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Using your machine's port in the check | Connection refused | Use the container's port |
| Calling `curl` in a slim image | The command is missing, so it is always unhealthy | Use Python, or install `curl` |
| No start period for a slow app | Marked as broken while it loads | Set `--start-period` to match the loading time |
| `curl` without `-f` | An error page still counts as success | Add `-f` |
| Expecting `EXPOSE` to open a port | The browser cannot connect | Use `-p` |

## In real projects

- **Plain Docker only reports `unhealthy`. It does not restart the container.** Something else has to react, such as a monitoring system or an orchestrator like Docker Swarm.
- **Kubernetes ignores `HEALTHCHECK`.** There you define *probes* in its own files. A liveness probe asks "must I restart it?", and a readiness probe asks "may I send it traffic?".
- **Keep the check light.** If it also tests the database, one slow database can make every copy of the app look broken at the same moment.
- **Use it in Compose.** With `depends_on` and `condition: service_healthy`, one service waits until another is ready, not only started.

## Check your understanding

<details>
<summary>1. You run the container with <code>-p 9000:8085</code>. Which port belongs in the health check?</summary>

8085. The check runs inside the container, where port 9000 has no meaning.
</details>

<details>
<summary>2. The app answers in your browser, but the status is <code>unhealthy</code>. Name two likely causes.</summary>

The check uses a wrong port or path, or it uses a program that is not in the image. `docker inspect` shows the error message.
</details>

<details>
<summary>3. You delete the <code>EXPOSE</code> line. Does <code>-p 8085:8085</code> still work?</summary>

Yes. `EXPOSE` is only a note in the image. You lose the documentation, not the connection.
</details>

## Exercises

1. Change the path in the check to `/helth`, rebuild, and find the `404` in the output of `docker inspect`.
2. Add `time.sleep(40)` before `app.run(...)` to imitate a slow model. What status do you see? Correct it by changing only the `HEALTHCHECK` options.
3. Run the image with `-P` instead of `-p`, and use `docker ps` to find out which port Docker chose.

## Summary

A health check is a command that Docker runs inside the container, and its exit code decides between healthy and unhealthy. Write it with the container's port and the container's tools, and test that it can fail. `EXPOSE` documents a port, while `-p` connects it.

**Next:** [Day 56](../day-56-git-sha-tagging/) connects every image to the exact code it came from.
