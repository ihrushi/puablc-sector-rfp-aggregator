# Oracle Autonomous Database and APEX

## Objects

The loader creates a scan-run model:

- `RFP_SCAN_RUNS`
- `RFP_KPIS`
- `RFP_OPPORTUNITIES`
- `RFP_REGIONAL_COVERAGE`
- `RFP_NOTES`
- `RFP_CURRENT_SCAN_RUN`
- `RFP_CURRENT_KPIS`
- `RFP_CURRENT_OPPORTUNITIES`
- `RFP_CURRENT_REGIONAL_COVERAGE`
- `RFP_CURRENT_NOTES`

The ORDS script also creates:

- `RFP_PAGE_VISITS`
- `RFP_PAGE_VISITS_PAGE_IX`
- `RFP_PAGE_VISITS_SESSION_IX`

`RFP_PAGE_VISITS` stores anonymous visit events. The public endpoint should display visits, not page count.

## Load Sequence

```bash
python public-sector-rfp-aggegator/scripts/load_rfp_scanner_to_oracle.py \
  --data-json reports/rfp_scanner_data.json \
  --wallet-dir /path/to/wallet \
  --dsn codex01_low \
  --user Hrushi \
  --password-prompt \
  --wallet-password-same-as-db
```

Use `--schema EXISTING_SCHEMA` only when the connected user has privileges for that schema.

## ORDS Sequence

```bash
python public-sector-rfp-aggegator/scripts/configure_rfp_scanner_ords.py \
  --wallet-dir /path/to/wallet \
  --dsn codex01_low \
  --user Hrushi \
  --ords-base-url https://example.adb.region.oraclecloudapps.com/ords \
  --password-prompt \
  --wallet-password-same-as-db
```

Use `--ords-base-url`, `--schema-alias`, and `--base-path` to print and verify the expected public URL.

## Security

- Keep DB passwords out of shell history and repo files. Prefer `--password-prompt` or short-lived environment variables.
- Keep wallets out of Git. Do not copy `.zip`, wallet folders, `tnsnames.ora`, or credential files into the skill repo.
- The admin schema script requires an ADMIN-level account. Do not run it with a normal app user and do not hard-code generated schema passwords.
