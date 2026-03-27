"""
Teste 1: Conexao com a API do comunica.pje.jus.br com PAGINAÇÃO COMPLETA
Extrai dados completos com paginação para análise em Excel
Respeita rate-limit de 20 requisições/minuto (3.5s entre requisições)
"""

import asyncio
import httpx
import json
import time
from datetime import date, datetime
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

API_BASE = "https://comunicaapi.pje.jus.br/api/v1/comunicacao"
RATE_LIMIT_DELAY = 3.5  # 20 requisições por minuto = 1 req a cada 3 segundos


def clean_for_excel(value):
    """Remove caracteres inválidos para Excel"""
    if not isinstance(value, str):
        return value
    
    # Remover caracteres de controle que causam erro no Excel
    # \x00-\x08, \x0b-\x0c, \x0e-\x1f são caracteres de controle inválidos
    cleaned = ''.join(char for char in value if ord(char) >= 0x20 or char in '\t\n\r')
    return cleaned


def flatten_dict(d, parent_key='', sep='_'):
    """Flatten nested dictionary for Excel export"""
    items = []
    for k, v in d.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            items.extend(flatten_dict(v, new_key, sep=sep).items())
        elif isinstance(v, list):
            items.append((new_key, json.dumps(v, ensure_ascii=False)[:50000]))
        else:
            items.append((new_key, v))
    return dict(items)


def add_worksheet_with_data(wb, sheet_name, title):
    """Add worksheet with formatted header"""
    ws = wb.create_sheet(sheet_name)
    
    # Adicionar título
    ws['A1'] = title
    ws['A1'].font = Font(bold=True, size=12, color="FFFFFF")
    ws['A1'].fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
    ws.merge_cells('A1:Z1')
    ws.row_dimensions[1].height = 25
    
    return ws


def write_key_value_pairs(ws, data, start_row=2):
    """Write key-value pairs to worksheet"""
    row = start_row
    header_fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
    header_font = Font(bold=True)
    
    ws['A' + str(row)] = "Chave"
    ws['B' + str(row)] = "Valor"
    ws['A' + str(row)].fill = header_fill
    ws['B' + str(row)].fill = header_fill
    ws['A' + str(row)].font = header_font
    ws['B' + str(row)].font = header_font
    
    row += 1
    
    for key, value in data.items():
        ws[f'A{row}'] = str(key)
        # Limpar caracteres inválidos para Excel
        ws[f'B{row}'] = clean_for_excel(str(value)[:32000]) if value else ''
        ws.row_dimensions[row].height = None
        if len(str(value)) > 100:
            ws[f'B{row}'].alignment = Alignment(wrap_text=True)
        row += 1
    
    ws.column_dimensions['A'].width = 30
    ws.column_dimensions['B'].width = 60
    
    return row


def write_records_table(ws, records, start_row=2):
    """Write list of records as table with all fields"""
    if not records:
        ws[f'A{start_row}'] = "Sem dados"
        return start_row + 1
    
    # Flatten all records and collect all possible keys
    flattened_records = [flatten_dict(r) for r in records]
    all_keys = set()
    for r in flattened_records:
        all_keys.update(r.keys())
    all_keys = sorted(list(all_keys))
    
    # Header
    header_fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
    header_font = Font(bold=True)
    
    for col_idx, key in enumerate(all_keys, 1):
        cell = ws.cell(row=start_row, column=col_idx)
        cell.value = key
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='left', vertical='top', wrap_text=True)
    
    # Data rows
    for row_idx, record in enumerate(flattened_records, start_row + 1):
        for col_idx, key in enumerate(all_keys, 1):
            cell = ws.cell(row=row_idx, column=col_idx)
            value = record.get(key, '')
            # Limpar caracteres inválidos para Excel
            cell.value = clean_for_excel(str(value)) if value else ''
            cell.alignment = Alignment(wrap_text=True, horizontal='left', vertical='top')
    
    # Adjust column widths
    for col_idx, key in enumerate(all_keys, 1):
        ws.column_dimensions[get_column_letter(col_idx)].width = min(25, len(key) + 2)
    
    return start_row + len(flattened_records) + 1


