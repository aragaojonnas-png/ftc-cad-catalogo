"""Gera catalogo.html: foto + nome + caminho de cada STEP, com busca e filtros."""
import json, os, re, html, gzip, urllib.parse
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "dados"))

man = json.load(open("manifesto_full.json"))          # d (relativo a FTC_CAD), u, c, s
pages = json.load(open("manifest.json"))               # url, title, bc, links, site
photos = json.load(open("photos.json"))                # url da pagina -> foto

# ---- goBILDA: produtos novos do site (dados/gobilda_novos.json, buscar_gobilda.py): com STEP entram como os do manifesto;
# sem STEP entram mais abaixo, marcados "sem STEP" (so para ver, marcar "+ tenho" e abrir o PDF/a pagina; o app nao baixa nada) ----
_gbn = json.load(open("gobilda_novos.json", encoding="utf-8")) if os.path.exists("gobilda_novos.json") else []
_gbcat = json.load(open("gobilda_categorias.json", encoding="utf-8"))   # sem categoria no site: a categoria escolhida a mao
for _x in _gbn:
    if _x["bc"][0] == "_SEM CATEGORIA" and _x["sku"] in _gbcat: _x["bc"] = _gbcat[_x["sku"]].split("/")
_gbcods = {e["d"].split("/")[-1].split(" - ")[0] for e in man} | {_x["sku"] for _x in _gbn}
_pacote = lambda x: len(x["step"]) > 1 and all((re.search(r"\[([^\]]+)\]\.step$", e["d"]) or [0, ""])[1] in _gbcods - {x["sku"]} for e in x["step"])
_gbn = [_x for _x in _gbn if not _pacote(_x)]   # pacote em que toda peca ja tem cartao proprio (ex.: Threaded Square Beam Bundle): sai inteiro
for _x in _gbn:
    if not _x["step"]: continue
    pages.append({"site": "https://www.gobilda.com", "url": _x["url"], "title": _x["titulo"], "bc": _x["bc"], "links": sorted({e["u"] for e in _x["step"]})})
    photos[_x["url"]] = _x["img"]
    man += [{"u": e["u"], "c": e["c"], "d": e["d"], "s": e["s"]} for e in _x["step"]]
by_link = {}
for pg in pages:
    for l in pg["links"]:
        by_link[l.replace("/content/cad/#", "/content/cad/")] = pg

def _ukq(u):
    return re.sub(r"\.(step|stp|zip)", "", urllib.parse.unquote(u.split("?")[0].split("#")[0].rstrip("/").rsplit("/", 1)[-1]), flags=re.I).upper()
EXCL = re.compile(r"kit|bundle|starter|chassis|platform|resource guide|everybot|strafer|starter bot|robot-in", re.I)
# ---- stemOS: indice por URL do STEP e por codigo da peca ----
_st = json.load(gzip.open("stemos.json.gz", "rt", encoding="utf-8"))
_CODE = re.compile(r"\b(\d{4}-\d{4}-\d{4}|REV-\d\d-\d{4})\b", re.I)
_byurl, _bycode = {}, {}
def _ukey(u):
    return re.sub(r"\.(step|stp|zip)", "", u.split("?")[0].split("#")[0].rstrip("/").rsplit("/", 1)[-1], flags=re.I).upper()
for _x in _st:
    for _l in set(re.findall(r'href=\\?"([^"\\]+)"', _x["description"])):
        if re.search(r"/content/(cad|step_files)/", _l): _byurl.setdefault(_ukey(_l), _x)
    _txt = _x["name"] + " " + _x["sku"]
    for _c in {m.upper() for m in _CODE.findall(_txt)}: _bycode.setdefault(_c, _x)
# pecas que a stemOS vende (fora da categoria Kits) entram mesmo que o STEP esteja numa pasta de "Starter Bot"/"Everybot"/"kit" da REV:
# o filtro EXCL e para tirar robos e kits inteiros, nao as pecas soltas que moram dentro deles
_alinks = json.load(open("andymark_links.json", encoding="utf-8"))
_liberados = set()
for _x in _st:
    if any(c["name"] == "Kits" for c in _x["categories"]): continue
    for _l in set(re.findall(r'href=\\?"([^"\\]+)"', _x["description"])):
        _l = html.unescape(_l); _l = _alinks.get(_l, _l)
        if re.search(r"\.(step|stp|zip)$", _l.split("?")[0], re.I): _liberados.add(_ukq(_l))
# goBILDA novos: o filtro de kits olha a categoria do site, nao o nome ("Prism RGB LED Light Kit" e uma peca, nao um robo)
_KITCAT = re.compile(r"kit|bundle|chassis|platform|starter", re.I)
_gbkit = lambda x: bool(_KITCAT.search("/".join(x["bc"])) or (x["bc"][0] == "_SEM CATEGORIA" and EXCL.search(x["titulo"])))   # sem categoria no site (fora de linha): vale o nome
for _x in _gbn:
    if not _gbkit(_x): _liberados |= {_ukq(e["u"]) for e in _x["step"]}
def _loja(e, name):
    x = _byurl.get(_ukey(e["u"]))
    if not x:
        for c in _CODE.findall(name):
            x = _bycode.get(c.upper())
            if x: break
    if not x: return {}
    return {"l": 1, "_sn": html.unescape(x["name"]), "_x": x}      # _sn: nome da loja (so para nomear familias); _x: produto da loja (so para achar PDFs); saem antes de gravar
rows = []
man_ok = []        # entradas do manifesto que viram pecas do catalogo (vai para ../../../manifesto.json)
excl = 0
for e in man:
    if EXCL.search(e["d"]) and _ukq(e["u"]) not in _liberados:
        excl += 1
        continue
    man_ok.append(e)
    pg = by_link.get(e["u"])
    d = e["d"]
    folder, fname = d.rsplit("/", 1)
    name = fname[:-5] if fname.lower().endswith(".step") else fname
    frc = d.startswith("REV/ION") or "Robotics Competition" in d
    rows.append({
        "n": name,
        "p": folder,
        "s": round(e["s"] / 1048576, 1) or (0.1 if e["s"] else 0),   # arquivo menor que 50 KB: 0,1 MB (como nas da stemOS), senao o cartao fica sem tamanho
        "i": (photos.get(pg["url"]) or "") if pg else "",
        "t": pg["title"] if pg else "",
        "u": pg["url"] if pg else "",
        "f": 1 if frc else 0,
        "m": d.split("/")[0],
        "_k": _ukq(e["u"]),
        "_d": d,
        **_loja(e, fname),
    })
man_ok += json.load(open("andymark_manifesto.json", encoding="utf-8"))
_estemos = json.load(open("stemos_extras.json", encoding="utf-8"))       # gerado por adicionar_stemos.py
for e in _estemos:
    folder, fname = e["d"].rsplit("/", 1)
    man_ok.append({"u": e["u"], "c": e["c"], "d": e["d"], "s": e["s"]})
    rows.append({"n": fname[:-5], "p": folder, "s": round(e["s"] / 1048576, 1) or 0.1, "i": e["i"], "t": e["t"] + " " + " ".join(e["tags"]),
                 "u": e["w"], "f": e["f"], "m": e["m"], "l": 1, "_e": 1, "_k": _ukq(e["u"])})
rows += json.load(open("andymark_rows.json", encoding="utf-8"))   # fotos da AndyMark (Stealth e Sushi), guardadas em dados/
for r in rows:
    if not r["s"]: r["s"] = 0.1                                          # rolos Sushi tem menos de 50 KB
for _x in _gbn:                                                          # goBILDA sem STEP: cartao sem arquivo (ns = sem STEP, tamanho 0)
    if _x["step"]: continue
    _p = "goBILDA/" + "/".join(_x["bc"])
    if _gbkit(_x): excl += 1; continue
    rows.append({"n": _x["nome"], "p": _p, "s": 0, "i": _x["img"], "t": _x["titulo"], "u": _x["url"], "f": 0, "m": "goBILDA", "ns": 1, "_k": _x["sku"].upper()})
# ---- kits que repetem pecas soltas (dados/kits_repetidos.json): a copia do kit sai quando a peca solta existe com o mesmo tamanho ----
_kits = json.load(open("kits_repetidos.json", encoding="utf-8"))["kits"]
_iguais = set(json.load(open("kits_repetidos.json", encoding="utf-8")).get("iguais_conferidas", []))     # tamanho diferente, mas o modelo foi aberto e e igual ao da peca solta
_soltas = {}
for r in rows:
    if not any(r["n"].startswith(k + " - ") for k in _kits): _soltas.setdefault(r["n"].split(" - ")[0], []).append(r["s"])
_tirar = set()
for r in rows:
    m = re.search(r"\[([^\]\s]+)[^\]]*\]$", r["n"])
    if m and any(r["n"].startswith(k + " - ") for k in _kits) and any(abs(x - r["s"]) <= 0.1 or r["n"] in _iguais for x in _soltas.get(m.group(1), [])):
        _tirar.add(id(r))
_dtirar = {r.get("_d") for r in rows if id(r) in _tirar}
rows = [r for r in rows if id(r) not in _tirar]
man_ok = [e for e in man_ok if e["d"] not in _dtirar]
print("copias de kit tiradas (a peca solta existe):", len(_tirar))
for r in rows: r.pop("_d", None)
# ---- foto propria de pecas que herdavam a foto do kit ou de outra peca (dados/fotos_pecas.json: nome n -> url; "fotos/x.png" = imagem feita do STEP por foto_do_modelo.py, publicada na raiz do repositorio) ----
_RAW = "https://raw.githubusercontent.com/aragaojonnas-png/ftc-cad-catalogo/main/"
_fotos = json.load(open("fotos_pecas.json", encoding="utf-8"))
for r in rows:
    f = _fotos.get(r["n"])
    if f: r["i"] = f if f.startswith("http") else _RAW + urllib.parse.quote(f)
for k in set(_fotos) - {r["n"] for r in rows}: print("AVISO fotos_pecas.json: chave sem peca:", k)
for r in rows: r.setdefault("_k", r["n"].upper())
from tipos import tipo, tipo_stemos
for r in rows: r["g"] = tipo_stemos(r["p"], r["n"]) if r.pop("_e", 0) else tipo(r["p"], r["n"])
# ---- pecas com o mesmo titulo: "dn" e o nome diferenciado, mostrado como titulo do cartao (REV: nome da variante; goBILDA: titulo + serie) ----
_rev = json.load(open("rev_variantes.json", encoding="utf-8"))   # gerado por buscar_variantes_rev.py
def _cod_tit(n):
    m = re.match(r"^(.+?) - (.+)$", n)
    c, t = (m.group(1), m.group(2)) if m else ("", n)
    return c, re.sub(r" \[([^\]]+)\]$", lambda x: "" if x.group(1) == c else x.group(0), t)
_grupos = {}
for r in rows:
    _grupos.setdefault((r["m"], _cod_tit(r["n"])[1].lower()), []).append(r)
for g in _grupos.values():
    if len(g) < 2: continue
    for r in g:
        cod = _cod_tit(r["n"])[0]
        if r["m"] == "REV" and _rev.get(cod): r["dn"] = _rev[cod]
        elif r["m"] == "goBILDA" and re.match(r"\d{4}-", cod): r["dn"] = "%s (Série %s)" % (_cod_tit(r["n"])[1], cod[:4])
    vs = [r.get("dn") for r in g]
    if len(set(vs)) < len(vs):                      # nao diferenciou: melhor nao mostrar nada
        for r in g: r.pop("dn", None)
# ---- PDFs (desenhos, datasheets): pdfs.json (REV e AndyMark, por arquivo STEP; buscar_pdfs.py) + os PDFs que a stemOS poe na pagina do produto ----
from buscar_pdfs import nome_pdf
_pdfs = json.load(open("pdfs.json", encoding="utf-8"))
for _x in _gbn:                                       # goBILDA novos: ficha tecnica, manual... da pagina do produto
    for _kk in {_x["sku"].upper()} | {_ukq(e["u"]) for e in _x["step"]}:
        _pdfs.setdefault(_kk, []).extend([nome_pdf(u), u] for u in _x["pdf"])
_prod_do_step = {}                                    # chave do STEP -> produto da stemOS (para as pecas que entraram pelos links da loja)
for _x in _st:
    for _l in set(re.findall(r'href=\\?"([^"\\]+)"', _x["description"])):
        _l = html.unescape(_l); _l = _alinks.get(_l, _l)
        if re.search(r"\.(step|stp|zip)$", _l.split("?")[0], re.I): _prod_do_step.setdefault(_ukq(_l), _x)
def _pdfs_loja(x, r):
    out = []
    for l in re.findall(r'href=\\?"([^"\\]+)"', x["description"]):
        l = html.unescape(l)
        if re.search(r"\.pdf(\?|$)", l, re.I) and "cdn.andymark.com" not in l and [l, ] not in out: out.append(l)
    cod = (re.match(r"[A-Za-z0-9]+-[0-9A-Za-z-]+", r["n"]) or [""])[0].lower()
    if len(out) > 6: out = [l for l in out if cod and cod in urllib.parse.unquote(l).lower()]      # produto com PDF de muitas pecas: so o do mesmo codigo
    return [[nome_pdf(l), l] for l in out]
def _faixa_am(nome_arquivo):
    """am-3654 motor curve -> (3654, 3654); am-3654-to-56 / am-3651 to am-3656 -> (3654, 3656); sem codigo -> None"""
    m = re.match(r"am-(\d+)[a-z]?(?:(?:-to-|\s+to\s+(?:am-)?)(\d+))?", nome_arquivo, re.I)
    if not m: return None
    a, b = m.group(1), m.group(2) or m.group(1)
    if len(b) < len(a): b = a[:len(a) - len(b)] + b
    return int(a), int(b)
def _so_do_codigo(r, lst):
    """AndyMark: a pagina da loja traz as curvas dos outros motores da serie; se ha PDF do proprio codigo, os de outro codigo saem"""
    m = re.match(r"am-(\d+)", r["n"], re.I)
    if not m: return lst
    n = int(m.group(1))
    fx = [_faixa_am(urllib.parse.unquote(u.split("?")[0].rsplit("/", 1)[-1])) for _, u in lst]
    if not any(f and f[0] == f[1] == n for f in fx): return lst
    return [x for x, f in zip(lst, fx) if not f or f[0] <= n <= f[1]]
for r in rows:
    lst = list(_pdfs.get(r["_k"], []))
    x = r.get("_x") or _prod_do_step.get(r["_k"])
    if x and not r.get("x"): lst += _pdfs_loja(x, r)
    vistos, fim = set(), []
    for n, u in lst:                                  # sem repetir o mesmo arquivo (REV aparece na pagina da REV e na da stemOS)
        k = urllib.parse.unquote(u.split("?")[0].rsplit("/", 1)[-1]).replace("+", " ").lower()
        if k not in vistos: vistos.add(k); fim.append([n, u])
    fim = _so_do_codigo(r, fim)
    if fim: r["pdf"] = [[n, u.replace("#", "%23")] for n, u in fim]   # "#" no nome do arquivo (AndyMark "#35 Chain...") cortava o link
    r.pop("_k", None); r.pop("_x", None)
