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
    dict(slug="software-b2b-brasil", grupo="Software B2B", subs=lambda: entidades.SUB_SOFT, nome="empresas brasileiras de software B2B", rotulo="Software B2B", h1="Software B2B no Brasil",
         title="Mapa das empresas brasileiras de software B2B por segmento",
         desc="Mapa das empresas brasileiras de software B2B que captaram ou foram negociadas, por segmento: gestão e ERP, vendas e CRM, risco e compliance, software vertical e mais."),
    dict(slug="saude-brasil", grupo="Saúde", subs=lambda: entidades.SUB_SAUDE, nome="empresas brasileiras de saúde", rotulo="Saúde", h1="Healthtechs brasileiras",
         title="Mapa das healthtechs brasileiras: empresas de saúde por segmento",
         desc="Mapa das empresas brasileiras de saúde que captaram ou foram negociadas, por segmento: planos e benefícios, software e IA para médicos, gestão hospitalar, dispositivos e mais."),
]
HREF = {m["grupo"]: f"/data/mapas/{m['slug']}/" for m in MAPAS}  # setor -> mapa (as páginas de setor usam para a aba)


def _dmy(d):
    return f"{d[8:10]}/{d[5:7]}/{d[:4]}"


def _pct(a, b):
    return round(a / b * 100) if b else 0


def _e(nomes):
    return nomes[0] if len(nomes) == 1 else ", ".join(nomes[:-1]) + " e " + nomes[-1]


def analise(itens, grupos):
    """Duas ou três leituras do mapa, calculadas só com os números da base. Cada frase tem um piso:
    se o número não sustenta a afirmação, a frase não sai."""
    n, total = len(itens), sum(i["cap"] for i in itens)
    if n < 10 or not grupos:
        return []
    out = []
    for g in grupos:
        g["p_n"], g["p_c"] = _pct(len(g["itens"]), n), _pct(g["cap"], total)
    # 1) maior segmento em número de empresas (só se for o maior sozinho)
    g0 = grupos[0]
    if len(grupos) == 1 or len(g0["itens"]) > len(grupos[1]["itens"]):
        f = f"<b>{g0['nome']} é o maior segmento:</b> {len(g0['itens'])} das {n} empresas ({g0['p_n']}%)"
        out.append(f + (f" e {g0['p_c']}% do capital captado." if total and g0["cap"] else "."))
    # 2) concentração do capital
    if total:
        top = sorted([i for i in itens if i["cap"]], key=lambda i: -i["cap"])
        if len(top) >= 2 and _pct(top[0]["cap"] + top[1]["cap"], total) >= 50:
            out.append(f"<b>Duas empresas concentram o capital:</b> {top[0]['nome']} ({top[0]['cap_fmt']}) e {top[1]['nome']} ({top[1]['cap_fmt']}) "
                       f"somam {_pct(top[0]['cap'] + top[1]['cap'], total)}% do total captado.")
        elif len(top) >= 5 and _pct(sum(i["cap"] for i in top[:5]), total) >= 35:
            out.append(f"<b>O capital é concentrado:</b> {_e([i['nome'] for i in top[:5]])} somam {_pct(sum(i['cap'] for i in top[:5]), total)}% do total captado.")
    # 3) segmento que capta mais (ou menos) do que o seu peso em número de empresas
    if total:
        cand = [g for g in grupos if len(g["itens"]) >= 3 and g is not g0]
        acima = max(cand, key=lambda g: g["p_c"] - g["p_n"], default=None)
        abaixo = min([g for g in cand if len(g["itens"]) >= 5], key=lambda g: g["p_c"] - g["p_n"], default=None)
        if acima and acima["p_c"] - acima["p_n"] >= 8:
            f = f"<b>{acima['nome']} capta mais por empresa:</b> {acima['p_n']}% das empresas e {acima['p_c']}% do capital."
            if abaixo and abaixo is not acima and abaixo["p_n"] - abaixo["p_c"] >= 6:
                f += f" Em {abaixo['nome']} é o inverso: {abaixo['p_n']}% das empresas e {abaixo['p_c']}% do capital."
            out.append(f)
        elif abaixo and abaixo["p_n"] - abaixo["p_c"] >= 8:
            out.append(f"<b>{abaixo['nome']} tem muitas empresas e pouco capital:</b> {abaixo['p_n']}% das empresas e {abaixo['p_c']}% do capital.")
    return out[:3]


def gerar(rodadas, emp, setores, render, write):
    hoje = max(r["data"] for r in rodadas)
    d = date.fromisoformat(hoje)
    atualizado = f"{d.day:02d}/{d.month:02d}/{d.year}"
    lista_set = sorted(setores.values(), key=lambda s: s["nome"]) if isinstance(setores, dict) else sorted(setores, key=lambda s: s["nome"])
    feitos = []
    for m in MAPAS:
        itens = entidades.empresas_br(rodadas, emp, m["grupo"])
        subs = m["subs"]()
        grupos = []
        for s in subs:
            g = sorted([i for i in itens if i["sub"] == s], key=lambda i: (-i["cap"], i["nome"].lower()))
            if g:
                c = sum(i["cap"] for i in g)
                grupos.append(dict(nome=s, itens=g, cap=c, cap_fmt=_fmt_usd(c) if c else ""))
        grupos.sort(key=lambda g: -len(g["itens"]))
        outras = sorted([i for i in itens if i["sub"] not in subs], key=lambda i: i["nome"].lower())
        for i in outras:
            i["sub"] = ""
        grandes, pequenos = [g for g in grupos if len(g["itens"]) >= 8], [g for g in grupos if len(g["itens"]) < 8]
        leitura = analise(itens, grupos)
        sem_valor = sum(1 for i in itens if not i["cap"])
        tabela = sorted(itens, key=lambda i: (-i["cap"], i["nome"].lower()))
        setor = next((s for s in lista_set if s["nome"] == m["grupo"]), None)
        m2 = dict(m, href=HREF[m["grupo"]], png=f"/data/mapas/{m['slug']}/mapa-{m['slug']}.png", pdf=f"/data/mapas/{m['slug']}/mapa-{m['slug']}.pdf", n=len(itens), n_seg=len(grupos), setor_href=setor["href"] if setor else "/setores/",
                  total=_fmt_usd(sum(i["cap"] for i in itens)), n_inv=len({n for i in itens for n in i["inv"]}), leitura=leitura, sem_valor=sem_valor,
                  grupos=grupos, redes=f"/data/mapas/{m['slug']}/mapa-{m['slug']}-redes.png")
        write(m2["href"], render("mapa.html", active="relatorios", title=m["title"], desc=m["desc"], m=m2, grandes=grandes, pequenos=pequenos, outras=outras,
                                 tabela=tabela, atualizado=atualizado, setores=lista_set, mapa_de=HREF))
        # Arte para compartilhar: página sem navegação, de onde saem o PNG e o PDF (scripts/mapas_arquivos.py)
        write(m2["href"] + "arte/", render("mapa_arte.html", m=m2, grupos=grupos, outras=outras, atualizado=atualizado))
        write(m2["href"] + "arte/redes/", render("mapa_arte_redes.html", m=m2, grupos=grupos, atualizado=atualizado))
        feitos.append(m2)
    write("/data/mapas/", render("mapas.html", active="relatorios", title="Mapas de mercado: fintechs, IA, software B2B e saúde no Brasil", mapas=feitos, atualizado=atualizado))
    return ["/data/mapas/"] + [m["href"] for m in feitos], feitos
