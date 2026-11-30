# Vigie Wouri Marketplace (groupe TP SCRAPING)

TP de groupe, Scraping de données, Master 1, KEYCE 2026-2027 (enseignant : Evaris Fomekong).
La Vigie collecte chaque jour les annonces de Wouri Marketplace et leurs images, capture les pages
telles que l'acheteur les voit, lit le prix affiché, le compare au prix saisi et produit un rapport
pour la modération et la DSI.

Membres : TAMO FOTSO Ulriche Sorel (chef, IABD), Lux_ou (IABD), Dorian (Cyber), Daryl (Cyber).
Répartition : [ROLES.md](ROLES.md). Méthode Git : [CONTRIBUER.md](CONTRIBUER.md).
Mesures et tableaux : [resultats.md](resultats.md). Qui a fait quoi : [journal_de_bord.md](journal_de_bord.md).

## Installation
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m playwright install chromium
copy .env.example .env      # puis remplir (code du groupe, mot de passe partenaire, courriel de contact)
```
Tesseract (OCR) s'installe à part : https://github.com/UB-Mannheim/tesseract/wiki (Windows) ou
`sudo apt install tesseract-ocr` (Linux).

## Lancement
Le site Wouri Marketplace tourne à part (`python serveur.py` dans son dossier, avec `groupe.env`). Puis :
```powershell
python -m vigie                  # exécution complète : collecte, captures, téléchargements, OCR, rapport
python -m vigie --reset          # repartir d'une base vide (soutenance)
python -m vigie --seulement ocr rapport
python -m pytest                 # tests, SANS le site (pages et images enregistrées dans tests/fixtures)
```
Une étape en échec est journalisée sans bloquer les suivantes.

## Organisation
| Dossier / fichier | Contenu | Responsable |
|---|---|---|
| `vigie/collecte.py`, `config.py`, `base.py`, `__main__.py` | M1 collecte responsable, base SQLite, commande unique (M6) | Chef |
| `scrapy_vigie/`, `vigie/annonces.py`, `vigie/modeles.py` | M2 Scrapy | Chef |
| `vigie/captures.py`, `vigie/espace_partenaire.py` | M3 Playwright, API interne | Dorian |
| `vigie/telechargement.py`, `vigie/commons.py` | M4 téléchargeur asynchrone, Commons (reprise par Dorian) | Daryl / Dorian |
| `vigie/ocr.py`, `vigie/similarite.py` | M5 lecture des captures | Lux_ou |
| `vigie/rapport.py` | M6 rapport | Chef |
| `ia/` | Volet IA (+ partie optionnelle vision) | Lux_ou |
| `cyber/robot_14_novembre.py`, `cyber/detection.py` | Volet cyber : robot | Dorian |
| `cyber/photos_gps.py`, `cyber/retirer_metadonnees.py` | Volet cyber : images à risque (reprise par Dorian) | Daryl / Dorian |
| `asi/mesures.py`, `asi/miniatures.py` | Volet ASI : mesures, miniatures | Dorian |
| `asi/purge.py`, `asi/alerte.py`, `asi/systemd/`, `asi/logrotate.conf`, `asi/sauvegarde.sh` | Volet ASI : exploitation | Chef |

## Règles
- Le code du site n'est jamais modifié ; la Vigie n'importe ni ne lit ses fichiers (HTTP ou navigateur piloté uniquement).
- Toute requête passe par `vigie/collecte.py` (User-Agent, robots.txt, débit, Retry-After, table `requetes`).
- `.env`, images et captures ne sont pas versionnés.
