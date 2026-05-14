"""Test BearerAuthMiddleware using Starlette TestClient (no networking needed)."""
import json, sys, os
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(Path(__file__).parent / ".env")

from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Route
from starlette.testclient import TestClient


# -- import the middleware from server_sse --
sys.path.insert(0, str(Path(__file__).parent))
from server_sse import BearerAuthMiddleware


async def ping(request):
    return JSONResponse({"ok": True})

base_app = Starlette(routes=[Route("/ping", ping)])
app = BearerAuthMiddleware(base_app, token="my-secret-token")
client = TestClient(app, raise_server_exceptions=False)

# Test cases
cases = [
    ("No token              ", {}),
    ("Wrong token           ", {"Authorization": "Bearer wrong-token"}),
    ("Correct token         ", {"Authorization": "Bearer my-secret-token"}),
]

all_pass = True
for label, headers in cases:
    r = client.get("/ping", headers=headers)
    expected = 401 if "Correct" not in label else 200
    status = "PASS" if r.status_code == expected else "FAIL"
    if status == "FAIL":
        all_pass = False
    print(f"{status}  {label} -> HTTP {r.status_code}  body={r.text[:60]}")

print()
print("All tests passed!" if all_pass else "Some tests FAILED.")
