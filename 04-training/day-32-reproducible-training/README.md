# Day 32: Make a Training Script Reproducible (Seed Discipline)

**Time:** 40 minutes · **Tools:** scikit-learn, Bash

## What you will learn

- Why training uses random numbers at all
- What a pseudo-random generator is, and what a seed does
- Why we hide part of the data from the model
- How to prove that two runs are identical, and why one good seed proves little

## The problem

Your company's audit team has a simple rule: the same code and the same data must give the same result. They want to run your training again next year and get the score you reported.

You run the script three times. Nothing has changed between the runs:

```text
accuracy 0.875   f1_score 0.737
accuracy 0.900   f1_score 0.846
accuracy 0.900   f1_score 0.800
```

Which one is the real score? If a colleague now improves the model and gets 0.82, was that the improvement or luck? You cannot tell.

You are done when three runs write three result files that are **identical byte for byte**, meaning that not one character differs.

## Theory

### Where does the randomness come from?

Two steps in this script use chance on purpose.

**Step 1: the train/test split.** If you give students the exam questions while they study, their marks tell you nothing. A model is the same. Some models can memorise their training data perfectly. So we hide part of the data:

```mermaid
flowchart LR
  D["200 payments"] -->|"80%"| T["Training set: the model learns from it"]
  D -->|"20%"| H["Test set: hidden, then used as the exam"]
```

Which rows go into the test set is chosen at random. Otherwise the order of the file could decide it, and you might test only on December.

**Step 2: the random forest.** Each tree trains on a random sample of the rows, and looks at a random choice of features. This makes the trees different from each other, which is why their combined vote is useful.

So the randomness is not a mistake. The mistake is that nobody can **repeat** it.

### Computers fake randomness

A computer follows instructions, so it cannot roll dice. Instead it uses a **pseudo-random number generator**: a formula that turns one number into the next, in a way that looks random.

Here is a toy one. Take a number, multiply it by 5, add 3, and keep the remainder after dividing by 64. Starting at 42:

```text
42 -> 21 -> 44 -> 31 -> 30 -> 25 -> ...
```

It looks random, but anyone who starts at 42 gets the same list. The starting number is called the **seed**. Real generators use much better formulas, but the idea is the same.

You can see it in Python:

```python
import random

random.seed(42)
print([random.randint(1, 100) for _ in range(5)])
random.seed(42)
print([random.randint(1, 100) for _ in range(5)])
random.seed(7)
print([random.randint(1, 100) for _ in range(5)])
```

```text
[82, 15, 4, 95, 36]
[82, 15, 4, 95, 36]
[42, 20, 51, 84, 7]
```

Same seed, same numbers. If you give no seed, the computer picks a different start each time.

In scikit-learn the seed is called `random_state`. The value 42 is only a habit, a joke from a novel. It is not better than any other number.

### Every random step needs its own seed

This is where people go wrong. They seed the model, see `random_state=42` in the code, and think the job is done. But the split is a separate step with its own dice:

| Split seeded? | Model seeded? | What happens |
|---|---|---|
| No | No | Different exam, different student |
| No | Yes | Same student, but a **different exam** each time |
| Yes | No | Same exam, but a slightly different student |
| Yes | Yes | Repeatable |

### Repeatable is not the same as correct

A fixed seed freezes your luck. It does not remove it. I ran the finished script with nine different seeds, and nothing else changed:

| Seed | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 42 |
|---|---|---|---|---|---|---|---|---|---|
| Accuracy | 0.900 | 0.775 | 0.875 | 0.800 | 0.850 | 0.850 | 0.925 | 0.725 | 0.875 |

The same method scores anything from 0.725 to 0.925. If you tried seeds until you got 0.925 and reported that, every step would be repeatable, and the number would still mislead people. [Day 34](../day-34-cross-validation/) gives a better answer than picking one split.

## Step by step

### 1. Make the script random again

