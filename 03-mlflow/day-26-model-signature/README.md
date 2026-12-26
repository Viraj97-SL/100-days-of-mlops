# Day 26: Log a Model with a Signature and Validate Inputs

**Time:** 35 minutes · **Tools:** MLflow, scikit-learn, pandas

## What you will learn

- Why a wrong answer is worse than an error
- What a model signature is, and what MLflow checks with it
- What a signature does **not** check
- Why whole numbers cause trouble
- Why some model files are dangerous to open

## The problem

The fraud model expects two columns: `amount` and `num_txn` (how many payments the customer made recently). Another team calls it from their system. One day they rename a column, forget one, or send the amount as text.

Two things can happen. The model may crash with a confusing message from deep inside a library. Or, worse, it may **answer anyway**, and the answer is nonsense. Nobody notices until the fraud losses go up.

The team decides that every model must carry a description of the input it expects, and must refuse anything else. Your job is to add that when the model is logged.

You are done when a correct request gets a prediction, and a request without `num_txn` gets a clear refusal.

## Theory

### Silent failure

A model does arithmetic on numbers. It does not know that the first number is an amount in pounds. If you swap two columns, the arithmetic still works, and the result is still a 0 or a 1.

You can see this with the champion from [Day 25](../day-25-model-registry/), which has no protection. Give it one row, and then the same row with the columns in another order. (The numbers are already scaled, as this model expects.) Save this as `swapped.py`:

```python
import mlflow
import pandas as pd

model = mlflow.pyfunc.load_model("models:/fraud-detector@champion")
row = pd.DataFrame({"amount": [2.0], "hour": [0.1], "num_tx_past_day": [-1.0]})
print("right order:", model.predict(row))
print("wrong order:", model.predict(row[["num_tx_past_day", "hour", "amount"]]))
```

```text
right order: [1]
wrong order: [0]
```

No error, no warning, and the opposite answer. An error would have been much cheaper: you see it, you fix it, and nobody is harmed.

### The signature is a contract

A **signature** is a description of a model's input and output that is saved with the model:

```text
inputs:
  ['amount': double (required), 'num_txn': long (required)]
```

Each input column has a name, a type and a note on whether it is required. The list of columns is called the **schema**.

| Type | Meaning | Also called |
|---|---|---|
| `double` | A number with decimals | `float64` |
| `long` | A whole number | `int64` |
| `string` | Text | |

It works like the shape of a plug. A plug that does not fit the socket cannot be pushed in, so the mistake is stopped before any current flows.

### Who checks it, and when

```mermaid
flowchart LR
  Q["Request"] --> C{"Does it match the signature?"}
  C -->|"yes"| M["Model predicts"]
  C -->|"no"| E["Error that names the problem"]
```

The check happens when the model is loaded through `mlflow.pyfunc`, the common wrapper from Day 25. This is also what MLflow's own web server uses on [Day 30](../day-30-serve-and-monitor/). If you load the model with `mlflow.sklearn.load_model`, you get the plain scikit-learn model back, and **nobody checks the signature**.

### What a signature cannot see

It checks names and types. It does not check **meaning**. An amount of `-5` is a perfectly good `double`. So is an amount in yen where you expected pounds.

### Learning the schema from data

You do not write the signature by hand. `infer_signature` looks at example data and works it out. This is convenient, and it has a weakness: the contract is only as good as the example. If your sample contains no missing values, the contract says that there are none.

### Why whole numbers cause trouble

In pandas, an ordinary whole-number column cannot hold "missing". As soon as one value is missing, pandas turns the whole column into decimals: `3` becomes `3.0`, and the gap becomes `NaN`. If the signature says `long`, that column no longer fits, and MLflow refuses every row in it.

If a value could ever be missing, make the column a decimal type **before** you create the signature.

### Model files that run code

Python's classic way of saving an object is called **pickle**. It is flexible because a pickle file can contain instructions such as "call this function". Loading the file carries them out. Whoever made the file can therefore make your computer do anything.

Try it, it is harmless. Save this as `surprise.py`:

```python
import pickle


class Surprise:
    def __reduce__(self):
        return (print, ("this ran while the file was being loaded",))


data = pickle.dumps(Surprise())
pickle.loads(data)
```

```bash
python surprise.py
```

`pickle.loads` was only asked to load data, and it ran `print`. An attacker would choose something other than `print`.

A newer format, **skops**, stores data without hidden instructions and refuses unknown types. The version of MLflow I used for these pages saves scikit-learn models as skops by default. The older version in the lab used pickle and printed a warning about it.

## Step by step

