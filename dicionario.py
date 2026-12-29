"""Dicionário de startup: um verbete por arquivo em content/dicionario/*.md."""
import re
from pathlib import Path

import markdown
import yaml

ROOT = Path(__file__).parent
MAX_LINKS = 5  # links automáticos para o dicionário por matéria
TETO_TERMO = 20  # depois de linkado em tantas matérias, o termo cede lugar aos menos linkados

# Ícone de cada verbete (traço, 24x24), no mesmo estilo dos setores
ICONES = {
    "burn-rate": '<path d="M12 2c1 4 5 6 5 11a5 5 0 0 1-10 0c0-2 1-3 2-4 0 2 1 3 2 3 0-4-1-6 1-10z"/>',
    "runway": '<path d="M4 21L9 3M20 21L15 3M12 5v3M12 11v3M12 17v3"/>',
    "valuation": '<path d="M12 3v18M5 7h14M5 7l-3 7a3.5 3.5 0 0 0 6 0zM19 7l-3 7a3.5 3.5 0 0 0 6 0zM8 21h8"/>',
    "cap-table": '<path d="M12 3a9 9 0 1 0 9 9h-9z"/><path d="M15 3.5A9 9 0 0 1 20.5 9H15z"/>',
    "vesting": '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4M8 15l3 3 5-5"/>',
    "cliff": '<path d="M2 20h8V9h5V4h7"/><path d="M15 14l3 3 3-3M18 9v8"/>',
    "term-sheet": '<path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"/><path d="M14 3v6h6M8 13h8M8 17h5"/>',
    "due-diligence": '<circle cx="11" cy="11" r="7"/><path d="M21 21l-4.5-4.5M8.5 11l2 2 3.5-4"/>',
    "safe": '<rect x="3" y="4" width="18" height="15" rx="2"/><circle cx="12" cy="11.5" r="3"/><path d="M12 8.5v-1M12 15.5v-1M7 19v2M17 19v2"/>',
    "mutuo-conversivel": '<path d="M4 8h13l-3-3M20 16H7l3 3"/>',
    "diluicao": '<path d="M12 3s6 6.5 6 11a6 6 0 0 1-12 0c0-4.5 6-11 6-11z"/><path d="M9 14a3 3 0 0 0 3 3"/>',
    "pre-seed": '<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-4 10.5c.7.7 1 1.5 1 2.5h6c0-1 .3-1.8 1-2.5A6 6 0 0 0 12 3z"/>',
    "seed": '<path d="M12 21v-9M12 12c0-4 3-7 8-7 0 5-3 7-8 7zM12 15c0-3-2-5-7-5 0 4 2 5 7 5z"/>',
    "serie-a": '<path d="M3 20h18M6 20v-5M11 20v-9M16 20v-6"/><path d="M4 9l6-5 4 3 6-4"/>',
    "cac": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
    "ltv": '<path d="M12 21s-8-5-8-11a5 5 0 0 1 8-3 5 5 0 0 1 8 3c0 6-8 11-8 11z"/>',
    "churn": '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4M16 17l5-5-5-5M21 12H9"/>',
    "mrr-e-arr": '<path d="M17 2l4 4-4 4"/><path d="M3 11V9a3 3 0 0 1 3-3h15M7 22l-4-4 4-4"/><path d="M21 13v2a3 3 0 0 1-3 3H3"/>',
    "product-market-fit": '<path d="M10 3H5a2 2 0 0 0-2 2v5a2 2 0 0 1 0 4v5a2 2 0 0 0 2 2h5a2 2 0 0 1 4 0h5a2 2 0 0 0 2-2v-5a2 2 0 0 1 0-4V5a2 2 0 0 0-2-2h-5a2 2 0 0 1-4 0z"/>',
    "earn-out": '<path d="M8 21h8M12 17v4M7 4h10v5a5 5 0 0 1-10 0zM7 6H4a3 3 0 0 0 3 4M17 6h3a3 3 0 0 1-3 4"/>',
}
ICONES.update({
    "nps": '<path d="M7 11v9H4v-9zM7 11l4-8a2 2 0 0 1 3 2l-1 4h5a2 2 0 0 1 2 2l-1.5 7a2 2 0 0 1-2 2H7"/>',
    "csat": '<circle cx="12" cy="12" r="9"/><path d="M8.5 14.5a4.5 4.5 0 0 0 7 0M9 9.5h.01M15 9.5h.01"/>',
    "inside-sales": '<path d="M4 15v-3a8 8 0 0 1 16 0v3"/><rect x="2" y="14" width="4" height="6" rx="1.5"/><rect x="18" y="14" width="4" height="6" rx="1.5"/><path d="M20 20c0 1.5-2 2-5 2"/>',
    "sdr": '<path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2z"/>',
    "icp": '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 3.5-7 8-7s8 3 8 7"/><path d="M18 3l1 2 2 .3-1.5 1.4.4 2.1-1.9-1-1.9 1 .4-2.1L15 5.300l2-.3z"/>',
    "funil-de-vendas": '<path d="M3 4h18l-7 8.500V19l-4 2v-8.500z"/>',
    "ticket-medio": '<path d="M3 9V6a1 1 0 0 1 1-1h16a1 1 0 0 1 1 1v3a3 3 0 0 0 0 6v3a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1v-3a3 3 0 0 0 0-6zM14 5v14"/>',
    "upsell-e-cross-sell": '<path d="M7 17V7M3 11l4-4 4 4"/><path d="M13 15h8M17 11v8"/>',
    "okr": '<path d="M5 21V4M5 4h12l-2.500 4 2.500 4H5"/>',
    "kpi": '<path d="M4 15a8 8 0 0 1 16 0"/><path d="M12 15l4-5"/><circle cx="12" cy="15" r="1.2"/><path d="M4 19h16"/>',
    "ebitda": '<path d="M3 3v18h18"/><path d="M7 17v-5M12 17V7M17 17v-8"/>',
    "margem-bruta": '<path d="M19 5L5 19"/><circle cx="7" cy="7" r="2.500"/><circle cx="17" cy="17" r="2.500"/>',
    "capital-de-giro": '<path d="M20 11a8 8 0 0 0-14.500-4.500L4 8M4 4v4h4M4 13a8 8 0 0 0 14.500 4.500L20 16M20 20v-4h-4"/>',
    "fluxo-de-caixa": '<path d="M3 8h13l-3-3M21 16H8l3 3"/><circle cx="12" cy="12" r="1.500"/>',
    "ponto-de-equilibrio": '<path d="M3 20L21 6M3 8l18 10"/><circle cx="12.500" cy="13" r="2"/>',
    "payback": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "roi": '<path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
    "mvp": '<path d="M12 2l9 5v10l-9 5-9-5V7z"/><path d="M3 7l9 5 9-5M12 12v10"/>',
    "unit-economics": '<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M8 7h8M8 12h.01M12 12h.01M16 12h.01M8 16h.01M12 16h.01M16 16h.01"/>',
    "conselho-consultivo": '<circle cx="12" cy="7" r="3"/><circle cx="5" cy="10" r="2.200"/><circle cx="19" cy="10" r="2.200"/><path d="M7 20c0-3 2-5 5-5s5 2 5 5M1.500 18c0-2 1.500-3.500 3.500-3.500M22.500 18c0-2-1.500-3.500-3.500-3.500"/>',
})
ICONES.update({
    "lideranca-democratica": '<path d="M4 5h16v10H9l-5 4z"/><path d="M8 9h8M8 12h5"/>',
    "lideranca-transformacional": '<path d="M12 3l2.200 5.500 5.800.500-4.400 3.800 1.400 5.700L12 15.500 6.999 18.500l1.400-5.700L4 9l5.800-.500z"/>',
    "lideranca-situacional": '<circle cx="12" cy="12" r="9"/><path d="M15.500 8.500l-2 5-5 2 2-5z"/>',
    "feedback": '<path d="M3 5h12v8H8l-5 4z"/><path d="M18 9h3v8l-3-2h-6v-2"/>',
    "one-on-one": '<circle cx="7" cy="8" r="3"/><circle cx="17" cy="8" r="3"/><path d="M2 20c0-3 2-5 5-5s5 2 5 5M12 20c0-3 2-5 5-5s5 2 5 5"/>',
    "pdi": '<path d="M4 20h16M6 20v-4h4v4M10 16v-4h4v8M14 12V8h4v12"/><path d="M5 9l4-4"/>',
    "onboarding": '<path d="M13 3h6a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-6M3 12h12M11 8l4 4-4 4"/>',
    "turnover": '<path d="M3 12a9 9 0 0 1 15-6.700L21 8M21 3v5h-5M21 12a9 9 0 0 1-15 6.700L3 16M3 21v-5h5"/>',
    "enps": '<circle cx="12" cy="12" r="9"/><path d="M8.500 14.500a4.500 4.500 0 0 0 7 0M9 9.500h.010M15 9.500h.010"/><path d="M19 3v4M17 5h4"/>',
    "employer-branding": '<path d="M3 10v4l11 4V6z"/><path d="M14 9a3 3 0 0 1 0 6M6 15v4h3v-3"/>',
    "cultura-organizacional": '<path d="M3 21h18M5 21V9l7-5 7 5v12M9 21v-6h6v6"/>',
    "microlearning": '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M10 9l5 3-5 3z"/>',
    "stock-options": '<path d="M3 17l5-5 4 3 9-9"/><path d="M15 6h6v6"/><path d="M3 21h18"/>',
    "planejamento-tributario": '<path d="M6 3h12v18l-3-2-3 2-3-2-3 2z"/><path d="M9 8h6M9 12h6M9 16h3"/>',
    "tipos-de-inovacao": '<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-4 10.500c.700.700 1 1.500 1 2.500h6c0-1 .300-1.800 1-2.500A6 6 0 0 0 12 3z"/><path d="M12 1v1M4 5l.700.700M20 5l-.700.700"/>',
})
ICONES.update({
    "tag-along": '<circle cx="8" cy="8" r="3"/><circle cx="17" cy="9" r="2.5"/><path d="M2 20c0-3.500 2.500-6 6-6s6 2.500 6 6M14 15c3.500-1 7 1 7 5"/>',
    "drag-along": '<path d="M3 12h13M12 8l4 4-4 4"/><path d="M19 5v14"/>',
    "liquidation-preference": '<path d="M4 6h16M4 12h10M4 18h6"/><path d="M18 11v8M15 16l3 3 3-3"/>',
    "anti-diluicao": '<path d="M12 2l8 3v6c0 5-3.500 9-8 11-4.500-2-8-6-8-11V5z"/><path d="M12 8s3 3 3 5a3 3 0 0 1-6 0c0-2 3-5 3-5z"/>',
    "down-round": '<path d="M3 7l6 6 4-4 8 8"/><path d="M15 17h6v-6"/>',
    "bridge-round": '<path d="M2 17h20M5 17V8M19 17V8M5 8c3 5 11 5 14 0M9 17v-5.500M12 17v-6M15 17v-5.500"/>',
    "pro-rata": '<circle cx="12" cy="12" r="9"/><path d="M12 3v9l6.500 6"/>',
    "lock-up": '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4M12 15v2"/>',
    "data-room": '<path d="M3 6a2 2 0 0 1 2-2h4l2 3h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><path d="M8 13h8M8 16h5"/>',
    "pitch-deck": '<rect x="3" y="4" width="18" height="12" rx="1.500"/><path d="M12 16v4M8 21h8M7 12l3-3 2 2 4-4"/>',
    "corporate-venture-capital": '<path d="M3 21h18M5 21V7l7-4v18M12 9h7v12M8 9v.010M8 13v.010M8 17v.010M15.500 13v.010M15.500 17v.010"/>',
    "venture-debt": '<path d="M12 3v18M16 7H10.500a2.500 2.500 0 0 0 0 5h3a2.500 2.500 0 0 1 0 5H8"/>',
    "investidor-anjo": '<ellipse cx="12" cy="4.500" rx="4" ry="1.500"/><circle cx="12" cy="10" r="2.500"/><path d="M7 21c0-3.500 2-6 5-6s5 2.500 5 6M7 15c-2.500-.500-4-2.500-4-5 2 0 3.500 1 4.500 2.500M17 15c2.500-.500 4-2.500 4-5-2 0-3.500 1-4.500 2.500"/>',
    "acqui-hire": '<circle cx="9" cy="8" r="3.500"/><path d="M2 21c0-4 3-6.500 7-6.500 1.500 0 2.800.300 4 1M18 14v6M15 17h6"/>',
    "bootstrapping": '<path d="M7 3v9l-3 5v3h14v-3c0-2-2-3-5-3.500V3z"/><path d="M7 7h6M7 10h6"/>',
    "tam-sam-som": '<circle cx="12" cy="12" r="9.500"/><circle cx="12" cy="14" r="6"/><circle cx="12" cy="16" r="2.500"/>',
    "go-to-market": '<path d="M5 21c0-5 1-9 4-13 2-2.500 5-4 9-5-1 4-2.500 7-5 9-4 3-8 4-8 9z"/><circle cx="14" cy="9" r="1.500"/><path d="M9 8L5 9l-2 3 4 1M15 14l-1 4-3 2-1-4"/>',
    "plg": '<path d="M12 2l9 5v10l-9 5-9-5V7z"/><path d="M8 13l4-4 4 4M12 9v8"/>',
    "nrr": '<path d="M20 12a8 8 0 1 1-3-6.200"/><path d="M20 4v5h-5"/><path d="M9 13l2 2 4-4"/>',
    "gmv-e-take-rate": '<path d="M3 9l1.500-5h15L21 9M3 9v11h18V9M3 9c0 1.700 1.300 3 3 3s3-1.300 3-3c0 1.700 1.300 3 3 3s3-1.300 3-3c0 1.700 1.300 3 3 3s3-1.300 3-3"/>',
    "oaas": '<circle cx="12" cy="12" r="9"/><path d="M8 12l3 3 5-6"/>',
    "media-for-equity": '<rect x="3" y="6" width="18" height="12" rx="2"/><path d="M8 21h8M12 18v3M8 3l4 3 4-3"/>',
    "equity-crowdfunding": '<circle cx="6" cy="7" r="2"/><circle cx="12" cy="5" r="2"/><circle cx="18" cy="7" r="2"/><path d="M6 10v3l6 4 6-4v-3M12 8v9M12 17v4"/>',
    "secundaria": '<path d="M4 8h13l-3-3M20 16H7l3 3"/><circle cx="12" cy="12" r="1"/>',
    "ipo": '<path d="M3 21h18M5 21V10M9 21V10M15 21V10M19 21V10M2 10l10-6 10 6z"/>',
})
_PADRAO = '<path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z"/><path d="M4 21a2 2 0 0 0 2 2h13v-4M9 8h6"/>'

