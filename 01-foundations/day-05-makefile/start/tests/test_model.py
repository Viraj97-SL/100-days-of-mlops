from pathlib import Path


def test_model_was_saved():
    assert float(Path("models/model.txt").read_text()) > 0
