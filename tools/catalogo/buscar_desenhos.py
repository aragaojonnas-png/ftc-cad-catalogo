"""Le a lista de imagens de cada pagina da goBILDA que esta no catalogo e grava dados/gobilda_imagens.json
({url da pagina: {"id": produto, "imgs": [[texto alt, url da imagem], ...]}} ou {"erro": ...}).
O build_catalog.py usa as imagens de desenho ("Schematic", "View Sheet") como o botao "Desenho" do cartao.
Respeita o robots.txt da goBILDA (10 s entre pedidos): ~1.850 paginas = ~5 h. Pode ser interrompido e rodado de novo
(as paginas ja lidas ficam no arquivo). Precisa de internet. Rodar depois do build_catalog.py (le as paginas do catalogo.html).
Uso: python3 buscar_desenhos.py"""
import json, os, re, sys
from buscar_gobilda import pega, SITE

AQUI = os.path.dirname(os.path.abspath(__file__))
ARQ = os.path.join(AQUI, "dados", "gobilda_imagens.json")


def imagens(h):
    m = re.search(r'window\.stencilBootstrap\("product", "((?:[^"\\]|\\.)*)"', h)
    if not m: return None
    p = json.loads(json.loads('"' + m.group(1) + '"'))["product"]
    return {"id": p["id"], "imgs": [[i.get("alt") or "", i["data"].replace("{:size}", "original")] for i in p.get("images") or []]}


if __name__ == "__main__":
    h = open(os.path.join(AQUI, "..", "..", "catalogo.html"), encoding="utf-8").read()
    rows = json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>', h, re.S).group(1))["rows"]
    pags = sorted({r["u"] for r in rows if r.get("m") == "goBILDA" and (r.get("u") or "").startswith(SITE + "/")})
    cache = json.load(open(ARQ, encoding="utf-8")) if os.path.exists(ARQ) else {}
    falta = [u for u in pags if u not in cache]
    print(len(pags), "paginas,", len(falta), "faltam", flush=True)

    def grava():
        tmp = ARQ + ".tmp"
        json.dump(cache, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=0, sort_keys=True)
        os.replace(tmp, ARQ)

    for n, u in enumerate(falta, 1):
        try:
            cache[u] = imagens(pega(u)) or {"erro": "nao e pagina de produto"}
        except Exception as e:
            print("erro", u, e, flush=True)
            if "404" in str(e) or "410" in str(e): cache[u] = {"erro": str(e)[:80]}
        if n % 20 == 0 or n == len(falta):
            grava(); print(n, "/", len(falta), flush=True)
    grava()
    des = sum(1 for v in cache.values() if any(re.search(r"schematic|view.?sheet", a + " " + i, re.I) for a, i in v.get("imgs", [])))
    print("paginas com desenho:", des, "de", len(cache))
