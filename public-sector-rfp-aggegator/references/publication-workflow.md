# Publication Workflow

## Local Refresh

Run from a working project folder that contains the scanner HTML.

```bash
python public-sector-rfp-aggegator/scripts/extract_rfp_scanner_data.py \
  --html-file apac-public-sector-cloud-rfp-june-2026.html \
  --scan-start-date YYYY-MM-DD \
  --scan-end-date YYYY-MM-DD
```

Validate the generated files under `reports/` before loading Oracle:

- `reports/rfp_scanner_data.json`
- `reports/rfp_opportunities.csv`
- `reports/rfp_regional_coverage.csv`
- `reports/rfp_notes.csv`

## SharePoint Publication

Use the SharePoint connector for the configured OneDrive or SharePoint target. Upload the HTML as `text/html`, then fetch it back and check the exact changed strings or sections.

Keep these target values outside the skill and pass them from the active user request or deployment runbook:

- Hostname
- Site path
- Folder path
- File name

Do not assume upload success from metadata alone; fetch and verify.

## APEX Publication

After Oracle data load and ORDS refresh, run:

```bash
python public-sector-rfp-aggegator/scripts/publish_rfp_scanner_to_apex.py \
  --wallet-dir /path/to/wallet \
  --dsn codex01_low \
  --user Hrushi \
  --workspace HRUSHI \
  --apex-base-url https://example.adb.region.oraclecloudapps.com/ords \
  --app-id 110 \
  --password-prompt \
  --wallet-password-same-as-db
```

Use `--apex-base-url` or `APEX_BASE_URL` when targeting a different APEX ORDS base URL.

## Verification

- Fetch the APEX static HTML URL and grep for expected new strings and removed stale strings.
- Fetch the SharePoint file and check the same strings.
- Fetch the ORDS `data/` endpoint to confirm the latest scan run is visible.
- Fetch the ORDS `visits/` endpoint to confirm it returns `pageKey` and `visits`.

## Scheduling

For weekday 10:00 IST refreshes, prefer a scheduler that runs in a controlled environment with wallet access and network access. The job should:

1. Run the scan and update the HTML.
2. Extract JSON/CSV.
3. Load Oracle data.
4. Configure or verify ORDS.
5. Publish APEX.
6. Publish SharePoint.
7. Log success, failures, source coverage gaps, and validation checks.
