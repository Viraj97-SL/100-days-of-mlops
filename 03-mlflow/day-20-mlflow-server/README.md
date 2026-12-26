# Day 20: Start the MLflow Tracking Server

**Time:** 35 minutes · **Tools:** MLflow, SQLite

## What you will learn

- What an experiment tracker is, and the problem it solves
- The difference between the backend store and the artifact store
- How a client finds a server, and how to read a database address such as `sqlite:////root/...`
- What allowed hosts and CORS protect you from
- How to start, check and stop an MLflow server

## The problem

Three data scientists are working on the same fraud model. Each one trains it many times a day with different settings. Their results are in a spreadsheet, a notebook and a chat message. On Friday the manager asks: "Which settings gave us the best score, and where is that model file?" Nobody can answer.

The team wants one place where every training script sends its results. Your job is to start that place: an MLflow **tracking server**.

You are done when:

1. The server answers on port **5000**
2. Its records are in a database file that you chose
3. Large files go into a folder that you chose
4. It keeps running after you close the terminal

## Theory

### What an experiment tracker is for

Training a model is a loop: change something, train, look at the score, repeat. Each time round, you learn something. If you do not write it down, you lose it.

An **experiment tracker** is a lab notebook that programs write in. For each training it keeps what went in (settings), what came out (scores and the model file), when it ran and who ran it. **MLflow** is a popular free one.

### Client and server

A **server** is a program that waits for requests and answers them. A **client** is a program that sends requests. Your training script is a client. So is your web browser when you look at the results.

```mermaid
flowchart LR
  T["Training script"] --> S["MLflow server, port 5000"]
  B["Browser"] --> S
  S --> D[("Backend store: records")]
  T --> A["Artifact store: files"]
```

The same server program provides two things: a web page for people (called the **UI**, user interface) and an **API**, a set of addresses that programs can call.

### Two kinds of data, two stores

MLflow keeps two very different things:

| | Backend store | Artifact store |
|---|---|---|
| Holds | Small records: settings, scores, names, dates | Large files: models, plots |
| Kind of storage | A database | A folder, or cloud storage |
| Good at | Searching and sorting | Holding big files cheaply |
| Flag | `--backend-store-uri` | `--default-artifact-root` |

A library works the same way. The catalogue is small and easy to search. The books are large and stand on shelves. The catalogue tells you which shelf to visit.

An **artifact** is MLflow's word for any file that a training run produces.

Look at the diagram again: the training script has its own arrow to the artifact store. With `--default-artifact-root` set to a folder, the **client** writes the files there itself. On one computer you will not notice. With two computers it becomes a real problem, and [Day 29](../day-29-remote-artifact-store/) is about solving it.

### Database addresses

**SQLite** is a complete database in one file. There is nothing to install and no password, so it is ideal for learning.

MLflow needs the address of the database, written as a **URI**: a line of text that says what kind of thing to open and where it is.

| URI | Meaning |
|---|---|
| `sqlite:///mlflow.db` | Three slashes: a path that starts in the **current** folder |
| `sqlite:////home/me/mlflow.db` | Four slashes: a **full** path |

The rule is easier than it looks. The prefix is always `sqlite:///`. A full path such as `/home/me/mlflow.db` begins with its own slash, and that makes four.

With three slashes, the database lands wherever you happened to start the server. Start it from another folder tomorrow and you get a new, empty database. It looks as if your data has disappeared.

### Allowed hosts and CORS

These two flags confuse many people, so take them one at a time.

**Allowed hosts.** Every web request carries a line naming the computer it wants, called the `Host` header. MLflow checks that name against a list. This blocks an attack called **DNS rebinding**, where a hostile website makes its own name point at your computer.

**CORS** (cross-origin resource sharing). An **origin** is the first part of a web address, for example `https://example.com`. When a page from one origin asks your browser to contact another one, the server decides whether to allow it. Without that check, a web page in one tab could read or change your experiments through your own browser.

By default, MLflow accepts only your own machine and private network addresses as hosts, and only your own machine as an origin. `'*'` means "accept anyone". The lab needed it, because its web page reached the server through a proxy with a changing name. Your laptop does not.

## Step by step

