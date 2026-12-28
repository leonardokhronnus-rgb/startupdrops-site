"""Perfis de investidores: monta o índice a partir das rodadas publicadas e gera as páginas."""
import json, re
from collections import Counter, defaultdict
from pathlib import Path

import metodologia

ROOT = Path(__file__).parent
NOMES = None
SLUG = None
RODADAS = []


def _fmt_usd(v):
    if not v:
        return "—"
    if v >= 1000:
        return f"US$ {v / 1000:.1f} bi".replace(".", ",").replace(",0 bi", " bi")
    return f"US$ {v:.1f} mi".replace(".", ",").replace(",0 mi", " mi")


def indice(slugify):
    meta = json.loads((ROOT / "content" / "investidores.json").read_text(encoding="utf-8"))
    rodadas = json.loads((ROOT / "content" / "relatorios" / "rodadas-investidores.json").read_text(encoding="utf-8"))
    rodadas = metodologia.unicas(rodadas)  # matérias diferentes sobre a mesma transação contam uma vez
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

    # mesmo fundo escrito com caixa diferente (VOX Capital / Vox Capital) vira um perfil só:
    # vale a grafia que tem ficha em investidores.json ou, senão, a mais usada
    from collections import Counter as _C
    _uso = _C(n for r in rodadas for n in nomes(r["investidores"]))
    _grafia = {}
    for n, _ in _uso.most_common():
        k = slugify(n)
        if k not in _grafia or (n in meta["perfis"] and _grafia[k] not in meta["perfis"]):
            _grafia[k] = n
    _nomes_brutos = nomes

    def nomes(txt):
        out = []
        for n in _nomes_brutos(txt):
            n = _grafia.get(slugify(n), n)
            if n not in out:
                out.append(n)
        return out

    global NOMES, RODADAS, SLUG
    NOMES = nomes
    SLUG = slugify
    RODADAS = rodadas
    metodologia.anotar(rodadas)
    inv = defaultdict(list)
    for r in rodadas:
        r["inv"] = nomes(r["investidores"])
        # fundo captado aparece também no perfil da gestora
        if r.get("gestora"):
            for g in nomes(r["gestora"]):
                if g not in r["inv"]:
                    r["inv"].append(g)
        for n in r["inv"]:
            inv[n].append(r)
    perfis = {}
    for nome, rs in inv.items():
        m = meta["perfis"].get(nome, {})
        dom = m.get("dominio") or (re.sub(r"^https?://(www\.)?", "", m["site"]).split("/")[0] if m.get("site") else "")
        logo = f"https://www.google.com/s2/favicons?domain={dom}&sz=128" if dom else ""
        ini = "".join(w[0] for w in re.findall(r"[A-Za-zÀ-ú0-9]+", nome)[:2]).upper()
        perfis[nome] = dict(nome=nome, slug=slugify(nome), href=f"/investidores/{slugify(nome)}/", rodadas=rs, logo=logo, ini=ini, **m)
    # mapa usado pelas tags das matérias (nome em minúsculas, inclusive aliases)
    mapa = {n.lower(): p["href"] for n, p in perfis.items()}
    for a, alvo in aliases.items():
        if alvo in perfis:
            mapa[a.lower()] = perfis[alvo]["href"]
    return perfis, mapa, meta.get("_pesquisado_em")


# Operação a partir deste valor (US$ milhões) já basta para o perfil entrar no Google
INDEXA_USD = 5


