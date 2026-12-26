"""Stage 5: combine the results of every stage into one report."""

import json
from pathlib import Path

REPORTS = Path("reports")


def main() -> None:
    # TODO: fill this in from the files that the earlier stages wrote.
    report = {}
    (REPORTS / "training_report.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
