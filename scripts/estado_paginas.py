"""Compara o site recém-montado com o que está no ar e lista as páginas novas, alteradas e removidas.

Roda antes da publicação. Grava:
- _site/indexnow-estado.json: "impressão digital" do conteúdo de cada página do sitemap (vai para o ar e
  serve de base de comparação na próxima publicação);
- _indexnow.json: o que mudou desde a publicação anterior, para o aviso ao IndexNow.

A impressão digital considera só o texto principal da página (sem menu, rodapé e barra lateral),
para que a troca das "mais lidas" não conte como alteração.
"""
import hashlib, json, re, urllib.request
from pathlib import Path

HOST = "startupdrops.com.br"
OUT = Path("_site")


def texto_principal(h):
    m = re.search(r"<main[\s\S]*?</main>", h)
    h = m.group(0) if m else h
    h = re.sub(r"<(script|style|aside|nav|noscript)[\s\S]*?</\1>", " ", h)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h)).strip()


def main():
    base = f"https://{HOST}"
    urls = re.findall(r"<loc>([^<]+)</loc>", (OUT / "sitemap.xml").read_text(encoding="utf-8"))
    atual = {}
    for u in urls:
        f = OUT / u.replace(base, "").strip("/") / "index.html"
        if f.exists():
            atual[u] = hashlib.sha1(texto_principal(f.read_text(encoding="utf-8", errors="ignore")).encode()).hexdigest()[:12]
    anterior = None
    try:
        req = urllib.request.Request(f"{base}/indexnow-estado.json", headers={"Cache-Control": "no-cache"})
        with urllib.request.urlopen(req, timeout=30) as r:
            anterior = json.loads(r.read().decode("utf-8"))
    except Exception as e:  # primeira vez, ou site fora do ar: sem base de comparação
        print("Sem estado anterior:", e)
    news = re.findall(r"<loc>([^<]+)</loc>", (OUT / "news-sitemap.xml").read_text(encoding="utf-8"))
    if isinstance(anterior, dict) and anterior:
        mudou = [u for u, h in atual.items() if anterior.get(u) != h]
        removidas = [u for u in anterior if u not in atual]
    else:
        mudou, removidas = news + [f"{base}/", f"{base}/noticias/"], []
    (OUT / "indexnow-estado.json").write_text(json.dumps(atual, separators=(",", ":")), encoding="utf-8")
    Path("_indexnow.json").write_text(json.dumps({"mudou": mudou, "removidas": removidas, "todas": urls}, ensure_ascii=False), encoding="utf-8")
    print(f"Páginas no sitemap: {len(urls)} | novas ou alteradas: {len(mudou)} | removidas: {len(removidas)}")


if __name__ == "__main__":
    main()
