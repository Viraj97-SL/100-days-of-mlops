# Day 2: Fix a Broken JupyterLab Server Configuration

**Time:** 30 minutes · **Tools:** JupyterLab

## What you will learn

- What a server, a port and an IP address are
- Why a program can be running and still be unreachable
- How to configure JupyterLab safely

## The problem

A teammate set up JupyterLab, the web page where data scientists write notebooks, on a shared machine. They say it works. When you open the link, you get nothing.

The server must meet three requirements:

1. Listen on port **8888**
2. Accept connections from **other computers**
3. Open in a **folder that exists**

Your job is to find out which settings are wrong, and why each one matters.

## Theory

### JupyterLab is a web server

When you run `jupyter lab`, a program starts and waits. Your browser sends it requests, and it sends back pages. This is the same way any website works, only smaller.

To reach it, a browser needs two things: an **address** and a **port**.

### Address and port

Picture a large office building:

- The **IP address** is the street address. It gets you to the right computer.
- The **port** is the office number. It gets you to the right program inside that computer.

One computer can run many servers, each with its own port number. If JupyterLab is in office 9999 and you knock on 8888, nobody answers.

### Which door does it listen at?

This is the part most people miss. A computer has more than one network address:

| Address | Meaning | Who can connect |
|---|---|---|
| `127.0.0.1` (`localhost`) | "This computer only" | Programs on the same machine |
| Its network address, such as `192.168.1.20` | The computer as others see it | Other machines |
| `0.0.0.0` | "Every address I have" | Both |

A server on `127.0.0.1` is like a shop whose only door opens into the owner's living room. The shop is open, but no customer can get in.

```mermaid
flowchart LR
  Y["Your laptop"] -->|"refused"| L["Server on 127.0.0.1"]
  Y -->|"works"| A["Server on 0.0.0.0"]
```

JupyterLab uses `127.0.0.1` by default. This is a safety feature: nobody else can reach it until you decide they should.

### Why not always use 0.0.0.0?

Because a notebook can run **any code** on that computer. Anyone who can open it can read files, delete them, or use the machine for their own purposes. So when you open the door, keep the lock on it: the token that Jupyter asks for.

## Step by step

### 1. Get the broken version

```bash
cp -r start ~/jupyter-practice
cd ~/jupyter-practice
python3 -m venv env && source env/bin/activate
pip install jupyterlab
```

Look at the config file:

```python
c.ServerApp.ip = "127.0.0.1"
c.ServerApp.port = 9999
c.ServerApp.root_dir = "/data/does-not-exist"
```

`c` is the configuration object that Jupyter hands to this file. Each line changes one setting.

### 2. Run it and read the error

```bash
jupyter lab --config=jupyter_lab_config.py --no-browser
```

```text
Bad config encountered during initialization: No such directory: ''/data/does-not-exist''
```

Jupyter refuses to start, because its home folder does not exist. This is the kindest of the three mistakes: it tells you what is wrong.

### 3. Fix the folder

```bash
mkdir notebooks
```

```python
import os

c.ServerApp.root_dir = os.path.abspath("notebooks")
```

`os.path.abspath` turns the short name into a full path. Start the server again, and this time it runs.

### 4. Find the quiet mistakes

Open `http://localhost:8888` in a browser. Nothing. The server is running, but on port 9999. There is no error message, because from Jupyter's point of view nothing is wrong.

The address has the same problem. On your own laptop `127.0.0.1` seems fine. You would only notice when someone else tried to connect.

### 5. Fix both

```python
c.ServerApp.ip = "0.0.0.0"
c.ServerApp.port = 8888
c.ServerApp.port_retries = 0
```

The last line is an extra I recommend. The next section explains why.

### 6. Check it from outside

Find your computer's network address, then use it instead of `localhost`:

```bash
hostname -I
curl -I http://YOUR-ADDRESS:8888/lab
```

You should get `302`, which redirects you to the login page. That proves two things: the server can be reached from the network, and it still asks for a token.

The complete file is [`solution/jupyter_lab_config.py`](solution/jupyter_lab_config.py).

## A trap I found while testing

I ran this with port 8888 already in use. Jupyter did not complain. It **quietly moved to 8889** and carried on. If something else expects 8888, it finds the wrong program or nothing at all.

`port_retries = 0` turns that into a clear error:

```text
ERROR: the Jupyter server could not be started because port 8888 is not available.
```

A loud failure is better than a quiet surprise. You will see this idea many times in this course.

## Common mistakes

| Mistake | Result |
|---|---|
| Testing only with `localhost` | You never notice that others cannot connect |
| Setting an empty token to "make it easier" | Anyone on the network can run code on your machine |
| Thinking `root_dir` is a security limit | It limits the file browser only. Notebook code can still read other folders |

## In real projects

- Do not open JupyterLab directly to the internet. Put it behind a login system, or use an SSH tunnel: `ssh -L 8888:localhost:8888 user@server`.
- For a whole team, use JupyterHub, which gives each person their own server and login.
- The lab ran Jupyter as the administrator (`--allow-root`). Avoid that outside a throwaway machine.

## Check your understanding

<details>
<summary>1. A server works with <code>curl localhost:5000</code> on the machine itself, but not from your laptop. What do you check first?</summary>

The address it listens on. If it is `127.0.0.1`, only the machine itself can connect. After that, check the firewall.
</details>

<details>
<summary>2. Can two servers use port 8888 on the same computer?</summary>

Not on the same address. The second one fails to start or, like Jupyter by default, picks another port.
</details>

## Exercises

1. Start the server twice, with and without `port_retries = 0`. Compare what happens.
2. Set up the SSH tunnel described above. Why does the server no longer need `0.0.0.0`?

## Summary

"Running" and "reachable" are different things. A server needs the right port **and** the right address. Open it to the network only when you need to, and keep the token on.

**Next:** [Day 3](../day-03-uv-lockfile/) makes sure everyone installs the same libraries.
