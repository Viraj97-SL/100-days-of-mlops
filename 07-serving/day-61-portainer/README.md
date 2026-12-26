# Day 61: Deploy a Model-Serving Container via Portainer

**Time:** 45 minutes · **Tools:** Portainer, Docker

## What you will learn

- What a container management page such as Portainer does, and how
- What each field of a "deploy a container" form means
- The difference between a bind mount and a volume
- Why access to `docker.sock` is access to the whole machine

## The problem

The operations team looks after dozens of containers. Not everyone on it wants to type `docker run` commands, so they use **Portainer**: a web page that shows every container, its logs and its state, with buttons to start and stop them.

The image `fraud-detector:v1` is built and waiting on the server. It contains a small FastAPI program. Your job is to start it from the web page, so that:

1. the container is called `fraud-api`
2. it answers on port **8085** of the server
3. it uses the code and the model from the folder `/root/code/serving` on the server, so the team can change them without building a new image

It sounds like filling in a form, and it is. But two fields are set in a way that makes the deployment fail, and one choice in the list above has a consequence that is easy to miss.

## Theory

### A short reminder about containers

An **image** is a packed box: a program with everything it needs. A **container** is a running copy of that box. [Module 6](../../06-docker/) covers both. The program that builds and runs them is the **Docker daemon**, a background process.

### What Portainer is

Portainer does not run containers. Docker does. Portainer is a **remote control**: you press a button, and it sends an instruction to the Docker daemon, the same instruction that the `docker` command would send.

```mermaid
flowchart LR
  B["Your browser"] --> P["Portainer (itself a container)"]
  P -->|"docker.sock"| D["Docker daemon"]
  T["docker command"] -->|"docker.sock"| D
  D --> C["fraud-api container"]
```

So nothing that you do in the form is special to Portainer. Each field matches an option of `docker run`:

| Field in the form | `docker run` option | Our value |
|---|---|---|
| Name | `--name` | `fraud-api` |
| Image | the last word | `fraud-detector:v1` |
| Port mapping | `-p` | `8085:8085` |
| Volumes, type **Bind** | `-v` | `/root/code/serving:/app` |
| Restart policy | `--restart` | `unless-stopped` |

### docker.sock, and why it is dangerous

`/var/run/docker.sock` is a **socket**: a file that programs use to talk to each other. Whoever can write to this file can give orders to the Docker daemon.

The daemon normally runs as **root**, the administrator. So its orders are powerful. Someone with access to the socket can start a container that mounts the server's whole disk, and read or change any file in it. Access to `docker.sock` is therefore equal to being the administrator of the machine.

Portainer needs the socket to work. That makes the Portainer login page the front door to your server. A weak password there is as bad as a weak root password.

### Image names

`fraud-detector:v1` is short for a longer name. Docker reads an image name as:

```text
registry / repository : tag
```

If you leave out the registry, Docker first uses a local image with that name, and asks the public registry **Docker Hub** (`docker.io`) only if there is none.

Our image exists on this one server and nowhere else. If the form asks Docker Hub for it, the answer can only be "not found".

### Bind mount or volume

A container's own disk disappears when the container is removed. To keep files, or to bring files in, you connect storage from outside. There are two kinds:

| Type | Where the files are | Good for |
|---|---|---|
| **Bind mount** | A folder **you** choose on the machine | Bringing in code or settings that you edit |
| **Volume** | Storage that Docker creates and manages | Data that the container produces, such as a database |

A bind mount is a window into a folder of the host. Both sides look at the same files.

It has one surprising effect. If the image already has files at that path, the mount **covers** them, like a poster hung over a painting. The image has an `/app` folder of its own. As soon as you mount something on `/app`, the container sees only your folder.

## Step by step

You need Docker for this lesson. Without it, you can still follow the reasoning.

I did not run this lab again on my own machine. The steps below are based on my notes from the lab and on Docker's standard commands. The [tests](../../tests/test_docker.py) check only that the Compose file is valid.

### 1. Build a small image

