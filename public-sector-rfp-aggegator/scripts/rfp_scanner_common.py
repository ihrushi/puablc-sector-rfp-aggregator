#!/usr/bin/env python3
"""Shared extraction helpers for the APAC public-sector RFP scanner."""

from __future__ import annotations

import csv
import json
import re
from dataclasses import dataclass
from datetime import date, datetime, timezone
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path.cwd()
DEFAULT_HTML = PROJECT_ROOT / "apac-public-sector-cloud-rfp-june-2026.html"
DEFAULT_JSON = PROJECT_ROOT / "reports" / "rfp_scanner_data.json"


def clean_text(value: str) -> str:
    value = unescape(value)
    value = re.sub(r"[ \t\r\f\v]+", " ", value)
    value = re.sub(r" *\n *", "\n", value)
    value = re.sub(r"\n{2,}", "\n", value)
    return value.strip()


def flatten_text(value: str) -> str:
    return re.sub(r"\s+", " ", clean_text(value)).strip()


def extract_between(html: str, start_marker: str, end_marker: str) -> str:
    start = html.find(start_marker)
    if start < 0:
        raise ValueError(f"Could not find marker: {start_marker}")
    end = html.find(end_marker, start)
    if end < 0:
        raise ValueError(f"Could not find end marker after: {start_marker}")
    return html[start : end + len(end_marker)]


def extract_next_table_after(html: str, heading: str) -> str:
    start = html.find(heading)
    if start < 0:
        raise ValueError(f"Could not find heading: {heading}")
    table_start = html.find("<table", start)
    table_end = html.find("</table>", table_start)
    if table_start < 0 or table_end < 0:
        raise ValueError(f"Could not find table after heading: {heading}")
    return html[table_start : table_end + len("</table>")]


@dataclass
class Cell:
    text: str
    links: list[dict[str, str]]


class TableParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.rows: list[list[Cell]] = []
        self.header_rows: list[list[Cell]] = []
        self._in_cell = False
        self._cell_tag = ""
        self._cell_parts: list[str] = []
        self._cell_links: list[dict[str, str]] = []
        self._current_row: list[Cell] = []
        self._row_is_header = False
        self._active_link_href: str | None = None
        self._active_link_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = {key: value or "" for key, value in attrs}
        if tag == "tr":
            self._current_row = []
            self._row_is_header = False
        elif tag in {"td", "th"}:
            self._in_cell = True
            self._cell_tag = tag
            self._cell_parts = []
            self._cell_links = []
            self._row_is_header = self._row_is_header or tag == "th"
        elif tag == "br" and self._in_cell:
            self._cell_parts.append("\n")
        elif tag == "a" and self._in_cell:
            self._active_link_href = attrs_dict.get("href", "")
            self._active_link_parts = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._in_cell and self._active_link_href is not None:
            link_text = flatten_text("".join(self._active_link_parts))
            self._cell_links.append({"href": self._active_link_href, "text": link_text})
            self._active_link_href = None
            self._active_link_parts = []
        elif tag in {"td", "th"} and self._in_cell:
            self._current_row.append(Cell(clean_text("".join(self._cell_parts)), self._cell_links))
            self._in_cell = False
            self._cell_tag = ""
            self._cell_parts = []
            self._cell_links = []
        elif tag == "tr" and self._current_row:
            if self._row_is_header:
                self.header_rows.append(self._current_row)
            else:
                self.rows.append(self._current_row)
            self._current_row = []
            self._row_is_header = False

    def handle_data(self, data: str) -> None:
        if not self._in_cell:
            return
        self._cell_parts.append(data)
        if self._active_link_href is not None:
            self._active_link_parts.append(data)

    def handle_entityref(self, name: str) -> None:
        self.handle_data(f"&{name};")

    def handle_charref(self, name: str) -> None:
        self.handle_data(f"&#{name};")


class NotesParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.sections: list[dict[str, Any]] = []
        self._current_section: dict[str, Any] | None = None
        self._capture_tag: str | None = None
        self._parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"h3", "li"}:
            self._capture_tag = tag
            self._parts = []

    def handle_endtag(self, tag: str) -> None:
        if tag != self._capture_tag:
            return
        text = flatten_text("".join(self._parts))
        if tag == "h3" and text:
            self._current_section = {"section_title": text, "items": []}
            self.sections.append(self._current_section)
        elif tag == "li" and text and self._current_section is not None:
            self._current_section["items"].append(text)
        self._capture_tag = None
        self._parts = []

    def handle_data(self, data: str) -> None:
        if self._capture_tag:
            self._parts.append(data)

    def handle_entityref(self, name: str) -> None:
        self.handle_data(f"&{name};")

    def handle_charref(self, name: str) -> None:
        self.handle_data(f"&#{name};")


def parse_table(table_html: str) -> tuple[list[str], list[list[Cell]]]:
    parser = TableParser()
    parser.feed(table_html)
    if not parser.header_rows:
        raise ValueError("Table has no header row")
    headers = [flatten_text(cell.text) for cell in parser.header_rows[-1]]
    return headers, parser.rows


def cell_map(headers: list[str], row: list[Cell]) -> dict[str, Cell]:
    return {headers[index]: row[index] for index in range(min(len(headers), len(row)))}