Set up the folder as in [Set up once](../README.md#set-up-once). Then copy the solution and remove both seeds, so that you start with the bug:

```bash
cp $REPO/04-training/day-32-reproducible-training/solution/train.py train_seeded.py
sed 's/, random_state=SEED//' train_seeded.py > train_random.py
diff train_seeded.py train_random.py
```

`sed 's/old/new/'` replaces text, here with nothing. `diff` shows the lines that changed. You should see two.

### 2. Watch it disagree with itself

```bash
for i in 1 2 3; do python train_random.py run_$i.json; done
diff run_1.json run_2.json
```

The word after the script's name is the file for the results. My first two runs differed like this:

```text
<   "accuracy": 0.875,
<   "f1_score": 0.7368421052631579,
---
>   "accuracy": 0.9,
>   "f1_score": 0.8461538461538461,
```

Accuracy is the share of correct answers. F1 is another score, explained on [Day 33](../day-33-evaluation-report/).

### 3. Seed both steps

```diff
-train_test_split(X, y, test_size=0.2)
+train_test_split(X, y, test_size=0.2, random_state=42)

-RandomForestClassifier(n_estimators=100, max_depth=5)
+RandomForestClassifier(n_estimators=100, max_depth=5, random_state=42)
```

`test_size=0.2` hides 20% of the rows, which is 40 payments. In the [solution](solution/train.py), the number is stored once as `SEED = 42`, so both steps always agree.

### 4. Write a checking script

Looking at numbers by eye is not proof. Save this as `check_determinism.sh`:

```bash
#!/usr/bin/env bash
set -e
for i in 1 2 3; do python train_seeded.py run_$i.json; done
cmp run_1.json run_2.json
cmp run_2.json run_3.json
echo "All three runs are identical"
```

```bash
chmod +x check_determinism.sh
./check_determinism.sh
```

```text
All three runs are identical
```

- `set -e` stops the script at the first command that fails.
- `cmp` compares two files byte by byte. It is silent if they match, and fails if they do not.
- `chmod +x` marks the file as a program you can run.
- `./` means "in this folder". Remember it for the section below.

### 5. Why the script saves more than the score

Look at what `train.py` writes:

```python
metrics = {
    "accuracy": accuracy_score(y_test, preds),
    "f1_score": f1_score(y_test, preds),
    "feature_importances": model.feature_importances_.tolist(),
}
```

**Feature importances** say how much the forest relied on each column. They are there for a reason. With a 40-row test set, two different models often get the same accuracy. When I seeded only the split, all three runs scored 0.875 with the same F1. The scores looked perfectly repeatable. Only the importances showed that three different models had been trained:

```text
[0.6429, 0.2170, 0.1402]
[0.6422, 0.2104, 0.1474]
[0.6292, 0.2124, 0.1584]
```

`sort_keys=True` also matters: it writes the JSON keys in a fixed order, so the files can be compared.

## What went wrong for me

I ran the lab's checking script from the wrong folder:

```text
bash: ./check_determinism.sh: No such file or directory
```

I was sure the file existed, and it did. But it was in `fraud-detection/`, one level down, and `./` looks only in the current folder.

```bash
cd /root/code/fraud-detection
./check_determinism.sh
```

The lab ended with checks still failing. The most likely reason is that the reports were never created, because the checking script had never run. So my first attempt at this day did not pass. "No such file" often means "not from where you are standing", so I now run `pwd` and `ls` first.

## Break it on purpose

Remove only one of the two seeds, run three times, and compare the files. Then remove only the other. The [tests](../../tests/test_training.py) do the same, and removing **either one** brings the problem back.

## Common mistakes

| Mistake | Result |
|---|---|
| Seeding the model but not the split | Each run takes a different exam |
| Comparing only the accuracy | Different models can share the same score |
| Trying seeds until one looks good | You report luck, not quality |
| Seeding once at the top and assuming it covers everything | Some libraries keep their own generator. Python's `random`, NumPy and PyTorch each need a seed |

## In real projects

- **A seed works only with the same tools.** Another version of scikit-learn may use random numbers in a different order. Lock your library versions ([Day 3](../../01-foundations/day-03-uv-lockfile/)), and expect tiny differences between kinds of hardware.
- **Try several seeds, and report the spread**, before you claim that one model is better than another.
- **GPU training needs extra settings**, such as `torch.use_deterministic_algorithms(True)`, and may run slower as a result.
- Record the seed with the run, together with the version of the code and data.

## Check your understanding

<details>
<summary>1. If a computer's random numbers follow a formula, why do they look random?</summary>

The formula is chosen so that the next number is hard to guess from the last few. But the list is completely decided by the seed, so the same seed gives the same list.
</details>

<details>
<summary>2. Your script has <code>random_state=42</code> in the model, but the scores still change. Where do you look?</summary>

At every other random step: the train/test split, shuffling, sampling. Each one needs its own seed.
</details>

<details>
<summary>3. Two runs with a fixed seed both give 0.925. Is the model 92.5% accurate?</summary>

Not necessarily. It proves that the run can be repeated. That split may have been an easy one. In the table above, the same method also scored 0.725.
</details>

## Exercises

1. Run the script with ten seeds of your own, and calculate the average and the spread. Which single number would you report to the audit team, and what would you add to it?
2. Delete `sort_keys=True` and run the check. Does it still pass? Read about Python dictionary order to explain why it can, and why sorting is still a safe habit.

## Summary

Training uses random steps on purpose, and a seed makes them repeatable. Every random step needs one. Compare whole files, not one rounded score, and remember that a repeatable result can still be a lucky one.

**Next:** [Day 33](../day-33-evaluation-report/) looks at the scores themselves, and shows how a useless model can be 99% accurate.
