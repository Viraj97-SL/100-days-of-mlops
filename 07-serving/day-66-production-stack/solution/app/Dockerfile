FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY train_model.py app.py ./
RUN python3 train_model.py
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--threads", "4", "app:app"]
