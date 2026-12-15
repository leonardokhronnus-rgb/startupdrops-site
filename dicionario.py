"""Dicionário de startup: um verbete por arquivo em content/dicionario/*.md."""
import re
from pathlib import Path

import markdown
import yaml

ROOT = Path(__file__).parent
MAX_LINKS = 3  # links automáticos para o dicionário por matéria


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
        )
    for t in termos.values():
        t["relacionados"] = [termos[s] for s in t["rel"] if s in termos]
    return termos


def padroes(termos):
    """(regex, href) do nome mais longo para o mais curto, para 'pré-seed' vencer 'seed'."""
    itens = []
    for t in termos.values():
        nomes = [t["termo"]] + t["tambem"] if " e " not in t["termo"] else t["tambem"]
        for n in nomes:
            itens.append((n, t["href"]))
    itens.sort(key=lambda x: -len(x[0]))
    # siglas (SAFE, CAC, LTV...) só casam em maiúsculas, para não pegar palavras comuns
    return [(re.compile(r"(?<![\w-])" + re.escape(n).replace(r"\ ", r"\s") + r"(?![\w-])", 0 if n.isupper() else re.I), h) for n, h in itens]


def linkar(html, pads, proprio=None):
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
            if href in usados or href == proprio or feitos >= MAX_LINKS:
                continue
            m = rx.search(p)
            if m and "\x00" not in p[max(0, m.start() - 1):m.end() + 1]:
                # marca com \x00 para outro termo não casar dentro deste link
                p = p[:m.start()] + f'\x00<a class="dic" href="{href}">{m.group(0)}</a>\x00' + p[m.end():]
                usados.add(href); feitos += 1
        partes[i] = p
    out = "".join(partes)
    # desfaz marcações e evita link dentro de link criado na mesma passada
    return out.replace("\x00", "")


def gerar(termos, site_url, render, write):
    lista = sorted(termos.values(), key=lambda t: t["termo"].lower())
    for t in lista:
        write(t["href"], render("verbete.html", active="educacao", title=f"{t['termo']}: o que é e como funciona", t=t))
    write("/dicionario/", render("dicionario.html", active="educacao", title="Dicionário de startup", termos=lista))
    return ["/dicionario/"] + [t["href"] for t in lista]