def gerar(perfis, pesquisado_em, drops, render, write):
    for p in perfis.values():
        rs = p["rodadas"]
        co = Counter(n for r in rs for n in r["inv"] if n != p["nome"])
        setores = Counter(r["setor"] for r in rs if r["setor"])
        estagios = Counter(r["estagio"] for r in rs if r["estagio"])
        p.update(
            n=sum(1 for r in rs if r["nat"] in metodologia.CAPTACAO) or len(rs), so_outras=not any(r["nat"] in metodologia.CAPTACAO for r in rs),
            total=_fmt_usd(sum(r["cap"] for r in rs)), ultimo=rs[0]["data"],
            empresas=list(dict.fromkeys(r["empresa"] for r in rs)),
            setores_base=setores.most_common(4), estagio_comum=estagios.most_common(1)[0][0] if estagios else None,
            coinv=[{"nome": n, "vezes": c, "href": perfis[n]["href"]} for n, c in co.most_common(10)],
            noticias=[d for d in drops if any(p["nome"].lower() == e.lower() for e in d["empresas"])][:6],
            # perfis com uma rodada, sem dados pesquisados e sem operação de US$ 5 mi ou mais ficam fora do Google até a base crescer
            noindex=len(rs) < 2 and not p.get("tese") and max(max(r.get("cap") or 0, r.get("usd") or 0) for r in rs) < INDEXA_USD,
        )
    lista = sorted(perfis.values(), key=lambda p: (-p["n"], p["nome"].lower()))
    for p in lista:
        write(p["href"], render("perfil_investidor.html", active="relatorios", title=p.get("titulo_seo") or (f"{p['nome']}: portfólio, rodadas e como enviar pitch" if (p.get("pitch") or p.get("email") or p.get("contato")) else f"{p['nome']}: portfólio, rodadas e coinvestidores"), p=p,
                                pesquisado_em=pesquisado_em))
    # Ranking: os dados vão para a página e o filtro (mês, ano, origem) é calculado no navegador
    todas = list({(r["link"], r["empresa"], r["data"]): r for p in lista for r in p["rodadas"]}.values())
    idx = {p["nome"]: i for i, p in enumerate(lista)}
    dados = dict(
        inv=[{"n": p["nome"], "h": p["href"], "br": p.get("pais") == "Brasil", "l": p["logo"], "a": p["ini"]} for p in lista],
        # só captações (equity, dívida, misto): comprador em M&A, bolsa de IPO e cotista de fundo não são investidores da rodada
        rod=[{"m": r["data"][:7], "e": r["empresa"], "u": r["cap"], "r": True, "s": r["setor"] if r["setor"] not in ("", "Venture capital") else "Outros",
              "i": [idx[n] for n in r["inv"] if n in idx]} for r in todas if r["nat"] in metodologia.CAPTACAO],
    )
    anos = sorted({r["data"][:4] for r in todas}, reverse=True)
    from datetime import datetime, timezone, timedelta
    agora = datetime.now(timezone(timedelta(hours=-3)))
    # ranking do período padrão (mês e ano atuais) já no HTML: buscadores e IAs leem sem JavaScript
    # e a página não "pula" quando o script roda; o script refaz a mesma conta ao trocar o filtro
    ym = f"{agora.year}-{agora.month:02d}"
    rs_mes = [r for r in dados["rod"] if r["m"] == ym]
    cont = {}
    for r in rs_mes:
        for k in r["i"]:
            x = cont.setdefault(k, {"k": k, "n": 0, "u": 0.0})
            x["n"] += 1
            x["u"] += r["u"]
    ini = sorted(cont.values(), key=lambda x: (-x["n"], -x["u"], dados["inv"][x["k"]]["n"].casefold()))
    ini = [dict(x, v=dados["inv"][x["k"]], u_fmt=_fmt_usd(x["u"])) for x in ini]
    MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
    rk_ini = dict(lista=ini, tot=_fmt_usd(sum(r["u"] for r in rs_mes)), rod=len(rs_mes), inv=len(ini),
                  per=f"{MESES[agora.month - 1]} de {agora.year}")
    write("/relatorios/investidores/", render("relatorios_investidores.html", active="relatorios", title="Ranking de investidores",
                                              dados=json.dumps(dados, ensure_ascii=False, separators=(",", ":")), anos=anos,
                                              mes_atual=agora.month, ano_atual=str(agora.year), lista=lista, rk=rk_ini))
    # grafias antigas (aliases) com endereço próprio levam ao perfil que ficou
    meta = json.loads((ROOT / "content" / "investidores.json").read_text(encoding="utf-8"))
    for velho, novo in meta["aliases"].items():
        alvo = perfis.get(novo)
        vs = alvo and SLUG(velho)
        if alvo and vs and f"/investidores/{vs}/" != alvo["href"] and vs not in {x["slug"] for x in perfis.values()}:
            h = alvo["href"]
            write(f"/investidores/{vs}/", f'<!doctype html><meta charset="utf-8"><meta name="robots" content="noindex"><link rel="canonical" href="{h}">'
                  f'<meta http-equiv="refresh" content="0;url={h}"><script>location.replace("{h}")</script><a href="{h}">{alvo["nome"]}</a>')
    ir = '<!doctype html><meta charset="utf-8"><meta name="robots" content="noindex"><link rel="canonical" href="/relatorios/investidores/"><meta http-equiv="refresh" content="0;url=/relatorios/investidores/">'
    write("/investidores/", ir)
    return ["/relatorios/investidores/"] + [p["href"] for p in lista if not p["noindex"]]
