"""Broken on purpose: two of these definitions do not match the data."""

from datetime import timedelta

from feast import Entity, FeatureView, Field, FileSource, ValueType
from feast.types import String

transactions = FileSource(
    path="data/transactions.parquet",
    timestamp_field="event_timestamp",
)

customer = Entity(
    name="customer",
    join_keys=["id"],
    value_type=ValueType.INT64,
)

customer_transaction_features = FeatureView(
    name="customer_transaction_features",
    entities=[customer],
    ttl=timedelta(days=365),
    schema=[
        Field(name="amount", dtype=String),
    ],
    source=transactions,
    online=True,
)
