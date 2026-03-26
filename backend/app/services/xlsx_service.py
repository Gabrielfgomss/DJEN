"""Generate XLSX reports from communication data."""

import re
from datetime import date
from io import BytesIO
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from scraper.consulta_scraper import Communication

HEADER_FILL = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
HEADER_FONT = Font(color="FFFFFF", bold=True, size=11)
CELL_FONT = Font(size=10)

COLUMNS = [
    ("Processo", 25),
    ("Tribunal", 10),
    ("Data Disponibilizacao", 20),
    ("Tipo Comunicacao", 20),
    ("Orgao", 30),
    ("Classe", 40),
    ("Meio", 15),
    ("Destinatarios", 40),
    ("Advogados", 40),
    ("Item Monitorado", 25),
    ("Tipo Match", 12),
]


def _strip_html(html: str) -> str:
    """Remove HTML tags from text."""
    text = re.sub(r"<[^>]+>", " ", html)
    text = re.sub(r"\s+", " ", text)
    return text.strip()[:500]


def _format_destinatarios(destinatarios: list[dict]) -> str:
    return "; ".join(d.get("nome", "") for d in destinatarios)


def _format_advogados(advogados: list[dict]) -> str:
    parts = []
    for a in advogados:
        nome = a.get("nome", "")
        oab = a.get("numero_oab", "")
        uf = a.get("uf_oab", "")
        parts.append(f"{nome} (OAB {uf} {oab})" if oab else nome)
    return "; ".join(parts)


def generate_xlsx(
    matches: list[dict],
    client_name: str,
    report_date: date,
    output_dir: Path | None = None,
) -> tuple[str, bytes]:
    """
    Generate an XLSX file from matched communications.

    Each item in matches should be a dict with:
    - communication: Communication object
    - matched_item: str (the monitored value that matched)
    - match_type: str (processo, termo, pessoa)

    Returns: (filename, file_bytes)
    """
    wb = Workbook()
    ws = wb.active
    ws.title = "Comunicacoes"

    # Header row
    for col_idx, (header, width) in enumerate(COLUMNS, 1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.column_dimensions[get_column_letter(col_idx)].width = width

    # Data rows
    for row_idx, match in enumerate(matches, 2):
        comm: Communication = match["communication"]
        ws.cell(row=row_idx, column=1, value=comm.numero_processo_formatado).font = CELL_FONT
        ws.cell(row=row_idx, column=2, value=comm.sigla_tribunal).font = CELL_FONT
        ws.cell(row=row_idx, column=3, value=comm.data_disponibilizacao).font = CELL_FONT
        ws.cell(row=row_idx, column=4, value=comm.tipo_comunicacao).font = CELL_FONT
        ws.cell(row=row_idx, column=5, value=comm.nome_orgao).font = CELL_FONT
        ws.cell(row=row_idx, column=6, value=comm.nome_classe).font = CELL_FONT
        ws.cell(row=row_idx, column=7, value=comm.meio_completo or comm.meio).font = CELL_FONT
        ws.cell(row=row_idx, column=8, value=_format_destinatarios(comm.destinatarios)).font = CELL_FONT
        ws.cell(row=row_idx, column=9, value=_format_advogados(comm.advogados)).font = CELL_FONT
        ws.cell(row=row_idx, column=10, value=match.get("matched_item", "")).font = CELL_FONT
        ws.cell(row=row_idx, column=11, value=match.get("match_type", "")).font = CELL_FONT

    # Freeze header
    ws.freeze_panes = "A2"

    # Auto-filter
    ws.auto_filter.ref = f"A1:{get_column_letter(len(COLUMNS))}{len(matches) + 1}"

    # Save to bytes
    buffer = BytesIO()
    wb.save(buffer)
    file_bytes = buffer.getvalue()

    safe_name = re.sub(r"[^\w\-]", "_", client_name)
    filename = f"DJEN_{safe_name}_{report_date.isoformat()}.xlsx"

    # Always save to reports/ directory for inspection/download
    reports_dir = output_dir or Path("reports")
    reports_dir.mkdir(parents=True, exist_ok=True)
    (reports_dir / filename).write_bytes(file_bytes)

    return filename, file_bytes
