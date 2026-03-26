"""
Search orchestration service.

Flow: scrape -> match in memory -> generate XLSX -> send email -> log
"""

import logging
import re
from dataclasses import dataclass
from datetime import date

from scraper.consulta_scraper import ComunicaScraper, Communication

logger = logging.getLogger(__name__)


def _normalize_processo(numero: str) -> str:
    """Strip all non-digit characters so masked and unmasked numbers match."""
    return re.sub(r"\D", "", numero)


@dataclass
class MatchResult:
    communication: Communication
    matched_item: str
    match_type: str


def match_by_processo(
    communications: list[Communication],
    processos: list[str],
) -> list[MatchResult]:
    """
    Match communications against a set of process numbers.
    Uses set lookup for O(1) per communication.
    Process numbers are stored without mask (only digits).
    """
    processo_set = {_normalize_processo(p) for p in processos}
    matches = []
    for comm in communications:
        numero = _normalize_processo(comm.numero_processo)
        if numero in processo_set:
            matches.append(MatchResult(
                communication=comm,
                matched_item=comm.numero_processo_formatado or comm.numero_processo,
                match_type="processo",
            ))
    return matches


def match_by_termo(
    communications: list[Communication],
    termos: list[str],
) -> list[MatchResult]:
    """Match communications where the text content contains the search term."""
    matches = []
    termos_lower = [(t, t.lower()) for t in termos]
    for comm in communications:
        texto_lower = comm.texto.lower()
        for termo_original, termo_lower in termos_lower:
            if termo_lower in texto_lower:
                matches.append(MatchResult(
                    communication=comm,
                    matched_item=termo_original,
                    match_type="termo",
                ))
                break  # avoid duplicating the same comm for multiple terms
    return matches


def match_by_pessoa(
    communications: list[Communication],
    pessoas: list[str],
) -> list[MatchResult]:
    """Match communications where a party or lawyer name matches."""
    matches = []
    pessoas_lower = [(p, p.lower()) for p in pessoas]
    for comm in communications:
        all_names = " ".join(
            d.get("nome", "") for d in comm.destinatarios
        ) + " " + " ".join(
            a.get("nome", "") for a in comm.advogados
        )
        all_names_lower = all_names.lower()
        for pessoa_original, pessoa_lower in pessoas_lower:
            if pessoa_lower in all_names_lower:
                matches.append(MatchResult(
                    communication=comm,
                    matched_item=pessoa_original,
                    match_type="pessoa",
                ))
                break
    return matches


TRIBUNAIS = [
    "CNJ", "PJeCor", "SEEU", "CJF", "CSJT", "STF", "STJ", "STM",
    "TJAC", "TJAL", "TJAM", "TJAP", "TJBA", "TJCE", "TJDFT", "TJES",
    "TJGO", "TJMA", "TJMG", "TJMMG", "TJMRS", "TJMS", "TJMSP", "TJMT",
    "TJPA", "TJPB", "TJPE", "TJPI", "TJPR", "TJRJ", "TJRN", "TJRO",
    "TJRR", "TJRS", "TJSC", "TJSE", "TJSP", "TJTO",
    "TRE-AC", "TRE-AL", "TRE-AM", "TRE-AP", "TRE-BA", "TRE-CE",
    "TRE-DF", "TRE-ES", "TRE-GO", "TRE-MA", "TRE-MG", "TRE-MS",
    "TRE-MT", "TRE-PA", "TRE-PB", "TRE-PE", "TRE-PI", "TRE-PR",
    "TRE-RJ", "TRE-RN", "TRE-RO", "TRE-RR", "TRE-RS", "TRE-SC",
    "TRE-SE", "TRE-SP", "TRE-TO",
    "TRF1", "TRF2", "TRF3", "TRF4", "TRF5", "TRF6",
    "TRT1", "TRT2", "TRT3", "TRT4", "TRT5", "TRT6", "TRT7", "TRT8",
    "TRT9", "TRT10", "TRT11", "TRT12", "TRT13", "TRT14", "TRT15",
    "TRT16", "TRT17", "TRT18", "TRT19", "TRT20", "TRT21", "TRT22",
    "TRT23", "TRT24", "TSE", "TST",
]


async def _fetch_all_by_tribunal(
    scraper: ComunicaScraper,
    target_date: date,
    tribunais: list[str] | None = None,
) -> list[Communication]:
    """
    Fetch all communications for a date, iterating by tribunal.
    This allows 50 items/page instead of 5 without filters.
    """
    all_comms: list[Communication] = []
    tribunal_list = tribunais or TRIBUNAIS

    for tribunal in tribunal_list:
        try:
            comms = await scraper.search_by_date(target_date, target_date, tribunal=tribunal)
            if comms:
                logger.info(f"  {tribunal}: {len(comms)} communications")
                all_comms.extend(comms)
        except Exception as e:
            logger.error(f"  {tribunal}: error - {e}")

    return all_comms


async def run_daily_search_for_client(
    processos: list[str],
    termos: list[str],
    pessoas: list[str],
    target_date: date | None = None,
    tribunais: list[str] | None = None,
) -> list[dict]:
    """
    Execute daily monitoring search for a client.

    Strategy:
    - For processos (4000+): fetch all comms by date per tribunal (50/page),
      then filter in memory via set lookup.
    - For termos: use API text search directly.
    - For pessoas: use API nomeParte search directly.

    Returns list of match dicts ready for XLSX generation.
    """
    if target_date is None:
        target_date = date.today()

    all_matches: list[MatchResult] = []

    async with ComunicaScraper() as scraper:
        # Strategy for processos: fetch per tribunal (50/page) and filter in memory
        if processos:
            logger.info(
                f"Fetching all communications for {target_date} "
                f"to match {len(processos)} processos (by tribunal)..."
            )
            communications = await _fetch_all_by_tribunal(scraper, target_date, tribunais)
            logger.info(f"Total fetched: {len(communications)} communications")
            matches = match_by_processo(communications, processos)
            logger.info(f"Matched {len(matches)} out of {len(processos)} monitored processos")
            all_matches.extend(matches)

        # Strategy for termos: use API text search
        for termo in termos:
            logger.info(f"Searching by termo: '{termo}'")
            results = await scraper.search_by_texto(termo, target_date, target_date)
            for comm in results:
                all_matches.append(MatchResult(
                    communication=comm,
                    matched_item=termo,
                    match_type="termo",
                ))

        # Strategy for pessoas: use API nomeParte search
        for pessoa in pessoas:
            logger.info(f"Searching by pessoa: '{pessoa}'")
            results = await scraper.search_by_parte(pessoa, target_date, target_date)
            for comm in results:
                all_matches.append(MatchResult(
                    communication=comm,
                    matched_item=pessoa,
                    match_type="pessoa",
                ))

    # Deduplicate by communication id + matched_item
    seen = set()
    unique_matches = []
    for m in all_matches:
        key = (m.communication.id, m.matched_item)
        if key not in seen:
            seen.add(key)
            unique_matches.append(m)

    logger.info(f"Total unique matches: {len(unique_matches)}")

    return [
        {
            "communication": m.communication,
            "matched_item": m.matched_item,
            "match_type": m.match_type,
        }
        for m in unique_matches
    ]
