"""Foto de cada variacao (codigo) das paginas da REV: a loja (BigCommerce) devolve a imagem e o codigo de cada opcao em /remote/v1/product-attributes.
Grava dados/fotos_rev.json {codigo: url da foto}. Precisa de internet. Usado por build_catalog.py so nas pecas cuja foto e a mesma de outro cartao
(foto da familia herdada por uma peca separada)."""
import json, re, sys, os, html, urllib.request, urllib.parse, time
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "dados"))
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"}

def pagina(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read().decode("utf-8", "replace")

def opcao(base, pid, attr, val):
    dados = urllib.parse.urlencode({"action": "add", "product_id": pid, "attribute[%s]" % attr: val, "qty[]": 1}).encode()
    rq = urllib.request.Request(base + "/remote/v1/product-attributes/" + pid, data=dados,
                                headers=dict(UA, **{"X-Requested-With": "XMLHttpRequest", "stencil-config": "{}", "stencil-options": "{}"}))
    d = json.loads(urllib.request.urlopen(rq, timeout=60).read().decode())["data"]
    img = (d.get("image") or {}).get("data") or ""
    return d.get("sku"), img.replace("{:size}", "500x500")

def fotos_da_pagina(u):
    h = pagina(u)
    m = re.search(r'name="product_id" value="(\d+)"', h)
    if not m: return {}
    pid, base = m.group(1), "/".join(u.split("/")[:3])
    pares = sorted(set(re.findall(r'attribute_(?:radio|productlist|select|rectangle|swatch)_(\d+)_(\d+)', h)))
    pares += sorted(set((a, v) for a, bloco in re.findall(r'name="attribute\[(\d+)\]"[^>]*>(.*?)</select>', h, re.S) for v in re.findall(r'value="(\d+)"', bloco)))
    out = {}
    for a, v in pares:
        try: sku, img = opcao(base, pid, a, v)
        except Exception as e: print("  erro", u, a, v, e); continue
        if sku and img and sku not in out: out[sku] = img
        time.sleep(0.2)
    return out

if __name__ == "__main__":
    paginas = sys.argv[1:]
    atual = json.load(open("fotos_rev.json", encoding="utf-8")) if os.path.exists("fotos_rev.json") else {}
    for u in paginas:
        f = fotos_da_pagina(u)
        print(u, len(f))
        atual.update(f)
    json.dump(atual, open("fotos_rev.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0, sort_keys=True)
