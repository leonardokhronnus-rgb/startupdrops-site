"""Auditoria do site gerado (_site): indexação, sitemap, redirecionamentos e links internos.

Uso: python scripts/auditoria.py [--json saida.json] [--csv saida.csv]
Só lê os arquivos gerados; não altera nada.
"""
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "_site"
BASE = "https://startupdrops.com.br"

R_ROBOTS = re.compile(r'<meta name="robots" content="([^"]+)"', re.I)
R_CANON = re.compile(r'<link rel="canonical" href="([^"]+)"', re.I)
R_REFRESH = re.compile(r'http-equiv="refresh" content="0;url=([^"]+)"', re.I)
R_TITLE = re.compile(r"<title>(.*?)</title>", re.S | re.I)
R_DESC = re.compile(r'<meta name="description" content="([^"]*)"', re.I)
R_HREF = re.compile(r'<a\b[^>]*\bhref="([^"#?]+)', re.I)
R_LD = re.compile(r'<script type="application/ld\+json">', re.I)
R_H1 = re.compile(r"<h1\b", re.I)


def url_de(f):
    rel = "/" + f.relative_to(SITE).as_posix()
    return rel[: -len("index.html")] if rel.endswith("/index.html") else rel


def tipo_de(u):
    partes = [p for p in u.split("/") if p]
    if not partes:
        return "home"
    p0 = partes[0]
    if "pagina" in partes:
        return "paginação"
    if p0 in ("rodadas", "modelos", "economia", "artigos") and len(partes) >= 2:
        return "matéria"
    if p0 in ("rodadas", "modelos", "economia", "artigos", "noticias"):
        return "seção"
    if p0 == "investidores" or (p0 == "relatorios" and len(partes) > 1 and partes[1] == "investidores"):
        return "investidor" if len(partes) > 1 and partes[-1] != "investidores" else "lista de investidores"
    return {"empresas": "empresa", "setores": "setor", "dicionario": "dicionário", "relatorios": "relatório",
            "autor": "autor", "colunas": "coluna", "patrocinado": "patrocinado"}.get(p0, "institucional")


def ler_sitemap(nome):
    f = SITE / nome
    if not f.exists():
        return {}
    xml = f.read_text(encoding="utf-8")
    locs = re.findall(r"<loc>([^<]+)</loc>", xml)
    lms = re.findall(r"<url><loc>([^<]+)</loc>(?:<lastmod>([^<]+)</lastmod>)?", xml)
    return {urlparse(l).path: lm for l, lm in lms} if lms else {urlparse(l).path: "" for l in locs}


def auditar():
    paginas = {}
    for f in SITE.rglob("*.html"):
        u = url_de(f)
        h = f.read_text(encoding="utf-8", errors="ignore")
        robots = (R_ROBOTS.search(h).group(1) if R_ROBOTS.search(h) else "").lower()
        canon = R_CANON.search(h)
        canon = urlparse(canon.group(1)).path if canon else ""
        refresh = R_REFRESH.search(h)
        redir = urlparse(refresh.group(1)).path if refresh else ""
        t = R_TITLE.search(h)
        d = R_DESC.search(h)
        paginas[u] = {
            "url": u, "tipo": tipo_de(u), "noindex": "noindex" in robots, "canonical": canon,
            "redireciona_para": redir, "titulo": (t.group(1).strip() if t else ""), "descricao": (d.group(1) if d else ""),
            "json_ld": bool(R_LD.search(h)), "h1": len(R_H1.findall(h)),
            "links": {urlparse(x).path for x in R_HREF.findall(h) if x.startswith("/") or x.startswith(BASE)},
        }
    recebidos = Counter()
    for p in paginas.values():
        if p["redireciona_para"]:
            continue
        for l in p["links"]:
            if l != p["url"]:
                recebidos[l] += 1
    sm = ler_sitemap("sitemap.xml")
    news = ler_sitemap("news-sitemap.xml")
    for p in paginas.values():
        p["indexavel"] = not p["noindex"] and not p["redireciona_para"] and p["url"] != "/404.html" and (not p["canonical"] or p["canonical"] == p["url"])
        p["no_sitemap"] = p["url"] in sm
        p["links_recebidos"] = recebidos[p["url"]]
    return paginas, sm, news


