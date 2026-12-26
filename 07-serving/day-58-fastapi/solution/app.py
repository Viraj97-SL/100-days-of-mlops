"""Score one transaction with FastAPI, which validates input for us."""

import os

import joblib
from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI(title="Fraud detection")
model = joblib.load(os.getenv("MODEL_PATH", "model.pkl"))


class PredictRequest(BaseModel):
    amount: float = Field(gt=0, description="Transaction amount")
    hour: int = Field(ge=0, le=23, description="Hour of the day")
    num_tx_past_day: int = Field(ge=0, description="Transactions in the past day")


class PredictResponse(BaseModel):
    is_fraud: int


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/predict")
def predict(tx: PredictRequest) -> PredictResponse:
    row = [[tx.amount, tx.hour, tx.num_tx_past_day]]
    return PredictResponse(is_fraud=int(model.predict(row)[0]))
