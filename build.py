"""Monta o site do StartupDrops em _site/ a partir dos drops em content/.

Cada drop é um arquivo .md com um cabeçalho (entre ---) e o texto.
Veja MODELO.md para o formato.
"""
from collections import Counter
import html as _html
import hashlib
import json
import os
import re
import shutil
import sys
import unicodedata
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from xml.sax.saxutils import escape

import markdown
from jinja2 import Environment, FileSystemLoader, select_autoescape

import config
import og
import metodologia

ROOT = Path(__file__).parent
_dl = ROOT / "content" / "relatorios" / "deal-links.json"
DEAL_LINKS = set(json.loads(_dl.read_text(encoding="utf-8"))) if _dl.exists() else set()
OUT = ROOT / "_site"
BRT = timezone(timedelta(hours=-3))
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
MESES_LONGOS = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto",
                "setembro", "outubro", "novembro", "dezembro"]
OBRIGATORIOS = ("titulo", "editoria", "data")




def _so_link_principal(md, empresas):
    """No texto, só a empresa principal (a primeira de `empresas`) leva link.
    Investidores e outras empresas citadas viram texto simples; links de fonte continuam."""
    outros = {str(e).strip().lower() for e in empresas[1:] if str(e).strip()}
    principal = str(empresas[0]).strip().lower() if empresas else ""
    outros.discard(principal)
    if not outros:
        return md
    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda mm: mm.group(1) if mm.group(1).strip().lower() in outros else mm.group(0), md)

_PEND = {"a","o","as","os","um","uma","de","da","do","das","dos","e","em","no","na","nos","nas","com","para","por","que","ao","à","aos","às","mas","ou","se","sua","seu","seus","suas","mais","como","até","após","sobre","entre","us$","r$","é","vai","diz","tem","quer","pode","já","não","ser","pela","pelo","contra","sem","cerca","quase","numa","num","nova","novo"}
def encurta_titulo(t, lim=65, minimo=32):
    t = t.strip()
    if len(t) <= lim:
        return t
    melhor = ""
    for sep in (": ", ", e ", ", mas ", ", ", "; ", " e ", " mas ", " para ", " após ", " depois de ", " enquanto ", " com ", " em ", " que "):
        pos = [m.start() for m in re.finditer(re.escape(sep), t)]
        cands = [t[:p] for p in pos if minimo <= p <= lim]
        if cands:
            c = max(cands, key=len)
            # não corta dentro de número ("US$ 1, 5") nem deixa aspas ou parênteses abertos
            if c.count('"') % 2 or c.count("(") != c.count(")") or c.count("“") != c.count("”"):
                continue
            if len(c) > len(melhor):
                melhor = c
            if len(melhor) >= lim - 18:
                break
    if not melhor:
        pal = t[:lim + 1].rsplit(" ", 1)[0].split()
        while pal and (pal[-1].lower().strip(",.:;") in _PEND or re.fullmatch(r"[\d.,]+", pal[-1])):
            pal.pop()
        melhor = " ".join(pal)
    pal = melhor.split()
    while pal and pal[-1].lower().strip(",.:;") in _PEND:
        pal.pop()
    return " ".join(pal).rstrip(",;:—- ")


def _titulo_seo(d, limite=65):
    """Título do <title> no Google, antes do corte: o título do site mais o começo da linha fina, se couber."""
    if d.get("titulo_seo"):
        return d["titulo_seo"]
    t = (d.get("titulo") or "").strip()
    lf = (d.get("linha_fina") or "").strip()
    if not lf:
        return t
    if t.endswith("?") or ":" in t or len(t) > 60:
        return f"{t} · StartupDrops" if len(t) <= 60 else t
    comuns = {"a", "o", "as", "os", "um", "uma", "é", "em", "com", "para", "no", "na", "nos", "nas", "segundo", "depois", "seis", "quatro", "três", "dois", "duas", "cada", "mais", "procuradores", "empresa", "startup", "fintech", "seguradora"}
    frase = re.split(r"(?<=[.;])\s", lf)[0].rstrip(".;").strip()
    opcoes = [frase] + [p.strip() for p in [re.split(r",\s", frase)[0]] if len(p.split()) >= 6]
    for trecho in opcoes:
        primeira = trecho.split()[0] if trecho else ""
        if primeira.lower() in comuns:
            trecho = trecho[0].lower() + trecho[1:]
        cand = f"{t}: {trecho}"
        if len(cand) <= limite:
            return cand
    return f"{t} · StartupDrops"


def titulo_seo(d):
    """Título do <title>: até uns 65 caracteres, para o Google não cortar no meio. O título da página não muda."""
    t = _titulo_seo(d)
    if len(t) > 70 and t.endswith(" · StartupDrops"):
        t = t[: -len(" · StartupDrops")]
    return encurta_titulo(t) if len(t) > 70 else t



# Selos editoriais (campo "selo" da matéria): só quando a matéria tem apuração ou dado próprio
SELOS = {"exclusivo": "Exclusivo", "entrevista": "Entrevista", "analise": "Análise", "estudo": "Estudo StartupDrops Data"}


def slugify_antigo(s, maxlen=80):
    """Formato usado até dez/2026 (cortava no meio da palavra). Mantido só para redirecionar links antigos."""
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower()[:maxlen].rstrip("-") or "drop"


_STOP = {"de", "da", "do", "das", "dos", "em", "na", "no", "nas", "nos", "para", "pra", "com", "que", "por",
         "um", "uma", "uns", "umas", "ao", "aos", "as", "os", "se", "seu", "sua", "pelo", "pela"}


def slugify(s, maxlen=60):
    """Endereço curto e legível: sem acentos e palavras vazias, cortado em palavra inteira."""
    s = unicodedata.normalize("NFKD", str(s).replace("R$", " ").replace("US$", " ")).encode("ascii", "ignore").decode().lower()
    palavras = [p for p in re.split(r"[^a-z0-9]+", s) if p and p not in _STOP]
    out = ""
    for p in palavras:
        if len(out) + len(p) + (1 if out else 0) > maxlen:
            break
        out = f"{out}-{p}" if out else p
    while re.search(r"-(a|o|e)$", out):
        out = out[:-2]
    return out or "drop"


def parse_date(v):
    if isinstance(v, datetime):
        d = v
    elif isinstance(v, date):
        d = datetime(v.year, v.month, v.day, 8, 0)
    else:
        s, d = str(v).strip(), None
        for fmt, n in (("%Y-%m-%d %H:%M", 16), ("%Y-%m-%dT%H:%M", 16), ("%Y-%m-%d", 10)):
            try:
                d = datetime.strptime(s[:n], fmt)
                if n == 10:
                    d = d.replace(hour=8)
                break
            except ValueError:
                continue
        if d is None:
            raise ValueError(f"data inválida: {v!r} (use AAAA-MM-DD ou AAAA-MM-DD HH:MM)")
    return d.replace(tzinfo=BRT) if d.tzinfo is None else d.astimezone(BRT)


COLUNAS_ARQ = Path(__file__).parent / "content" / "colunas.json"
COLUNAS = json.loads(COLUNAS_ARQ.read_text(encoding="utf-8")) if COLUNAS_ARQ.exists() else {"colunistas": {}, "colunas": {}}

CAMPOS = {"titulo", "titulo_seo", "linha_fina", "editoria", "formato", "data", "autor", "setor", "pais", "imagem",
          "credito_imagem", "fonte", "link_fonte", "resumo", "valor", "valuation", "deal_da_semana", "deal_atual", "leitura_valuation",
          "empresas", "destaque", "na_pratica", "rascunho", "slug", "simbolo", "atualizado", "selo", "imagem_ia", "alt_imagem", "titulo_social", "descricao", "imagem_social", "vinculo",
          "patrocinado", "patrocinador", "aviso", "link_cta", "texto_cta", "site", "logo", "posicao", "coluna", "hrefs_antigos"}


