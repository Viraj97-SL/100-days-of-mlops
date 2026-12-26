# Day 27: Load Model from Registry with Custom Preprocessing

**Time:** 40 minutes · **Tools:** MLflow, pandas, NumPy, scikit-learn

## What you will learn

- What preprocessing and scaling are, and why models need them
- How to wrap a model with your own code (`pyfunc`)
- What training/serving skew is
- Why the same payment can get two different answers, and how to prevent it

## The problem

The registry holds the `champion` fraud model from [Day 25](../day-25-model-registry/). It was trained on **scaled** numbers, not on raw amounts and hours. The file that arrives every night, `data/inputs.csv`, holds ten raw payments.

If you give raw numbers to a model that learned from scaled ones, you get nonsense without an error. So something must scale the data first. You need a small batch program that:

1. loads the champion from the registry
2. scales the ten payments
3. writes them to `predictions.csv` with a new column, `prediction`

The lab's task ends there. This lesson goes one step further, because the way the lab scales the data hides a serious flaw.

## Theory

### Preprocessing

**Preprocessing** is everything you do to data between receiving it and giving it to the model: filling gaps, turning words into numbers, scaling.

### Scaling

Our payments have an `amount` in the thousands and an `hour` from 0 to 23. To many kinds of model, the bigger numbers look more important, only because they are bigger. **Scaling** puts all columns on a similar footing.

The most common method is called **standard scaling**:

```text
scaled = (value - mean) / standard deviation
```

- The **mean** is the average.
- The **standard deviation** says how spread out the values are. Small means that they are close together.

The result reads as "how unusual is this value?". `0` is average, `+2` is far above average, `-1` is somewhat below.

### Average compared with what?

This is the question on which the whole lesson turns. "Tall" means one thing in a primary school and another in a basketball team. A scaled value makes sense only if you know which group it was compared with.

The model learned with the average of the **training data**. For the model, "+2" means "far above the payments I was trained on". When you use the model later, you must compare with **that same group**.

### Training/serving skew

**Serving** means using a trained model to answer real requests. If data is prepared one way in training and another way in serving, you have **training/serving skew**. The model gets numbers that look right and mean something else.

It is one of the most common faults in machine learning systems. It is hard to find, because nothing crashes. It often appears because two teams write the preparation twice, in two programs.

### Wrapping a model

MLflow lets you put your own code around any model. You write a class with a `predict` method, based on `mlflow.pyfunc.PythonModel`:

```mermaid
flowchart LR
  A["Raw payment"] --> B["Wrapper: scale"] --> C["Inner model"] --> D["Prediction"]
```

This is a **wrapper**. From outside it looks like a model. Inside, it prepares the data and passes it on. **pyfunc** ("Python function") is the name of this common shape.

## Step by step

