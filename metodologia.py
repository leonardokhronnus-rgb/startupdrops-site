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
