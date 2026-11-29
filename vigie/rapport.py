"""Mission 6 : rapport de l'exécution pour la modération et la DSI (responsable : Chef).

Écrit rapports/rapport_AAAA-MM-JJ_HHMMSS.html et rapports/rapport_dernier.html. Contenu exigé par le sujet :
nombre d'annonces, d'images et de captures traitées ; annonces signalées AVEC leur capture (miniature) ;
photos contenant une position GPS ; images Commons retenues avec leur mention de crédit ; erreurs de l'exécution.
Le rapport lit uniquement la base : il n'envoie aucune requête.
"""
import html
import logging
import os
import shutil
import time
from pathlib import Path

from .base import aujourdhui

log = logging.getLogger("vigie.rapport")

STYLE = """
body{font-family:system-ui,Segoe UI,Arial,sans-serif;max-width:1100px;margin:2rem auto;padding:0 1rem;color:#1b2a4a}
h1{margin-bottom:.2rem} h2{border-bottom:2px solid #1f3864;padding-bottom:.2rem;margin-top:2rem}
.sous{color:#666} table{border-collapse:collapse;width:100%;font-size:.92rem}
th,td{border:1px solid #c9d1e0;padding:.35rem .5rem;text-align:left;vertical-align:top}
th{background:#1f3864;color:#fff} tr:nth-child(even) td{background:#f2f4f8}
.chiffres{display:flex;gap:1rem;flex-wrap:wrap} .chiffre{border:1px solid #c9d1e0;border-radius:8px;padding:.6rem 1rem;min-width:9rem}
.chiffre b{display:block;font-size:1.6rem} img.mini{max-width:240px;height:auto;border:1px solid #ccc}
.ok{color:#1a7f37} .erreur{color:#b42318;font-weight:600} .a_faire{color:#9a6700} .vide{color:#888;font-style:italic}
"""


def e(v):
    return html.escape("" if v is None else str(v))


def tableau(entetes, lignes, vide="Aucune donnée."):
    if not lignes:
        return f'<p class="vide">{e(vide)}</p>'
    tete = "".join(f"<th>{e(h)}</th>" for h in entetes)
    corps = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in l) + "</tr>" for l in lignes)
    return f"<table><thead><tr>{tete}</tr></thead><tbody>{corps}</tbody></table>"


class Images:
    """Miniatures (asi/miniatures.py, Dorian) avec repli sur l'image d'origine."""
    def __init__(self, dossier_rapport: Path):
        self.dossier = dossier_rapport
        self.mini = dossier_rapport / "miniatures"
        try:
            from asi.miniatures import creer_miniature
            self.creer = creer_miniature
        except ImportError:
            self.creer = None

    def balise(self, chemin, alt=""):
        if not chemin or not Path(chemin).exists():
            return '<span class="vide">image absente</span>'
        source = Path(chemin)
        if self.creer:
            try:
                source = self.creer(source, self.mini)
            except NotImplementedError:
                pass
            except Exception as err:   # image illisible : le rapport ne doit jamais échouer pour une miniature
                log.warning("miniature impossible pour %s : %s", chemin, err)
        lien = Path(os.path.relpath(source, self.dossier)).as_posix()
        return f'<a href="{e(lien)}"><img class="mini" src="{e(lien)}" alt="{e(alt)}" loading="lazy"></a>'


