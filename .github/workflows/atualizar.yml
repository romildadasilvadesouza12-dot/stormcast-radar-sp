name: Atualizar Radar Ponte Nova SP

on:
  schedule:
    - cron: '*/10 * * * *'
  workflow_dispatch:

permissions:
  contents: write

jobs:
  processar:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - name: Instalar bibliotecas e navegador
        run: |
          pip install requests pillow playwright
          playwright install chromium
      - name: Rodar processamento
        run: python processar_radar.py
      - name: Salvar resultado
        run: |
          git config user.name "StormCast Bot"
          git config user.email "bot@stormcast.local"
          git add saida/
          git commit -m "Atualiza radar Ponte Nova SP" || exit 0
          git push