Your [Day 20 server](../day-20-mlflow-server/) must be running, [`MLFLOW_TRACKING_URI`](../README.md#every-time-you-open-a-new-terminal) must be set, and `fraud-detector` must have a champion ([Day 25, steps 1 and 2](../day-25-model-registry/#step-by-step)). Work in `~/mlflow-lab`.

### 1. The wrapper

From [`solution/predict_with_preprocessing.py`](solution/predict_with_preprocessing.py):

```python
class ScaledPredictor(mlflow.pyfunc.PythonModel):
    def __init__(self, inner_model, mean, std):
        self.model = inner_model
        self.mean = mean
        self.std = std

    def predict(self, context, model_input, params=None):
        X = np.asarray(model_input, dtype=float)
        return self.model.predict((X - self.mean) / self.std)
```

- `__init__` runs once, when the wrapper is created. It remembers the model and the two scaling values for each column.
- `predict` has the arguments that MLflow expects. `context` gives access to files saved with the model. We do not need it, so we pass `None`.
- `np.asarray` turns the table into plain numbers, so the formula works on all columns at once.

### 2. Load the model and the data

```python
inner_model = mlflow.pyfunc.load_model("models:/fraud-detector@champion")
inputs = pd.read_csv(INPUT_CSV)
```

There is no version number. Whoever is champion tonight will be used.

### 3. Calculate the scaling values, as in the lab

```python
mean = inputs.to_numpy().mean(axis=0)
std = inputs.to_numpy().std(axis=0)
std[std == 0] = 1.0
```

`axis=0` means "for each column". The last line avoids dividing by zero when all values in a column are the same.

Read these lines once more and ask the question from the theory section: average compared with what? We will come back to it.

### 4. Predict and save

```python
predictor = ScaledPredictor(inner_model, mean, std)
inputs["prediction"] = predictor.predict(None, inputs.to_numpy())
inputs.to_csv(OUTPUT_CSV, index=False)
```

`index=False` leaves out pandas' own row numbers.

### 5. Run it

```bash
python "$REPO/03-mlflow/day-27-registry-preprocessing/solution/predict_with_preprocessing.py"
cat predictions.csv
```

```text
amount,hour,num_tx_past_day,prediction
1047.19,11,9,0
1194.67,21,1,0
3257.09,10,4,1
368.57,14,1,0
2400.8,1,7,1
```

These are the first of ten rows. The lab would give full marks for this.

## The flaw: the same payment, two answers

Create two batches. The **first row is identical**: a payment of 1500 at 12 o'clock. Only the neighbours differ.

```bash
cat > small.csv <<'CSV'
amount,hour,num_tx_past_day
1500.0,12,5
50.0,9,4
120.0,15,6
300.0,13,5
CSV
cat > large.csv <<'CSV'
amount,hour,num_tx_past_day
1500.0,12,5
3200.0,9,4
3600.0,15,6
3900.0,13,5
CSV
```

`cat > file <<'CSV'` writes the following lines to a file, up to the closing `CSV`. The script reads its file names from two variables, so you can score both:

```bash
SCRIPT="$REPO/03-mlflow/day-27-registry-preprocessing/solution/predict_with_preprocessing.py"
INPUT_CSV=small.csv OUTPUT_CSV=small-out.csv python "$SCRIPT"
INPUT_CSV=large.csv OUTPUT_CSV=large-out.csv python "$SCRIPT"
head -2 small-out.csv large-out.csv
```

```text
==> small-out.csv <==
amount,hour,num_tx_past_day,prediction
1500.0,12,5,1

==> large-out.csv <==
amount,hour,num_tx_past_day,prediction
1500.0,12,5,0
```

The same payment is **fraud** in one file and **fine** in the other. Here is why:

| Batch | Mean amount | 1500 after scaling | The model hears |
|---|---|---|---|
| `small.csv` | 492.50 | +1.71 | "Far above average" |
| `large.csv` | 3050.00 | -1.67 | "Far below average" |
| Training data | 2032.94 | -0.48 | "A little below average" |

Only the last row is right, because the model learned with the training average. The scaling values must not come from the batch.

Imagine explaining this to a customer: "Your card was blocked because the other people who paid tonight bought cheap things."

The [test](../../tests/test_mlflow.py) for this day keeps a smaller version on record: a transaction of 100 changes its answer between the batches 100, 10, 20 and 100, 900, 950.

There is an extreme case too. In a batch of **one** payment, the mean is the payment itself. Every scaled value is 0, so every single payment looks perfectly average.

### The fix: keep the scaler with the model

Calculate the scaling values **once**, from the training data, and store them with the model. scikit-learn has a tool for exactly this: a **Pipeline**, which chains steps into one object. Save this as `pipeline.py`:

```python
import mlflow
import mlflow.sklearn
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

FEATURES = ["amount", "hour", "num_tx_past_day"]
train = pd.read_csv("data/train.csv")

model = make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced"))
model.fit(train[FEATURES], train["is_fraud"])

mlflow.set_experiment("fraud-pipeline")
with mlflow.start_run():
    info = mlflow.sklearn.log_model(model, name="model")

loaded = mlflow.pyfunc.load_model(info.model_uri)
for name in ("small.csv", "large.csv"):
    print(name, loaded.predict(pd.read_csv(name))[0])
```

```bash
python pipeline.py
```

```text
small.csv 0
large.csv 0
```

`fit` calculates the mean and the spread from the training data and remembers them. `predict` reuses them and never recalculates. Now the payment gets one answer, whoever its neighbours are. The caller sends raw numbers and does not need to know that scaling exists.

## What went wrong for me

My script stopped with an error:

```text
NameError: name 'wrapper' is not defined
```

```diff
-df['prediction'] = wrapper.predict(context=None, model_input=df)
+inputs['prediction'] = predictor.predict(None, inputs.values)
```

The script had already created an object called `predictor`. The code I pasted in called it `wrapper`. It also read the CSV file a second time into `df`, although the script already had the data in `inputs`.

I learned to read the code around a gap before filling it. The data and the predictor were both there, under other names.

I did not notice the scaling flaw while doing the lab. I found it afterwards, by testing one payment in two batches. The visible error took two minutes. The invisible one would have reached production.

## Common mistakes

| Mistake | Result | Fix |
|---|---|---|
| Scaling values taken from the batch | The same payment gets different answers | Take them from the training data |
| Calling `fit_transform` on new data | The same fault, in scikit-learn | `fit` on training data, then only `transform` |
| No scaling at all when serving | Nonsense without an error | Put the scaler in the pipeline |
| Scaling twice, in the caller and in the model | Nonsense without an error | One place only: the model |

## In real projects

- **Register the pipeline, not the bare model.** Preparation and model then always travel together, and a rollback brings back both.
- **Use a wrapper for steps that scikit-learn cannot express**, such as business rules. Store its values with the model, not in the calling program.
- **Test for it.** Score one fixed payment alone, then in the middle of a large batch. The answers must be the same. This test takes a minute to write.
- **Watch the inputs over time.** If real payments drift away from the training data, correct scaling does not help, and you need to retrain. [Module 8](../../08-monitoring/) covers this.

## Check your understanding

<details>
<summary>1. Why is the training average used for a payment that arrives a year later?</summary>

The model learned what "high" and "low" mean relative to that average. With another average, the same scaled number would mean something else.
</details>

<details>
<summary>2. A colleague says that the lab's script is fine, because all batches are large. Do you agree?</summary>

Not fully. Large batches make the effect smaller, because their averages are similar. But a batch from a holiday or from another country will still have another average, and the answers will shift.
</details>

<details>
<summary>3. What does a signature from Day 26 do against this fault?</summary>

Nothing. All names and types are correct. The meaning of the numbers is wrong, and a signature cannot see meaning.
</details>

## Exercises

1. Make a batch with one payment of 3900 and run the lab's script. Then change the amount to 5. What do you notice?
2. Repair `ScaledPredictor` without a pipeline: in a copy of the script, calculate `mean` and `std` from `data/train.csv`. Check that both batches agree.
3. Log your repaired wrapper with `mlflow.pyfunc.log_model(name="model", python_model=predictor)`. What makes this harder than logging the pipeline?

## Summary

Models often need prepared data, and the preparation must be the same in training and in serving. A wrapper can add it, but the values it uses must come from the training data. The simplest safe choice is a pipeline that contains both steps. If one payment can get two answers, look at the scaling first.

**Next:** [Day 28](../day-28-mlflow-project/) packs a training script so that others can repeat it.
