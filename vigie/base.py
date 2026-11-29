"""Base SQLite de la Vigie (créée automatiquement si absente).

Les clés primaires et les UPSERT garantissent qu'une seconde exécution le même jour
ne crée pas de doublons (exigence de la mission 6).
"""
import sqlite3
import time
from pathlib import Path

SCHEMA = """
-- Mission 1 : chaque requête envoyée, vers Wouri comme vers Commons
CREATE TABLE IF NOT EXISTS requetes (
    source TEXT, url TEXT, statut INTEGER, octets INTEGER, duree_ms INTEGER, date TEXT);

-- Mission 2 : jetons de contrôle (HTML, métadonnées d'image ou rendu visuel)
CREATE TABLE IF NOT EXISTS controles (
    chemin TEXT, jeton TEXT, jour TEXT, source TEXT,
    PRIMARY KEY (chemin, jour, source));

-- Mission 2 : annonces, partenaires, rejets Pydantic
CREATE TABLE IF NOT EXISTS annonces (
    annonce TEXT, titre TEXT, isbn TEXT, partenaire TEXT, prix INTEGER, etat TEXT,
    description TEXT, url TEXT, jsonld TEXT, collecte_le TEXT,
    PRIMARY KEY (annonce, collecte_le));
CREATE TABLE IF NOT EXISTS partenaires (
    partenaire TEXT, nom TEXT, ville TEXT, url TEXT, collecte_le TEXT,
    PRIMARY KEY (partenaire, collecte_le));
CREATE TABLE IF NOT EXISTS rejets (
    url TEXT, erreur TEXT, donnees TEXT, date TEXT);

-- Missions 2, 3 et 4 : photos (toutes les tailles du srcset) puis résultat du téléchargement
CREATE TABLE IF NOT EXISTS photos (
    annonce TEXT, url TEXT, largeur INTEGER,
    decouverte_par TEXT,                       -- scrapy | playwright
    fichier TEXT, type TEXT, octets INTEGER, etag TEXT,
    sha256 TEXT, phash TEXT,
    exif_appareil TEXT, exif_date TEXT, gps_lat REAL, gps_lon REAL,
    telecharge_le TEXT,
    PRIMARY KEY (annonce, url));

-- Mission 3 : captures d'écran et statistiques de l'espace partenaire
CREATE TABLE IF NOT EXISTS captures (
    annonce TEXT, chemin TEXT, sha256 TEXT, date TEXT, url TEXT, navigateur TEXT,
    PRIMARY KEY (annonce, date));
CREATE TABLE IF NOT EXISTS stats_partenaire (
    cle TEXT, valeur TEXT, date TEXT, PRIMARY KEY (cle, date));

-- Mission 4 : images de Wikimedia Commons retenues
CREATE TABLE IF NOT EXISTS commons (
    titre TEXT PRIMARY KEY, ville TEXT, page TEXT, url_miniature TEXT, largeur INTEGER,
    sha1 TEXT, licence TEXT, auteur TEXT, credit TEXT,
    fichier TEXT, sha256 TEXT, phash TEXT, etag TEXT, collecte_le TEXT);

-- Mission 5 : lecture des captures
CREATE TABLE IF NOT EXISTS verifications (
    annonce TEXT, prix_saisi INTEGER, prix_lu INTEGER, ecart INTEGER, statut TEXT,
    pretraitement TEXT, date TEXT, PRIMARY KEY (annonce, date));
CREATE TABLE IF NOT EXISTS suspects (
    annonce TEXT, motif TEXT, detail TEXT, date TEXT, PRIMARY KEY (annonce, motif, date));

-- Mission 6 / volet ASI : déroulement de chaque exécution
CREATE TABLE IF NOT EXISTS etapes (
    execution TEXT, etape TEXT, debut TEXT, duree_s REAL, statut TEXT, bilan TEXT, erreur TEXT);
"""


def maintenant():
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def aujourdhui():
    return time.strftime("%Y-%m-%d")


class Base:
    def __init__(self, chemin: Path):
        self.db = sqlite3.connect(chemin, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    def execute(self, sql, params=()):
        cur = self.db.execute(sql, params)
        self.db.commit()
        return cur

    def lignes(self, sql, params=()):
        return [dict(r) for r in self.db.execute(sql, params).fetchall()]

    def requete(self, source, url, statut, octets, duree_ms):
        self.execute("INSERT INTO requetes VALUES (?,?,?,?,?,?)",
                     (source, url, statut, octets, duree_ms, maintenant()))

    def controle(self, chemin, jeton, source, jour=None):
        if jeton:
            self.execute("INSERT OR REPLACE INTO controles VALUES (?,?,?,?)",
                         (chemin, jeton, jour or aujourdhui(), source))
