"""
Teste 1: Conexao com a API do comunica.pje.jus.br
Verifica se a API responde e retorna dados estruturados.
"""

import asyncio
import httpx

API_BASE = "https://comunicaapi.pje.jus.br/api/v1/comunicacao"


async def main():
    print("=" * 60)
    print("TESTE 1: Conexao com a API comunicaapi.pje.jus.br")
    print("=" * 60)

    async with httpx.AsyncClient(timeout=30, headers={"Accept": "application/json"}) as client:
        # Teste 1: busca simples com tribunal (50/page)
        print("\n[1] Buscando comunicacoes do TJAM de hoje...")
        from datetime import date
        hoje = date.today().isoformat()

        params = {
            "dataDisponibilizacaoInicio": hoje,
            "dataDisponibilizacaoFim": hoje,
            "siglaTribunal": "TJAM",
            "pagina": 1,
            "itensPorPagina": 5,
        }
        resp = await client.get(API_BASE, params=params)
        print(f"    Status: {resp.status_code}")

        if resp.status_code == 200:
            data = resp.json()
            count = data.get("count", 0)
            items = data.get("items", [])
            print(f"    Total no TJAM hoje: {count}")
            print(f"    Items retornados: {len(items)}")

            if items:
                item = items[0]
                print(f"\n    Exemplo de comunicacao:")
                print(f"      id: {item.get('id')}")
                print(f"      numero_processo: {item.get('numero_processo')}")
                print(f"      numeroprocessocommascara: {item.get('numeroprocessocommascara')}")
                print(f"      siglaTribunal: {item.get('siglaTribunal')}")
                print(f"      tipoComunicacao: {item.get('tipoComunicacao')}")
                print(f"      nomeOrgao: {item.get('nomeOrgao')}")
                print(f"      data_disponibilizacao: {item.get('data_disponibilizacao')}")
                print(f"      destinatarios: {len(item.get('destinatarios', []))}")
                print(f"      destinatarioadvogados: {len(item.get('destinatarioadvogados', []))}")
            else:
                print("    Nenhuma comunicacao encontrada para hoje no TJAM.")
        else:
            print(f"    ERRO: {resp.text[:200]}")

        # Teste 2: busca por numero de processo especifico
        print("\n[2] Buscando pelo processo 0141024-64.2025.8.04.1000...")
        params2 = {"numeroProcesso": "01410246420258041000"}
        resp2 = await client.get(API_BASE, params=params2)
        data2 = resp2.json()
        count2 = data2.get("count", 0)
        items2 = data2.get("items", [])
        print(f"    Total encontrado: {count2}")
        if items2:
            for it in items2[:3]:
                print(f"    - {it.get('numeroprocessocommascara')} | {it.get('siglaTribunal')} | {it.get('data_disponibilizacao')}")
        else:
            print("    Nenhuma comunicacao encontrada para este processo.")

        # Teste 3: verificar rate limit headers
        print("\n[3] Verificando headers de rate limit...")
        for k, v in resp.headers.items():
            if "ratelimit" in k.lower() or "limit" in k.lower():
                print(f"    {k}: {v}")

    print("\n" + "=" * 60)
    print("TESTE 1 CONCLUIDO")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
