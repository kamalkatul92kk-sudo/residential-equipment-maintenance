#!/usr/bin/env python3
"""Residential Maintenance Schedule: minimal read-only stdio MCP server v1.0.0.

Wraps build_schedule.py (vendored, unchanged) without modifying it. The wrapped
script writes files, so every tool call runs it inside a private temporary
directory that is deleted afterwards. The server never writes to a path the
caller chooses, never reads caller-supplied paths, and never uses the network.

Transport: stdio only. Logs go to stderr (stdout is the JSON-RPC channel).
"""
import csv
import io
import logging
import os
import shutil
import subprocess
import sys
import tempfile

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

HERE = os.path.dirname(os.path.abspath(__file__))
BUILDER = os.path.join(HERE, "vendor", "build_schedule.py")
VERSION = "1.0.0"
MAX_INPUT_CHARS = 1_000_000
TIMEOUT_SECONDS = 30

logging.basicConfig(level=logging.WARNING, stream=sys.stderr)

server = MCPServer(
    name="residential-equipment-maintenance",
    title="Residential Maintenance Schedule",
    version=VERSION,
    instructions=(
        "Turns a tasks table (maintenance tasks with intervals and citations copied "
        "from the equipment maker's manual) into a dated schedule: CSV, calendar (.ics) "
        "and a Markdown report with a licensed-pro queue. Read-only: results are "
        "returned as text, nothing is saved to disk, and no manuals are fetched. "
        "Always follow the unit's manual and labels. Not professional advice."
    ),
)

READ_ONLY = ToolAnnotations(read_only_hint=True, destructive_hint=False,
                            idempotent_hint=True, open_world_hint=False)


def _run_builder(tasks_csv, start, months=12, anchor=None, name=None, baseline=False, strict=False):
    if not isinstance(tasks_csv, str) or not tasks_csv.strip():
        return {"ok": False, "error": "tasks_csv is empty. Send the tasks table as CSV text."}
    if len(tasks_csv) > MAX_INPUT_CHARS:
        return {"ok": False, "error": f"tasks_csv is larger than {MAX_INPUT_CHARS} characters."}
    tmp = tempfile.mkdtemp(prefix="rms-mcp-")
    try:
        in_path = os.path.join(tmp, "tasks.csv")
        out_dir = os.path.join(tmp, "out")
        with open(in_path, "w", encoding="utf-8", newline="") as f:
            f.write(tasks_csv)
        cmd = [sys.executable, BUILDER, in_path, "--start", start, "--months", str(months), "--outdir", out_dir]
        if anchor:
            cmd += ["--anchor", anchor]
        if name:
            cmd += ["--name", name]
        if baseline:
            cmd.append("--baseline")
        if strict:
            cmd.append("--strict")
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT_SECONDS,
                                  cwd=tmp, stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired:
            return {"ok": False, "error": f"The schedule builder took longer than {TIMEOUT_SECONDS}s and was stopped."}

        def read(fn):
            p = os.path.join(out_dir, fn)
            if not os.path.exists(p):
                return None
            with open(p, encoding="utf-8", newline="") as fh:
                return fh.read()

        sched_csv = read("schedule.csv")
        if proc.returncode != 0 and sched_csv is None:
            msg = (proc.stderr or proc.stdout or "unknown error").strip()
            return {"ok": False, "exit_code": proc.returncode,
                    "error": msg.replace(tmp, "<tmp>")}

        rows = list(csv.DictReader(io.StringIO(sched_csv or "")))
        pro = sum(1 for r in rows if r.get("who") == "Licensed pro")
        generic = sum(1 for r in rows if r.get("source_tier") == "generic")
        report = read("schedule_report.md") or ""
        issues = []
        if "## Validation" in report:
            block = report.split("## Validation", 1)[1]
            issues = [ln[2:].strip() for ln in block.splitlines()
                      if ln.startswith("- ") and "passed validation" not in ln]
        return {
            "ok": proc.returncode == 0 and not issues,
            "exit_code": proc.returncode,
            "occurrences": len(rows),
            "licensed_pro_occurrences": pro,
            "generic_occurrences": generic,
            "validation_issues": issues,
            "schedule_csv": sched_csv or "",
            "schedule_ics": read("schedule.ics") or "",
            "report_markdown": report,
            "note": "Nothing was saved to disk. Save any returned text yourself if you want to keep it.",
        }
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@server.tool(
    name="build_maintenance_schedule",
    title="Build maintenance schedule",
    description=(
        "Build a dated residential maintenance schedule from a tasks CSV (text, not a file path). "
        "Required columns: equipment_id, property, equipment_type, brand, model, task, interval_text, "
        "schedule_rule, anchor_date, who, source_tier, model_match, doc_number, page, source_url, "
        "date_checked, evidence, notes. schedule_rule values: every:<n><d|w|m|y>, "
        "first:<n><u>:then:<m><u>, seasonal:<spring|summer|fall|winter>[+...], once:YYYY-MM-DD, as-needed. "
        "who: DIY-OK or Licensed pro. Returns schedule CSV, .ics calendar and a Markdown report as text. "
        "Read-only: writes nothing to disk and fetches nothing."
    ),
    annotations=READ_ONLY,
)
def build_maintenance_schedule(
    tasks_csv: str,
    start: str,
    months: int = 12,
    anchor: str | None = None,
    calendar_name: str | None = None,
    baseline: bool = False,
    strict: bool = False,
) -> dict:
    """
    Args:
        tasks_csv: The tasks table as CSV text (header row + task rows).
        start: Window start date, YYYY-MM-DD.
        months: Window length in months (default 12).
        anchor: Optional install/last-service date, YYYY-MM-DD, for multi-year and first-then rules.
        calendar_name: Optional calendar name for the .ics file.
        baseline: Put one occurrence of multi-year "every:Ny" tasks on the window start when no anchor exists.
        strict: Treat any validation issue as an error.
    """
    return _run_builder(tasks_csv, start, months, anchor, calendar_name, baseline, strict)


