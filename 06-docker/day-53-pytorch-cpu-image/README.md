# Day 53: Fix a Broken PyTorch Dockerfile (CPU-Wheel URL)

**Symptom:** the image does not build, and later versions stop at startup.
**Root cause:** a wrong package address, and a command that expected a GPU.
**Tools:** Docker, PyTorch

## Fix

```dockerfile
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
CMD ["python3", "-c", "import torch; print(torch.__version__, 'cuda?', torch.cuda.is_available())"]
```

Full file: [`solution/Dockerfile`](solution/Dockerfile). My notes do not record the original address.

## Verify

```bash
docker run --rm dl-trainer:v1      # for example: 2.5.0+cpu cuda? False
```

The [tests](../../tests/test_docker.py) build it on GitHub and check for `cuda? False`.

## Lesson

`cuda? False` is the right answer on a machine without a GPU. The program should report what it finds, not demand one. [Day 39](../../04-training/day-39-pytorch-checkpointing/) does the same in a training script.

## Production notes

*Added afterwards; not part of the lab.*

- Build **two images**, one for CPU and one for GPU, and name them clearly: `v1-cpu` and `v1-cuda`.
- `--index-url` replaces PyPI completely. Install your other packages in a separate step.
- Pin the version, for example `torch==2.5.0`.
