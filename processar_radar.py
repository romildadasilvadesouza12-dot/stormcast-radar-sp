import os
import json
from datetime import datetime, timezone
import requests
from PIL import Image
from io import BytesIO
from playwright.sync_api import sync_playwright

BOUNDS_PONTE_NOVA = [[-25.75, -48.32], [-21.43, -43.62]]

DOMINIO_SAISP = ".".join(["www", "saisp", "br"])
BASE_SAISP = "https://" + DOMINIO_SAISP

def capturar_url_imagem_real():
    url_encontrada = None
    info_debug = ""
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            locale="pt-BR"
        )
        page = context.new_page()

        def interceptar_resposta(response):
            nonlocal url_encontrada
            u = response.url
            if ("saisp-temp" in u or "saisp_img_P611" in u) and ".png" in u:
                url_encontrada = u

        context.on("response", interceptar_resposta)
        page.goto(BASE_SAISP + "/", wait_until="networkidle", timeout=30000)
        page.wait_for_timeout(2000)

        for frame in page.frames:
            try:
                achou = frame.evaluate("""() => {
                    const els = Array.from(document.querySelectorAll('a, button, div, span, td, li'));
                    const alvo = els.find(e => e.textContent && e.textContent.trim().toLowerCase().includes('produtos p'));
                    if (alvo) { alvo.click(); return true; }
                    return false;
                }""")
                if achou:
                    info_debug += "clicou_produtos | "
                    break
            except Exception:
                continue

        page.wait_for_timeout(4000)

        for p_aberta in context.pages:
            for frame in p_aberta.frames:
                try:
                    achou_cappi = frame.evaluate("""() => {
                        const els = Array.from(document.querySelectorAll('a, button, div, span, td, li'));
                        const alvo = els.find(e => e.textContent && (
                            e.textContent.toLowerCase().includes('cappi') ||
                            (e.getAttribute('onclick') || '').includes('611') ||
                            (e.getAttribute('href') || '').includes('611')
                        ));
                        if (alvo) { alvo.click(); return true; }
                        return false;
                    }""")
                    if achou_cappi:
                        info_debug += "clicou_cappi | "
                        break
                except Exception:
                    continue

        page.wait_for_timeout(8000)

        if not url_encontrada:
            todas_imgs = []
            for p_aberta in context.pages:
                for frame in p_aberta.frames:
                    try:
                        srcs = frame.evaluate("() => Array.from(document.querySelectorAll('img')).map(i => i.src)")
                        todas_imgs.extend(srcs)
                        for s in srcs:
                            if ("saisp-temp" in s or "P611" in s or "temp-images" in s) and ".png" in s:
                                url_encontrada = s
                                break
                    except Exception:
                        continue
            info_debug += "imgs_vistas=" + str(len(todas_imgs))

        browser.close()
    return url_encontrada, info_debug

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
    url_png, debug = None, ""
    sucesso = False

    try:
        url_png, debug = capturar_url_imagem_real()
    except Exception as e:
        debug = str(e)[:150]

    if url_png:
        try:
            resp = requests.get(url_png, timeout=20)
            if resp.status_code == 200 and len(resp.content) > 2000:
                img_limpa = limpar_fundo_radar(resp.content)
                img_limpa.save("saida/ponte_nova.png", "PNG")
                sucesso = True
        except Exception as e:
            debug += " | erro_download: " + str(e)[:100]

    status = {
        "atualizado_em": datetime.now(timezone.utc).isoformat(),
        "radar": "Ponte Nova - Salesopolis/SP (DAEE/SAISP P611)",
        "bounds": BOUNDS_PONTE_NOVA,
        "url_origem": url_png,
        "debug": debug,
        "imagem": "saida/ponte_nova.png" if sucesso else None,
        "status": "ativo" if sucesso else "aguardando_imagem"
    }

    with open("saida/status.json", "w", encoding="utf-8") as f:
        json.dump(status, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()
