"""Gera catalogo.html: foto + nome + caminho de cada STEP, com busca e filtros."""
import json, os, re, html, gzip, urllib.parse
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "dados"))

man = json.load(open("manifesto_full.json"))          # d (relativo a FTC_CAD), u, c, s
pages = json.load(open("manifest.json"))               # url, title, bc, links, site
photos = json.load(open("photos.json"))                # url da pagina -> foto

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
    if fim: r["pdf"] = fim
    r.pop("_k", None); r.pop("_x", None)
print("pecas com PDF:", sum(1 for r in rows if "pdf" in r))
# ---- familias: variacoes do mesmo produto (18T/20T/22T, 440mm/408mm...) viram um cartao so (ver familias.py e dados/familias_nomes.json) ----
import familias
_fam = familias.agrupar(rows, {id(r): r["_sn"] for r in rows if "_sn" in r})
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
:root{color-scheme:dark;--bg:#130e22;--bg2:#1a1330;--card:#1e1637;--ink:#eee9fa;--mute:#a79dc8;--line:#33285a;--acc:#b692f6;--accbg:#2c2050;--btn:#7c3aed;--shop:#8af0ac;--shopbg:#1a3a2a;--img:#fff}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.45 system-ui,"Segoe UI",Roboto,sans-serif}
header{background:linear-gradient(180deg,#21163f 0%,var(--bg2) 100%);border-bottom:1px solid var(--line);padding:12px 16px 10px}
@media (min-width:700px){header{position:sticky;top:0;z-index:5}}
.top{display:flex;gap:12px;align-items:center;flex-wrap:wrap}
h1{font-size:16px;margin:0;font-weight:650;white-space:nowrap;color:#fff}
#count{color:var(--mute);font-size:13px;margin-left:auto;white-space:nowrap}
input[type=search],select{height:36px;padding:0 10px;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--ink);font:inherit;font-size:13px}
input[type=search]{flex:1 1 280px;min-width:0}
input[type=search]::placeholder{color:#8479ab}
input[type=checkbox]{accent-color:var(--btn)}
:focus-visible{outline:2px solid var(--acc);outline-offset:1px}
.filters{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:8px}
.filters select{flex:0 1 auto;max-width:100%}
label{display:flex;gap:6px;align-items:center;color:var(--mute);white-space:nowrap;font-size:13px}
#tabs{display:flex;gap:6px;overflow-x:auto;padding:10px 0 4px;scrollbar-width:thin;scrollbar-color:#3a2d68 transparent}
.tab{flex:0 0 auto;border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:999px;padding:4px 12px;cursor:pointer;font:inherit;font-size:13px;white-space:nowrap}
.tab:hover{border-color:var(--acc)}
.tab small{color:var(--mute);margin-left:5px;font-size:12px}
.tab.on{background:var(--btn);border-color:var(--btn);color:#fff}
.tab.on small{color:#e6dcff}
main{padding:16px;display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:12px}
@media (max-width:520px){.filters select{flex:1 1 140px}main{grid-template-columns:repeat(2,1fr);gap:8px;padding:10px}}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;overflow:hidden;cursor:pointer;display:flex;flex-direction:column;transition:border-color .12s,box-shadow .12s,transform .12s}
.card:hover,.card:focus-visible{border-color:var(--btn);box-shadow:0 4px 18px rgba(124,58,237,.30);transform:translateY(-1px)}
.ph{aspect-ratio:4/3;display:flex;align-items:center;justify-content:center;background:var(--img);border-bottom:1px solid var(--line)}
.ph img{width:100%;height:100%;object-fit:contain;padding:8px}
.ph.none{color:#8b8aa0;font-size:12px}
.b{padding:10px 12px 11px;display:flex;flex-direction:column;gap:2px;flex:1}
.code{font:600 12px/1.3 ui-monospace,SFMono-Regular,Consolas,monospace;color:var(--acc);word-break:break-all}
.name{font-size:13.5px;font-weight:500;line-height:1.35;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden;min-height:3.9em}
.path{color:var(--mute);font-size:12px;margin-top:4px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.meta{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-top:auto;padding-top:8px;color:var(--mute);font-size:12px}
.meta .sz{margin-left:auto}
#add{background:var(--btn);color:#fff;text-decoration:none;border-radius:8px;padding:6px 12px;font-size:13px;font-weight:600;white-space:nowrap}
#add:hover{filter:brightness(1.15)}
.tag{background:var(--accbg);color:var(--acc);border-radius:6px;padding:1px 7px;font-size:11.5px;font-weight:600}
.dl{font-size:11.5px;border-radius:6px;padding:1px 7px;font-weight:600}
.dl.ok{color:#8af0ac;border:1px solid #2c5a42}
.dl.no{color:#d6c2ff;border:1px solid #5b3fa0}
.rm{margin-left:4px;font-size:11.5px;color:#ff9db0;text-decoration:none;border:1px solid #5a2a3a;border-radius:6px;padding:1px 8px}
.rm:hover{background:#4a1f2e;color:#ffc2cf}
.ed{margin-left:4px;font-size:11.5px;color:var(--acc);text-decoration:none;border:1px solid #4a3a80;border-radius:6px;padding:1px 8px}
.ed:hover{background:var(--accbg);color:#fff}
.es{margin-left:4px;font:inherit;font-size:11.5px;border-radius:6px;padding:1px 8px;cursor:pointer;background:transparent;color:var(--mute);border:1px dashed #5b4a8f}
.es:hover{border-color:var(--acc);color:var(--ink)}
.es.on{background:var(--shopbg);color:var(--shop);border:1px solid #2c5a42}
.tag.eq{background:#2a1f4d;color:#d6c2ff}
.tag.shop{background:var(--shopbg);color:var(--shop)}
#more{display:block;margin:4px auto 28px;padding:9px 20px;border-radius:8px;border:1px solid var(--line);background:var(--card);color:var(--ink);cursor:pointer;font:inherit}
#more[hidden]{display:none}
#more:hover{border-color:var(--btn)}
#toast{position:fixed;bottom:16px;left:50%;transform:translateX(-50%);background:var(--btn);color:#fff;padding:8px 14px;border-radius:8px;opacity:0;transition:.2s;pointer-events:none;max-width:90vw}
#toast.on{opacity:.97}
.empty{grid-column:1/-1;color:var(--mute);text-align:center;padding:48px 16px}
[hidden]{display:none!important}
.card.fam .name{min-height:0;margin-bottom:2px}
.card.fam{box-shadow:5px 5px 0 -1px var(--card),5px 5px 0 0 var(--line)}
.card.fam:hover,.card.fam:focus-visible{box-shadow:5px 5px 0 -1px var(--card),5px 5px 0 0 var(--btn),0 4px 18px rgba(124,58,237,.30)}
.chips{display:flex;flex-wrap:wrap;gap:4px;margin-top:5px}
.chip{font-size:11.5px;line-height:1.3;background:var(--accbg);color:#e6dcff;border-radius:5px;padding:1px 6px;white-space:nowrap;max-width:100%;overflow:hidden;text-overflow:ellipsis}
.chip.more{background:transparent;border:1px dashed var(--line);color:var(--mute)}
.fl .vl{font-weight:600;flex:0 1 auto;max-width:46%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.fl .cd{font:12px ui-monospace,SFMono-Regular,Consolas,monospace;color:var(--mute);flex:1 1 auto;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#dlg .box.fam{max-width:700px}
.at{display:inline-block;font-size:11.5px;line-height:1.35;background:var(--accbg);color:#e6dcff;border-radius:5px;padding:1px 6px;margin:0 4px 4px 0;max-width:100%;box-sizing:border-box;overflow-wrap:break-word}
.at i,.vs i{font-style:normal;color:var(--mute)}
.at.com{background:transparent;border:1px solid var(--line);color:var(--ink)}
.vs{font-size:12px;color:var(--ink);margin-top:2px;overflow-wrap:break-word}
.fl .ats{flex:1 1 220px;min-width:0}
.views{display:flex;gap:4px;background:var(--bg);border:1px solid var(--line);border-radius:10px;padding:3px}
.vw{border:0;background:transparent;color:var(--mute);font:inherit;font-size:13px;font-weight:600;border-radius:8px;padding:5px 12px;cursor:pointer;white-space:nowrap}
.vw:hover{color:var(--ink)}
.vw.on{background:var(--btn);color:#fff}
.vw small{margin-left:5px;font-size:12px;opacity:.8}
.tag.ex{background:#1e2a4d;color:#a9c4ff}
.tag.n{background:transparent;border:1px solid var(--line);color:var(--mute)}
#dlg{position:fixed;inset:0;background:rgba(8,5,18,.72);display:flex;align-items:center;justify-content:center;padding:16px;z-index:20}
#dlg .box{background:var(--card);border:1px solid var(--line);border-radius:14px;max-width:560px;width:100%;max-height:85vh;display:flex;flex-direction:column;overflow:hidden}
#dlg h2{font-size:15px;margin:0;padding:14px 16px 4px;color:#fff}
#dlg .sub{padding:0 16px 10px;color:var(--mute);font-size:12.5px}
#dlg .files{overflow:auto;padding:0 8px;border-top:1px solid var(--line)}
.fl{display:flex;flex-wrap:wrap;gap:6px 8px;align-items:center;padding:8px;border-bottom:1px solid var(--line)}
@media (max-width:520px){.fl .cd{flex:1 1 100%;order:5}.fl .btn2{margin-left:auto}}
.fl .fn{flex:1 1 auto;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.fl .fz{color:var(--mute);font-size:12px;white-space:nowrap}
.btn2{font:inherit;font-size:12px;color:var(--ink);background:var(--accbg);border:1px solid #4a3a80;border-radius:6px;padding:3px 9px;cursor:pointer;text-decoration:none;white-space:nowrap}
.btn2:hover{background:#3a2a6a}
.pdf{font:inherit;font-size:11px;font-weight:600;color:#ffd9a8;background:#3a2615;border:1px solid #6b4620;border-radius:5px;padding:1px 7px;cursor:pointer;text-decoration:none;white-space:nowrap}
.pdf:hover{background:#4d3219}
.fl .pdf{font-size:12px;padding:3px 9px;border-radius:6px}
#dlg .foot{display:flex;gap:8px;flex-wrap:wrap;justify-content:flex-end;padding:12px 16px;border-top:1px solid var(--line)}
/* ---- fundo personalizado: imagem ou video atras do catalogo, como o Fundo do Design System Jonnas (sem som)
   midia cobrindo tudo -> pelicula da cor do tema -> paineis que deixam ver o fundo, com desfoque de 12 px ---- */
html{background:var(--bg)}
:root{--op-cam:.5;--op-pai:.65}
#fundoApp{position:fixed;inset:0;z-index:-1;display:none;overflow:hidden;pointer-events:none}
body.com-fundo{background:transparent}
body.com-fundo #fundoApp{display:block}
.fa-midia>img,.fa-midia>video,.fz-prev .pv-m>*{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.fa-pel,.fz-prev .pv-p{position:absolute;inset:0;background:var(--bg);opacity:var(--op-cam)}
body.com-fundo header,body.com-fundo #dlg .box{background:color-mix(in srgb,var(--bg2) calc(var(--op-pai)*100%),transparent);backdrop-filter:blur(12px)}
body.com-fundo .card,body.com-fundo .tab:not(.on),body.com-fundo #more{background:color-mix(in srgb,var(--card) calc(var(--op-pai)*100%),transparent)}
body.com-fundo .card.fam{box-shadow:5px 5px 0 -1px color-mix(in srgb,var(--card) calc(var(--op-pai)*100%),transparent),5px 5px 0 0 var(--line)}
body.com-fundo .card.fam:hover,body.com-fundo .card.fam:focus-visible{box-shadow:5px 5px 0 -1px color-mix(in srgb,var(--card) calc(var(--op-pai)*100%),transparent),5px 5px 0 0 var(--btn),0 4px 18px rgba(124,58,237,.30)}
body.sem-mov *,body.sem-mov *::before,body.sem-mov *::after{animation:none!important;transition:none!important}
body.sem-mov .card:hover,body.sem-mov .card:focus-visible{transform:none}
#fundoBtn{font:inherit;font-size:13px;color:var(--ink);background:var(--accbg);border:1px solid #4a3a80;border-radius:8px;padding:6px 12px;cursor:pointer;white-space:nowrap}
#fundoBtn:hover{background:#3a2a6a}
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
.fz-th>img,.fz-th>video{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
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
.fz-foco button:hover{background:#4a3a80}
.fz-foco button.on{background:var(--acc)}
.fz-rng{width:200px;accent-color:var(--btn);cursor:pointer}
.fz-val{width:40px;text-align:right;font-size:12.5px;color:var(--mute);font-variant-numeric:tabular-nums}
.fz-seg{display:flex;border:1px solid var(--line);border-radius:7px;overflow:hidden}
.fz-seg button{font:inherit;font-size:12.5px;padding:5px 12px;border:0;background:transparent;color:var(--mute);cursor:pointer}
.fz-seg button.on{background:var(--accbg);color:var(--ink)}
.fz-sw{position:relative;width:38px;height:22px;border-radius:11px;border:1px solid var(--line);background:var(--bg);cursor:pointer;padding:0;flex:0 0 auto}
.fz-sw::after{content:'';position:absolute;left:3px;top:3px;width:14px;height:14px;border-radius:50%;background:var(--mute);transition:left .12s}
.fz-sw.on{background:var(--btn);border-color:var(--btn)}
.fz-sw.on::after{left:19px;background:#fff}
@media (max-width:520px){.fz-l{flex-direction:column;align-items:stretch}.fz-rng{flex:1;width:auto}}
</style>
</head>
<body>
<div id="fundoApp" aria-hidden="true"><div class="fa-midia" id="faMidia"></div><div class="fa-pel"></div></div>
<header>
  <div class="top">
    <h1>Catálogo FTC_CAD</h1>
    <nav class="views" id="views" aria-label="Visão"><button type="button" class="vw on" data-v="cat">Catálogo</button><button type="button" class="vw" data-v="eq">Peças da equipe<small id="eqcount"></small></button></nav>
    <input id="q" type="search" placeholder="Buscar por nome ou código (ex.: servo, 2101-0006, hub 8mm)" aria-label="Buscar" autofocus>
    <span id="count" aria-live="polite"></span>
    <button id="fundoBtn" type="button" title="Imagem ou vídeo atrás do catálogo (fica só neste computador)">Fundo</button>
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
<script id="fundo-ondas" type="text/plain">__ONDAS_MP4__</script>
<script src="extras.js"></script>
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
function mergeExtras(){
  const ex = window.EXTRAS || []; EXJ = JSON.stringify(ex);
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
const isDL = r => r.x || !dlMode() || DL.has(keyOf(r));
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
  await Promise.all([loadScript('extras.js'), loadScript('baixadas.js'), loadScript('estoque.js')]);
  let mudou = false;
  if (JSON.stringify(window.EXTRAS || []) !== EXJ) { mergeExtras(); mudou = true; }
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
function showPdfs(r, volta){
  PDFV = volta || null;
  const [code, title] = split(r.n);
  $('dlg').innerHTML = '<div class="box" role="dialog" aria-label="PDFs"><h2>' + esc(nomeDe(r, title)) + '</h2><div class="sub">' + (code ? esc(code) + ' · ' : '') + r.pdf.length + ' PDFs (abrem no navegador)</div><div class="files">'
    + r.pdf.map(p => '<div class="fl"><span class="fn" title="' + esc(p[0]) + '">' + esc(p[0]) + '</span><a class="pdf" href="' + esc(p[1]) + '" target="_blank" rel="noopener">abrir PDF</a></div>').join('')
    + '</div><div class="foot">' + (volta ? '<button type="button" class="btn2" data-back="1">Voltar</button>' : '') + '<button type="button" class="btn2" data-x="1">Fechar</button></div></div>';
  $('dlg').hidden = false;
}
let PDFV = null;
// titulo do cartao solto: peca de familia que ficou sozinha no filtro = titulo da familia (as etiquetas dizem a variacao); avulsa = nome escrito a mao (dn) ou o da loja
const nomeDe = (r, title) => r.fa ? r.ft : (r.dn || title);
function cardHtml(r, i){ const [code, title] = split(r.n), last = r.p.split('/').pop();
    return `<div class="card" data-i="${i}" tabindex="0" role="button" title="${r.x && nf(r) > 1 ? 'Clique para ver os arquivos da peça' : 'Clique para copiar o caminho do arquivo'}">
      <div class="ph ${r.i ? '' : 'none'}">${r.i ? `<img loading="lazy" referrerpolicy="no-referrer" src="${esc(r.i)}" alt="">` : 'sem foto'}</div>
      <div class="b">${code ? `<div class="code">${esc(code)}</div>` : ''}<div class="name">${esc(nomeDe(r, title))}</div>
      ${r.fc || r.va ? '<div class="chips" style="display:block">' + atChips(r.fc || [], 'com') + atChips(r.va || []) + '</div>' : ''}
      <div class="path">${esc(r.m)} · ${esc(r.g === last ? r.p.split('/').slice(-2).join(' / ') : last)}</div>
      <div class="meta">${r.l ? '<span class="tag shop">stemOS</span>' : ''}${r.x ? '<span class="tag eq" title="Adicionada por ' + esc(r.b || 'alguém da equipe') + '">' + esc(r.gr || 'Equipe') + '</span>' + exts(r).map(e => '<span class="tag ex">' + esc(e) + '</span>').join('') + (nf(r) > 1 ? '<span class="tag n">' + nf(r) + ' arquivos</span>' : '') : ''}${r.f ? '<span class="tag">FRC</span>' : ''}${dlMode() && !r.x ? (isDL(r) ? '<span class="dl ok" title="Este arquivo já está na sua pasta">no PC</span>' : '<span class="dl no" title="Clique no cartão para baixar só esta peça">baixar</span>') : ''}${pdfChip(r)}${r.x ? '<a class="ed" href="ftccad://editar?arquivo=' + encodeURIComponent(r.o || r.a) + '" title="Editar nome, tipo, foto etc. desta peça da equipe">editar</a>' : ''}${r.x ? '<a class="rm" href="ftccad://remover?arquivo=' + encodeURIComponent(r.o || r.a) + '" title="Remover esta peça da pasta da equipe">remover</a>' : ''}${estMode() ? estChip(r) : ''}<span class="sz">${r.s ? r.s + ' MB' : ''}</span></div></div>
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
  $('grid').innerHTML = part.length ? part.map((c, i) => c.rows ? famHtml(c, i) : cardHtml(c.r, i)).join('') : '<div class="empty">' + (VIEW === 'eq' && !D.rows.some(inView) ? 'Nenhuma peça da equipe ainda.<br>Use <b>+ Adicionar peça</b> para guardar arquivos (STEP, F3D, STL, PDF...) que ficam compartilhados com a equipe.' : 'Nenhuma peça encontrada. Tente outra palavra ou limpe os filtros.') + '</div>';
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
function showFiles(r){   // peca da equipe com varios arquivos: lista, copiar caminho de cada um, abrir a pasta
  const [code, title] = split(r.n), dir = r.fs[0].a.replace(/[\\\\/][^\\\\/]*$/, '');
  FILES = {r: r, dir: dir};
  $('dlg').innerHTML = '<div class="box" role="dialog" aria-label="Arquivos da peça"><h2>' + esc(code ? code + ' - ' + title : title) + '</h2><div class="sub">' + r.fs.length + ' arquivos' + (r.s ? ' · ' + r.s + ' MB no total' : '') + '</div><div class="files">'
    + r.fs.map((f, i) => '<div class="fl"><span class="tag ex">' + esc(f.e || '?') + '</span><span class="fn" title="' + esc(f.n) + '">' + esc(f.n) + '</span><span class="fz">' + f.s + ' MB</span><button type="button" class="btn2" data-cp="' + i + '">copiar caminho</button></div>').join('')
    + '</div><div class="foot"><a class="btn2" href="ftccad://abrir?arquivo=' + encodeURIComponent(r.o || r.a) + '">Abrir pasta</a><button type="button" class="btn2" data-dir="1">Copiar caminho da pasta</button><button type="button" class="btn2" data-x="1">Fechar</button></div></div>';
  $('dlg').hidden = false;
}
$('dlg').addEventListener('click', ev => {
  if (ev.target === $('dlg') || ev.target.closest('[data-x]')) { $('dlg').hidden = true; return; }
  if (ev.target.closest('a.pdf')) return;
  const pv = ev.target.closest('[data-pv]');
  if (pv) { showPdfs(FAM.rows[+pv.dataset.pv], () => showFamily(FAM)); return; }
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
  if (r.x && nf(r) > 1) { showFiles(r); return; }
  copyRow(r);
}
const codeOf = r => { const m = r.n.match(/^(am-[0-9A-Za-z_-]+)\\s+/i) || r.n.match(/^(.+?) - /); return m ? m[1].replace(/%20/g, ' ') : ''; };
function showFamily(c){   // lista das variacoes: rotulo, codigo, tamanho, estado e acao de cada uma
  FAM = c;
  $('dlg').innerHTML = '<div class="box fam" role="dialog" aria-label="Variações"><h2>' + esc(c.ft) + '</h2><div class="sub">' + esc(c.rows[0].m) + ' · ' + c.rows.length + ' variações<div style="margin-top:6px">' + atChips(c.rows[0].fc || [], 'com') + '</div></div><div class="files">'
    + c.rows.map((r, i) => '<div class="fl"><span class="ats">' + atChips(r.va || []) + '</span><span class="cd" title="' + esc(r.n) + '">' + esc(codeOf(r)) + '</span><span class="fz">' + (r.s ? r.s + ' MB' : '') + '</span>'
      + (dlMode() ? (isDL(r) ? '<span class="dl ok">no PC</span>' : '<span class="dl no">baixar</span>') : '') + (estMode() ? estChip(r, 'data-vi="' + i + '"') : '') + pdfChip(r, 'data-pv="' + i + '"')
      + '<button type="button" class="btn2" data-cv="' + i + '">' + (isDL(r) ? 'copiar caminho' : 'baixar') + '</button></div>').join('')
    + '</div><div class="foot"><button type="button" class="btn2" data-x="1">Fechar</button></div></div>';
  $('dlg').hidden = false;
}
$('grid').addEventListener('click', ev => { if (ev.target.closest('.rm, .ed, a.pdf')) return; const pm = ev.target.closest('.pdfm'); if (pm) { showPdfs(CARDS[+pm.closest('.card').dataset.i].r); return; } const es = ev.target.closest('.es'); if (es) { setEst(es.closest('.card')); return; } copyCard(ev.target.closest('.card')); });
$('grid').addEventListener('keydown', ev => { if (ev.target.closest('.es, .rm, .ed, .pdf')) return; if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); copyCard(ev.target.closest('.card')); } });
function toast(t){const e=$('toast');e.textContent=t;e.classList.add('on');setTimeout(()=>e.classList.remove('on'),3500)}
$('more').onclick = () => { shown += PAGE; draw(); };
['q','mfr','cat','ft','frc','sz','onlydl','onlyest'].forEach(id => $(id).addEventListener(id === 'q' ? 'input' : 'change', filter));
// ---- fundo personalizado: imagem ou video atras do catalogo (Fundo do Design System Jonnas, sem som).
// Fica so neste computador: as midias no IndexedDB do navegador, os ajustes no localStorage (nada vai para a pasta da equipe).
const FOCOS = {nw: '0% 0%', n: '50% 0%', ne: '100% 0%', w: '0% 50%', c: '50% 50%', e: '100% 50%', sw: '0% 100%', s: '50% 100%', se: '100% 100%'};
const FOCO_NOME = {nw: 'em cima, à esquerda', n: 'em cima', ne: 'em cima, à direita', w: 'à esquerda', c: 'no centro', e: 'à direita', sw: 'embaixo, à esquerda', s: 'embaixo', se: 'embaixo, à direita'};
const FZ0 = {midia: 'ondas', foco: 'c', pelicula: 50, paineis: 65, fora: 'continuar', bateria: true, movimento: false};   // valores de fabrica do Design System; o catalogo ja abre com o fundo Ondas (quem escolher outro ou "Nenhum" fica com a escolha)
const FZ = Object.assign({}, FZ0);
try { Object.assign(FZ, JSON.parse(localStorage.getItem('ftccad-fundo') || '{}')); } catch (e) {}
const salvaFz = () => { try { localStorage.setItem('ftccad-fundo', JSON.stringify(FZ)); } catch (e) {} };
// fundos que ja vem com o catalogo (embutidos no proprio catalogo.html: chegam com a atualizacao e funcionam sem internet)
const FIXAS = [{id: 'ondas', nome: 'Ondas', tipo: 'video', fixa: true, emb: 'fundo-ondas', capa: 'data:image/jpeg;base64,__ONDAS_JPG__'}];   // video do Fluxo (Design System Jonnas)
let MIDIAS = FIXAS.slice();                       // + as do usuario: [{id, nome, tipo: 'imagem' | 'video', blob, data}]
const URLS = new Map();
function blobEmb(id){ const b = atob(document.getElementById(id).textContent.trim()), u = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return new Blob([u], {type: 'video/mp4'}); }
const urlDe = m => { if (!URLS.has(m.id)) URLS.set(m.id, URL.createObjectURL(m.blob || blobEmb(m.emb))); return URLS.get(m.id); };
const midiaDe = id => MIDIAS.find(m => m.id === id) || null;
let _db = null;
function db(){ if (!_db) { _db = new Promise((ok, no) => { const q = indexedDB.open('ftccad', 1);
  q.onupgradeneeded = () => q.result.createObjectStore('fundos', {keyPath: 'id'}); q.onsuccess = () => ok(q.result); q.onerror = () => no(q.error); });
  _db.catch(() => { _db = null; }); } return _db; }
function idb(modo, fn){ return db().then(d => new Promise((ok, no) => { const tx = d.transaction('fundos', modo), r = fn(tx.objectStore('fundos'));
  tx.oncomplete = () => ok(r && r.result); tx.onerror = tx.onabort = () => no(tx.error); })); }
let foraApp = !document.hasFocus(), bateriaBaixa = false;
function ctlVideo(){   // o video para com "reduzir movimento", janela escondida, outro programa (se pedido) ou economia de bateria
  const parar = FZ.movimento || document.hidden || (foraApp && FZ.fora === 'pausar') || (FZ.bateria && bateriaBaixa);
  document.querySelectorAll('#faMidia video, .fz-prev video').forEach(v => { if (parar) { if (!v.paused) v.pause(); } else if (v.paused) v.play().catch(() => {}); });
}
function aplicaFundo(){
  const m = midiaDe(FZ.midia), caixa = $('faMidia'), raiz = document.documentElement.style;
  raiz.setProperty('--op-cam', FZ.pelicula / 100); raiz.setProperty('--op-pai', FZ.paineis / 100);
  document.body.classList.toggle('com-fundo', !!m);
  document.body.classList.toggle('sem-mov', !!FZ.movimento);
  if (!m) { caixa.innerHTML = ''; caixa.dataset.id = ''; return; }
  if (caixa.dataset.id !== m.id) {
    const el = document.createElement(m.tipo === 'video' ? 'video' : 'img');
    if (m.tipo === 'video') { el.muted = true; el.loop = true; el.playsInline = true; el.onerror = () => toast('Esse vídeo não abre no navegador. Use MP4 ou WebM.'); }
    el.src = urlDe(m); caixa.replaceChildren(el); caixa.dataset.id = m.id;
  }
  caixa.firstChild.style.objectPosition = FOCOS[FZ.foco] || FOCOS.c;
  ctlVideo();
}
function addMidia(f){
  if (!f) return;
  const tipo = f.type.startsWith('image/') ? 'imagem' : f.type.startsWith('video/') ? 'video' : '';
  if (!tipo) { toast('Para o fundo, use uma imagem ou um vídeo.'); return; }
  const m = {id: Date.now().toString(36) + Math.random().toString(36).slice(2, 6), nome: f.name.replace(/[.][^.]+$/, ''), tipo: tipo, blob: f, data: Date.now()};
  idb('readwrite', s => s.put(m)).then(() => { MIDIAS.push(m); FZ.midia = m.id; salvaFz(); aplicaFundo(); if (fzAberto()) fzAbre(); toast('Fundo: ' + m.nome); },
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
const fzAberto = () => !$('dlg').hidden && !!$('dlg').querySelector('.box.fundo');
const fzLinha = (tit, desc, ctl, alto) => '<div class="fz-l' + (alto ? ' alto' : '') + '"><div><b>' + tit + '</b>' + (desc ? '<small>' + desc + '</small>' : '') + '</div><div class="fz-ct">' + ctl + '</div></div>';
const fzSw = (k, nome) => '<button type="button" class="fz-sw' + (FZ[k] ? ' on' : '') + '" role="switch" aria-checked="' + !!FZ[k] + '" aria-label="' + nome + '" data-fzsw="' + k + '"></button>';
const fzRng = (k, a, b, nome) => '<input type="range" class="fz-rng" min="' + a + '" max="' + b + '" value="' + FZ[k] + '" data-fzr="' + k + '" aria-label="' + nome + '"><span class="fz-val" id="fzv-' + k + '">' + FZ[k] + '%</span>';
function fzAbre(){
  const m = midiaDe(FZ.midia), pos = FOCOS[FZ.foco] || FOCOS.c;
  const th = x => x.tipo === 'video' ? (x.capa ? '<img src="' + x.capa + '" alt="">' : '<video src="' + esc(urlDe(x)) + '#t=0.5" muted preload="metadata"></video>') + '<span class="fz-vid">vídeo</span>' : '<img src="' + esc(urlDe(x)) + '" alt="">';
  const tile = x => '<div class="fz-tile' + (FZ.midia === x.id ? ' on' : '') + '" role="button" tabindex="0" data-fzm="' + x.id + '" title="' + esc(x.nome) + '"><span class="fz-th">' + th(x)
    + (x.fixa ? '' : '<button type="button" class="fz-tira" data-fztira="' + x.id + '" title="Tirar deste computador" aria-label="Tirar ' + esc(x.nome) + '">×</button>') + '</span><span class="fz-tn">' + esc(x.nome) + '</span></div>';
  const prev = '<div class="fz-prev" aria-hidden="true">' + (m ? '<div class="pv-m">' + (m.tipo === 'video' ? '<video src="' + esc(urlDe(m)) + '" muted loop playsinline style="object-position:' + pos + '"></video>' : '<img src="' + esc(urlDe(m)) + '" alt="" style="object-position:' + pos + '">') + '</div><div class="pv-p"></div>' : '')
    + '<div class="pv-h"></div>' + [5, 29, 53, 77].map(x => '<div class="pv-c" style="left:' + x + '%"></div>').join('') + '</div>';
  let h = '<div class="box fundo" role="dialog" aria-label="Fundo"><h2>Fundo</h2><div class="sub">Imagem ou vídeo atrás do catálogo. Fica só neste computador (não vai para a pasta da equipe).</div><div class="fz-corpo">' + prev
    + fzLinha('Imagem ou vídeo', 'Dá pra arrastar uma imagem ou um vídeo do Windows para esta janela.', '<div class="fz-gal"><div class="fz-tile' + (m ? '' : ' on') + '" role="button" tabindex="0" data-fzm=""><span class="fz-th nada"></span><span class="fz-tn">Nenhum</span></div>'
      + MIDIAS.map(tile).join('') + '<div class="fz-tile add" role="button" tabindex="0" data-fzadd="1"><span class="fz-th">＋</span><span class="fz-tn">Adicionar…</span></div></div>', true);
  if (m) {
    h += fzLinha('Ponto de foco', 'A parte da imagem que fica sempre à vista quando a janela muda de formato.', '<span class="fz-foco">' + Object.keys(FOCOS).map(f => '<button type="button" data-fzf="' + f + '" class="' + (FZ.foco === f ? 'on' : '') + '" title="' + FOCO_NOME[f] + '" aria-label="Foco ' + FOCO_NOME[f] + '"></button>').join('') + '</span>')
      + fzLinha('Película', 'Cobre a imagem com a cor do tema. Mais forte, mais fácil de ler.', fzRng('pelicula', 0, 100, 'Película'))
      + fzLinha('Painéis', 'Quanto os painéis cobrem o fundo. Em 100% ficam sólidos.', fzRng('paineis', 30, 100, 'Painéis'));
    if (m.tipo === 'video') h += '<div class="fz-sec">Vídeo</div>'
      + fzLinha('Quando você estiver em outro programa', '', '<span class="fz-seg">' + [['continuar', 'Continuar'], ['pausar', 'Pausar']].map(([v, n]) => '<button type="button" data-fzfora="' + v + '" class="' + (FZ.fora === v ? 'on' : '') + '">' + n + '</button>').join('') + '</span>')
      + fzLinha('Pausar na economia de bateria', 'Fora da tomada e com 20% de bateria ou menos.', fzSw('bateria', 'Pausar na economia de bateria'));
  }
  h += '<div class="fz-sec">Acessibilidade</div>' + fzLinha('Reduzir movimento', 'O vídeo de fundo fica parado e os efeitos que deslizam param.', fzSw('movimento', 'Reduzir movimento'))
    + '</div><div class="foot"><button type="button" class="btn2" data-x="1">Fechar</button></div></div>';
  $('dlg').innerHTML = h; $('dlg').hidden = false; ctlVideo();
}
$('fundoBtn').addEventListener('click', fzAbre);
$('fundoArq').addEventListener('change', ev => { addMidia(ev.target.files[0]); ev.target.value = ''; });
$('dlg').addEventListener('click', ev => {
  if (!fzAberto()) return;
  const t = ev.target, tira = t.closest('[data-fztira]'), tm = t.closest('[data-fzm]'), fo = t.closest('[data-fzf]'), fr = t.closest('[data-fzfora]'), sw = t.closest('[data-fzsw]');
  if (tira) { tiraMidia(tira.dataset.fztira); return; }
  if (tm) { FZ.midia = tm.dataset.fzm || null; salvaFz(); aplicaFundo(); fzAbre(); return; }
  if (t.closest('[data-fzadd]')) { $('fundoArq').click(); return; }
  if (fo) { FZ.foco = fo.dataset.fzf; salvaFz(); aplicaFundo(); fzAbre(); return; }
  if (fr) { FZ.fora = fr.dataset.fzfora; salvaFz(); fzAbre(); return; }
  if (sw) { FZ[sw.dataset.fzsw] = !FZ[sw.dataset.fzsw]; salvaFz(); aplicaFundo(); fzAbre(); }
});
$('dlg').addEventListener('keydown', ev => { const t = ev.target.closest('.fz-tile'); if (t && ev.target === t && (ev.key === 'Enter' || ev.key === ' ')) { ev.preventDefault(); t.click(); } });
$('dlg').addEventListener('input', ev => { const r = ev.target.closest('[data-fzr]'); if (!r) return;
  FZ[r.dataset.fzr] = +r.value; $('fzv-' + r.dataset.fzr).textContent = r.value + '%'; salvaFz(); aplicaFundo(); });
// arrastar uma imagem ou um video do Windows para a janela (sem isso o navegador abriria o arquivo no lugar do catalogo)
const temArquivo = ev => ev.dataTransfer && Array.from(ev.dataTransfer.types || []).includes('Files');
document.addEventListener('dragover', ev => { if (temArquivo(ev)) { ev.preventDefault(); ev.dataTransfer.dropEffect = 'copy'; } });
document.addEventListener('drop', ev => { if (!temArquivo(ev)) return; ev.preventDefault();
  const f = Array.from(ev.dataTransfer.files).find(x => x.type.startsWith('image/') || x.type.startsWith('video/'));
  if (f) addMidia(f); else toast('Para o fundo, arraste uma imagem ou um vídeo.'); });
window.addEventListener('blur', () => { foraApp = true; ctlVideo(); });
window.addEventListener('focus', () => { foraApp = false; ctlVideo(); });
document.addEventListener('visibilitychange', ctlVideo);
// economia de bateria: o navegador nao diz quando ela liga; o Windows liga sozinho com 20% (padrao), entao vale fora da tomada e com 20% ou menos
if (navigator.getBattery) navigator.getBattery().then(b => { const v = () => { bateriaBaixa = !b.charging && b.level <= 0.2; ctlVideo(); };
  b.addEventListener('chargingchange', v); b.addEventListener('levelchange', v); v(); }).catch(() => {});
aplicaFundo();
idb('readonly', s => s.getAll()).then(l => { MIDIAS = FIXAS.concat((l || []).sort((a, b) => a.data - b.data)); aplicaFundo(); }).catch(() => {});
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
import base64
_fundo = lambda f: base64.b64encode(open(os.path.join("fundos", f), "rb").read()).decode()      # dados/fundos: fundos que vem com o catalogo
page = page.replace("__ONDAS_MP4__", _fundo("ondas.mp4")).replace("__ONDAS_JPG__", _fundo("ondas.jpg"))
open(OUT, "w", encoding="utf-8").write(page.replace("__DATA__", data))
print("catalogo.html: %.2f MB" % (os.path.getsize(OUT) / 1e6))
