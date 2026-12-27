"""Phase E — Presentation Deck Builder (PPTX).

Builds a 10-section executive PPTX deck using python-pptx, in the HCW app look (``look.py``): the app's bar at the side
with the logo, white cards on a near-white page, NetworkEyes' aqua and the Figtree font. A slide file cannot carry a
font, so a computer without Figtree shows its own sans-serif font in its place.

Slide sections (in order):
  1. Cover — engagement ID, date
  2. Engagement Overview — scope, platforms, discovery dates
  3. Methodology — three-tier model, discovery approach, data handling
  4. Executive Summary — findings by severity (a chart that can be edited)
  5. Critical Findings — one slide per CRITICAL finding (max 10 slides)
  6. High Findings — one slide per HIGH finding (max 10 slides)
  7. Key Recommendations — top 5, one per slide
  8. Architecture Diagrams — where the drawings are (linked from Phase B)
  9. Remediation Roadmap — short-term / medium-term / long-term
  10. Appendix — full finding table (rule ID, resource, severity, framework)
"""

from __future__ import annotations

import logging
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from network_assessment.core.findings_schema import FindingSeverity, FindingsReport
from network_assessment.report_engine import look

logger = logging.getLogger("network_assessment.report.pptx")

# The page, in inches: 16 by 9, the bar at the side, and the column every slide's content stands in.
_WIDTH, _HEIGHT = 13.33, 7.5
_LEFT, _CONTENT_WIDTH = 1.95, 10.83
_CARD_TOP, _CARD_HEIGHT = 1.75, 5.2
_PAD = 0.4
_ROWS_PER_SLIDE = 11
#: A long observed state is shortened on its slide; the technical report has it whole.
_MAX_FACT = 420


