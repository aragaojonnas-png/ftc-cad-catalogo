"""Agrupa pecas do catalogo em familias (mesmo produto, so muda um numero ou uma opcao: 18T/20T/22T, 440mm/408mm...).
Para cada peca devolve a familia, o titulo da familia (sem a parte que muda) e o rotulo da variacao (a parte que muda).
Correcoes feitas a mao ficam em dados/familias_nomes.json (ver aplicar_ajustes)."""
import collections, json, os, re

_AQUI = os.path.dirname(os.path.abspath(__file__))
# lugares do cartao onde cada atributo aparece (chaves usadas em dados/familias_nomes.json, na ordem de exibicao)
CATEGORIAS = [("medida", "Medida"), ("eixo", "Eixo/furo"), ("material", "Material/dureza"), ("lado", "Lado/versão/posição"), ("pacote", "Pacote"), ("outros", "Outros")]
_DEPOIS = {"pack", "packs", "tooth", "teeth", "dentes", "dente", "pcs", "pc", "pos", "stage", "stages", "pol", "degree", "degrees"}   # "50 Pack", "18 Tooth", "62 dentes"
_ANTES = {"série", "serie", "series", "qty", "stage", "length", "width"}                                                     # "Série 1512", "QTY 2"
_CODIGO = re.compile(r"^(\d{4}-\d{4}-\d{4}|REV-\d\d-\d{4}[\w-]*|[A-Z]{2,5}-\d{3,5})\b[\s·-]*")
_NUM = re.compile(r"^\(?[\d.,/]+[)\],]*$")


def _chave(t):
    return re.sub(r"[(),\[\]]", "", t).lower()


def codigo_e_titulo(r):
    """codigo da peca e titulo limpo (sem o codigo na frente nem o [codigo] repetido no fim)"""
    n = r["n"]
    m = re.match(r"^(am-[0-9A-Za-z_-]+)\s+(.+)$", n, re.I) or re.match(r"^(.+?) - (.+)$", n)     # AndyMark: "am-3972 1 Stage SD - 57 Sport"
    cod, tit = (m.group(1), m.group(2)) if m else ("", n)
    t = r.get("dn") or tit
    return cod, re.sub(r"\s*\[[^\]]+\]\s*$", "", t).strip()


def _limpa_titulo(t):
    t = re.sub(r"(\s*-\s*)+$", "", t)
    t = re.sub(r"^(\s*-\s*)+", "", t)
    t = re.sub(r"(\s-)(\s-)+", r"\1", t)
    t = t.replace("( ", "(").replace(" )", ")").replace("()", "")
    return t.strip(" ,")


def _limpa_rotulo(l):
    l = re.sub(r"%20", " ", l)
    l = re.sub(r"^(-\s*)+|(\s*-)+$", "", l).strip(" ,")
    for a, b in ("()", "[]"):
        if l.count(a) != l.count(b): l = l.replace(a, "").replace(b, "")
    return l.strip(" ,")


def _natural(s):
    s = re.sub(r"(\d+(?:[.,]\d+)?)\s*m(?![a-zA-Z])", lambda m: str(float(m.group(1).replace(",", ".")) * 1000), s)     # 1m depois de 440mm
    return [(0, float(x.replace(",", "."))) if re.match(r"^\d", x) else (1, x.lower()) for x in re.findall(r"\d+(?:[.,]\d+)?|\D+", s)]


def _nome_familia(membros, titulos=None):
    """(titulo, [rotulos]) de uma familia: o que e comum a todas vira titulo, o que muda vira rotulo"""
    ts = [(t if titulos else codigo_e_titulo(r)[1]).split() for r, t in zip(membros, titulos or membros)]
    comum = set.intersection(*[{_chave(x) for x in t} for t in ts])
    absorvidas = []                       # palavras vizinhas de um numero (Pack, dentes...) que vao para o rotulo
    rot = []
    for t in ts:
        sel = {i for i, x in enumerate(t) if _chave(x) not in comum}
        extra, abs_ = set(sel), set()
        for i in sel:
            if _NUM.match(t[i]):
                if i + 1 < len(t) and _chave(t[i + 1]) in _DEPOIS and (i + 1) not in sel: extra.add(i + 1); abs_.add(_chave(t[i + 1]))
                elif i > 0 and _chave(t[i - 1]) in _ANTES and (i - 1) not in sel: extra.add(i - 1); abs_.add(_chave(t[i - 1]))
        absorvidas.append(abs_)
        rot.append(_limpa_rotulo(" ".join(t[i] for i in sorted(extra))))
    fora = set.intersection(*absorvidas) if absorvidas else set()      # absorvida em todas: sai do titulo
    tit = _limpa_titulo(" ".join(x for x in ts[0] if _chave(x) in comum and _chave(x) not in fora))
    return tit, rot


