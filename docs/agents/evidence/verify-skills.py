import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

REPOS = {
    "https://github.com/vercel-labs/agent-browser":
        "/tmp/kezek-upstream-agent-browser",
    "https://github.com/obra/superpowers":
        "/tmp/kezek-upstream-superpowers",
    "https://github.com/mattpocock/skills":
        "/tmp/kezek-upstream-skills",
    "https://github.com/anthropics/skills":
        "/tmp/kezek-upstream-anthropic",
}


def git(repo, *args):
    return subprocess.check_output(
        ["git", "-C", str(repo), *args]
    )


lock = json.loads(
    (ROOT / "skills-lock.json").read_text()
)

verified = 0
files_checked = 0

for skill in lock["skills"]:
    if skill.get("status") != "copied; upstream content verified":
        continue

    name = skill["name"]
    repo = REPOS[skill["source"]]
    revision = skill["revision"]
    upstream = skill["upstream_path"]
    local = ROOT / ".agents" / "skills" / name

    entries = git(
        repo, "ls-tree", "-rz",
        revision, upstream + "/"
    )

    expected_files = set()

    for entry in entries.split(b"\0"):
        if not entry:
            continue

        metadata, filename = entry.split(b"\t", 1)
        mode, kind, expected_hash = metadata.decode().split()

        relative = filename.decode()[len(upstream) + 1:]
        expected_files.add(relative)

        local_file = local / relative

        if not local_file.is_file():
            raise RuntimeError(f"Missing file: {local_file}")

        actual_hash = git(
            ROOT, "hash-object", str(local_file)
        ).decode().strip()

        actual_mode = (
            "100755" if local_file.stat().st_mode & 0o111
            else "100644"
        )

        if actual_hash != expected_hash:
            raise RuntimeError(f"Content mismatch: {local_file}")

        if actual_mode != mode:
            raise RuntimeError(f"Mode mismatch: {local_file}")

        files_checked += 1

    actual_files = {
        str(f.relative_to(local))
        for f in local.rglob("*")
        if f.is_file()
    }

    if actual_files != expected_files:
        raise RuntimeError(f"Directory mismatch: {name}")

    license_file = ROOT / skill["license_file"]

    if not license_file.is_file():
        raise RuntimeError(f"Missing license: {name}")

    verified += 1
    print(f"PASS: {name} ({len(expected_files)} files)")

print()
print(f"Verified external skills: {verified}")
print(f"Verified files: {files_checked}")

assert verified == 19
assert files_checked == 87

print("ALL CHECKS PASSED")