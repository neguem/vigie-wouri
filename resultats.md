# Résultats du projet

Ce document distingue les mesures obtenues des essais partiels et des résultats
qui restent à produire. Les données issues de G00 (mode d'entraînement) ne sont
pas présentées comme des résultats G011.

## Mission 1 — Collecte responsable

Les requêtes effectuées par les modules passent par `vigie/collecte.py` : respect
du `robots.txt`, délais, concurrence limitée, reprise sur erreurs temporaires et
journalisation dans la table `requetes`.

**Mesures d'une exécution complète :** à compléter depuis la base après exécution
de toute la chaîne (requêtes par source, réponses 429/503 et durées).

## Mission 2 — Collecte Scrapy

- Essai du 29/11/2026 en mode entraînement **G00** : 146 annonces, 9 partenaires,
  492 photos et 169 jetons de contrôle ; 170 requêtes en 169 secondes
  (délai de crawl : 1 seconde).
- La seconde exécution du même jour n'a pas créé de doublons.
- Ces chiffres décrivent l'essai G00 et ne sont pas des résultats G011.

## Mission 3 — Captures et espace partenaire

- 159 captures réalisées en 1280 × 900 pixels, à l'échelle 1.
- Le jeton chiffré `data-v` n'est pas enregistré comme jeton de contrôle ; le
  contrôle visible est destiné à la lecture OCR.
- Le 30/11/2026, l'API de l'espace partenaire **G11** a été rejouée par le
  collecteur M1 : 159 annonces, 73 950 vues, 9 245 clics, 1 464 ajouts au panier
  et 733 ventes. Les statistiques sont enregistrées par annonce dans
  `stats_partenaire`, sans doublon le même jour.
- Attention : ces statistiques portent sur **G11**, pas sur G011 ; ne pas les
  présenter comme des résultats du groupe G011.

## Mission 4 — Téléchargements et Wikimedia Commons

L'implémentation M4, initialement attribuée à Daryl, a été reprise par Dorian.
Elle couvre le téléchargement par blocs, les ETag/304, le contrôle du type et de
la taille, les empreintes SHA-256/pHash, l'extraction EXIF/GPS et les images
Commons avec licence et crédit.

**Exécution M4 sur la base G011 :**

- Photos Wouri : 963 téléchargées, 0 refusée, 0 réponse 304 et 42 photos avec
  une latitude et une longitude EXIF.
- C'est la première exécution complète du téléchargeur ; le nombre de 304 et le
  volume économisé lors d'une seconde exécution réelle restent à mesurer.
- Commons : 416 images retenues dans la base au moment de l'arrêt de la collecte.
  Ce relevé est partiel ; la reprise est possible en relançant
  `python -m vigie --seulement commons`.

## Mission 5 — Lecture OCR

Essai OCR rapporté sur G011 : 151 captures traitées, 142 classées conformes,
9 suspectes, 24 bandeaux détectés et 0 capture illisible.

Ces classifications ne constituent pas à elles seules une mesure de justesse :
le taux de prix correctement lus doit être calculé après comparaison avec les
prix vérifiés manuellement dans `reference.csv`.

Le journal de Lumière indique qu'un échantillon initial de 40 annonces avait
été préparé, dont 23 avec bandeau. La version actuelle de `reference.csv`
contient 30 lignes. Une ligne était décalée (le nom du releveur occupait la
colonne du prix) ; elle a été remise au bon format, ce qui donne 30 prix
numériques pour l'évaluation.

## Volet IA — travail de Lumière

Le code compare cinq prétraitements avant OCR : `aucun`, `recadrage`,
`agrandissement`, `binarisation` et `combine`. Le meilleur résultat doit être
enregistré dans `ia/meilleur_pretraitement.json`, puis réutilisé par
`vigie/ocr.py` (à défaut, celui-ci utilise `combine`).

L'essai OCR G011 rapporté ci-dessus porte sur 151 captures : 142 classées
conformes, 9 suspectes, 24 bandeaux détectés et 0 capture illisible. Ces
comptages décrivent la sortie du traitement ; ils ne constituent pas, à eux
seuls, un taux de prix correctement lus.

**Résultats comparatifs à reporter depuis l'évaluation de Lumière :** les taux
des cinq prétraitements, le meilleur prétraitement retenu, la matrice de
confusion, la précision et le rappel. Ces valeurs ne figurent pas dans la copie
actuelle de `resultats.md` ni dans un fichier de résultats sauvegardé ; elles
ne sont donc pas inventées ici.

Dans l'environnement de cette branche, les taux restent à récupérer : Tesseract
n'est pas installé, la table `verifications` locale est vide et
`ia/meilleur_pretraitement.json` n'est pas présent. Les commandes de Lumière
échouaient auparavant sur la ligne décalée, qui a depuis été corrigée.
Après cette correction, `python -m ia.evaluation` s'exécute, mais renvoie 0/0
pour l'OCR et une matrice de 0 VP, 30 FN, 0 FP, 0 VN : la base locale ne contient
aucune vérification ni prédiction. **Ce résultat technique n'est pas la
performance du travail de Lumière et ne doit pas être présenté comme tel.**

Fichiers à présenter : `ia/pretraitements.py`, `ia/evaluation.py`,
`ia/echantillon.py`, `vigie/ocr.py` et `tests/test_lux_ocr_ia.py`.

## Volet cybersécurité

### Photos contenant une position GPS

Le relevé G011 est produit à partir des champs EXIF/GPS enregistrés par M4 :
42 photos ont une position complète. Afficher le tableau détaillé avec :

```powershell
python -m cyber.photos_gps
```

La commande affiche l'annonce, le partenaire, la latitude, la longitude et
l'appareil. Le rapport HTML affiche aussi la photo. Les coordonnées précises ne
sont pas recopiées dans ce Markdown versionné ; le tableau reste consultable dans
la sortie de commande et le rapport local.

### Analyse du journal du 14 novembre

Le journal contient 3 628 requêtes provenant de 73 adresses IP, sans ligne
illisible. Le profil ayant émis le plus de requêtes est :

| Adresse IP | User-Agent | Requêtes | Maximum par minute | Requêtes d'images | Adresses interdites demandées |
|---|---|---:|---:|---:|---:|
| `102.244.111.37` | `Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36` | 1 290 | 228 (à 14:35) | 1 117 (87 %) | 169 adresses (169 requêtes) |

- Période observée : 14:30:25–14:36:13 ; 45 réponses HTTP 429.
- Ce profil n'a demandé `robots.txt` aucune fois et n'a chargé aucune ressource
  `/static/`.
- Le script `cyber.detection`, testé sur le journal, signale exactement 1
  adresse sur 73 : ce robot. L'humain le plus rapide (106 requêtes/minute) et
  le robot d'indexation bingbot ne sont pas signalés.
- Reproduire l'analyse avec `python -m cyber.robot_14_novembre` et la détection
  avec `python -m cyber.detection`.

## Volet ASI

### Mesures d'exécution

Aucune exécution complète de la chaîne n'a encore fourni les durées, les tailles
et les fichiers produits pour toutes les étapes.

Le relevé partiel de l'exécution ciblée `espace_partenaire` est de 3,8 secondes.
L'inventaire associé comptait 159 captures (32,9 Mo), 2 journaux (215,5 Ko) et
une base SQLite (588 Ko). Il ne contenait alors ni images téléchargées ni rapport ;
ce relevé partiel ne doit pas être présenté comme une exécution complète.

### Seconde exécution et réponses 304

La première exécution M4 a téléchargé les 963 photos ; aucune réponse 304 n'était
attendue lors de ce premier passage. La seconde exécution complète et le volume
économisé restent à mesurer.

### Exploitation

Les procédures de timers systemd, sauvegarde, purge, alerte et rotation des
journaux sont décrites dans `asi/INSTALLATION.md`. Sous Windows, les tests de
purge en simulation, de message d'alerte et de rapport ont été effectués.
L'installation, le test de restauration et le test d'alerte sous WSL restent
à réaliser.

## Partie optionnelle — Vision locale

La comparaison OCR/modèle, les temps d'exécution, le modèle utilisé, les images
piégées et les résultats de sécurité ne sont pas encore renseignés.
