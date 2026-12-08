#!/usr/bin/env python3
"""Build a dated maintenance schedule (CSV + iCalendar) from cited task rows.

Part of the ProGoals skill "residential-equipment-maintenance".
Standard library only. Python 3.8+. Reads and writes local files only; no network.

Input: a tasks CSV (see assets/tasks_template.csv) with one row per maintenance task,
each carrying its interval, DIY-OK / Licensed pro tag and citation fields.

Output (in --outdir):
  schedule.csv      one row per occurrence in the window, sorted by due date
  schedule.ics      one all-day calendar event per occurrence (import into any calendar)
  schedule_report.md  summary, licensed-pro queue, tasks with no fixed date, validation notes
"""
import argparse
import calendar
import csv
import datetime as dt
import os
import re
import sys

TASK_COLUMNS = [
    "equipment_id", "property", "equipment_type", "brand", "model",
    "task", "interval_text", "schedule_rule", "anchor_date", "who",
    "source_tier", "model_match", "doc_number", "page", "source_url",
    "date_checked", "evidence", "notes",
]
SCHEDULE_COLUMNS = [
    "due_date", "property", "equipment_id", "equipment_type", "brand", "model",
    "task", "interval_text", "who", "source_tier", "model_match", "doc_number",
    "page", "source_url", "date_checked", "occurrence_note",
]
WHO_VALUES = {"DIY-OK", "Licensed pro"}
TIERS = {"oem-manufacturer", "oem-linked-host", "oem-mirror", "generic", "user-supplied"}
MATCHES = {"exact", "series", "product-type", "unconfirmed", "n/a"}
SEASONS = {"spring": 4, "summer": 7, "fall": 10, "autumn": 10, "winter": 1}
UNITS = {"d": "days", "w": "weeks", "m": "months", "y": "years"}


class RuleError(ValueError):
    pass


def parse_date(value, field):
    value = (value or "").strip()
    if not value:
        return None
    try:
        return dt.date.fromisoformat(value)
    except ValueError:
        raise RuleError(f"{field} must be YYYY-MM-DD, got {value!r}")


def add_months(d, n):
    m0 = d.month - 1 + n
    y = d.year + m0 // 12
    m = m0 % 12 + 1
    return dt.date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def add_interval(d, n, unit):
    unit = UNITS.get(unit)
    if unit == "days":
        return d + dt.timedelta(days=n)
    if unit == "weeks":
        return d + dt.timedelta(weeks=n)
    if unit == "months":
        return add_months(d, n)
    if unit == "years":
        return add_months(d, 12 * n)
    raise RuleError(f"unknown interval unit {unit!r}")


def parse_rule(rule):
    """Return (kind, data).

    every:<n><d|w|m|y>            repeat; first occurrence = anchor + one interval
    first:<n><u>:then:<m><u>      first occurrence anchor + n, then every m (e.g. anode:
                                  "after a maximum of three years and annually thereafter")
    seasonal:<season>[+<season>]  once per listed season (Apr 1 / Jul 1 / Oct 1 / Jan 1)
    once:<YYYY-MM-DD>             single dated occurrence
    as-needed                     no fixed date (listed in report only)
    """
    rule = (rule or "").strip().lower()
    if not rule:
        raise RuleError("schedule_rule is empty")
    if rule == "as-needed":
        return "as-needed", None
    m = re.fullmatch(r"every:(\d+)([dwmy])", rule)
    if m:
        n = int(m.group(1))
        if n <= 0:
            raise RuleError("every:N must be > 0")
        return "every", (n, m.group(2))
    m = re.fullmatch(r"first:(\d+)([dwmy]):then:(\d+)([dwmy])", rule)
    if m:
        n1, n2 = int(m.group(1)), int(m.group(3))
        if n1 <= 0 or n2 <= 0:
            raise RuleError("first/then intervals must be > 0")
        return "first-then", ((n1, m.group(2)), (n2, m.group(4)))
    m = re.fullmatch(r"seasonal:([a-z]+(?:\+[a-z]+)*)", rule)
    if m:
        names = m.group(1).split("+")
        bad = [s for s in names if s not in SEASONS]
        if bad:
            raise RuleError(f"unknown season(s): {', '.join(bad)}")
        return "seasonal", sorted({SEASONS[s] for s in names})
    m = re.fullmatch(r"once:(\d{4}-\d{2}-\d{2})", rule)
    if m:
        return "once", parse_date(m.group(1), "once date")
    raise RuleError(f"unrecognized schedule_rule {rule!r}")