async def paginate_all_items(client, params_base, max_items_per_page=100):
    """
    Pagina através de todos os itens, respeitando rate-limit
    Monitora: rate-limit em janela 60s, count API, total de items
    Retorna: (todos_os_itens, requisições_info, tempo_total, total_requisicoes)
    """
    all_items = []
    all_requests = []
    request_times = []  # Para monitorar rate-limit
    pagina = 1
    total_items = 0
    start_time = time.time()
    total_pages_expected = None
    first_count = None
    max_count_seen = None
    
    print("\n    🔄 Iniciando paginação (MAX: 500 items/página)...")
    
    while True:
        # Monitora rate-limit: remover requisições fora da janela de 60s
        current_time = time.time()
        request_times = [t for t in request_times if current_time - t < 60]
        
        # Preparar parâmetros com paginação
        params = params_base.copy()
        params["pagina"] = pagina
        params["itensPorPagina"] = max_items_per_page
        
        # Fazer request
        try:
            req_start = time.time()
            resp = await client.get(API_BASE, params=params)
            req_end = time.time()
            
            # Registrar tempo da requisição para rate-limit
            request_times.append(req_start)
            
            request_info = {
                "pagina": pagina,
                "status": resp.status_code,
                "timestamp": datetime.now().isoformat(),
                "url": str(resp.url),
                "response_time_ms": resp.elapsed.total_seconds() * 1000 if resp.elapsed else None
            }
            
            if resp.status_code == 200:
                data = resp.json()
                items = data.get("items", [])
                count_api = data.get("count", 0)
                
                # Rastrear count máximo visto
                if max_count_seen is None or count_api > max_count_seen:
                    max_count_seen = count_api
                
                # Na primeira página, calcular páginas esperadas
                if pagina == 1:
                    first_count = count_api
                    total_pages_expected = (count_api + max_items_per_page - 1) // max_items_per_page
                    print(f"    📊 Total aceito (API): {count_api}")
                    print(f"    📄 Páginas esperadas (baseado em count): {total_pages_expected}")
                    print(f"    ⏱️  Rate-limit: 20 req/min (3.5s entre requisições)")
                    print(f"    {'─' * 100}")
                
                # Se count mudou, atualizar páginas esperadas
                if count_api != first_count and total_pages_expected != (count_api + max_items_per_page - 1) // max_items_per_page:
                    total_pages_expected_old = total_pages_expected
                    total_pages_expected = (count_api + max_items_per_page - 1) // max_items_per_page
                    print(f"    ⚠️  Count mudou de {first_count} para {count_api}! Páginas esperadas atualizadas: {total_pages_expected_old} → {total_pages_expected}")
                
                if not items:
                    # Não há mais itens
                    print(f"    {'─' * 100}")
                    break
                
                total_items += len(items)
                all_items.extend(items)
                
                # Calcular progresso
                progress = (pagina / total_pages_expected * 100) if total_pages_expected else 0
                tempo_decorrido = time.time() - start_time
                tempo_estimado_restante = (tempo_decorrido / pagina) * (total_pages_expected - pagina) if pagina < total_pages_expected else 0
                
                # Indicador de rate-limit
                reqs_em_60s = len(request_times)
                limite_pct = (reqs_em_60s / 20) * 100
                if limite_pct >= 80:
                    rate_indicator = f"🔴 {reqs_em_60s}/20 req/min ({limite_pct:.0f}%)"
                elif limite_pct >= 50:
                    rate_indicator = f"🟡 {reqs_em_60s}/20 req/min ({limite_pct:.0f}%)"
                else:
                    rate_indicator = f"🟢 {reqs_em_60s}/20 req/min ({limite_pct:.0f}%)"
                
                print(f"    ✓ Página {pagina}/{total_pages_expected}: {len(items):3d} items ({total_items:6d} total) | {progress:6.1f}% | ⏱️ {tempo_decorrido:6.1f}s | {rate_indicator}")
                
                request_info["items_returned"] = len(items)
                request_info["api_count"] = count_api
                request_info["cumulative_total"] = total_items
                request_info["expected_pages"] = total_pages_expected
                request_info["requests_in_60s"] = reqs_em_60s
                
                all_requests.append(request_info)
                pagina += 1
                
                # Respeitar rate-limit (exceto na última requisição)
                if len(items) == max_items_per_page:
                    await asyncio.sleep(RATE_LIMIT_DELAY)
            else:
                print(f"    ✗ Página {pagina}: ERRO {resp.status_code}")
                request_info["error"] = resp.text[:200]
                all_requests.append(request_info)
                break
                
        except Exception as e:
            print(f"    ✗ Página {pagina}: Exceção - {str(e)}")
            request_info["error"] = str(e)
            all_requests.append(request_info)
            break
    
    end_time = time.time()
    duration = end_time - start_time
    
    # Resumo final
    print(f"\n    📋 RESUMO FINAL:")
    print(f"       • Total de items capturados: {total_items}")
    print(f"       • Total de requisições: {len(all_requests)}")
    print(f"       • Count API inicial: {first_count}")
    print(f"       • Count API máximo visto: {max_count_seen}")
    print(f"       • Tempo total: {duration:.2f} segundos ({duration/60:.2f} minutos)")
    print(f"       • Rate-limit necessário: {len(all_requests) * RATE_LIMIT_DELAY:.1f} segundos")
    print(f"       • Requisições na última janela 60s: {len([t for t in request_times if end_time - t < 60])}")
    
    return all_items, all_requests, duration, len(all_requests)


