"""Mission 3 : espace partenaire et API interne (responsable : Dorian).

Comment la requête a été identifiée : dans le navigateur (outils de développement, onglet Réseau),
le tableau de bord /espace/ charge ses chiffres par
    GET /espace/api/statistiques   avec l'en-tête   X-Requested-With: fetch
(visible aussi dans /static/espace.js). Sans cet en-tête, l'API répond 400.

Ici on ne pilote pas de navigateur : on rejoue directement ces requêtes avec le client HTTP de la
mission 1 (httpx2, cookies de session conservés) :
1. GET /espace/connexion : lire le jeton anti-CSRF du formulaire ;
2. POST /espace/connexion : identifiant + mot de passe (lus dans .env) + csrf -> cookie de session ;
3. GET /espace/api/statistiques : statistiques par annonce, enregistrées dans stats_partenaire ;
   le jeton de contrôle de la réponse est rangé dans controles (source = 'api').
"""
import json
import re

from .base import aujourdhui, maintenant

RE_CSRF = re.compile(r'name="csrf"\s+value="([^"]+)"')


def lire_csrf(page_html: str) -> str:
    m = RE_CSRF.search(page_html)
    if not m:
        raise RuntimeError("jeton csrf introuvable dans le formulaire de connexion")
    return m.group(1)


def enregistrer_stats(base, donnees: dict, jour: str) -> int:
    for a in donnees.get("annonces", []):
        base.execute("INSERT OR REPLACE INTO stats_partenaire VALUES (?,?,?)",
                     (a["annonce"], json.dumps({k: v for k, v in a.items() if k != "annonce"}), jour))
    base.execute("INSERT OR REPLACE INTO stats_partenaire VALUES (?,?,?)",
                 ("_genere_le", donnees.get("genere_le"), jour))
    if donnees.get("controle"):
        base.controle("/espace/api/statistiques", donnees["controle"], "api", jour)
    return len(donnees.get("annonces", []))


async def se_connecter(c, cfg):
    """Connexion à l'espace partenaire avec le client `c` (cookies de session conservés par c).
    Réutilisée pour télécharger les journaux (cyber/journaux.py)."""
    if not cfg.mot_de_passe:
        raise RuntimeError("WOURI_MOT_DE_PASSE absent du fichier .env (voir le LISEZMOI du site)")
    r = await c.get("wouri", f"{cfg.url_wouri}/espace/connexion")
    csrf = lire_csrf(r.text)
    r = await c.post("wouri", f"{cfg.url_wouri}/espace/connexion",
                     data={"csrf": csrf, "identifiant": cfg.identifiant, "mot_de_passe": cfg.mot_de_passe})
    if "/espace/connexion" in str(r.url):
        raise RuntimeError("connexion refusée : vérifier identifiant et mot de passe dans .env")


async def executer(ctx) -> dict:
    cfg = ctx.cfg
    base_url = cfg.url_wouri
    async with ctx.collecteur() as c:
        await se_connecter(c, cfg)
        r = await c.get("wouri", f"{base_url}/espace/api/statistiques",
                        headers={"X-Requested-With": "fetch", "Accept": "application/json"})
        r.raise_for_status()
        donnees = r.json()
    nb = enregistrer_stats(ctx.base, donnees, aujourdhui())
    return {"annonces_stats": nb, "genere_le": donnees.get("genere_le"), "releve_le": maintenant()}
