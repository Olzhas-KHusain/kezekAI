"""Validate a local GitHub issue fixture and simulate an approved workflow."""

import argparse
import hashlib
import json
from pathlib import Path


ISSUE_BASE_URL = "https://github.com/Olzhas-KHusain/kezekAI/issues/"
REQUIRED_LABEL = "phone-triggered"
MAX_FIXTURE_BYTES = 64 * 1024
CLARIFICATION_QUESTIONS = {
    "title": "What short title should identify the request?",
    "requested_change": "What change should the demo show?",
    "acceptance_criteria": "What observable result would show the change is complete?",
}
FIXTURE_FIELDS = {"issue_number", "labels", *CLARIFICATION_QUESTIONS}
SIMULATED_STAGES = (
    {
        "name": "PM",
        "status": "simulated_completed",
        "simulated_result": "Fixture scope and acceptance criteria recorded.",
        "simulated_cost_microdollars": 1000,
    },
    {
        "name": "Dev",
        "status": "simulated_completed",
        "simulated_result": "Fixture implementation result prepared.",
        "simulated_cost_microdollars": 3000,
    },
    {
        "name": "QA",
        "status": "simulated_passed",
        "simulated_result": "Fixture verification verdict: pass.",
        "simulated_cost_microdollars": 2000,
    },
)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate JSON keys.")
    return obj


def load_snapshot(path):
    with path.open("rb") as fixture:
        content = fixture.read(MAX_FIXTURE_BYTES + 1)
    if len(content) > MAX_FIXTURE_BYTES:
        raise ValueError("Fixture exceeds 64 KiB.")
    try:
        snapshot = json.loads(content.decode("utf-8"), object_pairs_hook=unique_object)
    except (ValueError, RecursionError):
        raise ValueError("Fixture must contain valid UTF-8 JSON with unique keys.") from None

    if not isinstance(snapshot, dict) or snapshot.keys() - FIXTURE_FIELDS:
        raise ValueError("Fixture must be an object with supported fields only.")
    number = snapshot.get("issue_number")
    if type(number) is not int or number <= 0:
        raise ValueError("issue_number must be a positive integer.")
    labels = snapshot.get("labels")
    if not isinstance(labels, list) or not all(isinstance(label, str) for label in labels):
        raise ValueError("labels must be a list of strings.")
    if REQUIRED_LABEL not in labels:
        raise ValueError("The phone-triggered label is required.")
    for field in CLARIFICATION_QUESTIONS:
        if field in snapshot and not isinstance(snapshot[field], str):
            raise ValueError(f"{field} must be a string.")
    return snapshot


def process_request(path, command, approve_digest):
    report = {
        "mode": "fixture",
        "status": "invalid",
        "issue": None,
        "snapshot_sha256": None,
        "stages": [
            {"name": stage["name"], "status": "not_run", "simulated_cost_microdollars": 0}
            for stage in SIMULATED_STAGES
        ],
        "simulated_total_cost_microdollars": 0,
    }
    try:
        snapshot = load_snapshot(path)
    except OSError:
        report["message"] = "Could not read the fixture file."
        return 2, report
    except ValueError as error:
        report["message"] = str(error)
        return 2, report

    number = snapshot["issue_number"]
    report["issue"] = {
        "number": number,
        "url": f"{ISSUE_BASE_URL}{number}",
        "label": REQUIRED_LABEL,
    }
    questions = {
        field: question
        for field, question in CLARIFICATION_QUESTIONS.items()
        if not snapshot.get(field, "").strip()
    }
    if questions:
        report["status"] = "needs_clarification"
        report["questions"] = questions
        return 3, report

    canonical_json = json.dumps(snapshot, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(canonical_json.encode("ascii")).hexdigest()
    report["snapshot_sha256"] = digest
    report["status"] = "awaiting_approval"

    if command == "validate":
        return 0, report
    if approve_digest != digest:
        report["message"] = "Review the fixture and pass its current digest with --approve-digest."
        return 4, report

    report["status"] = "simulated_completed"
    report["stages"] = list(SIMULATED_STAGES)
    report["simulated_total_cost_microdollars"] = sum(
        stage["simulated_cost_microdollars"] for stage in SIMULATED_STAGES
    )
    return 0, report


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("command", choices=("validate", "run"))
    parser.add_argument("fixture", type=Path)
    parser.add_argument("--approve-digest", help="SHA-256 of the fixture reviewed by the operator")
    args = parser.parse_args()
    if args.command == "validate" and args.approve_digest is not None:
        parser.error("--approve-digest is only available with run")

    exit_code, report = process_request(args.fixture, args.command, args.approve_digest)
    print(json.dumps(report, indent=2))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
