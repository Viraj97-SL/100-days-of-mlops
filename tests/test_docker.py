"""Build and run the Docker solutions. Set DOCKER_TESTS=1 to run these."""

import base64
import json
import os
import shutil
import time
import urllib.error
import urllib.parse
import urllib.request

import pytest
from conftest import ENV, ROOT, Project

pytestmark = pytest.mark.skipif(
    not os.getenv("DOCKER_TESTS"), reason="set DOCKER_TESTS=1 to run"
)
FRAUD = {"amount": 3200, "hour": 23, "num_tx_past_day": 5}


def http(url, payload=None, headers=None):
    """Return (status, body text)."""
    data = json.dumps(payload).encode() if payload is not None else None
    headers = {"Content-Type": "application/json", **(headers or {})}
    request = urllib.request.Request(url, data=data, headers=headers)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(request, timeout=5) as reply:
            return reply.status, reply.read().decode()
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode()
    except (urllib.error.URLError, ConnectionError, TimeoutError):
        return 0, ""


def wait_for(check, seconds=60):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if value := check():
            return value
        time.sleep(1)
    raise AssertionError("timed out")


@pytest.fixture
def docker(tmp_path):
    """Runs commands, and removes the containers it started."""
    project = Project(tmp_path)
    started = []

    def run(name, *args):
        started.append(name)
        return project.run("docker", "run", "-d", "--name", name, *args)

    project.start = run
    yield project
    for name in started:
        project.run("docker", "rm", "-f", "-v", name)


@pytest.fixture
def registry(docker):
    docker.start("test-registry", "-p", "5555:5000", "registry:2")
    wait_for(lambda: http("http://localhost:5555/v2/")[0] == 200)
    return "http://localhost:5555/v2"


def lab(name):
    (folder,) = ROOT.glob(f"0*/{name}/solution")
    return str(folder)


def test_day_50_training_image(docker):
    docker.run("docker", "build", "-t", "ml-trainer:v1", lab("day-50-training-image"))
    output = docker.run("docker", "run", "--rm", "ml-trainer:v1")
    assert "training accuracy" in output


def test_day_51_runtime_image_has_no_training_code(docker):
    image = "ml-serve:v1"
    docker.run("docker", "build", "-t", image, lab("day-51-multi-stage-build"))
    assert docker.run("docker", "run", "--rm", image, "ls").split() == [
        "model.pkl",
        "requirements-model.txt",
        "serve.py",
    ]
    docker.run(
        "docker", "run", "--rm", image, "python3", "-c", "import pandas", ok=False
    )
    docker.start("test-serve", "-p", "8090:8080", image)
    wait_for(lambda: http("http://localhost:8090/health")[0] == 200)
    assert json.loads(http("http://localhost:8090/predict", FRAUD)[1]) == {
        "is_fraud": 1
    }


def test_day_53_cpu_image(docker):
    try:
        urllib.request.urlopen(
            "https://download.pytorch.org/whl/cpu/torch/", timeout=10
        )
    except OSError:
        pytest.skip("download.pytorch.org is not reachable")
    docker.run(
        "docker", "build", "-t", "dl-trainer:v1", lab("day-53-pytorch-cpu-image")
    )
    assert "cuda? False" in docker.run("docker", "run", "--rm", "dl-trainer:v1")


@pytest.mark.parametrize("name", ["day-52-compose-dev-stack", "day-61-portainer"])
def test_compose_files_are_valid(docker, name):
    docker.run("docker", "compose", "-f", f"{lab(name)}/docker-compose.yml", "config")


def test_day_54_push(docker, registry):
    shutil.copytree(lab("day-50-training-image"), docker.path / "image")
    docker.run("bash", f"{lab('day-54-push-to-registry')}/push.sh", "image")
    assert json.loads(http(f"{registry}/fraud-detector/tags/list")[1])["tags"] == ["v1"]


def test_day_55_reports_healthy_then_unhealthy(docker):
    docker.run("docker", "build", "-t", "ml-health:v1", lab("day-55-healthcheck"))
    docker.start("test-health", "ml-health:v1")

    def status():
        template = "{{.State.Health.Status}}"
        return docker.run("docker", "inspect", "-f", template, "test-health").strip()

    wait_for(lambda: status() == "healthy")
    # Move the server to another port. It still runs, but nobody can reach it.
    docker.run("docker", "exec", "test-health", "sed", "-i", "s/8085/9999/", "app.py")
    docker.run("docker", "restart", "test-health")
    wait_for(lambda: status() == "unhealthy")


def test_day_56_tags_with_the_commit_and_refuses_dirty_code(docker, registry):
    shutil.copytree(lab("day-55-healthcheck"), docker.path / "app")
    docker.write(
        "app/test_app.py",
        "from app import app\n\n\ndef test_health():\n"
        '    assert app.test_client().get("/health").status_code == 200\n',
    )
    docker.write("app/.gitignore", "__pycache__/\n.pytest_cache/\n")
    git = ("git", "-C", "app")
    docker.run(*git, "init", "-q")
    docker.run(*git, "add", ".")
    docker.run(*git, "commit", "-qm", "first")
    sha = docker.run(*git, "rev-parse", "--short", "HEAD").strip()

    script = f"{lab('day-56-git-sha-tagging')}/build.sh"
    docker.run("bash", script, "app")
    assert json.loads(http(f"{registry}/ml-ci-app/tags/list")[1])["tags"] == [sha]

    docker.write("app/app.py", "changed = True\n")
    assert "Uncommitted changes" in docker.run("bash", script, "app", ok=False)


