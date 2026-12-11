"""Acha produtos da goBILDA que ainda nao estao no catalogo (pelo mapa do site), le a pagina de cada um (titulo, codigo,
categoria, foto, arquivos para baixar) e grava dados/gobilda_novos.json:
- com STEP: baixa o zip (tamanho e os STEP de dentro, como no manifesto) e a peca entra no catalogo como as outras;
- sem STEP: entra tambem (marcada "sem STEP"), com os PDFs da pagina (ficha tecnica, manual) quando houver.
Respeita o robots.txt da goBILDA (10 s entre pedidos), entao demora. Pode ser interrompido e rodado de novo: as paginas ja lidas
ficam em dados/gobilda_paginas.json e os zips ja conferidos em dados/gobilda_novos.json. Precisa de internet.
Uso: python3 buscar_gobilda.py [pasta_temporaria]"""
import io, json, os, re, sys, tempfile, time, urllib.request, zipfile
from adicionar_stemos import baixa, steps_no_zip, UA, EXCL

AQUI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dados")
TMP = sys.argv[1] if len(sys.argv) > 1 else tempfile.gettempdir()
SITE = "https://www.gobilda.com"
ESPERA = 10                      # Crawl-delay do robots.txt da goBILDA
NAO_PRODUTO = re.compile(r"/rd-|servocity|hoodie|t-shirt|shirt|hat-|beanie|lanyard|sticker|gift|sock|mug|poster|banner|apparel|jacket|cap-", re.I)
KITCAT = re.compile(r"kit|bundle|chassis|platform|starter", re.I)     # kit = pela categoria do site (igual ao build_catalog.py), nao pelo nome
_ultimo = [0.0]


def pega(url):
    """texto da pagina, esperando o intervalo do robots.txt"""
    falta = ESPERA - (time.time() - _ultimo[0])
    if falta > 0: time.sleep(falta)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as rs:
            return rs.read().decode("utf-8", "replace")
    finally:
        _ultimo[0] = time.time()


def ler_produto(h):
    """dados do produto que a pagina da goBILDA (BigCommerce) traz em window.stencilBootstrap("product", ...)"""
    m = re.search(r'window\.stencilBootstrap\("product", "((?:[^"\\]|\\.)*)"', h)
    if not m: return None
    p = json.loads(json.loads('"' + m.group(1) + '"'))["product"]
    cf = {}
    for c in p.get("custom_fields") or []: cf.setdefault(c["name"], []).append(c["value"])
    return {"id": p["id"], "titulo": p["title"], "sku": (p.get("sku") or "").strip(), "cat": p.get("category") or [], "url": p["url"],
            "img": (p.get("main_image") or {}).get("data", "").replace("{:size}", "386x513"),
            "down": {k[9:]: v for k, v in cf.items() if k.startswith("download_")}, "opcoes": len(p.get("options") or [])}


def limpa(t):
    """titulo da goBILDA -> nome de arquivo, como as pecas que ja estao no manifesto (sem "NNNN Series", (R), "goBILDA" e : / " etc.)"""
    t = re.sub(r"^\d{4} Series ?", "", t).replace("®", "").replace("™", "")
    t = re.sub(r"\s*goBILDA\s*", " ", t)
    t = re.sub(r'[\\/:*?"<>|]', " ", t)
    return re.sub(r"\s+", " ", t).strip()


def absoluto(u):
    return u if u.startswith("http") else SITE + u


def tamanho(zf, c):
    """tamanho do STEP de dentro do zip (como no manifesto antigo: o app usa para pular os grandes e somar o progresso)"""
    for e in c[:-1]: zf = zipfile.ZipFile(io.BytesIO(zf.read(e)))
    return zf.getinfo(c[-1]).file_size


def categoria(cat):
    c = [x for x in cat if x not in ("New Products", "Sale", "Clearance")]
    return [x.strip() for x in (c[0] if c else "_SEM CATEGORIA").split("/") if x.strip()]


