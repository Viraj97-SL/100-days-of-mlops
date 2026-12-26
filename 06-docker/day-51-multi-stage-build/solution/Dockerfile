# Stage 1: train the model. Nothing here ships unless it is copied out.
FROM python:3.11-slim AS builder
WORKDIR /app
COPY requirements-model.txt .
RUN pip install --no-cache-dir -r requirements-model.txt pandas
COPY train_model.py .
RUN python3 train_model.py

# Stage 2: serve it, with the same library versions that trained it.
FROM python:3.11-slim
WORKDIR /app
COPY requirements-model.txt .
RUN pip install --no-cache-dir -r requirements-model.txt flask
COPY --from=builder /app/model.pkl .
COPY serve.py .
EXPOSE 8080
CMD ["python3", "serve.py"]
