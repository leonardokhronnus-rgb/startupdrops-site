"""Páginas de empresa e de setor, geradas da base de rodadas (content/relatorios/rodadas-investidores.json).

Não altera a base: o agrupamento de setores é feito aqui, só para as páginas.
"""
import json, re, statistics
from pathlib import Path

import metodologia

ROOT = Path(__file__).resolve().parent
from collections import Counter, defaultdict

# Setores da base agrupados em páginas (a base usa nomes livres; aqui eles viram poucos grupos estáveis)
GRUPOS = {
    "Fintech": ["Fintech", "Fintech e agro", "Infraestrutura financeira", "IA para finanças", "Serviços financeiros", "Cripto e pagamentos"],
    "Inteligência artificial": ["IA", "IA para empresas", "Inteligência artificial", "Infraestrutura de IA", "IA física", "Dados e IA", "Segurança de IA"],
    "Software B2B": ["Software B2B", "SaaS", "Infraestrutura de dados", "Segurança", "Cibersegurança", "Ferramentas de desenvolvimento", "Martech", "Legaltech", "Software", "Software fiscal", "Jurídico"],
    "Saúde": ["Saúde", "Healthtech", "Biotecnologia", "Biotech"],
    "Varejo e e-commerce": ["Varejo e e-commerce", "Bens de consumo", "E-commerce"],
    "Mobilidade e logística": ["Mobilidade", "Logística"],
    "Clima e energia": ["Clima e energia", "Climatech", "Energia"],
    "Educação": ["Educação", "Edtech"],
    "Imobiliário": ["Imobiliário", "Proptech"],
    "Seguros": ["Seguros", "Insurtech"],
    "Alimentos e foodtech": ["Foodtech", "Alimentos"],
    "Agro": ["Agro", "Agtech"],
    "RH": ["HR Tech", "RH"],
    "Espaço": ["Espaço e infraestrutura", "Espaço"],
    "Deep tech": ["Robótica", "Semicondutores", "Deep tech", "Hardware", "Hardware as a Service", "Defesa", "Indústria"],
    "Mídia e marketing": ["Mídia e marketing", "Marketing", "Marketing de influência"],
}
# Ícone de cada setor (traço, 24x24)
ICONES = {
    "Mídia e marketing": '<path d="M3 11v2a1 1 0 0 0 1 1h2l5 4V6L6 10H4a1 1 0 0 0-1 1z"/><path d="M15 9a4 4 0 0 1 0 6M18 6a8 8 0 0 1 0 12"/>',
    "Fintech": '<rect x="2" y="5" width="20" height="14" rx="2"/><path d="M2 10h20M6 15h4"/>',
    "Inteligência artificial": '<rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/><circle cx="12" cy="12" r="2"/>',
    "Software B2B": '<path d="M8 6l-6 6 6 6M16 6l6 6-6 6M14 4l-4 16"/>',
    "Saúde": '<path d="M12 21s-8-5-8-11a5 5 0 0 1 8-3 5 5 0 0 1 8 3c0 6-8 11-8 11z"/><path d="M9 11h6M12 8v6"/>',
    "Varejo e e-commerce": '<path d="M3 4h3l2.5 11h10L21 7H7"/><circle cx="10" cy="19" r="1.5"/><circle cx="17" cy="19" r="1.5"/>',
    "Mobilidade e logística": '<path d="M2 6h11v10H2zM13 9h5l4 4v3h-9"/><circle cx="6" cy="18" r="2"/><circle cx="17" cy="18" r="2"/>',
    "Clima e energia": '<path d="M13 2L4 14h7l-1 8 9-12h-7z"/>',
    "Educação": '<path d="M2 9l10-5 10 5-10 5z"/><path d="M6 11v5c0 1.5 2.7 3 6 3s6-1.5 6-3v-5"/>',
    "Imobiliário": '<path d="M3 11l9-8 9 8M5 10v10h14V10M10 20v-6h4v6"/>',
    "Seguros": '<path d="M12 2l8 3v6c0 5-3.5 9-8 11-4.5-2-8-6-8-11V5z"/><path d="M9 12l2 2 4-4"/>',
    "Alimentos e foodtech": '<path d="M6 2v8a2 2 0 0 0 4 0V2M8 10v12M17 2c-2 2-3 5-3 8h3v12"/>',
    "Agro": '<path d="M12 22V10M12 14c-4 0-6-2-6-6 4 0 6 2 6 6zM12 10c0-4 2-6 6-6 0 4-2 6-6 6z"/>',
    "Espaço": '<path d="M12 2c4 3 6 7 6 11l-3 3H9l-3-3c0-4 2-8 6-11z"/><circle cx="12" cy="10" r="2"/><path d="M9 16l-2 5 5-2 5 2-2-5"/>',
    "Deep tech": '<rect x="7" y="7" width="10" height="10" rx="1.5"/><path d="M10 3v4M14 3v4M10 17v4M14 17v4M3 10h4M3 14h4M17 10h4M17 14h4"/>',
    "RH": '<circle cx="9" cy="8" r="3.5"/><path d="M2 21c0-4 3-6 7-6s7 2 7 6M17 5a3.5 3.5 0 0 1 0 7M19 15c2 1 3 3 3 6"/>',
}
MIN_SETOR = 5  # setor com menos operações que isso não ganha página
_DE = {s: g for g, ss in GRUPOS.items() for s in ss}


