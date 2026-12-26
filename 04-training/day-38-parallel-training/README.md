# Day 38: Fix a Parallel-Training Bake-Off (n_jobs Backend)

**Time:** 45 minutes · **Tools:** scikit-learn, MLflow

## What you will learn

- What CPU cores, processes and threads are
- What `n_jobs` does, and what `-1` means
- Why ten workers are never ten times faster, and sometimes slower than one
- How to measure a speedup, and how a careless log can hide a bug

## The problem

Training is slow, and somebody suggests using all the cores of the machine. Before the team pays for bigger machines, they want proof that it helps.

A script trains the same model twice: once "serial", with one worker, and once "parallel", with all of them. The two times are almost equal. In MLflow, both runs say `n_jobs = all`.

Does parallel training not work? Or did the experiment never test it? From this log, nobody can tell.

You are done when:

1. One run really uses one worker, and the other really uses all
2. Each run logs the number it **really used**, and its training time
3. A third run logs the **speedup**: the serial time divided by the parallel time

## Theory

### Cores: how many hands are in the kitchen

A **CPU core** is the part of a processor that carries out instructions. One core works on one thing at a time. Most laptops have between 4 and 16.

A kitchen is a good picture. One cook who must peel 200 potatoes needs a certain time. Four cooks with 50 potatoes each need about a quarter of it. This is **parallel** work: several workers at the same moment. One worker doing everything in order is **serial** work.

A program does not use all cores by itself. Somebody has to divide the job.

### Processes and threads

There are two ways to get more workers:

| | Process | Thread |
|---|---|---|
| Picture | A separate kitchen | Another cook in the same kitchen |
| Memory | Its own copy | Shared |
| Cost to start | Higher | Lower |
| In normal Python code | Really runs in parallel | Usually takes turns |

The last line surprises people. Standard Python has a lock, the **GIL** (Global Interpreter Lock), that lets only one thread run Python code at a time. I tested it with four equal calculations in pure Python on four cores:

| Method | Time |
|---|---|
| One after another | 1.44 s |
| Four threads | 1.55 s |
| Four processes | 0.69 s |

Libraries can avoid this. scikit-learn's trees are built by compiled code that releases the lock while it works. So a random forest can use threads, and gets real parallel work without copying the data.

### Why a random forest is easy to divide

The trees in a forest do not need each other ([Day 36](../day-36-model-bakeoff/)). With 200 trees and four workers, each worker can build about 50. Work that splits so cleanly is called **embarrassingly parallel**.

Gradient boosting is different. Each tree corrects the one before it, so tree 7 must wait for tree 6.

### What `n_jobs` means

`n_jobs` is scikit-learn's setting for the number of workers:

- `n_jobs=1`: one worker
- `n_jobs=4`: four workers
- `n_jobs=-1`: as many as there are CPUs

It changes only the speed. With a fixed seed, the forest itself is the same.

### Amdahl's law: the part you cannot divide

Four cooks can peel potatoes together. But if the oven needs an hour, it needs an hour no matter how many cooks are standing around it. The part that cannot be divided sets a limit.

This idea is called **Amdahl's law**. If 90% of a job can be divided:

| Workers | Best possible speedup |
|---|---|
| 2 | 1.8 times |
| 4 | 3.1 times |
| 16 | 6.4 times |
| 1,000 | 9.9 times |

Even with 1,000 workers you never reach 10, because the last 10% still takes its time.

There is also a cost on top: workers must be started, given their work, and collected at the end. This is called **overhead**. If the job is tiny, the overhead is larger than the gain. Calling three friends to help you peel one potato is slower than peeling it.

## Step by step

### 1. Prepare a folder with more data

With 200 rows, there is nothing to divide. Create a separate folder with 50,000 rows:

```bash
source ~/training-practice/env/bin/activate      # from "Set up once"
export REPO=~/100-days-of-mlops
export MLFLOW_TRACKING_URI=sqlite:///mlflow.db
mkdir -p ~/parallel-practice/data && cd ~/parallel-practice
cp $REPO/practice/make_data.py $REPO/04-training/day-38-parallel-training/solution/train_parallel.py .

python -c "
from make_data import transactions
transactions(50_000, seed=1).to_csv('data/train.csv', index=False)"
```