def parse_header(text):
    """Lê o cabeçalho. Aceita YAML (como o painel grava) e, se não for YAML válido,
    o formato simples 'campo: valor' por linha (o valor pode ter dois-pontos)."""
    try:
        import yaml
        y = yaml.safe_load(text)
        if isinstance(y, dict) and all(isinstance(k, str) for k in y):
            meta = {}
            desc = [k for k in y if k.lower() not in CAMPOS]
            if desc:
                raise ValueError(f"campos desconhecidos {desc} (veja MODELO.md)")
            for k, v in y.items():
                k = k.lower()
                if v is None:
                    v = ""
                elif k == "data" and not isinstance(v, str):
                    v = v.strftime("%Y-%m-%d %H:%M") if hasattr(v, "hour") else v.strftime("%Y-%m-%d") + " 09:00"
                elif k == "empresas" and isinstance(v, str):
                    v = [x.strip() for x in v.strip("[]").split(",") if x.strip()]
                elif not isinstance(v, (bool, list)):
                    v = str(v)
                meta[k] = v
            return meta
    except ValueError:
        raise
    except Exception:
        pass
    meta, desconhecidos = {}, []
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if ":" not in line:
            raise ValueError(f"linha {n} sem 'campo:': {line.strip()[:60]}")
        k, v = line.split(":", 1)
        k, v = k.strip().lower(), v.strip()
        v = re.sub(r"\s{2,}#\s.*$", "", v)  # comentário no fim da linha (dois espaços + #)
        if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
            v = v[1:-1]
        if k not in CAMPOS:
            desconhecidos.append(k)
            continue
        if v.lower() in ("true", "sim"):
            v = True
        elif v.lower() in ("false", "não", "nao", ""):
            v = False if v else ""
        elif k == "empresas":
            v = [x.strip() for x in v.strip("[]").split(",") if x.strip()]
        meta[k] = v
    if desconhecidos:
        raise ValueError(f"campos desconhecidos {desconhecidos} (veja MODELO.md)")
    return meta


def load_drops():
    drops, erros = [], []
    for f in sorted((ROOT / "content").rglob("*.md")):
        if f.parent.name == "dicionario":
            continue  # verbetes têm gerador próprio (dicionario.py)
        raw = f.read_text(encoding="utf-8")
        m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", raw, re.S)
        if not m:
            erros.append(f"{f.name}: falta o cabeçalho entre ---")
            continue
        try:
            meta = parse_header(m.group(1))
        except ValueError as e:
            erros.append(f"{f.name}: {e}")
            continue
        if meta.get("patrocinado"):
            meta.setdefault("editoria", "patrocinado")
        falta = [k for k in OBRIGATORIOS if not meta.get(k)]
        if falta:
            erros.append(f"{f.name}: faltam os campos {falta}")
            continue
        if meta.get("patrocinado"):
            meta["editoria"] = "patrocinado"
        elif meta["editoria"] not in config.EDITORIAS:
            erros.append(f"{f.name}: editoria '{meta['editoria']}' não existe (use {list(config.EDITORIAS)})")
            continue
        if meta.get("rascunho"):
            continue
        if meta["editoria"] in ("rodadas", "modelos", "economia"):
            # padrão de matéria: notícia, por que importa, na prática, fonte
            falta = []
            if "## Por que importa" not in m.group(2): falta.append("a seção '## Por que importa'")
            if not meta.get("na_pratica"): falta.append("o campo na_pratica")
            if not meta.get("fonte"): falta.append("o campo fonte")
            if falta:
                erros.append(f"{f.name}: falta {', '.join(falta)}")
                continue
        try:
            dt = parse_date(meta["data"])
        except ValueError as e:
            erros.append(f"{f.name}: {e}")
            continue
        dt_mod = None
        if meta.get("atualizado"):
            try:
                dt_mod = parse_date(meta["atualizado"])
            except ValueError as e:
                erros.append(f"{f.name}: atualizado: {e}")
                continue
            if dt_mod <= dt:
                dt_mod = None
        ed = config.EDITORIAS.get(meta["editoria"]) or {"nome": "Branded Content", "cor": "#b9fc01", "descricao": ""}
        slug = meta.get("slug") or slugify(meta["titulo"])
        col = None
        if meta.get("coluna"):
            col = COLUNAS["colunas"].get(meta["coluna"])
            if not col:
                erros.append(f"{f.name}: coluna '{meta['coluna']}' não existe em content/colunas.json")
                continue
            col = {**col, "slug": meta["coluna"], "href": f"/colunas/{meta['coluna']}/"}
        col_autor = COLUNAS["colunistas"].get(col["colunista"]) if col else None
        slug_antigo = None if meta.get("slug") else slugify_antigo(meta["titulo"])
        formato = meta.get("formato")
        if meta.get("selo") and str(meta["selo"]).strip().lower() not in SELOS:
            erros.append(f"{f.name}: selo '{meta['selo']}' não existe (use {list(SELOS)})")
            continue
        d = {
            "file": f.name,
            "slug": slug,
            "href_antigo": f"/{meta['editoria']}/{slug_antigo}/" if slug_antigo and slug_antigo != slug else None,
            "hrefs_antigos": [h.strip().strip('"\'') for h in (re.split(r"[,\s]+", meta["hrefs_antigos"].strip("[] ")) if isinstance(meta.get("hrefs_antigos"), str) else (meta.get("hrefs_antigos") or [])) if h.strip().strip('"\'')],
            "href": f"/{meta['editoria']}/{slug}/",
            "titulo": str(meta["titulo"]).strip(),
            "linha_fina": str(meta.get("linha_fina") or "").strip(),
            "titulo_seo": str(meta.get("titulo_seo") or "").strip(),
            "editoria": meta["editoria"],
            "ed_nome": ed["nome"],
            "cor": ed["cor"],
            "formato": formato,
            "selo": SELOS.get(str(meta.get("selo") or "").strip().lower(), ""),
            "kicker": ("Coluna · " + col["nome"]) if col else (config.FORMATOS.get(formato, ed["nome"]) if meta["editoria"] == "artigos" else ed["nome"]),
            "dt": dt,
            "data_curta": f"{dt.day} {MESES[dt.month - 1]} {dt.year}",
            "data_longa": f"{dt.day} de {MESES_LONGOS[dt.month - 1]} de {dt.year}",
            "hora": dt.strftime("%H:%M"),
            "dt_mod": dt_mod,
            "mod_br": f"{dt_mod.day:02d}/{dt_mod.month:02d}/{dt_mod.year}, {dt_mod.strftime('%Hh%M')}" if dt_mod else "",
            "pub_br": f"{dt.day:02d}/{dt.month:02d}/{dt.year}, {dt.strftime('%Hh%M')}",
            "autor": (col_autor or {}).get("nome") or meta.get("autor") or (config.AUTOR_PATROCINADO if meta.get("patrocinado") else config.AUTOR_PADRAO),
            "autor_avatar": (col_autor or {}).get("foto") or config.AUTOR_AVATARES.get(meta.get("autor") or (config.AUTOR_PATROCINADO if meta.get("patrocinado") else config.AUTOR_PADRAO)),
            "coluna": col, "colunista": col_autor,
            "autor_href": (f"/autor/{col['colunista']}/" if col_autor else
                           "/autor/leonardo-brasil/" if ((col_autor or {}).get("nome") or meta.get("autor") or config.AUTOR_PADRAO) == "Leonardo Brasil" and not meta.get("patrocinado") else ""),
            "imagem": meta.get("imagem"),
            "alt_imagem": str(meta.get("alt_imagem") or "").strip(),
            "titulo_social": str(meta.get("titulo_social") or "").strip(),
            "descricao": str(meta.get("descricao") or "").strip(),
            "imagem_social": str(meta.get("imagem_social") or "").strip(),
            # ilustrações da casa são geradas por IA (confirmado pelo editor em 22/12/2026)
            "imagem_ia": bool(meta.get("imagem_ia")) or (bool(meta.get("imagem")) and (
                str(meta.get("credito_imagem") or "Ilustração StartupDrops").strip() == "Ilustração StartupDrops"
                or "gerada por ia" in str(meta.get("credito_imagem") or "").lower()
                or str(meta.get("credito_imagem") or "").strip() == "Imagem: StartupDrops")),
            "vinculo": str(meta.get("vinculo") or "").strip(),
            "credito_imagem": meta.get("credito_imagem") or ("Ilustração StartupDrops" if meta.get("imagem") else ""),
            "fonte": meta.get("fonte"),
            "link_fonte": meta.get("link_fonte"),
            "resumo": [str(x) for x in (meta.get("resumo") or [])][:4],
            "tags_seo": list(dict.fromkeys([str(e).strip() for e in (meta.get("empresas") or []) if str(e).strip()][:6] + ([str(meta["setor"]).strip()] if meta.get("setor") else []))),
            "valor": None if re.match(r"\s*n[ãa]o\s+(divulgad|informad)", str(meta.get("valor") or ""), re.I) else meta.get("valor"),
            "empresas": meta.get("empresas") or [],
            "na_pratica": str(meta.get("na_pratica") or "").strip(),
            "destaque": bool(meta.get("destaque")),
            "setor": meta.get("setor"),
            "pais": meta.get("pais"),
            "deal_da_semana": bool(meta.get("deal_da_semana")),
            "deal_atual": bool(meta.get("deal_atual")),
            "valuation": meta.get("valuation"),
            "leitura_valuation": str(meta.get("leitura_valuation") or "").strip(),
            "patrocinado": bool(meta.get("patrocinado")),
            "patrocinador": meta.get("patrocinador") or "",
            "aviso": meta.get("aviso") or "",
            "link_cta": meta.get("link_cta") or "",
            "texto_cta": meta.get("texto_cta") or "Saiba mais",
            "site": meta.get("site") or "",
            "logo": meta.get("logo") or "",
            "posicao": str(meta.get("posicao") or "").strip().lower(),
            "corpo": markdown.markdown(_so_link_principal(m.group(2).strip(), meta.get("empresas") or []), extensions=["extra", "sane_lists"]),
        }
        # A linha "Com informações de" aparece uma vez só, no rodapé da matéria.
        _m = re.search(r'<p>\s*Com informações de (.+?)\.?\s*</p>\s*', d["corpo"], re.S)
        d["fonte_html"] = ""
        if _m:
            d["fonte_html"] = _m.group(1).strip().rstrip(".").replace("<a href=", '<a target="_blank" rel="noopener nofollow" data-umami-event="fonte-original" href=')
            d["corpo"] = (d["corpo"][:_m.start()] + d["corpo"][_m.end():]).strip()
        d["simbolo"] = str(meta.get("simbolo") or "").strip() or simbolo_padrao(d)
        drops.append(d)
    slugs = [d["href"] for d in drops]
    for s in {x for x in slugs if slugs.count(x) > 1}:
        erros.append(f"dois drops com o mesmo endereço {s}: mude o título ou use o campo slug")
    return sorted(drops, key=lambda d: d["dt"], reverse=True), erros


