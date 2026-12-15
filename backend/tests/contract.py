from pathlib import Path

import yaml
from jsonschema import Draft202012Validator
from starlette.routing import compile_path

spec_path = Path(__file__).resolve().parents[2] / "openapi.yaml"
if not spec_path.exists():
    spec_path = Path("/srv/openapi.yaml")
spec = yaml.safe_load(spec_path.read_text(encoding="utf8"))
prefix = "/api/v1"



routes = [(compile_path(prefix + path)[0], path) for path in spec["paths"]]


def validate_response(response):
    request = response.request
    if not request.url.path.startswith(prefix + "/"):
        return
    path = next(path for pattern, path in routes if pattern.fullmatch(request.url.path))
    methods = spec["paths"][path]
    if request.method.lower() not in methods:
        # Middleware responses such as CORS preflight are not part of OpenAPI.
        return
    operation = methods[request.method.lower()]
    status = str(response.status_code)
    assert status in operation["responses"], (path, status)
    definition = operation["responses"][status]
    if "$ref" in definition:
        definition = spec["components"]["responses"][definition["$ref"].split("/")[-1]]
    if "application/json" not in definition.get("content", {}):
        # Binary responses such as the company photo carry no JSON schema.
        return
    schema = definition["content"]["application/json"]["schema"]
    validator = Draft202012Validator({"components": spec["components"], **schema})
    for error in validator.iter_errors(response.json()):
        # Only identify the structural problem. Never log session data.
        raise AssertionError((path, status, error.json_path, error.validator))
