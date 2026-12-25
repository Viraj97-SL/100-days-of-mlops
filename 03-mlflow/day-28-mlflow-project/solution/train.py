"""Small trainer used to show that every project parameter arrives."""

import argparse

import mlflow
from sklearn.datasets import make_classification
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split

parser = argparse.ArgumentParser()
parser.add_argument("--n_estimators", type=int, required=True)
parser.add_argument("--max_depth", type=int, required=True)
parser.add_argument("--test_size", type=float, required=True)
parser.add_argument("--random_seed", type=int, required=True)
args = parser.parse_args()

X, y = make_classification(n_samples=200, random_state=args.random_seed)
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=args.test_size, random_state=args.random_seed
)
model = RandomForestClassifier(
    n_estimators=args.n_estimators,
    max_depth=args.max_depth,
    random_state=args.random_seed,
).fit(X_train, y_train)

# `mlflow run` has already logged the parameters on this run.
with mlflow.start_run():
    mlflow.log_metric("accuracy", model.score(X_test, y_test))