def _titulo_pagina(membros):
    t = (membros[0].get("t") or "").strip()
    return t if t and len(t.split()) <= 8 and "andymark" not in t.lower() and not re.search(r"\b(wheel|roda)\b.*\b(wheel|roda)\b", t.lower()) else ""


def _parece_codigo(x):                    # REV-21-2024, 2800-0004-0006, Grip-Wheel-3in-MAXSpline (18T, PG27 e 1-1/2in nao sao codigos)
    return bool(re.fullmatch(r"[A-Za-z0-9_.]+(?:-[A-Za-z0-9_.]+)+", x)) and bool(re.search(r"\d", x)) and len(x) >= 7


def _aplica_regras(regras, texto):
    for pat, tpl in regras:
        m = re.search(pat, texto)
        if m:
            r = tpl.format(*[g or "" for g in m.groups()])
            return re.sub(r"(\s*·\s*)+$|^\s*·\s*", "", re.sub(r"\s*·(\s*·)+", " ·", r)).strip()
    return None


def agrupar(linhas, alt=None):
    """linhas: linhas do catalogo (sem as da equipe); alt: {id(linha): nome da loja} para quando o nome do catalogo e so um codigo.
    Devolve {id(linha): (id_da_familia, titulo, rotulo, ordem)} so para as pecas que tem irmas."""
    alt = alt or {}
    cand = [r for r in linhas if not r.get("x")]
    fam = collections.defaultdict(list)
    for r in cand:
        if r.get("u"): fam[("u", r["m"], r["u"])].append(r)
    fam = {k: v for k, v in fam.items() if len(v) > 1}
    usadas = {id(r) for v in fam.values() for r in v}
    foto = collections.defaultdict(list)                          # pagina diferente mas foto igual e comeco de titulo igual (NeveRest...)
    for r in cand:
        if id(r) not in usadas and r.get("i"): foto[("i", r["m"], r["i"])].append(r)
    for k, v in foto.items():
        if len(v) > 1:
            ts = [codigo_e_titulo(r)[1].split() for r in v]
            if all(t[:2] == ts[0][:2] for t in ts): fam[k] = v
    ajustes = _ajustes()
    for chave, a in ajustes.items():                              # "desfazer": true -> a familia automatica junta pecas de aparencia diferente: volta tudo a ser avulsa (o que for igual e reagrupado com "agrupar")
        if a.get("desfazer"):
            for k in [k for k in fam if chave in "|".join(k)]: del fam[k]
    for chave, a in ajustes.items():                              # familias formadas a mao: "agrupar": {"fab": ..., "regex": ...} diz quais pecas avulsas entram
        g = a.get("agrupar")
        if not g: continue
        usadas = {id(r) for v in fam.values() for r in v}
        pat = re.compile(g.get("regex") or "")                      # regex sobre o titulo (sem o codigo)
        pc = re.compile(g.get("regex_cod") or "")                   # regex sobre o codigo da peca (opcional); as duas valem juntas
        pn = re.compile(g.get("regex_n") or "")                     # regex sobre o nome completo (n), para pecas do mesmo arquivo que so diferem pelo [codigo] do fim
        tomar = g.get("tomar")                                      # "tomar": true -> tambem pega pecas que ja estao numa familia automatica (para dividir uma familia em dois tipos)
        v = [r for r in cand if (tomar or id(r) not in usadas) and r["m"] == g["fab"] and pat.search(codigo_e_titulo(r)[1]) and pc.search(codigo_e_titulo(r)[0]) and pn.search(r["n"])]
        if len(v) > 1:
            if tomar:
                ids = {id(r) for r in v}
                for k in list(fam):
                    fam[k] = [r for r in fam[k] if id(r) not in ids]
                    if len(fam[k]) < 2: del fam[k]
            fam[("m", g["fab"], chave)] = v
    juntar = {}                                                   # "juntar": [chaves] -> familias do mesmo produto que a loja divide em paginas por faixa de tamanho viram um cartao so
    for chave, a in ajustes.items():
        for c in a.get("juntar", []):
            for k in fam:
                if c in "|".join(k): juntar[k] = chave
    saida, partes = {}, collections.defaultdict(list)
    for k, v in fam.items():
        fid = "|".join(k)
        aj = next((a for chave, a in ajustes.items() if chave in fid), {})
        tit, rot, comum, va = _nomeia(v, aj, alt)
        if k in juntar: partes[juntar[k]].append((v, rot, comum, va)); continue
        _grava(saida, fid, tit, v, rot, comum, va)
    for chave, ps in partes.items():                              # cada parte guarda os rotulos e atributos que ja tinha; o que nao e igual em todas sai do cartao e vai para cada linha
        comum = [c for c in ps[0][2] if all(c in p[2] for p in ps)]
        v, rot, va = [], [], []
        for pv, prot, pcomum, pva in ps:
            extra = [c for c in pcomum if c not in comum]
            for i, r in enumerate(pv):
                v.append(r); va.append(extra + pva[i])
                rot.append(" · ".join(x[1] for x in va[-1]) if extra else prot[i])
        _grava(saida, "j|" + chave, ajustes[chave]["titulo"], v, rot, comum, va)
    return saida


