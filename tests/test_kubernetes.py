"""Run Days 85-92 on a real cluster. Set K8S_TESTS=1 to run these.

Needs kubectl pointing at a disposable cluster with Argo Workflows installed.
CI creates one with kind.
"""

import json
import os
import shutil
import subprocess
import time

import pytest
import yaml
from conftest import ROOT, Project

pytestmark = pytest.mark.skipif(
    not os.getenv("K8S_TESTS"), reason="set K8S_TESTS=1 to run"
)
LABS = ROOT / "10-orchestration-k8s"


@pytest.fixture
def cluster(tmp_path):
    return Project(tmp_path)


def solution(pattern):
    (path,) = LABS.glob(f"{pattern}/solution/*.yaml")
    return yaml.safe_load(path.read_text())


def submit(cluster, spec):
    """Create a workflow and return it once it has finished."""
    cluster.write("wf.yaml", yaml.safe_dump(spec))
    created = cluster.run("kubectl", "create", "-f", "wf.yaml", "-o", "name").strip()
    return finished(cluster, created)


def from_template(cluster, name, **parameters):
    arguments = [{"name": k, "value": v} for k, v in parameters.items()]
    spec = {
        "apiVersion": "argoproj.io/v1alpha1",
        "kind": "Workflow",
        "metadata": {"generateName": f"{name}-", "namespace": "argo"},
        "spec": {
            "workflowTemplateRef": {"name": name},
            "arguments": {"parameters": arguments},
        },
    }
    return submit(cluster, spec)


def finished(cluster, name, seconds=240):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        found = json.loads(
            cluster.run("kubectl", "get", "-n", "argo", name, "-o", "json")
        )
        if found.get("status", {}).get("phase") in ("Succeeded", "Failed", "Error"):
            return found
        time.sleep(2)
    raise AssertionError(cluster.run("kubectl", "get", "pods,wf", "-A"))


def phases(workflow):
    return {n["displayName"]: n["phase"] for n in workflow["status"]["nodes"].values()}


def apply(cluster, spec):
    cluster.write("apply.yaml", yaml.safe_dump(spec))
    cluster.run("kubectl", "apply", "-f", "apply.yaml")


def test_day_85_first_workflow(cluster):
    assert submit(cluster, solution("day-85*"))["status"]["phase"] == "Succeeded"


def test_day_86_dag_order(cluster):
    spec = solution("day-86*")
    done = submit(cluster, spec)
    assert done["status"]["phase"] == "Succeeded"
    nodes = {n["displayName"]: n for n in done["status"]["nodes"].values()}
    order = [nodes[n]["startedAt"] for n in ("data-prep", "train", "evaluate")]
    assert order == sorted(order)

    # Put the bug back: evaluate starts at once and finds no model.
    del spec["spec"]["templates"][0]["dag"]["tasks"][2]["dependencies"]
    broken = submit(cluster, spec)
    assert broken["status"]["phase"] == "Failed"
    assert phases(broken)["evaluate"] == "Failed"


def test_day_87_gate(cluster):
    apply(cluster, solution("day-87*"))
    name = "train-and-maybe-register"
    blocked = from_template(cluster, name, min_score="0.99")
    # The workflow is green although nothing was registered.
    assert blocked["status"]["phase"] == "Succeeded"
    assert phases(blocked)["register"] in ("Skipped", "Omitted")

    allowed = from_template(cluster, name, min_score="0.5")
    assert phases(allowed)["register"] == "Succeeded"
    equal = from_template(cluster, name, min_score="0.75")
    assert phases(equal)["register"] == "Succeeded"


def test_day_89_one_bad_value(cluster):
    apply(cluster, solution("day-89*"))
    name = "train-parallel-variants"
    good = from_template(cluster, name, estimators_list='["10","50","100"]')
    assert good["status"]["phase"] == "Succeeded"
    assert phases(good)["pick-best"] == "Succeeded"

    bad = from_template(cluster, name, estimators_list='["10","abc","100"]')
    result = phases(bad)
    assert bad["status"]["phase"] == "Failed"
    # The other branches still finish, but the last step never starts.
    assert result["train(0:10)"] == result["train(2:100)"] == "Succeeded"
    assert result["train(1:abc)"] == "Failed"
    assert "pick-best" not in result


def wait_for_cron(cluster, name, seconds=150):
    label = f"workflows.argoproj.io/cron-workflow={name}"
    get = ("kubectl", "get", "wf", "-n", "argo", "-l", label, "-o", "name")
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if names := cluster.run(*get).split():
            return finished(cluster, names[0])
        time.sleep(3)
    raise AssertionError("no scheduled run")


def test_day_90_cron(cluster):
    cron = solution("day-90*")
    apply(cluster, cron)
    try:
        assert wait_for_cron(cluster, "fraud-retraining")["status"]["phase"] == (
            "Succeeded"
        )
    finally:
        cluster.run("kubectl", "delete", "cronwf", "-n", "argo", "--all")


