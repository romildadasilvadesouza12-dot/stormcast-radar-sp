import os
import re
import json
from datetime import datetime, timezone
import requests
from PIL import Image
from io import BytesIO

# Coordenadas geográficas exatas de cobertura do Radar Ponte Nova - Salesópolis/SP (240 km)
BOUNDS_PONTE_NOVA = [[-25.75, -48.32], [-21.43, -43.62]]

DOMINIO_SAISP = ".".join(["www", "saisp", "br"])
URL_PROCESSO = "https://" + DOMINIO_SAISP + "/geral/processo.jsp?USERID=Publico&PRODUTO=611&"

def buscar_url_imagem_p611(headers):
    padrao = re.compile(r'https://saisp-temp\.s3\.amazonaws\.com/temp-images/saisp_img_P611_[A-Za-z0-9_]+\.png')
    try:
        r = requests.get(URL_PROCESSO, headers=headers, timeout=20)
        if r.status_code == 200:
            achados = padrao.findall(r.text)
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
            # Remove cabeçalho superior (faixa azul/cinza do SAISP) e legenda esquerda
            if y < int(altura * 0.11) or x < int(largura * 0.18):
                pixels[x, y] = (0, 0, 0, 0)
                continue

            max_c = max(r, g, b)
            min_c = min(r, g, b)
            saturacao = max_c - min_c
            # Remove fundo bege/branco/cinza/preto e linhas neutras do mapa base
            if saturacao < 32 or (r > 210 and g > 205 and b > 195) or (r < 45 and g < 45 and b < 45):
                pixels[x, y] = (0, 0, 0, 0)
            else:
                pixels[x, y] = (r, g, b, 230)
    return img

def main():
    os.makedirs("saida", exist_ok=True)
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Referer": "https://" + DOMINIO_SAISP + "/"
    }

    url_png = buscar_url_imagem_p611(headers)
    sucesso = False

    if url_png:
        try:
            resp = requests.get(url_png, headers=headers, timeout=20)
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