def _grava(saida, fid, tit, v, rot, comum, va):
    ordem = {i: n for n, i in enumerate(sorted(range(len(rot)), key=lambda i: _natural(rot[i])))}
    for i, r in enumerate(v): saida[id(r)] = (fid, tit, rot[i], ordem[i], comum, va[i])


def _nomeia(v, aj, alt):
    """titulo, rotulos, atributos comuns e atributos de cada linha de uma familia (ajustes a mao em aj)"""
    tit, rot = _nome_familia(v)
    pag = _titulo_pagina(v)
    if len(tit) < 4:                                          # pagina mistura produtos: titulo da pagina e rotulo = nome inteiro
        tit = pag or tit
        rot = [codigo_e_titulo(r)[1] for r in v]
    cods = [codigo_e_titulo(r)[0] for r in v]
    com_alt = [i for i, r in enumerate(v) if id(r) in alt]
    if len(com_alt) > 1 and any(not rot[i] or _parece_codigo(rot[i]) for i in com_alt):                     # nome do catalogo e so um codigo: usa o nome da loja
        r2 = _nome_familia([v[i] for i in com_alt], [alt[id(v[i])] for i in com_alt])[1]
        for i, x in zip(com_alt, r2):
            if x and (not rot[i] or _parece_codigo(rot[i])): rot[i] = x
    titulos = [codigo_e_titulo(r)[1] for r in v]
    for i, r in enumerate(v):                                 # ajustes feitos a mao (regras e rotulos fixos)
        novo = None
        if aj.get("regex"): novo = _aplica_regras(aj["regex"], titulos[i])
        if novo is None and aj.get("regex_cod"): novo = _aplica_regras(aj["regex_cod"], cods[i])
        for chave in (r["n"], cods[i], _sufixo_codigo(r, cods[i])):
            if chave in aj.get("rotulos", {}): novo = aj["rotulos"][chave]; break
        if novo: rot[i] = novo
    sem = [_CODIGO.sub("", x).strip() if _CODIGO.match(x) else x for x in rot]      # "5000-0002-0001 assembly" -> "assembly" (so onde sobra algo e nao repete)
    cont_sem = collections.Counter(sem)
    rot = [n if n and cont_sem[n] == 1 else x for x, n in zip(rot, sem)]
    vazios = [i for i, x in enumerate(rot) if not x]
    for i in vazios:                                          # rotulo vazio: codigo da peca; se so uma fica sem nome, e a versao padrao
        rot[i] = "Padrão" if len(vazios) == 1 and not _sufixo_codigo(v[i], cods[i]) else (_sufixo_codigo(v[i], cods[i]) or "variação %d" % (i + 1))
    if len(set(rot)) < len(rot):
        cont = collections.Counter(rot)
        rot = [x if cont[x] == 1 else (x + " · " + _sufixo_codigo(r, c)).strip(" ·") for x, r, c in zip(rot, v, cods)]
    tit = aj.get("titulo", tit)
    nomes = aj.get("nomes", {})                               # nome proprio para a categoria nas linhas (ex.: "outros" -> "Redução")
    comum = [[nome, aj["comum"][k]] for k, nome in CATEGORIAS if aj.get("comum", {}).get(k)]      # nome proprio so vale para o que muda de peca para peca
    linhas_aj = aj.get("linhas", {})
    va = []
    for i, r in enumerate(v):                                 # atributos escritos a mao, um lugar para cada coisa
        lin = next((linhas_aj[c] for c in (r["n"], cods[i], _sufixo_codigo(r, cods[i])) if c in linhas_aj), None)
        va.append([[nomes.get(k, nome), lin[k]] for k, nome in CATEGORIAS if lin and lin.get(k)] if lin else [])
        if va[-1]: rot[i] = " · ".join(x[1] for x in va[-1])
    rot = [re.sub(r"%20", " ", x) for x in rot]
    return tit, rot, comum, va


def _sufixo_codigo(r, cod):
    m = re.search(r"\[([^\]]+)\]\s*$", r.get("dn") or r["n"])           # goBILDA: "... [1120-0001-0048]"
    return m.group(1) if m else cod


def _ajustes():
    p = os.path.join(_AQUI, "dados", "familias_nomes.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}