# Categoria de cada verbete, usada no filtro do índice
CATEGORIAS = {
    "Captação e sociedade": ["valuation", "cap-table", "vesting", "cliff", "term-sheet", "due-diligence", "safe", "mutuo-conversivel", "diluicao", "pre-seed", "seed", "serie-a", "earn-out", "stock-options", "conselho-consultivo", "tag-along", "drag-along", "liquidation-preference", "anti-diluicao", "down-round", "bridge-round", "pro-rata", "lock-up", "data-room", "pitch-deck", "corporate-venture-capital", "venture-debt", "investidor-anjo", "acqui-hire", "media-for-equity", "equity-crowdfunding", "secundaria", "ipo"],
    "Finanças": ["burn-rate", "runway", "ebitda", "margem-bruta", "capital-de-giro", "fluxo-de-caixa", "ponto-de-equilibrio", "payback", "roi", "unit-economics", "planejamento-tributario", "mrr-e-arr", "nrr", "gmv-e-take-rate"],
    "Vendas e clientes": ["cac", "ltv", "churn", "nps", "csat", "inside-sales", "sdr", "icp", "funil-de-vendas", "ticket-medio", "upsell-e-cross-sell", "go-to-market", "plg"],
    "Produto e gestão": ["product-market-fit", "mvp", "okr", "kpi", "tipos-de-inovacao", "bootstrapping", "tam-sam-som", "oaas"],
    "Pessoas e liderança": ["lideranca-democratica", "lideranca-transformacional", "lideranca-situacional", "feedback", "one-on-one", "pdi", "onboarding", "turnover", "enps", "employer-branding", "cultura-organizacional", "microlearning"],
}
_CAT = {s: c for c, ss in CATEGORIAS.items() for s in ss}