MLFLOW = """
apiVersion: v1
kind: Namespace
metadata: {name: mlflow}
---
apiVersion: apps/v1
kind: Deployment
metadata: {name: mlflow, namespace: mlflow}
spec:
  selector: {matchLabels: {app: mlflow}}
  template:
    metadata: {labels: {app: mlflow}}
    spec:
      containers:
        - name: mlflow
          image: ghcr.io/mlflow/mlflow:v2.20.0
          command: [mlflow, server, --host, 0.0.0.0, --port, "5000",
                    --backend-store-uri, "sqlite:////tmp/mlflow.db",
                    --artifacts-destination, /tmp/artifacts]
          readinessProbe: {httpGet: {path: /health, port: 5000}}
---
apiVersion: v1
kind: Service
metadata: {name: mlflow, namespace: mlflow}
spec:
  selector: {app: mlflow}
  ports: [{port: 5000}]
"""


def test_day_91_trains_and_registers(cluster):
    cluster.write("mlflow.yaml", MLFLOW)
    cluster.run("kubectl", "apply", "-f", "mlflow.yaml")
    cluster.run(
        *("kubectl", "rollout", "status", "-n", "mlflow", "deploy/mlflow"),
        "--timeout=110s",
    )
    folder = LABS / "day-91-argo-mlflow-pipeline/solution"
    template = yaml.safe_load((folder / "fraud-training-pipeline.yaml").read_text())
    apply(cluster, template)
    done = from_template(cluster, "fraud-training-pipeline")
    assert done["status"]["phase"] == "Succeeded", phases(done)

    service = "http://mlflow.mlflow:5000/api/2.0/mlflow/registered-models/get"
    reply = run_curl(cluster, f"{service}?name=fraud-detector")
    assert '"version": "1"' in reply


def run_curl(cluster, url, ok=True):
    """Call a URL from inside the cluster and return the output.

    Reads the pod's log instead of attaching to it: a fast pod can finish before
    kubectl attaches, and then its output is lost.
    """
    pod = f"curl-{time.time_ns()}"
    curl = ("curl", "-sS", "--max-time", "10", url)
    image = "--image=curlimages/curl"
    cluster.run("kubectl", "run", pod, "--restart=Never", image, "--", *curl)
    deadline = time.monotonic() + 100
    phase = ""
    while phase not in ("Succeeded", "Failed"):
        assert time.monotonic() < deadline, f"{pod} did not finish: {phase}"
        time.sleep(1)
        status = ("-o", "jsonpath={.status.phase}")
        phase = cluster.run("kubectl", "get", "pod", pod, *status).strip()
    output = cluster.run("kubectl", "logs", pod)
    cluster.run("kubectl", "delete", "pod", pod, "--wait=false")
    assert (phase == "Succeeded") is ok, output
    return output


def test_day_92_target_port(cluster):
    folder = LABS / "day-92-k8s-service-targetport/solution"
    cluster.run("kubectl", "apply", "-f", str(folder))
    cluster.run(
        "kubectl", "rollout", "status", "deploy/fraud-detector", "--timeout=100s"
    )
    url = "http://fraud-detector-svc:8080/"
    assert "Welcome to nginx" in run_curl(cluster, url)

    # Put the bug back. The pods stay ready, but the Service stops working.
    service = yaml.safe_load((folder / "service.yaml").read_text())
    service["spec"]["ports"][0]["targetPort"] = 8080
    apply(cluster, service)
    time.sleep(5)
    failure = run_curl(cluster, url, ok=False)
    print("DAY 92 FAILURE:", failure)
    ready = cluster.run("kubectl", "get", "deploy", "fraud-detector")
    assert "2/2" in ready


def test_reader_commands_and_web_page(cluster):
    """The argo commands from Day 87 and the web page from the module's README."""
    if not shutil.which("argo"):
        pytest.skip("argo is not installed")
    template = next(LABS.glob("day-87-*/solution/*.yaml"))
    cluster.run("argo", "lint", "--offline", str(template))
    cluster.run("kubectl", "apply", "-f", str(template))
    name = "workflowtemplate/train-and-maybe-register"
    cluster.run(
        "argo", "submit", "-n", "argo", "--from", name, "-p", "min_score=0.99", "--wait"
    )
    assert "Skipped" in cluster.run(
        "argo", "get", "-n", "argo", "@latest", "-o", "json"
    )

    patch = '[{"op":"replace","path":"/spec/template/spec/containers/0/args",'
    patch += '"value":["server","--auth-mode=server"]}]'
    deployment = ("-n", "argo", "deployment/argo-server")
    cluster.run("kubectl", "patch", *deployment, "--type=json", "-p", patch)
    cluster.run("kubectl", "rollout", "status", *deployment, "--timeout=180s")
    forward = subprocess.Popen(
        ["kubectl", "port-forward", "-n", "argo", "svc/argo-server", "2746:2746"]
    )
    try:
        url = "https://localhost:2746/api/v1/workflows/argo"
        curl = ["curl", "-sSfk", "--retry", "20", "--retry-all-errors"]
        cluster.run(*curl, "--retry-delay", "1", url)
    finally:
        forward.terminate()
        forward.wait()
