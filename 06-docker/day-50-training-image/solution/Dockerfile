FROM python:3.11-slim

WORKDIR /app

# Installed before the code, so a code change does not reinstall everything.
RUN pip install --no-cache-dir scikit-learn pandas numpy joblib

COPY train.py .

CMD ["python3", "train.py"]
