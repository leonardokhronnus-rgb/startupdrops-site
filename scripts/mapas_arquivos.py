"""Gera o PNG e o PDF de cada mapa de mercado a partir da página de arte (/data/mapas/<slug>/arte/), com o Chrome.

Uso: python scripts/mapas_arquivos.py   (depois do build; precisa do Chrome ou Chromium instalado)
"""
import functools
import http.server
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
        pasta = f.parent.parent
        png, pdf, redes = pasta / f"mapa-{slug}.png", pasta / f"mapa-{slug}.pdf", pasta / f"mapa-{slug}-redes.png"
        # 16:9 para slides (3840 x 2160) e o mesmo quadro em PDF; 4:5 para redes (2160 x 2700)
        subprocess.run(base + ["--window-size=1920,1080", "--force-device-scale-factor=2", f"--screenshot={png}", url], capture_output=True, timeout=120)
        subprocess.run(base + ["--no-pdf-header-footer", f"--print-to-pdf={pdf}", url], capture_output=True, timeout=120)
        subprocess.run(base + ["--window-size=1080,1350", "--force-device-scale-factor=2", f"--screenshot={redes}", url + "redes/"], capture_output=True, timeout=120)
        dom = subprocess.run(base + ["--window-size=1920,1080", "--dump-dom", url], capture_output=True, timeout=120).stdout.decode("utf-8", "ignore")
        if 'data-ok="1"' not in dom:
            print(f"ERRO: as empresas de {slug} não couberam no quadro de 16:9")
            falhas += 1
        for arq, minimo in ((png, 40000), (pdf, 15000), (redes, 40000)):
            if arq.exists() and arq.stat().st_size > minimo:
                print(f"Arquivo gerado: {arq.name} ({arq.stat().st_size // 1024} KB)")
            else:
                print(f"ERRO: não gerou {arq.name}")
                falhas += 1
    srv.shutdown()
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
