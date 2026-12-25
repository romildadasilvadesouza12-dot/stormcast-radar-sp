import os
import json
from datetime import datetime, timezone
import requests
from PIL import Image
from io import BytesIO

BOUNDS_PONTE_NOVA = [[-25.75, -48.32], [-21.43, -43.62]]

DOMINIO_SAISP = ".".join(["www", "saisp", "br"])
BASE_SAISP = "https://" + DOMINIO_SAISP
URLS_SAISP = [
    BASE_SAISP + "/estaticos/sitenovo/produtos/radar/radar1.gif",
    BASE_SAISP + "/estaticos/sitenovo/produtos/radar/cappi.gif",
    BASE_SAISP + "/estaticos/sitenovo/produtos/radar/vil.gif"
]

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
            if saturacao < 35 or (r < 45 and g < 45 and b < 45):
                pixels[x, y] = (0, 0, 0, 0)
            else:
                pixels[x, y] = (r, g, b, 225)
    return img

def main():
    os.makedirs("saida", exist_ok=True)
    headers = {"User-Agent": "Mozilla/5.0 StormCast-Bot/1.0"}
    sucesso = False

    for url in URLS_SAISP:
        try:
            resp = requests.get(url, headers=headers, timeout=15)
            if resp.status_code == 200 and len(resp.content) > 2000:
                img_limpa = limpar_fundo_radar(resp.content)
                img_limpa.save("saida/ponte_nova.png", "PNG")
                sucesso = True
                break
        except Exception:
            continue

    status = {
        "atualizado_em": datetime.now(timezone.utc).isoformat(),
        "radar": "Ponte Nova - Salesopolis/SP (DAEE/SAISP)",
        "bounds": BOUNDS_PONTE_NOVA,
        "imagem": "saida/ponte_nova.png" if sucesso else None,
        "status": "ativo" if sucesso else "aguardando_imagem"
    }

    with open("saida/status.json", "w", encoding="utf-8") as f:
        json.dump(status, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()
