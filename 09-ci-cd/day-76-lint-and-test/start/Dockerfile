FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir numpy scikit-learn joblib
COPY src/ src/
# Trained by the workflow just before the build, so metrics.json describes it.
COPY artifacts/model.joblib artifacts/model.joblib
ENTRYPOINT ["python", "-m", "src.predict"]
