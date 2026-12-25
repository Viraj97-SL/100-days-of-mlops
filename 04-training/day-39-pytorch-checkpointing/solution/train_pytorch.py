"""Train on whatever hardware is available, and resume from checkpoints."""

import argparse
from pathlib import Path

import mlflow
import numpy as np
import pandas as pd
import torch
from torch import nn

FEATURES = ["amount", "hour", "num_tx_past_day"]
EPOCHS = 30
CHECKPOINTS = Path("checkpoints")


class FraudNet(nn.Module):
    def __init__(self):
        super().__init__()
        self.fc1 = nn.Linear(len(FEATURES), 8)
        self.fc2 = nn.Linear(8, 2)

    def forward(self, x):
        return self.fc2(torch.relu(self.fc1(x)))


def main(resume: str | None) -> None:
    torch.manual_seed(42)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    df = pd.read_csv("data/train.csv")
    X = torch.from_numpy(df[FEATURES].to_numpy(dtype=np.float32)).to(device)
    y = torch.from_numpy(df["is_fraud"].to_numpy(dtype=np.int64)).to(device)

    model = FraudNet().to(device)
    optimizer = torch.optim.SGD(model.parameters(), lr=0.01)
    loss_fn = nn.CrossEntropyLoss()

    first_epoch = 0
    if resume:
        state = torch.load(resume, map_location=device, weights_only=True)
        model.load_state_dict(state["model_state_dict"])
        optimizer.load_state_dict(state["optimizer_state_dict"])
        first_epoch = state["epoch"] + 1

    CHECKPOINTS.mkdir(exist_ok=True)
    mlflow.set_experiment("pytorch-training")
    with mlflow.start_run(run_name="fraud-mlp"):
        mlflow.log_param("device", device.type)
        for epoch in range(first_epoch, EPOCHS):
            loss = loss_fn(model(X), y)
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            if epoch % 10 == 0:
                torch.save(
                    {
                        "epoch": epoch,
                        "model_state_dict": model.state_dict(),
                        "optimizer_state_dict": optimizer.state_dict(),
                        "loss": loss.item(),
                    },
                    CHECKPOINTS / f"ckpt_epoch_{epoch}.pt",
                )
        mlflow.log_metric("final_loss", loss.item())

    Path("models").mkdir(exist_ok=True)
    torch.save(model.state_dict(), "models/fraud_model.pt")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--resume", help="checkpoint file to continue from")
    main(parser.parse_args().resume)
