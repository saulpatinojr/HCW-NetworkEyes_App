"""The HCW app look for everything the report engine writes.

Colors, corners and the font are NetworkEyes' own from the design file every HCW app shares
(``apps/network-assessment-web/app/theme.css``), as they are on a light page: a report is read on paper as often as on a
screen. The font and the logo are written into each HTML report, because it is opened in two places: by WeasyPrint, and
in a browser at an address where a file beside the template does not exist.
"""

from __future__ import annotations

import base64
from pathlib import Path

from jinja2 import Environment

TEMPLATES_DIR = Path(__file__).parent / "templates"
FONT = "assets/fonts/figtree.woff2"
LOGO = "assets/logos/hcw-logo.svg"
#: The same drawing as pixels, for a slide: PowerPoint files made here take no SVG.
LOGO_PNG = "assets/logos/hcw-logo.png"
FONT_NAME = "Figtree"

INK = "#191a20"
INK_2 = "#52555e"
PAGE = "#f9fafc"
CARD = "#ffffff"
LOW = "#f4f6f9"
LINE = "#e4e6ec"
GRID = "#c4c7cf"  # a chart's guide lines: LINE is too faint once printed
PRIMARY = "#006569"
ON_PRIMARY = "#ffffff"
SOFT = "#c3e8ea"
ON_SOFT = "#003638"
TONE = "#90cacd"
RAIL = "#dcf2f3"

#: Severity: the fill, and the text that reads on it at 4.5 to 1 or more.
SEVERITY = {
    "CRITICAL": ("#ba1a1a", "#ffffff"),
    "HIGH": ("#e08e87", INK),
    "MEDIUM": ("#e2ad46", INK),
    "LOW": ("#666973", "#ffffff"),
    "INFORMATIONAL": ("#e4e6ec", INK),
}


def data_uri(path: str, kind: str, templates_dir: Path = TEMPLATES_DIR) -> str:
    """A file of the templates folder as a ``data:`` URI, or its relative address if that folder has no such file."""
    try:
        data = (templates_dir / path).read_bytes()
    except OSError:
        return path
    return f"data:{kind};base64," + base64.b64encode(data).decode("ascii")


def bare_title(title: str, rule_id: str | None) -> str:
    """A finding's title without its rule's name in brackets: a report shows the rule beside the title."""
    return title.removeprefix(f"[{rule_id}]").strip() if rule_id else title


def add_look(env: Environment, templates_dir: Path = TEMPLATES_DIR) -> Environment:
    """Give every template of ``env`` the font, the logo and the colors ``look.css`` is written with, and ``bare_title``."""
    env.globals.update(
        font_src=data_uri(FONT, "font/woff2", templates_dir),
        logo_src=data_uri(LOGO, "image/svg+xml", templates_dir),
        severity_colors=SEVERITY,
    )
    env.filters["bare_title"] = bare_title
    return env
