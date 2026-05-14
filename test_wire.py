import subprocess, json, time, os, sys

env = {**os.environ,
       "POSTGRES_HOST": "localhost",
       "POSTGRES_DB": "sales_db",
       "POSTGRES_USER": "postgres",
       "POSTGRES_PASSWORD": "postgres"}

proc = subprocess.Popen(
    [sys.executable, "server.py"],
    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    text=True, env=env,
)

for msg in [
    {"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"test","version":"1"}}},
    {"jsonrpc":"2.0","method":"notifications/initialized","params":{}},
    {"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}},
    {"jsonrpc":"2.0","id":3,"method":"resources/list","params":{}},
]:
    proc.stdin.write(json.dumps(msg) + "\n")
proc.stdin.flush()

time.sleep(2)
proc.terminate()
out, err = proc.communicate(timeout=5)

for line in out.strip().split("\n"):
    try:
        data = json.loads(line)
        if data.get("id") == 2:
            print("=== TOOLS ===")
            for t in data["result"]["tools"]:
                print(f"  {t['name']}")
        if data.get("id") == 3:
            print("=== RESOURCES ===")
            for r in data["result"]["resources"]:
                print(f"  {r['uri']}  ({r['name']})")
    except Exception:
        pass

if err:
    print("STDERR:", err[:400])
