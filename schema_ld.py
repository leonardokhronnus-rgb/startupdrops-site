"""Dados estruturados (Schema.org) das páginas de dados: investidores, empresas e setores.

Só usa campos que já estão no site com fonte: o cadastro do investidor (content/investidores.json),
as fichas de empresa (content/empresas-perfis.json) e as operações da base de rodadas.
"""
import re

PAISES = {
    "brasil": "BR", "eua": "US", "estados unidos": "US", "reino unido": "GB", "frança": "FR", "franca": "FR",
    "alemanha": "DE", "israel": "IL", "china": "CN", "japão": "JP", "japao": "JP", "índia": "IN", "india": "IN",
    "méxico": "MX", "mexico": "MX", "argentina": "AR", "chile": "CL", "colômbia": "CO", "colombia": "CO",
    "canadá": "CA", "canada": "CA", "espanha": "ES", "portugal": "PT", "itália": "IT", "italia": "IT",
    "holanda": "NL", "países baixos": "NL", "suíça": "CH", "suica": "CH", "suécia": "SE", "suecia": "SE",
    "singapura": "SG", "coreia do sul": "KR", "emirados árabes unidos": "AE", "arábia saudita": "SA",
    "catar": "QA", "irlanda": "IE", "luxemburgo": "LU", "uruguai": "UY", "peru": "PE", "austrália": "AU",
}


def _abs(site, u):
    if not u:
        return None
    return u if u.startswith("http") else site + u


def _pais(txt):
    return PAISES.get((txt or "").strip().lower())


def _lista_rodadas(site, rs, nome_lista, about_id, limite=30):
    itens = []
    for i, r in enumerate(rs[:limite], 1):
        partes = [r["empresa"], r.get("estagio") or r.get("nat_rotulo") or r.get("tipo"), r.get("valor")]
        nome = " · ".join(p for p in partes if p and p != "Não divulgado") + f" ({r['data'][8:10]}/{r['data'][5:7]}/{r['data'][:4]})"
        itens.append({"@type": "ListItem", "position": i, "name": nome, "url": _abs(site, r.get("link"))})
    return {"@type": "ItemList", "name": nome_lista, "numberOfItems": len(rs), "itemListOrder": "https://schema.org/ItemListOrderDescending",
            "about": {"@id": about_id}, "itemListElement": itens}


def investidor(site, p, titulo):
    url = site + p["href"]
    org_id = url + "#organizacao"
    org = {"@type": "Organization", "@id": org_id, "name": p["nome"]}
    if p.get("site"):
        org["url"] = p["site"]
    mesmo = [x for x in (p.get("site"), p.get("linkedin")) if x]
    if mesmo:
        org["sameAs"] = mesmo
    desc = p.get("tese") or p.get("descricao_seo")
    if desc:
        org["description"] = desc
    pais = _pais(p.get("pais"))
    if pais:
        org["address"] = {"@type": "PostalAddress", "addressCountry": pais}
    setores = [s.strip() for s in re.split(r",| e ", p.get("setores") or "") if s.strip()] or [s for s, _ in p.get("setores_base") or []]
    if setores:
        org["knowsAbout"] = setores
    if p.get("tipo"):
        org["additionalType"] = p["tipo"]
    pagina = {"@type": "ProfilePage", "@id": url, "url": url, "name": titulo, "inLanguage": "pt-BR",
              "isPartOf": {"@id": site + "/#website"}, "publisher": {"@id": site + "/#org"}, "mainEntity": {"@id": org_id}}
    if p.get("fontes"):
        pagina["citation"] = p["fontes"]
    grafo = [pagina, org, _lista_rodadas(site, p["rodadas"], f"Operações com participação de {p['nome']}", org_id)]
    return {"@context": "https://schema.org", "@graph": grafo}


def empresa(site, e, titulo):
    url = site + e["href"]
    org_id = url + "#organizacao"
    org = {"@type": "Organization", "@id": org_id, "name": e["nome"]}
    f = e.get("ficha") or {}
    if e.get("site"):
        org["url"] = "https://" + e["site"]
    if f.get("descricao"):
        org["description"] = f["descricao"]
    if f.get("fundacao"):
        org["foundingDate"] = str(f["fundacao"])
    if f.get("fundadores"):
        org["founder"] = [{"@type": "Person", "name": n.split(" (")[0]} for n in f["fundadores"]]
    if f.get("sede"):
        org["location"] = f["sede"]
    setores = list(dict.fromkeys(r["setor"] for r in e["rodadas"] if r.get("setor")))
    if setores:
        org["knowsAbout"] = setores
    pais = _pais(next((r.get("pais") for r in e["rodadas"] if r.get("pais")), ""))
    if pais and not f.get("sede"):
        org["address"] = {"@type": "PostalAddress", "addressCountry": pais}
    investidores = list(dict.fromkeys(n for r in e["rodadas"] for n in r.get("inv") or []))
    if investidores:
        org["funder"] = [{"@type": "Organization", "name": n} for n in investidores[:20]]
    pagina = {"@type": "ProfilePage", "@id": url, "url": url, "name": titulo, "inLanguage": "pt-BR",
              "isPartOf": {"@id": site + "/#website"}, "publisher": {"@id": site + "/#org"}, "mainEntity": {"@id": org_id},
              "dateModified": e["rodadas"][0]["data"]}
    fontes = [x["href"] for x in f.get("fontes") or []]
    if fontes:
        pagina["citation"] = [_abs(site, x) for x in fontes]
    return {"@context": "https://schema.org", "@graph": [pagina, org, _lista_rodadas(site, e["rodadas"], f"Operações de {e['nome']}", org_id)]}


def setor(site, s, titulo):
    url = site + s["href"]
    pagina = {"@type": "CollectionPage", "@id": url, "url": url, "name": titulo, "inLanguage": "pt-BR",
              "isPartOf": {"@id": site + "/#website"}, "publisher": {"@id": site + "/#org"},
              "about": {"@type": "Thing", "name": s["nome"]}, "dateModified": s["rodadas"][0]["data"]}
    return {"@context": "https://schema.org", "@graph": [pagina, _lista_rodadas(site, s["rodadas"], f"Operações recentes em {s['nome']}", url, 40)]}
