"""Página de entrada do StartupDrops Data (/data/): números do mês e do ano, calculados da base de rodadas."""
from collections import Counter, defaultdict
from datetime import date

import entidades
import metodologia
from perfis import _fmt_usd

MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]


def _bloco(rs, inv_href, emp_href, perfis, emp):
    cap = [r for r in rs if r["nat"] in metodologia.CAPTACAO]
    ma = [r for r in rs if r["nat"] == "ma"]
    tot = metodologia.resumo(rs)
    por_setor, por_estagio = defaultdict(float), Counter()
    for r in cap:
        g = entidades.grupo(r["setor"])
        if g:
            por_setor[g] += r["cap"]
        por_estagio[r["estagio"] or "Não informado"] += 1
    setores = sorted(por_setor.items(), key=lambda x: -x[1])[:6]
    mx = setores[0][1] if setores and setores[0][1] else 1
    est = [e for e in por_estagio.most_common(7) if e[0] != "Não informado"][:6]
    mxe = est[0][1] if est else 1
    ativos = Counter(n for r in cap for n in r["inv"])
    maiores = sorted([r for r in cap if r["cap"]], key=lambda r: -r["cap"])[:5]
    return dict(
        captado=_fmt_usd(tot["captado"]), n_rod=len(cap), n_ma=len(ma), ma=_fmt_usd(tot["ma"]), n_inv=len(ativos),
        br=sum(1 for r in cap if (r.get("pais") or "") == "Brasil"), tem_estimado=tot["tem_estimado"],
        setores=[dict(nome=n, v=_fmt_usd(v), pct=max(round(v / mx * 100), 3)) for n, v in setores],
        estagios=[dict(nome=n, n=c, pct=max(round(c / mxe * 100), 6)) for n, c in est],
        maiores=[dict(empresa=r["empresa"], logo=(emp.get(r["empresa"].strip()) or {}).get("logo", ""), ini=(emp.get(r["empresa"].strip()) or {}).get("ini") or r["empresa"][:2].upper(), href=emp_href.get(r["empresa"].lower()) or r["link"], valor=r["valor"], estagio=r["estagio"] or r["nat_rotulo"],
                      setor=r["setor"], est=r["est"]) for r in maiores],
        ativos=[dict(nome=n, n=c, logo=perfis[n].get("logo", ""), ini=perfis[n].get("ini", ""), href=perfis[n]["href"]) for n, c in ativos.most_common(5) if n in perfis],
    )


def gerar(rodadas, perfis, inv_href, emp_href, emp, n_set, render, write, radar_capa=""):
    hoje = max(r["data"] for r in rodadas)
    a, m = hoje[:4], hoje[:7]
    d = date.fromisoformat(hoje)
    mes_nome = f"{MESES[d.month - 1]} de {a}"
    br = lambda rs: [r for r in rs if (r.get("pais") or "") == "Brasil"]
    do_mes, do_ano = [r for r in rodadas if r["data"][:7] == m], [r for r in rodadas if r["data"][:4] == a]
    blocos = [
        dict(id="m-todos", per="m", reg="todos", nome=mes_nome, **_bloco(do_mes, inv_href, emp_href, perfis, emp)),
        dict(id="m-br", per="m", reg="br", nome=mes_nome + " no Brasil", **_bloco(br(do_mes), inv_href, emp_href, perfis, emp)),
        dict(id="a-todos", per="a", reg="todos", nome=a, **_bloco(do_ano, inv_href, emp_href, perfis, emp)),
        dict(id="a-br", per="a", reg="br", nome=a + " no Brasil", **_bloco(br(do_ano), inv_href, emp_href, perfis, emp)),
    ]
    write("/data/", render("data.html", active="relatorios", title="StartupDrops Data: rodadas, investidores e indicadores",
                           blocos=blocos, mes_nome=mes_nome, ano_nome=a, atualizado=f"{d.day:02d}/{d.month:02d}/{a}",
                           n_ops=len(rodadas), n_inv=len(perfis), n_emp=sum(1 for e in emp.values() if not e.get("noindex")), n_set=n_set))
    return ["/data/"]
