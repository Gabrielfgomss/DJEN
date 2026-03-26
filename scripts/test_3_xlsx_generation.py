"""
Teste 3: Geracao de XLSX
Busca dados reais da API e gera um arquivo XLSX para inspecao.
Roda standalone sem banco de dados.
"""

import asyncio
import sys
from datetime import date
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from scraper.consulta_scraper import ComunicaScraper
from app.services.search_service import match_by_processo, match_by_termo
from app.services.xlsx_service import generate_xlsx


async def main():
    print("=" * 60)
    print("TESTE 3: Geracao de XLSX com dados reais")
    print("=" * 60)

    hoje = date.today()
    output_dir = Path(__file__).resolve().parent.parent / "backend" / "test_output"

    # Buscar comunicacoes de um tribunal com volume medio
    async with ComunicaScraper() as scraper:
        print(f"\n[1] Buscando comunicacoes do TJAM para {hoje}...")
        comms = await scraper.search_by_date(hoje, hoje, tribunal="TJAM", max_pages=3)
        print(f"    Total: {len(comms)} comunicacoes")

        if not comms:
            print("    Nenhuma comunicacao encontrada. Tentando TJSP...")
            comms = await scraper.search_by_date(hoje, hoje, tribunal="TJSP", max_pages=2)
            print(f"    Total TJSP: {len(comms)} comunicacoes")

        if not comms:
            print("\n    AVISO: Nenhuma comunicacao encontrada para hoje.")
            print("    Pode ser feriado ou fim de semana. Gerando XLSX vazio para teste.")
            matches_dicts = []
        else:
            # Teste de cruzamento por processo
            processos_teste = [c.numero_processo for c in comms[:5]]
            print(f"\n[2] Testando match com {len(processos_teste)} processos do resultado...")
            matches = match_by_processo(comms, processos_teste)
            print(f"    Matches: {len(matches)}")

            # Teste de cruzamento por termo
            print(f"\n[3] Testando match por termo 'intimacao' nos textos...")
            matches_termo = match_by_termo(comms, ["intimacao"])
            print(f"    Matches por termo: {len(matches_termo)}")

            # Combinar para XLSX
            all_matches = matches + matches_termo
            # Deduplicate
            seen = set()
            unique = []
            for m in all_matches:
                key = (m.communication.id, m.matched_item)
                if key not in seen:
                    seen.add(key)
                    unique.append(m)

            matches_dicts = [
                {
                    "communication": m.communication,
                    "matched_item": m.matched_item,
                    "match_type": m.match_type,
                }
                for m in unique
            ]
            print(f"\n    Total para XLSX (deduplicado): {len(matches_dicts)}")

    # Gerar XLSX
    print(f"\n[4] Gerando XLSX...")
    filename, file_bytes = generate_xlsx(matches_dicts, "TestClient", hoje, output_dir=output_dir)
    print(f"    Arquivo: {output_dir / filename}")
    print(f"    Tamanho: {len(file_bytes) / 1024:.1f} KB")
    print(f"    Linhas de dados: {len(matches_dicts)}")

    # Tambem salva na pasta reports/ (como faria em producao)
    reports_dir = Path(__file__).resolve().parent.parent / "backend" / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    (reports_dir / filename).write_bytes(file_bytes)
    print(f"    Copia em: {reports_dir / filename}")

    print("\n" + "=" * 60)
    print("TESTE 3 CONCLUIDO")
    print(f"Abra o arquivo para verificar: {output_dir / filename}")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