def resumo(paginas, sm, news):
    idx = [p for p in paginas.values() if p["indexavel"]]
    noidx = [p for p in paginas.values() if p["noindex"] and not p["redireciona_para"]]
    redirs = [p for p in paginas.values() if p["redireciona_para"]]
    fora = [p for p in idx if not p["no_sitemap"]]
    sm_ruins = [u for u in sm if u not in paginas or not paginas[u]["indexavel"]]
    # redirecionamentos: destino existe? cadeia? loop?
    def destino(u, vistos=()):
        p = paginas.get(u)
        if not p or not p["redireciona_para"]:
            return u, len(vistos)
        nxt = p["redireciona_para"]
        if nxt in vistos:
            return "LOOP", len(vistos)
        return destino(nxt, vistos + (u,))
    redir_prob = []
    for p in redirs:
        fim, saltos = destino(p["url"])
        alvo = paginas.get(fim)
        if fim == "LOOP" or saltos > 1 or not alvo:
            redir_prob.append((p["url"], p["redireciona_para"], fim, saltos))
    antigos = {p["url"] for p in redirs}
    links_antigos = defaultdict(list)
    for p in paginas.values():
        if p["redireciona_para"]:
            continue
        for l in p["links"] & antigos:
            links_antigos[l].append(p["url"])
    quebrados = defaultdict(list)
    estaticos = {"/feed.xml", "/sitemap.xml", "/news-sitemap.xml", "/llms.txt", "/busca.json"}
    for p in paginas.values():
        if p["redireciona_para"]:
            continue
        for l in p["links"]:
            if l in paginas or l in estaticos or (SITE / l.lstrip("/")).exists():
                continue
            quebrados[l].append(p["url"])
    tit = defaultdict(list)
    desc = defaultdict(list)
    for p in idx:
        tit[p["titulo"]].append(p["url"])
        if p["descricao"]:
            desc[p["descricao"]].append(p["url"])
    orfas = [p["url"] for p in idx if p["links_recebidos"] == 0 and p["url"] != "/"]
    return {
        "paginas_html": len(paginas), "indexaveis": len(idx), "noindex": len(noidx), "redirecionamentos": len(redirs),
        "sitemap": len(sm), "news_sitemap": len(news),
        "indexaveis_fora_do_sitemap": sorted((p["url"], p["tipo"], p["links_recebidos"]) for p in fora),
        "sitemap_com_url_nao_indexavel": sorted(sm_ruins),
        "noindex_por_tipo": Counter(p["tipo"] for p in noidx),
        "redirecionamentos_com_problema": redir_prob,
        "links_internos_para_url_antiga": {k: v[:5] for k, v in links_antigos.items()},
        "links_quebrados": {k: v[:5] for k, v in quebrados.items()},
        "titulos_repetidos": {k: v for k, v in tit.items() if len(v) > 1},
        "descricoes_repetidas": {k[:80]: v for k, v in desc.items() if len(v) > 1},
        "sem_json_ld_por_tipo": Counter(p["tipo"] for p in idx if not p["json_ld"]),
        "sem_h1": [p["url"] for p in idx if p["h1"] == 0],
        "orfas": orfas,
    }


