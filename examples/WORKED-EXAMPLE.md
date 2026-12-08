# Worked example: three real residential models

Run date: **Monday, Dec 7, 2026 (CT)**. Every source URL below was fetched from the box on that date.
Method: web search for the brand + model, download the PDF, read it with `pdftotext`, confirm the cover, and pull the maintenance tasks with their printed page numbers.
No OEM PDFs are included in this package. We cite them and summarize in our own words.

Output files from this run (same folder):
- `worked-example-tasks.csv`: the cited task rows (input to the builder)
- `schedule.csv`: 51 dated occurrences, Jan 1 to Dec 31, 2027
- `schedule.ics`: the same occurrences as all-day calendar events
- `schedule_report.md`: summary, Licensed-pro queue, tasks with no fixed date

Command used:
```
python3 ../residential-equipment-maintenance/scripts/build_schedule.py worked-example-tasks.csv \
  --start 2027-01-01 --months 12 --outdir . --name "Worked example: home equipment 2027" --strict
```
Result: `Validation issues: 0`.

---

## Example 1: A.O. Smith residential gas water heater (product-type match)

**User input:** Brand A.O. Smith, residential gas water heater. No model number given.

| Field | Finding |
|---|---|
| Document | Instruction Manual, "RESIDENTIAL GAS WATER HEATERS", **315628-002**, printed 0315 |
| URL | https://assets.aosmith.com/damroot/Original/10004/315628.pdf |
| Fetch | HTTP 200, PDF (checked 2026-12-07) |
| Source tier | `oem-manufacturer` (A.O. Smith's own asset domain) |
| Model match | `product-type`: the cover confirms brand and equipment type but lists no model numbers |

**Tasks extracted**

| Task | Manual wording (short) | Who | Page |
|---|---|---|---|
| Drain and flush tank | "drained and flushed every 6 months to remove sediment" | DIY-OK | 21 |
| Inspect anode rod | "after a maximum of three years and annually thereafter"; softened water: annually | DIY-OK | 20 |
| Operate T&P relief valve | "must be manually operated at least once a year" | DIY-OK | 20 |
| Visual inspection of venting system | "At least once a year a visual inspection should be made of the venting system" | DIY-OK (visual); correction by gas utility = Licensed pro | 19 |
| Visual inspection of main and pilot burner | "At least once a year a visual inspection should be made of the main burner and pilot burner" | DIY-OK (visual); burner removal = service agency = Licensed pro | 19 |
| Vacuum around base | "on a regular basis" | DIY-OK | 19 |

**Flag:** product-type match. A.O. Smith has other model lines with different flush intervals (our Nov 27 research found a Lowe's-sold A.O. Smith line whose manual says "after the first 6 months, then at least annually"). Ask the human for the model on the rating plate above the gas control valve before treating this as final.

**Why it beats a generic answer:** generic guidance disagrees with this manual. EPA WaterSense says flush once a year; DOE Energy Saver says drain a quart every 3 months. This manual says every 6 months.

---

## Example 2: GE front-load washer GFW550SSNWW (exact match)

**User input:** GE GFW550SSNWW.

| Field | Finding |
|---|---|
| Document | Owner's Manual & Installation Instructions, washers, **49-3000368 Rev 4** |
| Found via | GE Appliances product support page `products.geappliances.com/appliance/gea-specs/GFW550SSNWW/support`, link labeled "GFW550SSNWW Owner's Manual" |
| PDF URL | https://images.salsify.com/image/upload/s--vwQ64Zap--/3db47a3dd4328304c8b5bad0ae62d24f2166ec55.pdf |
| Fetch | HTTP 200, PDF (checked 2026-12-07) |
| Source tier | `oem-linked-host` (document host linked from the brand's support page) |
| Model match | `exact`: the brand's model support page links it, and the cover lists **GFW550** among PFW955, PFW950, PFW870, GFW850, GFW655, GFW650, GFW550, GFW510, GFW350 |

**Tasks extracted**

| Task | Manual wording (short) | Who | Page |
|---|---|---|---|
| Run Self Clean cycle | "at a minimum, once per month or about every 40 wash cycles" | DIY-OK | 20 |
| Clean dispenser drawer area | "Residue should be removed once or twice a month" | DIY-OK | 21 |
| Replace water supply hoses | "All hoses should be replaced every 5 years of use" | DIY-OK (or plumber) | 20 |
| Inspect water inlet hoses | "Periodically inspect…" | DIY-OK, as-needed | 20 |
| Inspect door gasket fold | no interval stated | DIY-OK, as-needed | 20 |
| Clean pump filter | "To retrieve lost items, clean out the pump filter" | DIY-OK, as-needed | 21 |

**Lesson:** the PDF host isn't on geappliances.com, but the brand's own model page links it. That's why the skill has an `oem-linked-host` tier instead of calling it a mirror.

---

## Example 3: Carrier multipoise condensing gas furnace 58MCA series (series match, mirror)

**User input:** Carrier 58MCA (series).

| Field | Finding |
|---|---|
| Document | User's Information Manual for Operation and Maintenance, **Form OM58-114**, copyright 2004 Carrier Corporation |
| URL | https://www.shareddocs.com/hvac/docs/1009/Public/08/OM58-114.pdf |
| Fetch | HTTP 200, PDF (checked 2026-12-07) |
| Source tier | `oem-mirror`: the document is Carrier's, but we didn't confirm that shareddocs.com is linked from carrier.com |
| Model match | `series`: the cover lists **58MCA, 58MTA, 58MVP, 58MXA** |

**Tasks extracted**

| Task | Manual wording (short) | Who | Page |
|---|---|---|---|
| Check air filter, clean if necessary | "checked every 3 or 4 weeks and cleaned if necessary" | DIY-OK | 7 |
| Replace disposable media filter | "at least once a year"; check or replace before each heating and cooling season | DIY-OK | 7 |
| Professional check-up | "have a trained service specialist give your furnace a professional check-up annually" | Licensed pro | 10 |
| Clean condensate removal system | "should be cleaned annually by a qualified service agency" | Licensed pro | 10 |

**Safety split from the manual, p. 7:** "Untrained personnel can perform basic maintenance functions such as cleaning and replacing air filters. All other operations must be performed by trained and qualified service agency personnel."

**Flag:** it's a 2004 document. Tell the human to check for a newer revision for their exact unit.

---

## Source-check lesson: Goodman GSXN3 (mirror file name ≠ model confirmation)

The earlier research used a distributor-mirror PDF whose file name says "GSXN3 SERIES - INSTALLATION MANUAL":
https://hacspace.sfo3.digitaloceanspaces.com/pdfs/Goodman/GSXN/GSXN3%20SERIES%20-%20INSTALLATION%20MANUAL.pdf

- The document itself (P/N **IO-449K**, March 2022) never mentions GSXN3 in its text (checked with `pdftotext` on all 24 pages).
- Its "Homeowner's Routine Maintenance Recommendations" section is on **p. 22**: bi-annual checkup by a qualified servicer before heating and cooling seasons; check filters at least once a month; outdoor coil cleaning "Qualified Servicer Only".
- A second mirror copy from a retailer, https://theacoutlet.com/cdn/shop/files/Installation-Guide-Goodman-GSXN3.pdf, is a **different document** (P/N **IOG-4036B**, December 2022, 16 pages). It mentions GSXN3 only in a TXV superheat-settings caption on p. 10, and its homeowner maintenance section is on **p. 12**.

**Rule this teaches:** never confirm a model from a URL or file name. Confirm from text inside the document, or from the brand's own model page. If neither names the model, label the match `product-type` or fall back to `generic`.

## Script-blocked lesson: Whirlpool

https://www.whirlpool.com/content/dam/global/documents/201606/owners-manual-W10836808-RevA.pdf returned **HTTP 403** to a plain fetch again on 2026-12-07. The skill tells the agent to try a browser tool or the brand's support page before giving up.

## What the schedule shows

- 51 dated occurrences in 2027 across the three units, including monthly washer Self Clean and dispenser cleaning, 3-week furnace filter checks, the 6-month water-heater flush (Jan 1 and Jul 1), and annual water-heater checks (Jan 1).
- **Licensed-pro queue:** 2 items on Oct 1, 2027 (Carrier professional check-up and condensate cleaning), placed on the fall planning date.
- **No fixed date:** anode rod (needs install date: first after 3 years), hose replacement every 5 years (needs install date), and as-needed tasks (housekeeping, hose inspection, gasket, pump filter).
- Dates for repeating tasks with no install date start at the window start (Jan 1, 2027) and say so in `occurrence_note`.
