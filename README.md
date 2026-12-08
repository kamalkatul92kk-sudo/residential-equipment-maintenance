# Residential Equipment Maintenance (OEM-Cited)

**ProGoals** · Texas · License: MIT (see [LICENSE](LICENSE))

An AI agent skill, plus a small read-only MCP server. Give an agent an appliance or home-system make and model. It finds the manufacturer's own manual, confirms the model on the cover, and returns a maintenance schedule where every task has:

- the **interval in the manual's own words**
- a **DIY-OK** or **Licensed pro** tag, taken from the manual's wording ("qualified servicer only")
- **citations**: document number, printed page, URL, date checked

It also builds a **CSV** and a **calendar file (.ics)** a homeowner or small landlord can use.

## Why not just ask an AI chatbot?

Generic answers and manufacturers often disagree, and manufacturers disagree with each other by model line:

| Source | Water-heater sediment advice |
|---|---|
| A.O. Smith residential gas water heater manual 315628-002, p. 21 | Drain and flush **every 6 months** |
| EPA WaterSense, Home Maintenance (checked 2026-12-07) | Flush **once a year** |
| DOE Energy Saver guide (2022), PDF page 22 | Drain **a quart every 3 months**, "follow the manufacturer's directions" |

Refrigerators show the same thing. One GE manual says clean the condenser coils at least once a year (Pub 49-60066, p. 12). A GE bottom-freezer manual covering PFE/GFE/DFE/PFH/GNE/GYE/PYE/PWE models (Pub 49-60716-4) gives no condenser-cleaning interval. This skill makes the agent **cite the page for your model** instead of averaging advice.

## What's in this repository

```
residential-equipment-maintenance/
├── README.md                            this file
├── llms.txt                             short machine-readable summary for agents and crawlers
├── LICENSE                              MIT, Copyright (c) 2026 Kamal Katul
├── glama.json, Dockerfile               listing metadata and build file for Glama
├── residential-equipment-maintenance/   the agent skill (SKILL.md format)
│   ├── SKILL.md                         workflow, labels, schedule rules, output checklist, edge cases
│   ├── scripts/build_schedule.py        tasks CSV → schedule.csv + schedule.ics + schedule_report.md
│   ├── assets/tasks_template.csv        input template
│   ├── assets/report_template.md        report template
│   └── references/
│       ├── search-playbook.md           how to find and confirm OEM manuals
│       ├── source-tiers.md              source tiers, model-match labels, DIY/pro tagging
│       └── generic-fallback.md          labeled generic intervals (ENERGY STAR, EPA WaterSense, DOE)
├── mcp-server/                          read-only stdio MCP server around build_schedule.py
│   ├── server.py                        3 tools: build_maintenance_schedule, validate_tasks_csv, list_schedule_rules
│   ├── vendor/build_schedule.py         unchanged copy of the skill's builder
│   ├── server.json                      metadata for the official MCP Registry
│   ├── pyproject.toml, requirements.txt, src/   optional pip packaging
│   └── README.md
└── examples/                            three real models, fetched and cited on Dec 7, 2026
```

## Install the skill

Copy the `residential-equipment-maintenance/` folder into your agent's skills folder (for example `~/.claude/skills/` for Claude-style agents). The folder name matches the `name` in the SKILL.md frontmatter, as the Agent Skills format requires.

Then ask, for example: "Here's my furnace: Carrier 58MCA. Build my 2027 maintenance schedule and tell me which tasks need a pro."

## Run the MCP server (optional)

```bash
pip install "mcp>=2.3,<3"
python mcp-server/server.py          # stdio
```

Details: [mcp-server/README.md](mcp-server/README.md). The MCP bundle (`residential-equipment-maintenance-mcp.mcpb`) is attached to the GitHub release.

## How the agent uses the skill

1. Collect brand, model (data plate), optional install date and property label.
2. Find the manual: manufacturer site → brand-linked document host → labeled mirror → labeled generic fallback.
3. Confirm the model: `exact`, `series`, `product-type` or `unconfirmed`. A mirror's file name never counts as confirmation.
4. Extract maintenance tasks with intervals, DIY-OK / Licensed pro, and citations.
5. Fill the tasks CSV and run the builder:
   ```
   python3 residential-equipment-maintenance/scripts/build_schedule.py tasks.csv --start 2027-01-01 --months 12 --outdir .
   ```
6. Hand the human the report, `schedule.csv` and `schedule.ics`, and list any flags (mirror used, product-type match, missing install date).

## Requirements

- An agent that can search the web and read PDFs.
- Optional: Python 3.8+ for the schedule builder (standard library only, no network). The MCP server needs Python 3.10+ and the `mcp` package.

## Worked example (summary)

Three real units, all sources fetched on Dec 7, 2026:

| Unit | Manual | Source tier | Model match | Key finding |
|---|---|---|---|---|
| A.O. Smith residential gas water heater | 315628-002 | oem-manufacturer | product-type | Flush every 6 months (p. 21); anode after max 3 years, then annually (p. 20) |
| GE front-load washer GFW550SSNWW | 49-3000368 Rev 4 | oem-linked-host | exact | Self Clean monthly (p. 20); hoses every 5 years (p. 20) |
| Carrier 58MCA-series gas furnace | OM58-114 (2004) | oem-mirror | series | Filter every 3–4 weeks, DIY (p. 7); annual pro check-up (p. 10) |

Details: [examples/WORKED-EXAMPLE.md](examples/WORKED-EXAMPLE.md).

## Limits

- If the manual can't be found, or the model can't be confirmed, the output is labeled **GENERIC** and uses government guidance.
- Some manufacturer sites block scripted downloads (Whirlpool returned 403). The agent should try a browser or the brand's support page.
- Without an install date, repeating tasks start at the schedule window's start and are marked that way. Multi-year tasks (e.g. anode after 3 years) get no date until the install date is known.
- Residential equipment only. Not professional, safety or engineering advice. Always follow your unit's manual and labels.
- **Third-party materials:** manufacturer manuals cited in this repository belong to their manufacturers and are not included. Brand names identify equipment only.

## Disclosure

This skill, the MCP server, the examples and this documentation were built with AI assistance and checked against the cited manuals on Dec 7, 2026.
