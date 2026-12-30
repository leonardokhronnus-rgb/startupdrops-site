"""Avisa o IndexNow (Bing e buscadores parceiros) só das páginas novas, alteradas ou removidas.

A lista vem de _indexnow.json, gerado por scripts/estado_paginas.py antes da publicação.
TODAS=1 (disparo manual) manda o sitemap inteiro.
"""
import json, os, urllib.request

KEY = "114dc94b118f21210be58e25e4868ec0"
HOST = "startupdrops.com.br"


def main():
    d = json.load(open("_indexnow.json", encoding="utf-8"))
    urls = d["todas"] if os.environ.get("TODAS") == "1" else d["mudou"] + d["removidas"]
    urls = list(dict.fromkeys(urls))
    if not urls:
        print("Nada mudou: nenhum aviso enviado"); return
    body = json.dumps({"host": HOST, "key": KEY, "keyLocation": f"https://{HOST}/{KEY}.txt", "urlList": urls[:10000]}).encode()
    req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body, headers={"Content-Type": "application/json; charset=utf-8"})
    with urllib.request.urlopen(req, timeout=30) as r:
        print("IndexNow:", r.status, len(urls), "URLs", f"({len(d['removidas'])} removidas)" if os.environ.get("TODAS") != "1" else "")


if __name__ == "__main__":
    main()
