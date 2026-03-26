"""
Teste 4: Fluxo completo (scrape -> match -> xlsx -> email -> log)
Simula exatamente o que acontece quando o "Buscar Agora" e clicado.
Requer banco de dados rodando (PostgreSQL + Redis no Docker).

Uso:
    cd backend
    python ../scripts/test_4_full_flow.py
"""

import asyncio
import sys
from datetime import date
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

import logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s: %(message)s")


async def main():
    print("=" * 60)
    print("TESTE 4: Fluxo completo com banco de dados")
    print("=" * 60)

    from sqlalchemy import select, func
    from app.database import async_session
    from app.models.client import Client
    from app.models.monitored_item import MonitoredItem, ItemType
    from app.models.send_log import SendLog
    from app.services.search_service import run_daily_search_for_client
    from app.services.xlsx_service import generate_xlsx
    from app.services.email_service import send_report_email

    hoje = date.today()

    async with async_session() as db:
        # 1. Verificar clientes
        print("\n[1] Verificando clientes no banco...")
        result = await db.execute(select(Client).where(Client.is_active.is_(True)))
        clients = result.scalars().all()
        print(f"    Clientes ativos: {len(clients)}")

        if not clients:
            print("    ERRO: Nenhum cliente cadastrado. Crie um cliente no frontend primeiro.")
            return

        client = clients[0]
        print(f"    Usando: '{client.name}' ({client.email})")

        # 2. Carregar itens monitorados
        print("\n[2] Carregando itens monitorados...")
        result = await db.execute(
            select(MonitoredItem).where(
                MonitoredItem.client_id == client.id,
                MonitoredItem.is_active.is_(True),
            )
        )
        items = result.scalars().all()

        processos = [i.value for i in items if i.item_type == ItemType.PROCESSO]
        termos = [i.value for i in items if i.item_type == ItemType.TERMO]
        pessoas = [i.value for i in items if i.item_type == ItemType.PESSOA]

        print(f"    Processos: {len(processos)}")
        print(f"    Termos: {len(termos)}")
        print(f"    Pessoas: {len(pessoas)}")

        if not (processos or termos or pessoas):
            print("    ERRO: Nenhum item monitorado. Adicione processos/termos no frontend.")
            return

        for p in processos[:5]:
            print(f"      - {p}")
        if len(processos) > 5:
            print(f"      ... e mais {len(processos) - 5}")

        # 3. Executar busca (somente 2 tribunais para teste rapido)
        print(f"\n[3] Executando busca para {hoje} (apenas TJAM e TJSP para teste rapido)...")
        matches = await run_daily_search_for_client(
            processos=processos,
            termos=termos,
            pessoas=pessoas,
            target_date=hoje,
            tribunais=["TJAM", "TJSP"],  # Limita para teste rapido
        )
        print(f"    Matches encontrados: {len(matches)}")

        for m in matches[:5]:
            comm = m["communication"]
            print(f"    - {comm.numero_processo_formatado} | {m['match_type']} | {m['matched_item']}")

        # 4. Gerar XLSX
        print(f"\n[4] Gerando XLSX...")
        filename, file_bytes = generate_xlsx(matches, client.name, hoje)
        print(f"    Arquivo: reports/{filename}")
        print(f"    Tamanho: {len(file_bytes) / 1024:.1f} KB")
        print(f"    Linhas: {len(matches)}")

        # 5. Tentar enviar email
        print(f"\n[5] Tentando enviar email para {client.email}...")
        subject = f"DJEN - Teste {hoje.isoformat()} - {len(matches)} resultados"
        body = (
            f"Relatorio de teste DJEN para {client.name}\n"
            f"Data: {hoje.isoformat()}\n"
            f"Total de comunicacoes: {len(matches)}\n"
        )
        email_sent = await send_report_email(
            to_email=client.email,
            subject=subject,
            body=body,
            xlsx_filename=filename,
            xlsx_bytes=file_bytes,
        )
        print(f"    Email enviado: {'SIM' if email_sent else 'NAO (SMTP nao configurado - esperado)'}")

        # 6. Registrar log no banco
        print(f"\n[6] Registrando log no banco...")
        from app.models.send_log import EmailStatus, JobType
        log = SendLog(
            client_id=client.id,
            job_type=JobType.MANUAL,
            date_range_start=hoje,
            date_range_end=hoje,
            total_rows=len(matches),
            items_matched=len({m["matched_item"] for m in matches}),
            email_sent_to=client.email,
            email_status=EmailStatus.SENT if email_sent else EmailStatus.FAILED,
            xlsx_filename=filename,
        )
        db.add(log)
        await db.commit()
        print(f"    Log registrado: {log.id}")
        print(f"    Status email: {log.email_status.value}")

        # 7. Verificar log no banco
        print(f"\n[7] Verificando logs no banco...")
        count = await db.scalar(select(func.count(SendLog.id)))
        print(f"    Total de logs: {count}")

    print("\n" + "=" * 60)
    print("TESTE 4 CONCLUIDO")
    print(f"XLSX salvo em: backend/reports/{filename}")
    print("Verifique o frontend para ver o log registrado no dashboard.")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
