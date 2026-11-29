"""Configuration de la Vigie.

Tous les identifiants et adresses de contact viennent du fichier .env (jamais versionné, voir .gitignore).
Rien de secret n'est écrit dans le code.
"""
import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

RACINE = Path(__file__).resolve().parent.parent
load_dotenv(RACINE / ".env")


def env(nom, defaut=None):
    return os.environ.get(nom, defaut)


@dataclass
class Config:
    groupe: str = field(default_factory=lambda: env("WOURI_GROUPE", "G00"))
    url_wouri: str = field(default_factory=lambda: env("WOURI_URL", "http://127.0.0.1:8000").rstrip("/"))
    courriel: str = field(default_factory=lambda: env("VIGIE_COURRIEL", "contact@exemple.cm"))
    identifiant: str = field(default_factory=lambda: env("WOURI_IDENTIFIANT", env("WOURI_GROUPE", "G00")))
    mot_de_passe: str = field(default_factory=lambda: env("WOURI_MOT_DE_PASSE", ""))
    url_commons: str = "https://commons.wikimedia.org/w/api.php"
    # politesse : délai minimal entre deux requêtes (le Crawl-delay du robots.txt l'emporte s'il est plus grand)
    delai_wouri: float = field(default_factory=lambda: float(env("DELAI_WOURI", "0.5")))
    delai_commons: float = field(default_factory=lambda: float(env("DELAI_COMMONS", "1.0")))
    simultanees_wouri: int = field(default_factory=lambda: int(env("SIMULTANEES_WOURI", "2")))
    simultanees_commons: int = 3          # imposé par la politique Wikimedia : 3 au plus
    dossier_donnees: Path = RACINE / "donnees"
    dossier_images: Path = RACINE / "donnees" / "images"
    dossier_captures: Path = RACINE / "donnees" / "captures"
    dossier_rapports: Path = RACINE / "rapports"
    dossier_logs: Path = RACINE / "logs"

    @property
    def ua_wouri(self) -> str:
        # format imposé par le sujet
        return f"VigieWouri/1.0 (+{self.groupe}; {self.courriel})"

    @property
    def ua_commons(self) -> str:
        # politique User-Agent de Wikimedia : nom de l'outil/version (moyen de contact) bibliothèque/version
        import httpx2
        return f"VigieWouri/1.0 (TP KEYCE {self.groupe}; {self.courriel}) httpx2/{httpx2.__version__}"

    @property
    def base_sqlite(self) -> Path:
        return self.dossier_donnees / "vigie.db"

    def preparer(self):
        for d in (self.dossier_donnees, self.dossier_images, self.dossier_captures,
                  self.dossier_rapports, self.dossier_logs):
            d.mkdir(parents=True, exist_ok=True)
        return self