print("pecas com PDF:", sum(1 for r in rows if "pdf" in r))
# ---- goBILDA: desenhos com as medidas (imagens "Schematic" / "View Sheet" da pagina do produto; buscar_desenhos.py) -> "ds" = [[rotulo, url], ...] ----
_gimg = json.load(open("gobilda_imagens.json", encoding="utf-8")) if os.path.exists("gobilda_imagens.json") else {}
_TIPO_DES = [(re.compile(r"view.?sheet", re.I), "Folha de vistas"), (re.compile(r"schematic", re.I), "Desenho com medidas")]
for r in rows:
    if r.get("m") != "goBILDA" or r.get("x"): continue
    cod = _cod_tit(r["n"])[0]
    lst = []
    for alt, u in _gimg.get(r.get("u") or "", {}).get("imgs", []):
        t = alt + " " + urllib.parse.unquote(u.split("?")[0].rsplit("/", 1)[-1])
        rot = next((n for rx, n in _TIPO_DES if rx.search(t)), None)
        if not rot: continue
        cods = set(re.findall(r"\d{4}-\d{4}-\d{4}", t))
        if cods and cod not in cods: continue         # desenho de outra variacao da mesma pagina
        if u not in [x[1] for x in lst]: lst.append([rot, u])
    if lst: r["ds"] = lst
print("pecas com desenho:", sum(1 for r in rows if "ds" in r))
# ---- familias: variacoes do mesmo produto (18T/20T/22T, 440mm/408mm...) viram um cartao so (ver familias.py e dados/familias_nomes.json) ----
import familias
_fam = familias.agrupar([r for r in rows if not r.get("ns")], {id(r): r["_sn"] for r in rows if "_sn" in r})      # sem STEP nao entra em familia (a lista de variacoes e para baixar)
_ids = {}
for r in rows:
    f = _fam.get(id(r))
    if f:
        r["fa"] = _ids.setdefault(f[0], "f%d" % (len(_ids) + 1)); r["ft"] = f[1]; r["vl"] = f[2]; r["vo"] = f[3]
        if f[4]: r["fc"] = f[4]                                   # atributos iguais em toda a familia (etiquetas do cartao)
        r["va"] = f[5] or [["Variação", f[2]]]                    # o que muda nesta peca, cada coisa no seu lugar
    r.pop("_sn", None)
print("familias:", len(_ids), "| pecas em familias:", sum(1 for r in rows if "fa" in r))
# ---- pecas avulsas (fora de familia): titulo e atributos escritos a mao em dados/avulsas_nomes.json ----
# chave = nome completo da linha ("n") ou o codigo, quando so uma linha tem esse codigo; campos: titulo, medida, eixo, material, lado, outros, nomes
_av = json.load(open("avulsas_nomes.json", encoding="utf-8")) if os.path.exists("avulsas_nomes.json") else {}
_ncod = {}
for r in rows: _ncod[_cod_tit(r["n"])[0]] = _ncod.get(_cod_tit(r["n"])[0], 0) + 1
_usadas = set()
for r in rows:
    cod = _cod_tit(r["n"])[0]
    k = r["n"] if r["n"] in _av else (cod if cod in _av and _ncod[cod] == 1 else None)
    if not k: continue
    _usadas.add(k)
    if "fa" in r: print("AVISO avulsas_nomes.json: esta peca esta numa familia:", k); continue
    a = _av[k]
    r["dn"] = a["titulo"]
    at = [[a.get("nomes", {}).get(c, nome), a[c]] for c, nome in familias.CATEGORIAS if a.get(c)]
    if at: r["fc"] = at
for k in _av:
    if k not in _usadas: print("AVISO avulsas_nomes.json: chave sem peca:", k)
print("avulsas com nome a mao:", len(_usadas))
rows.sort(key=lambda r: (r["p"].lower(), r["n"].lower()))
cats = sorted({"/".join(r["p"].split("/")[:2]) for r in rows})
print("removidas (kits/robos):", excl)
print("entradas:", len(rows), "| com foto:", sum(1 for r in rows if r["i"]), "| categorias:", len(cats))

data = json.dumps({"rows": rows, "cats": cats, "mfrs": sorted({r["m"] for r in rows}), "tipos": sorted({r["g"] for r in rows}, key=lambda t: (t == "Outros", t))}, ensure_ascii=False).replace("</", "<\\/")

