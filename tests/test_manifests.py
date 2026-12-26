"""Check the wiring that each Kubernetes and Argo lab was about."""

from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
LABS = ROOT / "10-orchestration-k8s"
SOLUTION_YAML = sorted(
    p for p in ROOT.glob("*/day-*/solution/**/*.y*ml") if "{{" not in str(p)
)
DAYS = sorted(p for p in ROOT.glob("*/day-*") if p.is_dir())


def load(relative: str) -> dict:
    return yaml.safe_load((LABS / relative).read_text())


@pytest.mark.parametrize("path", SOLUTION_YAML, ids=lambda p: p.name)
def test_yaml_parses(path):
    assert all(doc for doc in yaml.safe_load_all(path.read_text()))


@pytest.mark.parametrize("day", DAYS, ids=lambda p: p.name)
def test_day_has_standard_sections(day):
    text = (day / "README.md").read_text()
    for heading in (
        "## What you will learn",
        "## The problem",
        "## Theory",
        "## Step by step",
        "## Check your understanding",
        "## Exercises",
        "## Summary",
    ):
        assert f"\n{heading}\n" in text, heading


def test_day_89_fans_out_then_reduces():
    spec = load("day-89-argo-fan-out/solution/train-parallel-variants.yaml")["spec"]
    main = next(t for t in spec["templates"] if t["name"] == spec["entrypoint"])
    fan_out, fan_in = main["steps"]
    assert fan_out[0]["withParam"] == "{{workflow.parameters.estimators_list}}"
    assert fan_out[0]["arguments"]["parameters"] == [
        {"name": "n_estimators", "value": "{{item}}"}
    ]
    assert fan_in[0]["template"] == "pick-best"


def test_day_90_is_scheduled_without_overlap():
    spec = load("day-90-argo-cronworkflow/solution/fraud-retraining.yaml")["spec"]
    assert spec["schedules"] == ["* * * * *"]
    assert spec["concurrencyPolicy"] == "Forbid"


def test_day_91_references_match_what_they_point_to():
    base = "day-91-argo-mlflow-pipeline/solution"
    template = load(f"{base}/fraud-training-pipeline.yaml")
    cron = load(f"{base}/fraud-retraining.yaml")
    steps = {t["name"]: t for t in template["spec"]["templates"]}

    output = steps["train"]["outputs"]["parameters"][0]["name"]
    register = steps["main"]["steps"][1][0]
    value = register["arguments"]["parameters"][0]["value"]
    assert value == f"{{{{steps.train.outputs.parameters.{output}}}}}"

    for name in ("train", "register"):
        env = {e["name"]: e["value"] for e in steps[name]["script"]["env"]}
        assert "//mlflow.mlflow.svc" in env["MLFLOW_TRACKING_URI"]

    reference = cron["spec"]["workflowSpec"]["workflowTemplateRef"]["name"]
    assert reference == template["metadata"]["name"]


def test_day_92_service_reaches_the_container():
    base = "day-92-k8s-service-targetport/solution"
    service = load(f"{base}/service.yaml")["spec"]
    pod = load(f"{base}/deployment.yaml")["spec"]["template"]
    ports = {p["containerPort"] for c in pod["spec"]["containers"] for p in c["ports"]}
    assert service["ports"][0]["targetPort"] in ports
    assert service["selector"].items() <= pod["metadata"]["labels"].items()
