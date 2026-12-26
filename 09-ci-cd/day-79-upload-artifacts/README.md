# Day 79: Publish CI Training Artefacts via upload-artifact

**Time:** 35 minutes · **Tools:** GitHub Actions or Gitea Actions, scikit-learn, matplotlib

## What you will learn

- Why files vanish at the end of a job
- The difference between an artefact, a cache and a release
- How to attach a model report to a CI run
- Why a green check says nothing about how good a model is

## The problem

The CI of the fraud-detector project trains the model on every pull request. It also draws a **confusion matrix**, a picture that shows how many payments were judged correctly.

A reviewer opens a pull request that changes the training code and asks: "Did the model get better or worse?" The answer existed. The job calculated it, wrote it to a file, and was then deleted together with its machine. All that remains is a green mark.

You will make the job keep its results. You are done when anyone who opens the run can download one zip file, called `model-report`, that contains `metrics.json` and `confusion_matrix.png`.

## Theory

### The machine is temporary

On [Day 76](../day-76-lint-and-test/) you learnt that a GitHub job starts on a clean machine. The other half of that rule is that the machine is destroyed at the end. Text printed to the log survives. Files do not.

It is like working in a hotel room. You can write a letter there, but you must post it before you leave, because the room is cleaned afterwards.

### Artefacts

An **artefact** (American spelling: *artifact*) is a file, or a group of files, that a run saves on the server. You download it from the page of that run. Tools use the American spelling, so you will write `upload-artifact`.

```mermaid
flowchart LR
  T["Train"] --> F["Files on the runner"]
  F --> U["Upload step"]
  U --> S["Stored with the run"]
  F --> X["Deleted with the runner"]
```

Artefacts have two main uses: people look at them, and later jobs in the same run download them. Jobs run on different machines, so they cannot see each other's folders.

### Artefact, cache or release?

Three features store files. They are easy to confuse:

| | Artefact | Cache | Release |
|---|---|---|---|
| Purpose | Show what **this run** produced | Make the **next run** faster | Give users a **version** |
| Example | Metrics and plots | Downloaded libraries | A model with version 1.2.0 |
| If it is deleted | You lose evidence | The next run is slower | Users lose the product |
| How long it lives | Days or weeks | Until it is unused or space runs out | Until you delete it |

On GitHub, artefacts are deleted after 90 days by default. Do not store your production model as an artefact. [Day 81](../day-81-release-workflow/) shows the right place.

### What a reviewer needs from a model report

A number alone can mislead. In fraud detection, most payments are genuine. A model that says "genuine" every time can have high **accuracy** (the share of correct answers) and catch no fraud at all.

So the practice project also reports **recall**: of all the fraud cases, how many did the model find? The confusion matrix shows the same information as a picture with four squares:

| | Model says genuine | Model says fraud |
|---|---|---|
| **Really genuine** | Correct | False alarm |
| **Really fraud** | Missed fraud | Caught |

## Step by step

### 1. Produce the files on your own computer

In the project from Day 76:

```bash
git switch main && git pull
git switch -c add-artifact-upload
python3 -m src.train
python3 -m src.plot
ls artifacts
```

```text
{'accuracy': 0.875, 'recall': 0.545}
wrote artifacts/confusion_matrix.png
confusion_matrix.png  metrics.json  model.joblib
```

Stop and read the numbers. The accuracy looks fine. The recall says that the model **misses almost half of the fraud**. Until now, every check has been green, and nobody could see this.

Open `artifacts/confusion_matrix.png` and find the square for missed fraud.

### 2. Add the report job

Add this job to `.github/workflows/ci.yml`, next to `lint` and `test`:

```yaml
  report:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Install report dependencies
        run: pip install --break-system-packages numpy scikit-learn joblib matplotlib
      - name: Train
        run: python3 -m src.train
      - name: Plot confusion matrix
        run: python3 -m src.plot
```

