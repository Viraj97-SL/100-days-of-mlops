FROM python:3.11-slim

WORKDIR /app
RUN pip install --no-cache-dir flask
COPY app.py .

EXPOSE 8085

# The slim image has no curl, so use Python.
HEALTHCHECK --interval=5s --timeout=3s --start-period=10s --retries=3 \
  CMD ["python3", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8085/health', timeout=2)"]

CMD ["python3", "app.py"]
