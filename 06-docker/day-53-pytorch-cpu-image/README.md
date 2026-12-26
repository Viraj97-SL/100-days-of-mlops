# Day 53: Fix a Broken PyTorch Dockerfile (CPU-Wheel URL)

**Time:** 35 minutes · **Tools:** Docker, PyTorch

## What you will learn

- What a GPU and CUDA are, and why PyTorch has several builds
- What a wheel is, and how to read its file name
- Where pip looks for packages, and what `--index-url` changes
- How to write code that works with and without a GPU

## The problem

The team has a Docker image for deep learning, called `dl-trainer:v1`. The servers it runs on have **no GPU**. The Dockerfile has two faults, one behind the other:

1. `docker build` fails. The line that installs PyTorch gives pip a wrong package address.
2. Once that is repaired, the image builds, but the container stops as soon as it starts. Its default command insists on a GPU.

This is common. The person who wrote the file had a GPU, so they never saw the second fault.

You are done when `docker run --rm dl-trainer:v1` prints the PyTorch version, followed by `cuda? False`, and ends without an error.

## Theory

### CPU, GPU and CUDA

The **CPU** is the main processor of a computer. It has a few powerful cores that can do any kind of work. A **GPU** has thousands of small cores that do the same simple calculation on a lot of data at once. Training a neural network is mostly such calculations, so a GPU can be much faster.

**CUDA** is NVIDIA's software for running programs on its GPUs. PyTorch uses it when it can. To use CUDA you need three things: an NVIDIA GPU, NVIDIA's driver on the host, and a build of PyTorch that contains the CUDA code.

A GPU makes PyTorch faster. It is **not required**. The same code runs on a CPU, only more slowly. Small models are often served on CPUs, because GPUs are expensive.

### What a wheel is

When pip installs a library, it usually downloads a **wheel**: a file ending in `.whl` that is already built and ready to copy into place. The alternative is a source package, which must be compiled on your machine and needs a compiler.

Compiled code is different for every system, so a library offers many wheels. The file name says which one fits. This is a real one from PyPI, Python's public package site:

```text
torch-2.16.0-cp311-cp311-manylinux_2_28_x86_64.whl
```

| Part | Meaning |
|---|---|
| `torch-2.16.0` | Library and version |
| `cp311` | For CPython 3.11, the standard Python |
| `manylinux_2_28` | For most Linux systems with glibc (a basic system library) 2.28 or newer |
| `x86_64` | For Intel and AMD processors. Newer Macs use `arm64`, and Linux calls the same family `aarch64` |

pip compares these labels with your machine and takes a file that matches. Notice what is **missing**: nothing in the name says whether you have a GPU. pip cannot detect that. You have to choose.

### Two builds, two addresses

| | From PyPI, on Linux | From PyTorch's CPU address |
|---|---|---|
| Works without a GPU | Yes | Yes |
| Can use a GPU | Yes | No |
| Size | 547 MB for the wheel above, **plus** separate NVIDIA packages | Much smaller |
| Version looks like | `2.16.0` | `2.16.0+cpu` |

Look at the first row again. The big build also **works** on a machine without a GPU. It is only a waste: several gigabytes of GPU software that will never run, on every server. You would not get an error. You would get slow downloads and a full disk.

### Where pip looks

An **index** is a website that lists packages in a form that pip understands. The default is PyPI. PyTorch keeps its special builds on its own index, with one address for each kind:

```text
https://download.pytorch.org/whl/cpu
```

- `--index-url` **replaces** PyPI. pip looks only at the address you give.
- `--extra-index-url` **adds** an address, and pip then considers both.

With the second, you no longer decide which site a package comes from. pip normally takes the highest version that it finds anywhere. You may get the GPU build again, or, in the worst case, a harmful package that someone published under the same name.

## Step by step

### 1. Read the corrected file

```bash
cd 06-docker/day-53-pytorch-cpu-image/solution
cat Dockerfile
```

The [Dockerfile](solution/Dockerfile) has two lines that matter. The first repairs the build:

```dockerfile
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
```

It takes `torch` from the CPU index. My notes do not record the wrong address that was there before.

The second repairs the start:

```dockerfile
CMD ["python3", "-c", "import torch; print(torch.__version__, 'cuda?', torch.cuda.is_available())"]
```

`python3 -c` runs a piece of code given as text. `torch.cuda.is_available()` answers `True` or `False`. It **asks** whether there is a GPU, and does not fail when there is none.

### 2. Build and run

```bash
docker build -t dl-trainer:v1 .
docker run --rm dl-trainer:v1
```