Your [Day 20 server](../day-20-mlflow-server/) must be running, and [`MLFLOW_TRACKING_URI`](../README.md#every-time-you-open-a-new-terminal) must be set.

### 1. Train on named columns

```python
X = pd.DataFrame({"amount": [10.0, 25.5, 900.0, 1200.0], "num_txn": [1, 2, 9, 12]})
y = [0, 0, 1, 1]
model = LogisticRegression(max_iter=1000).fit(X, y)
```

A **DataFrame** is a pandas table with named columns. The names matter, because they end up in the signature. A plain array of numbers has none.

### 2. Create the signature

```python
signature = infer_signature(X, model.predict(X))
```

The first argument is an example of the input, the second an example of the output.

### 3. Log it with the model

```python
mlflow.sklearn.log_model(model, name="model", signature=signature, input_example=X)
```

`input_example` stores the sample rows beside the model. A colleague can open the file and see what a request looks like.

The full file is [`solution/log_with_signature.py`](solution/log_with_signature.py).

```bash
python "$REPO/03-mlflow/day-26-model-signature/solution/log_with_signature.py"
```

Expect a long hint about integer columns. It is the whole-number problem from the theory section.

### 4. Send good and bad requests

Save this as `requests_test.py`:

```python
import mlflow
import pandas as pd

experiment = mlflow.get_experiment_by_name("fraud-signature")
ids = [experiment.experiment_id]
newest = mlflow.search_logged_models(ids, output_format="list")[0]
model = mlflow.pyfunc.load_model(newest.model_uri)
print(model.metadata.signature)

good = pd.DataFrame({"amount": [20.0], "num_txn": [3]})
requests = {
    "correct": good,
    "missing column": good[["amount"]],
    "columns swapped": good[["num_txn", "amount"]],
    "amount as text": good.assign(amount="20"),
    "missing value": good.assign(num_txn=float("nan")),
    "negative amount": good.assign(amount=-5.0),
}
for label, request in requests.items():
    try:
        print(label, "->", model.predict(request))
    except mlflow.exceptions.MlflowException as error:
        print(label, "-> REJECTED:", str(error).split("Error: ")[-1][:90])
```

`good.assign(...)` returns a copy of the table with one column changed.

```bash
python requests_test.py
```

The results I got, together with two more that I tried:

| Request | Result |
|---|---|
| Correct | Prediction |
| `num_txn` missing | Rejected: `Model is missing inputs ['num_txn'].` |
| Columns swapped | Prediction. MLflow puts them back in order by name |
| Extra column | Prediction. The column is ignored, with a warning |
| Amount as text, `"20"` | Rejected: `Can not safely convert str to float64.` |
| `num_txn` is `NaN` | Rejected: `Can not safely convert float64 to int64.` |
| Amount as a whole number, `20` | Rejected: `Can not safely convert int64 to float64.` |
| Amount of `-5.0` | **Prediction** |

Compare "columns swapped" with the unprotected model at the start of this lesson. The names in the signature turned a silent wrong answer into a correct one.

The row about whole numbers surprises many people. Very large whole numbers cannot be stored exactly as decimals, so MLflow refuses to guess. Convert the column yourself with `.astype("float64")`.

The [tests](../../tests/test_mlflow.py) check the correct request and the missing column.

## What went wrong for me

Nothing failed, but the script printed several warnings, and at first I could not tell whether it had worked. They were worth reading one at a time:

- **Integer columns cannot hold missing values.** See the theory section above.
- **`artifact_path` is deprecated.** The code I pasted in used an old argument name. The solution uses `name` instead.
- **Pickle files can run code when loaded.** Only load models from people you trust.

A warning means "this worked, but". Read each one once and decide whether it applies to you.

## Break it on purpose

The skops format is strict. Try to save a model made of decision trees. Save this as `forest.py`:

```python
import mlflow
import mlflow.sklearn
from sklearn.ensemble import RandomForestClassifier

model = RandomForestClassifier(n_estimators=5).fit([[0.0], [1.0]], [0, 1])
mlflow.set_experiment("fraud-signature")
with mlflow.start_run():
    mlflow.sklearn.log_model(model, name="model")
```

With MLflow 3.19 and scikit-learn 1.10, I got:

```text
mlflow.exceptions.MlflowException: The saved sklearn model references untrusted types. If you are sure loading these types is safe, set the 'skops_trusted_types' parameter when calling 'log_model' or 'save_model' to the list of trusted types. Root error: Untrusted types found in the file: ['sklearn.tree._tree.Tree'].
```

You trained this model yourself, so you may trust that type. Add `skops_trusted_types=["sklearn.tree._tree.Tree"]` to `log_model`, and it works. Add only the types that the message names and that you understand.

## Common mistakes

| Mistake | Result | Fix |
|---|---|---|
| Creating the signature from a plain array | No column names to check | Use a DataFrame |
| Loading with `mlflow.sklearn.load_model` and expecting checks | No checks | Load with `mlflow.pyfunc.load_model` |
| Using a small, perfect sample | Real data is rejected | Use realistic data, including missing values |
| Believing that a signature makes the input correct | `-5` passes | Add range checks |

## In real projects

- **Add checks on meaning before the model.** An amount must be above zero, an hour between 0 and 23. [Module 5](../../05-features-secrets-data-quality/) covers data quality tools.
- **Treat a signature change as a breaking change.** Removing or renaming a column breaks everyone who calls the model. Tell them first.
- **Check `input_example` for personal data.** It is saved with the model, and everyone who can read the model can read it.
- **Load models only from places you control.** This is true for every format, and vital for pickle.

## Check your understanding

<details>
<summary>1. Why is a rejected request better than a wrong prediction?</summary>

A rejection is visible, and it names the cause. A wrong prediction looks like a normal one, so it can cause harm for weeks.
</details>

<details>
<summary>2. A request with an amount of 999999999 gets a prediction. Is the signature broken?</summary>

No. The name and the type are right. Whether the value makes sense needs a separate check.
</details>

<details>
<summary>3. <code>num_txn</code> is sometimes empty in real data. What do you change?</summary>

Convert the column to `float64` before you call `infer_signature`. The model must also be able to handle missing values, for example with an imputation step.
</details>

## Exercises

1. Change `num_txn` to `float64` in a copy of the script. Send `NaN` again. Who complains this time, MLflow or scikit-learn?
2. Write a function `check(request)` that rejects amounts below zero, and call it before `predict`.
3. Open the `MLmodel` file of your logged model and find the signature.

## Summary

A signature is a contract about column names and types, saved with the model and enforced by `pyfunc`. It turns silent mistakes into clear errors, but it does not understand meaning. Create it from realistic data, and never load a pickle file from someone you do not trust.

**Next:** [Day 27](../day-27-registry-preprocessing/) shows how correct columns can still give a wrong answer.
