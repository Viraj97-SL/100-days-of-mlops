# Day 39: Make a PyTorch Trainer Device-Aware with Checkpointing

**Time:** 75 minutes · **Tools:** PyTorch, MLflow

## What you will learn

- How a neural network learns: weights, forward pass, loss, gradient and optimiser
- What a GPU is for, and how to write code that runs with or without one
- What a checkpoint must contain so that training can continue after a crash
- How to prove that a resumed run gives the same result

## The problem

A teammate wrote a small neural network for fraud detection. On their computer, which has an NVIDIA graphics card, it runs well. On your machine, which has none, it crashes at once. Worse, the script always writes `device = cuda` to MLflow, so the log claims a graphics card was used even where none exists.

There is a second worry. Real training can take days. If the machine restarts after 20 hours, everything is lost, because the script saves the model only at the very end.

You are done when:

1. The same script runs on any computer, and logs the device it **really** used
2. It saves its progress regularly
3. A run that is stopped and continued ends with the same model as a run that was never stopped

## Theory

### What a neural network is

A neural network is a chain of simple calculations with adjustable numbers, called **weights**. Think of a mixing desk with many knobs. Payment details go in on one side, and a decision comes out on the other. Training means turning the knobs until the decisions are good.

Ours is tiny:

```mermaid
flowchart LR
  I["3 inputs: amount, hour, recent payments"] --> A["Layer 1: 8 values"] --> R["ReLU"] --> B["Layer 2: 2 scores: not fraud, fraud"]
```

- A **linear layer** multiplies each input by a weight, adds them up, and adds one more number, the **bias**.
- **ReLU** replaces negative values with 0. Without such a step in between, two layers would be no more powerful than one.

Together, our network has 50 knobs. Large language models have billions, and they learn by the same basic loop.

### The learning loop

Training repeats four steps:

```mermaid
flowchart LR
  F["1. Forward: make a prediction"] --> L["2. Loss: how wrong was it?"] --> G["3. Backward: which way to turn each weight?"] --> O["4. Optimiser: turn them a little"] --> F
```

1. **Forward pass.** The data goes through the network, and predictions come out.
2. **Loss.** One number that says how wrong the predictions are. Lower is better. For choosing between classes, the usual one is called **cross-entropy**. It punishes answers that are confident and wrong most of all.
3. **Backward pass.** For every weight, PyTorch calculates the **gradient**: if I turned this knob up a little, would the loss go up or down, and how fast?
4. **Optimiser step.** Each weight moves a little in the direction that lowers the loss.

Imagine you stand on a hill in thick fog and want to reach the valley. You cannot see it, but you can feel the slope under your feet. So you take a step downhill, feel again, and take another. The slope is the gradient. The size of your step is the **learning rate**. If it is too small, you need forever. If it is too large, you jump over the valley.

### One weight by hand

Take a network with a single weight `w`. It predicts `w x 2`, and the right answer is 10. The loss is the squared error, and the learning rate is 0.1.

| Step | w | Prediction | Loss | Gradient |
|---|---|---|---|---|
| 0 | 1.000 | 2.0 | 64.0 | -32.0 |
| 1 | 4.200 | 8.4 | 2.56 | -6.4 |
| 2 | 4.840 | 9.68 | 0.10 | -1.28 |
| 3 | 4.968 | 9.94 | 0.004 | -0.26 |

The first gradient is -32, which means "the loss falls quickly if w goes up". So w moves by 0.1 x 32 = 3.2, from 1.0 to 4.2. The closer it gets to the answer, 5, the smaller the steps become. That is all "learning" means here.

One pass over the whole training data is called an **epoch**. Our script does 30.

### Devices: CPU and GPU

A **CPU** has a few powerful cores that can do anything. A **GPU**, a graphics card, has thousands of simple ones that do the same calculation on many numbers at the same time. Neural networks are mostly long lists of multiplications, so a GPU can be many times faster for large ones.

**CUDA** is the software that lets programs use NVIDIA cards. In PyTorch, `"cuda"` is the name of that device.

GPU and CPU have separate memory, and there is one strict rule: **the model and the data must be on the same device.** Code that calls `.cuda()` everywhere assumes that a card exists. **Device-aware** code asks first, and then uses one variable everywhere.