async def main():
    print("=" * 90)
    print("TESTE 1: Conexao com a API comunicaapi.pje.jus.br - EXTRAÇÃO COMPLETA COM PAGINAÇÃO")
    print("=" * 90)

    # Criar workbook
    wb = Workbook()
    wb.remove(wb.active)  # Remove sheet padrão
    
    async with httpx.AsyncClient(timeout=3000, headers={"Accept": "application/json"}) as client:
        
        # ========== TESTE 1: Busca por tribunal e data COM PAGINAÇÃO ==========
        print("\n[1] Buscando TODAS comunicacoes do TJAM em 2026-03-25...")
        data_fixa = "2026-03-27"
        params1 = {
            "siglaTribunal": "TJAM",
            "dataDisponibilizacaoInicio": data_fixa,
            "dataDisponibilizacaoFim": data_fixa,
        }
        
        # Fazer paginação completa
        items1, requests1, duration1, req_count1 = await paginate_all_items(client, params1, max_items_per_page=500)
        
        print(f"\n    📊 Resultado da Paginação Teste 1:")
        print(f"       Total de itens capturados: {len(items1)}")
        print(f"       Total de requisições: {req_count1}")
        print(f"       Tempo total: {duration1:.2f} segundos ({duration1/60:.2f} minutos)")
        print(f"       Rate-limit: 20 req/min (necessárias {req_count1 * 3.5:.0f} segundos)")
        
        # Dados para metadata
        test1_meta = {
            "Data Execução": datetime.now().isoformat(),
            "Data Busca": data_fixa,
            "Tribunal": "TJAM",
            "Total de Items": len(items1),
            "Total de Requisições": req_count1,
            "Tempo Total (segundos)": f"{duration1:.2f}",
            "Tempo Total (minutos)": f"{duration1/60:.2f}",
            "Rate-limit 20 req/min": f"Necessárias {req_count1 * 3.5:.0f} seg",
            "Items per página": 500,
            "Páginas Completas": req_count1,
        }
        
        # Adicionar abas
        ws1 = add_worksheet_with_data(wb, "Test 1 - Metadata", "Teste 1: Busca TJAM 2026-03-25 com Paginação - Metadados")
        write_key_value_pairs(ws1, test1_meta)
        
        ws1_items = add_worksheet_with_data(wb, "Test 1 - Items", f"Teste 1: Todos os {len(items1)} Itens Retornados")
        write_records_table(ws1_items, items1)
        
        ws1_reqs = add_worksheet_with_data(wb, "Test 1 - Requests", "Teste 1: Detalhes de Cada Requisição")
        write_records_table(ws1_reqs, requests1)
        
        # ========== TESTE 2: Busca por número de processo (sem paginação) ==========
        print("\n[2] Buscando pelo processo 0141024-64.2025.8.04.1000...")
        params2 = {"numeroProcesso": "01410246420258041000"}
        
        req_test2_start = time.time()
        resp2 = await client.get(API_BASE, params=params2)
        req_test2_duration = time.time() - req_test2_start
        
        print(f"    Status: {resp2.status_code}")
        
        test2_meta = {
            "URL": str(resp2.url),
            "Status Code": resp2.status_code,
            "Content Type": resp2.headers.get("content-type", "N/A"),
            "Request Method": "GET",
            "Response Time (segundos)": f"{req_test2_duration:.3f}",
            "Body Size (bytes)": len(resp2.content),
        }
        
        test2_headers = dict(resp2.headers)
        
        if resp2.status_code == 200:
            data2 = resp2.json()
            count2 = data2.get("count", 0)
            items2 = data2.get("items", [])
            
            print(f"    Count: {count2}")
            print(f"    Items retornados: {len(items2)}")
            
            test2_meta["Count"] = count2
            test2_meta["Items Returned"] = len(items2)
            
            ws2 = add_worksheet_with_data(wb, "Test 2 - Metadata", "Teste 2: Busca por Processo - Metadados")
            write_key_value_pairs(ws2, test2_meta)
            
            ws2_items = add_worksheet_with_data(wb, "Test 2 - Items", "Teste 2: Itens Encontrados")
            write_records_table(ws2_items, items2)
            
            ws2_headers = add_worksheet_with_data(wb, "Test 2 - Headers", "Teste 2: Headers da Resposta")
            write_key_value_pairs(ws2_headers, test2_headers)
            
            ws2_body = add_worksheet_with_data(wb, "Test 2 - Full Body", "Teste 2: Body Completo")
            body_dict2 = {"response_body": json.dumps(data2, ensure_ascii=False)}
            write_key_value_pairs(ws2_body, body_dict2)
            
        else:
            print(f"    ERRO: {resp2.text[:200]}")
            test2_meta["Erro"] = resp2.text[:500]
            ws2_error = wb.create_sheet("Test 2 - Error")
            ws2_error['A1'] = "Teste 2: Erro na Requisição"
            ws2_error['A1'].font = Font(bold=True, size=12, color="FFFFFF")
            ws2_error['A1'].fill = PatternFill(start_color="C00000", end_color="C00000", fill_type="solid")
            write_key_value_pairs(ws2_error, test2_meta)
        
        # ========== ABA DE RESUMO ==========
        ws_summary = add_worksheet_with_data(wb, "Summary", "📊 Resumo dos Testes")
        summary_data = {
            "Data Execução": datetime.now().isoformat(),
            "API Base URL": API_BASE,
            "Rate-Limit": "20 req/min (3.5s entre requisições)",
            "": "",
            "TESTE 1 - Paginação TJAM":  "",
            "  Status": "OK",
            "  Total de Items": len(items1),
            "  Total de Requisições": req_count1,
            "  Tempo Total": f"{duration1:.2f}s ({duration1/60:.2f}min)",
            "  Tempo Rate-Limit": f"{req_count1 * 3.5:.0f}s",
            "": "",
            "TESTE 2 - Busca por Processo": "",
            "  Status": resp2.status_code,
            "  Items": len(items2) if resp2.status_code == 200 else "Erro",
            "  Count": count2 if resp2.status_code == 200 else "Erro",
            "  Response Time": f"{req_test2_duration:.3f}s",
        }
        write_key_value_pairs(ws_summary, summary_data)
    
    # Salvar arquivo
    output_path = Path(__file__).parent / "test_1_api_connection_results.xlsx"
    wb.save(output_path)
    print(f"\n✅ Arquivo salvo: {output_path}")
    print(f"   Total de abas: {len(wb.sheetnames)}")
    print(f"   Abas: {', '.join(wb.sheetnames)}")


if __name__ == "__main__":
    asyncio.run(main())
