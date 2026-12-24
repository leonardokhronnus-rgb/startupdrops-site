"""Ferramenta "investidor ideal": cruza as respostas do fundador com as rodadas registradas na base.

A lista de investidores vem do que cada um já fez (setor, estágio e tamanho das rodadas em que entrou),
e não de uma tese declarada. Só entram captações de empresas brasileiras, com investidor identificado.
"""
import json
from collections import Counter

import entidades
import metodologia

INICIAL = {"anjo", "pré-seed", "pre-seed", "seed", "pós-seed"}
SERIE_A = {"série a", "pré-série a", "bridge"}
FAIXAS = [0.2, 1, 5, 25]  # limites das faixas de tamanho da rodada, em US$ milhões


def _estagio(e):
    e = (e or "").strip().lower()
    if not e:
        return ""
    if e in INICIAL:
        return "i"
    if e in SERIE_A:
        return "a"
    if e.startswith("série") or e in ("crescimento", "pré-ipo", "growth"):
        return "c"
    return ""


def _faixa(usd):
    if not usd:
        return -1
    return sum(1 for lim in FAIXAS if usd >= lim)


def gerar(rodadas, perfis, render, write):
    setores = Counter()
    inv = []
    for nome, p in perfis.items():
        rs = [r for r in p.get("rodadas", []) if r["nat"] in metodologia.CAPTACAO and (r.get("pais") or "") == "Brasil"]
        if not rs:
            continue
        s, e, f = Counter(), Counter(), Counter()
        for r in rs:
            g = entidades.grupo(r["setor"])
            if g:
                s[g] += 1
            k = _estagio(r.get("estagio"))
            if k:
                e[k] += 1
            fx = _faixa(r["cap"])
            if fx >= 0:
                f[str(fx)] += 1
        for g in s:
            setores[g] += 1
        inv.append(dict(n=nome, h=p["href"], l=p.get("logo", ""), a=p.get("ini", "") or nome[:2].upper(), t=p.get("tipo") or "", p=p.get("pais") or "",
                        r=len(rs), s=dict(s), e=dict(e), f=dict(f), u=max(r["data"] for r in rs)[:4]))
    inv.sort(key=lambda x: (-x["r"], x["n"].lower()))
    lista_set = [g for g, _ in setores.most_common() if setores[g] >= 3]
    write("/data/investidor-ideal/investidores.json", json.dumps(inv, ensure_ascii=False, separators=(",", ":")))
    write("/data/investidor-ideal/", render("investidor_ideal.html", active="ferramentas", title="Investidor ideal: descubra quem investe em empresas como a sua",
                                           setores=lista_set, n_inv=len(inv), n_rod=len({(r["empresa"], r["data"]) for r in rodadas if r["nat"] in metodologia.CAPTACAO and (r.get("pais") or "") == "Brasil" and r["inv"]})))
    return ["/data/investidor-ideal/"]