def simbolo_padrao(d):
    """Texto do bloco visual quando o drop não tem imagem (ex.: R$180M, YC, M&A)."""
    v = d.get("valor") or ""
    m = re.search(r"(R\$|US\$|€)\s*([\d.,]+)\s*(mil(?:hões|hão)?|bilh(?:ões|ão)|mi|bi)?", v, re.I)
    if m:
        unid = (m.group(3) or "").lower()
        suf = "B" if unid.startswith("bi") else "M" if unid.startswith("mi") and unid != "mil" else "mil" if unid == "mil" else ""
        return f"{m.group(1)}{m.group(2)}{suf}"
    if d["editoria"] == "rodadas":
        return "M&A"
    fonte = re.split(r"\s+e\s+|,|\(|\s+via\s+", d.get("fonte") or "")[0].strip()
    return (fonte[:7] or {"economia": "%", "artigos": "✳", "modelos": "↗"}.get(d["editoria"], "SD"))


_R_MATERIA = re.compile(r'href="(/(?:rodadas|modelos|economia|artigos)/[a-z0-9-]+/)"')
_R_PERFIL = re.compile(r'href="(/investidores/[a-z0-9-]+/)"')


def ld_auto(path, url, html):
    """JSON-LD para páginas que não definem o próprio: só com o que a página já mostra (título, descrição, links)."""
    base = config.SITE["url"].rstrip("/")
    t = re.search(r"<title>(.*?)</title>", html, re.S)
    d = re.search(r'<meta name="description" content="([^"]*)"', html)
    nome = _html.unescape(t.group(1).strip()) if t else config.SITE["name"]
    desc = _html.unescape(d.group(1)) if d else ""
    partes = [p for p in path.split("/") if p]
    tipo = {"sobre": "AboutPage", "expediente": "AboutPage", "contato": "ContactPage"}.get(partes[0] if partes else "", "WebPage")
    itens = []
    if partes and (partes[0] in ("noticias", "rodadas", "modelos", "economia", "artigos", "colunas", "educacao") or "pagina" in partes):
        tipo = "CollectionPage"
        corpo = html.split("<main", 1)[-1].split("</main>", 1)[0]
        itens = [base + h for h in dict.fromkeys(_R_MATERIA.findall(corpo)) if h != path][:30]
    pagina = {"@type": tipo, "@id": url, "url": url, "name": nome, "inLanguage": "pt-BR",
              "isPartOf": {"@type": "WebSite", "@id": base + "/#website", "name": config.SITE["name"], "url": base + "/"},
              "publisher": {"@type": "NewsMediaOrganization", "@id": base + "/#org", "name": config.SITE["name"], "url": base + "/"}}
    if desc:
        pagina["description"] = desc
    if DADOS_ATE_ISO and partes and partes[0] in ("data", "setores", "empresas", "relatorios"):
        pagina["dateModified"] = DADOS_ATE_ISO
    if itens:
        pagina["mainEntity"] = {"@type": "ItemList", "numberOfItems": len(itens),
                                "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": u} for i, u in enumerate(itens)]}
    grafo = [pagina]
    if path == "/relatorios/investidores/":
        corpo = html.split("<main", 1)[-1].split("</main>", 1)[0]
        perfis_l = list(dict.fromkeys(_R_PERFIL.findall(corpo)))[:50]
        if perfis_l:
            pagina["mainEntity"] = {"@type": "ItemList", "name": "Ranking de investidores do StartupDrops", "itemListOrder": "https://schema.org/ItemListOrderDescending",
                                    "numberOfItems": len(perfis_l), "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": base + u} for i, u in enumerate(perfis_l)]}
    if path == "/relatorios/base-de-deals/":
        grafo.append({"@type": "Dataset", "@id": url + "#dataset", "name": "Base de Deals do StartupDrops", "description": desc or nome, "url": url,
                      "inLanguage": "pt-BR", "isAccessibleForFree": True, "creator": {"@id": base + "/#org"},
                      "measurementTechnique": "Operações publicadas em matérias do StartupDrops e em notícias públicas, com fonte por operação",
                      "isBasedOn": base + "/metodologia/", "license": "https://creativecommons.org/licenses/by/4.0/deed.pt-br",
                      "creditText": "Fonte: StartupDrops",
                      "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": base + "/relatorios/base-de-deals.csv"}],
                      **({"temporalCoverage": BASE_DEALS_PERIODO} if BASE_DEALS_PERIODO else {})})
    return '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": grafo}, ensure_ascii=False) + "</script>"


AVISOS_IMG = []  # matérias recentes com foto pequena (a auditoria mostra como informação)
DADOS_ATE_ISO = ""  # data da operação mais recente da base (dateModified das páginas de dados)
BASE_DEALS_PERIODO = ""  # período coberto pela Base de Deals, para o Dataset (preenchido no build)


def write(path, content):
    f = OUT / path.lstrip("/")
    if path.endswith("/"):
        f = f / "index.html"
    f.parent.mkdir(parents=True, exist_ok=True)
    if f.suffix == ".html" and 'http-equiv="refresh"' in content[:1500]:
        # Página de redirecionamento: sem noindex, para não contrariar o canonical e deixar o Google
        # passar o histórico do endereço antigo para o novo (dez/2026). O sitemap já ignora essas páginas.
        content = re.sub(r'<meta name="robots" content="noindex[^"]*">', "", content, count=1)
    if f.suffix == ".html" and "<head>" in content:
        url = config.SITE["url"].rstrip("/") + path
        extra = f'<link rel="canonical" href="{url}"><meta property="og:url" content="{url}">'
        if "application/ld+json" not in content and 'content="noindex' not in content:
            extra += ld_auto(path, url, content)
        content = content.replace("</head>", extra + "</head>", 1)
    f.write_text(content, encoding="utf-8")