UFS = {"AC": "Acre", "AL": "Alagoas", "AP": "Amapá", "AM": "Amazonas", "BA": "Bahia", "CE": "Ceará", "DF": "Distrito Federal",
       "ES": "Espírito Santo", "GO": "Goiás", "MA": "Maranhão", "MT": "Mato Grosso", "MS": "Mato Grosso do Sul", "MG": "Minas Gerais",
       "PA": "Pará", "PB": "Paraíba", "PR": "Paraná", "PE": "Pernambuco", "PI": "Piauí", "RJ": "Rio de Janeiro", "RN": "Rio Grande do Norte",
       "RS": "Rio Grande do Sul", "RO": "Rondônia", "RR": "Roraima", "SC": "Santa Catarina", "SP": "São Paulo", "SE": "Sergipe", "TO": "Tocantins"}
# Subsetores de fintech (lista fechada, para os mapas de mercado)
SUB_FINTECH = ["Pagamentos", "Crédito", "Bancos digitais", "Infraestrutura financeira", "Investimentos", "Seguros",
               "Gestão financeira", "Open Finance", "Antifraude", "Criptoativos", "Câmbio", "Distribuição financeira"]
# Subsetores de inteligência artificial (lista fechada)
SUB_IA = ["Agentes de atendimento e vendas", "IA para empresas", "Dados e modelos", "Marketing e pesquisa",
          "Jurídico e tributário", "Indústria e operações", "Segurança", "Assistentes pessoais"]
# Subsetores de software B2B (lista fechada)
SUB_SOFT = ["Gestão e ERP", "Vendas e CRM", "Risco, compliance e identidade", "Software para setores específicos",
            "Atendimento ao cliente", "Dados, automação e TI", "Jurídico", "Viagens corporativas"]
# Subsetores de saúde (lista fechada)
SUB_SAUDE = ["Planos e benefícios de saúde", "Software e IA para médicos e clínicas", "Gestão de hospitais e operadoras",
             "Clínicas e cuidado ao paciente", "Dispositivos e biotecnologia", "Farmácias", "Consumo e bem-estar"]