if __name__ == "__main__":
    pags_conhecidas = {p["url"].rstrip("/") for p in json.load(open(os.path.join(AQUI, "manifest.json"), encoding="utf-8"))}
    man = json.load(open(os.path.join(AQUI, "manifesto_full.json"), encoding="utf-8"))
    # codigos que ja tem cartao: o do comeco do nome de cada arquivo, e o do [colchete] so fora de kits (o build_catalog.py tira os kits)
    codigos = set()
    extras = json.load(open(os.path.join(AQUI, "stemos_extras.json"), encoding="utf-8"))
    for e in man + extras:
        f = e["d"].rsplit("/", 1)[-1]
        codigos.update(re.findall(r"^\d{4}-\d{4}-\d{4}", f))
        if not EXCL.search(e["d"]): codigos.update(re.findall(r"\[(\d{4}-\d{4}-\d{4})", f))
    arq_cache = os.path.join(AQUI, "gobilda_paginas.json"); arq_novos = os.path.join(AQUI, "gobilda_novos.json")
    cache = json.load(open(arq_cache, encoding="utf-8")) if os.path.exists(arq_cache) else {}
    antes = {x["url"]: x for x in json.load(open(arq_novos, encoding="utf-8"))} if os.path.exists(arq_novos) else {}

    mapa = pega(SITE + "/xmlsitemap.php?type=products&page=1")
    urls = [u.replace("&amp;", "&") for u in re.findall(r"<loc>([^<]+)", mapa)]
    alvo = [u for u in urls if u.rstrip("/") not in pags_conhecidas and not NAO_PRODUTO.search(u)]
    print("produtos no mapa do site:", len(urls), "| paginas que o catalogo nao tem:", len(alvo), "| ja lidas:", sum(1 for u in alvo if u in cache))
    for i, u in enumerate(alvo):
        if u in cache: continue
        try: cache[u] = ler_produto(pega(u)) or {"erro": "nao e pagina de produto"}
        except Exception as ex: print("  erro", u, ex); continue
        print(" ", i + 1, "/", len(alvo), time.strftime("%H:%M:%S"), cache[u].get("sku") or cache[u].get("erro"), flush=True)
        if i % 10 == 0: json.dump(cache, open(arq_cache, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    json.dump(cache, open(arq_cache, "w", encoding="utf-8"), ensure_ascii=False, indent=0)

    novos, vistos, fora = [], set(), []
    for u in alvo:
        p = cache.get(u)
        if not p or "erro" in p: continue
        sku = p["sku"]
        if not re.fullmatch(r"\d{4}-\d{4}-\d{4}", sku): fora.append((u, "sem codigo goBILDA (pagina com opcoes?)")); continue
        if sku in codigos: fora.append((u, sku + " ja esta no catalogo")); continue
        if sku in vistos: continue
        vistos.add(sku)
        bc = categoria(p["cat"])
        nome = (sku + " - " + limpa(p["titulo"]))[:100].rstrip()
        if KITCAT.search("/".join(bc)): fora.append((u, sku + " kit/robo (categoria " + "/".join(bc) + ")")); continue
        step = [absoluto(x) for x in p["down"].get("STEP File", []) if re.search(r"\.(zip|step|stp)$", x, re.I)]
        pdf = [absoluto(x) for k, v in p["down"].items() for x in v if re.search(r"\.pdf$", x.split("?")[0], re.I)]
        item = {"url": p["url"], "sku": sku, "nome": nome, "titulo": p["titulo"], "bc": bc, "img": p["img"], "pdf": pdf, "step": []}
        for z in step:
            velho = [e for e in antes.get(p["url"], {}).get("step", []) if e["u"] == z]
            if velho: item["step"] += velho; continue
            falta = ESPERA - (time.time() - _ultimo[0])
            if falta > 0: time.sleep(falta)
            try: n, ini, arq = baixa(z)
            except Exception as ex: print("  erro zip", z, ex); continue
            finally: _ultimo[0] = time.time()
            try:
                if arq:
                    with zipfile.ZipFile(arq) as zf: cadeias = [(c, tamanho(zf, c)) for c in steps_no_zip(zf, [])]
                elif b"ISO-10303" in ini: cadeias = [([], n)]
                else: cadeias = []
            finally:
                if arq and os.path.exists(arq): os.remove(arq)
            for c, tam in cadeias:
                stem = re.sub(r"\.(step|stp)$", "", (c[-1] if c else z).split("/")[-1], flags=re.I)
                d = "goBILDA/" + "/".join(bc) + "/" + nome + (" [" + stem + "]" if len(cadeias) > 1 else "") + ".step"
                item["step"].append({"u": z, "c": c, "d": d, "s": tam})
            print("  zip", sku, len(cadeias), "STEP", flush=True)
        novos.append(item)
    novos.sort(key=lambda x: x["sku"])
    json.dump(novos, open(arq_novos, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("novos:", len(novos), "| com STEP:", sum(1 for x in novos if x["step"]), "| sem STEP:", sum(1 for x in novos if not x["step"]),
          "| sem STEP com PDF:", sum(1 for x in novos if not x["step"] and x["pdf"]))
    print("fora:", len(fora))
    for u, m in fora: print("  ", m, "-", u)
