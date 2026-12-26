"""Join features onto labelled events, as they were at each event's time."""

import sys

import pandas as pd
from feast import FeatureStore

FEATURES = [
    "driver_hourly_stats:conv_rate",
    "driver_hourly_stats:acc_rate",
    "driver_hourly_stats:avg_daily_trips",
]


def main(repo: str, output: str) -> None:
    source = pd.read_parquet(f"{repo}/data/driver_stats.parquet")
    entity_df = source[["driver_id", "event_timestamp"]].tail(20)
    training = FeatureStore(repo_path=repo).get_historical_features(
        entity_df=entity_df, features=FEATURES
    )
    training.to_df().to_parquet(output)


if __name__ == "__main__":
    main(*sys.argv[1:3])
