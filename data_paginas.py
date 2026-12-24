"""Rankings e painéis de venture capital e de M&A do StartupDrops Data, calculados da base única de operações."""
import json
from collections import Counter, defaultdict
from datetime import date
from statistics import median

import entidades
import metodologia
from data_hub import COBERTURA_DESDE, MESES
from perfis import _fmt_usd


_INICIAIS = {"anjo", "pré-seed", "pre-seed", "seed"}


def _barras(pares, fmt, n=6):
    pares = [p for p in pares if p[1]][:n]
    mx = max((v for _, v in pares), default=1) or 1
    return [dict(nome=k, v=fmt(v), pct=max(round(v / mx * 100), 4)) for k, v in pares]


def _conta(n, um, varios):
    return f"{n} {um if n == 1 else varios}"


def gerar(rodadas, perfis, inv_href, emp_href, emp, render, write, so_rankings=False):
    """Com so_rankings=True, devolve só os blocos de rankings por período (para a visão geral) e não escreve nada."""
    hoje = max(r["data"] for r in rodadas)
    a, mm = hoje[:4], hoje[5:7]
    d = date.fromisoformat(hoje)
    rodadas = [r for r in rodadas if r["data"][:7] >= COBERTURA_DESDE]
    anos = sorted({r["data"][:4] for r in rodadas}, reverse=True)
    meses = sorted({r["data"][5:7] for r in rodadas})

    def nome(ano, mes, reg):
        if mes:
            per = f"{MESES[int(mes) - 1]} de {ano}"
        else:
            per = f"{ano}, a partir de {MESES[int(COBERTURA_DESDE[5:7]) - 1]}" if ano == COBERTURA_DESDE[:4] and COBERTURA_DESDE[5:7] != "01" else ano
        return per + (" no Brasil" if reg else "")

    def e_info(nome_emp):
        e = emp.get(nome_emp.strip()) or {}
        return dict(logo=e.get("logo", ""), ini=e.get("ini") or nome_emp[:2].upper(), href=emp_href.get(nome_emp.lower()) or "")

    def i_info(n):
        p = perfis.get(n) or {}
        return dict(logo=p.get("logo", ""), ini=p.get("ini") or n[:2].upper(), href=p.get("href") or inv_href.get(n.lower()) or "")

    def linha_op(r, sub=None):
        return dict(nome=r["empresa"], v=r["valor"], sub=sub if sub is not None else " · ".join(x for x in (r.get("estagio") or r["nat_rotulo"], r.get("setor")) if x),
                    **{**e_info(r["empresa"]), "href": e_info(r["empresa"])["href"] or r["link"]})

    def vc(rs, nm):
        cap = [r for r in rs if r["nat"] in metodologia.CAPTACAO]
        if not cap:
            return None
        val = [r for r in cap if r["cap"]]
        tot = metodologia.resumo(rs)
        est = Counter(r["estagio"] for r in cap if r.get("estagio"))
        setor, regiao, nat = defaultdict(float), defaultdict(float), defaultdict(float)
        for r in val:
            g = entidades.grupo(r["setor"])
            if g:
                setor[g] += r["cap"]
            regiao[metodologia.regiao(r.get("pais"))] += r["cap"]
            nat[metodologia.ROTULO.get(r["nat"], r["nat"])] += r["cap"]
        ativos = Counter(n for r in cap for n in r["inv"] if n in perfis)
        tickets = [r["cap"] for r in val]
        maior = max(val, key=lambda r: r["cap"]) if val else None
        return dict(
            nome=nm, captado=_fmt_usd(tot["captado"]), n=len(cap), n_valor=len(val), tem_estimado=tot["tem_estimado"],
            medio=_fmt_usd(sum(tickets) / len(tickets)) if tickets else "—", mediano=_fmt_usd(median(tickets)) if tickets else "—",
            maior=_fmt_usd(maior["cap"]) if maior else "—", pct_valor=round(len(val) / len(cap) * 100),
            estagios=_barras(est.most_common(), lambda v: str(v), 8), sem_estagio=sum(1 for r in cap if not r.get("estagio")),
            setores=_barras(sorted(setor.items(), key=lambda x: -x[1]), _fmt_usd, 8),
            regioes=_barras(sorted(regiao.items(), key=lambda x: -x[1]), _fmt_usd),
            naturezas=_barras(sorted(nat.items(), key=lambda x: -x[1]), _fmt_usd),
            maiores=[linha_op(r) for r in sorted(val, key=lambda r: -r["cap"])[:10]],
            ativos=[dict(nome=n, v=_conta(c, "rodada", "rodadas"), sub="", **i_info(n)) for n, c in ativos.most_common(10)],
        )

    def ma(rs, nm):
        ops = [r for r in rs if r["nat"] == "ma"]
        if not ops:
            return None
        val = [r for r in ops if r.get("usd")]
        setor, regiao = Counter(), Counter()
        for r in ops:
            g = entidades.grupo(r["setor"])
            if g:
                setor[g] += 1
            regiao[metodologia.regiao(r.get("pais"))] += 1
        comp, comp_v = Counter(), defaultdict(float)
        for r in ops:
            for n in r["inv"]:
                comp[n] += 1
                comp_v[n] += (r.get("usd") or 0) / len(r["inv"])  # compra em conjunto: o valor é dividido entre os compradores
        maior = max(val, key=lambda r: r["usd"]) if val else None

        def sub(r):
            return " · ".join(x for x in ("Comprador: " + ", ".join(r["inv"]) if r["inv"] else "", r.get("setor")) if x)
        return dict(
            nome=nm, n=len(ops), n_valor=len(val), total=_fmt_usd(sum(r["usd"] for r in val)), pct_valor=round(len(val) / len(ops) * 100),
            maior=_fmt_usd(maior["usd"]) if maior else "—",
            setores=_barras(setor.most_common(), lambda v: str(v), 8), regioes=_barras(regiao.most_common(), lambda v: str(v)),
            maiores=[linha_op(r, sub(r)) for r in sorted(val, key=lambda r: -r["usd"])[:10]],
            compradores=[dict(nome=n, v=_fmt_usd(comp_v[n]) if comp_v[n] else "Valor não divulgado", sub=_conta(comp[n], "aquisição", "aquisições"), **i_info(n))
                         for n in sorted(comp, key=lambda n: (-comp[n], -comp_v[n], n))[:10]],
            tem_estimado=any(r.get("est") for r in val),
            recentes=[dict(linha_op(r, sub(r)), v=(r["valor"] if r.get("usd") else "Valor não divulgado") + " · " + f'{r["data"][8:10]}/{r["data"][5:7]}')
                      for r in sorted(ops, key=lambda r: r["data"], reverse=True)[:12]],
        )

    def rankings(rs, nm, so_br=False):
        cap = [r for r in rs if r["nat"] in metodologia.CAPTACAO]
        mas = [r for r in rs if r["nat"] == "ma" and r.get("usd")]
        if not cap and not mas:
            return None
        val = [r for r in cap if r["cap"]]
        por_emp, n_emp, por_set, n_set = defaultdict(float), Counter(), defaultdict(float), Counter()
        for r in cap:
            g = entidades.grupo(r["setor"])
            if g:
                n_set[g] += 1
                por_set[g] += r["cap"] or 0
            if r["cap"]:
                por_emp[r["empresa"]] += r["cap"]
                n_emp[r["empresa"]] += 1
        ativos = Counter(n for r in cap for n in r["inv"] if n in perfis)
        setores = getattr(entidades, "SETORES_HREF", {})
        return dict(
            nome=nm,
            rodadas=[linha_op(r) for r in sorted(val, key=lambda r: -r["cap"])[:10]],
            empresas=[dict(nome=n, v=_fmt_usd(v), sub=_conta(n_emp[n], "rodada", "rodadas"), **e_info(n)) for n, v in sorted(por_emp.items(), key=lambda x: -x[1])[:10]]
            if any(c > 1 for c in n_emp.values()) else [],
            brasil=[linha_op(r) for r in sorted([r for r in val if (r.get("pais") or "") == "Brasil"], key=lambda r: -r["cap"])[:10]] if not so_br else [],
            iniciais=[linha_op(r) for r in sorted([r for r in val if (r.get("estagio") or "").lower() in _INICIAIS], key=lambda r: -r["cap"])[:10]],
            setores=[dict(nome=n, v=_fmt_usd(v), sub=_conta(n_set[n], "rodada", "rodadas"), logo="", ini=n[:2].upper(), href=setores.get(n, "")) for n, v in sorted(por_set.items(), key=lambda x: -x[1])[:10] if v],
            setores_n=[dict(nome=n, v=_conta(c, "rodada", "rodadas"), sub=_fmt_usd(por_set[n]) if por_set[n] else "", logo="", ini=n[:2].upper(), href=setores.get(n, "")) for n, c in n_set.most_common(10)],
            aquisicoes=[linha_op(r, "Comprador: " + ", ".join(r["inv"]) if r["inv"] else r.get("setor") or "") for r in sorted(mas, key=lambda r: -r["usd"])[:10]],
            ativos=[dict(nome=n, v=_conta(c, "rodada", "rodadas"), sub="", **i_info(n)) for n, c in ativos.most_common(10)],
        )

    paginas = [
        dict(slug="rankings", tipo="rk", fn=rankings, rotulo="Rankings", h1a="Rankings de", h1b="startups e investidores.",
             title="Rankings de startups: maiores rodadas, aquisições e setores",
             intro="As maiores rodadas e aquisições, as empresas e os setores que mais captaram e os investidores mais ativos.",
             desc="Rankings do StartupDrops Data: maiores rodadas, empresas e setores que mais captaram, maiores aquisições e investidores mais ativos, por mês."),
        dict(slug="venture-capital", tipo="vc", fn=vc, rotulo="Venture capital", h1a="Venture capital", h1b="em números.",
             title="Venture capital em números: rodadas, ticket médio e estágios",
             intro="Volume captado, número de rodadas, ticket médio e mediano, estágios, setores e regiões.",
             desc="Painel de venture capital do StartupDrops: volume captado, rodadas, ticket médio e mediano, estágios, setores e investidores mais ativos, por mês."),
        dict(slug="m-and-a", tipo="ma", fn=ma, rotulo="M&A", h1a="Fusões e aquisições", h1b="em números.",
             title="M&A em números: aquisições de startups e empresas de tecnologia",
             intro="Quantas aquisições, quanto foi divulgado, os maiores negócios e os compradores mais ativos.",
             desc="Painel de M&A do StartupDrops: número de aquisições, valor divulgado, maiores negócios, setores e compradores mais ativos, por mês."),
    ]
    if so_rankings:
        fr = {}
        for ano in anos:
            for mes in [""] + meses:
                for reg in ("", "br"):
                    rs = [r for r in rodadas if r["data"][:4] == ano and (not mes or r["data"][5:7] == mes) and (not reg or (r.get("pais") or "") == "Brasil")]
                    b = rankings(rs, nome(ano, mes, reg), bool(reg)) if rs else None
                    if b:
                        fr[f"{ano}-{mes}-{reg}"] = render("_dp_frag.html", tipo="rkx", b=b).strip()
        return fr
    paginas = [p for p in paginas if p["tipo"] == "ma"]  # rankings foram para a visão geral; o painel de venture capital saiu do ar
    urls = []
    for p in paginas:
        def bloco(ano, mes, reg):
            rs = [r for r in rodadas if r["data"][:4] == ano and (not mes or r["data"][5:7] == mes) and (not reg or (r.get("pais") or "") == "Brasil")]
            b = (p["fn"](rs, nome(ano, mes, reg), bool(reg)) if p["tipo"] == "rk" else p["fn"](rs, nome(ano, mes, reg))) if rs else None
            return render("_dp_frag.html", tipo=p["tipo"], b=b).strip() if b else ""
        ini_id = f"{a}-{mm}-"
        inicial = bloco(a, mm, "")
        frags = {}
        for ano in anos:
            for mes in [""] + meses:
                for reg in ("", "br"):
                    k = f"{ano}-{mes}-{reg}"
                    if k != ini_id:
                        h = bloco(ano, mes, reg)
                        if h:
                            frags[k] = h
        write(f"/data/{p['slug']}/paineis.json", json.dumps(frags, ensure_ascii=False, separators=(",", ":")))
        write(f"/data/{p['slug']}/", render("data_pagina.html", active="relatorios", title=p["title"], desc=p["desc"], rotulo=p["rotulo"], h1a=p["h1a"], h1b=p["h1b"],
                                              intro=p["intro"], slug=p["slug"], inicial=inicial, ini_id=ini_id, meses=[(m, MESES[int(m) - 1]) for m in meses],
                                              mes_atual=mm, anos=anos, ano_nome=a, atualizado=f"{d.day:02d}/{d.month:02d}/{a}"))
        urls.append(f"/data/{p['slug']}/")
    return urls
