import os
import re
import json
from datetime import datetime, timezone
import requests
from PIL import Image
from io import BytesIO
from playwright.sync_api import sync_playwright

BOUNDS_PONTE_NOVA = [[-25.75, -48.32], [-21.43, -43.62]]

DOMINIO_SAISP = ".".join(["www", "saisp", "br"])
BASE_SAISP = "https://" + DOMINIO_SAISP
CAMINHO_PROC = "/" + "geral" + "/" + "processo.jsp"
QUERY_PROC = "?" + "USERID=Publico" + "&" + "PRODUTO=611" + "&"
URL_PROCESSO = BASE_SAISP + CAMINHO_PROC + QUERY_PROC

def capturar_url_imagem_real():
    url_encontrada = None
    debug_info = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            locale="pt-BR",
            ignore_https_errors=True
        )
        page = context.new_page()

        def interceptar_resposta(response):
            nonlocal url_encontrada
            u = response.url
            if ("saisp-temp" in u or "P611" in u or "temp-images" in u) and (".png" in u or ".gif" in u):
                url_encontrada = u

        context.on("response", interceptar_resposta)
        page.goto(BASE_SAISP + "/", wait_until="domcontentloaded", timeout=25000)
        page.wait_for_timeout(2000)
        page.goto(URL_PROCESSO, wait_until="domcontentloaded", timeout=25000)
        page.wait_for_timeout(6000)

        padrao = re.compile(r'https?://[^"\'\s>]+(?:saisp-temp|temp-images|P611)[^"\'\s>]*\.(?:png|gif)')
        for p_aberta in context.pages:
            for frame in p_aberta.frames:
                try:
                    html = frame.content()
                    achados = padrao.findall(html)
                    if achados:
                        url_encontrada = achados[-1]
                        break
                    srcs = frame.evaluate("() => Array.from(document.querySelectorAll('img')).map(i => i.src)")
                    debug_info.extend([s for s in srcs if s][:5])
                except Exception:
                    continue

        browser.close()
    return url_encontrada, debug_info[:6]

def limpar_fundo_radar(img_bytes):
    img = Image.open(BytesIO(img_bytes)).convert("RGBA")
    largura, altura = img.size
    pixels = img.load()

    for y in range(altura):
        for x in range(largura):
            r, g, b, a = pixels[x, y]
            if y < int(altura * 0.11) or x < int(largura * 0.18):
                pixels[x, y] = (0, 0, 0, 0)
                continue

            max_c = max(r, g, b)
            min_c = min(r, g, b)
            saturacao = max_c - min_c
            if saturacao < 32 or (r > 210 and g > 205 and b > 195) or (r < 45 and g < 45 and b < 45):
                pixels[x, y] = (0, 0, 0, 0)
            else:
                pixels[x, y] = (r, g, b, 230)
    return img

def main():
    os.makedirs("saida", exist_ok=True)
    url_png, debug_info = None, []
    erro_msg = None
    sucesso = False

    try:
        url_png, debug_info = capturar_url_imagem_real()
    except Exception as e:
        erro_msg = str(e)[:180]

    if url_png:
        try:
            resp = requests.get(url_png, timeout=20, verify=False)
            if resp.status_code == 200 and len(resp.content) > 2000:
                img_limpa = limpar_fundo_radar(resp.content)
                img_limpa.save("saida/ponte_nova.png", "PNG")
                sucesso = True
        except Exception as e:
            erro_msg = str(e)[:180]

    status = {
        "atualizado_em": datetime.now(timezone.utc).isoformat(),
        "radar": "Ponte Nova - Salesopolis/SP (DAEE/SAISP P611)",
        "bounds": BOUNDS_PONTE_NOVA,
        "url_origem": url_png,
        "debug_imgs": debug_info,
        "erro": erro_msg,
        "imagem": "saida/ponte_nova.png" if sucesso else None,
        "status": "ativo" if sucesso else "aguardando_imagem"
    }

    with open("saida/status.json", "w", encoding="utf-8") as f:
        json.dump(status, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()
