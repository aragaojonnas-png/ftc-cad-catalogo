"""Acha os PDFs de desenho (e datasheets) de cada peca e grava dados/pdfs.json: {chave_do_STEP: [[nome, url], ...]}.
Chave = nome do arquivo STEP sem extensao, em maiusculas (ex.: REV-41-1433, AM-2580A FTC FIELD LINK).
Fontes (so links que existem nas paginas dos fabricantes, nada adivinhado):
  - REV: cada linha da tabela da pagina tem STEP FILE + DRAWING do mesmo codigo.
  - AndyMark: pagina do produto em andymark.com, secao "Layout Prints" (vale para os STEP da mesma pagina).
Os PDFs da stemOS (manuais, datasheets) vem direto de dados/stemos.json.gz dentro de build_catalog.py.
Precisa de internet. Uso: python3 buscar_pdfs.py"""
import html, json, os, re, urllib.parse, urllib.request, concurrent.futures as cf

AQUI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dados")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"}
HREF = re.compile(r"""href=['"]([^'"]+)['"]""", re.I)


def get(u):
    try:
        return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40).read().decode("utf-8", "replace")
    except Exception as e:
        print("falhou", u[:90], str(e)[:50])
        return ""


def chave(u):
    """nome do arquivo sem extensao, em maiusculas (igual em build_catalog.py)"""
    return re.sub(r"\.(step|stp|zip)$", "", urllib.parse.unquote(u.split("?")[0].split("#")[0].rstrip("/").rsplit("/", 1)[-1]), flags=re.I).upper()


def nome_pdf(u, rotulo=""):
    f = re.sub(r"\.pdf$", "", urllib.parse.unquote(u.split("?")[0].rsplit("/", 1)[-1]), flags=re.I)
    if re.search(r"-DR$", f) or rotulo.strip().upper() == "DRAWING": return "Desenho"
    return re.sub(r"\s+", " ", f.replace("_", " ")).strip()[:60]


def rev(pagina, base=""):
    """tabela REV: <tr> com STEP FILE e DRAWING do mesmo codigo"""
    out = {}
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", pagina, re.S):
        hs = re.findall(r"""<a[^>]+href=['"]([^'"]+)['"][^>]*>(.*?)</a>""", tr, re.S)
        pdfs = [(urllib.parse.urljoin(base, html.unescape(h)), re.sub(r"<[^>]+>", "", t)) for h, t in hs if re.search(r"\.pdf(\?|$)", h, re.I)]
        steps = [urllib.parse.urljoin(base, html.unescape(h)) for h, _ in hs if re.search(r"\.(step|stp)(\?|$)", h, re.I)]
        for s in steps:
            for u, t in pdfs: out.setdefault(chave(s), []).append([nome_pdf(u, t), u])
    return out


def andymark(pagina):
    """pagina de produto AndyMark: todos os STEP da pagina ganham os PDFs da pagina (Layout Prints)"""
    links = [html.unescape(h) for h in HREF.findall(pagina)]
    steps = [l for l in links if re.search(r"\.(step|stp)$", l.split("?")[0], re.I) and ("andymark" in l or "docusync" in l)]
    pdfs = [l for l in links if re.search(r"\.pdf$", l.split("?")[0], re.I) and ("documents.andymark.com" in l or "docusync" in l)]
    pdfs = list(dict.fromkeys(pdfs))
    cod = lambda x: (re.match(r"am-[0-9A-Za-z]+", urllib.parse.unquote(x.split("?")[0].rsplit("/", 1)[-1]), re.I) or [""])[0].lower()
    out = {}
    for s in steps:                                  # pagina com muitos arquivos: so os PDFs do mesmo codigo; pagina pequena: todos
        base = lambda c: (re.match(r"am-\d+", c) or [""])[0]   # am-3654g (so a caixa) -> am-3654
        meus = ([p for p in pdfs if cod(p) and cod(p) == cod(s)] or [p for p in pdfs if cod(p) and base(cod(p)) == base(cod(s))]
                or (pdfs if len(pdfs) <= 3 else []))
        if meus: out[chave(s)] = [[nome_pdf(p), p] for p in meus]
    return out


def achar_andymark(codigo):
    try:
        j = json.loads(get("https://andymark.com/search/suggest.json?q=%s&resources%%5Btype%%5D=product&resources%%5Blimit%%5D=4" % urllib.parse.quote(codigo)))
        prods = j["resources"]["results"]["products"]
    except Exception:
        return {}
    out = {}
    for p in prods:
        for k, v in andymark(get("https://andymark.com" + p["url"].split("?")[0])).items(): out.setdefault(k, v)
    return out


if __name__ == "__main__":
    pags = json.load(open(os.path.join(AQUI, "manifest.json")))
    saida = {}
    urls = sorted({p["url"] for p in pags if "revrobotics" in p["url"]})
    with cf.ThreadPoolExecutor(6) as ex:
        for r in ex.map(lambda u: rev(get(u), u), urls):
            for k, v in r.items():
                for x in v:
                    if x not in saida.setdefault(k, []): saida[k].append(x)
    print("REV:", len(urls), "paginas,", len(saida), "pecas com PDF")
    nomes = [e["d"].rsplit("/", 1)[-1] for f in ("stemos_extras.json", "andymark_manifesto.json") for e in json.load(open(os.path.join(AQUI, f), encoding="utf-8")) if e["d"].startswith("AndyMark/")]
    codigos = sorted({m.group(0).lower() for n in nomes for m in [re.match(r"am-[0-9A-Za-z]+", n, re.I)] if m})
    with cf.ThreadPoolExecutor(4) as ex:
        achados = list(ex.map(achar_andymark, codigos))
    n0 = len(saida)
    for r in achados:
        for k, v in r.items(): saida.setdefault(k, v)
    print("AndyMark:", len(codigos), "codigos,", len(saida) - n0, "pecas com PDF")
    json.dump(saida, open(os.path.join(AQUI, "pdfs.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0, sort_keys=True)
    print(len(saida), "chaves gravadas")