Do the [one-time setup](../README.md#set-up-once) first. You should be in `~/mlflow-lab` with the environment active.

### 1. Create the folders

```bash
mkdir -p mlflow-backend mlflow-artifacts
```

`-p` means "do not complain if it already exists".

### 2. Start the server in the foreground

Start it where you can see it. This makes errors easy to read.

```bash
mlflow server \
  --host 127.0.0.1 \
  --port 5000 \
  --backend-store-uri "sqlite:///$PWD/mlflow-backend/mlflow.db" \
  --default-artifact-root "$PWD/mlflow-artifacts/"
```

- `\` at the end of a line means the command continues on the next line.
- `--host 127.0.0.1` accepts connections from this computer only ([Day 2](../../01-foundations/day-02-jupyterlab-config/) explains addresses and ports).
- `$PWD` is your current folder as a full path. It starts with `/`, so you get the four slashes.

Wait for `Application startup complete`. In my tests this took between 12 and 25 seconds. Then press `Ctrl+C` to stop it.

If the port is taken, choose another, such as 5050, and use it everywhere. On a Mac, port 5000 is often used by AirPlay.

### 3. Start it in the background

A foreground server stops when you close the terminal. Use this instead:

```bash
nohup mlflow server \
  --host 127.0.0.1 \
  --port 5000 \
  --backend-store-uri "sqlite:///$PWD/mlflow-backend/mlflow.db" \
  --default-artifact-root "$PWD/mlflow-artifacts/" \
  > mlflow.log 2>&1 &
echo $! > mlflow.pid
```

- `nohup` ("no hang-up") tells the program to ignore the signal it gets when the terminal closes.
- `> mlflow.log` sends normal output to a file, and `2>&1` sends errors to the same file.
- The final `&` runs it in the background, so you get your prompt back.
- `$!` is the process number of that background program. Saving it makes the server easy to stop later.

### 4. Check that it works

```bash
curl http://localhost:5000/health
ls mlflow-backend
```

```text
OK
mlflow.db
```

`curl` sends a web request from the terminal. If it cannot connect, wait a little and try again. If it still fails, read `mlflow.log`.

Now open `http://localhost:5000` in a browser. You will see one empty experiment called `Default`.

### 5. Point your scripts at it

```bash
export MLFLOW_TRACKING_URI=http://localhost:5000
mlflow experiments search
```

`export` sets a variable that every program started from this terminal can read. The command lists the `Default` experiment, which proves that a client can talk to the server.

### 6. Stop and restart

```bash
kill "$(cat mlflow.pid)"
```

Your records survive, because they are in the database file. Run the command from step 3 to start again. Leave the server running for the next lessons.

### The shared version

[`solution/start-mlflow.sh`](solution/start-mlflow.sh) is what the lab asked for: a server that other computers can reach. It is the same command with three differences:

| Flag | Meaning |
|---|---|
| `--host 0.0.0.0` | Listen on every network address of this machine |
| `--cors-allowed-origins '*'` | Accept requests from any website |
| `--allowed-hosts '*'` | Accept any host name |

The line `set -euo pipefail` at the top makes the script stop at the first error instead of carrying on. You can choose the folder and port:

```bash
MLFLOW_BASE="$HOME/mlflow-lab" MLFLOW_PORT=5050 bash "$REPO/03-mlflow/day-20-mlflow-server/solution/start-mlflow.sh"
```

I re-ran this script outside the lab. The server answered and created its database. MLflow also printed a warning worth reading:

```text
WARNING: Accepting ALL hosts. This may leave the server vulnerable to DNS rebinding attacks.
```

Stop it again when you have finished looking. Do not run it on public Wi-Fi.

## Break it on purpose

With the local server from step 3 running, pretend to be a website with another name:

```bash
curl -H "Host: evil.example" "http://localhost:5000/api/2.0/mlflow/experiments/search?max_results=1"
```

```text
Invalid Host header - possible DNS rebinding attack detected
```

`-H` adds a header to the request. This is the protection that `'*'` switches off.

## Common mistakes

| Mistake | Result | Fix |
|---|---|---|
| Three slashes when you meant four | A second, empty database in another folder | Use a full path |
| Forgetting `MLFLOW_TRACKING_URI` | Runs are saved somewhere else and the server looks empty | Set it in every new terminal |
| Checking the server too early | `curl` cannot connect | Wait, then read the log |
| Running `nohup` without a log file | You cannot see why it failed | Always redirect the output |

The lab warned that MLflow stops if the database folder is missing. When I tried this with version 3.19, it created the folder for me. I still create it first: it works with every version, and a typing mistake in the path is easier to notice.

## In real projects

- **There is no login here.** With `--host 0.0.0.0` and `'*'`, anyone who can reach the port can read, change and delete everything. List your real host names, and put a login system in front.
- **Use PostgreSQL for a team.** SQLite allows one writer at a time. [Day 29](../day-29-remote-artifact-store/) shows the change.
- **Run it under a supervisor** such as systemd, Docker or Kubernetes. `nohup` does not restart the server after a crash or a reboot.
- **Back up both stores.** Records without files, or files without records, are of little use.

## Check your understanding

<details>
<summary>1. You log a score of 0.89 and a 50 MB model file. Which store does each go to?</summary>

The score goes to the backend store, because it is a small record you will want to search. The model goes to the artifact store, because it is a large file.
</details>

<details>
<summary>2. You restart the server from another folder and all experiments are gone. What probably happened?</summary>

The database address had three slashes, so it was relative to the current folder. The server made a new empty database there. The old one still exists in the first folder.
</details>

<details>
<summary>3. Does <code>--host 0.0.0.0</code> decide who is allowed to use the server?</summary>

No. It decides on which network addresses the server listens. It is not a login. Anyone who can reach that address can connect.
</details>

## Exercises

1. Start the server from two different folders with `sqlite:///mlflow.db`. Find both database files.
2. Close the terminal after step 3, open a new one, and show that the server still answers.
3. Send a request with the header `Origin: https://evil.example` and method `POST` to the address in "Break it on purpose". Which protection answers this time?

## Summary

An MLflow server is a shared lab notebook. Small records go to the backend store, which is a database. Large files go to the artifact store. A background server with a log file, a full database path and the default security settings is a good place to learn.

**Next:** [Day 21](../day-21-log-experiment/) records the first training run.
