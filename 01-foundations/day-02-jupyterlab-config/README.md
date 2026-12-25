# Day 2: Fix a Broken JupyterLab Server Configuration

**Symptom:** the lab's Jupyter button cannot reach the server.
**Root cause:** wrong address, port or notebook folder in the config.
**Tools:** JupyterLab

## Problem

The server had to listen on port 8888, accept connections from outside the machine, and use `/root/notebooks/` as its root folder. The supplied config did not do that. My notes do not record the original wrong values.

## Root cause

By default Jupyter listens on `127.0.0.1`, which only accepts connections from the same machine. A proxy in front of it needs `0.0.0.0`, meaning every network interface.

## Fix

```python
c.ServerApp.ip = "0.0.0.0"
c.ServerApp.port = 8888
c.ServerApp.root_dir = "/root/notebooks/"
```

```bash
mkdir -p /root/notebooks/
source /root/code/ml-env/bin/activate
jupyter lab --config=/root/code/jupyter_lab_config.py --allow-root --no-browser &
```

Full file: [`solution/jupyter_lab_config.py`](solution/jupyter_lab_config.py)

## Verify

I re-ran this config outside the lab. A request to the machine's network address on port 8888 redirected to the Jupyter login page, so the server was reachable and still asked for a token.

## Lesson

"Running" and "reachable" are different. Check which address a server listens on, not just whether the process exists.

## Production notes

*Added afterwards; not part of the lab.*

- **A busy port fails quietly.** With 8888 taken, Jupyter started on 8889 instead. Set `c.ServerApp.port_retries = 0` to make it stop with an error.
- Keep token login on when using `0.0.0.0`. Anyone who gets in can run code on the machine.
- `root_dir` limits the file browser, not the user. Notebooks and terminals can still read other folders.
- Avoid `--allow-root` outside a disposable lab. Run as a normal user.
