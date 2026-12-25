# Day 39: Make a PyTorch Trainer Device-Aware with Checkpointing

**Symptom:** `TypeError: FraudNet.forward() missing 1 required positional argument: 'x'`
**Root cause:** leftover brackets after replacing `.cuda()`.
**Tools:** PyTorch, MLflow

## Problem

The trainer only worked with an NVIDIA GPU, always logged `cuda` as the device, and could not resume after a crash.

## Root cause

I replaced `.cuda` with `.to(device)` but left the original `()` behind:

```diff
-model = model.to(device)()
+model = model.to(device)
```

The extra brackets call the model with no input. The same mistake was on both data lines.

## Fix

```python
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
mlflow.log_param("device", device.type)
```

Every tenth epoch, the script saves the model, the optimiser, the epoch number and the loss.

Full file: [`solution/train_pytorch.py`](solution/train_pytorch.py). The lab only asked for saving. I added `--resume`, because a checkpoint you have never loaded is not proven to work.

## Verify

```bash
python train_pytorch.py
python train_pytorch.py --resume checkpoints/ckpt_epoch_10.pt
```

The [tests](../../tests/test_training.py) confirm that the resumed run ends with **exactly the same weights** as an uninterrupted one. I tested this on a CPU, not a GPU.

## Lesson

After a find-and-replace, read each changed line. The error mentioned a missing `x`, but the real problem was the call itself.

## Production notes

*Added afterwards; not part of the lab.*

- Resume from the **next** epoch. Repeating the saved one trains on it twice.
- With shuffled data or dropout, save the random number state as well, or the resumed run will differ.
- Load with `weights_only=True`. A checkpoint from an untrusted source can otherwise run code.
- Save to a temporary file and then rename it, so a crash while saving cannot destroy the last good copy.
