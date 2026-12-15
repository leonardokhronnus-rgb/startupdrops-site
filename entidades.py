"""Páginas de empresa e de setor, geradas da base de rodadas (content/relatorios/rodadas-investidores.json).

Não altera a base: o agrupamento de setores é feito aqui, só para as páginas.
"""
import statistics
from collections import Counter, defaultdict

# Setores da base agrupados em páginas (a base usa nomes livres; aqui eles viram poucos grupos estáveis)
GRUPOS = {
    "Fintech": ["Fintech", "Fintech e agro", "Infraestrutura financeira", "IA para finanças"],
    "Inteligência artificial": ["IA", "IA para empresas", "Inteligência artificial", "Infraestrutura de IA", "IA física"],
    "Software B2B": ["Software B2B", "SaaS", "Infraestrutura de dados", "Segurança"],
    "Saúde": ["Saúde", "Healthtech", "Biotecnologia"],
    "Varejo e e-commerce": ["Varejo e e-commerce", "Bens de consumo"],
    "Mobilidade e logística": ["Mobilidade", "Logística"],
    "Clima e energia": ["Clima e energia"],
    "Educação": ["Educação", "Edtech"],
    "Imobiliário": ["Imobiliário", "Proptech"],
    "Seguros": ["Seguros"],
    "Alimentos e foodtech": ["Foodtech", "Alimentos"],
    "Agro": ["Agro"],
    "RH": ["HR Tech"],
}
MIN_SETOR = 5  # setor com menos operações que isso não ganha página
_DE = {s: g for g, ss in GRUPOS.items() for s in ss}


def grupo(setor):
    return _DE.get((setor or "").strip())


def _fmt_usd(v):
    if not v:
        return "—"
    if v >= 1000:
        return f"US$ {v / 1000:.1f} bi".replace(".", ",").replace(",0 bi", " bi")
    return f"US$ {v:.1f} mi".replace(".", ",").replace(",0 mi", " mi")


def _br(iso):
    return f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}"


def indice(rodadas, slugify):
    """Monta empresas e setores. `rodadas` já vem com r["inv"] (lista de investidores) preenchida por perfis.indice."""
    emp, usados = {}, {}
    for r in rodadas:
        if r.get("pais") == "Estados Unidos":
            r["pais"] = "EUA"  # só na exibição; a base não é alterada
    por_emp = defaultdict(list)
    for r in rodadas:
        por_emp[r["empresa"].strip()].append(r)
    for nome, rs in por_emp.items():
        slug = slugify(nome)
        if not slug or slug == "drop" or slug in usados:
            continue  # nome sem letras ou endereço repetido: fica sem página
        usados[slug] = nome
        rs.sort(key=lambda r: r["data"], reverse=True)
        emp[nome] = dict(nome=nome, slug=slug, href=f"/empresas/{slug}/", rodadas=rs)
    setores = {}
    por_set = defaultdict(list)
    for r in rodadas:
        g = grupo(r["setor"])
        if g:
            por_set[g].append(r)
    for g, rs in por_set.items():
        if len(rs) >= MIN_SETOR:
            rs.sort(key=lambda r: r["data"], reverse=True)
            setores[g] = dict(nome=g, slug=slugify(g), href=f"/setores/{slugify(g)}/", rodadas=rs)
    emp_href = {n.lower(): e["href"] for n, e in emp.items()}
    setor_href = {s.lower(): setores[g]["href"] for s, g in _DE.items() if g in setores}
    setor_href.update({g.lower(): s["href"] for g, s in setores.items()})
    return emp, setores, emp_href, setor_href


