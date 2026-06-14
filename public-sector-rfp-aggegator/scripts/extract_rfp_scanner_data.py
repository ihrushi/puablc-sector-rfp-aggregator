#!/usr/bin/env python3
"""Extract the SharePoint HTML report into JSON and CSV load files."""

from __future__ import annotations

import argparse
from pathlib import Path

from rfp_scanner_common import DEFAULT_HTML, DEFAULT_JSON, extract_report_data, write_csv, write_json


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--html-file", type=Path, default=DEFAULT_HTML)
    parser.add_argument("--json-file", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--reports-dir", type=Path, default=Path("reports"))
    parser.add_argument("--scan-start-date", help="YYYY-MM-DD. Defaults to first day of the current month.")
    parser.add_argument("--scan-end-date", help="YYYY-MM-DD. Defaults to today.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    data = extract_report_data(args.html_file, args.scan_start_date, args.scan_end_date)
    write_json(data, args.json_file)

    opportunities = data["opportunities"]
    coverage = data["regional_coverage"]
    notes = []
    for section_order, section in enumerate(data["notes"], start=1):
        for item_order, item_text in enumerate(section["items"], start=1):
            notes.append(
                {
                    "section_order": section_order,
                    "section_title": section["section_title"],
                    "item_order": item_order,
                    "item_text": item_text,
                }
            )

    write_csv(
        opportunities,
        args.reports_dir / "rfp_opportunities.csv",
        [
            "line_no",
            "region",
            "market",
            "industry",
            "agency",
            "govt_body_type",
            "notice_title",
            "notice_reference",
            "notice_url",
            "notice_link_label",
            "opportunity_type",
            "released_text",
            "due_date_text",
            "oci_fitment_score",
            "oci_fitment_band",
            "sales_play_fit",
            "cloud_infrastructure_fit",
        ],
    )
    write_csv(
        coverage,
        args.reports_dir / "rfp_regional_coverage.csv",
        ["display_order", "region", "countries_scanned", "countries_not_scanned", "result"],
    )
    write_csv(notes, args.reports_dir / "rfp_notes.csv", ["section_order", "section_title", "item_order", "item_text"])

    print(f"Extracted {len(opportunities)} opportunities, {len(coverage)} coverage rows, {len(notes)} note items")
    print(args.json_file)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
