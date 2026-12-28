"""Gera o PDF de cada guia publicado (páginas com data-guia-pdf) a partir da própria página, com o Chrome.

Uso: python scripts/pdf_guias.py   (depois do build; precisa do Chrome ou Chromium instalado)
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


SITE_URL = "https://startupdrops.com.br"


def _ajustar(pdf, local):
    """Troca os links do servidor local pelo endereço do site e grava autor e assunto no arquivo."""
    try:
        from pypdf import PdfReader, PdfWriter
        from pypdf.generic import TextStringObject, NameObject
    except ImportError:
        print("AVISO: pypdf não instalado; links do PDF não foram ajustados.")
        return
    r = PdfReader(str(pdf))
    w = PdfWriter(clone_from=r)
    n = 0
    for pg in w.pages:
        for a in pg.get("/Annots") or []:
            o = a.get_object()
            act = o.get("/A")
            if act and "/URI" in act and str(act["/URI"]).startswith(local):
                act[NameObject("/URI")] = TextStringObject(SITE_URL + str(act["/URI"])[len(local):])
                n += 1
    meta = dict(r.metadata or {})
    meta.update({"/Author": "Leonardo Brasil, StartupDrops", "/Subject": "Guia do StartupDrops. Versão online e atualizada em " + SITE_URL + "/guias/",
                 "/Creator": "StartupDrops"})
    w.add_metadata({k: str(v) for k, v in meta.items() if isinstance(k, str) and k.startswith("/") and k not in ("/CreationDate", "/ModDate")})
    with open(pdf, "wb") as f:
        w.write(f)
    print(f"  links ajustados: {n}")


def main():
    guias = []
    for f in (SITE / "artigos").glob("*/index.html"):
        m = re.search(r'data-guia-pdf="([^"]+)"', f.read_text(encoding="utf-8"))
        if m:
            guias.append(("/artigos/" + f.parent.name + "/", m.group(1)))
    if not guias:
        print("Nenhum guia publicado.")
        return 0
    chrome = next((c for c in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser") if shutil.which(c)), None)
    if not chrome:
        print("ERRO: Chrome não encontrado; os PDFs dos guias não foram gerados.")
        return 1
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(SITE))
    handler.log_message = lambda *a: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    falhas = 0
    for url, pdf in guias:
        dest = SITE / pdf.lstrip("/")
        dest.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer", "--virtual-time-budget=8000",
                        f"--print-to-pdf={dest}", f"http://127.0.0.1:{srv.server_port}{url}"], capture_output=True, timeout=120)
        if dest.exists() and dest.stat().st_size > 20000:
            _ajustar(dest, f"http://127.0.0.1:{srv.server_port}")
            print(f"PDF gerado: {pdf} ({dest.stat().st_size // 1024} KB)")
        else:
            print(f"ERRO: não gerou {pdf}")
            falhas += 1
    srv.shutdown()
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