def test_days_45_and_49_vault(docker, monkeypatch):
    docker.start(
        "test-vault",
        "-p",
        "8200:8200",
        "-e",
        "VAULT_DEV_ROOT_TOKEN_ID=root",
        "-v",
        f"{lab('day-45-vault-approle')}:/lab:ro",
        "hashicorp/vault",
    )
    api = "http://localhost:8200/v1"
    root = {"X-Vault-Token": "root"}
    wait_for(lambda: http(f"{api}/sys/health")[0] == 200)

    def vault(*args):
        env = ["-e", "VAULT_ADDR=http://127.0.0.1:8200", "-e", "VAULT_TOKEN=root"]
        return docker.run("docker", "exec", *env, "test-vault", *args)

    script = f"{lab('day-49-secrets-quality-capstone')}/read-mlflow-password.sh"
    monkeypatch.setitem(ENV, "VAULT_ADDR", "http://localhost:8200")
    monkeypatch.setitem(ENV, "NO_PROXY", "localhost")
    monkeypatch.setitem(ENV, "VAULT_TOKEN", "root")
    assert "HTTP 404" in docker.run("bash", script, ok=False)

    vault("vault", "kv", "put", "secret/mlflow", "mlflow_password=example")
    vault("vault", "kv", "put", "secret/other", "key=value")
    for _ in range(2):  # safe to repeat
        vault("sh", "/lab/setup-approle.sh")

    role = f"{api}/auth/approle/role/mlflow"
    role_id = json.loads(http(f"{role}/role-id", headers=root)[1])["data"]["role_id"]
    secret = json.loads(http(f"{role}/secret-id", {}, root)[1])["data"]["secret_id"]

    def login():
        body = {"role_id": role_id, "secret_id": secret}
        return json.loads(http(f"{api}/auth/approle/login", body)[1])["auth"]

    token = login()["client_token"]
    monkeypatch.setitem(ENV, "VAULT_TOKEN", token)
    assert docker.run("bash", script) == "example"
    other = http(f"{api}/secret/data/other", headers={"X-Vault-Token": token})
    assert other[0] == 403

    # Vault accepts a policy name that does not exist. Login works, reads fail.
    vault("vault", "write", "auth/approle/role/mlflow", "token_policies=mlflow_reader")
    monkeypatch.setitem(ENV, "VAULT_TOKEN", login()["client_token"])
    assert "HTTP 403" in docker.run("bash", script, ok=False)


def compose(docker, name):
    path = docker.path / "stack"
    shutil.copytree(lab(name), path)
    return ("docker", "compose", "-f", str(path / "docker-compose.yml"))


def test_day_64_gateway_routes_to_each_service(docker):
    command = compose(docker, "day-64-api-gateway")
    try:
        docker.run(*command, "up", "-d", "--build")
        for name in ("fraud", "churn", "recommend"):
            url = f"http://localhost:8085/{name}/predict"
            reply = wait_for(lambda url=url: http(url, {})[1].startswith("{") and url)
            assert json.loads(http(reply, {})[1]) == {"service": name}
    finally:
        docker.run(*command, "down", "-v")


def test_day_66_whole_stack(docker, monkeypatch):
    monkeypatch.setitem(ENV, "GRAFANA_PASSWORD", "example")
    monkeypatch.setitem(ENV, "NO_PROXY", "localhost")
    command = compose(docker, "day-66-production-stack")
    predict = "http://localhost:8085/predict"
    try:
        docker.run(*command, "up", "-d", "--build")
        wait_for(lambda: http(predict, FRAUD)[0] == 200)
        assert json.loads(http(predict, FRAUD)[1]) == {"is_fraud": 1}
        assert http(predict, {"amount": 5})[0] == 400
        assert http("http://localhost:8085/metrics")[0] == 404

        query = "http://localhost:9090/api/v1/query?query=flask_http_request_total"
        wait_for(lambda: '"status":"400"' in http(query)[1])

        ttl = docker.run("docker", "exec", "prod-redis", "redis-cli", "KEYS", "rate:*")
        assert "rate:" in ttl
        login = {"Authorization": "Basic YWRtaW46ZXhhbXBsZQ=="}  # admin:example
        search = "http://localhost:3000/api/search?type=dash-db"
        wait_for(lambda: "Model API" in http(search, headers=login)[1])
    finally:
        docker.run(*command, "down", "-v")


