"""Test MCP wire protocol against the running server."""
import subprocess, json, time, os, sys

env = dict(os.environ)
env.update({
    "POSTGRES_HOST": "localhost",
    "POSTGRES_PORT": "5432",
    "POSTGRES_DB":   "sales_db",
    "POSTGRES_USER": "postgres",
    "POSTGRES_PASSWORD": "postgres",
})

proc = subprocess.Popen(
    [sys.executable, "server.py"],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    text=True,
    env=env,
)

messages = [
    {"jsonrpc":"2.0","id":1,"method":"initialize",
     "params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"test","version":"1"}}},
    {"jsonrpc":"2.0","method":"notifications/initialized","params":{}},
    {"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}},
    {"jsonrpc":"2.0","id":3,"method":"resources/list","params":{}},
]
for m in messages:
    proc.stdin.write(json.dumps(m) + "\n")
proc.stdin.flush()

time.sleep(10)
proc.terminate()
out, err = proc.communicate(timeout=5)

print("=== STDOUT ===")
print(out if out else "(empty)")
print("=== STDERR ===")
print(err if err else "(empty)")

for line in out.strip().split("\n"):
    try:
        d = json.loads(line)
        if d.get("id") == 2:
            print("\n--- TOOLS ---")
            for t in d["result"]["tools"]:
                print(" ", t["name"])
        if d.get("id") == 3:
            print("\n--- RESOURCES ---")
            for r in d["result"]["resources"]:
                print(" ", r["uri"])
    except Exception:
        pass
