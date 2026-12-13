"""Run from a checkout with Git history and the backend Python dependencies."""
import io
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def schema(revision):
    archive = subprocess.check_output(
        ["git", "archive", "--format=zip", revision, "backend"], cwd=ROOT
    )
    with tempfile.TemporaryDirectory() as folder:
        with zipfile.ZipFile(io.BytesIO(archive)) as files:
            files.extractall(folder)
        output = subprocess.check_output(
            [sys.executable, "-c", "import json; from app.main import app; print(json.dumps(app.openapi()))"],
            cwd=Path(folder) / "backend",
        )
    return json.loads(output)


if __name__ == "__main__":
    before = schema("bbd873b")
    if before != schema("5b7f50a"):
        raise SystemExit("Historical FastAPI schemas differ")
    print(f"Identical historical OpenAPI documents across {len(before['paths'])} paths")