def sitemap_auto(base, todos, extras=None, minimo=None):
    """Sitemap montado a partir das páginas geradas: entra toda página indexável e canônica de si mesma.

    Ficam fora: noindex, redirecionamentos, canonical apontando para outra URL, paginação e o 404.
    lastmod: matéria = data de publicação (ou `atualizado`, se houver); outras páginas = data da matéria
    mais recente que elas listam; páginas sem matérias ficam sem lastmod, em vez de ganhar a data do build.
    """
    datas = {d["href"]: (d.get("dt_mod") or d["dt"]).strftime("%Y-%m-%d") for d in todos}
    r_robots = re.compile(r'<meta name="robots" content="([^"]*)"')
    r_canon = re.compile(r'<link rel="canonical" href="([^"]+)"')
    r_href = re.compile(r'href="(/[^"#?]*)"')
    paginas = []
    freq = {}
    for f in sorted(OUT.rglob("index.html")):
        u = "/" + f.parent.relative_to(OUT).as_posix() + "/" if f.parent != OUT else "/"
        u = u.replace("//", "/")
        if "/pagina/" in u:
            continue
        h = f.read_text(encoding="utf-8", errors="ignore")
        rb = r_robots.search(h)
        if (rb and "noindex" in rb.group(1)) or 'http-equiv="refresh"' in h:
            continue
        cn = r_canon.search(h)
        if cn and cn.group(1).replace(base, "") != u:
            continue
        links = {x for x in r_href.findall(h) if x in datas}
        for x in links:
            freq[x] = freq.get(x, 0) + 1
        paginas.append((u, links))
    # Matérias linkadas em boa parte do site (mais lidas, menu, rodapé) não contam como mudança da página
    comuns = {x for x, n in freq.items() if n > len(paginas) * 0.15}
    extras = {"/": max(datas.values(), default=""), **(extras or {})}
    itens = [(u, extras.get(u) or datas.get(u) or max((datas[x] for x in links - comuns), default="")) for u, links in paginas]
    # `minimo`: data própria da página (termo atualizado, última operação da empresa ou do investidor, base de dados)
    minimo = minimo or {}
    itens = [(u, max(lm, minimo.get(u, ""))) for u, lm in itens]
    return ('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            + "".join(f"<url><loc>{base}{u}</loc>" + (f"<lastmod>{lm}</lastmod>" if lm else "") + "</url>" for u, lm in itens)
            + "</urlset>")


