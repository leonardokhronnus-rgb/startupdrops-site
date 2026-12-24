"""Mapas de mercado do StartupDrops Data: empresas brasileiras da base, agrupadas por subsetor."""
from datetime import date

import entidades
import metodologia
from perfis import _fmt_usd

MAPAS = [
    dict(slug="fintechs-brasileiras", grupo="Fintech", subs=lambda: entidades.SUB_FINTECH, nome="fintechs brasileiras", rotulo="Fintech", h1="Fintechs brasileiras",
         title="Mapa das fintechs brasileiras: empresas por segmento",
         desc="Mapa das fintechs brasileiras que captaram ou foram negociadas, por segmento: crédito, pagamentos, bancos digitais, infraestrutura, criptoativos e mais."),
    dict(slug="ia-brasileira", grupo="Inteligência artificial", subs=lambda: entidades.SUB_IA, nome="startups brasileiras de IA", rotulo="Inteligência artificial", h1="Startups brasileiras de IA",
         title="Mapa das startups brasileiras de inteligência artificial",
         desc="Mapa das startups brasileiras de inteligência artificial que captaram ou foram negociadas, por segmento: agentes, IA para empresas, dados, marketing e mais."),
]
HREF = {m["grupo"]: f"/data/mapas/{m['slug']}/" for m in MAPAS}  # setor -> mapa (as páginas de setor usam para a aba)


def _dmy(d):
    return f"{d[8:10]}/{d[5:7]}/{d[:4]}"


def _linhas(grupos):
    """Distribui os segmentos em uma grade de 12 colunas, com largura proporcional ao número de empresas.
    Segmentos com menos de 6 empresas vão juntos para uma faixa final."""
    grandes = [g for g in grupos if len(g["itens"]) >= 14]
    medios = [g for g in grupos if 6 <= len(g["itens"]) < 14]
    minis = [g for g in grupos if len(g["itens"]) < 6]
    for g in grandes:
        g["span"] = 12
    while medios:
        if len(medios) == 1:
            medios.pop(0)["span"] = 12
        elif len(medios[0]["itens"]) >= 9 or len(medios) in (2, 4):
            for g in (medios.pop(0), medios.pop(0)):
                g["span"] = 6
        else:
            for g in (medios.pop(0), medios.pop(0), medios.pop(0)):
                g["span"] = 4
    return [g for g in grupos if len(g["itens"]) >= 6], minis


def gerar(rodadas, emp, setores, render, write):
    hoje = max(r["data"] for r in rodadas)
    d = date.fromisoformat(hoje)
    atualizado = f"{d.day:02d}/{d.month:02d}/{d.year}"
    lista_set = sorted(setores.values(), key=lambda s: s["nome"]) if isinstance(setores, dict) else sorted(setores, key=lambda s: s["nome"])
    feitos = []
    for m in MAPAS:
        por_emp = {}
        for r in rodadas:
            if (r.get("pais") or "") != "Brasil" or r["nat"] == "fundo" or entidades.grupo(r["setor"]) != m["grupo"]:
                continue
            por_emp.setdefault(r["empresa"].strip(), []).append(r)
        itens = []
        for nome, rs in por_emp.items():
            e = emp.get(nome)
            if not e:
                continue
            rs = sorted(rs, key=lambda r: r["data"], reverse=True)
            cap = sum(r["cap"] or 0 for r in rs if r["nat"] in metodologia.CAPTACAO)
            inv = list(dict.fromkeys(n for r in rs if r["nat"] in metodologia.CAPTACAO for n in r["inv"]))
            u = rs[0]
            tipo = u.get("estagio") or (u["tipo"] if u["tipo"] != "Rodada" else "Rodada")
            itens.append(dict(nome=nome.split(" (")[0], href=e["href"], logo=e.get("logo", ""), cap=cap, cap_fmt=_fmt_usd(cap) if cap else "",
                              sub=next((r["subsetor"] for r in rs if r.get("subsetor")), ""), local=e.get("local", ""), n=len(rs),
                              inv=inv, inv_fmt=", ".join(inv[:3]) + (f" +{len(inv) - 3}" if len(inv) > 3 else ""),
                              ult=f"{tipo} · {_dmy(u['data'])}", ult_data=u["data"]))
        subs = m["subs"]()
        grupos = []
        for s in subs:
            g = sorted([i for i in itens if i["sub"] == s], key=lambda i: (-i["cap"], i["nome"].lower()))
            if g:
                grupos.append(dict(nome=s, itens=g))
        grupos.sort(key=lambda g: -len(g["itens"]))
        outras = sorted([i for i in itens if i["sub"] not in subs], key=lambda i: i["nome"].lower())
        for i in outras:
            i["sub"] = ""
        blocos, minis = _linhas(grupos)
        tabela = sorted(itens, key=lambda i: (-i["cap"], i["nome"].lower()))
        setor = next((s for s in lista_set if s["nome"] == m["grupo"]), None)
        m2 = dict(m, href=HREF[m["grupo"]], png=f"/data/mapas/{m['slug']}/mapa-{m['slug']}.png", pdf=f"/data/mapas/{m['slug']}/mapa-{m['slug']}.pdf", n=len(itens), n_seg=len(grupos), setor_href=setor["href"] if setor else "/setores/",
                  total=_fmt_usd(sum(i["cap"] for i in itens)), n_inv=len({n for i in itens for n in i["inv"]}))
        write(m2["href"], render("mapa.html", active="relatorios", title=m["title"], desc=m["desc"], m=m2, blocos=blocos, minis=minis, outras=outras,
                                 tabela=tabela, atualizado=atualizado, setores=lista_set, mapa_de=HREF))
        # Arte para compartilhar: página sem navegação, de onde saem o PNG e o PDF (scripts/mapas_arquivos.py)
        write(m2["href"] + "arte/", render("mapa_arte.html", m=m2, blocos=blocos, minis=minis, outras=outras, atualizado=atualizado))
        feitos.append(m2)
    write("/data/mapas/", render("mapas.html", active="relatorios", title="Mapas de mercado: fintechs e startups de IA do Brasil", mapas=feitos, atualizado=atualizado))
    return ["/data/mapas/"] + [m["href"] for m in feitos], feitos
