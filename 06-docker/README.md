# Module 6: Docker for Machine Learning (Days 50-56)

A model is only useful when it runs somewhere other than your laptop. Docker packs a program together with everything it needs, so that it runs the same way on another machine. This module starts from zero and ends with a small release pipeline.

## Who this is for

You can use a terminal and read a short Python script. You do not need to have used Docker before. If you have never made a virtual environment, read [Day 1](../01-foundations/day-01-virtual-environments/) first, because we compare the two.

## The story

The fraud-detection model from the earlier modules now has to leave the data scientist's laptop. It must train in the same way for every engineer, run as a small web service, and reach servers that have never seen your code. In seven days you will pack it, shrink it, publish it, watch its health and label it so that you always know which code is running.

## What you need

- **Docker.** Install [Docker Desktop](https://docs.docker.com/desktop/) on Windows or macOS, or [Docker Engine](https://docs.docker.com/engine/install/) on Linux. Both include Docker Compose if you follow their instructions
- Git, `curl` and Python 3.10 or later
- An internet connection, and several GB of free disk space
- On Windows, a [WSL](https://learn.microsoft.com/windows/wsl/install) terminal, because the lessons use Linux commands

Check that Docker works:

```bash
docker run --rm hello-world
```

This downloads a tiny image and prints a greeting. If you see `Cannot connect to the Docker daemon`, Docker is installed but not running. Start Docker Desktop, or the `docker` service on Linux.

## The lessons

| Day | Question it answers |
|---|---|
| [50](day-50-training-image/) | How do I give every engineer the same training setup? |
| [51](day-51-multi-stage-build/) | How do I keep training tools out of the image I ship? |
| [52](day-52-compose-dev-stack/) | How do I run several programs together, and why does the wrong one answer? |
| [53](day-53-pytorch-cpu-image/) | Why is my PyTorch image so big, and why does it want a GPU? |
| [54](day-54-push-to-registry/) | How does an image get from my machine to a server? |
| [55](day-55-healthcheck/) | How does Docker know that my app works, and not only that it started? |
| [56](day-56-git-sha-tagging/) | Which version of the code is inside this image? |

Read Day 50 first. It explains images, containers, layers and Dockerfiles, and every later day builds on it.

## Words you will meet

| Word | Meaning in one line |
|---|---|
| **Image** | A read-only package: a program and all the files it needs |
| **Container** | A running (or stopped) copy of an image |
| **Dockerfile** | A text file with the steps that build an image |
| **Layer** | The file changes made by one build step |
| **Registry** | A server that stores images, so that other machines can download them |
| **Tag** | A readable label for an image, such as `v1` |
| **Volume** | Storage that lives longer than a container |
| **Host** | The machine that runs Docker, for example your laptop |

## About the solutions

The small Python files in `solution/` are stand-ins that I wrote; the lab's own scripts are not included. GitHub builds and runs the solutions for Days 50, 51, 53, 54, 55 and 56 in the [tests](../tests/test_docker.py). For Day 52, the test only checks that the Compose file is valid.

## Cleaning up

Images take space. These commands show what you are using, and remove what no container needs:

```bash
docker system df
docker image prune
```

`docker image prune` removes only images that have lost their name, for example old builds of the same tag. It asks before it deletes.
