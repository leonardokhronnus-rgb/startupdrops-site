"""Avisa o IndexNow (Bing e buscadores parceiros) das matérias novas do news-sitemap."""
import json, os, re, urllib.request

KEY = "114dc94b118f21210be58e25e4868ec0"
HOST = "startupdrops.com.br"

def main():
    # TODAS=1 (disparo manual): manda o sitemap inteiro; senão só as matérias novas
    arq = "_site/sitemap.xml" if os.environ.get("TODAS") == "1" else "_site/news-sitemap.xml"
    xml = open(arq, encoding="utf-8").read()
    urls = re.findall(r"<loc>([^<]+)</loc>", xml)
    urls += [f"https://{HOST}/", f"https://{HOST}/noticias/"]
    if not urls:
        print("Nada para avisar"); return
    body = json.dumps({"host": HOST, "key": KEY, "keyLocation": f"https://{HOST}/{KEY}.txt", "urlList": urls[:10000]}).encode()
    req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body, headers={"Content-Type": "application/json; charset=utf-8"})
    with urllib.request.urlopen(req, timeout=30) as r:
        print("IndexNow:", r.status, len(urls), "URLs")

if __name__ == "__main__":
    main()
