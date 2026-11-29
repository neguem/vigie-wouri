"""Modèles Pydantic communs. Une donnée invalide n'est pas stockée : elle va dans la table rejets.
Chacun peut ajouter ici le modèle de sa partie (ex. réponse du modèle de vision pour la partie optionnelle)."""
import re
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator

RE_ISBN = re.compile(r"^(97[89])?\d{9}[\dX]$")


class Annonce(BaseModel):
    """Mission 2. À ajuster par le chef après observation des fiches (noms exacts, bloc JSON-LD)."""
    annonce: str = Field(min_length=1)              # identifiant de l'annonce sur le site
    titre: str = Field(min_length=1)
    isbn: str
    partenaire: str = Field(min_length=1)
    prix: int = Field(gt=0, lt=1_000_000)           # FCFA
    etat: Literal["neuf", "bon état", "usé"]
    description: Optional[str] = None
    url: str
    collecte_le: str

    @field_validator("isbn")
    @classmethod
    def isbn_valide(cls, v):
        v = v.replace("-", "").replace(" ", "").upper()
        if not RE_ISBN.match(v):
            raise ValueError(f"ISBN mal formé : {v!r}")
        return v

    @field_validator("etat", mode="before")
    @classmethod
    def etat_normalise(cls, v):
        return v.strip().lower() if isinstance(v, str) else v


class Photo(BaseModel):
    annonce: str
    url: str
    largeur: Optional[int] = Field(default=None, gt=0)
