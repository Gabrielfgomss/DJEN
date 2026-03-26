"""
Scraper for comunicaapi.pje.jus.br REST API.

Discovered via recon: the SPA at comunica.pje.jus.br calls this public JSON API.
No browser automation needed - direct HTTP requests via httpx.

API Rules:
- Rate limit: 20 requests/minute
- Max 5 items/page without filters
- With filter (siglaTribunal, texto, nomeParte, nomeAdvogado, numeroOab, numeroProcesso):
  up to 50 items/page
- count field caps at 10000 when real count is higher
"""

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import date
from typing import Any

import httpx

logger = logging.getLogger(__name__)

API_BASE = "https://comunicaapi.pje.jus.br/api/v1/comunicacao"
MAX_ITEMS_PER_PAGE = 50
MAX_ITEMS_PER_PAGE_NO_FILTER = 5
RATE_LIMIT_DELAY = 3.5  # seconds between requests (20 req/min = 3s, adding buffer)


@dataclass
class ScraperStats:
    total_requests: int = 0
    total_items_fetched: int = 0
    errors: int = 0
    pages_fetched: int = 0


@dataclass
class Communication:
    id: int
    numero_processo: str
    numero_processo_formatado: str
    data_disponibilizacao: str
    sigla_tribunal: str
    tipo_comunicacao: str
    nome_orgao: str
    nome_classe: str
    meio: str
    meio_completo: str
    status: str
    ativo: bool
    texto: str
    link: str
    hash: str
    destinatarios: list[dict] = field(default_factory=list)
    advogados: list[dict] = field(default_factory=list)

    @classmethod
    def from_api(cls, item: dict) -> "Communication":
        destinatarios = [
            {"nome": d.get("nome", ""), "polo": d.get("polo", "")}
            for d in item.get("destinatarios", [])
        ]
        advogados = [
            {
                "nome": a.get("advogado", {}).get("nome", ""),
                "numero_oab": a.get("advogado", {}).get("numero_oab", ""),
                "uf_oab": a.get("advogado", {}).get("uf_oab", ""),
            }
            for a in item.get("destinatarioadvogados", [])
        ]
        return cls(
            id=item["id"],
            numero_processo=item.get("numero_processo", ""),
            numero_processo_formatado=item.get("numeroprocessocommascara", ""),
            data_disponibilizacao=item.get("data_disponibilizacao", ""),
            sigla_tribunal=item.get("siglaTribunal", ""),
            tipo_comunicacao=item.get("tipoComunicacao", ""),
            nome_orgao=item.get("nomeOrgao", ""),
            nome_classe=item.get("nomeClasse", ""),
            meio=item.get("meio", ""),
            meio_completo=item.get("meiocompleto", ""),
            status=item.get("status", ""),
            ativo=item.get("ativo", True),
            texto=item.get("texto", ""),
            link=item.get("link", ""),
            hash=item.get("hash", ""),
            destinatarios=destinatarios,
            advogados=advogados,
        )