def construire(ctx) -> str:
    b, jour = ctx.base, aujourdhui()
    n = lambda sql, *p: b.lignes(sql, p)[0]["n"]  # noqa: E731
    img = Images(ctx.cfg.dossier_rapports)

    chiffres = {
        "Annonces collectées": n("SELECT COUNT(*) n FROM annonces WHERE collecte_le=?", jour),
        "Photos relevées": n("SELECT COUNT(*) n FROM photos"),
        "Images téléchargées": n("SELECT COUNT(*) n FROM photos WHERE fichier IS NOT NULL"),
        "Captures": n("SELECT COUNT(*) n FROM captures WHERE date LIKE ?", jour + "%"),
        "Annonces vérifiées": n("SELECT COUNT(*) n FROM verifications WHERE date LIKE ?", jour + "%"),
        "Annonces signalées": n("SELECT COUNT(DISTINCT annonce) n FROM suspects WHERE date LIKE ?", jour + "%"),
        "Photos avec GPS": n("SELECT COUNT(*) n FROM photos WHERE gps_lat IS NOT NULL"),
        "Images Commons retenues": n("SELECT COUNT(*) n FROM commons"),
    }

    # annonces signalées, avec leur dernière capture
    suspects = b.lignes("""
        SELECT s.annonce, s.motif, s.detail, a.titre, a.partenaire, a.url, v.prix_saisi, v.prix_lu, v.ecart,
               (SELECT c.chemin FROM captures c WHERE c.annonce = s.annonce ORDER BY c.date DESC LIMIT 1) AS capture
        FROM suspects s
        LEFT JOIN annonces a ON a.annonce = s.annonce
             AND a.collecte_le = (SELECT MAX(collecte_le) FROM annonces WHERE annonce = s.annonce)
        LEFT JOIN verifications v ON v.annonce = s.annonce
             AND v.date = (SELECT MAX(date) FROM verifications WHERE annonce = s.annonce)
        WHERE s.date LIKE ? ORDER BY s.annonce, s.motif""", (jour + "%",))
    lignes_suspects = [[
        f'<a href="{e(s["url"])}">{e(s["annonce"])}</a>', e(s["titre"]), e(s["partenaire"]),
        e({"prix": "prix affiché différent", "photo": "photo presque identique"}.get(s["motif"], s["motif"])),
        e(s["detail"]), e(s["prix_saisi"]), e(s["prix_lu"]), e(s["ecart"]),
        img.balise(s["capture"], f"capture {s['annonce']}")] for s in suspects]

    gps = b.lignes("""
        SELECT p.annonce, COALESCE(a.partenaire, pa.nom) AS partenaire, p.gps_lat, p.gps_lon, p.exif_appareil,
               p.url, p.fichier
        FROM photos p
        LEFT JOIN annonces a ON a.annonce = p.annonce
             AND a.collecte_le = (SELECT MAX(collecte_le) FROM annonces WHERE annonce = p.annonce)
        LEFT JOIN partenaires pa ON pa.partenaire = p.annonce
             AND pa.collecte_le = (SELECT MAX(collecte_le) FROM partenaires WHERE partenaire = p.annonce)
        WHERE p.gps_lat IS NOT NULL ORDER BY p.annonce""")
    lignes_gps = [[e(g["annonce"]), e(g["partenaire"]), f'{g["gps_lat"]:.5f}', f'{g["gps_lon"]:.5f}',
                   e(g["exif_appareil"]), img.balise(g["fichier"], g["url"])] for g in gps]

    commons = b.lignes("SELECT * FROM commons ORDER BY ville, titre")
    lignes_commons = [[e(c["ville"]), img.balise(c["fichier"], c["titre"]),
                       f'{e(c["credit"])}<br><a href="{e(c["page"])}">page de description</a>',
                       e(c["licence"])] for c in commons]

    etapes = b.lignes("SELECT * FROM etapes WHERE execution = ? ORDER BY rowid", (ctx.execution,))
    lignes_etapes = [[e(x["etape"]), f'<span class="{e(x["statut"])}">{e(x["statut"])}</span>',
                      e(x["duree_s"]), e(x["erreur"] or x["bilan"])] for x in etapes]
    erreurs_http = b.lignes("""SELECT source, statut, COUNT(*) AS nb FROM requetes
                               WHERE date LIKE ? AND (statut >= 400 OR statut = 0)
                               GROUP BY source, statut ORDER BY source, statut""", (jour + "%",))
    rejets = b.lignes("SELECT url, erreur FROM rejets WHERE date LIKE ? LIMIT 50", (jour + "%",))

    cartes = "".join(f'<div class="chiffre"><b>{v}</b>{e(k)}</div>' for k, v in chiffres.items())
    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><title>Vigie Wouri : rapport du {e(jour)}</title>
<style>{STYLE}</style></head><body>
<h1>Vigie Wouri Marketplace : rapport du {e(jour)}</h1>
<p class="sous">Groupe {e(ctx.cfg.groupe)} · exécution {e(ctx.execution)} · produit le {time.strftime("%d/%m/%Y à %H:%M")}</p>
<h2>1. Chiffres de l'exécution</h2><div class="chiffres">{cartes}</div>
<h2>2. Annonces signalées</h2>
{tableau(["Annonce", "Titre", "Partenaire", "Motif", "Détail", "Prix saisi", "Prix lu", "Écart", "Capture"],
         lignes_suspects, "Aucune annonce signalée aujourd'hui.")}
<h2>3. Photos contenant une position GPS</h2>
{tableau(["Annonce / partenaire", "Partenaire", "Latitude", "Longitude", "Appareil", "Photo"], lignes_gps,
         "Aucune photo avec position GPS.")}
<h2>4. Images de Wikimedia Commons retenues</h2>
{tableau(["Ville", "Image", "Mention de crédit", "Licence"], lignes_commons, "Aucune image retenue.")}
<h2>5. Erreurs de l'exécution</h2>
<h3>Étapes</h3>
{tableau(["Étape", "Statut", "Durée (s)", "Bilan / erreur"], lignes_etapes, "Aucune étape enregistrée.")}
<h3>Réponses HTTP en erreur (aujourd'hui)</h3>
{tableau(["Source", "Statut", "Nombre"], [[e(x["source"]), e(x["statut"]), e(x["nb"])] for x in erreurs_http],
         "Aucune réponse en erreur.")}
<h3>Rejets de validation (aujourd'hui)</h3>
{tableau(["Adresse", "Erreur"], [[e(r["url"]), e(r["erreur"])] for r in rejets], "Aucun rejet.")}
</body></html>"""


def executer(ctx) -> dict:
    dossier = ctx.cfg.dossier_rapports
    dossier.mkdir(parents=True, exist_ok=True)
    chemin = dossier / f"rapport_{time.strftime('%Y-%m-%d_%H%M%S')}.html"
    chemin.write_text(construire(ctx), encoding="utf-8")
    shutil.copyfile(chemin, dossier / "rapport_dernier.html")
    return {"rapport": chemin.name}
