"""Gera o PNG e o PDF de cada mapa de mercado a partir da página de arte (/data/mapas/<slug>/arte/), com o Chrome.

Uso: python scripts/mapas_arquivos.py   (depois do build; precisa do Chrome ou Chromium instalado)
"""
import functools
import http.server
import re
import shutil
import subprocess
import sys
import threading
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent / "_site"


def main():
    artes = sorted((SITE / "data" / "mapas").glob("*/arte/index.html"))
    if not artes:
        print("Nenhum mapa publicado.")
        return 0
    chrome = next((c for c in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser") if shutil.which(c)), None)
    if not chrome:
        print("ERRO: Chrome não encontrado; os arquivos dos mapas não foram gerados.")
        return 1
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(SITE))
    handler.log_message = lambda *a: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = [chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--virtual-time-budget=9000"]
    falhas = 0
    for f in artes:
        slug = f.parent.parent.name
        url = f"http://127.0.0.1:{srv.server_port}/data/mapas/{slug}/arte/"
        dom = subprocess.run(base + ["--window-size=1600,1200", "--dump-dom", url], capture_output=True, timeout=120).stdout.decode("utf-8", "ignore")
        m = re.search(r'data-h="(\d+)"', dom)
        alt = int(m.group(1)) if m else 1400
        png, pdf = f.parent.parent / f"mapa-{slug}.png", f.parent.parent / f"mapa-{slug}.pdf"
        subprocess.run(base + [f"--window-size=1600,{alt}", "--force-device-scale-factor=1.5", f"--screenshot={png}", url], capture_output=True, timeout=120)
        subprocess.run(base + ["--no-pdf-header-footer", f"--print-to-pdf={pdf}", url], capture_output=True, timeout=120)
        for arq, minimo in ((png, 40000), (pdf, 15000)):
            if arq.exists() and arq.stat().st_size > minimo:
                print(f"Arquivo gerado: {arq.name} ({arq.stat().st_size // 1024} KB)")
            else:
                print(f"ERRO: não gerou {arq.name}")
                falhas += 1
    srv.shutdown()
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
