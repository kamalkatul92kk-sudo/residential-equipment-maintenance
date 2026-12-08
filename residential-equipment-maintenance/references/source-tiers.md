# Source tiers and model-match labels

Use these exact labels in every task row and in the report. They are what makes the schedule trustworthy.

## Source tiers

| Tier | Meaning | When to use |
|---|---|---|
| `oem-manufacturer` | The PDF is served from the manufacturer's own domain (or a CDN hostname that belongs to that brand, e.g. `assets.aosmith.com`, `images.salsify.com` / `products-salsify.geappliances.com` linked from the brand's product support page). | Preferred. |
| `oem-linked-host` | The brand's support or literature page links to the PDF, even if the file is hosted on a shared literature CDN. | Acceptable. Record both the brand page and the PDF URL. |
| `oem-mirror` | A third-party or distributor copy of an OEM manual. The cover text and document number match an OEM document, but the file is not on the brand domain. | Allowed, but **label every row** as a mirror and keep looking for a manufacturer copy. |
| `generic` | Model / series could not be confirmed. Intervals come from government or standards guidance (e.g. ENERGY STAR, EPA WaterSense, DOE Energy Saver), never from a guessed brand. | Last resort. Prefix every task with **GENERIC**. |
| `user-supplied` | The human handed you a PDF, photo of a data plate, or their own notes. | Cite what they gave you; still confirm the model on the cover when a PDF is present. |

Never re-host, attach, or redistribute OEM PDFs. Cite and summarize in your own words. Prefer manufacturer sources over mirrors.

## Model-match labels

| Match | Meaning |
|---|---|
| `exact` | The cover, model list, or the manufacturer's support page names this exact model (or a model that starts with the same base, e.g. GFW550 on a GFW550SSNWW support page). |
| `series` | The cover or an internal table names the series / family that includes this model (e.g. "58MCA, 58MTA, 58MVP, 58MXA" or a TXV family that lists GSXN3). |
| `product-type` | Cover confirms the equipment type and brand, but not this model or series. Say so. Useful for older multi-model manuals. |
| `unconfirmed` | You could not confirm the model. Use only with `source_tier=generic`. |
| `n/a` | For pure generic rows that aren't tied to a brand. |

## DIY-OK vs Licensed pro

Read the OEM wording, then tag:

- **Licensed pro** when the manual says qualified servicer / trained and qualified personnel / service agency / gas utility / licensed technician, or when the task is gas burner removal, venting repair, outdoor refrigerant coil cleaning, sealed-system work, electrical repair beyond filter changes, or flood-damaged gas equipment replacement.
- **DIY-OK** when the manual addresses the homeowner / user and describes a basic care step (filters, flush/drain, anode inspection after shutoff steps, Self Clean cycle, dispenser cleaning, vacuuming dust). Still warn the human to follow the manual's safety steps; don't invent DIY steps for Licensed-pro tasks.

If the wording is ambiguous, tag **Licensed pro** and quote the sentence.

**Water-heater anode rods:** owner manuals often give the owner the inspection steps (they involve shutting off gas or power and partially draining the tank). Tag the anode check **DIY-OK** only when the manual addresses the owner and doesn't reserve it for a servicer, and add the note "Involves shutting off gas/power and partial draining; use a plumber if unsure." If the manual says qualified personnel, tag **Licensed pro**.
