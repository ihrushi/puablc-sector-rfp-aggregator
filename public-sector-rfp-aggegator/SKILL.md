---
name: public-sector-rfp-aggegator
description: Build, refresh, validate, and publish the APAC public-sector cloud infrastructure RFP scanner. Use when Codex needs to scan public procurement sources for APAC government, central bank, state, municipal, or quasi-government RFP/RFI/ITB/RFQ/BID/RA/Negotiated Procurement notices related to cloud infrastructure, score OCI fitment, tag FY27 sales plays, produce the Oracle-themed HTML page, load Oracle Autonomous Database tables, expose ORDS JSON and visit counts, publish to APEX, or update the SharePoint static page.
---

# Public-Sector-RFP-Aggegator

## Operating Rules

- Treat current RFP discovery as time-sensitive. Browse current public procurement sources before adding or changing opportunities.
- Keep the scanner limited to public-sector or public-authority buyers and cloud infrastructure scope.
- Do not publish credentials, DB wallets, generated pages with embedded personal photos, or customer/internal-only evidence to GitHub.
- Ask before live writes unless the user has explicitly approved execution for the current target. SharePoint upload, Oracle DB load, ORDS configuration, APEX publication, and scheduler changes are live writes.
- Preserve both publication paths when asked to refresh the app: SharePoint static HTML and Oracle Autonomous Database plus APEX.

## Workflow

1. Clarify the scan window, APAC coverage, allowed opportunity types, and publication targets.
2. Read [references/scope-and-scoring.md](references/scope-and-scoring.md) before adding or scoring opportunities.
3. Browse public procurement portals and direct notice pages. Capture source URL, release date, due date, buyer, government body type, industry, and opportunity type.
4. Build or update an Oracle-themed static HTML scanner page using [assets/templates/oracle-themed-scanner-template.html](assets/templates/oracle-themed-scanner-template.html) as the structural guide.
5. Keep the confirmed matches table columns aligned with the extractor: No., Region, Market, Industry, Agency, Govt body type, Notice, Type, Released, Due date, OCI fitment score, Sales play fit, Cloud infrastructure fit.
6. Add all reader caveats and decisions under one Notes section. Keep sales play labels compact: Infra, Data mgmt, AI.
7. Validate locally:
   - Inline JavaScript parses.
   - No stale copy contradicts the user request.
   - Direct RFP links that remain visible return successfully or are called out in Notes.
8. Use the bundled scripts for structured extraction and DB/APEX publication when requested. Read [references/publication-workflow.md](references/publication-workflow.md) first.
9. If Oracle Autonomous Database, ORDS, APEX, or scheduling is involved, read [references/oracle-db-apex.md](references/oracle-db-apex.md).
10. After each SharePoint or APEX write, fetch the published output and verify the specific intended change.

## Bundled Scripts

- `scripts/extract_rfp_scanner_data.py`: Extract KPIs, opportunities, regional coverage, and notes from the static HTML into JSON and CSV.
- `scripts/load_rfp_scanner_to_oracle.py`: Create or refresh `RFP_*` objects and load a scan run into Oracle Autonomous Database.
- `scripts/configure_rfp_scanner_ords.py`: Publish public ORDS data and visits endpoints.
- `scripts/publish_rfp_scanner_to_apex.py`: Recreate the public APEX shell app and upload the static HTML and JSON.
- `scripts/admin_create_rfp_scanner_schema.sql`: Admin-only helper for a dedicated schema/workspace when the supplied user cannot create users.

## Delivery Shape

Return the published SharePoint and APEX links when available. State the scan date, number of matches, countries scanned, and any portals that could not be checked. Mention validation performed and any live-write step that could not be completed.
