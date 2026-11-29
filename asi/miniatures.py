"""Volet ASI : miniatures pour le rapport.

Responsable : Dorian
À faire :
Générer des miniatures (Pillow) des captures et photos affichées dans le rapport.

Interface attendue par vigie/rapport.py (déjà branchée, à respecter) :
    creer_miniature(source: Path, dossier: Path, largeur: int = 320) -> Path
Elle écrit la miniature dans `dossier` et renvoie son chemin (ne pas la recréer si elle existe déjà).
Tant qu'elle lève NotImplementedError, le rapport affiche l'image d'origine réduite par le navigateur.
"""
from pathlib import Path


def creer_miniature(source: Path, dossier: Path, largeur: int = 320) -> Path:
    raise NotImplementedError


if __name__ == "__main__":
    raise SystemExit("À FAIRE (Dorian)")
