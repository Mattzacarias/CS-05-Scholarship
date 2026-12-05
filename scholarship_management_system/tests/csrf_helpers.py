"""Test helpers: obtain a real token using the same session as the request."""


def csrf_request(client, method, path, **kwargs):
    response = client.get("/api/csrf-token")
    assert response.status_code == 200
    token = response.get_json()["csrf_token"]
    headers = dict(kwargs.pop("headers", {}))
    headers["X-CSRF-Token"] = token
    return client.open(path, method=method, headers=headers, **kwargs)