page = """<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Catálogo FTC_CAD</title>
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='14' fill='%237c3aed'/%3E%3Ctext x='32' y='47' font-family='Segoe UI,Arial,sans-serif' font-weight='700' font-size='44' text-anchor='middle' fill='white'%3EF%3C/text%3E%3C/svg%3E">
<style>
:root{color-scheme:dark;--bg:#130e22;--bg2:#1a1330;--card:#1e1637;--ink:#eee9fa;--mute:#a79dc8;--line:#33285a;--acc:#b692f6;--accbg:#2c2050;--btn:#7c3aed;--shop:#8af0ac;--shopbg:#1a3a2a;--img:#fff;
 --btnink:#fff;--btnsub:#e6dcff;--hi:#fff;--hdr:#21163f;--ph:#8479ab;--scr:#3a2d68;--chip:#e6dcff;--bd2:#4a3a80;--bd3:#5b4a8f;--hov:#3a2a6a;--dlno:#d6c2ff;--dlnobd:#5b3fa0;--eqbg:#2a1f4d;--okbd:#2c5a42;
 --rm:#ff9db0;--rmbd:#5a2a3a;--rmhv:#4a1f2e;--rmhvk:#ffc2cf;--exbg:#1e2a4d;--exk:#a9c4ff;--pdk:#ffd9a8;--pdbg:#3a2615;--pdbd:#6b4620;--pdhv:#4d3219;--ovl:rgba(8,5,18,.72);
 --fonte:system-ui,"Segoe UI",Roboto,sans-serif}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.45 var(--fonte)}
header{background:linear-gradient(180deg,var(--hdr) 0%,var(--bg2) 100%);border-bottom:1px solid var(--line);padding:12px 16px 10px}
@media (min-width:700px){header{position:sticky;top:0;z-index:5}}
.top{display:flex;gap:12px;align-items:center;flex-wrap:wrap}
#tsBadge{font:inherit;font-size:11.5px;font-weight:700;color:var(--pdk);background:var(--pdbg);border:1px solid var(--pdbd);border-radius:6px;padding:2px 8px;cursor:pointer;white-space:nowrap;max-width:220px;overflow:hidden;text-overflow:ellipsis}
.ts-l{display:flex;flex-direction:column;gap:6px}
.ts-r{display:flex;flex-direction:column;gap:2px;text-align:left;font:inherit;color:var(--ink);background:var(--bg);border:1px solid var(--line);border-radius:9px;padding:8px 12px;cursor:pointer}
.ts-r:hover{border-color:var(--ink)}
.ts-r.on{border-color:var(--acc);box-shadow:0 0 0 1px var(--acc)}
.ts-r small{color:var(--mute);font-size:12px}
.ts-f{display:flex;gap:6px}
.ts-f input{flex:1;min-width:0;font:inherit;font-size:13px;color:var(--ink);background:var(--bg);border:1px solid var(--line);border-radius:7px;padding:5px 9px}
h1{font-size:16px;margin:0;font-weight:650;white-space:nowrap;color:var(--hi)}
#count{color:var(--mute);font-size:13px;margin-left:auto;white-space:nowrap}
input[type=search],select{height:36px;padding:0 10px;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--ink);font:inherit;font-size:13px}
input[type=search]{flex:1 1 280px;min-width:0}
input[type=search]::placeholder{color:var(--ph)}
input[type=checkbox]{accent-color:var(--btn)}
:focus-visible{outline:2px solid var(--acc);outline-offset:1px}
.filters{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:8px}
.filters select{flex:0 1 auto;max-width:100%}
label{display:flex;gap:6px;align-items:center;color:var(--mute);white-space:nowrap;font-size:13px}
#tabs{display:flex;gap:6px;overflow-x:auto;padding:10px 0 4px;scrollbar-width:thin;scrollbar-color:var(--scr) transparent}
.tab{flex:0 0 auto;border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:999px;padding:4px 12px;cursor:pointer;font:inherit;font-size:13px;white-space:nowrap}
.tab:hover{border-color:var(--acc)}
.tab small{color:var(--mute);margin-left:5px;font-size:12px}
.tab.on{background:var(--btn);border-color:var(--btn);color:var(--btnink)}
.tab.on small{color:var(--btnsub)}
main{padding:16px;display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:12px}
@media (max-width:520px){.filters select{flex:1 1 140px}main{grid-template-columns:repeat(2,1fr);gap:8px;padding:10px}}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;overflow:hidden;cursor:pointer;display:flex;flex-direction:column;transition:border-color .12s,box-shadow .12s,transform .12s}
.card:hover,.card:focus-visible{border-color:var(--btn);box-shadow:0 4px 18px color-mix(in srgb,var(--btn) 30%,transparent);transform:translateY(-1px)}
.ph{aspect-ratio:4/3;display:flex;align-items:center;justify-content:center;background:var(--img);border-bottom:1px solid var(--line)}
.ph img{width:100%;height:100%;object-fit:contain;padding:8px}
.ph.none{color:#8b8aa0;font-size:12px}
.b{padding:10px 12px 11px;display:flex;flex-direction:column;gap:2px;flex:1}
.code{font:600 12px/1.3 ui-monospace,SFMono-Regular,Consolas,monospace;color:var(--acc);word-break:break-all}
.name{font-size:13.5px;font-weight:500;line-height:1.35;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden;min-height:3.9em}
.path{color:var(--mute);font-size:12px;margin-top:4px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.meta{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-top:auto;padding-top:8px;color:var(--mute);font-size:12px}
.meta .sz{margin-left:auto}
#add{background:var(--btn);color:var(--btnink);text-decoration:none;border-radius:8px;padding:6px 12px;font-size:13px;font-weight:600;white-space:nowrap}
#add:hover{filter:brightness(1.15)}
.tag{background:var(--accbg);color:var(--acc);border-radius:6px;padding:1px 7px;font-size:11.5px;font-weight:600}
.dl{font-size:11.5px;border-radius:6px;padding:1px 7px;font-weight:600}
.dl.ok{color:var(--shop);border:1px solid var(--okbd)}
.dl.no{color:var(--dlno);border:1px solid var(--dlnobd)}
.rm{margin-left:4px;font-size:11.5px;color:var(--rm);text-decoration:none;border:1px solid var(--rmbd);border-radius:6px;padding:1px 8px}
.rm:hover{background:var(--rmhv);color:var(--rmhvk)}
.ed{margin-left:4px;font-size:11.5px;color:var(--acc);text-decoration:none;border:1px solid var(--bd2);border-radius:6px;padding:1px 8px}
.ed:hover{background:var(--accbg);color:var(--hi)}
.es{margin-left:4px;font:inherit;font-size:11.5px;border-radius:6px;padding:1px 8px;cursor:pointer;background:transparent;color:var(--mute);border:1px dashed var(--bd3)}
.es:hover{border-color:var(--acc);color:var(--ink)}
.es.on{background:var(--shopbg);color:var(--shop);border:1px solid var(--okbd)}
.tag.eq{background:var(--eqbg);color:var(--dlno)}
.tag.shop{background:var(--shopbg);color:var(--shop)}
#more{display:block;margin:4px auto 28px;padding:9px 20px;border-radius:8px;border:1px solid var(--line);background:var(--card);color:var(--ink);cursor:pointer;font:inherit}
#more[hidden]{display:none}
#more:hover{border-color:var(--btn)}
#toast{position:fixed;bottom:16px;left:50%;transform:translateX(-50%);background:var(--btn);color:var(--btnink);padding:8px 14px;border-radius:8px;opacity:0;transition:.2s;pointer-events:none;max-width:90vw}
#toast.on{opacity:.97}
.empty{grid-column:1/-1;color:var(--mute);text-align:center;padding:48px 16px}
[hidden]{display:none!important}
.card.fam .name{min-height:0;margin-bottom:2px}
.card.fam{box-shadow:5px 5px 0 -1px var(--card),5px 5px 0 0 var(--line)}
.card.fam:hover,.card.fam:focus-visible{box-shadow:5px 5px 0 -1px var(--card),5px 5px 0 0 var(--btn),0 4px 18px color-mix(in srgb,var(--btn) 30%,transparent)}
.chips{display:flex;flex-wrap:wrap;gap:4px;margin-top:5px}
.chip{font-size:11.5px;line-height:1.3;background:var(--accbg);color:var(--chip);border-radius:5px;padding:1px 6px;white-space:nowrap;max-width:100%;overflow:hidden;text-overflow:ellipsis}
.chip.more{background:transparent;border:1px dashed var(--line);color:var(--mute)}
.fl .vl{font-weight:600;flex:0 1 auto;max-width:46%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.fl .cd{font:12px ui-monospace,SFMono-Regular,Consolas,monospace;color:var(--mute);flex:1 1 auto;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#dlg .box.fam{max-width:700px}
.at{display:inline-block;font-size:11.5px;line-height:1.35;background:var(--accbg);color:var(--chip);border-radius:5px;padding:1px 6px;margin:0 4px 4px 0;max-width:100%;box-sizing:border-box;overflow-wrap:break-word}
.at i,.vs i{font-style:normal;color:var(--mute)}
.at.com{background:transparent;border:1px solid var(--line);color:var(--ink)}
.vs{font-size:12px;color:var(--ink);margin-top:2px;overflow-wrap:break-word}
.fl .ats{flex:1 1 220px;min-width:0}
.views{display:flex;gap:4px;background:var(--bg);border:1px solid var(--line);border-radius:10px;padding:3px}
.vw{border:0;background:transparent;color:var(--mute);font:inherit;font-size:13px;font-weight:600;border-radius:8px;padding:5px 12px;cursor:pointer;white-space:nowrap}
.vw:hover{color:var(--ink)}
.vw.on{background:var(--btn);color:var(--btnink)}
.vw small{margin-left:5px;font-size:12px;opacity:.8}
.tag.ex{background:var(--exbg);color:var(--exk)}
.tag.n{background:transparent;border:1px solid var(--line);color:var(--mute)}
.tag.ns{background:transparent;border:1px dashed var(--line);color:var(--mute)}
#dlg{position:fixed;inset:0;background:var(--ovl);display:flex;align-items:center;justify-content:center;padding:16px;z-index:20}
#dlg .box{background:var(--card);border:1px solid var(--line);border-radius:14px;max-width:560px;width:100%;max-height:85vh;display:flex;flex-direction:column;overflow:hidden}
#dlg h2{font-size:15px;margin:0;padding:14px 16px 4px;color:var(--hi)}
#dlg .sub{padding:0 16px 10px;color:var(--mute);font-size:12.5px}
#dlg .files{overflow:auto;padding:0 8px;border-top:1px solid var(--line)}
.fl{display:flex;flex-wrap:wrap;gap:6px 8px;align-items:center;padding:8px;border-bottom:1px solid var(--line)}
@media (max-width:520px){.fl .cd{flex:1 1 100%;order:5}.fl .btn2{margin-left:auto}}
.fl .fn{flex:1 1 auto;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.fl .fz{color:var(--mute);font-size:12px;white-space:nowrap}
.fl .pq{font-weight:700;color:var(--acc);min-width:2.4em;text-align:right;font-variant-numeric:tabular-nums}
.fl .pn{font-weight:600;flex:0 1 auto;max-width:40%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.fl .fn.arq{color:var(--mute);font-size:12.5px}
.eqpasta{grid-column:1/-1;display:flex;align-items:center;gap:8px;flex-wrap:wrap;font-size:12.5px;color:var(--mute)}
.eqp-c{color:var(--ink);word-break:break-all}
.eqerr{grid-column:1/-1;background:var(--rmhv);border:1px solid var(--rmbd);color:var(--ink);border-radius:10px;padding:10px 14px;font-size:13px}
.eqerr b{color:var(--rm)}
.eqerr li{margin:3px 0;word-break:break-word}
.fsec{padding:10px 8px 2px;font-size:12px;font-weight:600;color:var(--mute)}
.btn2{font:inherit;font-size:12px;color:var(--ink);background:var(--accbg);border:1px solid var(--bd2);border-radius:6px;padding:3px 9px;cursor:pointer;text-decoration:none;white-space:nowrap}
.btn2:hover{background:var(--hov)}
.pdf{font:inherit;font-size:11px;font-weight:600;color:var(--pdk);background:var(--pdbg);border:1px solid var(--pdbd);border-radius:5px;padding:1px 7px;cursor:pointer;text-decoration:none;white-space:nowrap}
.pdf:hover{background:var(--pdhv)}
.fl .pdf{font-size:12px;padding:3px 9px;border-radius:6px}
#dlg .foot{display:flex;gap:8px;flex-wrap:wrap;justify-content:flex-end;padding:12px 16px;border-top:1px solid var(--line)}
/* ---- fundo personalizado: imagem ou video atras do catalogo, como o Fundo do Design System Jonnas (sem som)
   midia cobrindo tudo -> pelicula da cor do tema -> paineis que deixam ver o fundo, com desfoque de 12 px ---- */
html{background:var(--bg)}
:root{--op-cam:.5;--op-pai:.65}
#fundoApp{position:fixed;inset:0;z-index:-1;display:none;overflow:hidden;pointer-events:none}
body.com-fundo{background:transparent}
body.com-fundo #fundoApp{display:block}
.fa-midia>img,.fa-midia>video,.fa-midia>canvas,.fz-prev .pv-m>*{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.fa-pel,.fz-prev .pv-p{position:absolute;inset:0;background:var(--bg);opacity:var(--op-cam)}
body.com-fundo header,body.com-fundo #dlg .box{background:color-mix(in srgb,var(--bg2) calc(var(--op-pai)*100%),transparent);backdrop-filter:blur(12px)}
body.com-fundo .card,body.com-fundo .tab:not(.on),body.com-fundo #more{background:color-mix(in srgb,var(--card) calc(var(--op-pai)*100%),transparent)}
body.com-fundo .card.fam{box-shadow:5px 5px 0 -1px color-mix(in srgb,var(--card) calc(var(--op-pai)*100%),transparent),5px 5px 0 0 var(--line)}
body.com-fundo .card.fam:hover,body.com-fundo .card.fam:focus-visible{box-shadow:5px 5px 0 -1px color-mix(in srgb,var(--card) calc(var(--op-pai)*100%),transparent),5px 5px 0 0 var(--btn),0 4px 18px color-mix(in srgb,var(--btn) 30%,transparent)}
body.sem-mov *,body.sem-mov *::before,body.sem-mov *::after{animation:none!important;transition:none!important}
body.sem-mov .card:hover,body.sem-mov .card:focus-visible{transform:none}
#fundoBtn{font:inherit;font-size:13px;color:var(--ink);background:var(--accbg);border:1px solid var(--bd2);border-radius:8px;padding:6px 12px;cursor:pointer;white-space:nowrap}
#fundoBtn:hover{background:var(--hov)}
#dlg .box.fundo{max-width:620px}
.fz-corpo{overflow:auto;padding:4px 16px 14px;border-top:1px solid var(--line)}
.fz-sec{font-size:10.5px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--mute);margin:18px 0 2px}
.fz-l{display:flex;gap:12px;align-items:center;justify-content:space-between;padding:11px 0;border-top:1px solid var(--line)}
.fz-sec+.fz-l{border-top:none}
.fz-l.alto{flex-direction:column;align-items:stretch}
.fz-l b{font-weight:600;font-size:13.5px}
.fz-l small{display:block;color:var(--mute);font-size:12px;margin-top:2px}
.fz-ct{display:flex;align-items:center;gap:10px;flex:0 0 auto}
.fz-prev{position:relative;width:100%;max-width:440px;aspect-ratio:440/230;border-radius:10px;overflow:hidden;border:1px solid var(--line);background:var(--bg);margin:12px 0 6px;
 --pa:color-mix(in srgb,var(--bg2) calc(var(--op-pai)*100%),transparent);--ca:color-mix(in srgb,var(--card) calc(var(--op-pai)*100%),transparent)}
.fz-prev .pv-h{position:absolute;left:0;right:0;top:0;height:17%;background:var(--pa);backdrop-filter:blur(6px);border-bottom:1px solid var(--line)}
.fz-prev .pv-c{position:absolute;top:27%;width:19%;height:60%;border-radius:6px;background:var(--ca);border:1px solid var(--line)}
.fz-prev .pv-c::before{content:'';position:absolute;left:0;right:0;top:0;height:46%;background:var(--img);border-radius:5px 5px 0 0}
.fz-gal{display:flex;flex-wrap:wrap;gap:12px}
.fz-tile{position:relative;width:126px;display:flex;flex-direction:column;gap:6px;cursor:pointer;font-size:12.5px;color:var(--mute)}
.fz-tile:hover,.fz-tile.on{color:var(--ink)}
.fz-th{position:relative;height:72px;border-radius:8px;overflow:hidden;border:1px solid var(--line);background:var(--bg2);display:grid;place-items:center;color:var(--mute);font-size:22px}
.fz-th>img,.fz-th>video,.fz-th>canvas{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.fz-th.nada{background-color:var(--bg);background-image:radial-gradient(var(--line) 1px,transparent 1px);background-size:9px 9px}
.fz-tile.on .fz-th{box-shadow:0 0 0 2px var(--acc);border-color:transparent}
.fz-tile.add .fz-th{border-style:dashed;background:transparent}
.fz-tile.add:hover .fz-th{color:var(--ink);border-color:var(--acc)}
.fz-tn{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.fz-vid{position:absolute;left:6px;bottom:5px;font-size:10.5px;font-weight:600;color:#fff;background:#0009;border-radius:4px;padding:1px 5px;line-height:1.4}
.fz-tira{position:absolute;right:4px;top:4px;width:22px;height:22px;border-radius:50%;border:0;background:#000b;color:#fff;cursor:pointer;font-size:15px;line-height:20px;padding:0;opacity:0}
.fz-tile:hover .fz-tira,.fz-tira:focus-visible{opacity:1}
.fz-foco{display:grid;grid-template-columns:repeat(3,20px);grid-template-rows:repeat(3,13px);gap:3px;padding:4px;border:1px solid var(--line);border-radius:6px}
.fz-foco button{border:0;padding:0;border-radius:2px;background:var(--accbg);cursor:pointer}
.fz-foco button:hover{background:var(--bd2)}
.fz-foco button.on{background:var(--acc)}
.fz-rng{width:200px;accent-color:var(--btn);cursor:pointer}
.fz-val{width:40px;text-align:right;font-size:12.5px;color:var(--mute);font-variant-numeric:tabular-nums}
.fz-seg{display:flex;border:1px solid var(--line);border-radius:7px;overflow:hidden}
.fz-seg button{font:inherit;font-size:12.5px;padding:5px 12px;border:0;background:transparent;color:var(--mute);cursor:pointer}
.fz-seg button.on{background:var(--accbg);color:var(--ink)}
.fz-sw{position:relative;width:38px;height:22px;border-radius:11px;border:1px solid var(--line);background:var(--bg);cursor:pointer;padding:0;flex:0 0 auto}
.fz-sw::after{content:'';position:absolute;left:3px;top:3px;width:14px;height:14px;border-radius:50%;background:var(--mute);transition:left .12s}
.fz-sw.on{background:var(--btn);border-color:var(--btn)}
.fz-sw.on::after{left:19px;background:var(--btnink)}
@media (max-width:520px){.fz-l{flex-direction:column;align-items:stretch}.fz-rng{flex:1;width:auto}}
.fz-abas{display:flex;gap:4px;margin:0 16px 10px;background:var(--bg);border:1px solid var(--line);border-radius:10px;padding:3px;align-self:flex-start}
.fz-abas button{border:0;background:transparent;color:var(--mute);font:inherit;font-size:13px;font-weight:600;border-radius:8px;padding:5px 14px;cursor:pointer}
.fz-abas button:hover{color:var(--ink)}
.fz-abas button.on{background:var(--btn);color:var(--btnink)}
.tm,.tm-meio{position:absolute;inset:0;display:block}
.tm i{position:absolute;left:0;right:0;top:0;height:22%;border-bottom:1px solid}
.tm b{position:absolute;top:36%;width:26%;height:50%;border-radius:4px;border:1px solid}
.tm u{position:absolute;right:7%;top:6%;width:18%;height:10%;border-radius:3px}
.tm-meio .tm+.tm{clip-path:polygon(100% 0,100% 100%,0 100%)}
.ap-cores{display:flex;flex-wrap:wrap;gap:10px;align-items:center}
.ap-cor{position:relative;width:30px;height:30px;border-radius:50%;border:2px solid var(--line);padding:0;cursor:pointer;flex:0 0 auto;display:block}
.ap-cor:hover{border-color:var(--ink)}
.ap-cor.on{box-shadow:0 0 0 2px var(--bg2),0 0 0 4px var(--acc);border-color:transparent}
.ap-cor input{position:absolute;inset:0;width:100%;height:100%;opacity:0;cursor:pointer;border:0;padding:0}
.ap-perso:not(.on) input{pointer-events:none}
.fz-est{font-size:12px;color:var(--mute);min-height:1.2em;margin:2px 0 6px}
.ap-perso::after{content:'';position:absolute;inset:-2px;border-radius:50%;background:conic-gradient(red,#ff0,lime,cyan,blue,#f0f,red);-webkit-mask:radial-gradient(circle,transparent 9px,#000 10px);mask:radial-gradient(circle,transparent 9px,#000 10px);pointer-events:none}
.ap-fn{width:96px}
.ap-fn .fz-th{height:56px;font-size:24px;color:var(--ink)}
</style>
<script>
// ---- aparencia (tema, cor de destaque, fonte), como no Fluxo. Roda antes de desenhar a pagina para nao piscar na cor errada.
// Fica so neste computador (localStorage). O padrao (escuro + roxo + Segoe UI) e exatamente o visual de antes.
const AP0 = {tema: 'escuro', destaque: 'roxo', destPerso: '#ff7a59', fonte: 'segoe'};
const AP = Object.assign({}, AP0);
try { Object.assign(AP, JSON.parse(localStorage.getItem('ftccad-aparencia') || '{}')); } catch (e) {}
const salvaAp = () => { try { localStorage.setItem('ftccad-aparencia', JSON.stringify(AP)); } catch (e) {} };
// [id, nome, cor no tema escuro (texto/realce), cor do botao]
const DESTAQUES = [['roxo', 'Roxo', '#b692f6', '#7c3aed'], ['azul', 'Azul', '#5b9cff', '#2f6fe0'], ['agua', 'Verde-água', '#3bb8c4', '#0d8590'], ['verde', 'Verde', '#3fbf7f', '#1a8f58'], ['rosa', 'Rosa', '#e86fb0', '#bd3a82'], ['laranja', 'Laranja', '#ec8f45', '#b95c10']];
const FONTES = [['segoe', 'Segoe UI', 'system-ui,"Segoe UI",Roboto,sans-serif'], ['calibri', 'Calibri', 'Calibri,"Segoe UI",sans-serif'], ['verdana', 'Verdana', 'Verdana,"Segoe UI",sans-serif'], ['georgia', 'Georgia', 'Georgia,"Segoe UI",serif']];
// cores que seguem o destaque (o tom gira junto com a cor escolhida): [escuro, claro]
const TOK_COR = {bg: ['#130e22', '#f5f3fa'], bg2: ['#1a1330', '#ffffff'], card: ['#1e1637', '#ffffff'], ink: ['#eee9fa', '#1c1630'], mute: ['#a79dc8', '#61597c'], line: ['#33285a', '#ddd6ec'],
  accbg: ['#2c2050', '#efe9fb'], hdr: ['#21163f', '#f0ebfa'], ph: ['#8479ab', '#948cad'], scr: ['#3a2d68', '#cdc3e6'], chip: ['#e6dcff', '#4a2d8f'], bd2: ['#4a3a80', '#cbbfec'],
  bd3: ['#5b4a8f', '#b3a6d6'], hov: ['#3a2a6a', '#e2d9f7'], dlno: ['#d6c2ff', '#5b2bb5'], dlnobd: ['#5b3fa0', '#c4b2ee'], eqbg: ['#2a1f4d', '#e8e0fa'], hi: ['#ffffff', '#1c1630']};
// cores com sentido proprio (no PC, remover, PDF, extensao): so mudam com o tema
const TOK_FIX = {shop: ['#8af0ac', '#18794a'], shopbg: ['#1a3a2a', '#e0f4e8'], okbd: ['#2c5a42', '#a6d9bb'], rm: ['#ff9db0', '#b4234a'], rmbd: ['#5a2a3a', '#efb8c6'], rmhv: ['#4a1f2e', '#fde9ee'],
  rmhvk: ['#ffc2cf', '#8f1638'], exbg: ['#1e2a4d', '#e1e9fb'], exk: ['#a9c4ff', '#1f4fa8'], pdk: ['#ffd9a8', '#8a4a06'], pdbg: ['#3a2615', '#fdf0e0'], pdbd: ['#6b4620', '#e8c49c'],
  pdhv: ['#4d3219', '#fae2c4'], ovl: ['rgba(8,5,18,.72)', 'rgba(40,30,70,.38)']};
const hx = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
const hxs = c => '#' + c.map(v => Math.round(Math.max(0, Math.min(255, v))).toString(16).padStart(2, '0')).join('');
const mixC = (a, b, t) => { const x = hx(a), y = hx(b); return hxs(x.map((v, i) => v + (y[i] - v) * t)); };
const lum = h => { const c = hx(h).map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }); return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]; };
function hsl(h){ const [r, g, b] = hx(h).map(v => v / 255), mx = Math.max(r, g, b), mn = Math.min(r, g, b), l = (mx + mn) / 2, d = mx - mn; let H = 0, S = 0;
  if (d) { S = d / (1 - Math.abs(2 * l - 1)); H = mx === r ? ((g - b) / d) % 6 : mx === g ? (b - r) / d + 2 : (r - g) / d + 4; H *= 60; if (H < 0) H += 360; }
  return [H, S, l]; }
function deHsl(H, S, l){ const c = (1 - Math.abs(2 * l - 1)) * S, x = c * (1 - Math.abs((H / 60) % 2 - 1)), m = l - c / 2;
  const [r, g, b] = H < 60 ? [c, x, 0] : H < 120 ? [x, c, 0] : H < 180 ? [0, c, x] : H < 240 ? [0, x, c] : H < 300 ? [x, 0, c] : [c, 0, x];
  return hxs([r + m, g + m, b + m].map(v => v * 255)); }
const corOk = c => /^#[0-9a-f]{6}$/i.test(c || '');
const temaClaro = matchMedia('(prefers-color-scheme: light)');
// "sistema" = Automatico: o tema em que o texto fica legivel sobre o fundo; se os dois ficam, o do Windows.
// AP.autoTema guarda a ultima medida ('claro' | 'escuro' | 'windows') para abrir sem piscar.
const claroDe = t => t === 'claro' || (t === 'sistema' && (AP.autoTema === 'claro' || (AP.autoTema !== 'escuro' && temaClaro.matches)));
function aplicaAparencia(){
  const claro = claroDe(AP.tema), s = document.documentElement.style, i = claro ? 1 : 0, d = DESTAQUES.find(x => x[0] === AP.destaque);
  let btn, acc;
  if (d) { btn = d[3]; acc = claro ? (d[0] === 'roxo' ? '#6d28d9' : mixC(btn, '#000000', 0.12)) : d[2]; }
  else { btn = corOk(AP.destPerso) ? AP.destPerso : AP0.destPerso; acc = claro ? mixC(btn, '#000000', 0.2) : mixC(btn, '#ffffff', 0.35); }
  const roxo = !!d && d[0] === 'roxo', h0 = hsl('#7c3aed'), h1 = hsl(btn), dh = h1[0] - h0[0], fs = Math.min(1, h1[1] / h0[1]);
  for (const k in TOK_COR) { let v = TOK_COR[k][i]; if (!roxo) { const c = hsl(v); v = deHsl((c[0] + dh + 360) % 360, c[1] * fs, c[2]); } s.setProperty('--' + k, v); }
  for (const k in TOK_FIX) s.setProperty('--' + k, TOK_FIX[k][i]);
  const ink = lum(btn) > 0.45 ? '#14101f' : '#ffffff';
  s.setProperty('--btn', btn); s.setProperty('--acc', acc); s.setProperty('--btnink', ink);
  s.setProperty('--btnsub', roxo && !claro ? '#e6dcff' : mixC(ink, btn, 0.15));
  s.colorScheme = claro ? 'light' : 'dark';
  const f = FONTES.find(x => x[0] === AP.fonte);
  s.setProperty('--fonte', f ? f[2] : '"ftcf-' + AP.fonte + '",' + FONTES[0][2]);
}
aplicaAparencia();
temaClaro.addEventListener('change', () => { if (AP.tema === 'sistema') { aplicaAparencia(); if (typeof fzAberto === 'function' && fzAberto()) fzAbre(); } });
</script>
</head>
<body>
<div id="fundoApp" aria-hidden="true"><div class="fa-midia" id="faMidia"></div><div class="fa-pel"></div></div>
<header>
  <div class="top">
    <h1>Catálogo FTC_CAD</h1>
    <button id="tsBadge" type="button" hidden title="Este computador está usando uma versão em teste. Clique para trocar.">teste</button>
    <nav class="views" id="views" aria-label="Visão"><button type="button" class="vw on" data-v="cat">Catálogo</button><button type="button" class="vw" data-v="eq">Peças da equipe<small id="eqcount"></small></button></nav>
    <input id="q" type="search" placeholder="Buscar por nome ou código (ex.: servo, 2101-0006, hub 8mm)" aria-label="Buscar" autofocus>
    <span id="count" aria-live="polite"></span>
    <button id="fundoBtn" type="button" title="Tema, cor, fonte e fundo do catálogo (fica só neste computador)">Personalizar</button>
    <a id="add" href="ftccad://adicionar" hidden title="Adicionar uma peça nova à pasta compartilhada da equipe">+ Adicionar peça</a>
  </div>
  <div class="filters">
    <select id="mfr" aria-label="Fabricante ou loja"></select>
    <select id="cat" aria-label="Categoria"></select>
    <select id="sz" aria-label="Tamanho do arquivo"><option value="0">qualquer tamanho</option><option value="5">até 5 MB</option><option value="20">até 20 MB</option></select>
    <select id="ft" hidden aria-label="Tipo de arquivo"></select>
    <label id="frcbox"><input id="frc" type="checkbox"> mostrar FRC</label>
    <label id="dlbox" hidden><input id="onlydl" type="checkbox"> só as que já estão no PC</label>
    <label id="estbox" hidden><input id="onlyest" type="checkbox"> só as disponíveis na equipe</label>
  </div>
  <div id="tabs" role="tablist" aria-label="Tipo de peça"></div>
</header>
<main id="grid"></main>
<button id="more" hidden>Mostrar mais</button>
<div id="toast"></div>
<div id="dlg" hidden></div>
<input id="fundoArq" type="file" accept="image/*,video/*" hidden>
<input id="fonteArq" type="file" accept=".ttf,.otf,.woff,.woff2" hidden>
<script>__ONDAS_JS__</script>
<script src="extras.js"></script>
<script src="teste.js"></script>
<script src="baixadas.js"></script>
<script src="estoque.js"></script>
<script id="data" type="application/json">__DATA__</script>
<script>
const D = JSON.parse(document.getElementById('data').textContent);
const $ = id => document.getElementById(id);
const BASE = {rows: D.rows.slice(), tipos: D.tipos.slice()};
const norm = s => s.toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g, '');
const mfrOk = (r, m) => !m || (m === 'stemOS' ? r.l : r.m === m);
// duas visoes: "cat" = catalogo (goBILDA, REV, WCP...) e "eq" = pecas da equipe (pasta compartilhada, varios arquivos de qualquer tipo)
let VIEW = 'cat';
const inView = r => VIEW === 'eq' ? !!r.x : !r.x;
const exts = r => r.ex && r.ex.length ? r.ex : ['STEP'];
const nf = r => (r.fs && r.fs.length) || 1;
const partesOf = r => r.pt || (r.fs || []).map(f => ({n: f.pn || f.n, q: f.pq || 1, f: f.n, e: f.e}));   // montagem: partes visiveis (n nome, q qtd, f arquivo, e extensao, d rotulo no STEP)
const pecasMt = r => partesOf(r).reduce((t, p) => t + (p.q || 1), 0);   // montagem: soma das quantidades
const npt = r => partesOf(r).length;
let EXJ = '';
function buildFilters(){   // fabricantes, categorias e tipos de arquivo so da visao atual
  const rows = D.rows.filter(inView), eq = VIEW === 'eq';
  const m0 = $('mfr').value, c0 = $('cat').value, f0 = $('ft').value;
  const uniq = a => Array.from(new Set(a)).sort();
  const mfrs = uniq(rows.map(r => r.m)), cats = uniq(rows.map(r => r.p.split('/').slice(0, 2).join('/'))), fts = uniq([].concat(...rows.map(exts)));
  const opts = (first, a) => '<option value="">' + first + '</option>' + a.map(c => `<option value="${esc(c)}">${esc(c)}</option>`).join('');
  $('mfr').innerHTML = opts(eq ? 'todos os grupos e fabricantes' : 'todos os fabricantes e lojas', eq ? mfrs : mfrs.concat(['stemOS']));
  $('cat').innerHTML = opts('todas as categorias', cats);
  $('ft').innerHTML = opts('todos os tipos de arquivo', fts);
  $('mfr').value = m0; $('cat').value = c0; $('ft').value = f0;
  ['mfr', 'cat', 'ft'].forEach(id => { if ($(id).selectedIndex < 0) $(id).value = ''; });
}
function chrome(){   // o que aparece em cada visao
  const eq = VIEW === 'eq';
  $('add').hidden = !eq; $('ft').hidden = !eq; $('frcbox').hidden = eq; $('dlbox').hidden = eq || !dlMode(); $('estbox').hidden = !estMode();
  $('q').placeholder = eq ? 'Buscar nas peças da equipe (nome, código, tipo de arquivo)' : 'Buscar por nome ou código (ex.: servo, 2101-0006, hub 8mm)';
}
function setView(v){ VIEW = v; TIPO = ''; document.querySelectorAll('.vw').forEach(b => b.classList.toggle('on', b.dataset.v === v)); buildFilters(); chrome(); filter(); }
const exSig = () => JSON.stringify([window.EXTRAS || [], window.EXTRAS_ERROS || [], window.EXTRAS_PASTA]);
function eqPasta(){   // qual pasta o app usa para as pecas da equipe (extras.js traz; app antigo nao manda e a linha nao aparece)
  const p = window.EXTRAS_PASTA;
  if (VIEW !== 'eq' || typeof p !== 'string') return '';
  return '<div class="eqpasta">Pasta da equipe: ' + (p ? '<span class="eqp-c" title="' + esc(p) + '">' + esc(p) + '</span>' : '<i>ainda não escolhida</i>') +
    ' <a class="btn2" href="ftccad://pasta" title="Escolher outra pasta (por exemplo uma pasta do Google Drive) e levar as peças para ela">' + (p ? 'Trocar pasta' : 'Escolher pasta') + '</a></div>';
}
function eqErros(){   // pecas da equipe que o app nao conseguiu ler (extras.js traz o motivo)
  const e = window.EXTRAS_ERROS || [];
  return VIEW === 'eq' && e.length ? '<div class="eqerr"><b>Não consegui ler ' + (e.length > 1 ? e.length + ' peças' : '1 peça') + ' da pasta da equipe:</b><ul>' + e.map(x => '<li>' + esc(x.n) + ': ' + esc(x.e) + '</li>').join('') + '</ul></div>' : '';
}
function mergeExtras(){
  const ex = window.EXTRAS || []; EXJ = exSig();
  D.rows = BASE.rows.concat(ex); D.tipos = BASE.tipos.slice();
  ex.forEach(e => { if (!D.tipos.includes(e.g)) D.tipos.splice(Math.max(0, D.tipos.length - 1), 0, e.g); });
  D.rows.forEach(r => { if (!r.k) r.k = norm(r.n + ' ' + r.p + ' ' + r.t + ' ' + r.g + ' ' + (r.dn || '') + ' ' + (r.vl || '') + ' ' + (r.ft || '') + ' ' + (r.x ? exts(r).join(' ') : '')); });
  $('eqcount').textContent = ex.length || '';
  buildFilters();
}
// pecas baixadas no PC (baixadas.js gerado pelo instalador); sem esse arquivo o catalogo age como antes
const DL = new Set();
const dlMode = () => Array.isArray(window.BAIXADAS);
const keyOf = r => (r.p + '/' + r.n).toLowerCase().replace(/\.(step|stp)$/, '');
const isDL = r => !r.ns && (r.x || !dlMode() || DL.has(keyOf(r)));
// estoque da equipe (estoque.js gerado pelo app a partir do estoque.json da pasta compartilhada): chave -> quantidade (0 = sem quantidade)
const EST = new Map();
const estMode = () => !!window.ESTOQUE && typeof window.ESTOQUE === 'object';
let ESTJ = '';
function loadEst(){ EST.clear(); const o = window.ESTOQUE || {}; Object.keys(o).forEach(k => EST.set(k, (o[k] && o[k].q) || 0)); ESTJ = JSON.stringify(window.ESTOQUE || null);
  chrome(); }
let DLJ = '';
function loadDL(){ DL.clear(); (window.BAIXADAS || []).forEach(x => DL.add(String(x).toLowerCase())); DLJ = JSON.stringify(window.BAIXADAS || null);
  chrome(); }
// ao voltar para a janela (depois de adicionar/remover/baixar uma peca), recarrega as listas sozinho
let _ex = 0;
function loadScript(src){ return new Promise(ok => { const sc = document.createElement('script'); sc.src = src + '?t=' + Date.now();
  sc.onload = () => { sc.remove(); ok(); }; sc.onerror = () => { sc.remove(); ok(); }; document.head.appendChild(sc); }); }
window.addEventListener('focus', async () => {
  if (Date.now() - _ex < 1500) return; _ex = Date.now();
  window.EXTRAS_ERROS = undefined; window.EXTRAS_PASTA = undefined;
  await Promise.all([loadScript('extras.js'), loadScript('baixadas.js'), loadScript('estoque.js'), loadScript('teste.js')]);
  tsBadge();
  let mudou = false;
  if (exSig() !== EXJ) { mergeExtras(); mudou = true; }
  if (JSON.stringify(window.BAIXADAS || null) !== DLJ) { loadDL(); mudou = true; }
  if (JSON.stringify(window.ESTOQUE || null) !== ESTJ) { loadEst(); mudou = true; }
  if (mudou) filter();
});
const PAGE = 200; let shown = PAGE, list = [];
let TIPO = '';
let CARDS = [];
let FAM = null;
function buildTabs(){
  const cnt = {}; D.rows.forEach(r => { if (inView(r) && (frcOn() || !r.f) && mfrOk(r, $('mfr').value)) cnt[r.g] = (cnt[r.g] || 0) + 1; });
  if (TIPO && !cnt[TIPO]) { TIPO = ''; filter(); return; }
  const total = Object.values(cnt).reduce((a, b) => a + b, 0);
  $('tabs').innerHTML = [['', 'Todos', total]].concat(D.tipos.filter(t => cnt[t]).map(t => [t, t, cnt[t]]))
    .map(([v, n, c]) => `<button class="tab ${v === TIPO ? 'on' : ''}" role="tab" data-t="${v}">${n}<small>${c}</small></button>`).join('');
}
function frcOn(){ return $('frc').checked; }
$('tabs').addEventListener('click', ev => { const t = ev.target.closest('.tab'); if (!t) return; TIPO = t.dataset.t; filter(); });
function esc(s){return s.replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))}
function buildCards(){   // varias pecas da mesma familia (que passaram nos filtros) viram um cartao so; uma sozinha continua cartao normal
  const fam = new Map(), out = [];
  list.forEach(r => {
    if (!r.fa) { out.push({r: r}); return; }
    let c = fam.get(r.fa); if (!c) { c = {ft: r.ft, rows: []}; fam.set(r.fa, c); out.push(c); }
    c.rows.push(r);
  });
  out.forEach((c, k) => { if (c.rows && c.rows.length === 1) out[k] = {r: c.rows[0]}; else if (c.rows) c.rows.sort((a, b) => a.vo - b.vo); });
  CARDS = out;
}
function filter(){
  const terms = norm($('q').value).split(/\\s+/).filter(Boolean), cat = $('cat').value, mfr = $('mfr').value, tp = TIPO, frc = $('frc').checked, sz = +$('sz').value, ft = $('ft').value, eq = VIEW === 'eq';
  list = D.rows.filter(r => inView(r) && (frc || !r.f) && mfrOk(r, mfr) && (!tp || r.g === tp) && (!cat || r.p.startsWith(cat)) && (!ft || exts(r).includes(ft)) && (!sz || r.s <= sz) && (eq || !$('onlydl').checked || isDL(r)) && (!$('onlyest').checked || EST.has(keyOf(r))) && terms.every(t => r.k.includes(t)));
  shown = PAGE; buildCards(); buildTabs(); draw();
}
function split(n){ const m = n.match(/^(.+?) - (.+)$/); let code = m ? m[1] : '', t = m ? m[2] : n;
  t = t.replace(/ \[([^\]]+)\]$/, (s, x) => x === code ? '' : s); return [code, t]; }
function estChip(r, at){ const k = keyOf(r), has = EST.has(k), q = EST.get(k);
  return '<button type="button"' + (at ? ' ' + at : '') + ' class="es' + (has ? ' on' : '') + '" title="' + (has ? 'A equipe tem esta peça. Clique para mudar a quantidade ou tirar.' : 'Marcar como disponível na equipe') + '">'
    + (has ? '✓ disponível' + (q ? ' · ' + q : '') : '+ tenho') + '</button>'; }
// marcar/desmarcar como disponivel (quantidade opcional); mostra na hora e o app grava no estoque.json da pasta da equipe
function setEst(c){ if (!c) return; setEstRow(CARDS[+c.dataset.i].r); }
function setEstRow(r){
  const k = keyOf(r), has = EST.has(k), q = EST.get(k) || 0;
  const t = window.prompt(has ? 'Quantas a equipe tem? Deixe vazio para só marcar como disponível. Digite 0 para tirar da lista de disponíveis.'
                              : 'Marcar como disponível na equipe. Quantas a equipe tem? (pode deixar vazio)', has && q ? String(q) : '');
  if (t === null) return;
  const s = t.trim(), n = parseInt(s, 10);
  if (s !== '' && (!/^[0-9]+$/.test(s) || n > 999999)) { toast('Digite só números.'); return; }
  const tem = !(s !== '' && n === 0), qtd = tem && s !== '' ? n : 0;
  if (tem) EST.set(k, qtd); else EST.delete(k);
  if ($('onlyest').checked) filter(); else draw();
  toast(tem ? 'Marcada como disponível' + (qtd ? ' (' + qtd + ')' : '') + '. Salvando para a equipe...' : 'Tirada da lista de disponíveis. Salvando...');
  location.href = 'ftccad://estoque?arquivo=' + encodeURIComponent(k) + '&tem=' + (tem ? 1 : 0) + '&qtd=' + qtd;
}
// PDF (desenho, datasheet): um so vira link direto; varios abrem a lista
function pdfChip(r, at){ const l = r.pdf; if (!l || !l.length) return '';
  return l.length === 1 ? '<a class="pdf" href="' + esc(l[0][1]) + '" target="_blank" rel="noopener" title="Abrir ' + esc(l[0][0]) + ' (PDF)">PDF</a>'
    : '<button type="button" class="pdf pdfm"' + (at ? ' ' + at : '') + ' title="' + l.length + ' PDFs desta peça">PDF · ' + l.length + '</button>'; }
// desenho com as medidas (goBILDA: imagem da pagina do produto): um so vira link direto; varios abrem a lista
function desChip(r, at){ const l = r.ds; if (!l || !l.length) return '';
  return l.length === 1 ? '<a class="pdf" href="' + esc(l[0][1]) + '" target="_blank" rel="noopener" title="Abrir o ' + esc(l[0][0].toLowerCase()) + ' (imagem do site da goBILDA)">Desenho</a>'
    : '<button type="button" class="pdf pdfm" data-ds="1"' + (at ? ' ' + at : '') + ' title="' + l.length + ' desenhos desta peça">Desenho · ' + l.length + '</button>'; }
function showPdfs(r, volta, ds){
  PDFV = volta || null;
  const [code, title] = split(r.n), l = ds ? r.ds : r.pdf;
  $('dlg').innerHTML = '<div class="box" role="dialog" aria-label="' + (ds ? 'Desenhos' : 'PDFs') + '"><h2>' + esc(nomeDe(r, title)) + '</h2><div class="sub">' + (code ? esc(code) + ' · ' : '') + l.length + (ds ? ' desenhos (imagens do site da goBILDA, abrem no navegador)' : ' PDFs (abrem no navegador)') + '</div><div class="files">'
    + l.map(p => '<div class="fl"><span class="fn" title="' + esc(p[0]) + '">' + esc(p[0]) + '</span><a class="pdf" href="' + esc(p[1]) + '" target="_blank" rel="noopener">' + (ds ? 'abrir' : 'abrir PDF') + '</a></div>').join('')
    + '</div><div class="foot">' + (volta ? '<button type="button" class="btn2" data-back="1">Voltar</button>' : '') + '<button type="button" class="btn2" data-x="1">Fechar</button></div></div>';
  $('dlg').hidden = false;
}
let PDFV = null;
// titulo do cartao solto: peca de familia que ficou sozinha no filtro = titulo da familia (as etiquetas dizem a variacao); avulsa = nome escrito a mao (dn) ou o da loja
const nomeDe = (r, title) => r.fa ? r.ft : (r.dn || title);
function cardHtml(r, i){ const [code, title] = split(r.n), last = r.p.split('/').pop();
    return `<div class="card" data-i="${i}" tabindex="0" role="button" title="${r.ns ? 'A goBILDA não publica arquivo STEP desta peça. Clique para abrir a página do produto' : r.x && nf(r) > 1 ? 'Clique para ver os arquivos da peça' : 'Clique para copiar o caminho do arquivo'}">
      <div class="ph ${r.i ? '' : 'none'}">${r.i ? `<img loading="lazy" referrerpolicy="no-referrer" src="${esc(r.i)}" alt="">` : 'sem foto'}</div>
      <div class="b">${code ? `<div class="code">${esc(code)}</div>` : ''}<div class="name">${esc(nomeDe(r, title))}</div>
      ${r.fc || r.va ? '<div class="chips" style="display:block">' + atChips(r.fc || [], 'com') + atChips(r.va || []) + '</div>' : ''}
      <div class="path">${esc(r.m)} · ${esc(r.g === last ? r.p.split('/').slice(-2).join(' / ') : last)}</div>
      <div class="meta">${r.l ? '<span class="tag shop">stemOS</span>' : ''}${r.x ? '<span class="tag eq" title="Adicionada por ' + esc(r.b || 'alguém da equipe') + '">' + esc(r.gr || 'Equipe') + '</span>' + exts(r).map(e => '<span class="tag ex">' + esc(e) + '</span>').join('') + (r.mt ? '<span class="tag n" title="Montagem: ' + pecasMt(r) + ' peças no total">montagem · ' + npt(r) + (npt(r) > 1 ? ' partes' : ' parte') + '</span>' : nf(r) > 1 ? '<span class="tag n">' + nf(r) + ' arquivos</span>' : '') : ''}${r.f ? '<span class="tag">FRC</span>' : ''}${r.ns ? '<span class="tag ns" title="A goBILDA não publica arquivo STEP desta peça">sem STEP</span>' : dlMode() && !r.x ? (isDL(r) ? '<span class="dl ok" title="Este arquivo já está na sua pasta">no PC</span>' : '<span class="dl no" title="Clique no cartão para baixar só esta peça">baixar</span>') : ''}${pdfChip(r)}${desChip(r)}${r.x ? '<a class="ed" href="ftccad://editar?arquivo=' + encodeURIComponent(r.o || r.a) + '" title="Editar nome, tipo, foto etc. desta peça da equipe">editar</a>' : ''}${r.x ? '<a class="rm" href="ftccad://remover?arquivo=' + encodeURIComponent(r.o || r.a) + '" title="Remover esta peça da pasta da equipe">remover</a>' : ''}${estMode() ? estChip(r) : ''}<span class="sz">${r.s ? r.s + ' MB' : ''}</span></div></div>
    </div>`; }
const CATORD = ['Medida', 'Eixo/furo', 'Material/dureza', 'Lado/versão/posição', 'Pacote', 'Outros', 'Variação'];
const atChips = (pares, cls) => pares.map(p => '<span class="at ' + (cls || '') + '">' + (p[0] === 'Variação' ? '' : '<i>' + esc(p[0]) + '</i> ') + esc(p[1]) + '</span>').join('');
function varSummary(c){   // uma linha por categoria que muda: valores diferentes, na ordem das variacoes
  const todas = []; c.rows.forEach(r => (r.va || []).forEach(p => { if (!todas.includes(p[0])) todas.push(p[0]); }));
  const pos = k => { const j = CATORD.indexOf(k); return j < 0 ? CATORD.indexOf('Outros') + .5 : j; };      // nome proprio de categoria fica no lugar de "Outros"
  const cats = todas.sort((a, b) => pos(a) - pos(b));
  return cats.slice(0, 3).map(k => { const vals = []; c.rows.forEach(r => (r.va || []).forEach(p => { if (p[0] === k && !vals.includes(p[1])) vals.push(p[1]); }));
    return '<div class="vs">' + (k === 'Variação' ? '' : '<i>' + esc(k) + '</i> ') + vals.slice(0, 4).map(esc).join(' · ') + (vals.length > 4 ? ' · +' + (vals.length - 4) : '') + '</div>'; }).join('');
}
function famHtml(c, i){   // cartao de familia: titulo sem o numero, variacoes em etiquetas, clique abre a lista
  const r0 = c.rows[0], n = c.rows.length, last = r0.p.split('/').pop();
  const chips = atChips(r0.fc || [], 'com') + varSummary(c);
  const sz = c.rows.map(r => r.s).filter(x => x), lo = Math.min(...sz), hi = Math.max(...sz), dl = dlMode() ? c.rows.filter(isDL).length : -1;
  return `<div class="card fam" data-i="${i}" tabindex="0" role="button" title="Clique para ver as ${n} variações">
    <div class="ph ${r0.i ? '' : 'none'}">${r0.i ? `<img loading="lazy" referrerpolicy="no-referrer" src="${esc(r0.i)}" alt="">` : 'sem foto'}</div>
    <div class="b"><div class="code">${n} variações</div><div class="name">${esc(c.ft)}</div>
      <div class="chips" style="display:block">${chips}</div>
      <div class="path">${esc(r0.m)} · ${esc(r0.g === last ? r0.p.split('/').slice(-2).join(' / ') : last)}</div>
      <div class="meta">${c.rows.some(r => r.l) ? '<span class="tag shop">stemOS</span>' : ''}${c.rows.every(r => r.f) ? '<span class="tag">FRC</span>' : ''}${dl >= 0 ? '<span class="dl ' + (dl === n ? 'ok' : 'no') + '">' + dl + '/' + n + ' no PC</span>' : ''}<span class="sz">${sz.length ? (lo === hi ? lo : lo + '-' + hi) + ' MB' : ''}</span></div></div>
  </div>`;
}
function draw(){
  const part = CARDS.slice(0, shown);
  $('grid').innerHTML = eqPasta() + eqErros() + (part.length ? part.map((c, i) => c.rows ? famHtml(c, i) : cardHtml(c.r, i)).join('') : '<div class="empty">' + (VIEW === 'eq' && !D.rows.some(inView) ? 'Nenhuma peça da equipe ainda.<br>Use <b>+ Adicionar peça</b> para guardar arquivos (STEP, F3D, STL, PDF...) que ficam compartilhados com a equipe.' : 'Nenhuma peça encontrada. Tente outra palavra ou limpe os filtros.') + '</div>');
  $('count').textContent = list.length.toLocaleString('pt-BR') + ' peças';
  $('more').hidden = shown >= list.length;
  const on = document.querySelector('.tab.on'); if (on) on.scrollIntoView({inline:'nearest', block:'nearest'});
}
function baseDir(){
  try { const u = decodeURIComponent(location.href.split('?')[0].split('#')[0]);
    if (u.startsWith('file:///')) return u.slice(8, u.lastIndexOf('/') + 1).replace(/\//g, '\\\\'); } catch (e) {}
  return '';
}
function copyText(t){
  if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(t);
  return new Promise((ok, no) => { try { const a = document.createElement('textarea'); a.value = t; a.style.position = 'fixed'; a.style.opacity = '0';
    document.body.appendChild(a); a.select(); const r = document.execCommand('copy'); a.remove(); r ? ok() : no(); } catch (e) { no(); } });
}
let FILES = null;
function showFiles(r){   // peca da equipe com varios arquivos, ou montagem (partes com quantidade e STL de cada parte de STEP, mais os arquivos): copiar caminho, abrir a pasta
  const [code, title] = split(r.n), dir = r.fs[0].a.replace(/[\\/][^\\/]*$/, '');
  FILES = {r: r, dir: dir};
  const pts = r.mt ? partesOf(r) : [], ix = n => r.fs.findIndex(f => f.n === n);
  const sub = r.mt ? 'Montagem · ' + pts.length + (pts.length > 1 ? ' partes' : ' parte') + ' · ' + pecasMt(r) + ' peças no total' : r.fs.length + ' arquivos';
  const arqRow = (f, i) => '<div class="fl"><span class="tag ex">' + esc(f.e || '?') + '</span><span class="fn" title="' + esc(f.n) + '">' + esc(f.n) + '</span><span class="fz">' + f.s + ' MB</span><button type="button" class="btn2" data-cp="' + i + '">copiar caminho</button></div>';
  const parteRow = p => '<div class="fl"><span class="pq">' + (p.q || 1) + '×</span><span class="pn" title="' + esc(p.n) + '">' + esc(p.n) + '</span><span class="fn arq" title="' + esc(p.f) + '">' + esc(p.f) + '</span>'
    + (p.d ? '<a class="btn2" data-stl="1" href="ftccad://stl?arquivo=' + encodeURIComponent(r.o || r.a) + '&f=' + encodeURIComponent(p.f) + '&pd=' + encodeURIComponent(p.d) + '" title="Gera o STL só desta parte no seu computador (não vai para o Drive) e copia o caminho">STL</a>'
      : ix(p.f) >= 0 ? '<button type="button" class="btn2" data-cp="' + ix(p.f) + '">copiar caminho</button>' : '') + '</div>';
  $('dlg').innerHTML = '<div class="box" role="dialog" aria-label="' + (r.mt ? 'Partes da montagem' : 'Arquivos da peça') + '"><h2>' + esc(code ? code + ' - ' + title : title) + '</h2><div class="sub">' + sub + (r.s ? ' · ' + r.s + ' MB' + (r.mt ? '' : ' no total') : '') + '</div><div class="files">'
    + (r.mt ? '<div class="fsec">Partes</div>' + pts.map(parteRow).join('') + '<div class="fsec">Arquivos</div>' : '') + r.fs.map(arqRow).join('')
    + '</div><div class="foot"><a class="btn2" href="ftccad://abrir?arquivo=' + encodeURIComponent(r.o || r.a) + '">Abrir pasta</a><button type="button" class="btn2" data-dir="1">Copiar caminho da pasta</button><button type="button" class="btn2" data-x="1">Fechar</button></div></div>';
  $('dlg').hidden = false;
}
$('dlg').addEventListener('click', ev => {
  if (ev.target === $('dlg') || ev.target.closest('[data-x]')) { $('dlg').hidden = true; return; }
  if (ev.target.closest('a.pdf')) return;
  if (ev.target.closest('[data-stl]')) { toast('Gerando o STL... uma janela vai abrir e o caminho é copiado no fim'); return; }
  const pv = ev.target.closest('[data-pv]');
  if (pv) { showPdfs(FAM.rows[+pv.dataset.pv], () => showFamily(FAM), !!pv.dataset.ds); return; }
  if (ev.target.closest('[data-back]')) { if (PDFV) PDFV(); return; }
  const cv = ev.target.closest('[data-cv]'), vi = ev.target.closest('[data-vi]');
  if (cv) { copyRow(FAM.rows[+cv.dataset.cv]); return; }
  if (vi) { setEstRow(FAM.rows[+vi.dataset.vi]); showFamily(FAM); return; }
  const cp = ev.target.closest('[data-cp]'), dr = ev.target.closest('[data-dir]');
  const path = cp ? FILES.r.fs[+cp.dataset.cp].a : dr ? FILES.dir : null;
  if (path) copyText(path).then(() => toast('Caminho copiado: ' + path), () => { window.prompt('Copie o caminho (Ctrl+C):', path); });
});
document.addEventListener('keydown', ev => { if (ev.key === 'Escape') $('dlg').hidden = true; });
$('views').addEventListener('click', ev => { const b = ev.target.closest('.vw'); if (b && b.dataset.v !== VIEW) setView(b.dataset.v); });
function copyRow(r){   // copia o caminho do arquivo (ou baixa so essa peca, se ainda nao esta no PC)
  if (!isDL(r)) { toast('Baixando ' + (r.s ? r.s + ' MB' : 'a peça') + '... uma janela vai abrir e o caminho é copiado no fim'); location.href = 'ftccad://baixar?arquivo=' + encodeURIComponent(r.p + '/' + r.n); return; }
  const path = r.a ? r.a : baseDir() + r.p.replace(/\//g, '\\\\') + '\\\\' + r.n + '.step';
  copyText(path).then(() => toast('Caminho copiado: ' + path), () => { window.prompt('Copie o caminho (Ctrl+C):', path); });
}
function copyCard(c){
  if (!c) return;
  const k = CARDS[+c.dataset.i];
  if (k.rows) { showFamily(k); return; }
  const r = k.r;
  if (r.ns) { if (r.u) window.open(r.u, '_blank', 'noopener'); return; }      // sem STEP: abre a pagina do produto
  if (r.x && (nf(r) > 1 || r.mt)) { showFiles(r); return; }
  copyRow(r);
}
const codeOf = r => { const m = r.n.match(/^(am-[0-9A-Za-z_-]+)\\s+/i) || r.n.match(/^(.+?) - /); return m ? m[1].replace(/%20/g, ' ') : ''; };
function showFamily(c){   // lista das variacoes: rotulo, codigo, tamanho, estado e acao de cada uma
  FAM = c;
  $('dlg').innerHTML = '<div class="box fam" role="dialog" aria-label="Variações"><h2>' + esc(c.ft) + '</h2><div class="sub">' + esc(c.rows[0].m) + ' · ' + c.rows.length + ' variações<div style="margin-top:6px">' + atChips(c.rows[0].fc || [], 'com') + '</div></div><div class="files">'
    + c.rows.map((r, i) => '<div class="fl"><span class="ats">' + atChips(r.va || []) + '</span><span class="cd" title="' + esc(r.n) + '">' + esc(codeOf(r)) + '</span><span class="fz">' + (r.s ? r.s + ' MB' : '') + '</span>'
      + (dlMode() ? (isDL(r) ? '<span class="dl ok">no PC</span>' : '<span class="dl no">baixar</span>') : '') + (estMode() ? estChip(r, 'data-vi="' + i + '"') : '') + pdfChip(r, 'data-pv="' + i + '"') + desChip(r, 'data-pv="' + i + '"')
      + '<button type="button" class="btn2" data-cv="' + i + '">' + (isDL(r) ? 'copiar caminho' : 'baixar') + '</button></div>').join('')
    + '</div><div class="foot"><button type="button" class="btn2" data-x="1">Fechar</button></div></div>';
  $('dlg').hidden = false;
}
$('grid').addEventListener('click', ev => { if (ev.target.closest('.rm, .ed, a.pdf')) return; const pm = ev.target.closest('.pdfm'); if (pm) { showPdfs(CARDS[+pm.closest('.card').dataset.i].r, null, !!pm.dataset.ds); return; } const es = ev.target.closest('.es'); if (es) { setEst(es.closest('.card')); return; } copyCard(ev.target.closest('.card')); });
$('grid').addEventListener('keydown', ev => { if (ev.target.closest('.es, .rm, .ed, .pdf')) return; if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); copyCard(ev.target.closest('.card')); } });
function toast(t){const e=$('toast');e.textContent=t;e.classList.add('on');setTimeout(()=>e.classList.remove('on'),3500)}
$('more').onclick = () => { shown += PAGE; draw(); };
['q','mfr','cat','ft','frc','sz','onlydl','onlyest'].forEach(id => $(id).addEventListener(id === 'q' ? 'input' : 'change', filter));
// ---- personalizar: aparencia (tema, destaque, fonte; o nucleo fica no <head>) e fundo (imagem ou video atras do catalogo, Fundo do Design System Jonnas, sem som).
// Fica so neste computador: midias e fontes no IndexedDB do navegador, os ajustes no localStorage (nada vai para a pasta da equipe).
const FOCOS = {nw: '0% 0%', n: '50% 0%', ne: '100% 0%', w: '0% 50%', c: '50% 50%', e: '100% 50%', sw: '0% 100%', s: '50% 100%', se: '100% 100%'};
const FOCO_NOME = {nw: 'em cima, à esquerda', n: 'em cima', ne: 'em cima, à direita', w: 'à esquerda', c: 'no centro', e: 'à direita', sw: 'embaixo, à esquerda', s: 'embaixo', se: 'embaixo, à direita'};
// o catalogo ja abre com o fundo Ondas, sem pelicula e com paineis em 30% (quem escolher outro ou "Nenhum" fica com a escolha)
const FZ0 = {midia: 'ondas', foco: 'c', pelicula: 0, paineis: 30, fora: 'continuar', bateria: true, movimento: false, ondaCor: 'roxo', ondaPerso: '#e0569b', ondaFps: '30', ondaRes: 'tela'};
let _fz = {};
try { _fz = JSON.parse(localStorage.getItem('ftccad-fundo') || '{}') || {}; } catch (e) {}
if (!_fz.ondaPerso && corOk(_fz.onda2)) _fz.ondaPerso = _fz.onda2;   // a versao anterior tinha 2 cores na personalizada (fundo e onda): fica a da onda
if (_fz.ondaCor === 'preto' || _fz.ondaCor === 'branco') _fz.ondaCor = 'cinza';   // com a cor do Fluxo, preto e branco davam o mesmo cinza
delete _fz.onda1; delete _fz.onda2;
const FZ = Object.assign({}, FZ0, _fz);
if (!FZ.ondaEscolha) FZ.ondaCor = FZ0.ondaCor;   // as ondas abrem roxas ate a pessoa escolher uma cor (a versao anterior gravava "azul" sem ela escolher)
const salvaFz = () => { try { localStorage.setItem('ftccad-fundo', JSON.stringify(FZ)); } catch (e) {} };
// fundos que ja vem com o catalogo (embutidos no proprio catalogo.html: chegam com a atualizacao e funcionam sem internet)
const FIXAS = [{id: 'ondas', nome: 'Ondas', tipo: 'ondas', fixa: true}];   // Ondas do Fluxo (Design System Jonnas): geradas neste PC pelo motor "Ondas" (dados/fundos/ondas.js)
let MIDIAS = FIXAS.slice();                       // + as do usuario: [{id, nome, tipo: 'imagem' | 'video', blob, data}]
let FONTES_U = [];                                // fontes que a pessoa adicionou: [{id, nome, blob, data}]
const URLS = new Map();
const urlDe = m => { if (!URLS.has(m.id)) URLS.set(m.id, URL.createObjectURL(m.blob)); return URLS.get(m.id); };
const midiaDe = id => MIDIAS.find(m => m.id === id) || null;
const novoId = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
let _db = null;
function db(){ if (!_db) { _db = new Promise((ok, no) => { const q = indexedDB.open('ftccad', 2);
  q.onupgradeneeded = () => { const d = q.result; ['fundos', 'fontes'].forEach(n => { if (!d.objectStoreNames.contains(n)) d.createObjectStore(n, {keyPath: 'id'}); }); };
  q.onsuccess = () => ok(q.result); q.onerror = () => no(q.error); });
  _db.catch(() => { _db = null; }); } return _db; }
function idb(modo, fn, loja){ loja = loja || 'fundos'; return db().then(d => new Promise((ok, no) => { const tx = d.transaction(loja, modo), r = fn(tx.objectStore(loja));
  tx.oncomplete = () => ok(r && r.result); tx.onerror = tx.onabort = () => no(tx.error); })); }
// ---- Ondas: o fundo padrao do Fluxo (dados/fundos/ondas.js, embutido no catalogo.html como "Ondas"). Este PC gera uma vez um video SEM COR (claridade da onda),
// na resolucao e nos quadros por segundo escolhidos, e guarda no navegador (IndexedDB 'ftccad-ondas'); enquanto gera, as ondas aparecem ao vivo.
// A cor entra na hora de tocar (filtro de matriz, conta em OKLCH): trocar de cor nao gera nada. A claridade segue o tema (no claro, as ondas ficam claras).
const ONDA_CORES = [['azul', 'Azul', '#2f83b5'], ['roxo', 'Roxo', '#7d55d8'], ['cinza', 'Cinza', '#8b919c'], ['verde', 'Verde', '#3fa565'], ['vermelho', 'Vermelho', '#cf4a4a'], ['amarelo', 'Amarelo', '#d9a514']];
const ONDA_RES = [['tela', 'Igual à tela'], ['720', '720p'], ['1080', '1080p'], ['1440', '1440p'], ['2160', '4K']];
let ONDA_FPS = ['24', '30', '60'];   // + a taxa da tela, se passar de 60 Hz (medida pelo motor)
Ondas.telaHz.then(hz => { ONDA_FPS = Ondas.opFps(hz); if (fzAberto() && PZ_ABA === 'fundo') fzAbre(); });
const ondaCor = () => { if (FZ.ondaCor === 'perso') return corOk(FZ.ondaPerso) ? FZ.ondaPerso : FZ0.ondaPerso;
  const o = ONDA_CORES.find(x => x[0] === FZ.ondaCor); return o ? o[2] : ONDA_CORES[1][2]; };
let ondaChave = '', ondaEst = null;   // ultimo pedido ao motor (so pede de novo se mudar algo) e o estado da geracao
function ondaEstTxt(){ const s = ondaEst; return !s ? '' : s.falhou ? 'Este computador não conseguiu gerar o vídeo nessa combinação: as ondas ficam ao vivo, o que gasta mais.'
  : s.mb ? 'Vídeo pronto neste computador · ' + (s.mb < 10 ? s.mb.toFixed(1).replace('.', ',') : Math.round(s.mb)) + ' MB' : 'Gerando o vídeo das ondas neste computador… ' + Math.round((s.p || 0) * 100) + '%'; }
function ondasAplica(){
  const claro = claroDe(AP.tema); Ondas.claro(claro);   // tambem vale para as miniaturas da janela
  if (FZ.midia !== 'ondas') return;
  const o = {cor: ondaCor(), efeito: 'agua', fps: FZ.ondaFps, res: FZ.ondaRes}, k = [o.cor, o.fps, o.res, claro].join('|');
  if (k === ondaChave) return; ondaChave = k;
  Ondas.fundo($('faMidia'), o, {estado: s => { ondaEst = s; const e = $('fzOndaEst'); if (e) e.textContent = ondaEstTxt(); if (s && s.mb) ctlVideo(); }});
}
const _aplicaAparencia = aplicaAparencia;   // trocar o tema muda a claridade das ondas
aplicaAparencia = function(){ _aplicaAparencia(); ondasAplica(); };
// tema Automatico: mede a cor media do fundo e o contraste do texto sobre os paineis em cada tema
function corDoFundo(){   // '' = sem fundo; null = a imagem ou o video ainda nao carregou
  const m = midiaDe(FZ.midia); if (!m) return '';
  if (m.id === 'ondas') return '';   // as ondas seguem o tema (claras no claro, escuras no escuro): fica o tema do Windows
  const el = $('faMidia').firstChild; if (!el) return null;
  if (el.tagName === 'IMG' ? !(el.complete && el.naturalWidth) : el.readyState < 2) return null;
  try {   // media de uma miniatura
    const c = document.createElement('canvas'); c.width = 32; c.height = 18; const g = c.getContext('2d'); g.drawImage(el, 0, 0, c.width, c.height);
    const d = g.getImageData(0, 0, c.width, c.height).data, t = [0, 0, 0];
    for (let i = 0; i < d.length; i += 4) { t[0] += d[i]; t[1] += d[i + 1]; t[2] += d[i + 2]; }
    return hxs(t.map(v => v / (d.length / 4)));
  } catch (e) { return null; }
}
const contraste = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
function legivel(cor, i){   // i: 0 escuro, 1 claro. Cartao = fundo + pelicula + painel; texto normal 4,5:1 e texto apagado 3:1
  const cartao = mixC(mixC(cor, TOK_COR.bg[i], FZ.pelicula / 100), TOK_COR.card[i], FZ.paineis / 100), c = contraste(TOK_COR.ink[i], cartao);
  return {ok: c >= 4.5 && contraste(TOK_COR.mute[i], cartao) >= 3, c: c};
}
function temaPeloFundo(){
  if (AP.tema !== 'sistema') return;
  const cor = corDoFundo(); if (cor === null) return;
  let r = 'windows';
  if (cor) { const e = legivel(cor, 0), c = legivel(cor, 1);
    r = e.ok && c.ok ? 'windows' : e.ok ? 'escuro' : c.ok ? 'claro' : (e.c >= c.c ? 'escuro' : 'claro'); }   // nenhum fica bom: o menos ruim
  if (r !== AP.autoTema) { AP.autoTema = r; salvaAp(); aplicaAparencia(); }
}
let foraApp = !document.hasFocus(), bateriaBaixa = false;
const deveParar = () => FZ.movimento || document.hidden || (foraApp && FZ.fora === 'pausar') || (FZ.bateria && bateriaBaixa);
function ctlVideo(){   // o video para com "reduzir movimento", janela escondida, outro programa (se pedido) ou economia de bateria
  const parar = deveParar(), caixa = $('faMidia'), vd = v => { if (parar) { if (!v.paused) v.pause(); } else if (v.paused) v.play().catch(() => {}); };
  if (caixa.dataset.id === 'ondas') Array.from(caixa.children).forEach(c => { if (c.toca) c.toca(!parar); });   // Ondas: dois tocadores que se revezam na volta; quem decide qual toca e a camada
  else caixa.querySelectorAll('video').forEach(vd);
  document.querySelectorAll('.fz-prev video').forEach(vd);
  if (parar) { const l = document.querySelectorAll('canvas[data-onda]'); if (l.length) { Ondas.minis(); l.forEach(c => c.removeAttribute('data-onda')); } }   // miniaturas das ondas: um quadro parado
}
function aplicaFundo(){
  const m = midiaDe(FZ.midia), caixa = $('faMidia'), raiz = document.documentElement.style;
  raiz.setProperty('--op-cam', FZ.pelicula / 100); raiz.setProperty('--op-pai', FZ.paineis / 100);
  document.body.classList.toggle('com-fundo', !!m);
  document.body.classList.toggle('sem-mov', !!FZ.movimento);
  if (caixa.dataset.id && (!m || caixa.dataset.id !== m.id)) {   // saiu o fundo anterior
    if (caixa.dataset.id === 'ondas') { Ondas.para(); ondaChave = ''; ondaEst = null; }
    caixa.querySelectorAll('video').forEach(v => v.pause()); caixa.replaceChildren(); caixa.dataset.id = '';
  }
  if (!m) { temaPeloFundo(); return; }
  if (m.id === 'ondas') { caixa.dataset.id = 'ondas'; ondasAplica(); temaPeloFundo(); ctlVideo(); return; }
  if (caixa.dataset.id !== m.id) {
    const el = document.createElement(m.tipo === 'video' ? 'video' : 'img');
    if (m.tipo === 'video') { el.muted = true; el.loop = true; el.playsInline = true; el.onerror = () => toast('Esse vídeo não abre no navegador. Use MP4 ou WebM.'); }
    el.addEventListener(m.tipo === 'video' ? 'loadeddata' : 'load', temaPeloFundo);
    el.src = urlDe(m); caixa.replaceChildren(el); caixa.dataset.id = m.id;
  }
  Array.from(caixa.children).forEach(x => { x.style.objectPosition = FOCOS[FZ.foco] || FOCOS.c; });
  temaPeloFundo();
  ctlVideo();
}
function addMidia(f){
  if (!f) return;
  const tipo = f.type.startsWith('image/') ? 'imagem' : f.type.startsWith('video/') ? 'video' : '';
  if (!tipo) { toast('Para o fundo, use uma imagem ou um vídeo.'); return; }
  const m = {id: novoId(), nome: f.name.replace(/[.][^.]+$/, ''), tipo: tipo, blob: f, data: Date.now()};
  idb('readwrite', s => s.put(m)).then(() => { MIDIAS.push(m); FZ.midia = m.id; salvaFz(); aplicaFundo(); if (fzAberto()) { PZ_ABA = 'fundo'; fzAbre(); } toast('Fundo: ' + m.nome); },
    e => toast('Não consegui guardar esse arquivo no navegador' + (e && e.name === 'QuotaExceededError' ? ' (sem espaço).' : '.')));
}
function tiraMidia(id){
  const m = midiaDe(id); if (!m || m.fixa || !confirm('Tirar "' + m.nome + '" deste computador?')) return;
  idb('readwrite', s => s.delete(id)).then(() => {
    MIDIAS = MIDIAS.filter(x => x.id !== id);
    if (FZ.midia === id) { FZ.midia = null; salvaFz(); }
    aplicaFundo(); if (URLS.has(id)) { URL.revokeObjectURL(URLS.get(id)); URLS.delete(id); }
    if (fzAberto()) fzAbre();
  }, () => toast('Não consegui tirar esse arquivo.'));
}
// ---- fontes que a pessoa adiciona (TTF, OTF, WOFF, WOFF2): ficam no navegador e entram com o nome "ftcf-<id>"
const ehFonte = f => /[.](ttf|otf|woff2?)$/i.test(f.name || '');
const carregaFonte = x => x.blob.arrayBuffer().then(b => new FontFace('ftcf-' + x.id, b).load()).then(ff => { document.fonts.add(ff); return x; });
function addFonte(f){
  if (!f) return;
  if (!ehFonte(f)) { toast('Para a fonte, use um arquivo TTF, OTF, WOFF ou WOFF2.'); return; }
  const x = {id: novoId(), nome: f.name.replace(/[.][^.]+$/, ''), blob: f, data: Date.now()};
  carregaFonte(x).then(() => idb('readwrite', s => s.put(x), 'fontes')).then(() => {
    FONTES_U.push(x); AP.fonte = x.id; salvaAp(); aplicaAparencia(); if (fzAberto()) { PZ_ABA = 'aparencia'; fzAbre(); } toast('Fonte: ' + x.nome);
  }, e => toast(e && e.name === 'QuotaExceededError' ? 'Não consegui guardar a fonte no navegador (sem espaço).' : 'Esse arquivo de fonte não abre.'));
}
function tiraFonte(id){
  const x = FONTES_U.find(f => f.id === id); if (!x || !confirm('Tirar a fonte "' + x.nome + '" deste computador?')) return;
  idb('readwrite', s => s.delete(id), 'fontes').then(() => {
    FONTES_U = FONTES_U.filter(f => f.id !== id);
    if (AP.fonte === id) { AP.fonte = AP0.fonte; salvaAp(); aplicaAparencia(); }
    if (fzAberto()) fzAbre();
  }, () => toast('Não consegui tirar essa fonte.'));
}
let PZ_ABA = 'aparencia';
const fzAberto = () => !$('dlg').hidden && !!$('dlg').querySelector('.box.fundo');
const fzLinha = (tit, desc, ctl, alto) => '<div class="fz-l' + (alto ? ' alto' : '') + '"><div><b>' + tit + '</b>' + (desc ? '<small>' + desc + '</small>' : '') + '</div><div class="fz-ct">' + ctl + '</div></div>';
const fzSw = (k, nome) => '<button type="button" class="fz-sw' + (FZ[k] ? ' on' : '') + '" role="switch" aria-checked="' + !!FZ[k] + '" aria-label="' + nome + '" data-fzsw="' + k + '"></button>';
const fzRng = (k, a, b, nome) => '<input type="range" class="fz-rng" min="' + a + '" max="' + b + '" value="' + FZ[k] + '" data-fzr="' + k + '" aria-label="' + nome + '"><span class="fz-val" id="fzv-' + k + '">' + FZ[k] + '%</span>';
function apCorpo(){
  const temaTh = i => '<span class="tm" style="background:' + TOK_COR.bg[i] + '"><i style="background:' + TOK_COR.bg2[i] + ';border-color:' + TOK_COR.line[i] + '"></i>'
    + [0, 1, 2].map(n => '<b style="left:' + (8 + n * 31) + '%;background:' + TOK_COR.card[i] + ';border-color:' + TOK_COR.line[i] + '"></b>').join('') + '<u style="background:var(--btn)"></u></span>';
  const tema = (id, nome, th) => '<div class="fz-tile' + (AP.tema === id ? ' on' : '') + '" role="button" tabindex="0" data-apt="' + id + '"><span class="fz-th">' + th + '</span><span class="fz-tn">' + nome + '</span></div>';
  const cor = (id, nome, c) => '<button type="button" class="ap-cor' + (AP.destaque === id ? ' on' : '') + '" data-apd="' + id + '" title="' + nome + '" aria-label="' + nome + '" style="background:' + c + '"></button>';
  const perso = DESTAQUES.some(d => d[0] === AP.destaque) ? '' : ' on';
  const fonte = (id, nome, fam, tira) => '<div class="fz-tile ap-fn' + (AP.fonte === id ? ' on' : '') + '" role="button" tabindex="0" data-apf="' + id + '" title="' + esc(nome) + '"><span class="fz-th" style="font-family:' + esc(fam) + '">Aa'
    + (tira ? '<button type="button" class="fz-tira" data-aptira="' + id + '" title="Tirar deste computador" aria-label="Tirar ' + esc(nome) + '">×</button>' : '') + '</span><span class="fz-tn">' + esc(nome) + '</span></div>';
  return fzLinha('Tema', 'Automático: usa o tema em que o texto fica legível sobre o fundo; se os dois ficam bons (ou não há fundo), segue o Windows.', '<div class="fz-gal">' + tema('escuro', 'Escuro', temaTh(0)) + tema('claro', 'Claro', temaTh(1))
      + tema('sistema', 'Automático', '<span class="tm-meio">' + temaTh(0) + temaTh(1) + '</span>') + '</div>', true)
    + fzLinha('Cor de destaque', 'Botões, abas selecionadas e realces.', '<div class="ap-cores">' + DESTAQUES.map(d => cor(d[0], d[1], d[3])).join('')
      + '<span class="ap-cor ap-perso' + perso + '" role="button" tabindex="0" data-apd="perso" title="Personalizada' + (perso ? ': clique para trocar a cor' : '') + '" aria-label="Personalizada" style="background:' + (corOk(AP.destPerso) ? AP.destPerso : AP0.destPerso) + '"><input type="color" tabindex="-1" data-apc="1" value="' + (corOk(AP.destPerso) ? AP.destPerso : AP0.destPerso) + '" aria-label="Escolher a cor personalizada"></span></div>', true)
    + fzLinha('Fonte', 'Dá pra adicionar uma fonte do computador (TTF, OTF, WOFF ou WOFF2).', '<div class="fz-gal">' + FONTES.map(f => fonte(f[0], f[1], f[2])).join('')
      + FONTES_U.map(f => fonte(f.id, f.nome, '"ftcf-' + f.id + '",' + FONTES[0][2], true)).join('')
      + '<div class="fz-tile ap-fn add" role="button" tabindex="0" data-apfadd="1"><span class="fz-th">＋</span><span class="fz-tn">Adicionar fonte…</span></div></div>', true);
}
function fundoCorpo(){
  const m = midiaDe(FZ.midia), pos = FOCOS[FZ.foco] || FOCOS.c, onda = (w, h) => '<canvas width="' + w + '" height="' + h + '" data-onda="' + ondaCor() + '" data-modo="agua"></canvas>';   // o motor das Ondas desenha
  const th = x => x.tipo === 'ondas' ? onda(252, 144) + '<span class="fz-vid">vídeo</span>' : x.tipo === 'video' ? '<video src="' + esc(urlDe(x)) + '#t=0.5" muted preload="metadata"></video><span class="fz-vid">vídeo</span>' : '<img src="' + esc(urlDe(x)) + '" alt="">';
  const tile = x => '<div class="fz-tile' + (FZ.midia === x.id ? ' on' : '') + '" role="button" tabindex="0" data-fzm="' + x.id + '" title="' + esc(x.nome) + '"><span class="fz-th">' + th(x)
    + (x.fixa ? '' : '<button type="button" class="fz-tira" data-fztira="' + x.id + '" title="Tirar deste computador" aria-label="Tirar ' + esc(x.nome) + '">×</button>') + '</span><span class="fz-tn">' + esc(x.nome) + '</span></div>';
  const prev = '<div class="fz-prev" aria-hidden="true">' + (m ? '<div class="pv-m">' + (m.tipo === 'ondas' ? onda(480, 270)
      : m.tipo === 'video' ? '<video src="' + esc(urlDe(m)) + '" muted loop playsinline style="object-position:' + pos + '"></video>' : '<img src="' + esc(urlDe(m)) + '" alt="" style="object-position:' + pos + '">') + '</div><div class="pv-p"></div>' : '')
    + '<div class="pv-h"></div>' + [5, 29, 53, 77].map(x => '<div class="pv-c" style="left:' + x + '%"></div>').join('') + '</div>';
  let h = prev + fzLinha('Imagem ou vídeo', 'Dá pra arrastar uma imagem ou um vídeo do Windows para esta janela.', '<div class="fz-gal"><div class="fz-tile' + (m ? '' : ' on') + '" role="button" tabindex="0" data-fzm=""><span class="fz-th nada"></span><span class="fz-tn">Nenhum</span></div>'
      + MIDIAS.map(tile).join('') + '<div class="fz-tile add" role="button" tabindex="0" data-fzadd="1"><span class="fz-th">＋</span><span class="fz-tn">Adicionar…</span></div></div>', true);
  if (m && m.id === 'ondas') {
    const oc = (id, nome, c) => '<button type="button" class="ap-cor' + (FZ.ondaCor === id ? ' on' : '') + '" data-fzoc="' + id + '" title="' + nome + '" aria-label="' + nome + '" style="background:' + c + '"></button>';
    const pc = corOk(FZ.ondaPerso) ? FZ.ondaPerso : FZ0.ondaPerso, perso = FZ.ondaCor === 'perso' ? ' on' : '';
    h += fzLinha('Cor das ondas', 'A claridade segue o tema: no tema claro, as ondas ficam claras.', '<div class="ap-cores">' + ONDA_CORES.map(o => oc(o[0], o[1], o[2])).join('')
      + '<span class="ap-cor ap-perso' + perso + '" role="button" tabindex="0" data-fzoc="perso" title="Personalizada' + (perso ? ': clique para trocar a cor' : '') + '" aria-label="Personalizada" style="background:' + pc + '">'
      + '<input type="color" tabindex="-1" data-fzo="1" value="' + pc + '" aria-label="Escolher a cor das ondas"></span></div>', true);
  }
  if (m) {
    if (m.tipo !== 'ondas') h += fzLinha('Ponto de foco', 'A parte da imagem que fica sempre à vista quando a janela muda de formato.', '<span class="fz-foco">' + Object.keys(FOCOS).map(f => '<button type="button" data-fzf="' + f + '" class="' + (FZ.foco === f ? 'on' : '') + '" title="' + FOCO_NOME[f] + '" aria-label="Foco ' + FOCO_NOME[f] + '"></button>').join('') + '</span>');
    h += fzLinha('Película', 'Cobre a imagem com a cor do tema. Mais forte, mais fácil de ler.', fzRng('pelicula', 0, 100, 'Película'))
      + fzLinha('Painéis', 'Quanto os painéis cobrem o fundo. Em 100% ficam sólidos.', fzRng('paineis', 0, 100, 'Painéis'));
    if (m.tipo === 'video' || m.tipo === 'ondas') h += '<div class="fz-sec">Vídeo</div>'
      + fzLinha('Quando você estiver em outro programa', '', '<span class="fz-seg">' + [['continuar', 'Continuar'], ['pausar', 'Pausar']].map(([v, n]) => '<button type="button" data-fzfora="' + v + '" class="' + (FZ.fora === v ? 'on' : '') + '">' + n + '</button>').join('') + '</span>')
      + fzLinha('Pausar na economia de bateria', 'Fora da tomada e com 20% de bateria ou menos.', fzSw('bateria', 'Pausar na economia de bateria'));
    if (m.tipo === 'ondas') {   // Avancado (como no Fluxo): o video e gerado de novo neste PC ao mudar
      const seg = (k, l, v) => '<span class="fz-seg">' + l.map(([x, n]) => '<button type="button" data-' + k + '="' + x + '" class="' + (v === x ? 'on' : '') + '">' + n + '</button>').join('') + '</span>';
      const tr = Ondas.telaRes();
      h += '<div class="fz-sec">Avançado</div>'
        + fzLinha('Quadros por segundo', 'Mais quadros, movimento mais suave. Ao mudar, o vídeo é gerado de novo neste computador.', seg('fzfps', ONDA_FPS.map(x => [x, x]), String(FZ.ondaFps)))
        + fzLinha('Resolução', 'Igual à tela: a do seu monitor (agora ' + (tr === 2160 ? '4K' : tr + 'p') + ').', seg('fzres', ONDA_RES, String(FZ.ondaRes)))
        + '<div class="fz-est" id="fzOndaEst" aria-live="polite">' + ondaEstTxt() + '</div>';
    }
  }
  return h + '<div class="fz-sec">Acessibilidade</div>' + fzLinha('Reduzir movimento', 'O vídeo de fundo fica parado e os efeitos que deslizam param.', fzSw('movimento', 'Reduzir movimento'));
}
let RAMOS = null;   // branches do GitHub: null = ainda nao buscou, 'erro' = falhou
function carregaRamos(){
  RAMOS = 'carregando';
  fetch('https://api.github.com/repos/aragaojonnas-png/ftc-cad-catalogo/branches?per_page=100').then(r => r.ok ? r.json() : Promise.reject(r.status))
    .then(l => { RAMOS = l.map(b => b.name).filter(n => n !== 'main'); }, () => { RAMOS = 'erro'; })
    .then(() => { if (fzAberto() && PZ_ABA === 'teste') fzAbre(); });
}
const ramoAtual = () => (window.TESTE && window.TESTE.ramo) || 'main';
function testeCorpo(){
  if (RAMOS === null) carregaRamos();
  const at = ramoAtual();
  const item = (id, nome, desc) => '<button type="button" class="ts-r' + (at === id ? ' on' : '') + '" data-tsr="' + esc(id) + '"' + (at === id ? ' aria-current="true"' : '') + '><b>' + esc(nome) + (at === id ? ' · em uso' : '') + '</b>' + (desc ? '<small>' + desc + '</small>' : '') + '</button>';
  const lista = RAMOS === 'carregando' || RAMOS === null ? '<small>Buscando as versões de teste no GitHub...</small>'
    : RAMOS === 'erro' ? '<small>Não consegui buscar a lista no GitHub. Digite o nome abaixo.</small>'
    : RAMOS.length ? RAMOS.map(r => item(r, r, '')).join('') : '<small>Nenhuma versão em teste agora.</small>';
  return fzLinha('Versão do app neste computador', 'O modo teste faz o FTC_CAD deste computador se atualizar por uma versão ainda não publicada. A equipe continua com a publicada. Ao trocar, feche o catálogo e abra o FTC_CAD de novo.',
      '<div class="ts-l">' + item('main', 'Versão publicada', 'A que toda a equipe usa.') + lista
      + (at !== 'main' && RAMOS !== 'carregando' && (!Array.isArray(RAMOS) || !RAMOS.includes(at)) ? item(at, at, 'Não está mais no GitHub.') : '') + '</div>', true)
    + fzLinha('Outra versão', 'Se a versão que você quer não aparece na lista, digite o nome dela.', '<div class="ts-f"><input id="tsNome" type="text" placeholder="nome da versão (branch)" aria-label="Nome da versão" spellcheck="false"><button type="button" class="btn2" data-tsusa="1">Usar</button></div>', true);
}
function usaRamo(r){
  r = (r || '').trim(); if (!r) return;
  toast(r === 'main' ? 'Voltando para a versão publicada... uma janela vai abrir.' : 'Carregando a versão de teste... uma janela vai abrir.');
  location.href = 'ftccad://teste?ramo=' + encodeURIComponent(r);
}
$('tsBadge').addEventListener('click', () => { PZ_ABA = 'teste'; fzAbre(); });
function tsBadge(){ const b = $('tsBadge'), r = ramoAtual(); b.hidden = r === 'main'; b.textContent = 'modo teste'; b.title = 'Este computador está usando a versão em teste "' + r + '". Clique para trocar.'; }
tsBadge();
function fzAbre(){
  const rolo = fzAberto() ? $('dlg').querySelector('.fz-corpo').scrollTop : 0;
  const aba = (id, nome) => '<button type="button" role="tab" aria-selected="' + (PZ_ABA === id) + '" class="' + (PZ_ABA === id ? 'on' : '') + '" data-fzaba="' + id + '">' + nome + '</button>';
  $('dlg').innerHTML = '<div class="box fundo" role="dialog" aria-label="Personalizar"><h2>Personalizar</h2><div class="sub">Fica só neste computador (não vai para a pasta da equipe).</div>'
    + '<div class="fz-abas" role="tablist">' + aba('aparencia', 'Aparência') + aba('fundo', 'Fundo') + (window.TESTE ? aba('teste', 'Teste') : '') + '</div><div class="fz-corpo">' + (PZ_ABA === 'fundo' ? fundoCorpo() : PZ_ABA === 'teste' && window.TESTE ? testeCorpo() : apCorpo())
    + '</div><div class="foot"><button type="button" class="btn2" data-x="1">Fechar</button></div></div>';
  $('dlg').hidden = false; $('dlg').querySelector('.fz-corpo').scrollTop = rolo; ctlVideo();
}
$('fundoBtn').addEventListener('click', fzAbre);
$('fundoArq').addEventListener('change', ev => { addMidia(ev.target.files[0]); ev.target.value = ''; });
$('fonteArq').addEventListener('change', ev => { addFonte(ev.target.files[0]); ev.target.value = ''; });
$('dlg').addEventListener('click', ev => {
  if (!fzAberto()) return;
  const t = ev.target, q = s => t.closest(s), tira = q('[data-fztira]'), atira = q('[data-aptira]'), tm = q('[data-fzm]'), fo = q('[data-fzf]'), fr = q('[data-fzfora]'), sw = q('[data-fzsw]');
  if (q('[data-apc]') || q('[data-fzo]')) return;   // personalizada ja selecionada: o clique abre o seletor de cor
  const ab = q('[data-fzaba]'), at = q('[data-apt]'), ad = q('[data-apd]'), af = q('[data-apf]'), oc = q('[data-fzoc]');
  if (ab) { PZ_ABA = ab.dataset.fzaba; fzAbre(); $('dlg').querySelector('.fz-corpo').scrollTop = 0; return; }
  const tsr = q('[data-tsr]');
  if (tsr) { if (tsr.dataset.tsr !== ramoAtual()) usaRamo(tsr.dataset.tsr); return; }
  if (q('[data-tsusa]')) { usaRamo($('tsNome').value); return; }
  if (tira) { tiraMidia(tira.dataset.fztira); return; }
  if (atira) { tiraFonte(atira.dataset.aptira); return; }
  if (at) { AP.tema = at.dataset.apt; salvaAp(); temaPeloFundo(); aplicaAparencia(); fzAbre(); return; }
  if (ad) { AP.destaque = ad.dataset.apd; salvaAp(); aplicaAparencia(); fzAbre(); return; }
  if (q('[data-apfadd]')) { $('fonteArq').click(); return; }
  if (af) { AP.fonte = af.dataset.apf; salvaAp(); aplicaAparencia(); fzAbre(); return; }
  if (oc) { FZ.ondaCor = oc.dataset.fzoc; FZ.ondaEscolha = true; salvaFz(); aplicaFundo(); fzAbre(); return; }
  const ofp = q('[data-fzfps]'), ors = q('[data-fzres]');
  if (ofp) { FZ.ondaFps = ofp.dataset.fzfps; salvaFz(); ondasAplica(); fzAbre(); return; }
  if (ors) { FZ.ondaRes = ors.dataset.fzres; salvaFz(); ondasAplica(); fzAbre(); return; }
  if (tm) { FZ.midia = tm.dataset.fzm || null; salvaFz(); aplicaFundo(); fzAbre(); return; }
  if (q('[data-fzadd]')) { $('fundoArq').click(); return; }
  if (fo) { FZ.foco = fo.dataset.fzf; salvaFz(); aplicaFundo(); fzAbre(); return; }
  if (fr) { FZ.fora = fr.dataset.fzfora; salvaFz(); fzAbre(); return; }
  if (sw) { FZ[sw.dataset.fzsw] = !FZ[sw.dataset.fzsw]; salvaFz(); aplicaFundo(); fzAbre(); }
});
$('dlg').addEventListener('keydown', ev => { if (ev.target.id === 'tsNome' && ev.key === 'Enter') { ev.preventDefault(); usaRamo(ev.target.value); } });
$('dlg').addEventListener('keydown', ev => { const t = ev.target.closest('.fz-tile, .ap-perso'); if (!t || ev.target !== t || (ev.key !== 'Enter' && ev.key !== ' ')) return;
  ev.preventDefault(); const cor = t.classList.contains('on') && t.querySelector('input[type=color]');
  if (cor) { try { cor.showPicker(); } catch (e) { cor.click(); } } else t.click(); });
$('dlg').addEventListener('input', ev => {   // enquanto arrasta: aplica sem redesenhar a janela (o seletor de cor continua aberto)
  const t = ev.target, r = t.closest('[data-fzr]');
  if (r) { FZ[r.dataset.fzr] = +r.value; $('fzv-' + r.dataset.fzr).textContent = r.value + '%'; salvaFz(); aplicaFundo(); return; }
  if (t.dataset.apc) { AP.destaque = 'perso'; AP.destPerso = t.value; t.parentNode.style.background = t.value; salvaAp(); aplicaAparencia(); return; }
  if (t.dataset.fzo) { FZ.ondaCor = 'perso'; FZ.ondaEscolha = true; FZ.ondaPerso = t.value; t.parentNode.style.background = t.value; salvaFz(); ondasAplica();
    document.querySelectorAll('canvas[data-onda]').forEach(c => { c.dataset.onda = t.value; }); }
});
$('dlg').addEventListener('change', ev => { if (fzAberto() && (ev.target.dataset.apc || ev.target.dataset.fzo)) fzAbre(); });
// arrastar uma imagem, um video ou uma fonte do Windows para a janela (sem isso o navegador abriria o arquivo no lugar do catalogo)
const temArquivo = ev => ev.dataTransfer && Array.from(ev.dataTransfer.types || []).includes('Files');
document.addEventListener('dragover', ev => { if (temArquivo(ev)) { ev.preventDefault(); ev.dataTransfer.dropEffect = 'copy'; } });
document.addEventListener('drop', ev => { if (!temArquivo(ev)) return; ev.preventDefault();
  const fs = Array.from(ev.dataTransfer.files), f = fs.find(x => x.type.startsWith('image/') || x.type.startsWith('video/')), fn = fs.find(ehFonte);
  if (f) addMidia(f); else if (fn) addFonte(fn); else toast('Para o fundo, arraste uma imagem ou um vídeo (ou um arquivo de fonte).'); });
window.addEventListener('blur', () => { foraApp = true; ctlVideo(); });
window.addEventListener('focus', () => { foraApp = false; ctlVideo(); });
document.addEventListener('visibilitychange', ctlVideo);
// economia de bateria: o navegador nao diz quando ela liga; o Windows liga sozinho com 20% (padrao), entao vale fora da tomada e com 20% ou menos
if (navigator.getBattery) navigator.getBattery().then(b => { const v = () => { bateriaBaixa = !b.charging && b.level <= 0.2; ctlVideo(); };
  b.addEventListener('chargingchange', v); b.addEventListener('levelchange', v); v(); }).catch(() => {});
aplicaFundo();
idb('readonly', s => s.getAll()).then(l => { MIDIAS = FIXAS.concat((l || []).sort((a, b) => a.data - b.data)); aplicaFundo(); }).catch(() => {});
idb('readonly', s => s.getAll(), 'fontes').then(l => Promise.all((l || []).sort((a, b) => a.data - b.data).map(x => carregaFonte(x).catch(() => x))))
  .then(l => { FONTES_U = l; if (fzAberto()) fzAbre(); }).catch(() => {});
loadDL();
loadEst();
mergeExtras();
chrome();
filter();
</script>
</body>
</html>
"""
open(os.path.abspath("../../../manifesto.json"), "w", encoding="utf-8").write(json.dumps(man_ok, ensure_ascii=False, separators=(",", ":")))
OUT = os.path.abspath("../../../catalogo.html")
_ondas = open(os.path.join("fundos", "ondas.js"), encoding="utf-8").read()   # dados/fundos/ondas.js: o motor das Ondas, copiado do Fluxo
assert "</script" not in _ondas.lower()
page = page.replace("__ONDAS_JS__", _ondas)
open(OUT, "w", encoding="utf-8").write(page.replace("__DATA__", data))
print("catalogo.html: %.2f MB" % (os.path.getsize(OUT) / 1e6))
