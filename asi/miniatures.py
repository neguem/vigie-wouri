"""Volet ASI : miniatures pour le rapport (responsable : Dorian).

Le rapport (vigie/rapport.py) appelle creer_miniature() pour chaque capture et photo qu'il affiche :
une capture fait environ 200 Ko, sa miniature JPEG de 320 px environ 15 Ko : le rapport reste léger.

    creer_miniature(source, dossier, largeur=320) -> Path
- garde les proportions (Image.thumbnail), ne grossit jamais une petite image ;
- convertit en RVB (les PNG avec transparence ne passent pas en JPEG) ;
- n'écrit pas de métadonnées (aucune donnée EXIF / GPS recopiée dans le rapport) ;
- ne recrée pas une miniature déjà à jour (plus récente que la source).

Usage autonome :  python -m asi.miniatures dossier_source [--largeur 320]
"""
import argparse
from pathlib import Path

from PIL import Image

QUALITE = 80


def creer_miniature(source: Path, dossier: Path, largeur: int = 320) -> Path:
    source, dossier = Path(source), Path(dossier)
    dossier.mkdir(parents=True, exist_ok=True)
    cible = dossier / f"{source.stem}_{largeur}.jpg"
    if cible.exists() and cible.stat().st_mtime >= source.stat().st_mtime:
        return cible
    with Image.open(source) as im:
        im = im.convert("RGB")                       # supprime la transparence et le mode palette
        im.thumbnail((largeur, largeur * 10))         # largeur imposée, hauteur proportionnelle
        im.save(cible, "JPEG", quality=QUALITE, optimize=True)   # sans exif= : aucune métadonnée copiée
    return cible


def main(argv=None):
    ap = argparse.ArgumentParser(prog="asi.miniatures")
    ap.add_argument("dossier")
    ap.add_argument("--largeur", type=int, default=320)
    args = ap.parse_args(argv)
    sources = [f for f in Path(args.dossier).iterdir() if f.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")]
    sortie = Path(args.dossier) / "miniatures"
    avant = sum(f.stat().st_size for f in sources)
    apres = sum(creer_miniature(f, sortie, args.largeur).stat().st_size for f in sources)
    print(f"{len(sources)} miniatures dans {sortie} : {avant / 1e6:.1f} Mo -> {apres / 1e6:.1f} Mo")


if __name__ == "__main__":
    main()
