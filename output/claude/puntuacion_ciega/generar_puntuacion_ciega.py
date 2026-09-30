"""Genera el material de puntuación ciega de los campos de texto libre.

Mezcla las 30 salidas de Claude y las 30 del modelo local (modo forzado) en una
sola lista de 60 elementos, en orden aleatorio (semilla fija) y sin etiquetar.
"""
import csv, json, random, sys
from pathlib import Path

RESULTADOS = sys.argv[1]      # benchmarks/results_..._extraccion_v1_...json
GT_DIR = Path(sys.argv[2])    # data/ground_truth
TICKETS_DIR = Path(sys.argv[3])  # data/tickets
CLAUDE_DIR = Path(sys.argv[4])   # output/claude
SALIDA = Path(sys.argv[5])
CAMPOS = ["resumen", "producto", "accion"]
SEMILLA = 42

local = {e["ticket"]: e["forzado"]["extraido"]
         for e in json.load(open(RESULTADOS, encoding="utf-8"))["detalle"]}
items = []
for n in range(1, 31):
    k = f"ticket_{n:02d}"
    items.append((k, "claude", json.load(open(CLAUDE_DIR / f"{k}.json", encoding="utf-8"))))
    items.append((k, "local_forzado", local[k]))
random.Random(SEMILLA).shuffle(items)

SALIDA.mkdir(parents=True, exist_ok=True)
md = ["# Puntuación a ciegas de los campos de texto libre\n",
      "Puntúa `resumen`, `producto` y `accion` de cada elemento con el criterio de "
      "`docs/criterio_texto_libre.md` (1 / 0,5 / 0), comparando con el ground truth. "
      "No sabes de qué modelo viene cada respuesta. Apunta las notas en "
      "`puntuacion_ciega.csv`.\n"]
clave, filas = {}, []
for i, (k, quien, ext) in enumerate(items, 1):
    gt = json.load(open(GT_DIR / f"{k}.json", encoding="utf-8"))
    texto = (TICKETS_DIR / f"{k}.txt").read_text(encoding="utf-8").strip()
    clave[f"{i:02d}"] = {"ticket": k, "modelo": quien}
    filas.append([f"{i:02d}", "", "", ""])
    md.append(f"\n---\n\n## Elemento {i:02d}\n")
    md.append("**Ticket**\n\n" + "\n".join("> " + l for l in texto.splitlines()) + "\n")
    md.append("**Ground truth**\n")
    md += [f"- {c}: {gt[c]}" for c in CAMPOS]
    md.append("\n**Respuesta a puntuar**\n")
    md += [f"- {c}: {ext.get(c)}" for c in CAMPOS]
    md.append("")
(SALIDA / "puntuacion_ciega.md").write_text("\n".join(md), encoding="utf-8")
with open(SALIDA / "puntuacion_ciega.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["elemento", "resumen", "producto", "accion"])
    w.writerows(filas)
json.dump(clave, open(SALIDA / "clave_NO_ABRIR.json", "w", encoding="utf-8"),
          indent=1, ensure_ascii=False)
print(len(items), "elementos")