def checar(paginas, sm, r):
    """Classifica os problemas: (críticos, alertas, informações). Críticos bloqueiam a publicação."""
    import xml.etree.ElementTree as ET
    from datetime import datetime, timedelta, timezone
    crit, alert, info = [], [], []
    for nome in ("sitemap.xml", "news-sitemap.xml", "feed.xml"):
        try:
            ET.parse(SITE / nome)
        except Exception as e:  # noqa: BLE001
            crit.append(f"{nome} inválido: {e}")
    if r["sitemap_com_url_nao_indexavel"]:
        crit.append(f"sitemap com {len(r['sitemap_com_url_nao_indexavel'])} URL(s) noindex, redirecionada(s) ou inexistente(s): {r['sitemap_com_url_nao_indexavel'][:5]}")
    if r["links_quebrados"]:
        alert.append(f"{len(r['links_quebrados'])} link(s) interno(s) quebrado(s): {list(r['links_quebrados'])[:5]}")
    if r["redirecionamentos_com_problema"]:
        crit.append(f"redirecionamentos em cadeia, em loop ou sem destino: {r['redirecionamentos_com_problema'][:5]}")
    if r["links_internos_para_url_antiga"]:
        alert.append(f"links internos para URL antiga (redirecionada): {r['links_internos_para_url_antiga']}")
    fora = [u for u, t, _ in r["indexaveis_fora_do_sitemap"] if t != "paginação"]
    if fora:
        alert.append(f"páginas indexáveis fora do sitemap: {fora[:10]}")
    if r["titulos_repetidos"]:
        alert.append(f"títulos repetidos: {list(r['titulos_repetidos'])[:5]}")
    if r["descricoes_repetidas"]:
        info.append(f"descrições repetidas: {list(r['descricoes_repetidas'])[:5]}")
    if r["sem_h1"]:
        alert.append(f"páginas sem H1: {r['sem_h1'][:10]}")
    if r["orfas"]:
        info.append(f"páginas indexáveis sem links internos: {r['orfas'][:10]}")
    # Sitemap de notícias: últimas 48 h, datas não futuras, mesmas URLs do sitemap geral
    gerado = datetime.fromtimestamp((SITE / "news-sitemap.xml").stat().st_mtime, timezone.utc)
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9", "n": "http://www.google.com/schemas/sitemap-news/0.9"}
    try:
        raiz = ET.parse(SITE / "news-sitemap.xml").getroot()
        for u in raiz.findall("s:url", ns):
            loc = urlparse(u.find("s:loc", ns).text).path
            dt = datetime.fromisoformat(u.find(".//n:publication_date", ns).text)
            if dt > gerado + timedelta(minutes=5):
                crit.append(f"news-sitemap com data futura: {loc} {dt}")
            if dt < gerado - timedelta(hours=49):
                alert.append(f"news-sitemap com notícia antiga (mais de 48 h): {loc}")
            if loc not in sm:
                crit.append(f"notícia do news-sitemap fora do sitemap geral: {loc}")
            if u.find(".//n:language", ns).text != "pt" or not u.find(".//n:name", ns).text:
                crit.append(f"news-sitemap sem idioma pt ou sem nome da publicação: {loc}")
            if not (u.find(".//n:title", ns).text or "").strip():
                crit.append(f"news-sitemap sem título: {loc}")
    except Exception as e:  # noqa: BLE001
        crit.append(f"news-sitemap ilegível: {e}")
    agora = datetime.now(timezone.utc) + timedelta(minutes=5)
    r_ld = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
    for p in paginas.values():
        if p["redireciona_para"]:
            continue
        h = (SITE / p["url"].lstrip("/") / "index.html").read_text(encoding="utf-8", errors="ignore") if p["url"].endswith("/") else ""
        for bloco in r_ld.findall(h):
            try:
                json.loads(bloco)
            except ValueError as e:
                crit.append(f"JSON-LD inválido em {p['url']}: {e}")
        if p["tipo"] == "matéria" and p["indexavel"]:
            if '"datePublished"' not in h:
                alert.append(f"matéria sem datePublished: {p['url']}")
            if "og:image" not in h:
                alert.append(f"matéria sem imagem de compartilhamento: {p['url']}")
            hero = re.search(r'<img [^>]*fetchpriority="high"[^>]*>', h)
            if hero and re.search(r'alt=""', hero.group(0)):
                alert.append(f"foto principal sem texto alternativo: {p['url']}")
            dp = re.search(r'"datePublished":"([^"]+)"', h)
            if dp and datetime.fromisoformat(dp.group(1)) > agora:
                alert.append(f"matéria com data de publicação futura: {p['url']}")
            if p["url"].split("/")[1] in ("rodadas", "modelos", "economia") and 'class="source"' not in h:
                alert.append(f"matéria de Deals, Tendências ou Economia sem fonte visível: {p['url']}")
    # perfis de investidor duplicados (mesmo nome com e sem Capital/Ventures/...)
    slugs = {u.split("/")[2] for u in paginas if u.startswith("/investidores/") and u.count("/") == 3 and not paginas[u]["redireciona_para"]}
    for s in sorted(slugs):
        for suf in ("-capital", "-ventures", "-vc", "-partners", "-investimentos", "-invest", "-fund"):
            if s + suf in slugs:
                alert.append(f"perfis de investidor possivelmente duplicados: /investidores/{s}/ e /investidores/{s}{suf}/")
    # operações financeiras duplicadas: mesma empresa e mesmo valor em até 7 dias
    try:
        rods = json.loads((ROOT / "content" / "relatorios" / "rodadas-investidores.json").read_text(encoding="utf-8"))
        vistos = {}
        for x in sorted(rods, key=lambda x: x["data"]):
            k = (x["empresa"].strip().lower(), x.get("usd"))
            if x.get("usd") and k in vistos and (datetime.fromisoformat(x["data"]) - datetime.fromisoformat(vistos[k])).days <= 7:
                alert.append(f"possível operação duplicada: {x['empresa']} {x.get('valor')} em {vistos[k]} e {x['data']}")
            vistos[k] = x["data"]
    except (OSError, ValueError, KeyError) as e:
        alert.append(f"base de rodadas ilegível: {e}")
    sem_ld = [p["url"] for p in paginas.values() if p["indexavel"] and not p["json_ld"]]
    if sem_ld:
        info.append(f"{len(sem_ld)} página(s) indexável(is) sem JSON-LD: {sem_ld[:5]}")
    return crit, alert, info


