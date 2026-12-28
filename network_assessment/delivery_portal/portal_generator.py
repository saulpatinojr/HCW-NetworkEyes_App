"""Phase F — Portal Generator.

Builds a self-contained static HTML delivery portal for a single engagement.
The portal is a single `index.html` file that lists all deliverables from
the DeliverableManifest with download links, staleness badges, and metadata.

Design:
  - Zero JavaScript dependencies — pure HTML + inline CSS
  - Staleness badge: shown when deliverable checksum != current FindingsReport checksum
  - Download links are pre-signed URLs (S3) or SAS tokens (Azure Blob) injected at publish time
  - Portal file itself is uploaded alongside deliverables
  - Print-ready: @media print styles included

DD-013: Staleness detection.
  Each DeliverableRecord stores findings_checksum at render time.
  PortalGenerator computes current FindingsReport checksum and compares.
  Stale records get a visible warning badge in the portal HTML.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from network_assessment.report_engine.deliverable_manifest import DeliverableManifest
from network_assessment.report_engine.look import TEMPLATES_DIR, add_look

logger = logging.getLogger("network_assessment.portal.generator")

_BYTES_PER_UNIT = 1024

# MIME types per extension — must be set on every uploaded file (Gap #14)
CONTENT_TYPES: dict[str, str] = {
    ".pdf": "application/pdf",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    ".html": "text/html; charset=utf-8",
    ".json": "application/json",
}


@dataclass
class PortalEntry:
    """A single deliverable entry in the portal download table."""

    label: str
    format: str
    lang: str
    size_bytes: int | None
    rendered_at: str
    download_url: str  # pre-signed URL or SAS token injected at publish
    is_stale: bool = False  # DD-013: True if rendered before last analysis run
    stale_reason: str = ""  # human-readable explanation


_PORTAL_TEMPLATE = """\
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>NetworkEyes delivery portal: {{ engagement_id }}</title>
<style>
{% include "look.css" %}
  .scroll { overflow-x: auto; }
  .badge-stale { background: #e2ad46; }
  .badge-current { background: #d1e8cb; color: #193612; }
  .size { color: #52555e; }
  footer { margin-top: 32px; color: #52555e; font-size: 14px; }
</style>
</head>
<body>
<header class="report-head">
  <img src="{{ logo_src }}" alt="Hybrid Cloud Works">
  <h1>Cloud Network Assessment: delivery portal</h1>
  <p class="meta">Engagement <strong>{{ engagement_id }}</strong>, published {{ published_at }}, expires {{ expires_at }}</p>
</header>

{% if has_stale %}
<div class="callout-critical">
  <strong>One or more deliverables are stale.</strong>
  The findings report was re-analyzed after these files were rendered.
  Re-run <code>network-assessment report generate</code> and <code>network-assessment publish</code> to refresh.
</div>
{% endif %}

<div class="scroll">
<table>
  <thead>
    <tr>
      <th>Deliverable</th>
      <th>Format</th>
      <th>Language</th>
      <th>Rendered</th>
      <th>Size</th>
      <th>Status</th>
      <th>Download</th>
    </tr>
  </thead>
  <tbody>
    {% for entry in entries %}
    <tr>
      <td>{{ entry.label }}</td>
      <td><span class="badge">{{ entry.format | upper }}</span></td>
      <td>{{ entry.lang | upper }}</td>
      <td>{{ entry.rendered_at }}</td>
      <td class="size">{{ entry.size_bytes | filesizeformat if entry.size_bytes else '—' }}</td>
      <td>
        {% if entry.is_stale %}
        <span class="badge badge-stale" title="{{ entry.stale_reason }}">Stale</span>
        {% else %}
        <span class="badge badge-current">Current</span>
        {% endif %}
      </td>
      <td><a class="dl-link" href="{{ entry.download_url }}">Download</a></td>
    </tr>
    {% endfor %}
  </tbody>
</table>
</div>

<footer>
  Prepared by Saul Patino Jr., AWS SA Professional, Azure Solutions Architect Expert<br>
  Engagement data will be permanently deleted 90 days after delivery per data handling policy.
</footer>
</body>
</html>
"""


class PortalGenerator:
    """Generates the static portal index.html from a manifest + signed URLs."""

    def generate(
        self,
        manifest: DeliverableManifest,
        entries: list[PortalEntry],
        published_at: str,
        expires_at: str,
        output_path: Path,
    ) -> Path:
        """Render portal HTML and write to output_path. Returns path."""
        env = add_look(Environment(loader=FileSystemLoader(str(TEMPLATES_DIR)), autoescape=True))
        # Jinja2 filesizeformat filter
        env.filters["filesizeformat"] = self._filesizeformat
        template = env.from_string(_PORTAL_TEMPLATE)

        has_stale = any(e.is_stale for e in entries)
        html = template.render(
            engagement_id=manifest.engagement_id,
            published_at=published_at,
            expires_at=expires_at,
            entries=entries,
            has_stale=has_stale,
        )
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(html, encoding="utf-8")
        logger.info(
            "Portal index written: %s (%d entries, stale=%s)", output_path, len(entries), has_stale
        )
        return output_path

    @staticmethod
    def _filesizeformat(value: int) -> str:
        """Human-readable file size."""
        # Division makes this a float, so it cannot be the int parameter itself.
        size = float(value)
        for unit in ["B", "KB", "MB", "GB"]:
            if size < _BYTES_PER_UNIT:
                return f"{size:.0f} {unit}"
            size /= _BYTES_PER_UNIT
        return f"{size:.1f} TB"

    @staticmethod
    def build_entries(
        manifest: DeliverableManifest,
        signed_urls: dict[str, str],
        current_findings_checksum: str,
    ) -> list[PortalEntry]:
        """Build PortalEntry list from manifest records + signed URLs.

        signed_urls: mapping of record.path -> pre-signed URL or SAS token
        current_findings_checksum: SHA-256 of current FindingsReport JSON (DD-013)
        """
        entries = []
        for record in manifest.records:
            is_stale = (
                record.findings_checksum is not None
                and record.findings_checksum != current_findings_checksum
            )
            entries.append(
                PortalEntry(
                    label=record.label,
                    format=record.format,
                    lang=record.lang,
                    size_bytes=record.size_bytes,
                    rendered_at=record.rendered_at,
                    download_url=signed_urls.get(record.path, "#"),
                    is_stale=is_stale,
                    stale_reason=(
                        "Rendered before latest analysis run. Re-generate reports."
                        if is_stale
                        else ""
                    ),
                )
            )
        return entries