@server.tool(
    name="validate_tasks_csv",
    title="Validate tasks CSV",
    description=(
        "Check a tasks CSV (text) for missing columns, bad schedule rules, bad DIY-OK / Licensed pro tags, "
        "unknown source tiers or model-match labels, and OEM rows missing a citation. Returns only the "
        "validation issues; no schedule is returned. Read-only."
    ),
    annotations=READ_ONLY,
)
def validate_tasks_csv(tasks_csv: str, start: str = "2027-01-01") -> dict:
    """
    Args:
        tasks_csv: The tasks table as CSV text.
        start: Any valid date used only to run the check (default 2027-01-01).
    """
    res = _run_builder(tasks_csv, start, 12, None, None, False, False)
    if "validation_issues" not in res:
        return res
    return {
        "ok": not res["validation_issues"],
        "validation_issues": res["validation_issues"],
        "issue_count": len(res["validation_issues"]),
    }


@server.tool(
    name="list_schedule_rules",
    title="List schedule rules and labels",
    description="List the schedule_rule syntax, the who tags, the source tiers and the model-match labels the builder accepts. Read-only.",
    annotations=READ_ONLY,
)
def list_schedule_rules() -> dict:
    return {
        "schedule_rule": {
            "every:<n><d|w|m|y>": "Repeat every n days/weeks/months/years, e.g. every:6m. With no anchor, repeats of 12 months or less start at the window start; multi-year repeats get no date until an anchor is known.",
            "first:<n><u>:then:<m><u>": "First occurrence n units after the anchor, then every m units, e.g. first:3y:then:1y. Needs an anchor (install date).",
            "seasonal:<season>[+<season>]": "Planning dates: spring Apr 1, summer Jul 1, fall Oct 1, winter Jan 1, e.g. seasonal:spring+fall.",
            "once:YYYY-MM-DD": "A single dated occurrence.",
            "as-needed": "No fixed date (condition-based).",
        },
        "who": ["DIY-OK", "Licensed pro"],
        "source_tier": ["oem-manufacturer", "oem-linked-host", "oem-mirror", "generic", "user-supplied"],
        "model_match": ["exact", "series", "product-type", "unconfirmed", "n/a"],
        "task_columns": [
            "equipment_id", "property", "equipment_type", "brand", "model", "task", "interval_text",
            "schedule_rule", "anchor_date", "who", "source_tier", "model_match", "doc_number", "page",
            "source_url", "date_checked", "evidence", "notes",
        ],
    }


def main():
    server.run(transport="stdio")


if __name__ == "__main__":
    main()