class _Deck:
    """The deck's own parts. python-pptx is optional, so it is imported when a deck is built, not with this module."""

    def __init__(self) -> None:
        from pptx import Presentation
        from pptx.util import Inches

        self.prs = Presentation()
        self.prs.slide_width = Inches(_WIDTH)
        self.prs.slide_height = Inches(_HEIGHT)
        self._set_theme()

    def _set_theme(self) -> None:
        """The font and colors of the file's own theme, so text and shapes someone adds later match."""
        from lxml import etree
        from pptx.opc.constants import RELATIONSHIP_TYPE

        part = self.prs.slide_master.part.part_related_by(RELATIONSHIP_TYPE.THEME)
        root = etree.fromstring(part.blob)
        ns = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}
        for face in root.findall(".//a:majorFont/a:latin", ns) + root.findall(
            ".//a:minorFont/a:latin", ns
        ):
            face.set("typeface", look.FONT_NAME)
        accents = (look.PRIMARY, look.TONE, look.INK_2, *(c for c, _ in look.SEVERITY.values()))
        colors = {"dk2": look.INK, "lt2": look.PAGE, "hlink": look.PRIMARY, "folHlink": look.INK_2}
        colors |= {f"accent{i}": color for i, color in enumerate(accents[:6], start=1)}
        for name, color in colors.items():
            slot = root.find(f".//a:clrScheme/a:{name}", ns)
            if slot is not None:
                slot.clear()
                etree.SubElement(slot, f"{{{ns['a']}}}srgbClr", val=color.lstrip("#").upper())
        part._blob = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)

    @staticmethod
    def _rgb(color: str) -> Any:
        from pptx.dml.color import RGBColor

        return RGBColor.from_string(color.lstrip("#").upper())

    def shape(  # noqa: PLR0913 — a box is its place, its size and its look
        self,
        slide: Any,
        left: float,
        top: float,
        width: float,
        height: float,
        fill: str,
        *,
        radius: float = 0.25,
        line: str | None = None,
    ) -> Any:
        """A rounded box; ``radius`` is in inches, so every card has the same corners whatever its size."""
        from pptx.enum.shapes import MSO_SHAPE
        from pptx.oxml.ns import qn
        from pptx.util import Inches, Pt

        box = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height)
        )
        box.adjustments[0] = min(0.5, radius / min(width, height))
        box.fill.solid()
        box.fill.fore_color.rgb = self._rgb(fill)
        box.shadow.inherit = False
        style = box._element.find(qn("p:style"))
        if style is not None:  # a shape's default style brings a shadow and a font color of its own
            box._element.remove(style)
        if line:
            box.line.color.rgb = self._rgb(line)
            box.line.width = Pt(0.75)
        else:
            box.line.fill.background()
        return box

    def text(  # noqa: PLR0913 — a text box is its place, its size and its look
        self,
        slide: Any,
        left: float,
        top: float,
        width: float,
        height: float,
        lines: Sequence[str | tuple[str, str]],
        *,
        size: float = 16,
        color: str = look.INK,
        bold: bool = False,
        gap: float = 6,
    ) -> Any:
        """Paragraphs. A pair is a name, in the quiet color, and what follows it on the same line."""
        from pptx.util import Inches

        box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
        self.write(box.text_frame, lines, size=size, color=color, bold=bold, gap=gap)
        return box

    def write(  # noqa: PLR0913 — as text() above
        self,
        frame: Any,
        lines: Sequence[str | tuple[str, str]],
        *,
        size: float,
        color: str = look.INK,
        bold: bool = False,
        gap: float = 6,
        inset: float = 0,
    ) -> None:
        from pptx.util import Inches, Pt

        frame.word_wrap = True
        frame.margin_left = frame.margin_right = Inches(inset)
        frame.margin_top = frame.margin_bottom = 0
        for i, line in enumerate(lines):
            paragraph = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
            paragraph.space_after = Pt(gap)
            name, words = line if isinstance(line, tuple) else ("", line)
            for part, shade in ((f"{name}: " if name else "", look.INK_2), (words, color)):
                if part:
                    run = paragraph.add_run()
                    run.text = part
                    run.font.size = Pt(size)
                    run.font.bold = bold
                    run.font.color.rgb = self._rgb(shade)

    def pill(self, slide: Any, left: float, top: float, words: str, colors: tuple[str, str]) -> Any:
        from pptx.enum.text import MSO_ANCHOR, PP_ALIGN

        fill, ink = colors
        box = self.shape(slide, left, top, 0.55 + 0.11 * len(words), 0.38, fill, radius=0.19)
        self.write(box.text_frame, [words], size=14, color=ink, bold=True, gap=0)
        box.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        box.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
        return box

    def slide(self, title: str, *, cover: bool = False) -> Any:
        """A slide with the page's color, the bar at the side and its title in the layout's own title box."""
        from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
        from pptx.util import Inches

        slide = self.prs.slides.add_slide(self.prs.slide_layouts[5])  # title only
        background = slide.background.fill
        background.solid()
        background.fore_color.rgb = self._rgb(look.PAGE)
        self.shape(slide, 0.3, 0.3, 1.2, _HEIGHT - 0.6, look.RAIL, radius=0.4)
        logo = look.TEMPLATES_DIR / look.LOGO_PNG
        if logo.is_file():
            picture = slide.shapes.add_picture(
                str(logo), Inches(0.5), Inches(0.5), Inches(0.8), Inches(0.8)
            )
            picture._element.nvPicPr.cNvPr.set("descr", "Hybrid Cloud Works")
        if not cover:
            number = self.text(
                slide, 0.3, _HEIGHT - 0.8, 1.2, 0.3, [str(len(self.prs.slides))], size=14, bold=True
            )
            number.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER

        heading = slide.shapes.title
        top, height = (2.0, 1.7) if cover else (0.5, 1.0)
        heading.left, heading.top = Inches(_LEFT), Inches(top)
        heading.width, heading.height = Inches(_CONTENT_WIDTH), Inches(height)
        self.write(heading.text_frame, [title], size=48 if cover else 28, bold=True, gap=0)
        heading.text_frame.vertical_anchor = MSO_ANCHOR.BOTTOM if cover else MSO_ANCHOR.MIDDLE
        heading.text_frame.paragraphs[0].alignment = PP_ALIGN.LEFT
        return slide

    def card_slide(
        self, title: str, lines: Sequence[str | tuple[str, str]], *, size: float = 18
    ) -> Any:
        """A slide whose content is one white card."""
        slide = self.slide(title)
        self.card(slide, _LEFT, _CARD_TOP, _CONTENT_WIDTH, _CARD_HEIGHT)
        self.text(
            slide,
            _LEFT + _PAD,
            _CARD_TOP + _PAD,
            _CONTENT_WIDTH - 2 * _PAD,
            _CARD_HEIGHT - 2 * _PAD,
            lines,
            size=size,
            gap=12,
        )
        return slide

    def card(self, slide: Any, left: float, top: float, width: float, height: float) -> Any:
        return self.shape(slide, left, top, width, height, look.CARD, line=look.LINE)

    def cards(
        self, slide: Any, items: Sequence[tuple[str, str]], *, columns: int, height: float
    ) -> None:
        """A grid of cards, each a name and what it says. The first is in the app's color: start there."""
        gap = 0.25
        width = (_CONTENT_WIDTH - gap * (columns - 1)) / columns
        for i, (name, words) in enumerate(items):
            left = _LEFT + (i % columns) * (width + gap)
            top = _CARD_TOP + (i // columns) * (height + gap)
            if i == 0:
                self.shape(slide, left, top, width, height, look.SOFT)
            else:
                self.card(slide, left, top, width, height)
            ink = look.ON_SOFT if i == 0 else look.INK
            inner = width - 2 * _PAD
            self.text(
                slide, left + _PAD, top + 0.35, inner, 0.45, [name], size=22, color=ink, bold=True
            )
            self.text(
                slide, left + _PAD, top + 0.95, inner, height - 1.2, [words], size=18, color=ink
            )

    def table_slide(
        self,
        title: str,
        head: Sequence[str],
        rows: Sequence[Sequence[str]],
        widths: Sequence[float],
    ) -> Any:
        """A slide with a table that stays a table in PowerPoint."""
        from pptx.enum.text import MSO_ANCHOR
        from pptx.util import Inches

        slide = self.slide(title)
        frame = slide.shapes.add_table(
            len(rows) + 1,
            len(head),
            Inches(_LEFT),
            Inches(_CARD_TOP),
            Inches(sum(widths)),
            Inches(0.42 * (len(rows) + 1)),
        )
        table = frame.table
        table.horz_banding = False
        for column, width in zip(table.columns, widths, strict=True):
            column.width = Inches(width)
        for r, row in enumerate([head, *rows]):
            for c, words in enumerate(row):
                cell = table.cell(r, c)
                cell.fill.solid()
                cell.fill.fore_color.rgb = self._rgb(look.SOFT if r == 0 else look.CARD)
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                cell.margin_top = cell.margin_bottom = Inches(0.05)
                ink = look.ON_SOFT if r == 0 else look.INK
                self.write(
                    cell.text_frame, [words], size=12, color=ink, bold=r == 0, gap=0, inset=0
                )
                cell.margin_left = cell.margin_right = Inches(0.12)
        return slide

    def severity_chart(self, slide: Any, counts: Sequence[tuple[str, int]]) -> None:
        """How many findings of each severity, as a chart PowerPoint can edit."""
        from pptx.chart.data import CategoryChartData
        from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
        from pptx.util import Inches, Pt

        data = CategoryChartData()
        data.categories = [name.capitalize() for name, _ in counts]
        data.add_series("Findings", [count for _, count in counts])
        chart = slide.shapes.add_chart(
            XL_CHART_TYPE.BAR_CLUSTERED,
            Inches(_LEFT + 3.5),
            Inches(_CARD_TOP + 0.2),
            Inches(_CONTENT_WIDTH - 3.8),
            Inches(_CARD_HEIGHT - 0.4),
            data,
        ).chart
        chart.has_legend = chart.has_title = False
        chart.font.size = Pt(16)
        chart.font.color.rgb = self._rgb(look.INK)
        chart.category_axis.reverse_order = True  # the worst first, at the top
        chart.category_axis.format.line.fill.background()
        chart.category_axis.has_major_gridlines = False
        chart.value_axis.visible = False
        chart.value_axis.has_major_gridlines = False
        chart.value_axis.minimum_scale = 0
        plot = chart.plots[0]
        plot.gap_width = 60
        plot.has_data_labels = True
        plot.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
        plot.data_labels.font.size = Pt(18)
        plot.data_labels.font.bold = True
        for i, (name, _) in enumerate(counts):
            fill = plot.series[0].points[i].format.fill
            fill.solid()
            fill.fore_color.rgb = self._rgb(look.SEVERITY[name][0])


def _cut(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def _shorten(text: str) -> str:
    """An observed state that fits its card, saying where the rest is."""
    if len(text) <= _MAX_FACT:
        return text
    return text[:_MAX_FACT].rsplit(" ", 1)[0] + "… (whole in the technical report)"


def _frameworks(finding: Any, *, first_only: bool = False) -> str:
    """The frameworks a finding maps to. An older finding names its control, a newer one the control's id."""
    names = [
        f"{m.framework} {m.control or m.control_id or ''}".strip()
        for m in finding.framework_mappings
    ]
    return ", ".join(names[:1] if first_only else names) or "none"


class PresentationDeckBuilder:
    """Builds the 10-section PPTX engagement deck."""

    def build(self, report: FindingsReport, output_path: Path) -> Path:
        """Build PPTX and write to output_path. Returns path."""
        try:
            deck = _Deck()
        except ImportError:
            logger.warning(
                "python-pptx not installed. PPTX skipped. Install with: pip install python-pptx"
            )
            return output_path

        by_severity = {
            severity.name: [f for f in report.findings if f.severity == severity]
            for severity in (
                FindingSeverity.CRITICAL,
                FindingSeverity.HIGH,
                FindingSeverity.MEDIUM,
                FindingSeverity.LOW,
            )
        }
        critical, high = by_severity["CRITICAL"], by_severity["HIGH"]

        self._opening(deck, report)
        self._summary(deck, report, by_severity)
        for finding in critical[:10] + high[:10]:
            self._finding(deck, finding)
        for finding in (critical + high)[:5]:
            recs = [r.text for r in (finding.recommendations or [])[:2]] or [
                "See technical report for full recommendations."
            ]
            slide = deck.slide(f"Recommendation: {look.bare_title(finding.title, finding.rule_id)}")
            steps = [(f"Step {i}", text) for i, text in enumerate(recs, start=1)]
            if len(steps) == 1:
                steps = [("What to do", recs[0])]
            deck.cards(slide, steps, columns=1, height=2.45)
        self._closing(deck, report)

        deck.prs.save(str(output_path))
        logger.info("PPTX deck written: %s (%d slides)", output_path, len(deck.prs.slides))
        return output_path

    @staticmethod
    def _opening(deck: _Deck, report: FindingsReport) -> None:
        cover = deck.slide("Cloud Network Assessment", cover=True)
        deck.text(
            cover,
            _LEFT,
            3.95,
            _CONTENT_WIDTH,
            1.6,
            [f"Engagement {report.engagement_id}", f"Generated {report.generated_at}"],
            size=20,
            color=look.INK_2,
        )
        deck.text(
            cover,
            _LEFT,
            6.45,
            _CONTENT_WIDTH,
            0.4,
            ["Prepared by Saul Patino Jr., AWS SAP, Azure SAE"],
            size=14,
            color=look.INK_2,
        )
        overview = deck.slide("Engagement overview")
        deck.cards(
            overview,
            [
                ("Engagement", str(report.engagement_id)),
                ("Findings", str(report.total_count)),
                ("Generated", str(report.generated_at)),
                ("Schema version", str(report.schema_version)),
            ],
            columns=2,
            height=2.0,
        )
        methodology = deck.slide("Methodology")
        deck.cards(
            methodology,
            [
                (
                    "Discovery",
                    "Read-only STS AssumeRole (AWS) and DefaultAzureCredential (Azure)",
                ),
                ("Analysis", "Observed-state findings: facts only, no assumptions"),
                ("Frameworks", "AWS Well-Architected, Azure WAF, NIST CSF, CIS Benchmarks"),
                ("Data handling", "Credentials never written to disk. Data retained 90 days."),
            ],
            columns=2,
            height=2.45,
        )

    @staticmethod
    def _summary(deck: _Deck, report: FindingsReport, by_severity: dict[str, list[Any]]) -> None:
        slide = deck.slide("Executive summary: findings by severity")
        deck.card(slide, _LEFT, _CARD_TOP, _CONTENT_WIDTH, _CARD_HEIGHT)
        deck.shape(slide, _LEFT + _PAD, _CARD_TOP + _PAD, 2.7, _CARD_HEIGHT - 2 * _PAD, look.SOFT)
        deck.text(
            slide,
            _LEFT + _PAD + 0.3,
            _CARD_TOP + _PAD + 0.3,
            2.2,
            1.1,
            [str(report.total_count)],
            size=60,
            color=look.ON_SOFT,
            bold=True,
            gap=0,
        )
        deck.text(
            slide,
            _LEFT + _PAD + 0.3,
            _CARD_TOP + _PAD + 1.4,
            2.2,
            0.5,
            ["findings in all"],
            color=look.ON_SOFT,
        )
        deck.severity_chart(slide, [(name, len(found)) for name, found in by_severity.items()])

    @staticmethod
    def _finding(deck: _Deck, finding: Any) -> None:
        name = finding.severity.value.upper()
        slide = deck.slide(look.bare_title(finding.title, finding.rule_id))
        # What was seen, large, on the left; where it was seen, on the right.
        wide, gap = 6.6, 0.25
        narrow = _CONTENT_WIDTH - wide - gap
        deck.card(slide, _LEFT, _CARD_TOP, wide, _CARD_HEIGHT)
        deck.pill(slide, _LEFT + _PAD, _CARD_TOP + _PAD, name.capitalize(), look.SEVERITY[name])
        deck.text(
            slide,
            _LEFT + _PAD,
            _CARD_TOP + _PAD + 0.65,
            wide - 2 * _PAD,
            _CARD_HEIGHT - 2 * _PAD - 0.65,
            [_shorten(finding.observed_state.fact)],
            size=20,
        )
        deck.shape(
            slide, _LEFT + wide + gap, _CARD_TOP, narrow, _CARD_HEIGHT, look.LOW, line=look.LINE
        )
        deck.text(
            slide,
            _LEFT + wide + gap + 0.3,
            _CARD_TOP + _PAD,
            narrow - 0.6,
            _CARD_HEIGHT - 2 * _PAD,
            [
                ("Resource", _cut(finding.resource_id, 150)),
                ("Type", finding.resource_type),
                ("Account or subscription", finding.account_id),
                ("Region", finding.region),
                ("Rule", finding.rule_id),
                ("Frameworks", _cut(_frameworks(finding), 160)),
            ],
            size=14,
            gap=10,
        )

    @staticmethod
    def _closing(deck: _Deck, report: FindingsReport) -> None:
        diagrams = deck.slide("Architecture diagrams, in the deliverables folder")
        deck.cards(
            diagrams,
            [
                ("draw.io", "The network topology, which can be edited."),
                ("Mermaid", "Diagrams as text, which can be kept under version control."),
                ("PNG", "Pictures of the diagrams, ready to paste."),
            ],
            columns=3,
            height=3.0,
        )
        roadmap = deck.slide("Remediation roadmap")
        deck.cards(
            roadmap,
            [
                ("0 to 30 days", "Remediate all critical findings."),
                ("30 to 90 days", "Remediate high findings and implement flow logs."),
                ("90 to 180 days", "Address medium findings, WAF tuning and DX redundancy."),
            ],
            columns=3,
            height=3.0,
        )

        rows = [
            (
                f.rule_id,
                _cut(f.resource_id, 90),
                f.severity.value.capitalize(),
                _cut(_frameworks(f, first_only=True), 40),
            )
            for f in report.findings
        ]
        pages = [rows[i : i + _ROWS_PER_SLIDE] for i in range(0, len(rows), _ROWS_PER_SLIDE)]
        for number, page in enumerate(pages, start=1):
            deck.table_slide(
                "Appendix: every finding"
                + (f" ({number} of {len(pages)})" if len(pages) > 1 else ""),
                ("Rule", "Resource", "Severity", "Framework"),
                page,
                (1.8, 5.4, 1.3, 2.33),
            )
        if not rows:
            deck.card_slide("Appendix: every finding", ["No findings in this report."])
