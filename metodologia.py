"""Metodologia de valores da base de deals (aprovada em 22/12/2026).

Total captado = capital que entrou na empresa: equity + dívida (e pacotes mistos), descontadas recompras
informadas pela fonte. Ficam fora do total, em indicadores próprios: aquisições (M&A), ofertas de IPO e
fundos captados por gestoras. Valores estimados entram no total, marcados como estimados.

Campos opcionais em cada operação de content/relatorios/rodadas-investidores.json:
  natureza      equity | divida | misto | ma | ipo | fundo  (sem o campo, é deduzida de tipo e valor)
  status        confirmado | estimado                        (sem o campo, é deduzido do texto do valor)
  recompra_usd  parte do valor usada para recomprar ações (não é capital novo), em US$ milhões
  linha         true quando o valor é o limite de uma linha de crédito ou FIDC, não o valor já usado
  gestora       para fundos: nome da gestora, cujo perfil de investidor mostra o fundo
  rodada_id     identificador da rodada; eventos com o mesmo id (anúncio, extensão) são a mesma rodada
  operacao      identificador único da transação. Matérias diferentes sobre a mesma transação (anúncio,
                conclusão, repercussão) levam o mesmo id e a operação entra uma vez só nas listas e totais.
                Sem o campo, a mesma empresa com a mesma natureza e o mesmo valor em até 60 dias conta como
                a mesma operação. Ids diferentes impedem essa junção automática.
"""
import re

CAPTACAO = ("equity", "divida", "misto")
ROTULO = {"equity": "Equity", "divida": "Dívida", "misto": "Equity e dívida", "ma": "Aquisição", "ipo": "IPO", "fundo": "Fundo captado"}


def natureza(r):
    if r.get("natureza"):
        return r["natureza"]
    t, v = r.get("tipo") or "", (r.get("valor") or "").lower()
    if t == "M&A":
        return "ma"
    if t == "IPO":
        return "ipo"
    if t == "Fundo":
        return "fundo"
    if "equity e dívida" in v or "equity e divida" in v:
        return "misto"
    if t == "Dívida e FIDC" or re.search(r"dívida|divida|fidc|debênture|debenture", v):
        return "divida"
    return "equity"


def estimado(r):
    if r.get("status"):
        return r["status"] == "estimado"
    v = (r.get("valor") or "").lower()
    return bool(re.search(r"~|cerca de|não confirmad|nao confirmad|estimad|mais de ", v))


def captado(r):
    """Capital novo que entrou na empresa nesta operação, em US$ milhões (0 se não é captação)."""
    if natureza(r) not in CAPTACAO or not r.get("usd"):
        return 0
    return max(r["usd"] - (r.get("recompra_usd") or 0), 0)


LATAM = {"argentina", "chile", "colômbia", "colombia", "méxico", "mexico", "peru", "uruguai", "paraguai", "bolívia", "equador", "venezuela", "costa rica", "panamá", "américa latina"}


def regiao(pais):
    """Brasil, América Latina ou Exterior, a partir do campo pais (que pode citar mais de um país)."""
    p = (pais or "").strip().lower()
    partes = [x.strip() for x in re.split(r",|/| e ", p) if x.strip()]
    if p == "brasil" or (partes and partes[0] == "brasil"):
        return "Brasil"
    if partes and all(x in LATAM or x == "brasil" for x in partes):
        return "América Latina"
    return "Exterior"


JANELA_DIAS = 60


def _chave_valor(r):
    if r.get("usd"):
        return round(float(r["usd"]), 2)
    v = re.sub(r"\s+", " ", (r.get("valor") or "").lower()).strip()
    return v if re.search(r"\d", v) else None


def chave_operacao(r):
    """Chave automática: empresa, natureza e valor (None quando não há valor para comparar)."""
    kv = _chave_valor(r)
    if kv is None:
        return None
    return (re.sub(r"\W+", "", (r.get("empresa") or "").lower()), natureza(r), kv)


def unicas(rows):
    """Uma linha por transação. Mantém a primeira notícia (data mais antiga) e guarda os links das demais
    em `outras_materias`. Devolve a lista na ordem original, sem as repetições."""
    from datetime import date
    grupos, por_id, saida = [], {}, []
    for r in sorted(rows, key=lambda x: x.get("data") or ""):
        alvo = None
        if r.get("operacao"):
            alvo = por_id.get(r["operacao"])
        if alvo is None:
            k = chave_operacao(r)
            if k:
                for g in reversed(grupos):
                    a = g[0]
                    if a.get("operacao") and r.get("operacao") and a["operacao"] != r["operacao"]:
                        continue
                    if chave_operacao(a) == k and a.get("data") and r.get("data") and abs((date.fromisoformat(r["data"]) - date.fromisoformat(a["data"])).days) <= JANELA_DIAS:
                        alvo = g
                        break
        if alvo is None:
            alvo = [r]
            grupos.append(alvo)
        else:
            alvo.append(r)
        if r.get("operacao"):
            por_id[r["operacao"]] = alvo
    manter = set()
    for g in grupos:
        g[0].setdefault("outras_materias", [])
        for o in g[1:]:
            if o.get("link") and o["link"] != g[0].get("link") and o["link"] not in g[0]["outras_materias"]:
                g[0]["outras_materias"].append(o["link"])
        manter.add(id(g[0]))
    return [r for r in rows if id(r) in manter]


def anotar(rodadas):
    """Acrescenta a cada operação os campos calculados usados nas páginas (prefixo nat_/cap)."""
    for r in rodadas:
        r["nat"] = natureza(r)
        r["nat_rotulo"] = ROTULO[r["nat"]]
        r["cap"] = captado(r)
        r["est"] = estimado(r)
    return rodadas


def resumo(rs):
    """Totais separados por natureza, em US$ milhões."""
    tot = {k: 0.0 for k in ROTULO}
    for r in rs:
        n = r.get("nat") or natureza(r)
        tot[n] += captado(r) if n in CAPTACAO else (r.get("usd") or 0)
    return dict(
        captado=sum(tot[k] for k in CAPTACAO), equity=tot["equity"], divida=tot["divida"], misto=tot["misto"],
        ma=tot["ma"], ipo=tot["ipo"], fundo=tot["fundo"],
        tem_estimado=any((r.get("est") if "est" in r else estimado(r)) and captado(r) for r in rs),
    )
