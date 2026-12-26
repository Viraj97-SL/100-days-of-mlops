"""Score one payment. Usage: python -m src.predict AMOUNT HOUR RECENT_PAYMENTS"""

import sys

import joblib

from src.train import ARTIFACTS


def main():
    model = joblib.load(ARTIFACTS / "model.joblib")
    payment = [float(value) for value in sys.argv[1:4]]
    print("fraud" if model.predict([payment])[0] else "genuine")


if __name__ == "__main__":
    main()
