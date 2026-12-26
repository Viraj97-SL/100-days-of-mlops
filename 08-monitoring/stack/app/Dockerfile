FROM python:3.11-slim
WORKDIR /app
RUN pip install --no-cache-dir flask prometheus-client
COPY metric_emitter.py webhook_sink.py ./
CMD ["python3", "metric_emitter.py"]