# Subsetores de mobilidade e logística (lista fechada)
SUB_MOB = ["Motos e mobilidade elétrica", "Transporte de passageiros", "Aluguel e assinatura de carros", "Logística e entregas"]
# Subsetores de varejo e e-commerce (lista fechada)
SUB_VAREJO = ["Marcas e venda direta", "Marketplaces e delivery", "Tecnologia para o varejo"]
# Subsetores de educação (lista fechada)
SUB_EDU = ["Educação básica", "Gestão e financiamento escolar", "Vestibular e mentoria", "Cursos e formação profissional"]
# Subsetores de RH (lista fechada)
SUB_RH = ["Benefícios e folha", "Recrutamento e estágios", "Gestão de pessoas"]
# Subsetores do imobiliário (lista fechada)
SUB_IMOB = ["Crédito e aluguel", "Software e IA para imobiliárias", "Compra e corretagem", "Construção", "Espaços flexíveis"]
# Subsetores de alimentos e foodtech (lista fechada)
SUB_ALIM = ["Marcas de alimentos e bebidas", "Restaurantes e franquias", "Food service", "Proteínas alternativas"]
# Subsetores de mídia e marketing (lista fechada)
SUB_MIDIA = ["Influência e creators", "Mídia e publicidade", "Martech e fidelização"]


# Setores com segmentos definidos (os que têm mapa por segmento)
SUBS_DE = {"Fintech": SUB_FINTECH, "Inteligência artificial": SUB_IA, "Software B2B": SUB_SOFT, "Saúde": SUB_SAUDE,
           "Mobilidade e logística": SUB_MOB, "Varejo e e-commerce": SUB_VAREJO, "Educação": SUB_EDU, "RH": SUB_RH,
           "Imobiliário": SUB_IMOB, "Alimentos e foodtech": SUB_ALIM, "Mídia e marketing": SUB_MIDIA}

def _local(rs):
    """Sede da empresa como a matéria informou: "Cidade, UF", ou só o estado quando a cidade não foi dita."""
    r = next((x for x in rs if x.get("uf")), None)
    if not r:
        return ""
    return f'{r["cidade"]}, {r["uf"]}' if r.get("cidade") else UFS.get(r["uf"], r["uf"])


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


_f = Path(__file__).parent / "content" / "empresas.json"
DOMINIOS = json.loads(_f.read_text(encoding="utf-8"))["dominios"] if _f.exists() else {}


INDICE_FUNDOS = {}


def indice(rodadas, slugify):
    """Monta empresas e setores. `rodadas` já vem com r["inv"] (lista de investidores) preenchida por perfis.indice."""
    emp, usados = {}, {}
    for r in rodadas:
        if r.get("pais") == "Estados Unidos":
            r["pais"] = "EUA"  # só na exibição; a base não é alterada
    por_emp = defaultdict(list)
    fundos = {}
    for r in rodadas:
        if (r.get("nat") or metodologia.natureza(r)) == "fundo":
            fundos[r["empresa"].strip()] = r  # fundo de gestora não é empresa: vai para o perfil do investidor
            continue
        por_emp[r["empresa"].strip()].append(r)
    for nome, rs in por_emp.items():
        slug = slugify(nome)
        if not slug or slug == "drop" or slug in usados:
            continue  # nome sem letras ou endereço repetido: fica sem página
        if all(r.get("sem_ficha") for r in rs):
            continue  # alvo sem nome divulgado: a operação fica na base, mas não ganha ficha
        usados[slug] = nome
        rs.sort(key=lambda r: r["data"], reverse=True)
        dom = DOMINIOS.get(nome, "")
        emp[nome] = dict(nome=nome, slug=slug, href=f"/empresas/{slug}/", rodadas=rs,
                         logo=f"https://www.google.com/s2/favicons?domain={dom}&sz=128" if dom else "",
                         site=dom,
                         ini="".join(w[0] for w in re.findall(r"[A-Za-zÀ-ú0-9]+", nome)[:2]).upper())
    setores = {}
    por_set = defaultdict(list)
    for r in rodadas:
        g = grupo(r["setor"])
        if g:
            por_set[g].append(r)
    for g, rs in por_set.items():
        if len(rs) >= MIN_SETOR:
            rs.sort(key=lambda r: r["data"], reverse=True)
            setores[g] = dict(nome=g, slug=slugify(g), href=f"/setores/{slugify(g)}/", rodadas=rs, icone=ICONES.get(g, ""))
    emp_href = {n.lower(): e["href"] for n, e in emp.items()}
    setor_href = {s.lower(): setores[g]["href"] for s, g in _DE.items() if g in setores}
    setor_href.update({g.lower(): s["href"] for g, s in setores.items()})
    INDICE_FUNDOS.clear()
    INDICE_FUNDOS.update(fundos)
    return emp, setores, emp_href, setor_href