def carregar():
    termos = {}
    for f in sorted((ROOT / "content" / "dicionario").glob("*.md")):
        m = re.match(r"---\n(.*?)\n---\n(.*)", f.read_text(encoding="utf-8"), re.S)
        meta = yaml.safe_load(m.group(1))
        slug = f.stem
        termos[slug] = dict(
            slug=slug, href=f"/dicionario/{slug}/", termo=meta["termo"], curta=meta["curta"],
            tambem=meta.get("tambem") or [], rel=meta.get("relacionados") or [],
            corpo=markdown.markdown(m.group(2).strip(), extensions=["extra", "sane_lists"]),
            inicial=meta["termo"][0].upper(),
            sem_link=bool(meta.get("sem_link")),
            atualizado=(lambda d: f"{d[8:10]}/{d[5:7]}/{d[:4]}" if d else "")(str(meta.get("atualizado") or "")),
            categoria=meta.get("categoria") or _CAT.get(slug, "Produto e gestão"),
            icone=ICONES.get(slug, _PADRAO),
            faq=[dict(p=q[0], r=q[1]) for q in meta.get("faq") or []],
            aprofundar=[dict(t=a[0], href=a[1]) for a in meta.get("aprofundar") or []],
            fontes=[dict(t=a[0], href=a[1], dom=re.sub(r"^https?://(www\.)?([^/]+).*", r"\2", a[1])) for a in meta.get("fontes") or []],
        )
    for t in termos.values():
        t["faq_ld"] = [{"@type": "Question", "name": q["p"], "acceptedAnswer": {"@type": "Answer", "text": q["r"]}} for q in t["faq"]]
        t["relacionados"] = [termos[s] for s in t["rel"] if s in termos]
    return termos


