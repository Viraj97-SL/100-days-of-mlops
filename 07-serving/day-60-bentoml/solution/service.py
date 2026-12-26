"""Serve a model from BentoML's local store."""

import bentoml


@bentoml.service(traffic={"timeout": 10})
class FraudService:
    model_ref = bentoml.models.BentoModel("fraud_detector:latest")

    def __init__(self) -> None:
        self.model = bentoml.sklearn.load_model(self.model_ref)

    @bentoml.api
    def predict(self, amount: float, hour: int, num_tx_past_day: int) -> dict:
        row = [[amount, hour, num_tx_past_day]]
        return {"is_fraud": int(self.model.predict(row)[0])}