def linha_empresa(e, rs):
    """Uma empresa como linha de mapa ou de tabela, calculada só com as operações passadas (mesma conta em todas as páginas)."""
    rs = sorted(rs, key=lambda r: r["data"], reverse=True)
    cap = sum(r["cap"] or 0 for r in rs if r["nat"] in metodologia.CAPTACAO)
    inv = list(dict.fromkeys(n for r in rs if r["nat"] in metodologia.CAPTACAO for n in r["inv"]))
    u = rs[0]
    tipo = u.get("estagio") or u["tipo"]
    return dict(nome=e["nome"].split(" (")[0], href=e["href"], logo=e.get("logo", ""), ini=e.get("ini", ""), cap=cap, cap_fmt=_fmt_usd(cap) if cap else "",
                sub=next((r["subsetor"] for r in rs if r.get("subsetor")), ""), local=e.get("local", ""), n=len(rs),
                inv=inv, inv_fmt=", ".join(inv[:3]) + (f" +{len(inv) - 3}" if len(inv) > 3 else ""),
                ult=f"{tipo} · {u['data'][8:10]}/{u['data'][5:7]}/{u['data'][:4]}", ult_data=u["data"])


def empresas_br(rodadas, emp, g):
    """Empresas brasileiras de um setor com rodada, dívida ou aquisição na base. É o critério único do mapa,
    da tabela do setor e das contagens das abas: quem muda aqui muda em todos."""
    por = {}
    for r in rodadas:
        if (r.get("pais") or "") != "Brasil" or r["nat"] == "fundo" or grupo(r["setor"]) != g:
            continue
        por.setdefault(r["empresa"].strip(), []).append(r)
    itens = []
    for nome, rs in por.items():
        e = emp.get(nome)
        if e:
            itens.append(linha_empresa(e, rs))
    return itens