def test_days_67_to_75_monitoring_stack(docker, monkeypatch):
    monkeypatch.setitem(ENV, "GRAFANA_PASSWORD", "example")
    monkeypatch.setitem(ENV, "NO_PROXY", "localhost")
    path = docker.path / "stack"
    shutil.copytree(ROOT / "08-monitoring/stack", path)
    command = ("docker", "compose", "-f", str(path / "docker-compose.yml"))
    login = {"Authorization": "Basic YWRtaW46ZXhhbXBsZQ=="}  # admin:example
    grafana = "http://localhost:3000/api"

    def received():
        return json.loads(http("http://localhost:5001/")[1] or "[]")

    try:
        docker.run(*command, "up", "-d", "--build")
        health = f"{grafana}/datasources/uid/prometheus/health"
        wait_for(lambda: '"OK"' in http(health, headers=login)[1])

        # Every query in every dashboard must return data.
        found = json.loads(http(f"{grafana}/search?type=dash-db", headers=login)[1])
        assert len(found) == 4
        for item in found:
            url = f"{grafana}/dashboards/uid/{item['uid']}"
            for panel in json.loads(http(url, headers=login)[1])["dashboard"]["panels"]:
                query = panel["targets"][0]["expr"].replace("$version", "v1|v2")
                url = "http://localhost:9090/api/v1/query?query="
                url += urllib.parse.quote(query)
                wait_for(lambda url=url: json.loads(http(url)[1])["data"]["result"])

        # Healthy accuracy: nobody is paged.
        time.sleep(25)
        assert received() == []

        # Low accuracy: the alert reaches the webhook with its label.
        monkeypatch.setitem(ENV, "ACCURACY", "0.60")
        docker.run(*command, "up", "-d", "metric-emitter")
        message = wait_for(received, seconds=120)[0]
        assert message["channel"] == "hook"
        alert = message["alerts"][0]
        assert alert["status"] == "firing"
        assert alert["labels"]["severity"] == "high"
    finally:
        docker.run(*command, "down", "-v")


def test_day_84_branch_protection(docker, monkeypatch):
    admin = "gitea-admin"
    docker.start(
        "test-gitea",
        *("-p", "3001:3000", "-e", "GITEA__security__INSTALL_LOCK=true"),
        "gitea/gitea:latest",
    )
    api = "http://localhost:3001/api/v1"
    wait_for(lambda: http(f"{api}/version")[0] == 200)
    for user, flag in ((admin, "--admin"), ("reviewer", "--restricted=false")):
        docker.run(
            *("docker", "exec", "-u", "git", "test-gitea"),
            *("gitea", "admin", "user", "create", "--username", user),
            *("--password", "example-pass", "--email", f"{user}@example.com"),
            *(flag, "--must-change-password=false"),
        )

    def basic(user):
        value = base64.b64encode(f"{user}:example-pass".encode()).decode()
        return {"Authorization": f"Basic {value}"}

    def call(path, body, user=admin, status=(200, 201, 204)):
        code, text = http(f"{api}/{path}", body, basic(user))
        assert code in status, (path, code, text)
        return json.loads(text) if text.startswith("{") else text

    token = call(f"users/{admin}/tokens", {"name": "t", "scopes": ["all"]})["sha1"]
    call("user/repos", {"name": "demo", "auto_init": True, "default_branch": "main"})
    repo = f"repos/{admin}/demo"

    def pull_request(name):
        text = base64.b64encode(b"x").decode()
        change = {"content": text, "new_branch": name, "message": name}
        call(f"{repo}/contents/{name}.txt", change)
        return call(f"{repo}/pulls", {"head": name, "base": "main", "title": name})

    monkeypatch.setitem(ENV, "GITEA_URL", "http://localhost:3001")
    monkeypatch.setitem(ENV, "GITEA_REPO", f"{admin}/demo")
    monkeypatch.setitem(ENV, "GITEA_TOKEN", token)
    monkeypatch.setitem(ENV, "NO_PROXY", "localhost")
    docker.run("bash", f"{lab('day-84-branch-protection')}/protect-main.sh")

    # Direct changes to main are refused, even for an administrator.
    direct = {"content": "eA==", "message": "direct", "branch": "main"}
    call(f"{repo}/contents/direct.txt", direct, status=(403, 404, 422))

    pull = pull_request("change")
    merge = f"{repo}/pulls/{pull['number']}/merge"
    refused = (403, 405, 409)
    wait_for(
        lambda: http(f"{api}/{merge}", {"Do": "merge"}, basic(admin))[0] in refused
    )
    # The admin override from the incident is refused as well.
    call(merge, {"Do": "merge", "force_merge": True}, status=refused)

    sha = pull["head"]["sha"]
    for name in ("lint", "test"):
        status = {"context": f"CI / {name} (pull_request)", "state": "success"}
        call(f"{repo}/statuses/{sha}", status)
    call(merge, {"Do": "merge"}, status=refused)  # green, but not reviewed

    member = f"{api}/{repo}/collaborators/reviewer"
    request = urllib.request.Request(
        member,
        data=b'{"permission": "write"}',
        method="PUT",
        headers={"Content-Type": "application/json", **basic(admin)},
    )
    urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request)
    review = {"event": "APPROVED", "body": "ok", "commit_id": sha}
    call(f"{repo}/pulls/{pull['number']}/reviews", review, user="reviewer")
    call(merge, {"Do": "merge"})
