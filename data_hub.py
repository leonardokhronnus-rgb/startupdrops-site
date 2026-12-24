"""Página de entrada do StartupDrops Data (/data/): números do mês e do ano, calculados da base de rodadas."""
from collections import Counter, defaultdict
from datetime import date

import entidades
import metodologia
from perfis import _fmt_usd

COBERTURA_DESDE = "2026-11"  # primeiro mês com cobertura completa da base de operações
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
    maiores = sorted([r for r in cap if r["cap"]], key=lambda r: -r["cap"])[:10]
    return dict(
        captado=_fmt_usd(tot["captado"]), n_rod=len(cap), n_ma=len(ma), ma=_fmt_usd(tot["ma"]), n_inv=len(ativos),
        br=sum(1 for r in cap if (r.get("pais") or "") == "Brasil"), tem_estimado=tot["tem_estimado"],
        setores=[dict(nome=n, v=_fmt_usd(v), pct=max(round(v / mx * 100), 3)) for n, v in setores],
        estagios=[dict(nome=n, n=c, pct=max(round(c / mxe * 100), 6)) for n, c in est],
        maiores=[dict(empresa=r["empresa"], logo=(emp.get(r["empresa"].strip()) or {}).get("logo", ""), ini=(emp.get(r["empresa"].strip()) or {}).get("ini") or r["empresa"][:2].upper(), href=emp_href.get(r["empresa"].lower()) or r["link"], valor=r["valor"], estagio=r["estagio"] or r["nat_rotulo"],
                      setor=r["setor"], est=r["est"]) for r in maiores],
        ativos=[dict(nome=n, n=c, logo=perfis[n].get("logo", ""), ini=perfis[n].get("ini", ""), href=perfis[n]["href"]) for n, c in ativos.most_common(40) if n in perfis][:10],
    )


def gerar(rodadas, perfis, inv_href, emp_href, emp, n_set, render, write, radar_capa=""):
    import json
    import data_paginas
    rk = data_paginas.gerar(rodadas, perfis, inv_href, emp_href, emp, render, write, so_rankings=True)
    hoje = max(r["data"] for r in rodadas)
    a, mm = hoje[:4], hoje[5:7]
    d = date.fromisoformat(hoje)
    # O Data só mostra meses com cobertura completa da base; antes disso o registro era parcial.
    rodadas = [r for r in rodadas if r["data"][:7] >= COBERTURA_DESDE]
    anos = sorted({r["data"][:4] for r in rodadas}, reverse=True)
    meses = sorted({r["data"][5:7] for r in rodadas})

    def nome(ano, mes, reg):
        if mes:
            per = f"{MESES[int(mes) - 1]} de {ano}"
        else:
            per = f"{ano}, a partir de {MESES[int(COBERTURA_DESDE[5:7]) - 1]}" if ano == COBERTURA_DESDE[:4] and COBERTURA_DESDE[5:7] != "01" else ano
        return per + (" no Brasil" if reg else "")

    def bloco(ano, mes, reg):
        rs = [r for r in rodadas if (not ano or r["data"][:4] == ano) and (not mes or r["data"][5:7] == mes)
              and (not reg or (r.get("pais") or "") == "Brasil")]
        if not rs:
            return None
        return dict(id=f"{ano}-{mes}-{reg}", reg=reg, nome=nome(ano, mes, reg), **_bloco(rs, inv_href, emp_href, perfis, emp))

    atual = bloco(a, mm, "")
    paineis = {}
    for ano in anos:
        for mes in [""] + meses:
            for reg in ("", "br"):
                b = bloco(ano, mes, reg)
                if b and b["id"] != atual["id"]:
                    paineis[b["id"]] = render("data_painel_frag.html", b=b).strip() + rk.get(b["id"], "")
    write("/data/paineis.json", json.dumps(paineis, ensure_ascii=False, separators=(",", ":")))
    write("/data/", render("data.html", active="relatorios", title="StartupDrops Data: rodadas, investidores e indicadores",
                           bloco=atual, rk_ini=rk.get(atual["id"], ""), meses=[(m, MESES[int(m) - 1]) for m in meses], mes_atual=mm, anos=anos, ano_nome=a, atualizado=f"{d.day:02d}/{d.month:02d}/{a}",
                           n_ops=len(rodadas), n_inv=len(perfis), n_emp=sum(1 for e in emp.values() if not e.get("noindex")), n_set=n_set))
    return ["/data/"]