If you have not made the environment yet, see [Set up once](../README.md#set-up-once).

### 2. Understand the bug

These two parts of the broken script belong together:

```diff
-N_JOBS_VALUES = [1, 1]
+N_JOBS_VALUES = [1, -1]

-mlflow.log_param("n_jobs", "all")
+mlflow.log_param("n_jobs", n_jobs)
```

The first line means that **both** runs used one worker. The "parallel" run was never parallel.

The second line is the reason nobody noticed. It writes the fixed word "all", whatever really happened. It records an intention. If the script had logged the variable, both runs would have shown `1`, and the bug would have been visible at once.

### 3. Measure the time

```python
start = time.perf_counter()
model.fit(X, y)
times[n_jobs] = time.perf_counter() - start
mlflow.log_metric("training_time_seconds", times[n_jobs])
```

- `time.perf_counter()` is a stopwatch. It is made for measuring short times, and does not jump if the system clock is corrected.
- Only `fit` stands between start and stop. Loading the file is not part of the question.
- `times` is a dictionary that remembers both results: `times[1]` and `times[-1]`. Here, `-1` is only a key, a name. It does not mean "the last one".

### 4. Calculate the speedup in the right place

```python
# After the loop: both times are needed.
with mlflow.start_run(run_name="speedup-summary"):
    mlflow.log_metric("speedup", times[1] / times[-1])
```

A speedup of 2 means twice as fast. A number below 1 means that parallel was **slower**. The full file is [`solution/train_parallel.py`](solution/train_parallel.py).

### 5. Run it more than once

```bash
nproc
for i in 1 2 3; do python train_parallel.py; done
python -c "
import mlflow
runs = mlflow.search_runs(experiment_names=['parallel-training'])
print(runs[['tags.mlflow.runName', 'params.n_jobs',
            'metrics.training_time_seconds', 'metrics.speedup']])"
```

`nproc` prints the number of CPUs that you can use. Timing changes from run to run, because other programs want the cores too. Three runs show you how much.

### 6. Compare with my numbers

I ran it three times for each size, on a machine with 4 CPUs that was also busy with other work. These are the middle values:

| Rows | Serial | Parallel | Speedup |
|---|---|---|---|
| 200 | 0.19 s | 0.28 s | **0.7** (slower) |
| 5,000 | 0.55 s | 0.48 s | 1.1 |
| 50,000 | 4.86 s | 2.84 s | 1.7 |

With 200 rows, parallel training was a waste. With 5,000 rows it hardly mattered, and in an earlier test, while the machine was busier, it was even slower. Only the largest job gained, and four CPUs still did not give four times the speed.

So the honest answer to the team is: "It depends on the size of the data. Measure it with ours."

## What went wrong for me

I put the speedup calculation in the wrong place: indented too far, inside the loop and inside the current run. A review caught it before I submitted. Later I tested what would have happened in both wrong positions:

| Position | Error |
|---|---|
| Inside the current run | `Run with UUID ... is already active` |
| Inside the loop, after the run | `KeyError: -1`, because the parallel time does not exist yet |

In Python, indentation decides **when** a line runs. A calculation that needs all the results belongs after the loop.

## Common mistakes

| Mistake | Result |
|---|---|
| Logging a fixed text instead of the variable | The log says what you hoped, not what happened |
| Testing with tiny data | You conclude that parallel work "does not help" |
| Measuring once | You report the noise of the moment |
| Timing the whole script | Loading and logging hide the effect |

## In real projects

- **`-1` can be wrong inside a container.** A container may be allowed 2 CPUs on a machine with 64. Depending on the library and the setup, `-1` may count all 64 and start far too many workers. Set a number that matches your CPU limit.
- **Avoid parallel inside parallel.** If a search runs 8 trials at once, and each forest starts 8 workers, 64 workers fight for 8 cores. That can be slower than either one alone. Choose one level.
- **Repeat a timing test several times, and use the median**, the middle value. One slow run then does not spoil the result.
- **Look for the slow part first.** If most of the time goes into loading data, faster training hardly helps. This is Amdahl's law again.

## Check your understanding

<details>
<summary>1. A job takes 100 seconds, and 20 of them cannot be divided. What is the shortest possible time with 4 workers?</summary>

20 + 80 / 4 = 40 seconds, so a speedup of 2.5. With unlimited workers, it still needs 20 seconds.
</details>

<details>
<summary>2. The speedup is 0.6. What happened?</summary>

The parallel run was slower. The job was probably too small, so the overhead cost more than the gain. Or the machine was busy.
</details>

<details>
<summary>3. Why does <code>n_jobs=-1</code> help a random forest more than plain gradient boosting?</summary>

The trees of a forest are independent, so they can be built at the same time. In boosting, each tree needs the result of the one before.
</details>

## Exercises

1. Extend the script to test 1, 2, 4 and -1 workers. Draw the speedup as a chart. Where does it stop growing?
2. Find the size of data at which parallel training starts to win on your machine.
3. Put the bug back (`[1, 1]`), but keep the correct logging. How quickly do you see the problem in MLflow? What happens to the speedup line?

## Summary

Parallel work divides a job between cores, but some parts cannot be divided, and starting workers has a cost. Measure with data of a realistic size, and more than once. Above all, log what the program used, not what you meant it to use.

**Next:** [Day 39](../day-39-pytorch-checkpointing/) trains a neural network, and keeps it safe from crashes.