Create a folder with the Day 58 program and a model. Run this from the root of the repository, with the environment from [Set up once](../README.md#set-up-once) active:

```bash
mkdir -p ~/portainer-practice && cd ~/portainer-practice
cp ~/serving-practice/models/model.pkl .
cp "$OLDPWD/07-serving/day-58-fastapi/solution/app.py" .
pip freeze | grep -iE '^(fastapi|uvicorn|joblib|scikit-learn|numpy)==' > requirements.txt
```

`$OLDPWD` is the folder you were in before the last `cd`. The `pip freeze` line writes down the exact versions you have. This matters: a model saved with one version of scikit-learn may not load correctly in another.

Save this as `Dockerfile`. Change `3.12` to the version that `python --version` shows you:

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py model.pkl ./
EXPOSE 8085
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8085"]
```

```bash
docker build -t fraud-detector:v1 .
```

### 2. Start Portainer

```bash
docker volume create portainer_data
docker run -d --name portainer -p 127.0.0.1:9443:9443 \
  -v /var/run/docker.sock:/var/run/docker.sock \
  -v portainer_data:/data portainer/portainer-ce:lts
```

- The first `-v` hands Portainer the socket. Now you know what that means.
- The second `-v` is a volume, so your Portainer account survives a restart.
- `127.0.0.1:9443` opens the page only to your own computer, not to the network.

Open `https://localhost:9443`. The browser warns you, because Portainer made its own certificate. On your own machine you can accept that. Create the administrator account with a strong password, and do it soon: Portainer closes the setup page after a few minutes.

### 3. Fill in the form

Choose the local environment, then **Containers**, then **Add container**.

1. **Name:** `fraud-api`
2. **Image:** `fraud-detector:v1`. The form puts `docker.io/` in front of the name. Remove it, or switch to the mode that lets you type the full name. Portainer's screens change between versions.
3. **Port mapping:** host `8085`, container `8085`. The first is the door on the server, the second the door on the container.
4. **Advanced settings, Volumes:** container path `/app`. Switch the type from **Volume** to **Bind**, and only then enter the host path. In my lab it was `/root/code/serving`. For you, it is the full path of `~/portainer-practice`; run `pwd` there to see it.
5. **Restart policy:** *Unless stopped*. Docker then restarts the container after a crash or a reboot, but not after you stop it yourself.

Press **Deploy the container**.

### 4. Check it from the terminal

A green label in a web page is not proof. Ask Docker what it really did:

```bash
docker inspect fraud-api --format '{{range .Mounts}}{{.Source}} -> {{.Destination}}{{end}}'
curl http://localhost:8085/health
```

`docker inspect` prints everything about a container, and `--format` picks out one part. You want to see your folder, then `-> /app`. The second command should return `{"status":"ok"}`.

### 5. Write it down as code

[`solution/docker-compose.yml`](solution/docker-compose.yml) describes the same container:

```yaml
services:
  fraud-api:
    image: fraud-detector:v1
    container_name: fraud-api
    ports:
      - "8085:8085"
    volumes:
      - /root/code/serving:/app
    restart: unless-stopped
```

Replace the folder with yours, remove the first container, and run `docker compose up -d`. You get the same result, but now it is a file. You can review it, keep it in Git, and repeat it on another server.

## What went wrong for me

Two fields stopped me, and neither had anything to do with the model.

- **The image name.** The form had `docker.io/` in front. The image existed only on that machine, so it could not come from Docker Hub. I removed the prefix.
- **The volume type.** The form starts on **Volume**, which offers a list of volumes and no place to type a folder path. I had to switch to **Bind** first.

Both make sense once you know what the words mean. That is why the theory comes first in this lesson.

## Common mistakes

| Mistake | Result |
|---|---|
| Leaving `docker.io/` in front of a local image | Docker looks for it on the internet and does not find it |
| Typing a host path that does not exist | The container starts with an empty `/app`, or refuses to start |
| Swapping host and container port | The page says "running", and nobody can connect |
| Opening Portainer to the internet | Its login page becomes the front door to your server |

## In real projects

- **A bind mount makes the tag meaningless.** The container runs whatever is in the folder, so `fraud-detector:v1` no longer tells you which code or which model is live. Someone can edit the folder, and the label stays the same. In production, put the code in the image and give each build its own tag, as on [Day 56](../../06-docker/day-56-git-sha-tagging/).
- **A form leaves no history.** In three months, nobody knows who set what, or why. Keep the settings in Git, and use the page for looking around: logs, state, memory.
- **Protect Portainer** with a strong login, and keep it on a private network.

## Check your understanding

<details>
<summary>1. You give a colleague a Portainer administrator account "only to restart containers". What have you really given them?</summary>

Control of the whole server. They can start a container that mounts any folder of the machine. Portainer has roles with fewer rights; use those, or give access to logs only.
</details>

<details>
<summary>2. The image contains a fixed <code>app.py</code>, but the container still runs the old code. The folder is bind-mounted. Why?</summary>

The mount covers the files in the image. The container sees the `app.py` in the folder on the host, and that one is still old.
</details>

<details>
<summary>3. Would a database use a bind mount or a volume?</summary>

Usually a volume. The database creates the files, and you never edit them by hand.
</details>

## Exercises

1. Write the `docker run` command that matches the form. Use the table in the theory section.
2. Change the message in `/health` in your folder, and restart the container. Did you need to build a new image? Now remove the mount and try again.
3. Stop the container with `docker stop`, then restart Docker. Does it come back? Repeat with `restart: always`, and compare.

## Summary

Portainer is a remote control for Docker, and each field is an option of `docker run`. It is convenient, and it is as powerful as the administrator account. Know what your bind mount covers, and keep the real settings in a file.

**Next:** [Day 62](../day-62-ab-testing/) puts two models behind one address to find out which is better.