Training and plotting are in the **same** job, because `src.plot` reads the model file that `src.train` wrote. In two jobs, the second machine would not have that file.

### 3. Add the upload step

```yaml
      - name: Upload model report
        uses: actions/upload-artifact@v4
        with:
          name: model-report
          path: artifacts/
          if-no-files-found: error
```

- `uses` runs a ready-made action, and `with` passes settings to it.
- `name` is what people see on the run page.
- `path` is the folder to save. You can also list single files.
- `if-no-files-found: error` makes the job fail when the folder is empty. By default you only get a warning, so a renamed folder would leave you with a green job and no report.

**Which version?** On GitHub, use `v4` or later, because older versions are switched off there. The lab's Gitea runner was the opposite: it needed `v3`. That is why [`solution/ci.yml`](solution/ci.yml) says `v3`. It contains only the `report` job, without `lint` and `test`.

### 4. Push and download

```bash
git add .
git commit -m "Publish the model report from CI"
git push -u origin add-artifact-upload
```

Open a pull request and wait for the green check. Then go to **Actions**, open the latest run and scroll down to **Artifacts**. Download `model-report` and unzip it.

I have no saved output from this lab, so compare your result with the goal instead: the zip must contain both `metrics.json` and `confusion_matrix.png`.

## Break it on purpose

Change the path to `artefacts/`, with an "e". The folder does not exist.

1. Push with `if-no-files-found: error`. The job fails and names the path.
2. Remove that line and push again. The job is **green**, and the report is missing.

The second result is the dangerous one. You would discover it weeks later, on the day you need the report.

## Common mistakes

| Mistake | What happens |
|---|---|
| Uploading in a different job from the one that made the files | Nothing to upload |
| Only uploading after success | No report for failed runs, when you need it most. Add `if: always()` to the step |
| Uploading the whole project folder | Large, slow, and it may include secrets |
| Two matrix cells that use the same artefact name | With `v4`, the second upload fails. Add the cell's value to the name |

## In real projects

- **Treat the artefact as visible.** Anyone who can read the repository can usually download it. Never include real customer data.
- **Be careful with model files.** A `.joblib` or pickle file can run code when it is loaded. Do not open one from a pull request by someone you do not trust.
- **Set `retention-days`** to keep storage under control. Training runs can produce large files.
- **Compare, do not only show.** A report helps a person who looks at it. A check that fails when recall drops works for everyone. See [Day 70](../../08-monitoring/day-70-quality-gates/).
- **Write the numbers where people look.** On GitHub, text that you append to the file named in `$GITHUB_STEP_SUMMARY` appears on the run page, so nobody needs a download:

```bash
cat artifacts/metrics.json >> "$GITHUB_STEP_SUMMARY"
```

## Check your understanding

<details>
<summary>1. Job A trains a model. Job B wants to test it. Why can B not find the file?</summary>

Each job has its own machine. A must upload the file as an artefact, and B must download it with `actions/download-artifact`. B also needs `needs: A`, so that it waits.
</details>

<details>
<summary>2. You want faster installs. Artefact or cache?</summary>

Cache. If it disappears, the libraries are downloaded again and nothing is lost.
</details>

<details>
<summary>3. The report job is green. Is the model good enough to use?</summary>

You cannot tell. Green means that every command returned exit code 0. The model in this lesson misses almost half of the fraud, and its job is green.
</details>

## Exercises

1. Upload only `metrics.json` and the picture, without the model file.
2. Add a step that fails when recall is below 0.5. Then try 0.6. What should happen to a pull request that lowers recall?
3. Add `if: always()` to the upload step and make the plotting step fail. Which files are in the artefact?

## Summary

A job's machine and its files disappear when the job ends. An artefact keeps the files with the run, so reviewers can see what the change did to the model. Make missing files an error, and remember that green means "it ran", not "it is good".

**Next:** [Day 80](../day-80-repository-secrets/) lets a workflow use a password without showing it to anyone.