def padroes(termos):
    """(regex, href) do nome mais longo para o mais curto, para 'pré-seed' vencer 'seed'."""
    itens = []
    for t in termos.values():
        if t["sem_link"]:
            continue  # palavra comum demais para virar link automático
        nomes = [t["termo"]] + t["tambem"] if " e " not in t["termo"] else t["tambem"]
        for n in nomes:
            itens.append((n, t["href"]))
    itens.sort(key=lambda x: -len(x[0]))
    # siglas (SAFE, CAC, LTV...) só casam em maiúsculas, para não pegar palavras comuns
    return [(re.compile(r"(?<![\w-])" + re.escape(n).replace(r"\ ", r"\s") + r"(?![\w-])", 0 if n.isupper() else re.I), h) for n, h in itens]


def linkar(html, pads, proprio=None, evitar=()):
    """Liga a primeira ocorrência de cada termo, só em texto corrido (fora de links e títulos)."""
    partes = re.split(r"(<[^>]+>)", html)
    bloqueio, usados, feitos = 0, set(), 0
    for i, p in enumerate(partes):
        if p.startswith("<"):
            tag = re.match(r"</?(\w+)", p)
            if tag and tag.group(1).lower() in ("a", "h1", "h2", "h3", "h4", "code", "th"):
                bloqueio += -1 if p.startswith("</") else 1
            continue
        if bloqueio > 0 or not p.strip() or feitos >= MAX_LINKS:
            continue
        for rx, href in pads:
            if href in usados or href == proprio or href in evitar or feitos >= MAX_LINKS:
                continue
            m = rx.search(p)
            if m and "\x00" not in p[max(0, m.start() - 1):m.end() + 1]:
                # marca com \x00 para outro termo não casar dentro deste link
                p = p[:m.start()] + f'\x00<a class="dic" href="{href}">{m.group(0)}</a>\x00' + p[m.end():]
                usados.add(href); feitos += 1
        partes[i] = p
    out = "".join(partes)
    linkar.ultimos = usados
    # desfaz marcações e evita link dentro de link criado na mesma passada
    return out.replace("\x00", "")


def gerar(termos, site_url, render, write):
    lista = sorted(termos.values(), key=lambda t: t["termo"].lower())
    for t in lista:
        write(t["href"], render("verbete.html", active="educacao", title=f"{t['termo']}: o que é e como funciona", t=t))
    cats = [c for c in CATEGORIAS if any(t["categoria"] == c for t in lista)]
    write("/dicionario/", render("dicionario.html", active="educacao", title="Dicionário de startup", termos=lista, categorias=cats))
    return ["/dicionario/"] + [t["href"] for t in lista]