def _resumo_emp(nome, setor, local, rs, rz, inv):
    """Resumo em texto corrido, só com o que a base registra (para leitores e buscadores)."""
    u = rs[0]
    onde = f", de {local}" if local else ""
    f = [f"{nome} é uma empresa de {setor if setor == 'RH' else setor.lower().replace('b2b', 'B2B')}{onde}."]
    n = len(rs)
    cap = f", com {_fmt_usd(rz['captado'])} captados" if rz.get("captado") else ""
    f.append(f"A base do StartupDrops registra {n} {'operação' if n == 1 else 'operações'} da empresa{cap}.")
    oq = "aquisição" if u.get("nat") == "ma" else " ".join(x for x in (u.get("tipo") if u.get("tipo") not in ("Rodada",) else "rodada", u.get("estagio")) if x)
    val = f", de {u['valor']}" if u.get("valor") and "não divulgado" not in u["valor"].lower() else ", de valor não divulgado"
    f.append(f"A mais recente foi em {_br(u['data'])}: {oq}{val}.")
    if inv:
        f.append(("Investidores e compradores registrados: " if any(r.get("nat") == "ma" for r in rs) else "Investidores registrados: ") + ", ".join(inv[:5]) + (" e outros." if len(inv) > 5 else "."))
    return " ".join(f)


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

    # Fichas pesquisadas (content/empresas-perfis.json): só fatos com fonte nas nossas matérias
    fp = ROOT / "content" / "empresas-perfis.json"
    fichas = json.loads(fp.read_text(encoding="utf-8")) if fp.exists() else {"perfis": {}}
    por_arquivo = {d["file"].removesuffix(".md"): d for d in drops}
    fichas_l = {k.lower(): v for k, v in fichas["perfis"].items()}

    urls = []
    for e in emp.values():
        rs = e["rodadas"]
        f = fichas_l.get(e["nome"].lower())
        if f:
            mats = [por_arquivo[m] for m in f.get("materias", []) if m in por_arquivo]
            e["ficha"] = {**f, "fontes": [{"titulo": m["titulo"], "href": m["href"], "orig": m.get("link_fonte") or "", "veiculo": m.get("fonte") or ""} for m in mats],
                          "atualizado": _br(fichas.get("_atualizado_em", ""))}
        internas = {r["link"] for r in rs if not r.get("ext")}
        noticias = list({d["href"]: d for d in cita.get(e["nome"].lower(), []) + [d for d in drops if d["href"] in internas]}.values())
        noticias.sort(key=lambda d: d["dt"], reverse=True)
        g = grupo(rs[0]["setor"])
        inv = list(dict.fromkeys(n for r in rs for n in r["inv"]))
        rz = metodologia.resumo(rs)
        e.update(
            n=len(rs), total=_fmt_usd(rz["captado"]), rz=rz, rz_fmt={k: _fmt_usd(v) for k, v in rz.items() if not isinstance(v, bool)}, setor=rs[0]["setor"], pais=rs[0].get("pais") or "", local=_local(rs), subsetor=next((r["subsetor"] for r in rs if r.get("subsetor")), ""),
            setor_pag=setores.get(g), ultima=_br(rs[0]["data"]),
            investidores=[{"nome": n, "href": perfis[n]["href"] if n in perfis else None} for n in inv],
            noticias=noticias[:8],
            perfil_inv=perfis[e["nome"]]["href"] if e["nome"] in perfis else None,
            resumo=_resumo_emp(e["nome"], g or rs[0]["setor"], _local(rs), rs, rz, inv),
            # sem matéria nossa e com uma operação pequena a página teria só uma linha: fica fora do Google até a cobertura crescer.
            # Operação de US$ 5 mi ou mais já basta para entrar (dez/2026).
            noindex=not noticias and len(rs) < 2 and max(max(r.get("cap") or 0, r.get("usd") or 0) for r in rs) < 5,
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
        vals = [r["cap"] for r in rs if r["cap"]]
        rz = metodologia.resumo(rs)
        co = Counter(n for r in rs for n in r["inv"])
        s.update(
            n=len(rs), total=_fmt_usd(rz["captado"]), rz=rz, rz_fmt={k: _fmt_usd(v) for k, v in rz.items() if not isinstance(v, bool)}, mediana=_fmt_usd(statistics.median(vals)) if vals else "—", n_valor=len(vals),
            desde=_br(min(r["data"] for r in rs)), ate=_br(rs[0]["data"]),
            br=sum(1 for r in rs if r.get("pais") == "Brasil"),
            top_inv=[{"nome": n, "vezes": c, "href": perfis[n]["href"], "logo": perfis[n].get("logo", ""), "ini": perfis[n].get("ini", "") or n[:2].upper()} for n, c in co.most_common(12) if n in perfis],
            maiores=sorted([r for r in rs if r["cap"]], key=lambda r: r["cap"], reverse=True)[:5],
            noticias=por_setor_drop.get(g, [])[:8],
            empresas=sorted(s.get("empresas", []), key=lambda x: x["nome"].lower()),
        )
        s["emp_br"] = sorted(empresas_br(rs, emp, g), key=lambda i: (-i["cap"], i["nome"].lower()))
        # Abertura em texto, montada só com os números da base (sem adjetivos nem previsões)
        br_rs = [r for r in rs if r.get("pais") == "Brasil" and r["cap"]]
        br_tot = sum(r["cap"] for r in br_rs)
        frases = [f"De {s['desde']} a {s['ate']}, o StartupDrops registrou {s['n']} operações de {g if g == 'RH' else g.lower()}, "
                  f"{s['br']} delas no Brasil."]
        if vals:
            frases.append(f"As captações com valor divulgado ({len(vals)}) somam {s['total']}, com mediana de {s['mediana']} por operação.")
        if br_rs:
            frases.append(f"No Brasil, foram {len(br_rs)} captações com valor, somando {_fmt_usd(br_tot)}.")
        if s["maiores"]:
            m = s["maiores"][0]
            frases.append(f"A maior foi a da {m['empresa']}{' (' + m['pais'] + ')' if m.get('pais') else ''}: {m['valor']}.")
        if s["top_inv"][:3]:
            nomes_i = [i["nome"] for i in s["top_inv"][:3]]
            frases.append("Os investidores que mais aparecem são " + (", ".join(nomes_i[:-1]) + " e " + nomes_i[-1] if len(nomes_i) > 1 else nomes_i[0]) + ".")
        if rz["ma"] or rz["ipo"]:
            frases.append("Aquisições e IPOs aparecem na lista, mas ficam fora do total captado.")
        s["abertura"] = " ".join(frases)
        s["desc"] = (f"{s['n']} rodadas e operações de {g} na base do StartupDrops, {s['br']} no Brasil: "
                     f"quem captou, quanto, os investidores mais ativos e as notícias do setor.")
        write(s["href"], render("setor.html", active="relatorios", title=f"{g}: rodadas, startups e investidores do setor", s=s))
        urls.append(s["href"])

    lista_set = sorted(setores.values(), key=lambda s: -s["n"])
    write("/setores/", render("setores.html", active="relatorios", title="Setores: rodadas e investidores por mercado", setores=lista_set))
    # /empresas/: mapa (empresas brasileiras por setor e segmento) e tabela (todas). Mesmo critério das páginas de setor e dos mapas:
    # empresa com rodada, dívida ou aquisição na base; quem só aparece como fundo de investimento fica de fora da lista.
    tabela = []
    for e in emp.values():
        rs = [r for r in e["rodadas"] if r["nat"] != "fundo"]
        if not rs:
            continue
        it = linha_empresa(e, rs)
        g = grupo(e.get("setor") or "")
        it.update(setor=g or "Outros setores", br=(e.get("pais") or "") == "Brasil")
        tabela.append(it)
    tabela.sort(key=lambda i: (-i["cap"], i["nome"].lower()))
    blocos = []
    for g, s in setores.items():
        its = s.get("emp_br") or []
        if its:
            blocos.append(dict(nome=g, href=s["href"], itens=its))
    outros = [i for i in tabela if i["br"] and i["setor"] == "Outros setores"]
    if outros:
        blocos.append(dict(nome="Outros setores", href="", itens=outros))
    for b in blocos:
        b["cap"] = sum(i["cap"] for i in b["itens"])
        b["cap_fmt"] = _fmt_usd(b["cap"]) if b["cap"] else ""
        subs = SUBS_DE.get(b["nome"])
        if subs:
            segs = [(x, [i for i in b["itens"] if i["sub"] == x]) for x in subs]
            segs = sorted([x for x in segs if x[1]], key=lambda x: -len(x[1]))
            resto = [i for i in b["itens"] if i["sub"] not in subs]
            b["segs"] = segs + ([("Sem segmento definido", resto)] if resto else [])
        else:
            b["segs"] = [("", b["itens"])]
    blocos.sort(key=lambda b: (b["nome"] == "Outros setores", -b["cap"]))
    n_br = sum(len(b["itens"]) for b in blocos)
    if n_br != sum(1 for i in tabela if i["br"]):
        _m = {i["href"] for b in blocos for i in b["itens"]}
        _t = {i["href"] for i in tabela if i["br"]}
        raise AssertionError(f"mapa e tabela de empresas com contagens diferentes: só no mapa {sorted(_m - _t)}, só na tabela {sorted(_t - _m)}")
    write("/empresas/", render("empresas.html", active="relatorios", title="Empresas: rodadas e investidores de cada startup",
                               tabela=tabela, blocos=blocos, n_br=n_br, n_ext=len(tabela) - n_br,
                               setores_f=[b["nome"] for b in blocos] + sorted({i["setor"] for i in tabela} - {b["nome"] for b in blocos})))
    return ["/setores/", "/empresas/"] + urls
