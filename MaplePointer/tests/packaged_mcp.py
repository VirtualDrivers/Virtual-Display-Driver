"""Round-trip the packaged executable's actual stdin/stdout before distributing it."""
import json
import subprocess
import sys


def verify(exe):
    messages = [
        {"jsonrpc": "2.0", "method": "initialize", "id": 1, "params": {
            "protocolVersion": "2025-06-18", "capabilities": {},
            "clientInfo": {"name": "MaplePointer test", "version": "1"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "method": "tools/list", "id": 2},
        {"jsonrpc": "2.0", "method": "tools/call", "id": 3,
         "params": {"name": "screenshot", "arguments": {}}}
    ]
    stream = b"".join((json.dumps(msg) + "\n").encode() for msg in messages)
    proc = subprocess.run([exe, "--mcp"], input=stream, stdout=subprocess.PIPE,
                          check=True, timeout=30)
    responses = [json.loads(line) for line in proc.stdout.splitlines()]
    if [r["id"] for r in responses] != [1, 2, 3]:
        raise RuntimeError("MCP responses missing or out of order")
    if responses[0]["result"]["protocolVersion"] != "2025-06-18":
        raise RuntimeError("Unexpected protocol version")
    names = {t["name"] for t in responses[1]["result"]["tools"]}
    if names != {"screenshot", "click", "move", "drag", "fl_volume", "fl_view"}:
        raise RuntimeError("Unexpected tools")
    if not responses[2]["result"].get("isError"):
        raise RuntimeError("A fresh instance must reject screenshots before consent")
    print("PASS: packaged MCP initialization, 6 tools, refusal before local grant")


if __name__ == "__main__":
    verify(sys.argv[1])
