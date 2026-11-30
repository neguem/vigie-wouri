# Résultats : mesures et tableaux demandés

Chaque responsable complète sa section avec les chiffres de la dernière exécution complète.

## Mission 1 : collecte responsable (Chef)
- Requêtes par source, réponses 429 / 503, durée moyenne (table `requetes`) :

## Mission 2 : Scrapy (Chef)
- Essai du 29/11/2026, mode entraînement G00 (à refaire avec le code du groupe) : 146 annonces, 0 rejet,
  9 partenaires, 492 photos (400, 800 et 1200 px), 169 jetons ; 170 requêtes en 169 s (Crawl-delay 1 s) ;
  seconde exécution le même jour : aucun doublon.

## Mission 3 : captures (Dorian)
- 159 captures (1280 × 900 px, facteur d'échelle 1). L'attribut chiffré `data-v` n'est pas enregistré
  comme jeton ; le contrôle visible est réservé à la lecture OCR.
- API espace partenaire G11 rejouée via le collecteur M1 le 30/11/2026 : 159 annonces,
  73 950 vues, 9 245 clics, 1 464 ajouts au panier et 733 ventes. Statistiques enregistrées
  par annonce dans `stats_partenaire`, avec mise à jour sans doublon le même jour.

## Mission 4 : téléchargements et Commons (Daryl)
- Images téléchargées / refusées / inchangées (304), images Commons retenues par licence :

## Mission 5 : lecture des captures (Lux_ou)
## Mission 5 et volet IA (Lux_ou)

Données : groupe G011, 151 annonces, 151 captures lues. Relevé manuel : 40 annonces (reference.csv, 10 par membre).

### Lecture des prix par l'OCR (Tesseract)

| Prétraitement | Prix correctement lus | Taux |
|---|---|---|
| aucun | 31 / 40 | 78 % |
| recadrage | 33 / 40 | 82 % |
| agrandissement | 33 / 40 | 82 % |
| binarisation | 31 / 40 | 78 % |
| combine | 34 / 40 | 85 % |

Prétraitement retenu par la Vigie : combine (recadrage sur le bandeau, agrandissement, binarisation, vote sur plusieurs variantes).
Taux de prix correctement lus par l'OCR : 34 / 40 (85 %).

### Détection des annonces suspectes (prix lu différent du prix saisi)

| | Prédite suspecte | Prédite conforme |
|---|---|---|
| Vraiment suspecte | 5 (VP) | 0 (FN) |
| Vraiment conforme | 4 (FP) | 31 (VN) |

Précision : 56 % (5 / 9). Rappel : 100 % (5 / 5).

### Lecture des résultats

- Aucune vraie annonce suspecte n'a été manquée (rappel de 100 %).
- Quatre annonces conformes ont été signalées à tort : l'OCR a mal lu leur prix, ce qui fait baisser la précision.
- L'échantillon est de 40 annonces : l'écart entre prétraitements (1 à 3 prix) est indicatif et non démontré.

### Annonces suspectes sur l'ensemble de G011

151 captures lues : 142 conformes, 9 suspectes, 24 bandeaux, 0 illisible.

### Photos presque identiques

Non mesurées : 0 photo comparée tant que le téléchargeur M4 (empreintes perceptuelles) n'est pas dans main. Le seuil de 6 bits sur 64 reste à justifier avec M4.

### Partie optionnelle (modèle de vision local)

Non réalisée.

## Volet cybersécurité
### Photos avec position GPS (Daryl)
| Annonce | Partenaire | Latitude | Longitude | Appareil |
|---|---|---|---|---|

### Robot du 14 novembre (Dorian)
| Adresse IP | User-Agent | Requêtes | Débit max / min | Part d'images | Adresses interdites demandées |
|---|---|---|---|---|---|
| 102.244.111.37 | Chrome 141 (Windows) | 1 290 | 228 (à 14:35) | 87 % (1 117) | 169 adresses (169 requêtes) |

- Période : 14:30:25–14:36:13 ; 45 réponses 429 ; robots.txt non lu par le robot.
- Détection : 1 adresse signalée sur 73, le robot ci-dessus. L'humain le plus rapide (106 requêtes/min)
  et bingbot ne sont pas signalés.

## Volet ASI
### Exécution complète (Dorian)
| Étape | Durée (s) | Fichiers produits | Taille |
|---|---|---|---|

- Mesures vérifiées sur l'exécution ciblée `espace_partenaire` uniquement : 3,8 s. Inventaire local :
  159 captures (32,9 Mo), 2 journaux (215,5 Ko), base SQLite (588 Ko), aucune image téléchargée ni rapport.
  Ce relevé n'est pas une exécution complète.

### Seconde exécution (Dorian)
- 304 et volume économisé non mesurés sur une seconde exécution complète : le téléchargeur M4 de Daryl
  est encore à implémenter. L'exécution ciblée M3 avait 0 réponse 304, ce qui ne constitue pas cette mesure.

### Exploitation (Chef)
- Fichiers prêts (asi/INSTALLATION.md) : timers systemd vigie / sauvegarde / purge, alerte OnFailure,
  logrotate, cron en alternative. Testés sous Windows : purge (simulation), message d'alerte, rapport.
  À faire sous WSL : installation, restauration testée le ..., alerte testée le ...

## Partie optionnelle : modèle de vision local (Lux_ou)
| Méthode | Prix correctement lus | Temps moyen / capture |
|---|---|---|
| OCR (meilleur prétraitement) | | |
| Modèle (nom, taille, version) | | |

Machine utilisée ; annonces avec texte piégé :
