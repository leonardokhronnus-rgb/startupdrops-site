"""Gera content/mais-lidas.json com as páginas mais vistas nos últimos 7 dias, pelo Umami.

Roda no GitHub Actions antes do build, quando existe o segredo UMAMI_API_KEY.
Sem a chave, ou se a API falhar, não mexe no arquivo: o site usa o que já estiver lá.
"""
import json, os, sys, time, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import config  # noqa: E402

KEY = os.environ.get("UMAMI_API_KEY", "").strip()
SITE = config.ANALYTICS["umami_website_id"]
if not KEY:
    print("mais_lidas: sem UMAMI_API_KEY, mantendo o arquivo atual"); sys.exit(0)

fim = int(time.time() * 1000)
ini = fim - 7 * 24 * 3600 * 1000


def pega(params):
    q = urllib.parse.urlencode({"startAt": ini, "endAt": fim, "limit": 50, **params})
    req = urllib.request.Request(f"https://api.umami.is/v1/websites/{SITE}/metrics?{q}",
                                 headers={"x-umami-api-key": KEY, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


dados = None
for params in ({"type": "path", "country": "BR"}, {"type": "url", "country": "BR"}, {"type": "path"}, {"type": "url"}):
    try:
        dados = pega(params)
        if dados:
            print("mais_lidas: ok com", params); break
    except Exception as e:  # noqa: BLE001
        print("mais_lidas: falhou com", params, "-", e)
if not dados:
    print("mais_lidas: sem dados, mantendo o arquivo atual"); sys.exit(0)

itens = [{"path": d.get("x"), "views": d.get("y")} for d in dados if d.get("x")]
(ROOT / "content" / "mais-lidas.json").write_text(json.dumps(
    {"fonte": "Umami, visitas do Brasil, últimos 7 dias", "gerado": time.strftime("%Y-%m-%d"), "paginas": itens},
    ensure_ascii=False, indent=1), encoding="utf-8")
print("mais_lidas:", len(itens), "páginas")
