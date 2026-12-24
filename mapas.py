"""Mapas de mercado do StartupDrops Data: empresas brasileiras da base, agrupadas por subsetor."""
from datetime import date

import entidades
import metodologia
from perfis import _fmt_usd

MAPAS = [
    dict(slug="fintechs-brasileiras", grupo="Fintech", subs=lambda: entidades.SUB_FINTECH, nome="fintechs brasileiras", rotulo="Fintechs",
         title="Mapa das fintechs brasileiras: empresas por segmento", h1a="Mapa das", h1b="fintechs brasileiras.",
         desc="Mapa das fintechs brasileiras que captaram ou foram negociadas, por segmento: crédito, pagamentos, bancos digitais, infraestrutura, criptoativos e mais."),
    dict(slug="ia-brasileira", grupo="Inteligência artificial", subs=lambda: entidades.SUB_IA, nome="startups brasileiras de IA", rotulo="IA",
         title="Mapa das startups brasileiras de inteligência artificial", h1a="Mapa das startups", h1b="brasileiras de IA.",
         desc="Mapa das startups brasileiras de inteligência artificial que captaram ou foram negociadas, por segmento: agentes, IA para empresas, dados, marketing e mais."),
]


def gerar(rodadas, emp, render, write):
    hoje = max(r["data"] for r in rodadas)
    d = date.fromisoformat(hoje)
    atualizado = f"{d.day:02d}/{d.month:02d}/{d.year}"
    feitos = []
    for m in MAPAS:
        por_emp = {}
        for r in rodadas:
            if (r.get("pais") or "") != "Brasil" or r["nat"] == "fundo" or entidades.grupo(r["setor"]) != m["grupo"]:
                continue
            por_emp.setdefault(r["empresa"], []).append(r)
        itens = []
        for nome, rs in por_emp.items():
            e = emp.get(nome.strip())
            if not e:
                continue
            cap = sum(r["cap"] or 0 for r in rs if r["nat"] in metodologia.CAPTACAO)
            itens.append(dict(nome=nome.split(" (")[0], href=e["href"], logo=e.get("logo", ""), ini=e.get("ini", ""), cap=cap, cap_fmt=_fmt_usd(cap) if cap else "",
                              sub=next((r["subsetor"] for r in rs if r.get("subsetor")), ""), local=e.get("local", ""),
                              inv={n for r in rs if r["nat"] in metodologia.CAPTACAO for n in r["inv"]}))
        grupos = []
        for s in m["subs"]():
            g = sorted([i for i in itens if i["sub"] == s], key=lambda i: (-i["cap"], i["nome"].lower()))
            if g:
                grupos.append(dict(nome=s, itens=g, total=_fmt_usd(sum(i["cap"] for i in g)) if sum(i["cap"] for i in g) else ""))
        grupos.sort(key=lambda g: -len(g["itens"]))
        outras = sorted([i for i in itens if not i["sub"] or i["sub"] not in m["subs"]()], key=lambda i: i["nome"].lower())
        m2 = dict(m, href=f"/data/mapas/{m['slug']}/", n=len(itens), n_class=len(itens) - len(outras), n_seg=len(grupos),
                  total=_fmt_usd(sum(i["cap"] for i in itens)), n_inv=len(set().union(*[i["inv"] for i in itens])) if itens else 0)
        write(m2["href"], render("mapa.html", active="relatorios", title=m["title"], desc=m["desc"], m=m2, grupos=grupos, outras=outras, atualizado=atualizado, mapas=MAPAS))
        feitos.append(m2)
    write("/data/mapas/", render("mapas.html", active="relatorios", title="Mapas de mercado: fintechs e startups de IA do Brasil", mapas=feitos, atualizado=atualizado))
    return ["/data/mapas/"] + [m["href"] for m in feitos], feitos