def gerar(emp, setores, perfis, drops, render, write):
    cita = defaultdict(list)  # empresa (minúsculas) -> matérias que a citam
    for d in drops:
        for e in d.get("empresas") or []:
            cita[str(e).strip().lower()].append(d)
    por_setor_drop = defaultdict(list)
    for d in drops:
        g = grupo(d.get("setor"))
        if g:
            por_setor_drop[g].append(d)

    urls = []
    for e in emp.values():
        rs = e["rodadas"]
        internas = {r["link"] for r in rs if not r.get("ext")}
        noticias = list({d["href"]: d for d in cita.get(e["nome"].lower(), []) + [d for d in drops if d["href"] in internas]}.values())
        noticias.sort(key=lambda d: d["dt"], reverse=True)
        g = grupo(rs[0]["setor"])
        inv = list(dict.fromkeys(n for r in rs for n in r["inv"]))
        e.update(
            n=len(rs), total=_fmt_usd(sum(r["usd"] or 0 for r in rs)), setor=rs[0]["setor"], pais=rs[0].get("pais") or "",
            setor_pag=setores.get(g), ultima=_br(rs[0]["data"]),
            investidores=[{"nome": n, "href": perfis[n]["href"] if n in perfis else None} for n in inv],
            noticias=noticias[:8],
            # sem matéria nossa a página teria só uma linha: fica fora do Google até a cobertura crescer
            noindex=not noticias and len(rs) < 2,
        )
    for g, s in setores.items():
        for e in emp.values():
            if e["setor_pag"] is s:
                s.setdefault("empresas", []).append(e)
    for e in emp.values():
        pares = [x for x in (e["setor_pag"] or {}).get("empresas", []) if x is not e]
        e["pares"] = sorted(pares, key=lambda x: x["rodadas"][0]["data"], reverse=True)[:12]
        partes = [f"{e['nome']} tem {e['n']} {'operação' if e['n'] == 1 else 'operações'} na base do StartupDrops"]
        if e["investidores"]:
            partes.append("investidores: " + ", ".join(i["nome"] for i in e["investidores"][:4]))
        e["desc"] = "; ".join(partes) + ". Rodadas, valores, investidores e notícias."
        write(e["href"], render("empresa.html", active="relatorios", title=f"{e['nome']}: rodadas, investidores e notícias", e=e))
        if not e["noindex"]:
            urls.append(e["href"])

    for g, s in setores.items():
        rs = s["rodadas"]
        vals = [r["usd"] for r in rs if r["usd"]]
        co = Counter(n for r in rs for n in r["inv"])
        s.update(
            n=len(rs), total=_fmt_usd(sum(vals)), mediana=_fmt_usd(statistics.median(vals)) if vals else "—", n_valor=len(vals),
            desde=_br(min(r["data"] for r in rs)), ate=_br(rs[0]["data"]),
            br=sum(1 for r in rs if r.get("pais") == "Brasil"),
            top_inv=[{"nome": n, "vezes": c, "href": perfis[n]["href"]} for n, c in co.most_common(12) if n in perfis],
            maiores=sorted([r for r in rs if r["usd"]], key=lambda r: r["usd"], reverse=True)[:5],
            noticias=por_setor_drop.get(g, [])[:8],
            empresas=sorted(s.get("empresas", []), key=lambda x: x["nome"].lower()),
        )
        s["desc"] = (f"{s['n']} rodadas e operações de {g} na base do StartupDrops, {s['br']} no Brasil: "
                     f"quem captou, quanto, os investidores mais ativos e as notícias do setor.")
        write(s["href"], render("setor.html", active="relatorios", title=f"{g}: rodadas, startups e investidores do setor", s=s))
        urls.append(s["href"])

    lista_set = sorted(setores.values(), key=lambda s: -s["n"])
    write("/setores/", render("setores.html", active="relatorios", title="Setores: rodadas e investidores por mercado", setores=lista_set))
    lista_emp = sorted([e for e in emp.values() if not e["noindex"]], key=lambda e: e["nome"].lower())
    for x in lista_emp:
        x["inicial"] = x["nome"][0].upper() if x["nome"][0].isalpha() else "0-9"
    write("/empresas/", render("empresas.html", active="relatorios", title="Empresas: rodadas e investidores de cada startup", empresas=lista_emp))
    return ["/setores/", "/empresas/"] + urls
