"""Read features back from the online store, as a live service would."""

import json

from feast import FeatureStore

FEATURES = [
    "customer_transaction_features:amount",
    "customer_transaction_features:hour",
    "customer_transaction_features:num_tx_past_day",
]


def main() -> None:
    customers = [{"customer_id": i} for i in range(1, 6)]
    store = FeatureStore(repo_path=".")
    result = store.get_online_features(features=FEATURES, entity_rows=customers)
    with open("online_features.json", "w") as f:
        json.dump(result.to_dict(), f, indent=2)


# Needed: `feast apply` imports every Python file in this folder.
if __name__ == "__main__":
    main()
