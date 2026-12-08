# Finding the OEM manual (residential only)

Scope: homeowner / small-landlord residential equipment. Never frame the work as commercial HVAC, facilities, or building systems.

## Search order

1. **Manufacturer support / literature page** for the brand + exact model.
2. **Manufacturer CDN / literature host** linked from that page (Salsify, brand DAM, brand literature library).
3. **Clearly labeled mirror** (distributor, retailer literature desk) only if 1–2 fail. Say "mirror" in every row.
4. **Generic fallback** (see `generic-fallback.md`) when the model still can't be confirmed.

## Search queries that work

- `"<brand>" "<model>" "owner's manual" OR "use and care" OR "user's information" filetype:pdf`
- `"<brand>" "<model>" site:<brand-domain>`
- `"<doc number>"` once you have a publication / part number from a cover
- For older Carrier / Bryant / Payne residential literature, the shared literature CDN `shareddocs.com/hvac/docs/...` often still hosts Form OM… / IM… PDFs; treat it as a mirror/linked host and say so.

## Confirm before you extract

On the cover or first pages, confirm:

1. Brand name
2. Equipment type (residential gas water heater, front-load washer, multipoise condensing gas furnace, …)
3. Exact model, series list, or product-type statement
4. Document / publication / part number and revision or print date

If the cover is a product-type manual with no model list, set `model_match=product-type` and say so in the report.

## Fetch tips

- Prefer a browser-like User-Agent. Some brand sites return **403** to bare scripts (confirmed: Whirlpool dishwasher W10836808 on whirlpool.com). A browser-capable agent can often open those; a plain `curl` cannot.
- There is **no predictable model → URL formula**. GE uses hashed CDN paths; Goodman / Carrier often sit on distributor or literature CDNs. Search, then confirm the cover.
- Do not download OEM PDFs into the skill package or into anything you redistribute. Read them, cite them, discard or keep only for the human's private use if they ask.

## Extract

From the maintenance / care / homeowner section:

- Task name (your paraphrase)
- Interval in the manual's own wording, then a machine rule (`every:6m`, `seasonal:spring+fall`, `first:3y:then:1y`, `as-needed`)
- DIY-OK or Licensed pro (see `source-tiers.md`)
- Document number, printed page number (not PDF index if they differ), URL, date checked
- One short evidence sentence (paraphrase preferred; short quote only when the interval hinges on exact words)

Skip installation-only steps, parts lists, and French/Spanish duplicates when the English section already covers the interval.
