"""PDF ingestion, section-aware sliding window chunking, and sample policy seeder."""

from __future__ import annotations

import re
import uuid
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from pypdf import PdfReader
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from app.core.config import settings
from app.core.logging import logger
from app.schemas.domain import PageDocument, PolicyChunk

SECTION_HEADER_RE = re.compile(
    r"^(?:Section|Clause|Article)?\s*(\d+(?:\.\d+){0,3})\s*[-:—]?\s*([A-Z][^\n]{2,80})$",
    re.MULTILINE,
)


def _wrap_text_lines(text: str, max_chars: int = 88) -> List[str]:
    """Simple word-wrapper for ReportLab PDF generation."""
    lines: List[str] = []
    for paragraph in text.split("\n"):
        if not paragraph.strip():
            lines.append("")
            continue
        words = paragraph.split()
        current = ""
        for word in words:
            if len(current) + len(word) + 1 <= max_chars:
                current = f"{current} {word}".strip()
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)
    return lines


def _write_multipage_pdf(output_path: Path, title: str, pages: List[str]) -> None:
    """Render a multi-page realistic policy PDF using ReportLab."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(output_path), pagesize=letter)
    width, height = letter

    for page_idx, page_body in enumerate(pages, start=1):
        c.setFont("Helvetica-Bold", 13)
        c.drawString(50, height - 48, f"{title}  |  Page {page_idx} of {len(pages)}")
        c.setLineWidth(0.5)
        c.line(50, height - 56, width - 50, height - 56)

        y = height - 80
        for line in _wrap_text_lines(page_body, max_chars=86):
            if y < 60:
                break
            if SECTION_HEADER_RE.match(line.strip()):
                c.setFont("Helvetica-Bold", 10.5)
            else:
                c.setFont("Helvetica", 10)
            c.drawString(50, y, line)
            y -= 15

        c.setFont("Helvetica-Oblique", 8.5)
        c.drawString(50, 32, f"Confidential Enterprise Policy Corpus — {output_path.name}")
        c.showPage()

    c.save()


def seed_sample_policies(target_dir: Optional[Path] = None) -> List[Path]:
    """Generate realistic Master Service Agreement and Data Privacy SLA PDFs if absent."""
    policies_dir = target_dir or settings.SAMPLE_POLICIES_DIR
    policies_dir.mkdir(parents=True, exist_ok=True)

    msa_path = policies_dir / "master_service_agreement.pdf"
    sla_path = policies_dir / "data_privacy_sla.pdf"

    msa_pages = [
        (
            "Section 1.1 - Scope and Governing Definitions\n"
            "This Master Service Agreement (MSA) establishes the binding commercial and operational "
            "framework between Enterprise Client (acting as Data Controller) and Service Provider "
            "(acting as Data Processor). All obligations under SLA Tier 1 services are governed by "
            "the hierarchy of clauses defined herein.\n\n"
            "Section 4.1 - Data Controller and Sub-Processor Governance\n"
            "The Data Controller retains exclusive authority over personal and regulated enterprise "
            "datasets. The Service Provider shall not engage any third-party Sub-Processor without "
            "prior written authorization and a binding Data Processing Addendum. Any approved "
            "Sub-Processor is subject to the same security controls and audit obligations."
        ),
        (
            "Section 8.4 - Liability Caps and Indemnification\n"
            "Except for breaches of confidentiality, gross negligence, or unauthorized Sub-Processor "
            "transfers under Clause 4.1, the aggregate liability of either party shall not exceed "
            "12 months of fees paid under the applicable Order Form. Indemnification claims arising "
            "from data breaches require written notice within the designated Notice Window.\n\n"
            "Section 9.2 - Notice Window Requirements\n"
            "A formal Notice Window of 48 hours applies to any confirmed security incident or "
            "material SLA Tier 1 degradation. Failure to deliver notice within the 48-hour Notice "
            "Window voids force majeure relief for the unreported period."
        ),
        (
            "Section 12.1 - Force Majeure Event and Exceptions\n"
            "Neither party shall be liable for delays caused by a verified Force Majeure Event, "
            "including natural disasters, sovereign embargoes, or grid-wide telecommunications "
            "failures. However, Clause 12.1 explicitly EXCLUDES cloud provider misconfigurations, "
            "preventable Sub-Processor outages, and expired security certificates. A Force Majeure "
            "Event OVERRIDES standard uptime penalties only when the 48-hour Notice Window in "
            "Clause 9.2 is satisfied."
        ),
        (
            "Section 14.2.1 - SLA Tier 1 Breach and Liquidated Damages\n"
            "For SLA Tier 1 production workloads requiring 99.99% monthly availability, any "
            "unexcused downtime exceeding 4.32 minutes per calendar month TRIGGERS_PENALTY in the "
            "form of Liquidated Damages equal to 10% of monthly recurring fees per 0.1% shortfall, "
            "capped at 35% of monthly fees. Liquidated Damages are the exclusive financial remedy "
            "unless a Sub-Processor breach under Clause 4.1 is established."
        ),
    ]

    sla_pages = [
        (
            "Section 2.1 - Incident Notification and Notice Window\n"
            "Under the Data Privacy SLA, the Data Controller must be notified by the Service "
            "Provider within a strict 24-hour preliminary Notice Window for any suspected personal "
            "data exposure, followed by a 48-hour root-cause report referencing Clause 9.2 of the "
            "Master Service Agreement.\n\n"
            "Section 3.3 - Sub-Processor Audit and Override Controls\n"
            "The Data Controller may conduct annual SOC 2 Type II and ISO 27001 compliance audits "
            "of any Sub-Processor. If a Sub-Processor fails remediation within 30 days, the Data "
            "Controller has the right to override and terminate Sub-Processor delegation immediately."
        ),
        (
            "Section 5.1 - SLA Tier 1 Uptime and Service Credit Schedule\n"
            "SLA Tier 1 availability is measured continuously at 1-minute intervals. Uptime below "
            "99.99% but above 99.90% triggers a 10% service credit; uptime below 99.90% triggers "
            "Liquidated Damages of 25% under Clause 14.2.1. Scheduled maintenance windows announced "
            "7 days in advance are excluded from downtime calculations.\n\n"
            "Section 6.4 - Cross-Border Transfer Safeguards\n"
            "All Sub-Processor data transfers outside the European Economic Area require Standard "
            "Contractual Clauses (SCCs) and encryption-at-rest using customer-managed keys."
        ),
    ]

    if not msa_path.exists():
        _write_multipage_pdf(msa_path, "Master Service Agreement (MSA-2026)", msa_pages)
        logger.info("Seeded sample policy PDF: %s", msa_path)
    if not sla_path.exists():
        _write_multipage_pdf(sla_path, "Data Privacy & SLA Guidelines (SLA-2026)", sla_pages)
        logger.info("Seeded sample policy PDF: %s", sla_path)

    return [msa_path, sla_path]


class PDFParserService:
    """Parses PDFs into page-indexed documents and section-aware overlapping chunks."""

    def __init__(
        self,
        chunk_size: int = settings.CHUNK_SIZE,
        chunk_overlap: int = settings.CHUNK_OVERLAP,
    ) -> None:
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def parse_pdf_file(
        self,
        pdf_path: Path,
        policy_id: Optional[str] = None,
        policy_name: Optional[str] = None,
    ) -> Tuple[List[PageDocument], List[PolicyChunk]]:
        """Extract text per page and produce section-aware sliding window chunks."""
        reader = PdfReader(str(pdf_path))
        resolved_policy_id = policy_id or pdf_path.stem.lower().replace(" ", "_")
        resolved_policy_name = policy_name or pdf_path.name

        pages: List[PageDocument] = []
        all_chunks: List[PolicyChunk] = []

        current_section = "General Provisions"
        current_clause = "1.0"

        for page_index, page in enumerate(reader.pages, start=1):
            raw_text = (page.extract_text() or "").strip()
            if not raw_text:
                continue

            page_chunks, current_section, current_clause = self._chunk_page_text(
                raw_text=raw_text,
                policy_id=resolved_policy_id,
                policy_name=resolved_policy_name,
                page_number=page_index,
                default_section=current_section,
                default_clause=current_clause,
            )

            pages.append(
                PageDocument(
                    policy_id=resolved_policy_id,
                    policy_name=resolved_policy_name,
                    page_number=page_index,
                    raw_text=raw_text,
                    chunks=page_chunks,
                )
            )
            all_chunks.extend(page_chunks)

        return pages, all_chunks

    def _chunk_page_text(
        self,
        raw_text: str,
        policy_id: str,
        policy_name: str,
        page_number: int,
        default_section: str,
        default_clause: str,
    ) -> Tuple[List[PolicyChunk], str, str]:
        """Split a page into section-aware sliding windows preserving exact offsets."""
        sections: List[Tuple[int, int, str, str]] = []
        matches = list(SECTION_HEADER_RE.finditer(raw_text))

        if not matches:
            sections.append((0, len(raw_text), default_section, default_clause))
        else:
            if matches[0].start() > 0:
                sections.append((0, matches[0].start(), default_section, default_clause))
            for idx, m in enumerate(matches):
                start = m.start()
                end = matches[idx + 1].start() if idx + 1 < len(matches) else len(raw_text)
                clause_id = m.group(1).strip()
                section_title = f"Section {clause_id} - {m.group(2).strip()}"
                sections.append((start, end, section_title, clause_id))

        chunks: List[PolicyChunk] = []
        last_section = default_section
        last_clause = default_clause

        step = max(1, self.chunk_size - self.chunk_overlap)
        for sec_start, sec_end, sec_title, clause_id in sections:
            last_section = sec_title
            last_clause = clause_id
            segment = raw_text[sec_start:sec_end].strip()
            if not segment:
                continue

            if len(segment) <= self.chunk_size:
                chunks.append(
                    PolicyChunk(
                        chunk_id=f"{policy_id}_p{page_number}_{uuid.uuid4().hex[:8]}",
                        policy_id=policy_id,
                        policy_name=policy_name,
                        page_number=page_number,
                        section_title=sec_title,
                        clause_id=clause_id,
                        text=segment,
                        character_start=sec_start,
                        character_end=sec_end,
                    )
                )
                continue

            cursor = sec_start
            while cursor < sec_end:
                window_end = min(sec_end, cursor + self.chunk_size)
                # Try to end on a word boundary when not at section end
                if window_end < sec_end:
                    space_idx = raw_text.rfind(" ", cursor, window_end)
                    if space_idx > cursor + (self.chunk_size // 2):
                        window_end = space_idx

                window_text = raw_text[cursor:window_end].strip()
                if window_text:
                    chunks.append(
                        PolicyChunk(
                            chunk_id=f"{policy_id}_p{page_number}_{uuid.uuid4().hex[:8]}",
                            policy_id=policy_id,
                            policy_name=policy_name,
                            page_number=page_number,
                            section_title=sec_title,
                            clause_id=clause_id,
                            text=window_text,
                            character_start=cursor,
                            character_end=window_end,
                        )
                    )
                if window_end >= sec_end:
                    break
                cursor = max(cursor + 1, window_end - self.chunk_overlap)

        return chunks, last_section, last_clause