class ComunicaScraper:
    """Client for the comunicaapi.pje.jus.br REST API."""

    def __init__(self, rate_limit_delay: float = RATE_LIMIT_DELAY):
        self.rate_limit_delay = rate_limit_delay
        self.stats = ScraperStats()
        self._client: httpx.AsyncClient | None = None

    async def __aenter__(self):
        self._client = httpx.AsyncClient(
            timeout=30,
            headers={"Accept": "application/json"},
        )
        return self

    async def __aexit__(self, *args):
        if self._client:
            await self._client.aclose()

    async def _request(self, params: dict[str, Any]) -> dict:
        """Make a rate-limited API request."""
        if not self._client:
            raise RuntimeError("Use as async context manager")

        self.stats.total_requests += 1
        if self.stats.total_requests > 1:
            await asyncio.sleep(self.rate_limit_delay)

        logger.debug(f"API request #{self.stats.total_requests}: {params}")
        response = await self._client.get(API_BASE, params=params)
        response.raise_for_status()

        data = response.json()
        if data.get("status") == "error":
            raise ValueError(f"API error: {data.get('message')}")

        return data

    async def fetch_all_pages(
        self,
        params: dict[str, Any],
        max_pages: int | None = None,
    ) -> list[Communication]:
        """Fetch all pages of results for given params."""
        has_filter = any(
            k in params
            for k in ("siglaTribunal", "texto", "nomeParte", "nomeAdvogado", "numeroOab", "numeroProcesso")
        )
        items_per_page = MAX_ITEMS_PER_PAGE if has_filter else MAX_ITEMS_PER_PAGE_NO_FILTER

        page = 1
        all_items: list[Communication] = []

        while True:
            request_params = {**params, "pagina": page, "itensPorPagina": items_per_page}

            try:
                data = await self._request(request_params)
            except Exception as e:
                logger.error(f"Error on page {page}: {e}")
                self.stats.errors += 1
                break

            items = data.get("items", [])
            count = data.get("count", 0)
            self.stats.pages_fetched += 1

            for item in items:
                all_items.append(Communication.from_api(item))
            self.stats.total_items_fetched += len(items)

            logger.info(f"Page {page}: {len(items)} items (total so far: {len(all_items)}, API count: {count})")

            if len(items) < items_per_page:
                break
            if max_pages and page >= max_pages:
                logger.info(f"Reached max_pages limit ({max_pages})")
                break
            if count and len(all_items) >= count:
                break

            page += 1

        return all_items

    async def search_by_date(
        self,
        data_inicio: date,
        data_fim: date,
        tribunal: str | None = None,
        max_pages: int | None = None,
    ) -> list[Communication]:
        """Search all communications for a date range, optionally filtered by tribunal."""
        params: dict[str, Any] = {
            "dataDisponibilizacaoInicio": data_inicio.isoformat(),
            "dataDisponibilizacaoFim": data_fim.isoformat(),
        }
        if tribunal:
            params["siglaTribunal"] = tribunal
        return await self.fetch_all_pages(params, max_pages=max_pages)

    async def search_by_processo(self, numero_processo: str) -> list[Communication]:
        """Search communications by process number."""
        params = {"numeroProcesso": numero_processo}
        return await self.fetch_all_pages(params)

    async def search_by_texto(
        self,
        texto: str,
        data_inicio: date | None = None,
        data_fim: date | None = None,
    ) -> list[Communication]:
        """Search communications by text content."""
        params: dict[str, Any] = {"texto": texto}
        if data_inicio:
            params["dataDisponibilizacaoInicio"] = data_inicio.isoformat()
        if data_fim:
            params["dataDisponibilizacaoFim"] = data_fim.isoformat()
        return await self.fetch_all_pages(params)

    async def search_by_parte(
        self,
        nome_parte: str,
        data_inicio: date | None = None,
        data_fim: date | None = None,
    ) -> list[Communication]:
        """Search communications by party name."""
        params: dict[str, Any] = {"nomeParte": nome_parte}
        if data_inicio:
            params["dataDisponibilizacaoInicio"] = data_inicio.isoformat()
        if data_fim:
            params["dataDisponibilizacaoFim"] = data_fim.isoformat()
        return await self.fetch_all_pages(params)

    async def search_by_advogado(
        self,
        nome_advogado: str | None = None,
        numero_oab: str | None = None,
        uf_oab: str | None = None,
        data_inicio: date | None = None,
        data_fim: date | None = None,
    ) -> list[Communication]:
        """Search communications by lawyer name or OAB number."""
        params: dict[str, Any] = {}
        if nome_advogado:
            params["nomeAdvogado"] = nome_advogado
        if numero_oab:
            params["numeroOab"] = numero_oab
        if uf_oab:
            params["ufOab"] = uf_oab
        if data_inicio:
            params["dataDisponibilizacaoInicio"] = data_inicio.isoformat()
        if data_fim:
            params["dataDisponibilizacaoFim"] = data_fim.isoformat()
        return await self.fetch_all_pages(params)