if __name__ == "__main__":
    paginas, sm, news = auditar()
    r = resumo(paginas, sm, news)
    args = sys.argv[1:]
    if "--csv" in args:
        with open(args[args.index("--csv") + 1], "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["url", "tipo", "indexavel", "noindex", "canonical", "redireciona_para", "no_sitemap", "links_recebidos", "titulo"])
            for p in sorted(paginas.values(), key=lambda p: p["url"]):
                w.writerow([p["url"], p["tipo"], p["indexavel"], p["noindex"], p["canonical"], p["redireciona_para"], p["no_sitemap"], p["links_recebidos"], p["titulo"]])
    if "--json" in args:
        Path(args[args.index("--json") + 1]).write_text(json.dumps(r, ensure_ascii=False, indent=1, default=list), encoding="utf-8")
    for k in ("paginas_html", "indexaveis", "noindex", "redirecionamentos", "sitemap", "news_sitemap"):
        print(f"{k}: {r[k]}")
    for k in ("indexaveis_fora_do_sitemap", "sitemap_com_url_nao_indexavel", "redirecionamentos_com_problema", "links_internos_para_url_antiga",
              "links_quebrados", "titulos_repetidos", "descricoes_repetidas", "sem_h1", "orfas"):
        print(f"{k}: {len(r[k])}")
    print("noindex_por_tipo:", dict(r["noindex_por_tipo"]))
    print("sem_json_ld_por_tipo:", dict(r["sem_json_ld_por_tipo"]))
    if "--checar" in args:
        crit, alert, info = checar(paginas, sm, r)
        for nivel, itens in (("ERRO CRÍTICO", crit), ("ALERTA", alert), ("INFORMAÇÃO", info)):
            for x in itens:
                print(f"{nivel}: {x}")
        print(f"Auditoria: {len(crit)} crítico(s), {len(alert)} alerta(s), {len(info)} informação(ões).")
        sys.exit(1 if crit else 0)
