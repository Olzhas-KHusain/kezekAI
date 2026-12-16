"""Build the API-only env file for the manual integrations workflow."""
import os
import sys
from datetime import date

if len(sys.argv) != 2:
    raise SystemExit("Expected a new private output file")

mode = os.getenv("PRICING_MODE")
start = os.getenv("PRICING_START", "")
keys = ["PRICING_SMTP_" + field for field in ("HOST", "FROM", "USER", "PASSWORD")]
if mode == "schedule":
    try:
        if date.fromisoformat(start).isoformat() != start:
            raise ValueError
    except ValueError:
        raise SystemExit("PRICING_START must be YYYY-MM-DD") from None
    keys.append("PRICING_START")
elif mode != "prepare" or start:
    raise SystemExit("Preparation requires an unset PRICING_START")

for key in keys:
    value = os.getenv(key, "")
    if not value or not value.isprintable() or value.strip() != value:
        raise SystemExit(f"Missing or invalid {key}")
with os.fdopen(os.open(sys.argv[1], os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as out:
    for key in keys:
        print(f"{key}={os.environ[key]}", file=out)
