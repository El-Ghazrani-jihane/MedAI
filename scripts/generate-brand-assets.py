"""Génère le même emblème MedAI pour le web, l'icône et le bilan PDF."""
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
# Courbe de signal dans une bulle de dialogue : emblème original, sans croix.
S = 1024
image = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(image)
def box(coords):
    return tuple(round(x*S/100) for x in coords)
def points(coords):
    return [tuple(round(x*S/100) for x in p) for p in coords]
d.rounded_rectangle(box((0,0,100,100)),radius=round(S*.23),fill="#115c57")
# Soft raised panel and chat tail, a single coherent silhouette.
d.rounded_rectangle(box((18,20,82,73)),radius=round(S*.145),fill="#d9f3e8")
d.polygon(points([(31,67),(28,83),(48,72)]),fill="#d9f3e8")
line = [(27,48),(39,48),(45,35),(53,61),(61,43),(66,48),(74,48)]
d.line(points(line),fill="#115c57",width=round(S*.062),joint="curve")
for x,y in line:
    r=3.1
    d.ellipse(box((x-r,y-r,x+r,y+r)),fill="#115c57")
for n in (192,512):
    image.resize((n,n),Image.Resampling.LANCZOS).save(ROOT / "frontend" / "public" / f"medai-{n}.png",optimize=True)
# Le PDF utilise exactement le même fichier que l'interface.
(ROOT / "api" / "app" / "templates" / "medai-logo.png").write_bytes((ROOT / "frontend" / "public" / "medai-512.png").read_bytes())
