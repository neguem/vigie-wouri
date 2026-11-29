"""Tests de la base commune : schéma, absence de doublons, chaque étape branchée sur la commande unique."""
import importlib

import pytest
from pydantic import ValidationError

from vigie.__main__ import ETAPES
from vigie.base import Base
from vigie.modeles import Annonce


def test_tables_du_sujet(tmp_path):
    base = Base(tmp_path / "v.db")
    tables = {r["name"] for r in base.lignes("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"requetes", "controles", "photos", "captures", "verifications"} <= tables
    colonnes = {t: [c["name"] for c in base.lignes(f"PRAGMA table_info({t})")] for t in tables}
    assert colonnes["requetes"] == ["source", "url", "statut", "octets", "duree_ms", "date"]
    assert colonnes["controles"] == ["chemin", "jeton", "jour", "source"]
    assert colonnes["captures"] == ["annonce", "chemin", "sha256", "date", "url", "navigateur"]
    assert colonnes["photos"][:3] == ["annonce", "url", "largeur"]
    assert colonnes["verifications"][:5] == ["annonce", "prix_saisi", "prix_lu", "ecart", "statut"]


def test_pas_de_doublon_de_jeton_le_meme_jour(tmp_path):
    base = Base(tmp_path / "v.db")
    for _ in range(2):
        base.controle("/annonce/1", "abc", "html", jour="2026-11-29")
    assert len(base.lignes("SELECT * FROM controles")) == 1


def test_annonce_invalide_rejetee():
    with pytest.raises(ValidationError):
        Annonce(annonce="A1", titre="T", isbn="123", partenaire="P", prix=1000, etat="neuf",
                url="/a/1", collecte_le="2026-11-29")


@pytest.mark.parametrize("nom", [e[0] for e in ETAPES])
def test_chaque_etape_expose_executer(nom):
    assert callable(importlib.import_module(f"vigie.{nom}").executer)
