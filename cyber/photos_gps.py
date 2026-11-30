"""Liste les photos dont les métadonnées EXIF contiennent une position GPS."""
import argparse

from vigie.base import Base
from vigie.config import Config


def lister_photos_gps(base: Base) -> list[dict]:
    return base.lignes("""
        SELECT p.annonce,
               COALESCE(pa.nom, a.partenaire, '') AS partenaire,
               p.gps_lat, p.gps_lon,
               COALESCE(p.exif_appareil, 'inconnu') AS appareil,
               p.url, p.fichier
        FROM photos AS p
        LEFT JOIN annonces AS a
          ON a.annonce = p.annonce
         AND a.collecte_le = (
             SELECT MAX(a2.collecte_le)
             FROM annonces AS a2
             WHERE a2.annonce = p.annonce
         )
        LEFT JOIN partenaires AS pa
          ON pa.partenaire = COALESCE(a.partenaire, p.annonce)
         AND pa.collecte_le = (
             SELECT MAX(pa2.collecte_le)
             FROM partenaires AS pa2
             WHERE pa2.partenaire = COALESCE(a.partenaire, p.annonce)
         )
        WHERE p.gps_lat IS NOT NULL AND p.gps_lon IS NOT NULL
        ORDER BY p.annonce, p.url
    """)


def tableau_markdown(photos: list[dict]) -> str:
    if not photos:
        return "Aucune photo avec coordonnées GPS enregistrée dans la base."
    lignes = [
        "| Annonce | Partenaire | Latitude | Longitude | Appareil |",
        "|---|---|---:|---:|---|",
    ]
    for photo in photos:
        lignes.append(
            f"| {photo['annonce']} | {photo['partenaire']} | "
            f"{photo['gps_lat']:.6f} | {photo['gps_lon']:.6f} | {photo['appareil']} |"
        )
    return "\n".join(lignes)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="cyber.photos_gps")
    parser.add_argument(
        "--db",
        help="chemin vers la base SQLite (par défaut donnees/vigie.db)",
    )
    args = parser.parse_args(argv)
    cfg = Config().preparer()
    base = Base(args.db or cfg.base_sqlite)
    print(tableau_markdown(lister_photos_gps(base)))


if __name__ == "__main__":
    main()
