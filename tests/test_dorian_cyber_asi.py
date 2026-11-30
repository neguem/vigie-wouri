"""Volet cyber (robot du 14 novembre, détection) et volet ASI (mesures, miniatures) de Dorian, sans le site.

Le journal de test est un extrait du vrai journal du 14 novembre (mode entraînement G00) :
400 requêtes du robot, toutes celles d'un visiteur humain très rapide (le piège), du robot d'indexation
bingbot et de 5 visiteurs ordinaires.
"""
import datetime as dt
from pathlib import Path

from PIL import Image

from asi.mesures import bilan_304, fenetre_execution, rapport_markdown
from asi.miniatures import creer_miniature
from cyber.detection import detecter
from cyber.journaux import lire_journal, lire_ligne
from cyber.robot_14_novembre import profils, regles_robots, robot_de_l_incident
from vigie.base import Base
from vigie.config import Config

FIX = Path(__file__).parent / "fixtures"
ROBOT = "102.244.103.130"
HUMAIN_RAPIDE = "41.202.210.191"


def journal():
    requetes, illisibles = lire_journal(FIX / "journal_extrait.log")
    assert illisibles == 0
    return requetes, regles_robots(FIX / "robots_wouri.txt")


def test_lecture_d_une_ligne():
    r = lire_ligne('1.2.3.4 - - [14/Nov/2026:14:03:19 +0100] "GET /images/originaux/a.jpg HTTP/1.1" 200 512 "-" "UA test"')
    assert (r.ip, r.chemin, r.statut, r.octets, r.referer, r.ua) == ("1.2.3.4", "/images/originaux/a.jpg", 200, 512, "-", "UA test")
    assert r.date.hour == 14
    assert lire_ligne("ligne abîmée") is None


def test_chiffres_du_robot():
    requetes, robots = journal()
    p = robot_de_l_incident(profils(requetes, robots))
    assert p.ip == ROBOT and "Chrome/141" in p.user_agent      # se fait passer pour un navigateur
    assert p.debit_max_minute > 60 and p.part_images > 0.5
    assert p.interdites > 0 and all(a.startswith("/images/originaux/") for a in p.adresses_interdites)
    assert p.robots_txt == 0 and p.statiques == 0


def test_detection_signale_le_robot_et_aucun_humain():
    requetes, robots = journal()
    signales = [p.ip for p, _ in detecter(requetes, robots)]
    assert signales == [ROBOT]
    assert not any("bingbot" in r.ua and r.ip in signales for r in requetes)   # robot d'indexation non signalé


def test_le_debit_seul_signalerait_un_humain():
    """Le piège : une règle sur le débit seul donnerait un faux positif."""
    requetes, robots = journal()
    tous = profils(requetes, robots)
    assert tous[HUMAIN_RAPIDE].debit_max_minute > 60          # humain pressé : plus de 60 requêtes / minute
    assert tous[HUMAIN_RAPIDE].statiques > 0                   # mais il charge les pages comme un navigateur


def test_miniature_proportions_sans_metadonnees(tmp_path):
    source = tmp_path / "capture.png"
    im = Image.new("RGBA", (1000, 760), (255, 0, 0, 128))
    exif = Image.Exif()
    exif[0x010F] = "Appareil secret"                          # Make
    im.save(source, exif=exif)
    m = creer_miniature(source, tmp_path / "mini", 320)
    with Image.open(m) as r:
        assert r.size == (320, 243) and r.format == "JPEG"
        assert len(r.getexif()) == 0
    assert creer_miniature(source, tmp_path / "mini", 320) == m   # pas recréée


def test_mesures_304_et_durees(tmp_path):
    cfg = Config()
    for nom in ("dossier_images", "dossier_captures", "dossier_rapports", "dossier_logs"):
        setattr(cfg, nom, tmp_path / nom)
        (tmp_path / nom).mkdir()
    (tmp_path / "dossier_captures" / "a.png").write_bytes(b"x" * 2048)
    b = Base(tmp_path / "v.db")
    debut = dt.datetime(2026, 11, 30, 6, 0, 0)
    b.execute("INSERT INTO etapes VALUES ('E2','annonces',?,10.0,'ok',NULL,NULL)", (debut.isoformat(timespec="seconds"),))
    b.execute("INSERT INTO etapes VALUES ('E2','telechargement',?,5.0,'ok',NULL,NULL)",
              ((debut + dt.timedelta(seconds=10)).isoformat(timespec="seconds"),))
    b.execute("INSERT INTO photos (annonce, url, octets) VALUES ('A1','http://s/p1.jpg',30000),('A1','http://s/p2.jpg',20000)")
    for url, statut, octets in (("http://s/p1.jpg", 304, 0), ("http://s/p2.jpg", 304, 0), ("http://s/p3.jpg", 200, 5000)):
        b.execute("INSERT INTO requetes VALUES ('wouri',?,?,?,3,'2026-11-30T06:00:12')", (url, statut, octets))

    execution, d, f = fenetre_execution(b)
    assert execution == "E2" and f == "2026-11-30T06:00:15"
    assert bilan_304(b, d, f) == {"reponses_304": 2, "octets_economises": 50000, "requetes": 3, "octets_recus": 5000}
    texte = rapport_markdown(cfg, b)
    assert "telechargement" in texte and "| Captures | 1 | 2.0 Ko |" in texte and "48.8 Ko" in texte