For example:

```text
2.5.0+cpu cuda? False
```

Your version will be newer, because the file does not fix one. `+cpu` confirms that you have the small build. `cuda? False` is **the right answer** on this machine, not a failure.

The [tests](../../tests/test_docker.py) build this image on GitHub and check for `cuda? False`.

### 3. Check that it ended well

```bash
docker run --rm dl-trainer:v1
echo $?
```

Every program ends with a number, its **exit code**. `0` means success, and anything else means failure. `$?` holds the last one. `docker run` passes on the exit code of the program in the container, so scripts can react to it. Here you want `0`.

### 4. Ask, do not demand

The difference between the broken and the correct command is one habit. I ran both kinds of line on a machine without a GPU. Demanding one:

```python
assert torch.cuda.is_available(), "no GPU found"
```

```text
AssertionError: no GPU found
```

The exit code is 1. Sending work directly to the GPU with `.to("cuda")` also fails, with `Torch not compiled with CUDA enabled` on my CPU-only build.

Asking first works everywhere:

```python
device = "cuda" if torch.cuda.is_available() else "cpu"
model = model.to(device)
print("training on", device)
```

[Day 39](../../04-training/day-39-pytorch-checkpointing/) does this in a full training script. Always print the choice. If a machine should have a GPU and the program silently uses the CPU, you want to see it in the first line, not after a slow night.

## Break it on purpose

You can see the build error without Docker. In a virtual environment, give pip an address that has no packages. I used a misspelled one:

```bash
pip download torch --no-deps --index-url https://pypi.org/simpel
```

```text
Looking in indexes: https://pypi.org/simpel
ERROR: Could not find a version that satisfies the requirement torch (from versions: none)
ERROR: No matching distribution found for torch
```

The message talks about a **version**, which sends many people in the wrong direction. The useful part is `(from versions: none)`. pip did not find an unsuitable version; it found no versions at all. That usually means one of these:

- the address is wrong, or cannot be reached
- the name of the library is wrong
- no wheel fits your Python version or processor

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Plain `pip install torch` on a Linux server without a GPU | It works, but downloads gigabytes you never use | Use the CPU index |
| Adding other libraries to the same `--index-url` line | Some are not found, because PyPI is no longer searched | Install them in a separate `RUN` step |
| Treating `cuda? False` as an error | Time lost on a problem that is not there | Expect `False` without a GPU |
| Using a very new Python version | There may be no wheel for it yet | Check the project's supported versions |

## In real projects

- **Build two images**, one for CPU and one for GPU, and name them clearly: `v1-cpu` and `v1-cuda`. One image for both jobs is big on every machine.
- **Pin the version**, for example `torch==2.5.0`. Without it, next month's build may bring a different PyTorch.
- **A GPU image is not enough.** The host needs the NVIDIA driver and the NVIDIA Container Toolkit, and you must start the container with `--gpus all`. If you forget that option, the program sees no GPU, although the server has one.
- **On a GPU server, do fail when there is no GPU.** The advice to be flexible is for code that runs in many places. For a job that would take a month on a CPU, stopping at once with a clear message is better.

## Check your understanding

<details>
<summary>1. You install PyTorch from PyPI on a Linux server without a GPU. Does your program crash?</summary>

No. That build also runs on a CPU. The image is only much bigger than it needs to be.
</details>

<details>
<summary>2. You run a GPU image on a server with a good GPU, and it prints <code>cuda? False</code>. Name two things to check.</summary>

First, whether you started it with `--gpus all`. Second, whether the driver and the NVIDIA Container Toolkit are installed on the host. Also check that the version does not end in `+cpu`.
</details>

<details>
<summary>3. pip says <code>(from versions: none)</code>. Why does trying another version number not help?</summary>

pip found nothing at all for that name on that index. Check the address, the spelling and your Python version first.
</details>

## Exercises

1. Add a second `RUN` step that installs pandas from PyPI. Then move pandas into the first `RUN` line, build again, and see whether pip can still find it.
2. Write a short `train.py` that creates a tensor on the best available device and prints which one it used. Make it the image's `CMD`.
3. Open the [list of torch files on PyPI](https://pypi.org/project/torch/#files). Find the wheel for your own computer, and explain each part of its name.

## Summary

PyTorch has separate builds for CPU and GPU, and pip cannot choose for you, so you give it the right index. When pip reports `from versions: none`, suspect the address or the name. Programs that run on different machines should ask for a GPU and adapt, not demand one.

**Next:** [Day 54](../day-54-push-to-registry/) moves an image from your machine to a registry.