def occurrences(kind, data, anchor, start, end, anchor_given=True, baseline=False):
    """Return list of (date, note) inside [start, end].

    anchor_given: the row has its own anchor_date (e.g. install date).
    baseline: --baseline, schedule one occurrence on the window start for annual-or-longer
              repeating tasks that have no anchor_date (only if the human asked to
              treat the window start as the baseline visit).
    """
    out = []
    if kind == "as-needed":
        return out
    if kind == "once":
        if start <= data <= end:
            out.append((data, ""))
        return out
    if kind == "seasonal":
        for y in range(start.year - 1, end.year + 2):
            for mth in data:
                d = dt.date(y, mth, 1)
                if start <= d <= end:
                    out.append((d, "seasonal planning date (1st of season's first month)"))
        return sorted(out)

    note = ""
    if kind == "first-then":
        (n1, u1), (n2, u2) = data
        if not anchor_given:
            return out  # depends on install date; never guess a multi-year first check
        first = add_interval(anchor, n1, u1)
        step = (n2, u2)
    else:
        n, unit = data
        if not anchor_given:
            # No install/anchor date. Start the cadence at the window start and say so,
            # except for multi-year intervals, where a guessed date could be years off.
            if baseline or not is_multi_year(n, unit):
                first = start
                note = ("baseline: scheduled on window start at the human's request" if baseline
                        else "starts at window start (no install/anchor date given)")
            else:
                return out
        else:
            first = add_interval(anchor, n, unit)
        step = (n, unit)

    d = first
    guard = 0
    while d < start and guard < 5000:
        d = add_interval(d, *step)
        guard += 1
    first_in_window = True
    while d <= end and guard < 10000:
        out.append((d, note if first_in_window else ""))
        first_in_window = False
        d = add_interval(d, *step)
        guard += 1
    return out


def is_multi_year(n, unit):
    months_equiv = {"d": n / 30.0, "w": n * 7 / 30.0, "m": float(n), "y": 12.0 * n}[unit]
    return months_equiv > 12


def is_long_interval(kind, data):
    if kind == "first-then":
        return True  # first occurrence is defined relative to install date
    if kind != "every":
        return False
    n, unit = data
    return is_multi_year(n, unit)


def validate_row(row, idx, default_anchor, cli_anchor_given=False):
    problems = []
    who = row.get("who", "").strip()
    tier = row.get("source_tier", "").strip()
    match = row.get("model_match", "").strip()
    fix_pro = {
        "diy": "DIY-OK", "diy ok": "DIY-OK",
        "licensed pro": "Licensed pro", "licensed-pro": "Licensed pro",
    }
    if who not in WHO_VALUES and who.lower() in fix_pro:
        who = fix_pro[who.lower()]
        row["who"] = who
    tier = tier.lower()
    match = match.lower()
    row["source_tier"] = tier
    row["model_match"] = match
    if not row.get("task", "").strip():
        problems.append("task is empty")
    if who not in WHO_VALUES:
        problems.append(f"who must be one of {sorted(WHO_VALUES)} (got {who!r})")
    if tier not in TIERS:
        problems.append(f"source_tier must be one of {sorted(TIERS)} (got {tier!r})")
    if match not in MATCHES:
        problems.append(f"model_match must be one of {sorted(MATCHES)} (got {match!r})")
    if tier.startswith("oem"):
        for f in ("doc_number", "page", "source_url", "date_checked"):
            if not row.get(f, "").strip():
                problems.append(f"OEM row is missing citation field '{f}'")
        if match in {"unconfirmed"}:
            problems.append("OEM row cannot have model_match=unconfirmed; use source_tier=generic")
    if tier == "generic" and match not in {"unconfirmed", "n/a"}:
        problems.append("generic row should have model_match=unconfirmed")
    try:
        parse_rule(row.get("schedule_rule"))
    except RuleError as e:
        problems.append(str(e))
    anchor_given = bool((row.get("anchor_date") or "").strip()) or cli_anchor_given
    try:
        anchor = parse_date(row.get("anchor_date"), "anchor_date") or default_anchor
    except RuleError as e:
        problems.append(str(e))
        anchor = default_anchor
    return problems, anchor, anchor_given


def ics_escape(text):
    return (text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
            .replace("\r\n", "\\n").replace("\n", "\\n"))


