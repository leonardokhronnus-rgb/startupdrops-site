"""Páginas de setores: deals, investidores e notícias de cada setor, a partir da base pública."""
import json
from pathlib import Path
import perfis

ROOT = Path(__file__).parent


def indice():
    conf = json.loads((ROOT / "content" / "setores.json").read_text(encoding="utf-8"))
    deals = json.loads((ROOT / "content" / "relatorios" / "deals-setores.json").read_text(encoding="utf-8"))
    out = []
    for slug, c in conf.items():
        ds = [d for d in deals if d["setor"] in c["setores"]]
        if len(ds) >= 2:  # setor com pouco material ainda não ganha página
            out.append(dict(slug=slug, href=f"/setores/{slug}/", deals=ds, **c))
    return out


def gerar(setores, inv_perfis, drops, render, write, ano_atual, mes_atual):
    lista = sorted(inv_perfis.values(), key=lambda p: p["nome"].lower())
    idx = {p["nome"]: i for i, p in enumerate(lista)}
    inv = [{"n": p["nome"], "h": p["href"], "br": p.get("pais") == "Brasil", "l": p["logo"], "a": p["ini"]} for p in lista]
    por_href = {d["href"]: d for d in drops}
    urls = []
    for s in setores:
        dados = dict(inv=inv, rod=[{"m": d["data"][:7], "d": d["data"], "e": d["empresa"], "u": d["usd"] or 0, "t": d["tipo"],
                                    "est": d["estagio"], "v": d["valor"], "l": d["link"], "c": d["comprador"],
                                    "i": [idx[n] for n in perfis.NOMES(d["investidores"]) if n in idx]} for d in s["deals"]])
        noticias = [por_href[d["link"]] for d in s["deals"] if d["link"] in por_href][:6]
        anos = sorted({d["data"][:4] for d in s["deals"]}, reverse=True)
        write(s["href"], render("setor.html", active="setores", title=f"{s['nome']}: rodadas, M&As e investidores", s=s,
                                dados=json.dumps(dados, ensure_ascii=False, separators=(",", ":")), anos=anos,
                                ano_atual=ano_atual, noticias=noticias))
        urls.append(s["href"])
    return urls