def parse_notice(cell: Cell) -> dict[str, str | None]:
    lines = [line.strip() for line in cell.text.split("\n") if line.strip()]
    title = lines[0] if lines else ""
    reference_lines = [line for line in lines[1:] if not line.lower().startswith("direct ")]
    direct_link = next((link for link in cell.links if link.get("href", "").startswith("http")), None)
    return {
        "notice_title": title,
        "notice_reference": " | ".join(reference_lines) if reference_lines else None,
        "notice_url": direct_link["href"] if direct_link else None,
        "notice_link_label": direct_link["text"] if direct_link else None,
    }


def parse_fitment(cell: Cell) -> dict[str, Any]:
    match = re.search(r"(\d{1,3})\s*/\s*100", cell.text)
    score = int(match.group(1)) if match else None
    band = None
    for candidate in ("High", "Medium", "Low"):
        if re.search(rf"\b{candidate}\b", cell.text, flags=re.IGNORECASE):
            band = candidate
            break
    return {"oci_fitment_score": score, "oci_fitment_band": band}


def parse_kpis(html: str) -> list[dict[str, Any]]:
    pattern = re.compile(
        r'<div class="kpi-tile">\s*<span class="kpi-value">([^<]+)</span>\s*'
        r'<span class="kpi-label">([^<]+)</span>',
        re.S,
    )
    kpis = []
    for index, match in enumerate(pattern.finditer(html), start=1):
        raw_value = flatten_text(match.group(1)).replace(",", "")
        value = int(raw_value) if raw_value.isdigit() else raw_value
        kpis.append(
            {
                "display_order": index,
                "kpi_name": flatten_text(match.group(2)),
                "kpi_value": value,
            }
        )
    return kpis


def parse_title(html: str, tag: str) -> str:
    match = re.search(rf"<{tag}[^>]*>(.*?)</{tag}>", html, flags=re.S | re.I)
    return flatten_text(match.group(1)) if match else ""


def parse_subtitle(html: str) -> str:
    header_match = re.search(r"<header[\s\S]*?</header>", html, flags=re.I)
    if not header_match:
        return ""
    match = re.search(r"<h1[\s\S]*?</h1>\s*<p[^>]*>(.*?)</p>", header_match.group(0), flags=re.S | re.I)
    return flatten_text(match.group(1)) if match else ""


def default_scan_window(today: date | None = None) -> tuple[str, str]:
    today = today or date.today()
    return today.replace(day=1).isoformat(), today.isoformat()


def extract_report_data(
    html_path: Path = DEFAULT_HTML,
    scan_start_date: str | None = None,
    scan_end_date: str | None = None,
) -> dict[str, Any]:
    default_start, default_end = default_scan_window()
    scan_start_date = scan_start_date or default_start
    scan_end_date = scan_end_date or default_end
    html = html_path.read_text(encoding="utf-8")
    confirmed_html = extract_between(html, '<table id="confirmed-matches-table">', "</table>")
    headers, rows = parse_table(confirmed_html)

    opportunities = []
    for row in rows:
        mapped = cell_map(headers, row)
        notice = parse_notice(mapped["Notice"])
        fitment = parse_fitment(mapped["OCI fitment score"])
        opportunities.append(
            {
                "line_no": int(flatten_text(mapped["No."].text)),
                "region": flatten_text(mapped["Region"].text),
                "market": flatten_text(mapped["Market"].text),
                "industry": flatten_text(mapped["Industry"].text),
                "agency": flatten_text(mapped["Agency"].text),
                "govt_body_type": flatten_text(mapped["Govt body type"].text),
                **notice,
                "opportunity_type": flatten_text(mapped["Type"].text),
                "released_text": flatten_text(mapped["Released"].text),
                "due_date_text": flatten_text(mapped["Due date"].text),
                **fitment,
                "sales_play_fit": flatten_text(mapped["Sales play fit"].text),
                "cloud_infrastructure_fit": flatten_text(mapped["Cloud infrastructure fit"].text),
            }
        )

    coverage_html = extract_next_table_after(html, "<h2>Regional Coverage</h2>")
    coverage_headers, coverage_rows = parse_table(coverage_html)
    regional_coverage = []
    for index, row in enumerate(coverage_rows, start=1):
        mapped = cell_map(coverage_headers, row)
        regional_coverage.append(
            {
                "display_order": index,
                "region": flatten_text(mapped["Region"].text),
                "countries_scanned": flatten_text(mapped["Countries Scanned"].text),
                "countries_not_scanned": flatten_text(mapped["Countries not scanned"].text),
                "result": flatten_text(mapped["Result"].text),
            }
        )

    notes_html = extract_between(html, "<h2>Notes</h2>", "</section>")
    notes_parser = NotesParser()
    notes_parser.feed(notes_html)

    return {
        "metadata": {
            "report_title": parse_title(html, "h1"),
            "subtitle": parse_subtitle(html),
            "source_file": html_path.name,
            "extracted_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "scan_start_date": scan_start_date,
            "scan_end_date": scan_end_date,
        },
        "kpis": parse_kpis(html),
        "opportunities": opportunities,
        "regional_coverage": regional_coverage,
        "notes": notes_parser.sections,
    }


def write_json(data: dict[str, Any], path: Path = DEFAULT_JSON) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_csv(rows: list[dict[str, Any]], path: Path, fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def load_json(path: Path = DEFAULT_JSON) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))