def main():
    drops, erros = load_drops()
    for e in erros:
        print("ERRO:", e, file=sys.stderr)
    if erros:
        sys.exit("Corrija os erros acima antes de publicar.")
    todos = drops
    patrocinados = [d for d in drops if d["patrocinado"]]
    drops = [d for d in drops if not d["patrocinado"]]

    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ROOT / "static", OUT / "static")
    shutil.copy(ROOT / "static" / "img" / "favicon.ico", OUT / "favicon.ico")
    if (ROOT / "CNAME").exists():
        shutil.copy(ROOT / "CNAME", OUT / "CNAME")

    # Versões leves das imagens (WebP): 720px para cards e 1400px para capa e matéria.
    from PIL import Image as _Img
    webdir = OUT / "static" / "img" / "web"; webdir.mkdir(parents=True, exist_ok=True)
    for d in todos:
        d["thumb"] = d["img_full"] = d["imagem"]
        src = ROOT / d["imagem"].lstrip("/") if d["imagem"] and d["imagem"].startswith("/static/") else None
        if src and src.exists():
            stem = src.stem
            for largura, campo, qualidade in ((720, "thumb", 80), (1400, "img_full", 90)):
                alvo = webdir / f"{stem}-{largura}.webp"
                im = _Img.open(src).convert("RGB")
                if im.width > largura:
                    im = im.resize((largura, round(im.height * largura / im.width)), _Img.LANCZOS)
                im.save(alvo, "WEBP", quality=qualidade, method=6)
                d[campo] = f"/static/img/web/{alvo.name}"
            # Prévia (Discover, redes): 1200x675 (16:9), recorte central, quando a proporção da foto permite sem perder muito
            im = _Img.open(src)
            _r = im.width / im.height
            if 1.3 <= _r <= 2.05 and abs(_r - 16 / 9) > 0.02:
                alvo = webdir / f"{stem}-og.jpg"
                _e = max(1200 / im.width, 675 / im.height)
                _g = im.convert("RGB").resize((max(1200, round(im.width * _e)), max(675, round(im.height * _e))), _Img.LANCZOS)
                _x, _y = (_g.width - 1200) // 2, (_g.height - 675) // 2
                _g.crop((_x, _y, _x + 1200, _y + 675)).save(alvo, "JPEG", quality=88)
                d["img_1200"] = f"/static/img/web/{alvo.name}"
            elif im.width < 1200:
                alvo = webdir / f"{stem}-1200.jpg"
                im.convert("RGB").resize((1200, round(im.height * 1200 / im.width)), _Img.LANCZOS).save(alvo, "JPEG", quality=88)
                d["img_1200"] = f"/static/img/web/{alvo.name}"
            if im.width < 1200 and (datetime.now(d["dt"].tzinfo) - d["dt"]).days <= 3:
                AVISOS_IMG.append(f"{d['titulo'][:70]}: foto com {im.width} px de largura (o ideal é 1.200 ou mais)")
    (ROOT / "_avisos_imagem.json").write_text(json.dumps(AVISOS_IMG, ensure_ascii=False), encoding="utf-8")
    for d in todos:
        d["og"] = d.get("imagem_social") or d.get("img_1200") or d["imagem"] or f"/static/og/{d['slug']}.png"
        if not d["imagem"]:
            og.drop_image(d, OUT / "static" / "og" / f"{d['slug']}.png")
    og.home_image(config.SITE["tagline"], OUT / "static" / "og" / "home.png")

    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=select_autoescape(["html"]))
    import hashlib as _h
    env.globals["css_v"] = _h.md5((ROOT / "static" / "style.css").read_bytes()).hexdigest()[:8]
    env.globals["pf_css_v"] = _h.md5((ROOT / "static" / "perfis.css").read_bytes()).hexdigest()[:8]
    now = datetime.now(BRT)
    por_ed = {k: [d for d in drops if d["editoria"] == k] for k in config.EDITORIAS}
    # Sidebar "Colunistas": artigo mais recente de cada autor com foto (a Redação fica de fora)
    _ult = {}
    for _x in por_ed["artigos"]:
        if _x.get("autor_avatar"):
            _ult.setdefault(_x["autor"], _x)
    env.globals["colunistas_ultimos"] = list(_ult.values())[:4]
    common = dict(
        site=config.SITE, editorias=config.EDITORIAS, year=now.year,
        hoje=f"{now.day} de {MESES_LONGOS[now.month - 1]} de {now.year}",
        ticker=[d for d in drops if d["editoria"] in ("rodadas", "modelos", "economia")][:14],  # só notícias: sem artigos, colunas, guias e patrocinados
        destaques=drops[:3],
        deals=[d for d in por_ed["rodadas"] if d["valor"]][:5] or por_ed["rodadas"][:5],
        artigos_side=por_ed["artigos"][:3],
        patrocinadores=config.PATROCINADORES,
        analytics=config.ANALYTICS,
    )
    deals_semana = [d for d in drops if d["deal_da_semana"]]
    render = lambda tpl, **kw: env.get_template(tpl).render(**{**common, **kw})
    import perfis
    INV, inv_mapa, inv_data = perfis.indice(slugify)
    env.globals["inv_href"] = inv_mapa
    # resumo do mês para a chamada do StartupDrops Data na página inicial
    _m = max(r["data"] for r in perfis.RODADAS)[:7]
    _rm = [r for r in perfis.RODADAS if r["data"][:7] == _m and r["nat"] in metodologia.CAPTACAO]
    env.globals["data_resumo"] = dict(captado=perfis._fmt_usd(sum(r["cap"] for r in _rm)), rodadas=len(_rm), br=sum(1 for r in _rm if (r.get("pais") or "") == "Brasil"),
                                      mes=MESES_LONGOS[int(_m[5:7]) - 1])
    import schema_ld
    env.globals["ld_investidor"] = lambda p, titulo: schema_ld.investidor(config.SITE["url"], p, titulo)
    env.globals["ld_empresa"] = lambda e, titulo: schema_ld.empresa(config.SITE["url"], e, titulo)
    env.globals["ld_setor"] = lambda s, titulo: schema_ld.setor(config.SITE["url"], s, titulo)
    # Mais lidas: content/mais-lidas.json (gerado pelo scripts/mais_lidas.py no deploy, a partir do Umami)
    _ml, _f = [], ROOT / "content" / "mais-lidas.json"
    if _f.exists():
        _por_href = {}
        for d in drops:
            _por_href[d["href"]] = d
            for ha in [d.get("href_antigo"), *d.get("hrefs_antigos", [])]:
                if ha:
                    _por_href.setdefault(ha, d)
        for p in json.loads(_f.read_text(encoding="utf-8")).get("paginas", []):
            d = _por_href.get(str(p.get("path") or "").split("?")[0])
            if d and not d.get("patrocinado") and d not in _ml:
                _ml.append(d)
            if len(_ml) == 5:
                break
    env.globals["mais_lidas"] = _ml if len(_ml) >= 3 else []
    import entidades
    EMP, SETORES, emp_href, setor_href = entidades.indice(perfis.RODADAS, slugify)
    global DADOS_ATE_ISO
    DADOS_ATE_ISO = max(r["data"] for r in perfis.RODADAS)[:10]
    env.globals["dados_ate"] = f"{DADOS_ATE_ISO[8:10]}/{DADOS_ATE_ISO[5:7]}/{DADOS_ATE_ISO[:4]}"
    env.globals["emp_href"] = emp_href
    env.globals["setor_href"] = setor_href
    env.globals.setdefault("rl_css_v", _h.md5((ROOT / "static" / "relatorios.css").read_bytes()).hexdigest()[:8])

    # Home
    edu_all = json.loads((ROOT / "content" / "educacao.json").read_text(encoding="utf-8")) if (ROOT / "content" / "educacao.json").exists() else {"modulos": [], "drops": []}
    mods = {m["id"]: m["nome"] for m in edu_all["modulos"]}
    dia = datetime.now(BRT).timetuple().tm_yday
    edu_teaser = []
    for i in range(3):  # 3 drops que mudam todo dia
        if edu_all["drops"]:
            x = dict(edu_all["drops"][(dia * 3 + i * 7) % len(edu_all["drops"])]); x["modulo_nome"] = mods.get(x["modulo"], ""); edu_teaser.append(x)
    # Posições na home: o campo "posicao" (manchete, lateral-1, lateral-2, card-1 ... card-9) fixa o lugar
    # de qualquer conteúdo, inclusive patrocinado. O resto entra por data, do mais novo para o mais antigo.
    todos_home = drops + patrocinados
    fixo = {d["posicao"]: d for d in sorted(todos_home, key=lambda d: d["dt"]) if d["posicao"]}
    deal = next((d for d in deals_semana if d["deal_atual"]), deals_semana[0] if deals_semana else None)
    # Regra da capa (muda todo dia):
    #   destaque = notícia do dia mais recente marcada com "destaque: true"; sem marcação, a notícia
    #   mais nova desse dia que tenha imagem. Card branco (lateral-1) = a notícia seguinte do mesmo dia.
    #   Card verde (lateral-2) = "Leitura da semana", fixada com "posicao: lateral-2" (troca semanal).
    #   Deal da semana = "deal_atual: true" (troca semanal). Patrocinado com "posicao" sempre vence.
    noticias = [d for d in drops if d["editoria"] != "artigos"]
    ultimo_dia = noticias[0]["dt"].date() if noticias else None
    do_dia = [d for d in noticias if d["dt"].date() == ultimo_dia and d is not deal]
    if fixo.get("manchete"):
        destaque = fixo["manchete"]
    else:
        destaque = next((d for d in do_dia if d["destaque"]), None) or \
                   next((d for d in do_dia if d.get("imagem")), None) or (do_dia[0] if do_dia else None)
    usados = {id(destaque), id(deal)} | {id(d) for d in fixo.values()}
    livres = [d for d in drops if id(d) not in usados]
    def preencher(prefixo, n, pool):
        out = []
        for i in range(1, n + 1):
            d = fixo.get(f"{prefixo}-{i}")
            if not d and pool:
                d = pool.pop(0)
            if d:
                out.append(d)
        return out
    pool_lat1 = [d for d in livres if d["editoria"] != "artigos"]
    lat1 = preencher("lateral", 1, pool_lat1)
    lat2 = fixo.get("lateral-2") or next((d for d in livres if d["editoria"] == "artigos" and d not in lat1), None)
    laterais = lat1 + ([lat2] if lat2 else [])
    usados |= {id(d) for d in laterais}
    livres = [d for d in drops if id(d) not in usados]
    cards = preencher("card", 9, livres)
    radar = [d for d in por_ed["rodadas"] if d is not deal][:6]
    write("/", render("index.html", active="home", title=None, destaque=destaque, laterais=laterais,
                      deal=deal, cards=cards, radar=radar, patrocinados=patrocinados, arq_pages=(len(drops) + 11) // 12,
                      edu_teaser=edu_teaser))

    # Todas as notícias (arquivo paginado, linkado da home)
    per_arq = 12
    arq = [drops[i:i + per_arq] for i in range(0, max(len(drops), 1), per_arq)]
    for n, chunk in enumerate(arq, 1):
        write("/noticias/" if n == 1 else f"/noticias/pagina/{n}/", render(
            "editoria.html", active=None, title="Todas as notícias" + (f" · Página {n}" if n > 1 else ""),
            ed={"nome": "Todas as notícias", "descricao": "Tudo o que já saiu no StartupDrops, do mais novo para o mais antigo."},
            ed_slug="noticias", itens=chunk, page=n, pages=len(arq), base="/noticias/"))

    # Editorias (com paginação)
    per = config.SITE["per_page"]
    for k, ed in config.EDITORIAS.items():
        itens = por_ed[k]
        paginas = [itens[i:i + per] for i in range(0, max(len(itens), 1), per)] or [[]]
        for n, chunk in enumerate(paginas, 1):
            write(f"/{k}/" if n == 1 else f"/{k}/pagina/{n}/", render(
                "editoria.html", active=k, title=ed["nome"] + (f" · Página {n}" if n > 1 else ""), ed=ed, ed_slug=k, itens=chunk,
                page=n, pages=len(paginas), base=f"/{k}/"))

    import dicionario
    DIC = dicionario.carregar()
    _pads = dicionario.padroes(DIC)
    # Drops
    _dic_uso = Counter()  # quantas matérias já linkam cada termo (equilibra os links entre os verbetes)
    _dic_mat = {}
    for d in sorted(drops, key=lambda x: x["dt"], reverse=True):
        if not d.get("patrocinado"):
            d["corpo"] = dicionario.linkar(d["corpo"], _pads, evitar={h for h, n in _dic_uso.items() if n >= dicionario.TETO_TERMO})
            for h in getattr(dicionario.linkar, "ultimos", ()):
                _dic_uso[h] += 1
                _dic_mat.setdefault(h, []).append(d)
    for t in DIC.values():
        t["materias"] = _dic_mat.get(t["href"], [])[:5]
    env.globals["dic_total"] = len(DIC)
    # nos hubs, os termos que as matérias menos linkam (o Google chega a eles por aqui)
    _dic_ord = sorted(DIC.values(), key=lambda t: (_dic_uso[t["href"]], t["termo"]))
    env.globals["dic_destaque"] = _dic_ord[:max(24, sum(1 for t in _dic_ord if not _dic_uso[t["href"]]))]
    # Guias: sumário navegável, perguntas frequentes, fontes, ferramentas e guias relacionados (content/guias.json)
    _gx = json.loads((ROOT / "content" / "guias.json").read_text(encoding="utf-8"))
    _g_todos = {d["href"].strip("/").split("/")[-1]: d for d in drops if d.get("formato") == "guia"}
    for _sl, d in _g_todos.items():
        x = _gx.get(_sl) or {}
        toc, vistos = [], set()
        def _h2(m):
            txt = re.sub(r"<[^>]+>", "", m.group(2)).strip()
            i = slugify(txt, 50) or "secao"
            while i in vistos:
                i += "-2"
            vistos.add(i); toc.append({"id": i, "t": _html.unescape(txt)})
            return f'<h2 id="{i}"{m.group(1)}>{m.group(2)}</h2>'
        d["corpo"] = re.sub(r"<h2(?![^>]*\bid=)([^>]*)>(.*?)</h2>", _h2, d["corpo"], flags=re.S)
        d["faq"] = [{"p": q, "r": r} for q, r in x.get("faq", [])]
        d["faq_ld"] = [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": r}} for q, r in x.get("faq", [])]
        if d["faq"]:
            toc.append({"id": "perguntas-frequentes", "t": "Perguntas frequentes"})
        fontes = {}
        for href, txt in re.findall(r'<a[^>]+href="(https?://[^"]+)"[^>]*>(.*?)</a>', d["corpo"], re.S):
            if "startupdrops.com.br" not in href:
                fontes.setdefault(href, _html.unescape(re.sub(r"<[^>]+>", "", txt)).strip())
        d["fontes_lista"] = [{"href": h, "t": t, "dom": re.sub(r"^www\.", "", h.split("/")[2])} for h, t in fontes.items() if t]
        if d["fontes_lista"]:
            toc.append({"id": "fontes", "t": "Fontes"})
        d["toc"] = toc
        d["ferramentas_rel"] = [{"nome": n, "href": h} for n, h in x.get("ferramentas", [])]
        d["guias_rel"] = [_g_todos[g] for g in (x.get("guias") or [k for k in _g_todos if k != _sl]) if g in _g_todos and g != _sl]
    for d in drops:
        rel = [x for x in por_ed[d["editoria"]] if x is not d][:4]
        # Leia também: matérias que citam as mesmas empresas (links internos para o Google e para o leitor)
        emp = {str(e).strip().lower() for e in (d.get("empresas") or [])}
        cand = []
        for x in drops:
            if x is d or not emp:
                continue
            comum = emp & {str(e).strip().lower() for e in (x.get("empresas") or [])}
            if comum:
                cand.append((len(comum), x["dt"], x))
        cand.sort(key=lambda t: (t[0], t[1]), reverse=True)
        lt = [x for _, _, x in cand[:3]]
        if len(lt) < 3 and d.get("setor"):
            st = str(d["setor"]).strip().lower()
            mesmos = [x for x in drops if x is not d and x not in lt and str(x.get("setor") or "").strip().lower() == st]
            mesmos.sort(key=lambda x: abs((x["dt"] - d["dt"]).total_seconds()))
            lt += mesmos[:3 - len(lt)]
        if len(lt) < 3:
            # matérias da mesma editoria publicadas perto desta (espalha links também para as mais antigas)
            viz = [x for x in por_ed[d["editoria"]] if x is not d and x not in lt and x not in rel]
            viz.sort(key=lambda x: abs((x["dt"] - d["dt"]).total_seconds()))
            lt += viz[:3 - len(lt)]
        d["leia_tambem"] = lt
        artigos_side = [x for x in por_ed["artigos"] if x is not d][:3]
        d["eh_deal"] = d["href"] in DEAL_LINKS
        write(d["href"], render("drop.html", active=d["editoria"], title=d["titulo"], seo_title=titulo_seo(d), d=d, rel=rel, artigos_side=artigos_side))

    for d in patrocinados:
        artigos_side = [x for x in por_ed["artigos"] if x is not d][:3]
        write(d["href"], render("drop.html", active=None, title=d["titulo"], seo_title=titulo_seo(d), d=d, rel=[], artigos_side=artigos_side))
    edu = json.loads((ROOT / "content" / "educacao.json").read_text(encoding="utf-8")) if (ROOT / "content" / "educacao.json").exists() else {"modulos": [], "drops": []}
    write("/educacao/", render("educacao.html", active="educacao", title="Educação", edu=edu))
    write("/deal-da-semana/", render("deals.html", active="rodadas", title="Deal da Semana", itens=deals_semana))
    # Relatórios (Radar de Deals)
    rl_dir = ROOT / "content" / "relatorios" / "radar-de-deals"
    edicoes = []
    for f in sorted(rl_dir.glob("*.json"), reverse=True):
        if f.name == "previa.json":
            continue
        e = json.loads(f.read_text(encoding="utf-8"))
        e["href"] = f"/relatorios/radar-de-deals/{e['slug']}/"
        edicoes.append(e)
    edicoes.sort(key=lambda e: e["publicado"], reverse=True)
    if edicoes:
        env.globals["rl_css_v"] = _h.md5((ROOT / "static" / "relatorios.css").read_bytes()).hexdigest()[:8]
        write("/relatorios/", render("relatorios.html", active="relatorios", title="Relatórios", edicoes=edicoes))
        # Base de deals: derivada da base única de operações (rodadas-investidores.json), últimos 30 dias, só matérias do portal.
        _ops = metodologia.unicas(json.loads((ROOT / "content" / "relatorios" / "rodadas-investidores.json").read_text(encoding="utf-8")))
        _corte = (date.fromisoformat(max(r["data"] for r in _ops)) - timedelta(days=30)).isoformat()
        _deals = [dict(data=r["data"], empresa=r["empresa"], tipo=(r.get("estagio") or "").strip() if r["tipo"] == "Rodada" and (r.get("estagio") or "").strip() else r["tipo"],
                       regiao=metodologia.regiao(r.get("pais")), setor=entidades.grupo(r["setor"]) or r["setor"], valor=r["valor"], link=r["link"],
                       logo=(EMP.get(r["empresa"].strip()) or {}).get("logo", ""), ini=(EMP.get(r["empresa"].strip()) or {}).get("ini") or "".join(w[0] for w in re.findall(r"[A-Za-zÀ-ú0-9]+", r["empresa"])[:2]).upper())
                  for r in _ops if not r.get("ext") and r["data"] >= _corte]
        # compatibilidade: linhas ainda lançadas no arquivo antigo entram na página (a auditoria pede a migração)
        _antigo = ROOT / "content" / "relatorios" / "base-de-deals.json"
        if _antigo.exists():
            _links = {r["link"] for r in _ops}
            _deals += [d for d in json.loads(_antigo.read_text(encoding="utf-8")).get("deals", []) if d.get("link") not in _links and d.get("data", "") >= _corte]
        _deals.sort(key=lambda d: d["data"], reverse=True)
        base_deals = {"deals": metodologia.unicas(_deals)}
        _csv = ["data;empresa;tipo;regiao;setor;valor;link"] + [";".join('"' + str(v).replace('"', '""') + '"' for v in (
            d["data"], d["empresa"], d["tipo"], d["regiao"], d["setor"], d["valor"], d["link"] if d["link"].startswith("http") else config.SITE["url"] + d["link"])) for d in base_deals["deals"]]
        write("/relatorios/base-de-deals.csv", "\ufeff" + "\n".join(_csv) + "\n")
        global BASE_DEALS_PERIODO
        BASE_DEALS_PERIODO = (base_deals["deals"][-1]["data"][:10] + "/" + base_deals["deals"][0]["data"][:10]) if base_deals["deals"] else ""
        write("/relatorios/base-de-deals/", render("base_deals.html", active="relatorios", title="Base de Deals", base=base_deals))
        ir = lambda dest: f'<!doctype html><meta charset="utf-8"><meta name="robots" content="noindex"><link rel="canonical" href="{dest}"><meta http-equiv="refresh" content="0;url={dest}"><a href="{dest}">Relatórios</a>'
        write("/relatorios/radar-de-deals/", ir("/relatorios/"))
        for e in edicoes:
            write(e["href"], ir(f"/relatorios/?abrir={e['slug']}"))
    for _n, _p in INV.items():  # quem investe e também captou: liga o perfil de investidor à página da empresa
        if _n in EMP and EMP[_n].get("rodadas") and any(r.get("nat") != "fundo" for r in EMP[_n]["rodadas"]):
            _p["perfil_emp"] = EMP[_n]["href"]
    inv_urls = perfis.gerar(INV, inv_data, drops, render, write)
    env.globals["mapa_de"] = {}  # mapas de mercado retirados (dez/2026)
    env.globals["setores_nav"] = sorted(SETORES.values(), key=lambda x: x["nome"])
    inv_urls += entidades.gerar(EMP, SETORES, INV, drops, render, write)
    _mult = json.loads((ROOT / "content" / "multiplos-startuphero.json").read_text(encoding="utf-8"))
    write("/data/calculadora-de-valuation/", render("calc_valuation.html", active="ferramentas", title="Calculadora de valuation por múltiplo de receita", mult=_mult))
    inv_urls.append("/data/calculadora-de-valuation/")
    write("/data/diluicao-e-cap-table/", render("calc_diluicao.html", active="ferramentas", title="Calculadora de diluição e cap table"))
    write("/data/runway-e-burn/", render("calc_runway.html", active="ferramentas", title="Calculadora de runway e burn rate"))
    inv_urls += ["/data/diluicao-e-cap-table/", "/data/runway-e-burn/"]
    _ordem_g = ["captacao-de-investimento-guia", "venture-capital-guia", "valuation-de-startups-guia", "term-sheet-guia",
                "diluicao-e-cap-table-guia", "cac-ltv-e-unit-economics-guia", "runway-e-burn-rate-guia", "m-and-a-para-fundadores-guia"]
    _pos_g = lambda d: next((i for i, sl in enumerate(_ordem_g) if d["href"].rstrip("/").endswith("/" + sl)), len(_ordem_g))
    guias = sorted([d for d in drops if d.get("formato") == "guia"], key=_pos_g)
    write("/guias/", render("guias.html", active="ferramentas", title="Guias gratuitos para fundadores de startups", guias=guias))
    inv_urls.append("/guias/")
    import investidor_ideal
    inv_urls += investidor_ideal.gerar(perfis.RODADAS, INV, render, write)
    write("/data/ferramentas/", render("ferramentas.html", active="ferramentas", title="Ferramentas e calculadoras para fundadores", guias=guias))
    inv_urls.append("/data/ferramentas/")
    import data_hub
    inv_urls += data_hub.gerar(perfis.RODADAS, INV, inv_mapa, emp_href, EMP, len(SETORES), render, write)
    import data_paginas
    entidades.SETORES_HREF = {v["nome"]: v["href"] for v in SETORES.values()} if isinstance(SETORES, dict) else {v["nome"]: v["href"] for v in SETORES}
    inv_urls += data_paginas.gerar(perfis.RODADAS, INV, inv_mapa, emp_href, EMP, render, write)
    # Mapas de mercado retirados (dez/2026): os endereços antigos levam à página Empresas, filtrada pelo setor
    import mapas
    from urllib.parse import quote as _q
    _ir = lambda d: f'<!doctype html><meta charset="utf-8"><meta name="robots" content="noindex"><link rel="canonical" href="/empresas/"><meta http-equiv="refresh" content="0;url={d}"><script>location.replace("{d}")</script><a href="{d}">Empresas</a>'
    write("/data/mapas/", _ir("/empresas/"))
    for _m in mapas.MAPAS:
        _d = "/empresas/?setor=" + _q(_m["grupo"])
        for _suf in ("", "arte/", "arte/redes/"):
            write(f"/data/mapas/{_m['slug']}/" + _suf, _ir(_d))
    # Fundos de gestoras deixaram de ter página de empresa: o endereço antigo leva ao perfil da gestora
    for _nome, _r in entidades.INDICE_FUNDOS.items():
        _g = next((n for n in (perfis.NOMES(_r.get("gestora") or "") or []) if n in INV), None)
        _dest = INV[_g]["href"] if _g else "/relatorios/base-de-deals/"
        _slug = slugify(_nome)
        if _slug and not (OUT / "empresas" / _slug / "index.html").exists():
            write(f"/empresas/{_slug}/", f'<!doctype html><meta charset="utf-8"><meta name="robots" content="noindex"><link rel="canonical" href="{_dest}">'
                  f'<meta http-equiv="refresh" content="0;url={_dest}"><script>location.replace("{_dest}")</script><a href="{_dest}">{_nome}</a>')
    # Registros unificados: o endereço antigo leva ao perfil que ficou
    for _de, _para in (("/patrocinado/", "/"), ("/empresas/inner-ai-squad/", "/empresas/inner-ai/"), ("/empresas/flymedia/", "/empresas/fly-media/"), ("/empresas/omni/", "/empresas/omni-saude/"), ("/empresas/mova/", "/empresas/mova-protocol/"), ("/empresas/sinatra/", "/empresas/sinatra-ai/"), ("/empresas/sinatra-ia/", "/empresas/sinatra-ai/"), ("/data/rankings/", "/data/#rankings"), ("/data/venture-capital/", "/data/"), ("/empresas/manifest/", "/rodadas/manifest-compra-escritorio-advocacia-e-testa-o-roll-up-ia/")):
        if not (OUT / _de.strip("/") / "index.html").exists():
            write(_de, f'<!doctype html><meta charset="utf-8"><meta name="robots" content="noindex"><link rel="canonical" href="{_para}">'
                  f'<meta http-equiv="refresh" content="0;url={_para}"><script>location.replace("{_para}")</script><a href="{_para}">Continuar</a>')
    inv_urls += dicionario.gerar(DIC, config.SITE["url"], render, write)
    write("/busca/", render("busca.html", active=None, title="Busca"))
    write("/busca.json", json.dumps([{"t": d["titulo"], "f": d["linha_fina"], "k": d["kicker"], "u": d["href"],
                                      "d": d["data_curta"]} for d in drops], ensure_ascii=False))
    write("/privacidade/", render("privacidade.html", active=None, title="Política de privacidade"))
    write("/sobre/", render("sobre.html", active="sobre", title="Sobre"))
    write("/expediente/", render("expediente.html", active="sobre", title="Expediente"))
    write("/divulgue-sua-startup/", render("divulgue.html", active="sobre", title="Divulgue sua startup"))
    write("/autor/leonardo-brasil/", render("autor.html", active="sobre", title="Leonardo Brasil, editor", lista=[x for x in drops if x["autor"] == "Leonardo Brasil"]))
    # Páginas de autor dos colunistas (dados de content/colunas.json), só para quem já publicou
    for aslug, a in COLUNAS["colunistas"].items():
        textos_a = [d for d in drops if d.get("autor_href") == f"/autor/{aslug}/"]
        if textos_a:
            cols_a = [{**c, "href": f"/colunas/{cs}/"} for cs, c in COLUNAS["colunas"].items() if c.get("colunista") == aslug]
            write(f"/autor/{aslug}/", render("autor_colunista.html", active="sobre", title=f"{a['nome']}, colunista", a={**a, "slug": aslug},
                                              colunas=cols_a, lista=textos_a))
    # Colunas: a página só existe quando a coluna já tem texto publicado
    for cslug, c in COLUNAS["colunas"].items():
        textos = [d for d in drops if d.get("coluna") and d["coluna"]["slug"] == cslug]
        if textos:
            write(f"/colunas/{cslug}/", render("coluna.html", active="artigos", title=c["nome"], coluna={**c, "slug": cslug},
                                                colunista=COLUNAS["colunistas"].get(c["colunista"]), textos=textos))
    write("/anuncie/", render("anuncie.html", active="anuncie", title="Anuncie"))
    write("/contato/", render("contato.html", active=None, title="Fale conosco"))
    write("/termos/", render("termos.html", active=None, title="Termos de uso"))
    write("/metodologia/", render("metodologia.html", active="sobre", title="Metodologia"))
    # Agenda de oportunidades e Painel macro
    from datetime import date as _date
    _br = lambda iso: f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}"
    _ag = ROOT / "content" / "paginas" / "agenda.json"
    if _ag.exists():
        ag = json.loads(_ag.read_text(encoding="utf-8"))
        hoje_d = _date.today()
        itens = []
        for x in ag["itens"]:
            if x["prazo"]:
                dias = (_date.fromisoformat(x["prazo"]) - hoje_d).days
                if dias < 0:
                    continue
                x["dias"], x["prazo_br"] = dias, _br(x["prazo"])
            else:
                x["dias"], x["prazo_br"] = None, ""
            itens.append(x)
        itens.sort(key=lambda x: (x["dias"] is None, x["dias"] or 0))
        ag["itens"] = itens
        ag["tipos"] = list(dict.fromkeys(x["tipo"] for x in itens))
        ag["eventos"] = [e for e in ag["eventos"] if _date.fromisoformat(e["ini"]) >= hoje_d]
        ag["atualizado_br"] = _br(ag["atualizado"])
        write("/editais/", render("agenda.html", active="editais", title="Editais e eventos para startups", ag=ag))
    _mc = ROOT / "content" / "paginas" / "macro.json"
    if _mc.exists():
        mc = json.loads(_mc.read_text(encoding="utf-8"))
        mc["atualizado_br"] = _br(mc["atualizado"])
        write("/painel-macro/", render("macro.html", active="macro", title="Painel macro", mc=mc))
    write("/cookies/", render("cookies.html", active=None, title="Política de cookies"))
    write("/404.html", render("404.html", active=None, title="Página não encontrada"))

    # Endereços antigos (antes de dez/2026) redirecionam para os novos
    novos = {d["href"] for d in todos}
    for d in todos:
        for ha in [d.get("href_antigo"), *d.get("hrefs_antigos", [])]:
            if not ha or ha in novos:
                continue
            dest = config.SITE["url"].rstrip("/") + d["href"]
            write(ha, f'<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>{escape(d["titulo"])}</title>'
                  f'<link rel="canonical" href="{dest}"><meta name="robots" content="noindex,follow">'
                  f'<meta http-equiv="refresh" content="0;url={d["href"]}"><script>location.replace("{d["href"]}"+location.search+location.hash)</script>'
                  f'<a href="{d["href"]}">{escape(d["titulo"])}</a></html>')

    # RSS (alimenta a newsletter) e sitemap
    base = config.SITE["url"].rstrip("/")
    items = "".join(
        f"<item><title>{escape(d['titulo'])}</title><link>{base}{d['href']}</link><guid>{base}{d['href']}</guid>"
        f"<category>{escape(d['ed_nome'])}</category><pubDate>{d['dt'].strftime('%a, %d %b %Y %H:%M:%S %z')}</pubDate>"
        f"<description>{escape(d['linha_fina'])}</description></item>" for d in drops[:40])
    for _k, _ed in config.EDITORIAS.items():
        _its = "".join(
            f"<item><title>{escape(d['titulo'])}</title><link>{base}{d['href']}</link><guid>{base}{d['href']}</guid>"
            f"<category>{escape(d['ed_nome'])}</category><pubDate>{d['dt'].strftime('%a, %d %b %Y %H:%M:%S %z')}</pubDate>"
            f"<description>{escape(d['linha_fina'])}</description></item>" for d in [x for x in drops if x["editoria"] == _k][:40])
        if _its:
            write(f"/{_k}/feed.xml", f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel><title>{config.SITE["name"]}: {escape(_ed["nome"])}</title>'
                  f'<link>{base}/{_k}/</link><atom:link href="{base}/{_k}/feed.xml" rel="self" type="application/rss+xml"/><description>{escape(_ed.get("descricao") or "")}</description><language>pt-br</language>{_its}</channel></rss>')
    write("/feed.xml", f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>{config.SITE["name"]}</title>'
          f"<link>{base}/</link><description>{escape(config.SITE['tagline'])}</description><language>pt-br</language>{items}</channel></rss>")
    _extras = {}
    for _arq, _u in (("agenda.json", "/editais/"), ("macro.json", "/painel-macro/")):
        _p = ROOT / "content" / "paginas" / _arq
        if _p.exists():
            _extras[_u] = str(json.loads(_p.read_text(encoding="utf-8")).get("atualizado") or "")[:10]
    _min = {}
    for _t in DIC.values():  # termo do dicionário: data da última revisão do texto
        _d = str(_t.get("atualizado") or "")
        if re.fullmatch(r"\d{2}/\d{2}/\d{4}", _d):
            _min[_t["href"]] = f"{_d[6:]}-{_d[3:5]}-{_d[:2]}"
    for _grupo in (EMP, INV):  # empresa e investidor: data da operação mais recente
        for _e in _grupo.values():
            _ds = [str(r.get("data") or "")[:10] for r in (_e.get("rodadas") or [])]
            _ds = [x for x in _ds if re.fullmatch(r"\d{4}-\d{2}-\d{2}", x)]
            if _e.get("href") and _ds:
                _min[_e["href"]] = max(_ds)
    if DADOS_ATE_ISO:  # páginas de dados: data da operação mais recente da base
        for _f in OUT.rglob("index.html"):
            _u = "/" + _f.parent.relative_to(OUT).as_posix() + "/"
            if _u.split("/")[1] in ("data", "setores", "relatorios") or _u == "/empresas/":
                _min.setdefault(_u, DADOS_ATE_ISO[:10])
    write("/sitemap.xml", sitemap_auto(base, todos, _extras, _min))
    # Sitemap de notícias (Google News): só matérias dos últimos 2 dias
    limite = now - timedelta(days=2)
    recentes = [d for d in drops if d["dt"] >= limite]
    write("/news-sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
          'xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">' + "".join(
              f"<url><loc>{base}{d['href']}</loc><news:news><news:publication><news:name>{escape(config.SITE['name'])}</news:name>"
              f"<news:language>pt</news:language></news:publication><news:publication_date>{d['dt'].isoformat()}</news:publication_date>"
              f"<news:title>{escape(d['titulo'])}</news:title></news:news></url>" for d in recentes) + "</urlset>")
    write("/114dc94b118f21210be58e25e4868ec0.txt", "114dc94b118f21210be58e25e4868ec0")  # chave do IndexNow (Bing, Yandex e outros)
    # llms.txt: resumo do site para ferramentas de IA (ChatGPT, Copilot, Perplexity)
    llms = [f"# {config.SITE['name']}", "", f"> {config.SITE['tagline']}", "",
            "Portal brasileiro de notícias e análises para fundadores e executivos: rodadas de investimento, fusões e aquisições, "
            "economia e tendências de negócios, sempre com o que muda para quem empreende. Conteúdo em português, gratuito.", "",
            "## Seções", ""]
    llms += [f"- [{v['nome']}]({base}/{k}/): {v['descricao']}" for k, v in config.EDITORIAS.items()]
    llms += [f"- [Deal da semana]({base}/deal-da-semana/): a operação da semana explicada em detalhe.",
             f"- [Base de deals]({base}/relatorios/base-de-deals/): rodadas e aquisições registradas pelo StartupDrops.",
             f"- [Ranking de investidores]({base}/relatorios/investidores/): fundos e investidores mais ativos, com portfólio e coinvestidores.",
             f"- [Setores]({base}/setores/) e [Empresas]({base}/empresas/): páginas por setor e por empresa.",
             f"- [Dicionário de startup]({base}/dicionario/): termos de captação, finanças, vendas e gestão explicados.",
             f"- [StartupDrops Data]({base}/data/): volume captado, rodadas, aquisições e investidores ativos por mês.",
             f"- [Ferramentas]({base}/data/ferramentas/): calculadoras de valuation, de diluição e cap table e de runway e burn.",
             f"- [Guias]({base}/guias/): guias gratuitos de captação, venture capital, valuation, term sheet, diluição, CAC e LTV, runway e M&A.",
             f"- [Educação]({base}/educacao/): dicas curtas de gestão, vendas e finanças para empreendedores.",
             f"- [Relatórios]({base}/relatorios/): Radar de Deals mensal e levantamentos próprios.",
             f"- [Editais]({base}/editais/): editais e programas abertos para startups.",
             f"- [Painel macro]({base}/painel-macro/): juros, inflação, câmbio e indicadores que afetam empresas.", "",
             "## Como usar os dados", "",
             f"- Os valores seguem a [metodologia]({base}/metodologia/#valores): total captado = equity + dívida; aquisições, IPOs e fundos de gestoras ficam à parte; valores estimados são marcados.",
             "- Ao citar, use: Fonte: StartupDrops, com o link da página.", "",
             "## Matérias recentes", ""]
    llms += [f"- [{d['titulo']}]({base}{d['href']}): {d['linha_fina']}" for d in drops[:40]]
    llms += ["", "## Sobre", "", f"- [Sobre]({base}/sobre/)", f"- [Expediente]({base}/expediente/)", f"- [Leonardo Brasil, editor]({base}/autor/leonardo-brasil/)", f"- [Metodologia]({base}/metodologia/)", f"- [Contato]({base}/contato/)",
             f"- [Feed RSS]({base}/feed.xml)", ""]
    write("/llms.txt", "\n".join(llms))
    write("/robots.txt", f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\nSitemap: {base}/news-sitemap.xml\n")
    print(f"Site gerado com {len(drops)} drops.")


if __name__ == "__main__":
    main()