### Checkpoints: saving the game

A **checkpoint** is a saved state from which training can continue, like saving a computer game. The important question is what to save:

| Saved | Without it |
|---|---|
| The model's weights | Everything learned is lost |
| The **optimiser's state** | The next steps may differ |
| The epoch number | You do not know where to continue |
| The loss | You cannot see how good this point was |

Why the optimiser? Many optimisers have a memory. **Adam**, a very popular one, keeps running averages of past gradients for each weight, and uses them to choose the size of the next step. Think of a ball rolling downhill. The weights are its position, and the optimiser's state is its speed. If you save only the position, the ball starts again from rest.

A file with only the weights is enough to **use** a model. It is not enough to **continue training** it.

## Step by step

### 1. Prepare the folder

See [Set up once](../README.md#set-up-once). You also need PyTorch, which is a large download:

```bash
cd ~/training-practice && source env/bin/activate
export REPO=~/100-days-of-mlops
export MLFLOW_TRACKING_URI=sqlite:///mlflow.db
pip install torch
cp $REPO/04-training/day-39-pytorch-checkpointing/solution/train_pytorch.py .
```

On Linux without a GPU, this version is much smaller: `pip install torch --index-url https://download.pytorch.org/whl/cpu`.

### 2. Choose the device once

```python
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
X = torch.from_numpy(df[FEATURES].to_numpy(dtype=np.float32)).to(device)
model = FraudNet().to(device)
mlflow.log_param("device", device.type)
```

- `is_available()` checks for a working NVIDIA card while the program runs.
- `.to(device)` moves the data or the model there. On a computer without a GPU, nothing needs to move.
- `device.type` is `"cpu"` or `"cuda"`: the truth, not a fixed word. This is the lesson of [Day 38](../day-38-parallel-training/) again.
- A **tensor**, such as `X`, is PyTorch's table of numbers.

### 3. Read the training loop

```python
for epoch in range(first_epoch, EPOCHS):
    loss = loss_fn(model(X), y)   # 1. forward pass, 2. loss
    optimizer.zero_grad()         #    forget the old gradients
    loss.backward()               # 3. backward pass
    optimizer.step()              # 4. turn the weights
```

`zero_grad()` is easy to forget. PyTorch **adds** new gradients to the old ones, so without this line each step would also contain every step before it.

### 4. Save a checkpoint every tenth epoch

```python
if epoch % 10 == 0:
    torch.save(
        {
            "epoch": epoch,
            "model_state_dict": model.state_dict(),
            "optimizer_state_dict": optimizer.state_dict(),
            "loss": loss.item(),
        },
        CHECKPOINTS / f"ckpt_epoch_{epoch}.pt",
    )
```

`%` gives the remainder of a division, so this is true for epochs 0, 10 and 20. A `state_dict` is a dictionary with all the numbers of the model or the optimiser. `loss.item()` turns a tensor into a normal number.

### 5. Load it again

```python
state = torch.load(resume, map_location=device, weights_only=True)
model.load_state_dict(state["model_state_dict"])
optimizer.load_state_dict(state["optimizer_state_dict"])
first_epoch = state["epoch"] + 1
```

- `map_location=device` lets you save on a GPU and continue on a CPU.
- `weights_only=True` refuses anything except plain data. A checkpoint from an untrusted source could otherwise run code on your computer.
- **`+ 1`** is important. The checkpoint was saved *after* epoch 10 had finished. Starting at 10 again would train on it twice.

The lab asked only for saving. I added `--resume`, because a checkpoint you have never loaded is not proven to work.

### 6. Prove that resuming works

Run the full training, and keep its result. Then continue from epoch 10, as if the first run had crashed:

```bash
python train_pytorch.py
cp models/fraud_model.pt full.pt
python train_pytorch.py --resume checkpoints/ckpt_epoch_10.pt
```

Save this as `compare.py`:

```python
import sys

import torch

a, b = (torch.load(path, weights_only=True) for path in sys.argv[1:3])
print("identical" if all(torch.equal(a[k], b[k]) for k in a) else "different")
```

```bash
python compare.py full.pt models/fraud_model.pt
```

```text
identical
```

All 50 weights are exactly the same. I tested this on a CPU, not on a GPU. The full file is [`solution/train_pytorch.py`](solution/train_pytorch.py), and the [tests](../../tests/test_training.py) repeat the comparison.

## What went wrong for me

To remove the `.cuda()` calls, I replaced `.cuda` with `.to(device)`. The brackets after it stayed behind:

```diff
-model = model.to(device)()
+model = model.to(device)
```

```text
TypeError: FraudNet.forward() missing 1 required positional argument: 'x'
```

The message sent me in the wrong direction, because I had never touched `forward`. But in Python, brackets after an object **call** it. The extra `()` told the model to make a prediction with no input. The same mistake was on both data lines, waiting to be the next error.

After a find-and-replace, I now read every changed line.

## Break it on purpose

**1. Remove the `+ 1`.** Resume from epoch 10 and compare: `different`. There is a second, nastier effect. The wrong run also saves epoch 10 again, **over the good checkpoint**. When I then used the correct script, the result was still different. Run the full training again to repair it.

**2. Forget the optimiser.** Delete the line `optimizer.load_state_dict(...)`, and resume. The result is still `identical`! The script uses plain SGD (stochastic gradient descent), which has no memory, so nothing was lost. Now replace `torch.optim.SGD` with `torch.optim.Adam`, run the full training again, and repeat the test. This time you get `different`. The bug was there all along, and it waited for somebody to change the optimiser.

**3. Ask whether the model is any good.** The script reports a loss of 0.61 and saves a model. I checked its answers for the 200 training payments: it says "not fraud" **every time**. The accuracy is 72.5%, exactly the share of honest payments. This is the trap from [Day 33](../day-33-evaluation-report/).

The main reason is the size of the inputs. Amounts go up to 4,000, and hours only to 23, so the first steps are huge and wild. I brought all features to a similar size (subtract the average, divide by the standard deviation), and raised the learning rate to 0.5. After the same 30 epochs, the network caught 78% of the fraud in the same 200 payments. The lab was about devices and checkpoints, not about quality, but do not use this model for anything real.

## Common mistakes

| Mistake | Result |
|---|---|
| Model on the GPU and data on the CPU | An error about tensors on different devices |
| Saving only the weights | You can use the model, but not continue its training correctly |
| Never testing a resume | You find out that it fails on the day you need it |
| Forgetting `zero_grad()` | Gradients pile up, and training behaves strangely |

## In real projects

- **Save random state too.** If you shuffle the data or use dropout (which switches off random parts of the network while training), the resumed run needs the state of the random generator as well. Otherwise it will differ.
- **Write to a temporary file, then rename it.** If the machine stops in the middle of saving, the last good checkpoint survives.
- **Keep several checkpoints, and also the best one.** The last one is not always the best.
- Save them somewhere that outlives the machine, such as object storage. A checkpoint on a lost disk helps nobody.

## Check your understanding

<details>
<summary>1. The gradient of a weight is positive. Does the optimiser make the weight larger or smaller?</summary>

Smaller. A positive gradient means that the loss rises when the weight rises, so the optimiser goes the other way.
</details>

<details>
<summary>2. The loss goes 2.1, 1.4, 9.8, 57.0. What is the likely cause?</summary>

The learning rate is probably too large, so each step jumps over the valley and lands higher. Try a smaller one, and check that the inputs are scaled.
</details>

<details>
<summary>3. You want to give a finished model to the serving team. Do they need the optimiser's state?</summary>

No. It is needed only to continue training. For predictions, the weights and the code of the network are enough.
</details>

## Exercises

1. Print the loss in every epoch. Then scale the features as described above, and compare how the loss falls.
2. Make checkpoint saving safe: write to `ckpt.tmp`, then use `Path.replace()` to give it the final name.
3. Start a run, stop it with Ctrl+C after epoch 20, and resume from the newest checkpoint. For this, set `EPOCHS` much higher, so that you have time to stop it.

## Summary

A neural network learns by repeating four steps: predict, measure the error, find the slope, and take a small step down. Choose the device once and log the real one. Save the weights, the optimiser and the epoch, and trust a checkpoint only after you have resumed from it.

**Next:** [Day 40](../day-40-training-capstone/) puts the whole module behind a single command.
