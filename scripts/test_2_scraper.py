"""
Teste 2: Scraper completo (ComunicaScraper)
Testa todos os metodos de busca do scraper.
Roda de forma standalone sem banco de dados.
"""

import asyncio
import sys
from datetime import date
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from scraper.consulta_scraper import ComunicaScraper


async def main():
    print("=" * 60)
    print("TESTE 2: ComunicaScraper")
    print("=" * 60)

    hoje = date.today()

    async with ComunicaScraper() as scraper:
        # Teste 1: busca por data + tribunal
        print(f"\n[1] search_by_date({hoje}, tribunal='TJAM')...")
        comms = await scraper.search_by_date(hoje, hoje, tribunal="TJAM", max_pages=2)
        print(f"    Resultados: {len(comms)}")
        if comms:
            c = comms[0]
            print(f"    Primeiro: {c.numero_processo_formatado} | {c.sigla_tribunal} | {c.tipo_comunicacao}")
            print(f"    Orgao: {c.nome_orgao}")
            print(f"    Destinatarios: {len(c.destinatarios)}")
            print(f"    Advogados: {len(c.advogados)}")
            print(f"    Texto (primeiros 100 chars): {c.texto[:100]}...")

        # Teste 2: busca por processo
        print(f"\n[2] search_by_processo('01410246420258041000')...")
        comms2 = await scraper.search_by_processo("01410246420258041000")
        print(f"    Resultados: {len(comms2)}")
        for c in comms2[:3]:
            print(f"    - {c.numero_processo_formatado} | {c.sigla_tribunal} | {c.data_disponibilizacao}")

        # Teste 3: busca por texto
        print(f"\n[3] search_by_texto('penhora', data {hoje})...")
        comms3 = await scraper.search_by_texto("penhora", hoje, hoje)
        print(f"    Resultados: {len(comms3)}")
        for c in comms3[:3]:
            print(f"    - {c.numero_processo_formatado} | {c.sigla_tribunal} | {c.tipo_comunicacao}")

        # Teste 4: busca por parte
        print(f"\n[4] search_by_parte('BANCO INDUSTRIAL', data {hoje})...")
        comms4 = await scraper.search_by_parte("BANCO INDUSTRIAL", hoje, hoje)
        print(f"    Resultados: {len(comms4)}")
        for c in comms4[:3]:
            print(f"    - {c.numero_processo_formatado} | {c.sigla_tribunal}")

        # Stats
        print(f"\n--- Estatisticas do scraper ---")
        print(f"    Total requests: {scraper.stats.total_requests}")
        print(f"    Total items fetched: {scraper.stats.total_items_fetched}")
        print(f"    Pages fetched: {scraper.stats.pages_fetched}")
        print(f"    Errors: {scraper.stats.errors}")

    print("\n" + "=" * 60)
    print("TESTE 2 CONCLUIDO")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