def fold(line):
    raw = line.encode("utf-8")
    if len(raw) <= 75:
        return line
    parts, cur = [], b""
    for ch in line:
        b = ch.encode("utf-8")
        limit = 75 if not parts else 74
        if len(cur) + len(b) > limit:
            parts.append(cur.decode("utf-8"))
            cur = b""
        cur += b
    parts.append(cur.decode("utf-8"))
    return "\r\n ".join(parts)


def write_ics(path, rows, cal_name):
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0",
             "PRODID:-//ProGoals//residential-equipment-maintenance//EN",
             "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
             f"X-WR-CALNAME:{ics_escape(cal_name)}"]
    for i, r in enumerate(rows, 1):
        d = dt.date.fromisoformat(r["due_date"])
        equip = " ".join(x for x in [r["brand"], r["model"]] if x).strip() or r["equipment_type"]
        summary = f"[{r['who']}] {r['task']} - {equip}"
        desc_parts = [
            f"Equipment: {r['equipment_type']} {equip}".strip(),
            f"Interval: {r['interval_text']}",
            f"Who: {r['who']}",
            f"Source: {r['source_tier']} (model match: {r['model_match']})",
        ]
        if r["doc_number"] or r["page"]:
            desc_parts.append(f"Citation: {r['doc_number']} p.{r['page']}".strip())
        if r["source_url"]:
            desc_parts.append(f"URL: {r['source_url']}")
        if r["date_checked"]:
            desc_parts.append(f"Checked: {r['date_checked']}")
        if r["occurrence_note"]:
            desc_parts.append(r["occurrence_note"])
        desc_parts.append("Always follow your unit's manual and labels.")
        uid = f"{r['equipment_id'] or 'equip'}-{i}-{d.strftime('%Y%m%d')}@progoals-maintenance"
        uid = re.sub(r"[^A-Za-z0-9@._-]", "-", uid)
        lines += ["BEGIN:VEVENT", f"UID:{uid}", f"DTSTAMP:{stamp}",
                  f"DTSTART;VALUE=DATE:{d.strftime('%Y%m%d')}",
                  f"DTEND;VALUE=DATE:{(d + dt.timedelta(days=1)).strftime('%Y%m%d')}",
                  f"SUMMARY:{ics_escape(summary)}",
                  f"DESCRIPTION:{ics_escape(chr(10).join(desc_parts))}",
                  "TRANSP:TRANSPARENT", "END:VEVENT"]
    lines.append("END:VCALENDAR")
    with open(path, "w", newline="", encoding="utf-8") as f:
        f.write("\r\n".join(fold(l) for l in lines) + "\r\n")


