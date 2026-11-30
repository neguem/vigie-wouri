"""Mission 5 : photos presque identiques entre deux annonces (responsable : Lux_ou).

Réclamation des acheteurs : « j'ai reçu un autre livre que celui de la photo ». Un partenaire peut réutiliser
la photo d'une autre annonce (la sienne ou celle d'un concurrent), recadrée ou recompressée : les fichiers
diffèrent (SHA-256 différente) mais l'image est presque la même. L'empreinte perceptuelle (pHash, 64 bits,
calculée en mission 4) le révèle : deux images presque identiques ont des empreintes à faible distance de
Hamming (nombre de bits différents).

Règle : deux photos d'annonces DIFFÉRENTES dont la distance est <= SEUIL -> les deux annonces sont signalées
(table suspects, motif 'photo'). Les 3 tailles d'une même photo ont la même empreinte : on ne compare
qu'une empreinte par photo, et jamais une annonce avec elle-même. Les photos de ville des partenaires
sont exclues (ce ne sont pas des annonces).

SEUIL = 6 bits sur 64 (moins de 10 %) : à justifier avec l'échantillon de référence (ia/evaluation.py).
"""
from itertools import combinations

from .base import maintenant

SEUIL = 6


def distance(h1: str, h2: str) -> int:
    return bin(int(h1, 16) ^ int(h2, 16)).count("1")


def paires_suspectes(empreintes, seuil=SEUIL):
    """empreintes : [(annonce, phash)] -> [(annonce_a, annonce_b, distance)] pour des annonces différentes."""
    uniques = sorted(set(empreintes))
    trouves = {}
    for (a1, h1), (a2, h2) in combinations(uniques, 2):
        if a1 == a2:
            continue
        d = distance(h1, h2)
        cle = tuple(sorted((a1, a2)))
        if d <= seuil and (cle not in trouves or d < trouves[cle]):
            trouves[cle] = d
    return [(a, b, d) for (a, b), d in sorted(trouves.items())]


def executer(ctx) -> dict:
    empreintes = [(l["annonce"], l["phash"]) for l in ctx.base.lignes("""
        SELECT DISTINCT p.annonce, p.phash FROM photos p
        WHERE p.phash IS NOT NULL AND p.annonce IN (SELECT annonce FROM annonces)""")]
    horodatage = maintenant()
    ctx.base.execute("DELETE FROM suspects WHERE motif = 'photo' AND date LIKE ?", (horodatage[:10] + "%",))
    paires = paires_suspectes(empreintes)
    for a, b, d in paires:
        for x, y in ((a, b), (b, a)):
            ctx.base.execute("INSERT OR REPLACE INTO suspects VALUES (?,?,?,?)",
                             (x, "photo", f"photo presque identique à celle de {y} (distance {d}/64)", horodatage))
    return {"photos_comparees": len(set(empreintes)), "paires": len(paires),
            "annonces_signalees": len({x for p in paires for x in p[:2]})}
