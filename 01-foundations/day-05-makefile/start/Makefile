# Practice Makefile with two mistakes in it

setup:
    python3 -m venv mlops-venv
    mlops-venv/bin/pip install -r requirements.txt

data:
    python src/data/process_data.py

train:
    python src/models/train.py

test:
    pytest tests/

clean:
    find . -type d -name "__pycache__" -exec rm -rf {} +
    rm -rf .pytest_cache
    rm -rf models/*

all: setup train test
