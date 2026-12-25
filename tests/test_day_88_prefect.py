"""Run the Day 88 flow with and without the fix and compare tracked tasks."""

import importlib.util
import time
from pathlib import Path

import pytest
from prefect.client.orchestration import get_client
from prefect.testing.utilities import prefect_test_harness

SOLUTION = (
    Path(__file__).resolve().parents[1]
    / "10-orchestration-k8s/day-88-prefect-missing-task/solution/fraud_pipeline.py"
)
DECORATOR = '@task(name="evaluate")\n'


@pytest.fixture(scope="module", autouse=True)
def prefect_server():
    with prefect_test_harness():
        yield


def tracked_tasks(path: Path, expected: int) -> set[str]:
    """Run the flow and return the names of the tasks Prefect recorded."""
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    state = module.fraud_pipeline(return_state=True)
    assert state.result() == 0.75
    flow_run_id = state.state_details.flow_run_id

    # Task runs are saved asynchronously: wait for them, then allow a short
    # settling period so an unexpected extra task would also be seen.
    deadline = time.monotonic() + 20
    while True:
        with get_client(sync_client=True) as client:
            runs = [r for r in client.read_task_runs() if r.flow_run_id == flow_run_id]
        if len(runs) >= expected or time.monotonic() > deadline:
            break
        time.sleep(0.5)
    time.sleep(2)
    with get_client(sync_client=True) as client:
        runs = [r for r in client.read_task_runs() if r.flow_run_id == flow_run_id]
    return {r.name.rsplit("-", 1)[0] for r in runs}


def test_fixed_flow_tracks_every_step():
    assert tracked_tasks(SOLUTION, expected=3) == {"prep", "train", "evaluate"}


def test_missing_decorator_hides_evaluate(tmp_path):
    source = SOLUTION.read_text()
    assert DECORATOR in source
    broken = tmp_path / "broken_pipeline.py"
    broken.write_text(source.replace(DECORATOR, ""))
    assert tracked_tasks(broken, expected=2) == {"prep", "train"}