def md_escape(s):
    return (s or "").replace("|", "\\|").replace("\n", " ")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tasks_csv")
    ap.add_argument("--start", required=True, help="window start, YYYY-MM-DD")
    ap.add_argument("--months", type=int, default=12, help="window length in months (default 12)")
    ap.add_argument("--anchor", help="default anchor date for repeating tasks (default: --start)")
    ap.add_argument("--outdir", default=".", help="output folder (created if missing)")
    ap.add_argument("--name", default="Residential Equipment Maintenance", help="calendar name")
    ap.add_argument("--baseline", action="store_true",
                    help="for multi-year 'every:Ny' tasks (N > 1) with no anchor_date, schedule one "
                         "occurrence on the window start. Use only if the human wants a baseline visit. "
                         "Does not apply to 'first:Ny:then:...' rules, which always need the install date.")
    ap.add_argument("--strict", action="store_true", help="exit non-zero if any row fails validation")
    a = ap.parse_args(argv)

    try:
        start = parse_date(a.start, "--start")
        cli_anchor = parse_date(a.anchor, "--anchor")
        default_anchor = cli_anchor or start
    except RuleError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    if a.months <= 0:
        print("ERROR: --months must be > 0", file=sys.stderr)
        return 2
    end = add_months(start, a.months) - dt.timedelta(days=1)

    with open(a.tasks_csv, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing = [c for c in TASK_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            print(f"ERROR: tasks CSV is missing columns: {', '.join(missing)}", file=sys.stderr)
            return 2
        tasks = list(reader)

    sched, undated, issues = [], [], []
    for idx, row in enumerate(tasks, 2):
        row = {k: (v or "").strip() for k, v in row.items() if k}
        problems, anchor, anchor_given = validate_row(row, idx, default_anchor, cli_anchor is not None)
        for p in problems:
            issues.append(f"row {idx} ({row.get('equipment_id','?')} / {row.get('task','?')}): {p}")
        if problems:
            continue
        kind, data = parse_rule(row["schedule_rule"])
        occ = occurrences(kind, data, anchor, start, end, anchor_given, a.baseline)
        if kind == "as-needed" or (kind in ("every", "first-then") and not occ):
            if kind == "as-needed":
                note = "no fixed date (as-needed / condition-based)"
            elif not anchor_given and is_long_interval(kind, data):
                note = ("interval depends on the install date (multi-year or 'first after N years'), and no anchor date was given: no due date set. "
                        "Ask the human for the install date")
            else:
                note = "first occurrence falls after the window"
            undated.append((row, note))
            continue
        if kind == "once" and not occ:
            undated.append((row, "dated occurrence falls outside the window"))
            continue
        for d, note in occ:
            sched.append({
                "due_date": d.isoformat(),
                "property": row.get("property", ""),
                "equipment_id": row.get("equipment_id", ""),
                "equipment_type": row.get("equipment_type", ""),
                "brand": row.get("brand", ""),
                "model": row.get("model", ""),
                "task": row.get("task", ""),
                "interval_text": row.get("interval_text", ""),
                "who": row.get("who", ""),
                "source_tier": row.get("source_tier", ""),
                "model_match": row.get("model_match", ""),
                "doc_number": row.get("doc_number", ""),
                "page": row.get("page", ""),
                "source_url": row.get("source_url", ""),
                "date_checked": row.get("date_checked", ""),
                "occurrence_note": note,
            })

    sched.sort(key=lambda r: (r["due_date"], r["property"], r["equipment_id"], r["task"]))
    os.makedirs(a.outdir, exist_ok=True)
    csv_path = os.path.join(a.outdir, "schedule.csv")
    ics_path = os.path.join(a.outdir, "schedule.ics")
    md_path = os.path.join(a.outdir, "schedule_report.md")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=SCHEDULE_COLUMNS)
        w.writeheader()
        w.writerows(sched)
    write_ics(ics_path, sched, a.name)

    pro = [r for r in sched if r["who"] == "Licensed pro"]
    generic = [r for r in sched if r["source_tier"] == "generic"]
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(f"# {a.name}: schedule {start.isoformat()} to {end.isoformat()}\n\n")
        f.write(f"- Occurrences in window: **{len(sched)}** ({len(pro)} tagged Licensed pro)\n")
        f.write(f"- Rows from generic (non-OEM) sources: **{len(generic)}**\n")
        f.write(f"- Tasks with no dated occurrence in window: **{len(undated)}**\n")
        f.write(f"- Validation issues: **{len(issues)}**\n\n")
        f.write("Always follow your unit's manual and labels. Not professional advice.\n\n")
        f.write("## Dated schedule\n\n")
        f.write("| Due | Property | Equipment | Task | Interval | Who | Source | Citation |\n")
        f.write("|---|---|---|---|---|---|---|---|\n")
        for r in sched:
            equip = " ".join(x for x in [r["brand"], r["model"]] if x) or r["equipment_type"]
            cite = f"{r['doc_number']} p.{r['page']}" if r["doc_number"] else ""
            f.write(f"| {r['due_date']} | {md_escape(r['property'])} | {md_escape(equip)} | {md_escape(r['task'])} "
                    f"| {md_escape(r['interval_text'])} | {r['who']} | {r['source_tier']} / {r['model_match']} | {md_escape(cite)} |\n")
        f.write("\n## Licensed-pro queue\n\n")
        if pro:
            for r in pro:
                f.write(f"- {r['due_date']}: {r['task']} ({r['brand']} {r['model']}). Book a licensed/qualified pro.\n".replace("  ", " "))
        else:
            f.write("- None in this window.\n")
        f.write("\n## No fixed date / outside window\n\n")
        if undated:
            for row, note in undated:
                f.write(f"- {row.get('task','')} ({row.get('brand','')} {row.get('model','')}): {row.get('interval_text','')}. {note}.\n")
        else:
            f.write("- None.\n")
        f.write("\n## Validation\n\n")
        if issues:
            for i in issues:
                f.write(f"- {i}\n")
        else:
            f.write("- All task rows passed validation.\n")

    print(f"Wrote {csv_path} ({len(sched)} occurrences)")
    print(f"Wrote {ics_path}")
    print(f"Wrote {md_path}")
    if issues:
        print(f"Validation issues: {len(issues)}", file=sys.stderr)
        for i in issues:
            print("  - " + i, file=sys.stderr)
        if a.strict:
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
