"""Mission 6 (rapport) et volet ASI (purge, alerte), testés sans le site sur une base remplie à la main."""
import datetime as dt
import os
import time

from asi.alerte import message_alerte
from asi.purge import purger
from vigie import rapport
from vigie.__main__ import Contexte
from vigie.base import Base, aujourdhui
from vigie.config import Config


def contexte(tmp_path):
    cfg = Config()
    cfg.dossier_rapports = tmp_path / "rapports"
    return Contexte(cfg, Base(tmp_path / "v.db"), "EXEC1")


def remplir(b, tmp_path):
    jour = aujourdhui()
    capture = tmp_path / "A1.png"
    capture.write_bytes(b"\x89PNG faux")
    b.execute("INSERT INTO annonces VALUES ('A1','Titre <b>','9782916843353','La Case',15000,'neuf',NULL,"
              "'http://x/a1',NULL,?)", (jour,))
    b.execute("INSERT INTO captures VALUES ('A1',?,'abc',?, 'http://x/a1','chromium')", (str(capture), jour + "T06:00"))
    b.execute("INSERT INTO verifications VALUES ('A1',15000,12000,-3000,'suspect','binarisation',?)", (jour + "T06:01",))
    b.execute("INSERT INTO suspects VALUES ('A1','prix','prix lu 12000',?)", (jour + "T06:01",))
    b.execute("INSERT INTO photos (annonce,url,largeur,gps_lat,gps_lon,exif_appareil) "
              "VALUES ('A1','http://x/p.jpg',800,4.0511,9.7679,'Tecno Spark')")
    b.execute("INSERT INTO commons (titre,ville,page,credit,licence) VALUES "
              "('File:Douala.jpg','Douala','https://commons/p','Photo : X, CC BY-SA 4.0','CC BY-SA 4.0')")
    b.execute("INSERT INTO etapes VALUES ('EXEC1','captures',?,1.5,'erreur',NULL,'TimeoutError: page')", (jour,))


def test_rapport_contient_tout_ce_que_demande_le_sujet(tmp_path):
    ctx = contexte(tmp_path)
    remplir(ctx.base, tmp_path)
    rapport.executer(ctx)
    page = (ctx.cfg.dossier_rapports / "rapport_dernier.html").read_text(encoding="utf-8")
    assert "Annonces collectées" in page and "Captures" in page          # nombres traités
    assert "prix affiché différent" in page and "<img" in page            # signalée AVEC sa capture
    assert "4.05110" in page and "Tecno Spark" in page                     # photo GPS
    assert "CC BY-SA 4.0" in page and "page de description" in page        # Commons + crédit
    assert "TimeoutError" in page                                          # erreurs
    assert "Titre &lt;b&gt;" in page                                       # texte du site échappé


def test_purge_captures_anciennes_et_annonces_retirees(tmp_path):
    b = Base(tmp_path / "v.db")
    ancienne, recente, photo = (tmp_path / n for n in ("vieille.png", "recente.png", "a2.jpg"))
    for f in (ancienne, recente, photo):
        f.write_bytes(b"x" * 10)
    auj = dt.date(2026, 12, 31)
    b.execute("INSERT INTO captures VALUES ('A1',?,'h','2026-11-20T06:00','u','chromium')", (str(ancienne),))
    b.execute("INSERT INTO captures VALUES ('A1',?,'h','2026-12-30T06:00','u','chromium')", (str(recente),))
    # A2 collectée la veille mais plus aujourd'hui : retirée du site
    b.execute("INSERT INTO annonces (annonce, collecte_le) VALUES ('A1','2026-12-31'),('A2','2026-12-30')")
    b.execute("INSERT INTO photos (annonce,url,fichier) VALUES ('A2','u2',?)", (str(photo),))

    simu = purger(b, 30, simulation=True, aujourdhui=auj)
    assert (simu["captures"], simu["images"]) == (1, 1) and ancienne.exists()   # simulation : rien supprimé

    purger(b, 30, aujourdhui=auj)
    assert not ancienne.exists() and recente.exists() and not photo.exists()
    assert b.lignes("SELECT COUNT(*) n FROM captures")[0]["n"] == 1
    assert b.lignes("SELECT fichier FROM photos")[0]["fichier"] is None         # historique gardé


def test_message_alerte_liste_les_etapes_en_erreur(tmp_path):
    b = Base(tmp_path / "v.db")
    assert "aucune exécution" in message_alerte(b, "G03")
    b.execute("INSERT INTO etapes VALUES ('E9','annonces','t',3,'erreur',NULL,'RuntimeError: Scrapy')")
    texte = message_alerte(b, "G03")
    assert "E9" in texte and "annonces : RuntimeError: Scrapy" in texte
