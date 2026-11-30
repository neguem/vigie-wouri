from cyber.photos_gps import lister_photos_gps, tableau_markdown
from vigie.base import Base


def test_liste_gps_associe_annonce_et_nom_du_partenaire(tmp_path):
    base = Base(tmp_path / "vigie.db")
    base.execute(
        "INSERT INTO partenaires VALUES (?, ?, ?, ?, ?)",
        ("P1", "Librairie du Wouri", "Douala", "/partenaires/p1", "2026-11-30"),
    )
    base.execute(
        "INSERT INTO annonces VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        ("A1", "Livre", "123", "P1", 5000, "bon état", "", "/annonce/a1", "", "2026-11-30"),
    )
    base.execute(
        """INSERT INTO photos (annonce, url, gps_lat, gps_lon, exif_appareil)
           VALUES ('A1', 'https://site.test/a1.jpg', 4.0511, 9.7679, 'Appareil test')"""
    )
    base.execute(
        """INSERT INTO photos (annonce, url, gps_lat, gps_lon)
           VALUES ('A1', 'https://site.test/a1-incomplete.jpg', 4.0, NULL)"""
    )

    photos = lister_photos_gps(base)

    assert photos == [{
        "annonce": "A1",
        "partenaire": "Librairie du Wouri",
        "gps_lat": 4.0511,
        "gps_lon": 9.7679,
        "appareil": "Appareil test",
        "url": "https://site.test/a1.jpg",
        "fichier": None,
    }]
    assert "| Annonce | Partenaire | Latitude | Longitude | Appareil |" in tableau_markdown(photos)


def test_tableau_signale_absence_de_donnees_gps():
    assert tableau_markdown([]) == "Aucune photo avec coordonnées GPS enregistrée dans la base."
