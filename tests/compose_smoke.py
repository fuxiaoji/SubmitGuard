"""Smoke test against a running Compose instance using only the included sample."""

import json
import time
from http.cookiejar import CookieJar
from urllib import parse, request

client = request.build_opener(request.HTTPCookieProcessor(CookieJar()))


def call(url, body=None):
    return client.open(
        "http://127.0.0.1:8765" + url, data=parse.urlencode(body).encode() if body else None, timeout=12
    ).read()


assert json.loads(call("/health"))["status"] == "ok"
assert b"SubmitGuard" in call("/")
t = json.loads(call("/api/tasks", {"venue": "iclr", "mode": "repair"}))
url = "/api/tasks/" + t["id"]
for _ in range(120):
    result = json.loads(call(url))
    if result["state"] != "RUNNING":
        break
    time.sleep(1)
print(result["state"], [(e["phase"], e["message"]) for e in result["events"]])
assert (
    result["state"] == "DONE"
    and result["compiled"]
    and any(e["phase"] == "REPLAN" for e in result["events"])
)
assert call(url + "/files/SubmitGuard-review.zip").startswith(b"PK")
client.open(request.Request("http://127.0.0.1:8765" + url, method="DELETE"))
