# KV v2 serves data under secret/data/, not secret/.
path "secret/data/mlflow" {
  capabilities = ["read"]
}
