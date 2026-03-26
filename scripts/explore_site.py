"""
Reconnaissance script for comunica.pje.jus.br/consulta.
Discovers form fields, intercepts network requests, and captures the result structure.
Run: python scripts/explore_site.py
"""

import asyncio
import json
import os
from datetime import date
from pathlib import Path

from playwright.async_api import async_playwright

OUTPUT_DIR = Path(__file__).parent.parent / "docs" / "recon"
BASE_URL = "https://comunica.pje.jus.br/consulta"


async def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    network_log: list[dict] = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(
            viewport={"width": 1280, "height": 900},
            locale="pt-BR",
        )
        page = await context.new_page()

        # Intercept all network requests
        async def on_request(request):
            network_log.append({
                "url": request.url,
                "method": request.method,
                "resource_type": request.resource_type,
                "post_data": request.post_data,
            })

        async def on_response(response):
            url = response.url
            # Log API/XHR responses
            if any(kw in url for kw in ["/api/", "comunicacao", "consulta", "graphql"]):
                try:
                    body = await response.text()
                    entry = {
                        "url": url,
                        "status": response.status,
                        "content_type": response.headers.get("content-type", ""),
                        "body_preview": body[:2000] if body else "",
                    }
                    api_log_path = OUTPUT_DIR / "api_responses.jsonl"
                    with open(api_log_path, "a", encoding="utf-8") as f:
                        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
                except Exception:
                    pass

        page.on("request", on_request)
        page.on("response", on_response)

        # Navigate to the search page
        print(f"[1/6] Navigando para {BASE_URL} ...")
        today = date.today().isoformat()
        url_with_date = f"{BASE_URL}?dataDisponibilizacaoInicio={today}&dataDisponibilizacaoFim={today}"
        await page.goto(url_with_date, wait_until="networkidle", timeout=60000)

        # Wait for the SPA to render
        print("[2/6] Aguardando SPA carregar...")
        await page.wait_for_timeout(5000)

        # Screenshot of the loaded page
        screenshot_path = OUTPUT_DIR / "page_loaded.png"
        await page.screenshot(path=str(screenshot_path), full_page=True)
        print(f"  -> Screenshot salvo: {screenshot_path}")

        # Discover all form elements
        print("[3/6] Enumerando elementos do formulario...")
        form_elements = await page.evaluate("""() => {
            const elements = document.querySelectorAll('input, select, textarea, button, [role="combobox"], [role="listbox"]');
            return Array.from(elements).map(el => ({
                tag: el.tagName.toLowerCase(),
                type: el.type || '',
                name: el.name || '',
                id: el.id || '',
                placeholder: el.placeholder || '',
                ariaLabel: el.getAttribute('aria-label') || '',
                className: el.className || '',
                value: el.value || '',
                options: el.tagName === 'SELECT' ? Array.from(el.options).map(o => ({
                    value: o.value,
                    text: o.text
                })) : [],
                visible: el.offsetParent !== null,
                rect: el.getBoundingClientRect().toJSON(),
            }));
        }""")

        form_path = OUTPUT_DIR / "form_elements.json"
        with open(form_path, "w", encoding="utf-8") as f:
            json.dump(form_elements, f, indent=2, ensure_ascii=False)
        print(f"  -> {len(form_elements)} elementos encontrados -> {form_path}")

        # Print summary of visible form elements
        print("\n  === CAMPOS DO FORMULARIO ===")
        for el in form_elements:
            if el["visible"]:
                label = el["ariaLabel"] or el["placeholder"] or el["name"] or el["id"] or el["className"]
                print(f"  [{el['tag']}] type={el['type']} | label='{label}' | id='{el['id']}'")
                if el["options"]:
                    for opt in el["options"][:10]:
                        print(f"    -> {opt['value']}: {opt['text']}")

        # Try to find and click the search/submit button
        print("\n[4/6] Tentando submeter busca...")
        try:
            # Look for submit buttons
            buttons = await page.query_selector_all('button[type="submit"], button.btn-primary, button.pesquisar, input[type="submit"]')
            if not buttons:
                buttons = await page.query_selector_all('button')

            for btn in buttons:
                text = await btn.inner_text()
                print(f"  Botao encontrado: '{text}'")

            # Click the first likely submit button
            if buttons:
                await buttons[0].click()
                print("  -> Clicou no botao de busca, aguardando resultados...")
                await page.wait_for_timeout(8000)

                # Screenshot after search
                screenshot_results = OUTPUT_DIR / "search_results.png"
                await page.screenshot(path=str(screenshot_results), full_page=True)
                print(f"  -> Screenshot resultados: {screenshot_results}")
        except Exception as e:
            print(f"  ERRO ao submeter busca: {e}")

        # Analyze result structure
        print("\n[5/6] Analisando estrutura dos resultados...")
        results_structure = await page.evaluate("""() => {
            // Look for tables
            const tables = document.querySelectorAll('table');
            const tableInfo = Array.from(tables).map(t => ({
                id: t.id,
                className: t.className,
                rows: t.rows.length,
                headers: Array.from(t.querySelectorAll('th')).map(th => th.innerText.trim()),
                firstRowCells: t.rows.length > 1 ?
                    Array.from(t.rows[1].cells).map(td => td.innerText.trim().substring(0, 100)) : [],
            }));

            // Look for list/card elements
            const lists = document.querySelectorAll('[class*="result"], [class*="list"], [class*="card"], [class*="item"]');
            const listInfo = Array.from(lists).slice(0, 5).map(el => ({
                tag: el.tagName,
                className: el.className,
                childCount: el.children.length,
                textPreview: el.innerText.substring(0, 200),
            }));

            // Look for pagination
            const pagination = document.querySelectorAll('[class*="paginat"], [class*="page"], nav ul li a');
            const paginationInfo = Array.from(pagination).slice(0, 10).map(el => ({
                tag: el.tagName,
                text: el.innerText.trim(),
                className: el.className,
            }));

            // Get the full page text for analysis
            const bodyText = document.body.innerText.substring(0, 5000);

            return { tables: tableInfo, lists: listInfo, pagination: paginationInfo, bodyText };
        }""")

        results_path = OUTPUT_DIR / "results_structure.json"
        with open(results_path, "w", encoding="utf-8") as f:
            json.dump(results_structure, f, indent=2, ensure_ascii=False)
        print(f"  -> Estrutura salva: {results_path}")

        if results_structure["tables"]:
            for t in results_structure["tables"]:
                print(f"  Tabela: {t['rows']} linhas | Headers: {t['headers']}")
        else:
            print("  Nenhuma tabela encontrada, verificando listas/cards...")
            for l in results_structure["lists"]:
                print(f"  [{l['tag']}] class={l['className'][:60]} | {l['childCount']} children")

        # Save network log
        print("\n[6/6] Salvando log de rede...")
        network_path = OUTPUT_DIR / "network_log.json"

        # Filter relevant requests
        relevant_requests = [
            r for r in network_log
            if r["resource_type"] in ("xhr", "fetch", "document")
            or any(kw in r["url"] for kw in ["api", "comunicacao", "consulta"])
        ]
        with open(network_path, "w", encoding="utf-8") as f:
            json.dump(relevant_requests, f, indent=2, ensure_ascii=False)
        print(f"  -> {len(relevant_requests)} requests relevantes de {len(network_log)} total -> {network_path}")

        # Print key XHR/Fetch requests
        print("\n  === REQUESTS XHR/FETCH ===")
        for r in relevant_requests:
            if r["resource_type"] in ("xhr", "fetch"):
                print(f"  {r['method']} {r['url'][:120]}")

        await browser.close()

    print("\n=== RECON COMPLETO ===")
    print(f"Arquivos salvos em: {OUTPUT_DIR}")


if __name__ == "__main__":
    asyncio.run(main())
