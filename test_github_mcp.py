"""Test GitHub MCP server via wire protocol."""
import subprocess, json, time, os, sys
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")
token = os.environ.get("GITHUB_PERSONAL_ACCESS_TOKEN", "")

env = {**os.environ, "GITHUB_PERSONAL_ACCESS_TOKEN": token}

proc = subprocess.Popen(
    "npx -y @modelcontextprotocol/server-github",
    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    text=True, env=env, shell=True,
)

messages = [
    {"jsonrpc":"2.0","id":1,"method":"initialize",
     "params":{"protocolVersion":"2024-11-05","capabilities":{},
               "clientInfo":{"name":"test","version":"1"}}},
    {"jsonrpc":"2.0","method":"notifications/initialized","params":{}},
    {"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}},
    {"jsonrpc":"2.0","id":3,"method":"tools/call",
     "params":{"name":"get_me","arguments":{}}},
]
for m in messages:
    proc.stdin.write(json.dumps(m) + "\n")
proc.stdin.flush()

time.sleep(8)
proc.terminate()
out, err = proc.communicate(timeout=5)

for line in out.strip().split("\n"):
    try:
        d = json.loads(line)
        if d.get("id") == 2:
            tools = d["result"]["tools"]
            print(f"=== TOOLS ({len(tools)} total) ===")
            for t in tools:
                print(f"  {t['name']}")
        if d.get("id") == 3:
            print("\n=== get_me (auth check) ===")
            content = d.get("result", {}).get("content", [])
            for c in content:
                print(c.get("text", ""))
    except Exception:
        pass

if err.strip():
    lines = [l for l in err.strip().split("\n") if "warn" not in l.lower() and l.strip()]
    if lines:
        print("\nSTDERR:", "\n".join(lines[:5]))
