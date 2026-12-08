"""Local stdio test: launches server.py as a subprocess and speaks MCP over stdin/stdout."""
import asyncio, csv, io, json, os, sys, hashlib
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

HERE = os.path.dirname(os.path.abspath(__file__))

def sha(s): return hashlib.sha256(s.encode()).hexdigest()[:12]

def payload(result):
    sc = getattr(result, "structured_content", None) or getattr(result, "structuredContent", None)
    if sc:
        return sc
    return json.loads(result.content[0].text)

async def main():
    params = StdioServerParameters(command=sys.executable, args=[os.path.join(HERE, "server.py")])
    tmp_before = set(os.listdir("/tmp"))
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            init = await s.initialize()
            si = init.server_info if hasattr(init, "server_info") else init.serverInfo
            print("INIT ok:", si.name, si.version, "protocol", getattr(init, "protocol_version", getattr(init, "protocolVersion", "?")))
            tools = (await s.list_tools()).tools
            for t in tools:
                ann = t.annotations
                print(f"TOOL {t.name}: readOnly={getattr(ann,'read_only_hint',None)} destructive={getattr(ann,'destructive_hint',None)} openWorld={getattr(ann,'open_world_hint',None)}")
            tasks = open(os.path.join(HERE, "..", "examples", "worked-example-tasks.csv"), encoding="utf-8").read()
            res = payload(await s.call_tool("build_maintenance_schedule", {"tasks_csv": tasks, "start": "2027-01-01", "calendar_name": "Worked example: home equipment 2027"}))
            print("BUILD ok:", res.get("ok"), "occurrences:", res.get("occurrences"), "licensed_pro:", res.get("licensed_pro_occurrences"),
                  "generic:", res.get("generic_occurrences"), "issues:", res.get("validation_issues"))
            for key, exp in [("schedule_csv", "schedule.csv"), ("schedule_ics", "schedule.ics"), ("report_markdown", "schedule_report.md")]:
                e = open(os.path.join(HERE, "..", "examples", exp), encoding="utf-8", newline="").read()
                got = res[key]
                strip = lambda x: "\n".join(l for l in x.replace("\r\n", "\n").split("\n") if not l.startswith("DTSTAMP:"))
                same = strip(got) == strip(e)
                print(f"  {key}: matches CLI output (ignoring DTSTAMP build time) = {same} (sha {sha(got)} vs {sha(e)})")
            res2 = payload(await s.call_tool("build_maintenance_schedule", {"tasks_csv": tasks, "start": "2027-01-01", "months": 48, "anchor": "2025-06-01"}))
            rows2 = list(csv.DictReader(io.StringIO(res2["schedule_csv"])))
            anode = sorted({r["due_date"] for r in rows2 if "node" in r["task"].lower()})
            print("ANCHOR 2025-06-01, 48-month window: occurrences:", res2.get("occurrences"), "anode dates:", anode)
            bad = tasks.replace("every:6m", "every:six months", 1)
            v = payload(await s.call_tool("validate_tasks_csv", {"tasks_csv": bad}))
            print("VALIDATE bad rule:", v)
            m = payload(await s.call_tool("validate_tasks_csv", {"tasks_csv": "a,b\n1,2\n"}))
            print("VALIDATE missing columns:", m.get("ok"), "|", (m.get("error") or "")[:140])
            e = payload(await s.call_tool("build_maintenance_schedule", {"tasks_csv": "   ", "start": "2027-01-01"}))
            print("EMPTY input:", e)
            r = payload(await s.call_tool("list_schedule_rules", {}))
            print("RULES keys:", list(r.keys()))
    leftovers = [x for x in set(os.listdir("/tmp")) - tmp_before if x.startswith("rms-mcp-")]
    print("TEMP dirs left behind:", leftovers or "none")

asyncio.run(main())
