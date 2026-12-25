import os
import re
import json
from datetime import datetime, timezone
import requests
from PIL import Image
from io import BytesIO

BOUNDS_PONTE_NOVA = [[-25.75, -48.32], [-21.43, -43.62]]

DOMINIO_SAISP = ".".join(["www", "saisp", "br"])
BASE_SAISP = "https://" + DOMINIO_SAISP

def buscar_url_imagem_p611(headers):
    endpoints = [
        BASE_SAISP + "/produtos_publicos/index.php?produto=P611",
        BASE_SAISP + "/estaticos/sitenovo/produtos_publicos.html",
        BASE_SAISP + "/produtos_publicos/"
    ]
    padrao = re.compile(r'https://saisp-temp\.s3\.amazonaws\.com/temp-images/saisp_img_P611_[A-Za-z0-9_]+\.png')

    for ep in endpoints:
        try:
            r = requests.get(ep, headers=headers, timeout=15)
            if r.status_code == 200:
                achados = padrao.findall(r.text)
                if achados:
                    return achados[-1]
        except Exception:
            continue

    try:
        r_post = requests.post(
            BASE_SAISP + "/produtos_publicos/ajax_produto.php",
            data={"produto": "P611", "tipo": "mapa", "periodo": "ultima"},
            headers=headers,
            timeout=15
        )
        if r_post.status_code == 200:
            achados = padrao.findall(r_post.text)
            if achados:
                return achados[-1]
    except Exception:
        pass

    return None

def limpar_fundo_radar(img_bytes):
    img = Image.open(BytesIO(img_bytes)).convert("RGBA")
    largura, altura = img.size
    pixels = img.load()

    for y in range(altura):
        for x in range(largura):
            r, g, b, a = pixels[x, y]
            max_c = max(r, g, b)
            min_c = min(r, g, b)
            saturacao = max_c - min_c
            # Remove o fundo branco/cinza/preto e linhas neutras do mapa do SAISP
            if saturacao < 32 or (r > 215 and g > 215 and b > 215) or (r < 45 and g < 45 and b < 45):
                pixels[x, y] = (0, 0, 0, 0)
            else:
                pixels[x, y] = (r, g, b, 230)
    return img

def main():
    os.makedirs("saida", exist_ok=True)
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Referer": BASE_SAISP + "/"
    }

    url_png = buscar_url_imagem_p611(headers)
    sucesso = False

    if url_png:
        try:
            resp = requests.get(url_png, headers=headers, timeout=15)
            if resp.status_code == 200 and len(resp.content) > 2000:
                img_limpa = limpar_fundo_radar(resp.content)
                img_limpa.save("saida/ponte_nova.png", "PNG")
                sucesso = True
        except Exception:
            pass

    status = {
        "atualizado_em": datetime.now(timezone.utc).isoformat(),
        "radar": "Ponte Nova - Salesopolis/SP (DAEE/SAISP P611)",
        "bounds": BOUNDS_PONTE_NOVA,
        "url_origem": url_png,
        "imagem": "saida/ponte_nova.png" if sucesso else None,
        "status": "ativo" if sucesso else "aguardando_imagem"
    }

    with open("saida/status.json", "w", encoding="utf-8") as f:
        json.dump(status, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()
