from contract import prefix, spec

from app.main import app


def test_operations_and_required_fields(client):
    actual = app.openapi()
    routes = {
        (p.removeprefix(prefix), m)
        for p, d in actual["paths"].items()
        if p.startswith(prefix)
        for m in d
    }
    assert routes == {(p, m) for p, d in spec["paths"].items() for m in d}
    for path, method in routes:
        endpoint = spec["paths"][path][method]
        existing = actual["paths"][prefix + path][method]
        assert set(existing["responses"]).intersection({"200", "201"}) <= set(endpoint["responses"])
        expected_args = {
            p["name"].lower() for p in endpoint.get("parameters", []) if p.get("required")
        }
        actual_args = {
            p["name"].lower() for p in existing.get("parameters", []) if p.get("required")
        }
        assert expected_args == actual_args, path
        if "requestBody" in endpoint:

            def model(api, op):
                name = op["requestBody"]["content"]["application/json"]["schema"]["$ref"].split(
                    "/"
                )[-1]
                return api["components"]["schemas"][name]

            target = model(spec, endpoint)
            live = model(actual, existing)
            assert set(target["properties"]) == set(live["properties"]), path
            assert set(target["required"]) == set(live["required"]), path
        if endpoint["security"] and path != "/auth/logout":
            params = {
                p["name"]: "00000000-0000-0000-0000-000000000001"
                for p in endpoint.get("parameters", [])
                if p["in"] == "path"
            }
            assert client.request(method, prefix + path.format(**params)).status_code == 401, path


def test_catalog_response(client):
    response = client.get(prefix + "/public/templates")
    assert response.status_code == 200
