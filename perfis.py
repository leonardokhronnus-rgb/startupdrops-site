"""Perfis de investidores: monta o índice a partir das rodadas publicadas e gera as páginas."""
import json, re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).parent


def _fmt_usd(v):
    if not v:
        return "—"
    if v >= 1000:
        return f"US$ {v / 1000:.1f} bi".replace(".", ",").replace(",0 bi", " bi")
    return f"US$ {v:.1f} mi".replace(".", ",").replace(",0 mi", " mi")


def indice(slugify):
    meta = json.loads((ROOT / "content" / "investidores.json").read_text(encoding="utf-8"))
    rodadas = json.loads((ROOT / "content" / "relatorios" / "rodadas-investidores.json").read_text(encoding="utf-8"))
    aliases, excluir = meta["aliases"], {x.lower() for x in meta["excluir"]}

    def nomes(txt):
        txt = re.sub(r"\([^)]*\)", "", txt or "")
        out = []
        for p in re.split(r",|;|\s+e\s+", txt):
            p = p.strip(" .")
            p = aliases.get(p, p)
            if p and p.lower() not in excluir and p not in out:
                out.append(p)
        return out

    inv = defaultdict(list)
    for r in rodadas:
        r["inv"] = nomes(r["investidores"])
        for n in r["inv"]:
            inv[n].append(r)
    perfis = {}
    for nome, rs in inv.items():
        m = meta["perfis"].get(nome, {})
        perfis[nome] = dict(nome=nome, slug=slugify(nome), href=f"/investidores/{slugify(nome)}/", rodadas=rs, **m)
    # mapa usado pelas tags das matérias (nome em minúsculas, inclusive aliases)
    mapa = {n.lower(): p["href"] for n, p in perfis.items()}
    for a, alvo in aliases.items():
        if alvo in perfis:
            mapa[a.lower()] = perfis[alvo]["href"]
    return perfis, mapa, meta.get("_pesquisado_em")


def gerar(perfis, pesquisado_em, drops, render, write):
    for p in perfis.values():
        rs = p["rodadas"]
        co = Counter(n for r in rs for n in r["inv"] if n != p["nome"])
        setores = Counter(r["setor"] for r in rs if r["setor"])
        estagios = Counter(r["estagio"] for r in rs if r["estagio"])
        p.update(
            n=len(rs), total=_fmt_usd(sum(r["usd"] or 0 for r in rs)), ultimo=rs[0]["data"],
            setores_base=setores.most_common(4), estagio_comum=estagios.most_common(1)[0][0] if estagios else None,
            coinv=[{"nome": n, "vezes": c, "href": perfis[n]["href"]} for n, c in co.most_common(10)],
            noticias=[d for d in drops if any(p["nome"].lower() == e.lower() for e in d["empresas"])][:6],
            # perfis com uma rodada e sem dados pesquisados ficam fora do Google até a base crescer
            noindex=len(rs) < 2 and not p.get("tese"),
        )
    lista = sorted(perfis.values(), key=lambda p: (-p["n"], p["nome"].lower()))
    for p in lista:
        write(p["href"], render("perfil_investidor.html", active="relatorios", title=f"{p['nome']}: investimentos em startups", p=p,
                                pesquisado_em=pesquisado_em))
    # Ranking: um bloco por mês (do mais recente) e o histórico
    MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro",
             "novembro", "dezembro"]
    todas = {r["link"]: r for p in lista for r in p["rodadas"]}.values()
    meses = sorted({r["data"][:7] for r in todas}, reverse=True)
    def ranking(filtro):
        out = []
        for p in lista:
            rs = [r for r in p["rodadas"] if filtro(r)]
            if rs:
                out.append(dict(p=p, n=len(rs), vol=sum(r["usd"] or 0 for r in rs), empresas=[r["empresa"] for r in rs]))
        out.sort(key=lambda x: (-x["n"], -x["vol"], x["p"]["nome"].lower()))
        for x in out:
            x["vol_fmt"] = _fmt_usd(x["vol"])
        return out
    periodos = []
    for m in meses:
        rs = [r for r in todas if r["data"][:7] == m]
        rod = [r for r in rs if r["tipo"] == "Rodada"]
        periodos.append(dict(id=m, nome=f"{MESES[int(m[5:7]) - 1].capitalize()} {m[:4]}", rodadas=len(rod),
                             total=_fmt_usd(sum(r["usd"] or 0 for r in rod)), lista=ranking(lambda r, m=m: r["data"][:7] == m)))
    hist = dict(id="hist", nome="Histórico", rodadas=len([r for r in todas if r["tipo"] == "Rodada"]),
                total=_fmt_usd(sum(r["usd"] or 0 for r in todas if r["tipo"] == "Rodada")), lista=ranking(lambda r: True))
    write("/relatorios/investidores/", render("relatorios_investidores.html", active="relatorios", title="Ranking de investidores",
                                              periodos=periodos, hist=hist, n_inv=len(lista)))
    ir = '<!doctype html><meta charset="utf-8"><meta name="robots" content="noindex"><link rel="canonical" href="/relatorios/investidores/"><meta http-equiv="refresh" content="0;url=/relatorios/investidores/">'
    write("/investidores/", ir)
    return ["/relatorios/investidores/"] + [p["href"] for p in lista if not p["noindex"]]
