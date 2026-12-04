"""Imagem da peca feita a partir do proprio STEP, para pecas que nao tem foto propria em nenhum site (a foto herdada da pagina mostrava o kit ou outra peca).
uso: python3 foto_do_modelo.py "<nome n da peca>" ...  -> grava ../../fotos/<n sem caracteres especiais>.png (500x500, fundo branco)
Precisa de internet (baixa o STEP pelo manifesto) e do OCP (pip install cadquery-ocp) e matplotlib. O build usa a imagem por dados/fotos_pecas.json."""
import io, json, os, re, sys, urllib.parse, urllib.request, zipfile
import numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from OCP.STEPControl import STEPControl_Reader
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE
from OCP.TopoDS import TopoDS
from OCP.BRep import BRep_Tool
from OCP.TopLoc import TopLoc_Location

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(AQUI, "..", ".."))
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"}

def arquivo_foto(n):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", n).strip("_")[:90] + ".png"

def baixa_step(e):
    dados = urllib.request.urlopen(urllib.request.Request(urllib.parse.quote(e["u"], safe=":/?=&%~+"), headers=UA), timeout=180).read()
    for nome in e.get("c") or []:                     # cadeia de entradas dentro de zips
        z = zipfile.ZipFile(io.BytesIO(dados))
        alvo = next(i for i in z.namelist() if i.lower() == nome.lower())
        dados = z.read(alvo)
    return dados

def triangulos(caminho):
    r = STEPControl_Reader(); r.ReadFile(caminho); r.TransferRoots(); sh = r.OneShape()
    BRepMesh_IncrementalMesh(sh, 0.3, False, 0.3)
    T = []; ex = TopExp_Explorer(sh, TopAbs_FACE)
    while ex.More():
        f = (TopoDS.Face_s if hasattr(TopoDS, "Face_s") else TopoDS.Face)(ex.Current()); loc = TopLoc_Location()
        t = BRep_Tool.Triangulation_s(f, loc)
        if t:
            tr = loc.Transformation()
            P = np.array([[p.X(), p.Y(), p.Z()] for p in (t.Node(k).Transformed(tr) for k in range(1, t.NbNodes() + 1))])
            for k in range(1, t.NbTriangles() + 1):
                a, b, c = t.Triangle(k).Get(); T.append(P[[a - 1, b - 1, c - 1]])
        ex.Next()
    return np.array(T)

def desenha(T, saida, elev=24, azim=-58):
    fig = plt.figure(figsize=(5, 5), dpi=100); fig.patch.set_facecolor("white")
    ax = fig.add_axes([0, 0, 1, 1], projection="3d"); ax.set_axis_off(); ax.set_facecolor("white")
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    luzes = [(np.array([0.3, -0.5, 0.8]), 0.55), (np.array([-0.6, 0.2, 0.4]), 0.25), (np.array([0.5, 0.6, -0.2]), 0.15)]
    g = 0.25 + sum(w * np.abs(n @ (l / np.linalg.norm(l))) for l, w in luzes)
    g = np.clip(g, 0, 1)
    cor = np.stack([g * 0.80, g * 0.83, g * 0.88, np.ones_like(g)], 1)
    ax.add_collection3d(Poly3DCollection(T, facecolors=cor, edgecolor=cor, linewidths=0.05))
    m = T.reshape(-1, 3); c = (m.max(0) + m.min(0)) / 2; s = (m.max(0) - m.min(0)).max() / 2 * 0.82
    ax.set_xlim(c[0] - s, c[0] + s); ax.set_ylim(c[1] - s, c[1] + s); ax.set_zlim(c[2] - s, c[2] + s)
    ax.set_box_aspect((1, 1, 1)); ax.view_init(elev, azim)
    fig.savefig(saida, dpi=100, facecolor="white"); plt.close(fig)

if __name__ == "__main__":
    man = json.load(open(os.path.join(RAIZ, "manifesto.json"), encoding="utf-8"))
    os.makedirs(os.path.join(RAIZ, "fotos"), exist_ok=True)
    tmp = os.path.join(os.environ.get("TMPDIR", "/tmp"), "foto_modelo.step")
    for n in sys.argv[1:]:
        saida = os.path.join(RAIZ, "fotos", arquivo_foto(n))
        if os.path.exists(saida): print("ja existe:", saida); continue
        try:
            e = next(x for x in man if x["d"].rsplit("/", 1)[1][:-5] == n)
            open(tmp, "wb").write(baixa_step(e))
            desenha(triangulos(tmp), saida)
            print(saida)
        except Exception as erro: print("ERRO", n, erro)
