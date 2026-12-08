# Residential Equipment Maintenance: MCP server

A small, read-only MCP server that runs over stdio. It takes a table of home-equipment maintenance tasks, where each interval and citation was copied from the equipment maker's manual, and turns it into a dated schedule. The schedule comes back as a CSV, a calendar file (.ics) and a Markdown report that includes a licensed-pro queue.

mcp-name: io.github.kamalkatul92kk-sudo/residential-equipment-maintenance

## Tools

| Tool | What it does |
|---|---|
| `build_maintenance_schedule` | Takes the tasks CSV as text, plus a start date and a window in months, and optional anchor, calendar name, baseline and strict flags. Returns `schedule_csv`, `schedule_ics` and `report_markdown` as text, along with counts and any validation issues. |
| `validate_tasks_csv` | Checks a tasks CSV for missing columns, bad schedule rules, wrong DIY-OK or Licensed pro tags, unknown source labels, and OEM rows that have no citation. |
| `list_schedule_rules` | Lists the schedule-rule syntax, the who tags, the source tiers and the model-match labels the builder accepts. |

All three tools are marked read-only (`readOnlyHint: true`, `destructiveHint: false`, `openWorldHint: false`).

## What "read-only" means here

- The server wraps `vendor/build_schedule.py` without changing it. That script writes files, so each call runs it in a private temporary folder that is deleted when the call ends.
- It never writes to a path the caller picks, never opens a path the caller supplies (input is CSV text), and never uses the network. It does not look up or download manuals.
- Results come back as text. Nothing is saved on the machine unless the user saves it.

## Run locally

```bash
pip install "mcp>=2.3,<3"
python server.py            # stdio transport; talks JSON-RPC on stdin/stdout
```

MCP client config (stdio):

```json
{
  "mcpServers": {
    "residential-equipment-maintenance": {
      "command": "python",
      "args": ["/path/to/server.py"]
    }
  }
}
```

## Task table columns

`equipment_id, property, equipment_type, brand, model, task, interval_text, schedule_rule, anchor_date, who, source_tier, model_match, doc_number, page, source_url, date_checked, evidence, notes`

Schedule rules: `every:<n><d|w|m|y>`, `first:<n><u>:then:<m><u>`, `seasonal:<season>[+<season>]`, `once:YYYY-MM-DD`, `as-needed`.

`../examples/worked-example-tasks.csv` has 3 real worked examples (an A.O. Smith gas water heater, a GE GFW550SSNWW washer and a Carrier 58MCA-series furnace). `../examples/schedule.*` and `../examples/schedule_report.md` hold the output from the command-line builder, which `test_client.py` compares against.

## Limits

The server only builds schedules from task rows you give it. Finding and reading the OEM manual is the job of the *Residential Equipment Maintenance* skill in `../residential-equipment-maintenance/`. Maintenance details are summarized from the cited sources and are not professional, safety or engineering advice. Always follow the unit's manual, labels and local codes.

## Disclosure

This server and its documentation were built with AI assistance and reviewed for accuracy against the builder's command-line output.
